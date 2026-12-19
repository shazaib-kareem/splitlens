"""Read-only image inspection and deterministic grouping."""
from __future__ import annotations

import hashlib
import os
import warnings
from collections import Counter, defaultdict
from pathlib import Path

from PIL import Image, ImageOps, UnidentifiedImageError

from . import __version__

SPLITS = {"train": "train", "val": "val", "validation": "val", "valid": "val", "test": "test"}
EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tif", ".tiff"}
FORMATS = ("JPEG", "PNG", "WEBP", "BMP", "TIFF")
MAX_PIXELS = 40_000_000
MAX_CHECKS = 2_000_000
MAX_PAIRS = 2_000


def normalized_image(path):
    """Decode a single frame and normalize orientation and transparency."""
    with warnings.catch_warnings():
        warnings.simplefilter("error", Image.DecompressionBombWarning)
        with Image.open(path, formats=FORMATS) as raw:
            if raw.width * raw.height > MAX_PIXELS:
                raise ValueError("image exceeds the 40 MP limit")
            if getattr(raw, "n_frames", 1) > 1:
                raise ValueError("multi-frame image")
            im = ImageOps.exif_transpose(raw)
            if "A" in im.getbands() or "transparency" in im.info:
                rgba = im.convert("RGBA")
                im = Image.new("RGB", rgba.size, "white")
                im.paste(rgba, mask=rgba.getchannel("A"))
            return im.convert("RGB")


def fingerprint(im):
    """Hash displayed pixels in strips, then compute a horizontal gradient signature."""
    digest = hashlib.sha256(f"{im.width}x{im.height}:RGB:".encode())
    for y in range(0, im.height, 128):
        digest.update(im.crop((0, y, im.width, min(y + 128, im.height))).tobytes())
    grid = im.convert("L").resize((9, 8), Image.Resampling.LANCZOS).tobytes()
    bits = 0
    for i in range(72):
        if i % 9 != 8:
            bits = (bits << 1) | int(grid[i] > grid[i + 1])
    colors = im.resize((4, 4), Image.Resampling.BOX).tobytes()
    return digest.hexdigest(), bits, colors


def near_pairs(signatures, threshold):
    """Yield candidates once. A pair within k bits shares one of k+1 bands."""
    buckets = defaultdict(list)
    bands = threshold + 1
    checks = hits = 0
    for i, (bits, colors) in enumerate(signatures):
        seen = set()
        for b in range(bands):
            start, end = 64 * b // bands, 64 * (b + 1) // bands
            key = (b, (bits >> start) & ((1 << (end - start)) - 1))
            for j in buckets[key]:
                if j in seen:
                    continue
                seen.add(j)
                checks += 1
                if checks > MAX_CHECKS:
                    raise SearchLimit("Candidate comparison limit reached")
                other, pixels = signatures[j]
                distance = (bits ^ other).bit_count()
                if distance > threshold:
                    continue
                error = sum(abs(a - b) for a, b in zip(colors, pixels)) / len(colors)
                if error <= 12:
                    hits += 1
                    if hits > MAX_PAIRS:
                        raise SearchLimit("Similar pair limit reached")
                    yield j, i, distance, round(error, 2)
            buckets[key].append(i)


class SearchLimit(Exception):
    """Only the optional visual comparison stage was truncated."""


def files(root):
    def fail(exc):
        raise exc

    for parent, dirs, names in os.walk(root, onerror=fail):
        base = Path(parent)
        dirs[:] = sorted(d for d in dirs if not d.startswith(".") and not (base / d).is_symlink())
        for name in sorted(names):
            path = base / name
            if name.startswith(".") or path.is_symlink() or not path.is_file():
                continue
            yield path


