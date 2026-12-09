#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Generate 4 article images (hero + 3 inline) for the Hanuman Chalisa article
using PIL + NotoSansDevanagari-Bold.ttf.

Outputs (JPEG, chmod 644):
  website/public/images/articles/<slug>-hero.jpg      1200x675
  website/public/images/articles/<slug>-1.jpg         1200x670
  website/public/images/articles/<slug>-2.jpg         1200x670
  website/public/images/articles/<slug>-3.jpg         1200x670
"""

import os
import stat
from PIL import Image, ImageDraw, ImageFont, ImageOps

BASE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(BASE)  # Auto-Insta-Krishna
OUT_DIR = os.path.join(BASE, "public", "images", "articles")
FONT_PATH = os.path.join(PROJECT, "NotoSansDevanagari-Bold.ttf")
SLUG = "hanuman-chalisa-gudh-rahasya-sankat-mochan-hanuman-kripa"

# Saffron / spiritual palette
SAFFRON = (255, 153, 51)      # #FF9933
SAFFRON_DARK = (230, 126, 0)  # #E67E00
GOLD = (255, 215, 0)          # #FFD700
CREAM = (255, 250, 240)       # #FFF5F0
INK = (20, 20, 20)            # near-black text
WHITE = (255, 255, 255)

os.makedirs(OUT_DIR, exist_ok=True)


def gradient_bg(w, h, top, bottom):
    """Vertical linear gradient from `top` color to `bottom` color."""
    img = Image.new("RGB", (w, h))
    draw = ImageDraw.Draw(img)
    for y in range(h):
        t = y / (h - 1)
        r = int(top[0] * (1 - t) + bottom[0] * t)
        g = int(top[1] * (1 - t) + bottom[1] * t)
        b = int(top[2] * (1 - t) + bottom[2] * t)
        draw.line([(0, y), (w, y)], fill=(r, g, b))
    return img


def draw_text(draw, xy, text, font, fill, anchor="mm", stroke_width=0, stroke_fill=None):
    draw.text(xy, text, font=font, fill=fill, anchor=anchor,
              stroke_width=stroke_width, stroke_fill=stroke_fill)


def make_image(w, h, main_text, sub_text=None, accent=SAFFRON):
    img = gradient_bg(w, h, accent, (int(accent[0] * 0.55), int(accent[1] * 0.55), int(accent[2] * 0.55)))
    draw = ImageDraw.Draw(img)

    # Subtle center vignette (lighter spot) for focus
    vignette = Image.new("L", (w, h), 0)
    vd = ImageDraw.Draw(vignette)
    vd.ellipse([w * 0.15, h * 0.15, w * 0.85, h * 0.85], fill=210)
    vignette = vignette.filter(Image.GaussianBlur(120)) if hasattr(Image, "GaussianBlur") else vignette

    # Main title font size: fit within 92% of width
    max_fs = 150
    fs = max_fs
    font = ImageFont.truetype(FONT_PATH, fs)
    while draw.textlength(main_text, font=font) > w * 0.90 and fs > 40:
        fs -= 4
        font = ImageFont.truetype(FONT_PATH, fs)

    cx, cy = w / 2, h / 2 - 20
    # Black outline for pop
    draw_text(draw, (cx, cy), main_text, font, WHITE, anchor="mm", stroke_width=6, stroke_fill=INK)
    # Gold inner glow (thin)
    draw_text(draw, (cx, cy), main_text, font, GOLD, anchor="mm", stroke_width=1, stroke_fill=GOLD)

    if sub_text:
        sfs = 52
        sfont = ImageFont.truetype(FONT_PATH, sfs)
        while draw.textlength(sub_text, font=sfont) > w * 0.88 and sfs > 24:
            sfs -= 3
            sfont = ImageFont.truetype(FONT_PATH, sfs)
        draw_text(draw, (cx, cy + 95), sub_text, sfont, CREAM, anchor="mm", stroke_width=2, stroke_fill=INK)

    # Decorative bottom line
    line_w = w * 0.35
    draw.line([(cx - line_w / 2, h - 60), (cx + line_w / 2, h - 60)], fill=GOLD, width=4)
    draw_text(draw, (cx, h - 40), "श्री हनुमान", ImageFont.truetype(FONT_PATH, 34), CREAM, anchor="mm", stroke_width=1, stroke_fill=INK)

    return img


images = [
    ("hero", 1200, 675, "हनुमान चालीसा रहस्य", "संकट मोचन हनुमान की कृपा पाने का सही तरीका", SAFFRON),
    ("1", 1200, 670, "हनुमान चालीसा का गूढ़ रहस्य", "दोष दूर करते चालीसा के चौपाइयों का गहन अर्थ", GOLD),
    ("2", 1200, 670, "चालीसा पाठ की सही विधि", "संकट मोचन हनुमान की कृपा पाने का सरल मार्ग", SAFFRON_DARK),
    ("3", 1200, 670, "हनुमान कृपा पाने का आसान तरीका", "नित्य चालीसा पाठ से जीवन में आए सकारात्मक बदलाव", GOLD),
]

for tag, w, h, main, sub, accent in images:
    img = make_image(w, h, main, sub, accent)
    out_path = os.path.join(OUT_DIR, f"{SLUG}-{tag}.jpg")
    img.convert("RGB").save(out_path, "JPEG", quality=88, optimize=True)
    os.chmod(out_path, stat.S_IRUSR | stat.S_IWUSR | stat.S_IRGRP | stat.S_IROTH)  # 644
    size = os.path.getsize(out_path)
    print(f"OK  {out_path}  {w}x{h}  {size} bytes")

print("\nAll images generated.")
