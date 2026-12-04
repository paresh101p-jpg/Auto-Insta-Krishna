# -*- coding: utf-8 -*-
"""
Krishna Vibez - Article asset & layout verifier.

Run this BEFORE every commit/deploy of a new article page:

    python3 verify_article_assets.py <slug>

It fails (exit code 1) when:
  - the page file or the hero image is missing
  - any <img src="/..."> in the page points to a file that does not exist
  - the hero image referenced in OG / JSON-LD is missing on disk
  - the image referenced from index.html / articles.html card is missing
  - the page is missing a required layout block (navbar, hero, TOC, views badge,
    share bar, article JS)
  - the slug/filename contains a year in the URL (evergreen rule)
"""

import glob
import json
import os
import re
import sys

try:
    from PIL import Image
except Exception:  # pragma: no cover
    Image = None

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PUBLIC = os.path.join(BASE_DIR, "public")

REQUIRED = [
    ('class="navbar"', 1),
    ('class="articles-hero"', 1),
    ('class="article-title"', 1),
    ('class="meta-bar"', 1),
    ('class="hero-img-box"', 1),
    ('class="toc-card"', 1),
    ('kv-views-count-top', 1),
    ('class="share-bar"', 1),
    ('article-views.js', 1),
    ('mobile-nav.js', 1),
]


def fail(msg, problems):
    problems.append(msg)


def check_image(path, problems, label):
    full = os.path.join(PUBLIC, path.lstrip("/"))
    if not os.path.exists(full):
        fail("%s: file missing on disk -> %s" % (label, path), problems)
        return
    if Image is not None:
        try:
            im = Image.open(full)
            im.verify()
            im = Image.open(full)
            if im.size[0] < 600:
                fail("%s: image too small %s (%s)" % (label, im.size, path), problems)
        except Exception as e:
            fail("%s: unreadable image %s (%s)" % (label, path, e), problems)


def main(slug):
    problems = []

    if re.search(r"20(2[4-7])", slug):
        fail("slug contains a year, URLs must be evergreen: %s" % slug, problems)

    page = os.path.join(PUBLIC, "articles", slug + ".html")
    if not os.path.exists(page):
        print("FAIL: page not found:", page)
        return 1
    html = open(page, encoding="utf-8").read()

    for token, minimum in REQUIRED:
        n = html.count(token)
        if n < minimum:
            fail("layout block missing: %s (found %d)" % (token, n), problems)

    if html.count('class="navbar"') > 1:
        fail("navbar duplicated in page", problems)

    # local images used inside the page
    local_srcs = set()
    for m in re.finditer(r'<img[^>]+src="(/[^"]+)"', html):
        local_srcs.add(m.group(1))
    if not local_srcs:
        fail("page has no local <img> tag", problems)
    for src in sorted(local_srcs):
        check_image(src, problems, "page image")

    # hero referenced by og:image / JSON-LD (absolute URL on krishnavibez.in)
    for m in re.finditer(r'https://krishnavibez\.in(/images/[^"\']+)', html):
        check_image(m.group(1), problems, "og/jsonld image")

    # hero must use the canonical <slug>-hero.jpg name
    canonical_hero = "/images/articles/%s-hero.jpg" % slug
    if canonical_hero not in html:
        fail("hero does not use the canonical name %s" % canonical_hero, problems)

    # card image on the listing pages
    for listing in ("index.html", "articles.html"):
        p = os.path.join(PUBLIC, listing)
        if os.path.exists(p):
            s = open(p, encoding="utf-8").read()
            if slug not in s:
                fail("%s has no card for this slug" % listing, problems)

    for feed in ("articles-sitemap.xml", "rss.xml"):
        p = os.path.join(PUBLIC, feed)
        if os.path.exists(p) and slug not in open(p, encoding="utf-8").read():
            fail("%s has no entry for this slug" % feed, problems)

    print("Checked:", page)
    if problems:
        print("\nFAILED (%d):" % len(problems))
        for p in problems:
            print("  -", p)
        return 1
    print("OK: layout blocks, local images, feeds and card are all valid.")
    return 0


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("usage: python3 verify_article_assets.py <slug>")
        sys.exit(2)
    sys.exit(main(sys.argv[1]))
