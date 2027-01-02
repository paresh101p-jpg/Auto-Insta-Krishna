# -*- coding: utf-8 -*-
"""
Autonomous Daily Trending Spiritual Article Engine for Krishna Vibez (krishnavibez.in)
- Runs daily at 7:00 AM IST
- Finds today's top trending/timely topic (Hindu calendar, tithi, festival, or deep Bhagavad Gita wisdom)
- Researches & writes 100% original, plagiarism-free 2200-2500+ words SEO pillar article
- Injects Schema.org JSON-LD (Article, FAQPage, Breadcrumb), TOC, 1200x675 HD visuals
- Updates website/public/articles/{slug}.html, articles.html, articles-sitemap.xml, rss.xml
- Auto-deploys to Firebase Hosting
- Auto-posts clickable rich link to Facebook Page (Krishna Vibez: 1808917602588221)
"""

import os
import sys
import re
import html
import urllib.parse
import json
import time
import requests
from datetime import datetime, timezone, timedelta
from google import genai
from pathlib import Path
import shutil
import tempfile
from future_article_guard import (REFERENCES, inventory, validate_topic, validate_fragment,
                                  reviewed_reference, stamp_page, verify_page, validate_feeds,
                                  publish_files, eligible_calendar, calendar_reference)
from article_editorial_quality import (DAILY_HEROES, CHECKS, verified_daily_hero, review_record,
                                      read_minutes, verify_page_metadata)

if sys.stdout and hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if sys.stderr and hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

_IST = timezone(timedelta(hours=5, minutes=30))

# ----------------- Configuration & Paths -----------------
REPO_ROOT = os.path.dirname(os.path.abspath(__file__))
WEBSITE_DIR = os.path.join(REPO_ROOT, "website")
PUBLIC_DIR = os.path.join(WEBSITE_DIR, "public")
ARTICLES_DIR = os.path.join(PUBLIC_DIR, "articles")
ARTICLES_INDEX_FILE = os.path.join(PUBLIC_DIR, "articles.html")
HOMEPAGE_FILE = os.path.join(PUBLIC_DIR, "index.html")
LISTING_PAGES = [HOMEPAGE_FILE, ARTICLES_INDEX_FILE]
SITEMAP_FILE = os.path.join(PUBLIC_DIR, "articles-sitemap.xml")
RSS_FILE = os.path.join(PUBLIC_DIR, "rss.xml")
HISTORY_FILE = os.path.join(REPO_ROOT, "shared_articles_history.json")

# Environment & Credentials
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY")
if not GEMINI_API_KEY:
    gk_file = os.path.join(REPO_ROOT, "gemini_key.txt")
    if os.path.exists(gk_file):
        try:
            with open(gk_file, "r", encoding="utf-8") as f:
                GEMINI_API_KEY = f.read().strip()
        except Exception:
            pass

FB_PAGE_ID = os.environ.get("FB_PAGE_ID", "1808917602588221")
FB_ACCESS_TOKEN = os.environ.get("FB_ACCESS_TOKEN")
if not FB_ACCESS_TOKEN:
    tf_file = os.path.join(REPO_ROOT, "fb_permanent_token.txt")
    if os.path.exists(tf_file):
        try:
            with open(tf_file, "r", encoding="utf-8") as f:
                FB_ACCESS_TOKEN = f.read().strip()
        except Exception:
            pass

# Daily articles use only reviewed owner-project local illustrations by source ID.

