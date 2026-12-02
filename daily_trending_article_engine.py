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
import random
import requests
from datetime import datetime, timezone, timedelta
from google import genai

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

# High-quality, safe, 1200x675+ divine Krishna & sacred aesthetic images pool
HERO_IMAGES_POOL = [
    "https://files.catbox.moe/3g5io2.jpg",
    "https://files.catbox.moe/r6g9mx.png",
    "https://files.catbox.moe/4f3x7k.jpg",
    "https://files.catbox.moe/5m9p1q.jpg",
    "https://files.catbox.moe/8v2b6c.jpg",
    "https://files.catbox.moe/9k4m2w.jpg",
    "https://files.catbox.moe/1d7x8z.jpg",
    "https://files.catbox.moe/2h5n8y.jpg"
]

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
    client = genai.Client(api_key=GEMINI_API_KEY)
    # Priority ordered models: tested high-availability models first, then fallbacks
    models = [
        "gemini-3.5-flash",
        "gemini-3.5-flash-lite",
        "gemini-3.6-flash",
        "gemini-3.1-flash-lite",
        "gemini-3.7-flash",
        "gemini-3.8-flash"
    ]
    last_err = None
    for m in models:
        for attempt in range(1, 4):
            try:
                config = {}
                if system_instruction:
                    config["system_instruction"] = system_instruction
                res = client.models.generate_content(
                    model=m,
                    contents=prompt,
                    config=config if config else None
                )
                if res and res.text:
                    return res.text.strip()
            except Exception as e:
                last_err = e
                err_str = str(e)
                print(f"   [Model Notice] {m} (attempt {attempt}/3) failed: {e}")
                if "503" in err_str or "UNAVAILABLE" in err_str or "429" in err_str or "RESOURCE_EXHAUSTED" in err_str:
                    sleep_sec = 2 * attempt
                    print(f"   [Backoff] Waiting {sleep_sec}s before retry...")
                    time.sleep(sleep_sec)
                else:
                    break
    raise RuntimeError(f"All Gemini models failed to generate content. Last error: {last_err}")

EMERGENCY_FALLBACK_TOPICS = [
    {
        "slug": "bhagavad-gita-overthinking-and-mental-peace",
        "title": "भगवद्गीता और मानसिक शांति: अनचाहे विचारों और ओवरथिंकिंग से हमेशा के लिए मुक्ति",
        "category": "जीवन प्रबंधन",
        "meta_desc": "क्या लगातार विचार आपका चैन छीन रहे हैं? जानिए भगवद्गीता के वे 5 दिव्य सूत्र जो अशांत मन को एकाग्र और शांत बनाते हैं।",
        "keywords": "भगवद्गीता मानसिक शांति, overthinking solution gita, shri krishna mind control, तनाव मुक्ति गीता",
        "hook": "चंचलं हि मनः कृष्ण प्रमाथि बलवद्दृढम् — मन हवा की तरह चंचल है, पर अभ्यास और वैराग्य से वश में होता है।",
        "theme_outline": "भगवद्गीता अध्याय 6 के अनुसार मन की चंचलता, ओवरथिंकिंग, और अशांति को नियंत्रित करने के व्यावहारिक आध्यात्मिक सूत्र।"
    },
    {
        "slug": "karma-yoga-modern-career-growth-guide",
        "title": "कर्मण्येवाधिकारस्ते: कॉर्पोरेट जीवन और आधुनिक करियर में निष्काम कर्म का जादू",
        "category": "कर्म योग",
        "meta_desc": "काम का तनाव और परिणाम की चिंता छोड़िए। जानिए कर्म योग के वो रहस्य जो आपकी उत्पादकता और मन की शांति को दोगुना कर देंगे।",
        "keywords": "कर्म योग, bhagavad gita karma yoga, corporate stress gita, shri krishna work life balance",
        "hook": "कर्म पर तुम्हारा अधिकार है, फल पर कभी नहीं — यही परम सफलता और आंतरिक आनंद का मार्ग है।",
        "theme_outline": "आधुनिक ऑफिस, करियर और व्यवसाय में निष्काम कर्म योग का मनोवैज्ञानिक और व्यावहारिक विश्लेषण।"
    },
    {
        "slug": "krishna-wisdom-anger-management-secrets",
        "title": "क्रोध से विनाश या संयम से विजय: जानिए क्रोध को नियंत्रित करने का गीता रहस्य",
        "category": "जीवन प्रबंधन",
        "meta_desc": "क्रोध में लिया गया निर्णय हमेशा पछतावा देता है। जानिए भगवान श्री कृष्ण ने अर्जुन को क्रोध पर विजय पाने का क्या गुप्त मार्ग बताया।",
        "keywords": "क्रोध नियंत्रण गीता, anger management krishna, gita shlok krodh, शांति और संयम",
        "hook": "क्रोधाद्भवति संमोहः संमोहात्स्मृतिविभ्रमः — क्रोध से सम्मोहन और स्मृति का नाश होता है।",
        "theme_outline": "क्रोध की उत्पत्ति, इसके विनाशकारी परिणाम, और गीता के श्लोकों के आधार पर शांत रहने के 10 व्यावहारिक नियम।"
    }
]

