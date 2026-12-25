"""Regenerate two panels from pinned git checkouts. No images in git."""
import argparse
import hashlib
import io
import json
import subprocess
from pathlib import Path
from PIL import Image, features
import PIL

HERE = Path(__file__).resolve().parent
SOURCES = [
    ("kodak", "MohamedBakrAli/Kodak-Lossless-True-Color-Image-Suite",
     "dd2e1105fe8d9afe1120cd7e4c0e5e41f509a81b", "PhotoCD_PCD0992/*.png", 24),
    ("exif", "ianare/exif-samples", "5332a9cf0220e9c6c93f88a187daa90808051e10", "jpg/exif-org/*.jpg", 15),
]

def sha(b):
    return hashlib.sha256(b).hexdigest()

def build(root, out):
    out.mkdir(exist_ok=False, parents=True)
    records = []
    for group, repo, commit, pattern, count in SOURCES:
        source = root / group
        head = subprocess.check_output(["git", "-C", source, "rev-parse", "HEAD"], text=True).strip()
        paths = sorted(source.glob(pattern))
        if head != commit or len(paths) != count:
            raise ValueError(group)
        for path in paths:
            raw = b = path.read_bytes()
            if group == "kodak":
                buf = io.BytesIO()
                with Image.open(path) as src:
                    src.convert("RGB").save(buf, "JPEG", quality=85, subsampling=2,
                                            optimize=False, progressive=False)
                b = buf.getvalue()
            name = group + "-" + path.stem
            (out / (name + ".jpg")).write_bytes(b)
            records.append(dict(id=name, panel=group, path=str(path.relative_to(source)),
                                input_sha256=sha(raw), jpeg_sha256=sha(b), size=len(b)))
    if len(set(r["jpeg_sha256"] for r in records)) != 39:
        raise ValueError("duplicates")
    return records

if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("checkouts", type=Path)
    cli.add_argument("out", type=Path)
    args = cli.parse_args()
    rows = build(args.checkouts, args.out)
    text = json.dumps(rows, indent=2) + "\n"
    locked = HERE / "panel.json"
    if locked.exists() and locked.read_text() != text:
        raise ValueError("dataset changed")
    print(text, end="")