def get_existing_slugs():
    slugs = set()
    if os.path.exists(ARTICLES_DIR):
        for f in os.listdir(ARTICLES_DIR):
            if f.endswith(".html"):
                slugs.add(f[:-5])
    if os.path.exists(HISTORY_FILE):
        try:
            with open(HISTORY_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                for item in data:
                    if "slug" in item:
                        slugs.add(item["slug"])
        except Exception:
            pass
    return list(slugs)

def call_gemini(prompt, system_instruction=""):
    """Only the existing Gemini provider; bounded calls and fail closed on quota."""
    client = genai.Client(api_key=GEMINI_API_KEY)
    last_err = None
    for m in ("gemini-3.5-flash", "gemini-3.5-flash-lite", "gemini-3.6-flash"):
        try:
            config = {"system_instruction": system_instruction} if system_instruction else None
            res = client.models.generate_content(model=m, contents=prompt, config=config)
            if res and res.text:
                return res.text.strip()
        except Exception as e:
            last_err = e
            err = str(e)
            if "429" in err or "RESOURCE_EXHAUSTED" in err or "quota" in err.lower():
                raise RuntimeError("Gemini free quota exhausted; no publication") from e
            print(f"[Model Notice] {m} unavailable; at most three existing-model calls per stage.")
    raise RuntimeError("No Gemini output; no publication") from last_err


def determine_today_topic():
    existing = inventory(ARTICLES_DIR)
    # A reviewed current-region exact-day calendar entry may support timely topics.
    # Otherwise the trusted source registry falls back to evergreen Gita themes.
    calendar = {key:value for key,value in eligible_calendar().items() if key in DAILY_HEROES}
    prompt = f"""Choose one fresh Hindi devotional/practical-life topic whose precise reader question and practical promise differ from existing titles and slugs. Avoid generic रहस्य, चमत्कारी, गारंटी, अचूक, repeated ritual guides or sensational titles. Write natural conversational Hindi without pretending to be a human expert. Use neutral practical reflection where a wider scripture claim cannot be verified. Prefer a timely festival only if a verified calendar source ID is available; otherwise choose evergreen Gita reflection. Do not supply any date/tithi/timing itself; exact current-region date evidence is inserted by code. No health guarantee. Do not claim live research or fabricate citations, quotes or numbered verses. Existing article slugs: {json.dumps([x[0] for x in existing], ensure_ascii=False)}. Select only source_id from {json.dumps({**{k:v[1] for k,v in REFERENCES.items()},**{k:v["topic_terms"] for k,v in calendar.items()}},ensure_ascii=False)}. Return only JSON with exact keys slug, title, category, meta_desc, keywords, hook, theme_outline, source_id. Slug lower ASCII words separated by hyphens; no dates or duplicate themes. Category must be one of गीता ज्ञान | जीवन प्रबंधन | कर्म योग | भक्ति एवं ध्यान, or महापर्व विशेषांक only for reviewed calendar source. Title 10-140 chars, description 50-200. Metadata plain text with no tags or ASCII quotes/ampersands/control characters. Explain practical reflections, not exact scripture. If no unique topic, return no result."""
    raw = call_gemini(prompt)
    clean = re.sub(r"^```json\s*|\s*```$", "", raw.strip())
    return validate_topic(json.loads(clean), existing, calendar)


def generate_full_article_content(topic_meta, hero_record):
    calendar=eligible_calendar()
    evidence=calendar.get(topic_meta["source_id"])
    if topic_meta["source_id"] not in REFERENCES and not evidence: raise ValueError("Calendar evidence expired or unavailable")
    theme=evidence["topic_terms"] if evidence else REFERENCES[topic_meta["source_id"]][1]
    prompt = f"""Write a useful, original Hindi devotional/practical-life article (at least 650 meaningful words, target 1200-2000 only if warranted) on {topic_meta['title']}. Reference theme: {theme}. A timely festival topic is permitted only for these reviewed theme terms; no date/tithi timing assertions, as exact date and regional source are inserted by code. This is a reflective interpretation, not literal scripture translation or medical advice. Do not quote scripture, invent citations, cite numbered verses, dates, calendars, festivals, timings, or claim cures/guarantees. Source link is added by code; do not add any URLs or links. Output only balanced HTML fragment, one section class=article-content, h2/h3/p/strong/em/ol/ul/li/div/span/br/hr allowed. No scripts, style, event attributes, images, iframe, SVG, blockquote, comments, extra documents, or anchor tags; class only article-content, faq-item, article-callout. At least 3 substantive h2 and 8 paragraphs; avoid repetitive filler. When using section numbering, label it as article sections, not scripture chapters. Answer the exact reader question early. Vary the structure and sentence rhythm for this particular topic: a concrete everyday example, a useful practice, thoughtful limitations and only genuinely relevant questions. Avoid repetitive stock phrases, inflated benefits and invented first-person experience. Attribute the reviewed Gita theme as reflection, never a promise of results or medical care."""
    content_html = call_gemini(prompt)
    content_html = re.sub(r"^```html\s*|\s*```$", "", content_html.strip())
    validate_fragment(content_html,evidence=evidence)
    # Separate editorial pass using the same bounded existing provider (no new paid model).
    source_url=evidence['source_url'] if evidence else REFERENCES[topic_meta['source_id']][0]
    critique_prompt = f"""Independently critique this proposed Hindi article against only the supplied reviewed theme and source, not a claim you browsed it. Reader question: {topic_meta['title']}. Reviewed reference: {source_url}; theme: {theme}. Proposed source-matched, already reviewed illustration description: {hero_record['alt']}. Assess relevance to that description only; do not claim to have seen an image. Check source accuracy/limited reflection, natural non-formulaic Hindi, distinct intent, concrete usefulness, no medical or miracle guarantee, relevance to the selected source illustration. If factual/safety/misleading or substantial editorial problems remain, return revise. Do not pretend to be a human reviewer or to have verified external sources. Return only JSON with verdict pass or revise, checks exactly {json.dumps(sorted(CHECKS))}, and concrete notes about this article. ARTICLE: {content_html}"""
    raw_review=call_gemini(critique_prompt)
    review=json.loads(re.sub(r"^\x60\x60\x60json\s*|\s*\x60\x60\x60$", "", raw_review.strip()))
    review['method']='separate_editor_pass'
    review_record(review,{'separate_editor_pass'})
    content_html = add_toc_anchor_ids(content_html)
    content_html = add_affiliate_links(content_html)
    content_html += calendar_reference(evidence) if evidence else reviewed_reference(topic_meta['source_id'])
    return validate_fragment(content_html, final=True,evidence=evidence), review

def add_toc_anchor_ids(content_html: str) -> str:
    """Every actual future heading gets one code-generated matching TOC target."""
    count=0
    def anchor(m):
        nonlocal count
        count+=1
        return '<h2 id="article-part-'+str(count)+'">'+m[1]+'</h2>'
    return re.sub(r"<h2>(.*?)</h2>",anchor,content_html,flags=re.S)


def make_seo_title(title: str, max_total: int = 62) -> str:
    """SERP-safe title with brand suffix; the visible H1 keeps the full title."""
    suffix = " — Krishna Vibez"
    core = re.sub(r"\s+", " ", str(title or "")).strip()
    colon = core.find(":")
    if 20 < colon < len(core) - 3:
        core = core[:colon].strip()
    budget = max(20, max_total - len(suffix))
    if len(core) > budget:
        core = core[:budget]
        cuts = [core.rfind(ch) for ch in (" ", "।", "?", "…", "-", "–")]
        cut = max(cuts)
        if cut > 18:
            core = core[:cut]
        core = core.rstrip(" \t:;,।…–-") + "…"
    return core + suffix


AMAZON_AFFILIATE_TAG = "krishnavibezweb-21"
AFFILIATE_KEYWORDS_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "affiliate_keywords.json")


