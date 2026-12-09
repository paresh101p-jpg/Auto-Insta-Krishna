#!/usr/bin/env python3
"""List all already-published article slugs in website/public/articles/ (0 LLM tokens)."""
import os
import re

BASE = os.path.dirname(os.path.abspath(__file__))
ARTICLES_DIR = os.path.join(BASE, "public", "articles")

slugs = set()
if os.path.isdir(ARTICLES_DIR):
    for fn in os.listdir(ARTICLES_DIR):
        if fn.endswith(".html"):
            slugs.add(fn[:-5])

for extra in ("public/index.html", "public/articles.html", "public/articles-sitemap.xml", "articles-sitemap.xml"):
    p = os.path.join(BASE, extra)
    if os.path.isfile(p):
        with open(p, "r", encoding="utf-8", errors="ignore") as f:
            for m in re.findall(r"/articles/([a-z0-9-]+)", f.read()):
                slugs.add(m)

print(f"Published count: {len(slugs)}")
for s in sorted(slugs):
    print(s)
