#!/usr/bin/env python3
"""Save 4 Google Flow images as 1200x675 progressive JPEGs in public/images/articles/."""
import argparse
import os
from PIL import Image, ImageOps

BASE = os.path.dirname(os.path.abspath(__file__))
OUT_DIR = os.path.join(BASE, "public", "images", "articles")
SUFFIXES = ["hero", "1", "2", "3"]


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--slug", required=True)
    p.add_argument("--src-dir", default=os.environ.get("TMPDIR", "/tmp"))
    p.add_argument("--files", nargs=4, help="Optional 4 explicit image paths")
    args = p.parse_args()

    os.makedirs(OUT_DIR, exist_ok=True)
    if args.files:
        sources = args.files
    else:
        sources = [os.path.join(args.src_dir, f"flow_img_{i}.jpg") for i in range(1, 5)]

    for src, suf in zip(sources, SUFFIXES):
        if not os.path.isfile(src):
            raise FileNotFoundError(f"Missing source image: {src}")
        dst = os.path.join(OUT_DIR, f"{args.slug}-{suf}.jpg")
        with Image.open(src) as im:
            im = im.convert("RGB")
            im = ImageOps.fit(im, (1200, 675), method=Image.Resampling.LANCZOS)
            im.save(dst, "JPEG", quality=88, progressive=True, optimize=True)
        os.chmod(dst, 0o644)
        print(f"Saved {dst} ({os.path.getsize(dst)} bytes)")


if __name__ == "__main__":
    main()