def load_affiliate_keywords():
    try:
        with open(AFFILIATE_KEYWORDS_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, dict):
            return {str(k): str(v) for k, v in data.items()}
    except Exception:
        pass
    return {
        "Bhagavad Gita": "Bhagavad+Gita",
        "meditation": "meditation+mat",
        "Krishna flute": "Krishna+flute",
        "spiritual book": "spiritual+book",
        "incense": "incense+sticks",
        "rudraksha": "rudraksha+mala",
        "tulsi mala": "tulsi+mala",
        "diya": "brass+diya",
        "agarbatti": "agarbatti",
        "yoga mat": "yoga+mat",
        "spiritual journal": "spiritual+journal",
        "Gita as it is": "Bhagavad+Gita+As+It+Is",
        "Radha Krishna": "Radha+Krishna+idol",
        "peacock feather": "peacock+feather",
        "brass diya": "brass+diya",
        "copper water bottle": "copper+water+bottle",
        "ayurvedic": "ayurvedic+products",
        "sandalwood": "sandalwood+incense",
        "temple decor": "temple+decor",
        "wallpaper frame": "wallpaper+frame",
        "Bhagavad Gita Hindi": "Bhagavad+Gita+Hindi",
        "Krishna statue": "Krishna+statue",
        "meditation cushion": "meditation+cushion",
        "prayer beads": "prayer+beads",
        "spiritual decor": "spiritual+decor",
    }


AMAZON_AFFILIATE_KEYWORDS = load_affiliate_keywords()


def add_affiliate_links(content_html: str, max_links: int = 2) -> str:
    if AMAZON_AFFILIATE_TAG in content_html:
        return content_html
    inserted = 0

    def replace_once(match: re.Match[str]) -> str:
        nonlocal inserted
        if inserted >= max_links:
            return match.group(0)
        inserted += 1
        keyword = match.group(0)
        query = AMAZON_AFFILIATE_KEYWORDS.get(keyword, keyword.replace(" ", "+"))
        return (
            f'<a href="https://www.amazon.in/s?k={query}&tag={AMAZON_AFFILIATE_TAG}" '
            f'target="_blank" rel="noopener sponsored">{keyword}</a> (Affiliate link)'
        )

    for keyword in AMAZON_AFFILIATE_KEYWORDS:
        if inserted >= max_links:
            break
        pattern = re.compile(
            r"(?<![A-Za-z0-9>])" + re.escape(keyword) + r"(?![A-Za-z0-9<])",
            re.IGNORECASE,
        )
        content_html = pattern.sub(replace_once, content_html, count=1)
    return content_html


