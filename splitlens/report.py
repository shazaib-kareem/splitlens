"""Portable reports. All dataset strings are treated as untrusted text."""
import base64
import csv
import io
import json
import os
from pathlib import Path
from tempfile import NamedTemporaryFile

from .audit import normalized_image

PREVIEW_LIMIT = 120


def previews(root, result):
    pictures = {}
    for finding in result["findings"]:
        for idx in finding["ids"]:
            if idx in pictures or "error" in result["items"][idx]:
                continue
            if len(pictures) >= PREVIEW_LIMIT:
                return pictures
            path = root / result["items"][idx]["path"]
            try:
                if not path.resolve().is_relative_to(root):
                    continue
                with normalized_image(path) as image:
                    image.thumbnail((420, 270))
                    buffer = io.BytesIO()
                    image.save(buffer, "JPEG", quality=85, exif=b"")
                    pictures[idx] = base64.b64encode(buffer.getvalue()).decode("ascii")
            except (OSError, ValueError):
                continue
    return pictures


def safe_cell(value):
    raw = "" if value is None else str(value)
    if raw.lstrip().startswith(("=", "+", "-", "@")) or raw.startswith(("\t", "\n", "\r")):
        return "'" + raw
    return raw


def review_csv(result):
    stream = io.StringIO(newline="")
    writer = csv.writer(stream)
    writer.writerow(("finding", "kind", "split", "label", "path", "distance", "detail"))
    for number, finding in enumerate(result["findings"], 1):
        for idx in finding["ids"] or [None]:
            item = finding if idx is None else result["items"][idx]
            fields = (number, finding["kind"], item["split"], item.get("label"),
                      item.get("path"), finding.get("distance"), finding.get("detail"))
            writer.writerow(map(safe_cell, fields))
    return stream.getvalue()


def write_reports(root, out, result, thumbnails=False):
    root, out = Path(root).resolve(), Path(out).resolve()
    if out.is_relative_to(root):
        raise ValueError("Choose an output folder outside the dataset.")
    out.mkdir(parents=True, exist_ok=True)
    data = dict(result, pictures=previews(root, result) if thumbnails else {}, previews=thumbnails)
    payload = json.dumps(data, ensure_ascii=True).replace("<", r"\u003c")
    page = Path(__file__).with_name("report.html").read_text(encoding="utf-8")
    documents = {"audit.json": json.dumps(result, indent=2) + "\n",
                 "review.csv": review_csv(result),
                 "index.html": page.replace("__AUDIT_JSON__", payload)}
    for name, body in documents.items():
        with NamedTemporaryFile(dir=out, delete=False) as tmp:
            tmp.write(body.encode("utf-8"))
        try:
            os.replace(tmp.name, out / name)
        finally:
            Path(tmp.name).unlink(missing_ok=True)
