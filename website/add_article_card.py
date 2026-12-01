#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
add_article_card.py — हर नए लेख का कार्ड दोनों लिस्टिंग पेजों में जोड़ने वाला साझा टूल।

क्या करता है:
  1. website/public/articles.html के ग्रिड में सबसे ऊपर नया कार्ड जोड़ता है।
  2. website/public/index.html (होमपेज) के ग्रिड में भी वही कार्ड जोड़ता है।
  3. website/public/articles-sitemap.xml में URL जोड़ता है (डुप्लीकेट नहीं)।
  4. website/public/rss.xml में नया <item> जोड़ता है (डुप्लीकेट नहीं)।

सुरक्षित है: जिस पेज में slug पहले से हो, उसे छोड़ देता है। बार-बार चलाया जा सकता है।

उदाहरण:
  python3 website/add_article_card.py \
    --slug radha-krishna-divya-prem-aur-vasana-ka-antar \
    --title "राधा-कृष्ण का निस्वार्थ प्रेम: वासना और दिव्य प्रेम का अंतर" \
    --summary "वासना 'मुझे चाहिए' कहती है, प्रेम 'तुम प्रसन्न रहो' कहता है।" \
    --tag "राधा-कृष्ण प्रेम" \
    --image /images/articles/radha-vasana-viral-hero.jpg \
    --read-time "12 मिनट पठन"
"""

import argparse
import html
import os
import re
from datetime import datetime, timedelta, timezone

IST = timezone(timedelta(hours=5, minutes=30))
REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PUBLIC_DIR = os.path.join(REPO_ROOT, "website", "public")

PAGE_FILES = [
    os.path.join(PUBLIC_DIR, "index.html"),
    os.path.join(PUBLIC_DIR, "articles.html"),
]
SITEMAP_FILE = os.path.join(PUBLIC_DIR, "articles-sitemap.xml")
RSS_FILE = os.path.join(PUBLIC_DIR, "rss.xml")
BASE_URL = "https://krishnavibez.in"

GRID_RE = re.compile(
    r'<main[^>]*class="[^"]*articles-grid[^"]*"[^>]*>|<div[^>]*class="articles-grid"[^>]*>',
    re.IGNORECASE,
)


def build_card(slug, title, summary, tag, image, read_time):
    esc_title = html.escape(title, quote=True)
    esc_summary = html.escape(summary, quote=False)
    esc_tag = html.escape(tag, quote=False)
    esc_read = html.escape(read_time, quote=False)
    esc_image = html.escape(image, quote=True)
    return f"""
    <!-- Article: {esc_title} -->
    <article class="article-card">
      <div style="margin: -24px -24px 16px -24px; overflow: hidden; border-radius: 14px 14px 0 0;">
        <a href="/articles/{slug}">
          <img src="{esc_image}" alt="{esc_title}" style="width: 100%; height: auto; max-height: 220px; object-fit: cover; display: block;" loading="lazy" width="600" height="338">
        </a>
      </div>
      <div class="article-top">
        <span class="article-tag">{esc_tag}</span>
        <span class="article-read-time">{esc_read}</span>
      </div>
      <h2 class="article-title"><a href="/articles/{slug}" style="color: inherit; text-decoration: none;">{esc_title}</a></h2>
      <p class="article-summary">{esc_summary}</p>
      <div class="article-footer">
        <span class="article-author">लेखक: Krishna Vibez</span>
        <a href="/articles/{slug}" class="read-more-btn" style="text-decoration: none; padding: 6px 14px; border-radius: 6px; font-weight: 700; background: var(--gold-gradient, #ffaa00); color: #000;">पूरा लेख पढ़ें</a>
      </div>
    </article>