def build_complete_article_page(topic_meta, content_html, hero_record):
    slug = topic_meta["slug"]
    title = topic_meta["title"]
    seo_title = title + ' — Krishna Vibez'
    safe_title = html.escape(title, quote=True)
    _qt = re.sub(r"[|:।!?]+.*$", "", title).strip()
    _qt = " ".join(_qt.split()[:7])
    amazon_query = urllib.parse.quote_plus(_qt)
    category = topic_meta["category"]
    meta_desc = topic_meta["meta_desc"]
    keywords = topic_meta["keywords"]
    canonical_url = f"https://krishnavibez.in/articles/{slug}"
    now_ist = datetime.now(_IST)
    date_iso = now_ist.isoformat()
    display_date = now_ist.strftime("%d-%m-%Y")

    hero_img = hero_record['url']
    hero_alt = html.escape(hero_record['alt'],quote=True)
    minutes = read_minutes(content_html)
    items=re.findall(r'<h2 id="(article-part-[0-9]+)">(.*?)</h2>',content_html,re.S)
    toc=''.join('<li><a href="#'+ident+'">'+html.escape(re.sub('<[^>]+>','',heading).strip())+'</a></li>' for ident,heading in items)
    if not toc: raise ValueError('Future article has no actual TOC headings')

    # Extract FAQs for FAQPage Schema
    faq_matches = re.findall(r"<h3>(.*?)</h3>\s*<p>(.*?)</p>", content_html)
    faq_schema_items = []
    for q, a in faq_matches[:5]:
        clean_q = re.sub(r"<[^>]+>", "", q).strip()
        clean_a = re.sub(r"<[^>]+>", "", a).strip()
        if "?" in clean_q or "प्रश्न" in clean_q or "क्या" in clean_q or "कैसे" in clean_q or "क्यों" in clean_q:
            faq_schema_items.append({
                "@type": "Question",
                "name": clean_q,
                "acceptedAnswer": {
                    "@type": "Answer",
                    "text": clean_a
                }
            })

    schema_graph = [
        {
            "@type": "Article",
            "@id": f"{canonical_url}#article",
            "isPartOf": {
                "@type": "WebSite",
                "@id": "https://krishnavibez.in/#website",
                "url": "https://krishnavibez.in/",
                "name": "Krishna Vibez",
                "description": "श्री कृष्ण सुविचार, भगवद्गीता सार, 4K HD वॉलपेपर & स्टेटस"
            },
            "headline": title,
            "description": meta_desc,
            "image": hero_img,
            "datePublished": date_iso,
            "dateModified": date_iso,
            "inLanguage": "hi-IN",
            "mainEntityOfPage": canonical_url,
            "author": {
                "@type": "Person",
                "name": "परेश पडसाला (Krishna Vibez)",
                "url": "https://krishnavibez.in/about"
            },
            "publisher": {
                "@type": "Organization",
                "name": "Krishna Vibez",
                "url": "https://krishnavibez.in/",
                "logo": {
                    "@type": "ImageObject",
                    "url": "https://krishnavibez.in/assets/logo.png"
                }
            }
        },
        {
            "@type": "BreadcrumbList",
            "@id": f"{canonical_url}#breadcrumb",
            "itemListElement": [
                {
                    "@type": "ListItem",
                    "position": 1,
                    "name": "होम",
                    "item": "https://krishnavibez.in/"
                },
                {
                    "@type": "ListItem",
                    "position": 2,
                    "name": "आर्टिकल्स",
                    "item": "https://krishnavibez.in/articles"
                },
                {
                    "@type": "ListItem",
                    "position": 3,
                    "name": title,
                    "item": canonical_url
                }
            ]
        }
    ]

    if faq_schema_items:
        schema_graph.append({
            "@type": "FAQPage",
            "@id": f"{canonical_url}#faq",
            "mainEntity": faq_schema_items
        })

    json_ld_str = json.dumps({"@context": "https://schema.org", "@graph": schema_graph}, ensure_ascii=False, indent=2)

    affiliate_disclosure = ""
    if AMAZON_AFFILIATE_TAG in content_html:
        affiliate_disclosure = '''
    <div class="affiliate-disclosure" style="margin:24px 0; padding:12px 16px; border:1px solid rgba(245,197,66,0.25); border-radius:12px; color:var(--text-muted); font-size:0.95rem;">
      Disclosure: As an Amazon Associate, krishnavibez.in earns from qualifying purchases. (Affiliate links)
    </div>'''

    page_html = f"""<!DOCTYPE html>
<html lang="hi">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{seo_title}</title>
  <meta name="description" content="{meta_desc}">
  <meta name="keywords" content="{keywords}">
  <meta name="author" content="परेश पडसाला (Krishna Vibez)">
  <link rel="canonical" href="{canonical_url}">

  <!-- Open Graph / WhatsApp / Facebook Rich Preview -->
  <meta property="og:site_name" content="Krishna Vibez">
  <meta property="og:type" content="article">
  <meta property="og:url" content="{canonical_url}">
  <meta property="og:title" content="{safe_title}">
  <meta property="og:description" content="{meta_desc}">
  <meta property="og:image" content="{hero_img}">
  <meta property="og:image:width" content="1200">
  <meta property="og:image:height" content="675">
  <meta property="og:locale" content="hi_IN">

  <!-- Twitter Cards -->
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:title" content="{safe_title}">
  <meta name="twitter:description" content="{meta_desc}">
  <meta name="twitter:image" content="{hero_img}">

  <!-- Robots Directives (Google Discover Optimized) -->
  <meta name="robots" content="index, follow, max-image-preview:large, max-snippet:-1, max-video-preview:-1">
  <meta name="googlebot" content="index, follow, max-image-preview:large">

  <!-- Favicon -->
  <link rel="icon" href="/favicon.ico" sizes="any">
  <link rel="icon" type="image/png" sizes="192x192" href="/favicon-192.png">
  <link rel="apple-touch-icon" href="/favicon-192.png">


  <!-- Google tag (gtag.js) - Google Analytics 4 -->
  <script async src="https://www.googletagmanager.com/gtag/js?id=G-M7W6128K1Z"></script>
  <script>
    window.dataLayer = window.dataLayer || [];
    function gtag(){{dataLayer.push(arguments);}}
    gtag('js', new Date());
    gtag('config', 'G-M7W6128K1Z');
  </script>

  <!-- Schema.org JSON-LD -->
  <script type="application/ld+json">
{json_ld_str}
  </script>

<link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Cinzel+Decorative:wght@700;900&family=Cinzel:wght@500;700;800&family=Noto+Sans+Devanagari:wght@400;500;600;700;800&family=Outfit:wght@300;400;500;600;700&display=swap" media="print" onload="this.media='all'"><noscript><link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Cinzel+Decorative:wght@700;900&family=Cinzel:wght@500;700;800&family=Noto+Sans+Devanagari:wght@400;500;600;700;800&family=Outfit:wght@300;400;500;600;700&display=swap"></noscript>
    <link rel="stylesheet" href="../css/style.css?v=4.6">
  <style>
    /* Hallmark · genre: spiritual · theme: luxury-dark · redesign: full */
    html, body {{
      overflow-x: clip;
    }}
    :root {{
      --gold-primary: #f5c542;
      --gold-dark: #b8860b;
      --bg-dark: #080b11;
      --bg-card: #0d1117;
      --text-main: #f0f6fc;
      --text-muted: #8b949e;
      --text-silver: #c9d1d9;
      --text-light: #e6edf3;
      --text-pure: #f6f9fc;
      --border-subtle: #21262d;
      --color-wa: #25d366;
      --color-fb: #1877f2;
      --color-tg: #229ed9;
    }}
    body {{
      background: var(--bg-dark);
      color: var(--text-main);
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
      line-height: 1.85;
      margin: 0;
      padding: 0;
    }}
    .article-wrap {{
      max-width: 860px;
      margin: 0 auto;
      padding: 30px 18px 80px;
    }}
    .article-badge {{
      display: inline-block;
      background: rgba(245, 197, 66, 0.15);
      color: var(--gold-primary);
      border: 1px solid rgba(245, 197, 66, 0.35);
      padding: 4px 14px;
      border-radius: 20px;
      font-size: 0.85rem;
      font-weight: 700;
      margin-bottom: 16px;
      letter-spacing: normal;
    }}
    h1.article-title {{
      font-size: clamp(1.9rem, 3.5vw, 2.7rem);
      line-height: 1.35;
      margin: 0 0 16px 0;
      font-weight: 800;
      background: linear-gradient(135deg, var(--text-pure) 40%, var(--gold-primary) 100%);
      -webkit-background-clip: text;
      -webkit-text-fill-color: transparent;
    }}
    .meta-bar {{
      display: flex;
      align-items: center;
      gap: 16px;
      color: var(--text-muted);
      font-size: 0.9rem;
      margin-bottom: 24px;
      padding-bottom: 16px;
      border-bottom: 1px solid var(--border-subtle);
    }}
    .hero-img-box {{
      width: 100%;
      border-radius: 16px;
      overflow: hidden;
      margin-bottom: 34px;
      border: 1px solid var(--border-subtle);
      box-shadow: 0 12px 35px rgba(0, 0, 0, 0.6);
    }}
    .hero-img-box img {{
      width: 100%;
      height: auto;
      display: block;
      aspect-ratio: 16 / 9;
      object-fit: cover;
    }}
    .toc-card {{
      background: var(--bg-card);
      border: 1px solid rgba(245, 197, 66, 0.25);
      border-radius: 14px;
      padding: 22px 26px;
      margin-bottom: 40px;
    }}
    .toc-card h3 {{
      margin: 0 0 14px 0;
      color: var(--gold-primary);
      font-size: 1.15rem;
    }}
    .toc-card ul {{
      margin: 0;
      padding-left: 22px;
      line-height: 1.9;
    }}
    .toc-card a {{
      color: #58a6ff;
      text-decoration: none;
    }}
    .toc-card a:hover {{
      text-decoration: underline;
    }}
    .article-content h2 {{
      color: var(--gold-primary);
      font-size: 1.7rem;
      margin: 45px 0 18px 0;
      padding-bottom: 10px;
      border-bottom: 1px solid rgba(245, 197, 66, 0.2);
    }}
    .article-content h3 {{
      color: var(--text-light);
      font-size: 1.3rem;
      margin: 28px 0 12px 0;
    }}
    .article-content p {{
      color: var(--text-silver);
      font-size: 1.12rem;
      margin-bottom: 20px;
      text-align: justify;
    }}
    .article-content blockquote {{
      background: rgba(245, 197, 66, 0.08);
      border-left: 4px solid var(--gold-primary);
      padding: 16px 20px;
      margin: 28px 0;
      border-radius: 0 12px 12px 0;
      font-style: italic;
      color: #f0e6d2;
      font-size: 1.15rem;
    }}
    .article-content ol, .article-content ul {{
      color: var(--text-silver);
      font-size: 1.1rem;
      padding-left: 24px;
      margin-bottom: 28px;
    }}
    .article-content li {{
      margin-bottom: 14px;
    }}
    .faq-item {{
      background: var(--bg-card);
      border: 1px solid var(--border-subtle);
      border-radius: 12px;
      padding: 18px 22px;
      margin-bottom: 16px;
    }}
    .faq-item h3 {{
      margin: 0 0 8px 0;
      color: var(--gold-primary);
      font-size: 1.15rem;
    }}
    .share-bar {{
      display: flex;
      gap: 12px;
      margin: 50px 0 30px;
      padding: 20px;
      background: var(--bg-card);
      border-radius: 14px;
      border: 1px solid var(--border-subtle);
      align-items: center;
      flex-wrap: wrap;
    }}
    .share-btn {{
      padding: 10px 18px;
      border-radius: 8px;
      text-decoration: none;
      font-weight: 600;
      font-size: 0.95rem;
      display: inline-flex;
      align-items: center;
      gap: 8px;
    }}
    .share-wa {{ background: var(--color-wa); color: var(--bg-dark); }}
    .share-fb {{ background: var(--color-fb); color: var(--text-pure); }}
    .share-tg {{ background: var(--color-tg); color: var(--text-pure); }}
    .back-home {{
      text-align: center;
      margin-top: 40px;
    }}
    .back-home a {{
      color: var(--gold-primary);
      text-decoration: none;
      font-weight: 700;
      border: 1px solid var(--gold-primary);
      padding: 10px 24px;
      border-radius: 25px;
      display: inline-block;
      transition: transform 0.2s ease, background-color 0.2s ease, color 0.2s ease;
    }}
    .back-home a:hover {{
      background: var(--gold-primary);
      color: var(--bg-dark);
    }}
    a:focus-visible, button:focus-visible {{
      outline: 2px solid var(--gold-primary);
      outline-offset: 2px;
    }}
    a:active, button:active {{
      transform: translateY(1px);
    }}
    @media (prefers-reduced-motion: reduce) {{
      *, *::before, *::after {{
        animation-duration: 0.01ms !important;
        transition-duration: 0.01ms !important;
      }}
    }}
  </style>
</head>
<body>

  <div class="article-wrap">
    <div class="article-badge">🪷 {category}</div>
    <h1 class="article-title">{title}</h1>

    <div class="meta-bar">
      <span>✍️ परेश पडसाला (Krishna Vibez)</span>
      <span>📅 {display_date}</span>
      <span>⏱️ {minutes} मिनट पठन</span>
    </div>

    <div class="hero-img-box">
      <img src="{hero_img}" alt="{hero_alt}" loading="eager" width="1200" height="675" fetchpriority="high">
    </div>

    <p>चित्र: पूर्व प्रकाशित AI-निर्मित भक्तिमय चित्रण</p>
    <div class="toc-card">
      <h3>विषय सूची</h3>
      <ul>{toc}</ul>
    </div>

    <article class="article-content">
      {content_html}
      {affiliate_disclosure}
    </article>


    <div class="amazon-affiliate-cta" style="margin:28px 0;padding:20px 22px;border:1px solid rgba(245,197,66,0.35);border-radius:14px;background:linear-gradient(145deg,rgba(245,197,66,0.10),rgba(255,153,0,0.06));text-align:center;">
      <p style="margin:0 0 12px;font-size:1.05rem;color:#FFD966;font-weight:700;">🛒 "{safe_title}" से जुड़ी पुस्तकें Amazon पर देखें</p>
      <a href="https://www.amazon.in/s?k={amazon_query}+Bhagavad+Gita+Krishna&tag=krishnavibezweb-21" target="_blank" rel="noopener sponsored nofollow" style="display:inline-block;padding:12px 22px;border-radius:10px;background:#FF9900;color:#111 !important;font-weight:800;text-decoration:none !important;">Amazon पर संबंधित पुस्तकें देखें</a>
      <p style="margin:10px 0 0;font-size:0.82rem;color:#b9b9b9;">Affiliate link — खरीदारी पर krishnavibez.in को बिना अतिरिक्त शुल्क कमीशन मिल सकता है।</p>
    </div>
    <div class="share-bar">
      <span style="font-weight:700; color:var(--gold-primary);">इस पावन ज्ञान को अपनों के साथ साझा करें:</span>
      <a class="share-btn share-wa" href="https://api.whatsapp.com/send?text={title}%20-%20{canonical_url}" target="_blank" rel="noopener">WhatsApp</a>
      <a class="share-btn share-fb" href="https://www.facebook.com/sharer/sharer.php?u={canonical_url}" target="_blank" rel="noopener">Facebook</a>
      <a class="share-btn share-tg" href="https://t.me/share/url?url={canonical_url}&text={title}" target="_blank" rel="noopener">Telegram</a>
    </div>

    <div class="back-home">
      <a href="https://krishnavibez.in/articles">← सभी विशेष आध्यात्मिक लेख पढ़ें</a>
    </div>
  </div>

  <div class="ezoic-ad-wrap" style="margin:16px auto;max-width:1200px;text-align:center;"><div id="ezoic-pub-ad-placeholder-118"></div></div>
  <script>window.ezstandalone=window.ezstandalone||{{}};ezstandalone.cmd=ezstandalone.cmd||[];ezstandalone.cmd.push(function(){{var ids=[118,111,112,113,114,115,116,117];var present=ids.filter(function(id){{return document.getElementById('ezoic-pub-ad-placeholder-'+id);}});if(present.length) ezstandalone.showAds.apply(ezstandalone,present);}});</script>
  <script src="/js/mobile-nav.js?v=20261021" defer></script>
  <script src="/js/adblock-notice.js" defer></script>
</body>
</html>"""
    # Inject Ezoic header scripts
    ezoic_head = '''
  <!-- EzoicAds: Privacy Scripts -->
  <script data-cfasync="false" src="https://cmp.gatekeeperconsent.com/min.js"></script>
  <script data-cfasync="false" src="https://the.gatekeeperconsent.com/cmp.min.js"></script>
  <!-- EzoicAds: Header Script -->
  <script async src="//www.ezojs.com/ezoic/sa.min.js"></script>
  <script>window.ezstandalone=window.ezstandalone||{};ezstandalone.cmd=ezstandalone.cmd||[];</script>
  <script src="//ezoicanalytics.com/analytics.js"></script>'''
    if "EzoicAds" not in page_html:
        page_html = page_html.replace("<head>", "<head>" + ezoic_head, 1)
    verify_page_metadata(page_html,title,meta_desc,canonical_url,hero_img,now_ist,[hero_img])
    return page_html, hero_img