def determine_today_topic():
    now_ist = datetime.now(_IST)
    date_str = now_ist.strftime("%d-%m-%Y")
    month_name = now_ist.strftime("%B")
    existing_slugs = get_existing_slugs()

    prompt = f"""You are the Chief Spiritual Researcher and Head SEO Strategist for Krishna Vibez (krishnavibez.in).
Today's Date in India (IST): {date_str} ({month_name}).

Your task: Determine today's single most impactful, trending, and high-search-intent spiritual topic for our website.
CRITICAL RULES:
1. Research today's Hindu calendar / Panchang / Tithi / Festival (such as Ekadashi, Purnima, Amavasya, Pradosh, Gita Jayanti, Janmashtami, Shivratri, Navratri, Diwali, Kartik / Margashirsha special, or current auspicious period). If today or this upcoming week has an auspicious tithi or festival, PRIORITIZE it with its Lord Krishna / Bhagavad Gita inner spiritual meaning.
2. If today is a normal day without a major festival, choose a high-volume, deep-search evergreen Bhagavad Gita life-management theme (e.g. Dealing with Overthinking & Anxiety, Karma Yoga in modern professional career, Anger management, Overcoming fear of failure, True detachment vs love, Why bad things happen to good people).
3. Plagiarism & Duplicate Ban: The topic must be 100% FRESH and NOT duplicate or overlap with any of these existing slugs:
{json.dumps(existing_slugs[-20:], ensure_ascii=False)}

Output STRICTLY a JSON object with this exact structure and nothing else:
{{
  "slug": "url-friendly-lowercase-slug-without-html",
  "title": "Hindi Title between 60 to 90 characters (compelling, click-worthy, Google Discover optimized)",
  "category": "One of: महापर्व विशेषांक | गीता ज्ञान | जीवन प्रबंधन | कर्म योग | भक्ति एवं ध्यान",
  "meta_desc": "Engaging Hindi summary between 140 to 160 characters for Google meta description",
  "keywords": "8 to 10 high-intent keywords separated by commas in Hindi and English",
  "hook": "A 2-line poetic or thought-provoking introductory hook quote",
  "theme_outline": "A short summary of the core thesis and practical lessons covered"
}}
"""
    try:
        raw = call_gemini(prompt)
        clean_json = re.sub(r"^```json\s*", "", raw.strip(), flags=re.MULTILINE)
        clean_json = re.sub(r"\s*```$", "", clean_json.strip(), flags=re.MULTILINE)
        data = json.loads(clean_json)
        data["slug"] = re.sub(r"[^a-z0-9\-]", "-", data["slug"].lower()).strip("-")
        return data
    except Exception as e:
        print(f"   [Topic Warning] Dynamic topic research encountered error: {e}. Selecting fresh topic from emergency pool...")
        for fallback in EMERGENCY_FALLBACK_TOPICS:
            if fallback["slug"] not in existing_slugs:
                return fallback
        # If all fallback slugs were used, generate unique slug with date suffix
        f = dict(EMERGENCY_FALLBACK_TOPICS[0])
        f["slug"] = f"{f['slug']}-{now_ist.strftime('%d%m%Y')}"
        return f