"""


def add_card_to_page(path, slug, card_html):
    if not os.path.exists(path):
        return f"SKIP (missing): {os.path.relpath(path, REPO_ROOT)}"
    with open(path, "r", encoding="utf-8") as f:
        page = f.read()
    if f"/articles/{slug}" in page:
        return f"SKIP (already there): {os.path.relpath(path, REPO_ROOT)}"
    match = GRID_RE.search(page)
    if not match:
        return f"FAIL (grid not found): {os.path.relpath(path, REPO_ROOT)}"
    page = page[: match.end()] + "\n" + card_html + page[match.end():]
    with open(path, "w", encoding="utf-8") as f:
        f.write(page)
    return f"ADDED: {os.path.relpath(path, REPO_ROOT)}"


def add_to_sitemap(slug, today):
    if not os.path.exists(SITEMAP_FILE):
        return "SKIP (missing): articles-sitemap.xml"
    with open(SITEMAP_FILE, "r", encoding="utf-8") as f:
        xml = f.read()
    if f"/articles/{slug}" in xml:
        return "SKIP (already there): articles-sitemap.xml"
    entry = f"""  <url>
    <loc>{BASE_URL}/articles/{slug}</loc>
    <lastmod>{today}</lastmod>
    <changefreq>weekly</changefreq>
    <priority>0.95</priority>
  </url>
"""
    xml = xml.replace("</urlset>", entry + "</urlset>")
    with open(SITEMAP_FILE, "w", encoding="utf-8") as f:
        f.write(xml)
    return "ADDED: articles-sitemap.xml"


def rss_date(now_ist):
    return now_ist.strftime("%a, %d %b %Y %H:%M:%S +0530")


def add_to_rss(slug, title, summary, tag, image, now_ist):
    if not os.path.exists(RSS_FILE):
        return "SKIP (missing): rss.xml"
    with open(RSS_FILE, "r", encoding="utf-8") as f:
        rss = f.read()
    if f"/articles/{slug}" in rss:
        return "SKIP (already there): rss.xml"

    item = f"""    <item>
      <title>{html.escape(title, quote=False)}</title>
      <link>{BASE_URL}/articles/{slug}</link>
      <guid isPermaLink="true">{BASE_URL}/articles/{slug}</guid>
      <pubDate>{rss_date(now_ist)}</pubDate>
      <dc:creator>Paresh Padsala (Krishna Vibez)</dc:creator>
      <category>{html.escape(tag, quote=False)}</category>
      <description><![CDATA[{summary}]]></description>
      <enclosure url="{BASE_URL}{image}" type="image/jpeg" />
      <media:content url="{BASE_URL}{image}" medium="image" width="1200" height="675" />
    </item>

"""
    # नया item सबसे ऊपर दिखे — पहले मौजूद <item> से पहले डालें
    if "<item>" in rss:
        rss = rss.replace("<item>", item + "<item>", 1)
    else:
        rss = rss.replace("</channel>", item + "</channel>")
    rss = re.sub(
        r"<lastBuildDate>.*?</lastBuildDate>",
        f"<lastBuildDate>{rss_date(now_ist)}</lastBuildDate>",
        rss,
        count=1,
    )
    with open(RSS_FILE, "w", encoding="utf-8") as f:
        f.write(rss)
    return "ADDED: rss.xml"


def main():
    ap = argparse.ArgumentParser(description="Add an article card to both listing pages, sitemap and RSS.")
    ap.add_argument("--slug", required=True, help="Article slug without .html")
    ap.add_argument("--title", required=True, help="Article title (Hindi)")
    ap.add_argument("--summary", required=True, help="Short summary for the card")
    ap.add_argument("--tag", default="गीता ज्ञान", help="Category tag")
    ap.add_argument("--image", required=True, help="Image path, e.g. /images/articles/foo.jpg")
    ap.add_argument("--read-time", default="8 मिनट पठन", help="Read time label")
    ap.add_argument("--no-rss", action="store_true", help="Do not touch rss.xml")
    ap.add_argument("--no-sitemap", action="store_true", help="Do not touch articles-sitemap.xml")
    args = ap.parse_args()

    slug = args.slug.strip().removesuffix(".html")
    now_ist = datetime.now(IST)
    today = now_ist.strftime("%Y-%m-%d")

    card = build_card(slug, args.title, args.summary, args.tag, args.image, args.read_time)

    print(f"Article: {slug}")
    for page in PAGE_FILES:
        print(" ", add_card_to_page(page, slug, card))
    if not args.no_sitemap:
        print(" ", add_to_sitemap(slug, today))
    if not args.no_rss:
        print(" ", add_to_rss(slug, args.title, args.summary, args.tag, args.image, now_ist))


if __name__ == "__main__":
    main()