def update_articles_index(topic_meta, hero_img, listing_pages=None, minutes=1):
    slug = topic_meta["slug"]
    title = topic_meta["title"]
    category = topic_meta["category"]
    meta_desc = topic_meta["meta_desc"]
    now_ist = datetime.now(_IST)
    display_date = now_ist.strftime("%d-%m-%Y")

    card_html = f"""
    <div class="article-card" style="border-color: rgba(245, 197, 66, 0.4); background: linear-gradient(145deg, rgba(20,24,33,0.95), rgba(13,17,23,0.95));">
      <div>
        <div class="article-top">
          <span class="article-tag" style="background: rgba(245, 197, 66, 0.2);">{category}</span>
          <span class="article-date">📅 {display_date}</span>
        </div>
        <h2 class="article-heading">
          <a href="/articles/{slug}">{title}</a>
        </h2>
        <p class="article-excerpt">{meta_desc[:145]}...</p>
      </div>
      <div class="article-bottom">
        <span class="article-readtime">⏱️ {minutes} मिनट पठन</span>
        <a href="/articles/{slug}" class="article-read-btn">पूरा पढ़ें →</a>
      </div>
    </div>
"""
    # हर नया लेख होमपेज (index.html) और आर्टिकल्स पेज (articles.html) — दोनों में जुड़ना चाहिए।
    grid_re = re.compile(
        r'<main[^>]*class="[^"]*articles-grid[^"]*"[^>]*>|<div[^>]*class="articles-grid"[^>]*>',
        re.IGNORECASE,
    )
    for page_file in (LISTING_PAGES if listing_pages is None else listing_pages):
        if not os.path.exists(page_file):
            continue
        with open(page_file, "r", encoding="utf-8") as f:
            html = f.read()
        if f"/articles/{slug}" in html:
            continue
        match = grid_re.search(html)
        if not match:
            continue
        html = html[: match.end()] + "\n" + card_html + html[match.end():]
        with open(page_file, "w", encoding="utf-8") as f:
            f.write(html)
        print(f"✅ Updated {os.path.basename(page_file)} with new top featured article card.")