def generate_full_article_content(topic_meta):
    prompt = f"""You are a master Vedic scholar, philosopher, and senior editor for Krishna Vibez.
Write a comprehensive, 2200 to 2500+ word, 100% original, deeply insightful pillar article in pure Hindi on the topic:
TITLE: {topic_meta['title']}
CATEGORY: {topic_meta['category']}
THEME: {topic_meta['theme_outline']}

MANDATORY EDITORIAL STANDARDS:
1. ZERO Plagiarism: Do not copy or paraphrase generic articles. Write with profound emotional depth, authentic spiritual authority, and practical real-world psychological application.
2. Structure:
   - Compelling Introduction: Set the emotional and philosophical stage (Why this matters to modern human life).
   - Chapter 1: The Spiritual & Scriptural Context (Reference to Bhagavad Gita / Shrimad Bhagavatam / Vedic wisdom with authentic Sanskrit shlok and word-by-word meaning).
   - Chapter 2: The Core Psychological Breakdown (How human mind, ego, desires, or doubts operate).
   - Chapter 3: Practical Modern Application (How to apply this in career, family, daily stress, relationships, and modern challenges).
   - Chapter 4: Common Misconceptions & The True Sanatan Truth.
   - Chapter 5: 10 Golden Life Sutras (Numbered 1 to 10, bold titles with actionable 2-line takeaways).
   - Chapter 6: Frequently Asked Questions (5 detailed, highly realistic questions people ask on Google with authentic answers).
   - Chapter 7: Conclusion & Mahamantra Meditation guidance.

OUTPUT FORMAT:
Generate ONLY the semantic HTML body content (do NOT include <html> or <body> tags, only the article inner HTML starting from <section class="article-content">).
Use proper tags:
- <h2> for main section headers
- <h3> for sub-headings
- <p> for detailed paragraphs (at least 3-4 rich paragraphs per section)
- <blockquote> for Sanskrit shlokas and their translation
- <ol> and <li> for the 10 Golden Sutras
- <div class="faq-item"><h3>Q...</h3><p>A...</p></div> for the 5 FAQs
- <div class="article-callout"> for key insights
"""
    content_html = call_gemini(prompt)
    content_html = re.sub(r"^```html\s*", "", content_html.strip(), flags=re.MULTILINE)
    content_html = re.sub(r"\s*```$", "", content_html.strip(), flags=re.MULTILINE)
    content_html = add_toc_anchor_ids(content_html)
    content_html = add_affiliate_links(content_html)
    return content_html

TOC_ANCHOR_BY_CHAPTER = {1: "context", 2: "psychology", 3: "practical", 5: "sutras", 6: "faq", 7: "conclusion"}


def add_toc_anchor_ids(content_html: str) -> str:
    """Give existing section headings stable IDs for the visible quick TOC."""
    def add_id(tag: str, anchor: str) -> str:
        if re.search(r'\sid="[^"]*"', tag, re.IGNORECASE):
            return tag
        return tag[:-1] + f' id="{anchor}">' if tag.endswith(">") else tag

    def intro_repl(match: re.Match[str]) -> str:
        return add_id(match.group(0), "intro")

    content_html = re.sub(
        r'<section\b[^>]*class="article-content"[^>]*>',
        intro_repl,
        content_html,
        count=1,
        flags=re.IGNORECASE,
    )

    def h2_repl(match: re.Match[str]) -> str:
        tag, inner = match.group(1), match.group(2)
        chapter = re.search(r"अध्याय\s*([1-7])", inner)
        if not chapter:
            return match.group(0)
        anchor = TOC_ANCHOR_BY_CHAPTER.get(int(chapter.group(1)))
        if not anchor:
            return match.group(0)
        return add_id(tag, anchor) + inner + match.group(3)

    return re.sub(
        r"(<h2\b[^>]*>)(.*?)(</h2>)",
        h2_repl,
        content_html,
        flags=re.IGNORECASE | re.DOTALL,
    )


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


