---
name: krishna-article
description: End-to-end autonomous Hindi spiritual article publishing & Google Flow 4-image generation workflow for krishnavibez.in. Use ONLY when the user runs /krishna or asks to publish a spiritual article.
---

# Krishna Article & Google Flow Workflow

0. **GitHub + Firebase Source-of-Truth Check First (Hard Rule — phone/local purana ho sakta hai)**: Kabhi bhi stale local/phone copy par bharosa na karein. Sabse pehle repo sync karein: `cd ~/projects/Auto-Insta-Krishna && git fetch origin && git pull --rebase --autostash origin master` (GitHub `origin/master` = code source of truth). Phir Firebase target confirm karein (`cat website/.firebaserc` + `website/firebase.json` + `firebase use` → project `krishna-vibez`) aur live Firebase par koi naya change ho to use local me sync karein (Step 5) — live GitHub/Firebase me jo naya ho, wahi maanna hai.
1. **Exclude Already Published Topics (0 tokens)**: Run `python3 website/list_published.py` first instead of reading HTML/sitemap files. Never include already-published topics.
2. **Multi-Article Selection**: Use `ask_question` (`is_multi_select: true`) to show top 10 new trending Hindi spiritual topics.
3. **Read Article & Extract Hook**: Extract a 2-4 word Hindi Devanagari curiosity hook for the YouTube-style thumbnail.
4. **Google Flow 4-Image Batch (DeepX-first, self-healing — works on current Flow UI)**:

   **Preflight (must pass before generating):**
   - **Browser health check first (30 s budget, never skip):** open `about:blank` in the AntiGem browser (`browser_open_url`). It MUST finish loading in under 15 s. If `about:blank` itself does not load (tab stuck at ~10%, `browser_eval_js` times out, screenshot times out), the WebView process is hung — **stop immediately and tell the user to close the browser / restart AntiGem**, then continue after they do. Do NOT retry the MCP tools or reload Flow repeatedly: that wastes 10–15 minutes and never fixes a hung WebView. Confirm with curl that the network itself is fine (`curl -s -o /dev/null -w "%{http_code}" https://flow.google.com/`) so the message says browser hang, not internet.
   - Run `flow_status` / `deepx_status`. If `logged_in` is false, ask the user to sign in once, then re-check. If `deepx_*` errors with "message port closed" while `about:blank` loads fine, close the Flow tab, reopen `https://flow.google.com/`, retry once. These are the only allowed manual stops.
   - **Timing budget:** 4 images normally take ~2–4 minutes total. If generation has not visibly started within 3 minutes, switch to the fallback layer immediately — do not wait silently.
   - Quota: user has **1000 images/day**; a 4-image run is ~0.4%. Failure risk from quota is negligible.

   **Prompts (always exactly 4):**
   - 1 YouTube-style viral hook thumbnail (bold 3D Hindi hook text directly in the Flow prompt, no post-processing overlay).
   - 3 distinct article images (Wide Establishing, Close-up/Emotion, Conceptual/Symbolic).
   - Keep each prompt concise (avoid aspect-ratio words inside the prompt text; aspect is set separately).

   **Primary attempt — `flow_generate_image` / `deepx_batch_generate` (mode textToImage, aspect 16:9, concurrent 4):**
   - Call with `project_id` (fresh project via `flow_create_project`), `aspect_ratio: "16:9"`, `concurrent_prompts: 4`, `auto_download: true`, `max_retries: 2`, `wait_for_completion: true`, `wait_seconds: 45`.
   - Poll `flow_get_job` (`job_id`, `wait_seconds: 45`) until `status == "done"` and all 4 child scenes are `completed`.
   - Collect `media_id`s → `flow_get_media` (download=true) to get local paths.
   - If this returns **fewer than 4 images** OR errors with `Flow has no setting` / `has no setting` / `aspect ratio` → **immediately go to Fallback Layer** (do not retry the same failing call more than once).

   **Fallback Layer — direct browser prompt + Generate click (works when settings step is broken):**
   1. Ensure Flow tab is open on the project (`https://flow.google.com/project/<id>`), desktop view.
   2. **Set `x1` (1 image per prompt) in Flow settings / Agent settings BEFORE submitting** so 4 prompts generate exactly 4 images (never 8).
   3. Paste all 4 prompts together or one at a time, and click the `Start generation` button (`button[aria-label='Start generation']`) via `browser_computer` `left_click`.
   4. Wait ~25–35 s without cancelling or overwriting the prompt box; verify which image is the YouTube-style Hindi hook thumbnail before saving as `<slug>-hero.jpg` (Flow renders newest images first in the DOM).

   **Acceptance gate (all 4 must be true, else retry — never publish partial):**
   1. 4 distinct image files downloaded (no duplicates, no placeholders).
   2. Each opens with PIL, 16:9 landscape (~1376x768), non-trivial size (>50 KB).
   3. `save_flow_images.py` wrote `<slug>-hero.jpg` + `-1/-2/-3.jpg` as 1200x675 progressive JPEG, `chmod 644`.
   4. `verify_article_assets.py <slug>` prints `OK:`.

   **Cleanup:** delete the Flow project created for this run and remove temp files, even after a failed attempt (`rm -f "$TMPDIR"/flow_img_* "$TMPDIR"/article_spec*.json`).
5. **Evergreen URLs & UI Lock**: Never put years (`2024`–`2027`) in URLs/filenames. Never alter existing website UI/CSS.