def scan(root, threshold=5, similar=True):
    root = Path(root).resolve()
    if not root.is_dir():
        raise ValueError("Select a dataset folder containing train, val or test.")
    if not 0 <= threshold <= 8:
        raise ValueError("Distance must be between 0 and 8.")
    folders = sorted(p for p in root.iterdir() if p.name.lower() in SPLITS
                     and not p.is_symlink() and p.is_dir())
    splits = [s for s in ("train", "val", "test") if any(SPLITS[p.name.lower()] == s for p in folders)]
    if len(folders) != len(splits):
        raise ValueError("Multiple folders represent the same split. Keep just one per split.")
    if len(splits) < 2:
        raise ValueError("Need at least two split folders, e.g. train and test.")
    items, findings, notes = [], [], []
    groups, signatures = {}, []
    skipped = Counter()
    counts = {s: Counter() for s in splits}

    def add(kind, ids, **fields):
        findings.append({"kind": kind, "ids": ids, **fields})

    for folder in folders:
        split = SPLITS[folder.name.lower()]
        for path in files(folder):
            if path.suffix.lower() not in EXTENSIONS:
                skipped[split] += 1
                continue
            parts = path.relative_to(folder).parts
            label = parts[0] if len(parts) > 1 else None
            idx = len(items)
            row = {"path": path.relative_to(root).as_posix(), "split": split, "label": label}
            items.append(row)
            try:
                im = normalized_image(path)
                with im:
                    digest, bits, colors = fingerprint(im)
                    row.update(width=im.width, height=im.height, pixels_sha256=digest)
            except (OSError, ValueError, SyntaxError, OverflowError, EOFError, IndexError,
                    Image.DecompressionBombError, Image.DecompressionBombWarning) as exc:
                if isinstance(exc, (Image.DecompressionBombError, Image.DecompressionBombWarning)):
                    reason = "Image exceeds the pixel safety limit"
                elif isinstance(exc, UnidentifiedImageError):
                    reason = "Unrecognized image data"
                elif isinstance(exc, ValueError) and str(exc) in ("multi-frame image", "image exceeds the 40 MP limit"):
                    reason = str(exc)
                else:
                    reason = f"Decode failed ({type(exc).__name__})"
                row["error"] = reason
                add("unreadable", [idx], detail=reason)
                continue
            counts[split][label] += 1
            if digest not in groups:
                groups[digest] = []
                signatures.append((bits, colors))
            groups[digest].append(idx)
    if not items:
        raise ValueError("No supported image files found in the split folders.")
    clusters = list(groups.values())
    for ids in clusters:
        if len(ids) < 2:
            continue
        cross = len({items[i]["split"] for i in ids}) > 1
        add("leak" if cross else "repeat", ids)
        if len({items[i]["label"] for i in ids} - {None}) > 1:
            add("conflict", ids)
    labels = sorted(set().union(*counts.values()) - {None})
    for s in splits:
        if not counts[s]:
            add("empty", [], split=s, detail=f"No readable images in {s}")
        for label in labels:
            if not counts[s][label]:
                add("missing", [], split=s, label=label, detail=f"Class {label} absent from {s}")
    if any(None in c for c in counts.values()):
        notes.append("Files directly inside split folders have no class. Label checks exclude those files.")
    if similar:
        try:
            for a, b, distance, mae in near_pairs(signatures, threshold):
                left, right = clusters[a], clusters[b]
                # Choose representatives in different splits when possible.
                i, j = left[0], right[0]
                if items[i]["split"] == items[j]["split"]:
                    i = next((v for v in left if items[v]["split"] != items[j]["split"]), i)
                    if items[i]["split"] == items[j]["split"]:
                        j = next((v for v in right if items[v]["split"] != items[i]["split"]), j)
                add("similar", [i, j], distance=distance, color_mae=mae,
                    cross_split=items[i]["split"] != items[j]["split"])
        except SearchLimit as exc:
            notes.append(f"{exc}. Similarity review is incomplete. Exact checks finished.")
            status = "partial"
        else:
            status = "complete"
    else:
        status = "off"
    order = ("leak", "conflict", "unreadable", "empty", "similar", "repeat", "missing")
    findings.sort(key=lambda f: (order.index(f["kind"]), not f.get("cross_split", False)))
    return {
        "schema": 1, "version": __version__, "dataset": root.name, "splits": splits,
        "similarity": status, "distance": threshold, "notes": notes,
        "ignored_files": dict(skipped), "items": items, "findings": findings,
        "counts": {s: sum(counts[s].values()) for s in splits}, "labels": labels,
        "summary": dict(Counter(f["kind"] for f in findings))
    }