def build_complete_article_page(topic_meta, content_html):
    slug = topic_meta["slug"]
    title = topic_meta["title"]
    seo_title = make_seo_title(title)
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

    hero_img = random.choice(HERO_IMAGES_POOL)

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
  <meta property="og:title" content="{seo_title}">
  <meta property="og:description" content="{meta_desc}">
  <meta property="og:image" content="{hero_img}">
  <meta property="og:image:width" content="1200">
  <meta property="og:image:height" content="675">
  <meta property="og:locale" content="hi_IN">

  <!-- Twitter Cards -->
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:title" content="{seo_title}">
  <meta name="twitter:description" content="{meta_desc}">
  <meta name="twitter:image" content="{hero_img}">

  <!-- Robots Directives (Google Discover Optimized) -->
  <meta name="robots" content="index, follow, max-image-preview:large, max-snippet:-1, max-video-preview:-1">
  <meta name="googlebot" content="index, follow, max-image-preview:large">

  <!-- Favicon -->
  <link rel="icon" href="/favicon.ico" sizes="any">
  <link rel="icon" type="image/png" sizes="192x192" href="/favicon-192.png">
  <link rel="apple-touch-icon" href="/favicon-192.png">

  <!-- Google AdSense -->
  <meta name="google-adsense-account" content="ca-pub-4064462736581300">
  <script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-4064462736581300" crossorigin="anonymous"></script>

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
      <span>⏱️ 8 मिनट पठन</span>
    </div>

    <div class="hero-img-box">
      <img src="{hero_img}" alt="{title}" loading="eager" width="1200" height="675">
    </div>

    <div class="toc-card">
      <h3>📑 विषय सूची (Quick Overview)</h3>
      <ul>
        <li><a href="#intro">1. प्रस्तावना एवं पृष्ठभूमि</a></li>
        <li><a href="#context">2. आध्यात्मिक एवं शास्त्रोक्त संदर्भ</a></li>
        <li><a href="#psychology">3. मन और चेतना का गहरा विश्लेषण</a></li>
        <li><a href="#practical">4. आधुनिक जीवन और करियर में इसका सही प्रयोग</a></li>
        <li><a href="#sutras">5. 10 दिव्य जीवन सूत्र (Golden Sutras)</a></li>
        <li><a href="#faq">6. अक्सर पूछे जाने वाले सवाल (FAQs)</a></li>
        <li><a href="#conclusion">7. उपसंहार एवं दिव्य महामंत्र ध्यान</a></li>
      </ul>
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
    return page_html, hero_img

def update_articles_index(topic_meta, hero_img):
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
        <span class="article-readtime">⏱️ 8 मिनट पठन</span>
        <a href="/articles/{slug}" class="article-read-btn">पूरा पढ़ें →</a>
      </div>
    </div>
"""
    # हर नया लेख होमपेज (index.html) और आर्टिकल्स पेज (articles.html) — दोनों में जुड़ना चाहिए।
    grid_re = re.compile(
        r'<main[^>]*class="[^"]*articles-grid[^"]*"[^>]*>|<div[^>]*class="articles-grid"[^>]*>',
        re.IGNORECASE,
    )
    for page_file in LISTING_PAGES:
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

def update_sitemap(slug):
    if not os.path.exists(SITEMAP_FILE):
        return
    today_str = datetime.now(_IST).strftime("%Y-%m-%d")
    new_entry = f"""  <url>
    <loc>https://krishnavibez.in/articles/{slug}</loc>
    <lastmod>{today_str}</lastmod>
    <changefreq>daily</changefreq>
    <priority>0.9</priority>
  </url>
"""
    with open(SITEMAP_FILE, "r", encoding="utf-8") as f:
        xml = f.read()
    if f"/articles/{slug}" not in xml:
        xml = xml.replace('</urlset>', new_entry + '</urlset>')
        with open(SITEMAP_FILE, "w", encoding="utf-8") as f:
            f.write(xml)
        print("✅ Updated articles-sitemap.xml.")

def update_rss(topic_meta, hero_img):
    if not os.path.exists(RSS_FILE):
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
      <enclosure url="{hero_img}" type="image/jpeg" length="153600" />
      <media:content url="{hero_img}" medium="image" width="1200" height="675" />
    </item>
"""
    with open(RSS_FILE, "r", encoding="utf-8") as f:
        xml = f.read()
    if article_url not in xml:
        # Prepend to channel after <atom:link ... />
        match = re.search(r'(<atom:link[^>]+/>)', xml)
        if match:
            xml = xml[:match.end()] + "\n" + item_xml + xml[match.end():]
        else:
            xml = xml.replace('</channel>', item_xml + '</channel>')
        with open(RSS_FILE, "w", encoding="utf-8") as f:
            f.write(xml)
        print("✅ Updated rss.xml for Google Discover.")