---

## MANDATORY: same look as the existing articles

Every new page MUST be pixel-identical in chrome to the current article pages. Do **not** invent markup,
do **not** use `article_template.html` alone, and do **not** copy a `/post/` style page.

**Canonical source of truth** (copy its `<head>` CSS, navbar and footer scripts, then replace only the content):

```
website/public/articles/gita-jayanti-mokshada-ekadashi-bhagavad-gita-sar.html
# or any page from the "hero-img-box" family, e.g.
website/public/articles/utpanna-ekadashi-kab-hai-vrat-vidhi-katha.html
website/public/articles/kal-bhairav-jayanti-puja-vidhi-5-shaktishali-mantra.html
```

Required body order (all of it, exactly once):

```
nav.navbar                              -> 1
header.articles-hero (h1 + p)
div.article-wrap
  div.article-badge
  h1.article-title
  div.meta-bar  (author, date, read time, span#kv-views-count-top badge)
  div.hero-img-box > img  (the hero, loading="eager" width=1200 height=675)
  div.toc-card
  article.article-content > section.article-content ...
  in-article images (2-3) with inline style="width:100%;height:auto;border-radius:12px"
  div.share-bar                         -> 1
  div.back-home
footer / ezoic tail + article-views.js + mobile-nav.js   (1 each)
```

Rules:
- Keep `class="navbar"` exactly once. Never add `ambient-glow` divs to this family (they belong to the old `/post/` pages).
- Head must keep the site's own CSS `<style>` block untouched — never write new CSS, never change colours.
- Hero image tag pattern (no extra class, no catbox fallback to an unrelated image):

```html
<div class="hero-img-box">
  <img src="/images/articles/<slug>-hero.jpg" alt="<title>" loading="eager" width="1200" height="675" fetchpriority="high">
</div>
```

- In-article image tag pattern:

```html
<p><img src="/images/articles/<slug>-1.jpg" alt="..." style="width: 100%; height: auto; border-radius: 12px; display: block;" width="960" height="540" loading="lazy"></p>
```

## MANDATORY: images must actually load

The #1 past bug: the HTML referenced `...-hero.jpg` while the file on disk was saved with a shorter
name → the deployed page showed a broken image and looked nothing like the other articles.

Therefore:
1. Save the 4 Flow images **locally** into `website/public/images/articles/` with names derived from the slug:
   - `<slug>-hero.jpg` (thumbnail with the Hindi hook)
   - `<slug>-1.jpg`, `<slug>-2.jpg`, `<slug>-3.jpg` (article images)
   All 1200x675 or 1200x670, JPEG, `chmod 644`, no catbox/hotlinks.
2. Use the **same exact strings** in the HTML, the card image, `og:image`, `twitter:image` and the JSON-LD `image`
   (`https://krishnavibez.in/images/articles/<slug>-hero.jpg`).
3. Never upload a JPEG through base64 chunks without re-opening it with PIL afterwards and re-saving it
   (1200x675, quality 88, progressive) — this catches truncated/corrupt transfers.

## MANDATORY: verify before commit and after deploy

```bash
cd website
python3 verify_article_assets.py <slug>     # MUST print "OK: ..."
```

The script checks: page exists, no year in the slug, all required layout blocks present exactly once,
every local `<img src>` (and the OG/JSON-LD image) exists on disk and is a readable image,
the hero uses `<slug>-hero.jpg`, and the cards/sitemap/rss entries exist.
If it prints `FAILED`, fix the article — never commit.

After `firebase deploy`, hit the live URLs and require HTTP 200 + `image/jpeg`:

```bash
for u in https://krishnavibez.in/articles/<slug> \
         https://krishnavibez.in/images/articles/<slug>-hero.jpg \
         https://krishnavibez.in/images/articles/<slug>-1.jpg ; do
  curl -s -o /dev/null -w "%{http_code} %{content_type} %{size_download}  $u\n" "$u"
done
```

Finally open the live page in the browser and confirm `img.naturalWidth > 0` for the hero and the
in-article images — `naturalWidth == 0` means the image did not load, even when the HTML is 200.

## Publish order

1. `python3 website/build_article.py --spec $TMPDIR/article_spec.json` → writes the pixel-identical page (reuses canonical head/nav/tail, 0 template tokens).
2. `python3 website/save_flow_images.py --slug <slug>` → saves all 4 Flow images as `1200x675` progressive JPEGs (`chmod 644`).
3. `python3 website/add_article_card.py --slug ... --title ... --summary ... --tag ... --image /images/articles/<slug>-hero.jpg --read-time ...`
4. `python3 verify_article_assets.py <slug>` → must be OK.
5. **Sync Live Firebase Changes First (Never Overwrite)**: Before adding the card or deploying, check if live Firebase (`https://krishnavibez.in/`) has any newer changes than local `website/public/` (e.g., `index.html`, `articles.html`, or other modified pages) and sync/pull them to local `website/public/` first so live Firebase changes are never lost.
6. `git pull --rebase --autostash origin master` (only stage the new article HTML, its 4 images, and updated `index.html`/`articles.html`/`articles-sitemap.xml`/`rss.xml`), then `git push origin master`.
7. Run `firebase deploy --only hosting --project krishna-vibez`, verify live (200 + `naturalWidth`), delete the temporary Google Flow project, and clean up temp files (`rm -f "$TMPDIR"/flow_img_* "$TMPDIR"/article_spec*.json`).
