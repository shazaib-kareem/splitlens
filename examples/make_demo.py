"""Rebuild the synthetic landscape dataset, with intentional data errors."""
import random
from pathlib import Path
from PIL import Image, ImageDraw

PALETTES = {
    "alpine": ["#9ebff5", "#fce8cd", "#fff7dc", "#879cd8", "#525db1", "#24245b"],
    "coast": ["#89d9e8", "#fff6d8", "#fff9db", "#37adb9", "#067d92", "#0c465a"],
    "desert": ["#fa9479", "#f9d9ac", "#ffe5ad", "#e97951", "#a84343", "#632c48"]
}


def landscape(label, seed):
    rng = random.Random(seed * 131 + len(label))
    w, h = 640, 400
    c = PALETTES[label]
    sky = Image.new("RGB", (1, 2))
    sky.putpixel((0, 0), tuple(bytes.fromhex(c[0][1:])))
    sky.putpixel((0, 1), tuple(bytes.fromhex(c[1][1:])))
    im = sky.resize((w, h))
    pen = ImageDraw.Draw(im)
    x, y, r = rng.randint(76, 560), rng.randint(70, 155), rng.randint(34, 70)
    pen.ellipse((x-r, y-r, x+r, y+r), fill=c[2])
    for k in range(3):
        top = 190 + k * 69
        points = [(0, h)]
        for x in range(-80, w+110, 80):
            points.append((x, top + rng.randint(-57, 46)))
        points.append((w, h))
        if label == "desert":
            for _ in range(3):
                points = [(int(a[0]*q+b[0]*(1-q)), int(a[1]*q+b[1]*(1-q)))
                          for a, b in zip(points, points[1:]) for q in (0.75, 0.25)]
        if label == "coast" and k == 1:
            pen.rectangle((0, top-25, w, h), fill=c[4])
            for _ in range(65):
                x, y = rng.randrange(w), rng.randint(top-20, top+80)
                pen.line((x, y, x+rng.randint(4, 70), y), fill=c[3], width=2)
        else:
            pen.polygon(points, fill=c[k+3])
    for _ in range(4):
        x, y = rng.randrange(28, 600), rng.randint(42, 112)
        pen.line((x-8, y-4, x, y, x+8, y-4), fill=c[-1], width=2)
    return im


def generate(root):
    root = Path(root)
    root.mkdir(parents=True, exist_ok=False)
    for i, (split, n) in enumerate([("train", 10), ("val", 4), ("test", 4)]):
        for label in PALETTES:
            if label == "desert" and split == "val":
                continue
            folder = root / split / label
            folder.mkdir(parents=True)
            for j in range(n):
                landscape(label, i*100+j).save(folder / f"scene-{j:02}.png")
    landscape("alpine", 2).save(root / "test/alpine/peak.png")
    landscape("coast", 3).save(root / "val/coast/bay.png")
    landscape("desert", 1).save(root / "train/alpine/slope.png")
    landscape("desert", 4).resize((392, 245)).save(root / "test/desert/dunes.jpg", quality=88)
    (root / "train/coast/broken.jpg").write_bytes(b"intentional invalid fixture")


if __name__ == "__main__":
    generate(Path(__file__).parent / "landscapes")