def ping_search_engines(article_url):
    """
    Submits new article to IndexNow (Bing, Yandex, Seznam, Naver) and WebSub
    for instant search engine indexing.
    """
    print("\n🌐 Step 4.5: Submitting article to IndexNow & Search Engine Instant Indexing...")
    # 1. IndexNow Submission
    try:
        indexnow_payload = {
            "host": "krishnavibez.in",
            "key": "c8d1979b9a674e2d83b0f51276a71e3d",
            "keyLocation": "https://krishnavibez.in/c8d1979b9a674e2d83b0f51276a71e3d.txt",
            "urlList": [
                "https://krishnavibez.in/",
                "https://krishnavibez.in/articles",
                article_url
            ]
        }
        res = requests.post(
            "https://api.indexnow.org/indexnow",
            json=indexnow_payload,
            headers={
                "Content-Type": "application/json; charset=utf-8",
                "User-Agent": "Mozilla/5.0 (compatible; IndexNowClient/1.0; +https://www.indexnow.org)"
            },
            timeout=10
        )
        print(f"   ✅ IndexNow instant indexing ping: HTTP {res.status_code}")
    except Exception as e:
        print(f"   [Notice] IndexNow ping: {e}")

    # 2. WebSub (PubSubHubbub) Submission
    try:
        websub_res = requests.post(
            "https://pubsubhubbub.appspot.com/publish",
            data={
                "hub.mode": "publish",
                "hub.url": "https://krishnavibez.in/rss.xml"
            },
            headers={"User-Agent": "KrishnaVibez-Publisher/1.0"},
            timeout=10
        )
        print(f"   ✅ WebSub (PubSubHubbub) ping: HTTP {websub_res.status_code}")
    except Exception as e:
        print(f"   [Notice] WebSub ping: {e}")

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
    print("=" * 70)
    print("🚀 STARTING DAILY TRENDING ARTICLE GENERATOR & PUBLISHER (7:00 AM IST)")
    print("=" * 70)

    # 1. Determine Topic
    print("\n🔍 Step 1: Researching today's top trending/timely spiritual topic...")
    topic_meta = determine_today_topic()
    print(f"   Selected Topic: {topic_meta['title']}")
    print(f"   Category: {topic_meta['category']}")
    print(f"   Slug: {topic_meta['slug']}")

    # 2. Write Article
    print("\n✍️ Step 2: Generating 2200-2500+ words 100% original high-SEO content...")
    content_html = generate_full_article_content(topic_meta)
    print(f"   Generated {len(content_html)} characters of structured semantic HTML.")

    # 3. Assemble Complete Webpage
    print("\n🎨 Step 3: Assembling full HTML with Schema.org & Discover optimizations...")
    page_html, hero_img = build_complete_article_page(topic_meta, content_html)
    article_dest = os.path.join(ARTICLES_DIR, f"{topic_meta['slug']}.html")
    with open(article_dest, "w", encoding="utf-8") as f:
        f.write(page_html)
    print(f"   Saved article to: {article_dest}")

    # Mirror to local directory if exists
    mirror_dir = r"E:\Paresh\Auto Post\Krishna Vibez\public\articles"
    if os.path.exists(mirror_dir):
        try:
            with open(os.path.join(mirror_dir, f"{topic_meta['slug']}.html"), "w", encoding="utf-8") as mf:
                mf.write(page_html)
            print(f"   Mirrored to Krishna Vibez public articles folder.")
        except Exception as e:
            print(f"   Notice mirroring: {e}")

    # 4. Update Site Indexes & Feeds
    print("\n📡 Step 4: Updating index.html + articles.html, articles-sitemap.xml & rss.xml...")
    update_articles_index(topic_meta, hero_img)
    update_sitemap(topic_meta["slug"])
    update_rss(topic_meta, hero_img)
    ping_search_engines(f"https://krishnavibez.in/articles/{topic_meta['slug']}")

    # 5. Post to Facebook (may be deferred until after Firebase deploy to avoid 404 link previews)
    skip_fb = os.environ.get("SKIP_FB_POST", "").strip().lower() in ("1", "true", "yes")
    if skip_fb:
        print("\n📝 Step 5: Deferring Facebook post until after Firebase deploy (SKIP_FB_POST set)...")
        pending_path = os.path.join(REPO_ROOT, "pending_fb_post.json")
        with open(pending_path, "w", encoding="utf-8") as pf:
            json.dump({"topic_meta": topic_meta, "hero_img": hero_img}, pf, ensure_ascii=False, indent=2)
        print(f"   Saved pending post metadata to: {pending_path}")
    else:
        print("\n📱 Step 5: Publishing rich clickable link to Krishna Vibez Facebook Page...")
        fb_success, fb_res = post_to_facebook(topic_meta, hero_img)

    print("\n" + "=" * 70)
    print("🎉 DAILY ARTICLE ENGINE RUN COMPLETED SUCCESSFULLY!")
    print(f"   Live URL: https://krishnavibez.in/articles/{topic_meta['slug']}")
    print("=" * 70)
    return True

if __name__ == "__main__":
    success = run_pipeline()
    sys.exit(0 if success else 1)