def update_sitemap(slug, sitemap_file=None):
    sitemap_file = SITEMAP_FILE if sitemap_file is None else sitemap_file
    if not os.path.exists(sitemap_file):
        return
    today_str = datetime.now(_IST).strftime("%Y-%m-%d")
    new_entry = f"""  <url>
    <loc>https://krishnavibez.in/articles/{slug}</loc>
    <lastmod>{today_str}</lastmod>
    <changefreq>daily</changefreq>
    <priority>0.9</priority>
  </url>
"""
    with open(sitemap_file, "r", encoding="utf-8") as f:
        xml = f.read()
    if f"/articles/{slug}" not in xml:
        xml = xml.replace('</urlset>', new_entry + '</urlset>')
        with open(sitemap_file, "w", encoding="utf-8") as f:
            f.write(xml)
        print("✅ Updated articles-sitemap.xml.")

def update_rss(topic_meta, hero_img, rss_file=None, image_bytes=0):
    rss_file = RSS_FILE if rss_file is None else rss_file
    if not os.path.exists(rss_file):
        return
    slug = topic_meta["slug"]
    title = topic_meta["title"]
    meta_desc = topic_meta["meta_desc"]
    category = topic_meta["category"]
    now_rfc = datetime.now(_IST).strftime("%a, %d %b %Y %H:%M:%S +0530")
    article_url = f"https://krishnavibez.in/articles/{slug}"

    item_xml = f"""    <item>
      <title>{title}</title>
      <link>{article_url}</link>
      <guid isPermaLink="true">{article_url}</guid>
      <pubDate>{now_rfc}</pubDate>
      <dc:creator>परेश पडसाला (Krishna Vibez)</dc:creator>
      <category>{category}</category>
      <description><![CDATA[{meta_desc}]]></description>
      <enclosure url="{hero_img}" type="image/jpeg" length="{image_bytes}" />
      <media:content url="{hero_img}" medium="image" width="1200" height="675" />
    </item>
"""
    with open(rss_file, "r", encoding="utf-8") as f:
        xml = f.read()
    if article_url not in xml:
        # Prepend to channel after <atom:link ... />
        match = re.search(r'(<atom:link[^>]+/>)', xml)
        if match:
            xml = xml[:match.end()] + "\n" + item_xml + xml[match.end():]
        else:
            xml = xml.replace('</channel>', item_xml + '</channel>')
        with open(rss_file, "w", encoding="utf-8") as f:
            f.write(xml)
        print("✅ Updated rss.xml for Google Discover.")

