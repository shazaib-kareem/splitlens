import csv
import io
import json
import random
import tempfile
import unittest
from contextlib import redirect_stdout, redirect_stderr
from pathlib import Path
from unittest.mock import patch

from PIL import Image

from splitlens import audit
from splitlens.cli import main
from splitlens.report import write_reports, safe_cell, review_csv


class TestAudit(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name)
        self.root = self.base / "data"
        self.out = self.base / "reports"
        for s in ("train", "test"):
            (self.root / s).mkdir(parents=True)

    def put(self, path, color="red", size=(10, 10)):
        dest = self.root / path
        dest.parent.mkdir(parents=True, exist_ok=True)
        Image.new("RGB", size, color).save(dest)
        return dest

    def cli(self, *args):
        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            return main([str(self.root), "--out", str(self.out), *args])

    def test_normalized_pixels_and_conflict(self):
        self.put("train/cat/a.png")
        self.put("test/dog/b.bmp")
        self.put("train/cat/c.png")
        report = audit.scan(self.root)
        self.assertEqual(report["summary"], {"leak": 1, "conflict": 1, "missing": 2})
        self.assertEqual(len(report["findings"][0]["ids"]), 3)

    def test_repeat_within_split(self):
        self.put("train/a.png")
        self.put("train/b.png")
        self.put("test/c.png", "blue")
        result = audit.scan(self.root)
        self.assertEqual(result["summary"], {"repeat": 1})
        self.assertTrue(result["notes"])

    def test_unreadable_empty_and_unknown(self):
        self.put("train/one.png")
        (self.root / "test/bad.jpg").write_bytes(b"invalid")
        (self.root / "test/data.txt").write_text("ignore")
        result = audit.scan(self.root)
        self.assertEqual(result["summary"], {"unreadable": 1, "empty": 1})
        self.assertEqual(result["ignored_files"], {"test": 1})
        self.assertNotIn(str(self.root), json.dumps(result))

    def test_multipage_limit(self):
        self.put("train/a.png")
        Image.new("RGB", (9, 9)).save(self.root / "test/a.tif", save_all=True,
                                       append_images=[Image.new("RGB", (9, 9), "red")])
        self.assertEqual(audit.scan(self.root)["summary"]["unreadable"], 1)

    def test_alpha_composited_on_white(self):
        self.put("train/a.png", "white")
        Image.new("RGBA", (10, 10), (0, 0, 0, 0)).save(self.root / "test/b.png")
        self.assertEqual(audit.scan(self.root)["summary"], {"leak": 1})

    def test_exif_orientation(self):
        self.put("train/a.png", size=(5, 10))
        exif = Image.Exif()
        exif[274] = 6
        Image.new("RGB", (10, 5), "red").save(self.root / "test/b.png", exif=exif)
        self.assertEqual(audit.scan(self.root)["summary"], {"leak": 1})

    def test_similar_not_exact(self):
        self.put("train/a.png")
        self.put("test/b.png", size=(12, 20))
        result = audit.scan(self.root)
        self.assertEqual(result["summary"], {"similar": 1})
        self.assertTrue(result["findings"][0]["cross_split"])
        self.assertEqual(audit.scan(self.root, similar=False)["summary"], {})

    def test_threshold_search_matches_brute_force(self):
        rng = random.Random(79)
        bits = [rng.getrandbits(64) for _ in range(45)]
        bits += [n ^ ((1 << (i % 10)) - 1) for i, n in enumerate(bits)]
        for k in range(9):
            expected = {(i, j) for j in range(len(bits)) for i in range(j)
                        if (bits[i] ^ bits[j]).bit_count() <= k}
            actual = [(i, j) for i, j, _, _ in audit.near_pairs([(n, bytes(48)) for n in bits], k)]
            self.assertEqual(sorted(expected), sorted(actual))

    def test_partial_scan_exit(self):
        self.put("train/a.png")
        self.put("test/a.png", size=(22, 15))
        with patch.object(audit, "MAX_CHECKS", 0):
            self.assertEqual(self.cli(), 3)
            self.assertEqual(audit.scan(self.root)["similarity"], "partial")

    def test_skip_hidden_paths_and_links(self):
        source = self.put("train/a.png")
        self.put("test/a.png", "blue")
        self.put("test/.tmp/a.png")
        self.put("test/.hidden.png")
        try:
            (self.root / "test/link.png").symlink_to(source)
        except OSError:
            pass
        self.assertEqual(len(audit.scan(self.root)["items"]), 2)

    def test_invalid_inputs(self):
        self.assertEqual(self.cli(), 2)
        with self.assertRaises(ValueError):
            audit.scan(self.root, -1)
        self.put("train/cat/a.png")
        (self.root / "test").rename(self.root / "other")
        self.assertEqual(self.cli(), 2)

    def test_alias_collision(self):
        self.put("train/a.png")
        self.put("validation/a.png")
        self.put("val/b.png")
        self.assertEqual(self.cli(), 2)

    def test_validation_alias(self):
        self.put("train/a.png")
        self.put("validation/a.png")
        self.assertEqual(audit.scan(self.root)["counts"]["val"], 1)

    def test_input_unchanged_and_private(self):
        self.put("train/a.png")
        self.put("test/b.png")
        snapshot = lambda: {p: p.read_bytes() for p in self.root.rglob("*") if p.is_file()}
        before = snapshot()
        self.assertEqual(self.cli("--fail-on", "critical"), 1)
        self.assertEqual(before, snapshot())
        self.assertEqual(json.loads((self.out / "audit.json").read_text())["summary"], {"leak": 1})
        self.assertIn('"pictures": {}', (self.out / "index.html").read_text(encoding="utf-8"))
        with self.assertRaises(ValueError):
            write_reports(self.root, self.root / "bad", audit.scan(self.root))

    def test_escape_report_payload(self):
        self.put("train/a.png")
        self.put("test/a.png")
        data = audit.scan(self.root)
        data["dataset"] = "</script><script>alert(1)</script>"
        write_reports(self.root, self.out, data, True)
        html = (self.out / "index.html").read_text(encoding="utf-8")
        self.assertNotIn(data["dataset"], html)
        payload = json.loads(html.split('id="data">')[1].split("</script>")[0])
        self.assertEqual(len(payload["pictures"]), 2)
        self.assertEqual(payload["dataset"], data["dataset"])

    def test_csv_neutralizes_formulas(self):
        for text in ("=1+2", "@sum", "-1", "+2", "  =0", "\tword"):
            self.assertTrue(safe_cell(text).startswith("'"))
        self.put("train/=1/a.png")
        self.put("test/=1/a.png")
        rows = list(csv.reader(io.StringIO(review_csv(audit.scan(self.root)))))
        self.assertEqual(rows[1][3], "'=1")

    def test_policy_levels(self):
        self.put("train/a.png")
        self.put("test/a.png", "blue")
        self.assertEqual(self.cli("--fail-on", "any"), 0)
        self.put("train/b.png")
        self.assertEqual(self.cli("--fail-on", "critical"), 0)
        self.assertEqual(self.cli("--fail-on", "any"), 1)
        self.assertEqual(self.cli(), 0)

    def test_sample_regression(self):
        demo = Path(__file__).resolve().parents[1] / "examples/landscapes"
        report = audit.scan(demo)
        self.assertEqual(len(report["items"]), 55)
        self.assertEqual(report["summary"], dict(leak=2, conflict=1, unreadable=1,
                                                 repeat=1, missing=1, similar=1))
        self.assertEqual(report, audit.scan(demo))


if __name__ == "__main__":
    unittest.main()
