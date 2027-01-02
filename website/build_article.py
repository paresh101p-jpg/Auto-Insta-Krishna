#!/usr/bin/env python3
"""Build pixel-identical article HTML from a JSON spec using the canonical template."""
import argparse
import html
import json
import os
import re
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from future_article_guard import verify_banner_contract

BASE = os.path.dirname(os.path.abspath(__file__))
CANONICAL = os.path.join(BASE, "public", "articles", "gita-jayanti-mokshada-ekadashi-bhagavad-gita-sar.html")
ARTICLES_DIR = os.path.join(BASE, "public", "articles")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--spec", required=True, help="Path to JSON spec file")
    p.add_argument(
        "--template",
        default=CANONICAL,
        help="Article HTML to copy the layout from (default: canonical gita-jayanti page)",
    )
    args = p.parse_args()

    with open(args.spec, "r", encoding="utf-8") as f:
        spec = json.load(f)

    slug = spec["slug"]
    title = spec["title"]
    desc = spec["meta_description"]
    badge = spec.get("badge", "🙏 आध्यात्मिक ज्ञान")
    date_str = spec.get("date_str", "दिसंबर 2026")
    read_time = spec.get("read_time", "6 मिनट पढ़ें")
    hero_subtitle = spec.get("hero_subtitle", desc)
    toc_items = spec.get("toc_items", [])
    sections_html = spec["sections_html"]

    with open(args.template, "r", encoding="utf-8") as f:
        tpl = f.read()

    old_slug = os.path.splitext(os.path.basename(args.template))[0]
    old_url = f"https://krishnavibez.in/articles/{old_slug}"
    new_url = f"https://krishnavibez.in/articles/{slug}"
    new_img = f"https://krishnavibez.in/images/articles/{slug}-hero.jpg"

    tpl = tpl.replace(old_url, new_url)
    tpl = tpl.replace(f"https://krishnavibez.in/images/articles/{old_slug}-hero.jpg", new_img)
    tpl = tpl.replace(f"/images/articles/{old_slug}-hero.jpg", f"/images/articles/{slug}-hero.jpg")

    # Social preview + JSON-LD image must point at the new hero, never a template/catbox image.
    tpl = re.sub(r'(<meta\s+property="og:image"\s+content=")[^"]*(")', rf"\g<1>{new_img}\2", tpl, count=1)
    tpl = re.sub(r'(<meta\s+name="twitter:image"\s+content=")[^"]*(")', rf"\g<1>{new_img}\2", tpl, count=1)
    tpl = re.sub(r'("image"\s*:\s*")[^"]*(")', rf"\g<1>{new_img}\2", tpl, count=1)

    esc_title = html.escape(title)
    esc_desc = html.escape(desc)

    tpl = re.sub(
        r'(<div class="hero-img-box">\s*<img\s)[^>]*>',
        rf'\g<1>src="/images/articles/{slug}-hero.jpg" alt="{esc_title}" loading="eager" width="1200" height="675" fetchpriority="high">',
        tpl, count=1, flags=re.S,
    )

    tpl = re.sub(r"<title>.*?</title>", f"<title>{esc_title} | KrishnaVibez</title>", tpl, count=1, flags=re.S)
    tpl = re.sub(r'(<meta\s+name="description"\s+content=")[^"]*(")', rf'\g<1>{esc_desc}\2', tpl, count=1)
    tpl = re.sub(r'(<meta\s+property="og:title"\s+content=")[^"]*(")', rf'\g<1>{esc_title}\2', tpl, count=1)
    tpl = re.sub(r'(<meta\s+property="og:description"\s+content=")[^"]*(")', rf'\g<1>{esc_desc}\2', tpl, count=1)
    tpl = re.sub(r'(<meta\s+name="twitter:title"\s+content=")[^"]*(")', rf'\g<1>{esc_title}\2', tpl, count=1)
    tpl = re.sub(r'(<meta\s+name="twitter:description"\s+content=")[^"]*(")', rf'\g<1>{esc_desc}\2', tpl, count=1)

    tpl = re.sub(
        r'(<header class="articles-hero">.*?<h1>).*?(</h1>.*?<p>).*?(</p>.*?</header>)',
        rf'\g<1>{esc_title}\2{html.escape(hero_subtitle)}\3',
        tpl, count=1, flags=re.S,
    )
    tpl = re.sub(r'(<div class="article-badge">).*?(</div>)', rf'\g<1>{html.escape(badge)}\2', tpl, count=1, flags=re.S)
    tpl = re.sub(r'(<h1 class="article-title">).*?(</h1>)', rf'\g<1>{esc_title}\2', tpl, count=1, flags=re.S)
    tpl = re.sub(
        r'(<div class="meta-bar">).*?(</div>)',
        rf'\g<1><span>✍️ KrishnaVibez</span><span>📅 {html.escape(date_str)}</span><span>⏱️ {html.escape(read_time)}</span><span id="kv-views-count-top" class="views-badge">👁️ —</span>\2',
        tpl, count=1, flags=re.S,
    )

    if toc_items:
        lis = "".join(f'<li><a href="#{html.escape(i["id"])}">{html.escape(i["label"])}</a></li>' for i in toc_items)
        tpl = re.sub(r'(<div class="toc-card">.*?<ul>).*?(</ul>.*?</div>)', rf'\g<1>{lis}\2', tpl, count=1, flags=re.S)

    tpl = re.sub(
        r'(<article class="article-content">).*?(</article>)',
        rf'\g<1>\n{sections_html}\n\2',
        tpl, count=1, flags=re.S,
    )

    # Nested article routes require root-relative brand assets.
    tpl = tpl.replace('src="assets/logo.png"', 'src="/assets/logo.png"').replace('src="assets/logo-80.png"', 'src="/assets/logo-80.png"')
    verify_banner_contract(tpl)
    out_path = os.path.join(ARTICLES_DIR, f"{slug}.html")
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(tpl)
    print(f"Built {out_path}")


if __name__ == "__main__":
    main()