def verify_pending_live():
    """Read-only exact live proof before any discovery or Facebook post."""
    pending = json.loads((Path(REPO_ROOT)/"pending_fb_post.json").read_text(encoding="utf-8"))
    slug = pending["topic_meta"]["slug"]
    url = f"https://krishnavibez.in/articles/{slug}"
    verify_page((Path(ARTICLES_DIR)/f"{slug}.html").read_text(encoding="utf-8"),slug,pending["publish_proof"])
    response = requests.get(url, timeout=20, allow_redirects=False, headers={"Cache-Control":"no-cache"})
    if response.status_code != 200 or response.url != url: raise RuntimeError("Live canonical article not HTTP 200; no discovery or social posts")
    verify_page(response.text,slug,pending["publish_proof"])
    print("PASS: live exact canonical article and publish proof.")
    return pending, url


def verify_and_notify_pending():
    """After exact committed deployment only. No redirect, no proof mismatch."""
    pending, url = verify_pending_live()
    payload={"host":"krishnavibez.in","key":"c8d1979b9a674e2d83b0f51276a71e3d","keyLocation":"https://krishnavibez.in/c8d1979b9a674e2d83b0f51276a71e3d.txt","urlList":["https://krishnavibez.in/","https://krishnavibez.in/articles",url]}
    indexnow = requests.post("https://api.indexnow.org/indexnow",json=payload,timeout=10)
    if indexnow.status_code not in (200,202):raise RuntimeError(f"IndexNow returned HTTP {indexnow.status_code}; no retry")
    print(f"IndexNow accepted HTTP {indexnow.status_code}; not proof of indexing")
    hub=requests.post("https://pubsubhubbub.appspot.com/publish",data={"hub.mode":"publish","hub.url":"https://krishnavibez.in/rss.xml"},timeout=10)
    if not 200<=hub.status_code<300:raise RuntimeError(f"WebSub returned HTTP {hub.status_code}; no retry")
    print("WebSub accepted; regular articles use sitemap/Search Console, not Google Indexing API.")


