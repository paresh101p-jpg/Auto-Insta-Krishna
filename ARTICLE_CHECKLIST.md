# 📋 नए आर्टिकल बनाने की चेकलिस्ट (नए आर्टिकल्स में डुप्लीकेशन से बचने के लिए)

जब भी `krishnavibez.in` पर नया आर्टिकल बनाया जाए, निम्नलिखित चेकलिस्ट फॉलो करें:

## ✅ अनिवार्य तत्व (हर आर्टिकल में एक बार ही होने चाहिए)

| तत्व | कैसे जांचें | सही काउंट |
|------|-----------|----------|
| **नेविगेशन बार** | `class="navbar"` | 1 बार |
| **हीरो हेडर** | `<header class="articles-hero">` | 1 बार |
| **आर्टिकल टाइटल** | `<h1 class="article-title">` | 1 बार |
| **हीरो इमेज** | `.hero-img-box` का `` | 1 बार (डुप्लीकेट नहीं) |
| **व्यू काउंट बैज** | `id="kv-views-count-top"` | 1 बार |
| **शेयर बार** | `.share-bar` | 1 बार |
| **article-views.js स्क्रिप्ट** | `article-views.js` | 1 बार |
| **mobile-nav.js स्क्रिप्ट** | `mobile-nav.js` | 1 बार |

## 🚫 इन चीज़ों से बचें (डुप्लीकेशन का कारण)

1. **दो हीरो इमेज नहीं**: `hero-img-box` और `article-featured-img` दोनों में एक ही इमेज न रखें। केवल `hero-img-box` इस्तेमाल करें।
2. **दो स्क्रिप्ट टैग नहीं**: `article-views.js` या `mobile-nav.js` एक ही बार शामिल करें।
3. **दो व्यू काउंट नहीं**: `kv-views-count-top` केवल एक बार रखें।
4. **शेयर बार केवल एक**: `.share-bar` एक ही बार रखें।

## 📝 नए आर्टिकल के लिए स्टेप्स

1. `article_template.html` को कॉपी करें नए फ़ाइल नाम के साथ (जैसे `नया-आर्टिकल-स्लग.html`)।
2. प्लेसहोल्डर बदलें:
   - `ARTICLE_TITLE` → आर्टिकल का शीर्षक
   - `ARTICLE_SLUG` → URL स्लग (छोटे अक्षर, हाइफन से अलग)
   - `ARTICLE_CATEGORY` → कैटेगरी (जैसे "कर्मयोग एवं गीता ज्ञान")
   - `ARTICLE_DATE` → प्रकाशन तिथि (जैसे 02-12-2026)
   - `ARTICLE_READTIME` → पठन समय (जैसे 12 मिनट पठन)
   - `ARTICLE_BODY` → आर्टिकल का मुख्य कंटेंट
3. हीरो इमेज `/images/articles/ARTICLE_SLUG-hero.jpg` पर अपलोड करें।
4. फ़ाइल सेव करें, फिर `git add`, `git commit`, `git push origin master`।
5. `firebase deploy --only hosting` से डिप्लॉय करें।

## 🔍 पब्लिश करने से पहले जांचें

```bash
# नेविगेशन बार मौजूद है?
grep -c 'class="navbar"' नया-आर्टिकल-स्लग.html   # अपेक्षित: 1

# हीरो इमेज केवल एक बार?
grep -c '<div class="hero-img-box"' नया-आर्टिकल-स्लग.html   # अपेक्षित: 1

# व्यू काउंट केवल एक बार?
grep -c 'kv-views-count-top' नया-आर्टिकल-स्लग.html   # अपेक्षित: 1

# शेयर बार केवल एक बार?
grep -c 'share-bar' नया-आर्टिकल-स्लग.html   # अपेक्षित: 1

# स्क्रिप्ट डुप्लीकेट नहीं?
grep -c 'article-views.js' नया-आर्टिकल-स्लग.html   # अपेक्षित: 1
grep -c 'mobile-nav.js' नया-आर्टिकल-स्लग.html   # अपेक्षित: 1
```

---

**याद रखें**: टेम्पलेट में कोई भी तत्व दो बार न जोड़ें। यदि कोई तत्व गलती से दो बार आ जाए, तो ऊपर दिए गए चेकलिस्ट से उसे हटा दें।

## Future automatic articles: verified-first, fail closed

- New daily articles only, never overwrite or bulk rewrite existing URLs or titles. Use `future_article_guard.py`: complete existing slug/title inventory, normalized duplicate check, strict semantic HTML, verified reference source IDs, no model-generated citations/URLs/scripts, no fabricated quotations or unverified dates. Current source pack contains verified Gita links; timely festival topics remain eligible when an exact authoritative URL and reviewed local-region/same-day record are added to `VERIFIED_CALENDAR` / `APPROVED_CALENDAR_URLS`. Date/source note is inserted from that record by code, not Gemini. If absent/stale/foreign region, use evergreen reflections. Never guess dates or disable festival coverage permanently.
- Stage all four listing/feeds and new article together; validate canonical proof, XML and preservation of old links before files are applied. Reject pending unresolved previous post or concurrent file/repository change instead of overwriting. If any validation fails, leave the old live website untouched.
- Daily GitHub runner commits only the exact validated files, verifies master SHA, deploys only the confirmed `krishna-vibez` root site from that commit. No force push, hidden command errors, unrelated site deployment or direct phone deploy. IndexNow/WebSub and Facebook only after exact canonical 200 and proof. Regular article URLs use sitemap/Search Console; do not use Google's Indexing API for ordinary articles.
- Offline preflight: `python -m unittest -v test_future_article_guard`. Test fixtures contain no real AI, network, social, indexing or deployment calls. Never change ad tags/seller files as part of a routine article run.