def post_to_facebook(topic_meta, hero_img):
    slug = topic_meta["slug"]
    title = topic_meta["title"]
    category = topic_meta["category"]
    meta_desc = topic_meta["meta_desc"]
    article_url = f"https://krishnavibez.in/articles/{slug}"

    caption = f"""🪷 {category} — विशेष आध्यात्मिक लेख 🪷

✨ {title}

"{meta_desc}"

भगवान श्री कृष्ण के अमर उपदेश और सनातन ज्ञान के इस अनुपम चिंतन को गहराई से समझने के लिए यह लेख अवश्य पढ़ें।

📖 संपूर्ण विस्तृत लेख पढ़ने के लिए नीचे दिए गए लिंक पर क्लिक करें 👇
🔗 {article_url}

॥ हरे कृष्ण हरे कृष्ण कृष्ण कृष्ण हरे हरे ॥
॥ हरे राम हरे राम राम राम हरे हरे ॥

#KrishnaVibez #BhagavadGita #GitaGyan #SanatanDharma #RadhaKrishna #SpiritualWisdom #KarmaYoga #GeetaSaar"""

    print(f"\n[Facebook Auto-Post] Posting to Krishna Vibez Page ({FB_PAGE_ID})...")
    url = f"https://graph.facebook.com/v20.0/{FB_PAGE_ID}/feed"
    payload = {
        "message": caption,
        "link": article_url,
        "access_token": FB_ACCESS_TOKEN
    }
    try:
        resp = requests.post(url, data=payload, timeout=30)
        data = resp.json()
        if resp.status_code == 200 and "id" in data:
            post_id = data["id"]
            print(f"✅ SUCCESS! Article posted to Krishna Vibez Facebook Page. Post ID: {post_id}")

            # Record in history
            hist = []
            if os.path.exists(HISTORY_FILE):
                try:
                    with open(HISTORY_FILE, "r", encoding="utf-8") as f:
                        hist = json.load(f)
                except Exception:
                    hist = []
            hist.append({
                "slug": slug,
                "title": title,
                "posted_at": datetime.now(_IST).isoformat(),
                "fb_post_id": post_id
            })
            with open(HISTORY_FILE, "w", encoding="utf-8") as f:
                json.dump(hist, f, indent=2, ensure_ascii=False)
            return True, post_id
        else:
            print(f"❌ Facebook Post Failed: {data}")
            return False, data
    except Exception as e:
        print(f"❌ Facebook Post Exception: {e}")
        return False, str(e)

def run_pipeline():
    """Prepare future article and all discovery files locally; no publishing calls."""
    pending_path=Path(REPO_ROOT)/"pending_fb_post.json"
    if pending_path.exists():raise RuntimeError("Previous deferred article still pending; do not overwrite or double-post")
    topic_meta=determine_today_topic()
    slug=topic_meta["slug"]
    target=Path(ARTICLES_DIR)/f"{slug}.html"
    if target.exists():raise RuntimeError("Refusing to overwrite any existing article")
    hero_record=verified_daily_hero(topic_meta['source_id'],PUBLIC_DIR)
    content_html,review=generate_full_article_content(topic_meta,hero_record)
    page,hero=build_complete_article_page(topic_meta,content_html,hero_record)
    page,proof=stamp_page(page,slug)
    sources={"index.html":Path(HOMEPAGE_FILE),"articles.html":Path(ARTICLES_INDEX_FILE),"articles-sitemap.xml":Path(SITEMAP_FILE),"rss.xml":Path(RSS_FILE)}
    originals={name:p.read_bytes() for name,p in sources.items()}
    with tempfile.TemporaryDirectory(prefix="kv-article-review-") as temp:
        temp=Path(temp)
        for name,b in originals.items():(temp/name).write_bytes(b)
        update_articles_index(topic_meta,hero,[str(temp/"index.html"),str(temp/"articles.html")],read_minutes(content_html))
        update_sitemap(slug,str(temp/"articles-sitemap.xml"))
        update_rss(topic_meta,hero,str(temp/"rss.xml"),hero_record['bytes'])
        staged={name:(temp/name).read_bytes() for name in sources}
        validate_feeds(slug,{k:v.decode('utf-8') for k,v in originals.items()},{k:v.decode('utf-8') for k,v in staged.items()})
        # Validate against the actual latest article inventory again before writes.
        validate_topic(topic_meta,inventory(ARTICLES_DIR))
        payload=json.dumps({"topic_meta":topic_meta,"hero_img":hero,"publish_proof":proof,"editorial_review":review,"hero_alt":hero_record["alt"]},ensure_ascii=False,indent=2).encode()
        publish_files({target:page.encode('utf-8'),pending_path:payload},{p:(originals[name],staged[name]) for name,p in sources.items()})
    print(f"Prepared validated article {slug}; commit/deploy/index occur only in checked workflow.")
    return True

if __name__ == "__main__":
    if len(sys.argv)==2 and sys.argv[1]=="--verify-live-and-notify":
        verify_and_notify_pending()
    elif len(sys.argv)==1:
        sys.exit(0 if run_pipeline() else 1)
    else:
        raise SystemExit("Usage: daily_trending_article_engine.py [--verify-live-and-notify]")
