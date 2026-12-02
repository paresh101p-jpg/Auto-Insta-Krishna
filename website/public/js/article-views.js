/**
 * Real-time global article view counter + Share button for krishnavibez.in
 * Uses Abacus (abacus.jasoncameron.dev) for persistent global counts.
 */
(function () {
  const NAMESPACE = 'krishnavibez.in';
  const BASE = 'https://abacus.jasoncameron.dev';

  function formatViews(n) {
    if (typeof n !== 'number' || isNaN(n)) return '0';
    if (n >= 1000000) return (n / 1000000).toFixed(1).replace(/\.0$/, '') + 'M';
    if (n >= 1000) return (n / 1000).toFixed(1).replace(/\.0$/, '') + 'K';
    return n.toLocaleString('en-IN');
  }

  function getSlugFromPath(path) {
    const clean = (path || '').split('?')[0].split('#')[0];
    const m = clean.match(/\/articles\/([^\/]+?)(?:\.html)?$/);
    return m ? m[1] : null;
  }

  function createShareButton(title, url, compact) {
    const btn = document.createElement('button');
    btn.type = 'button';
    btn.className = 'kv-share-btn';
    btn.style.cssText = compact
      ? 'display:inline-flex;align-items:center;gap:4px;padding:2px 8px;border-radius:999px;background:rgba(245,197,66,0.12);border:1px solid rgba(245,197,66,0.35);color:#F5C542;font-size:0.75rem;font-weight:600;cursor:pointer;margin-left:6px;'
      : 'display:inline-flex;align-items:center;gap:5px;padding:3px 10px;border-radius:999px;background:rgba(245,197,66,0.15);border:1px solid rgba(245,197,66,0.4);color:#F5C542;font-size:0.85rem;font-weight:600;cursor:pointer;margin-left:8px;';
    btn.innerHTML = '🔗 <span>शेयर</span>';
    btn.addEventListener('click', function (e) {
      e.preventDefault();
      e.stopPropagation();
      if (navigator.share) {
        navigator.share({ title: title, url: url }).catch(() => {});
      } else if (navigator.clipboard) {
        navigator.clipboard.writeText(url).then(() => {
          btn.innerHTML = '✅ <span>कॉपी हुआ</span>';
          setTimeout(() => { btn.innerHTML = '🔗 <span>शेयर</span>'; }, 2000);
        }).catch(() => {});
      }
    });
    return btn;
  }

  // 1. Inside an article page
  const currentSlug = getSlugFromPath(window.location.pathname);
  if (currentSlug) {
    const sessionKey = 'kv_viewed_' + currentSlug;
    const alreadyViewed = sessionStorage.getItem(sessionKey);
    const endpoint = alreadyViewed
      ? `${BASE}/get/${NAMESPACE}/${encodeURIComponent(currentSlug)}`
      : `${BASE}/hit/${NAMESPACE}/${encodeURIComponent(currentSlug)}`;

    fetch(endpoint)
      .then((r) => r.json())
      .then((data) => {
        if (!alreadyViewed) sessionStorage.setItem(sessionKey, '1');
        const count = typeof data.value === 'number' ? data.value : 1;

        // Update all view count elements if they exist
        const viewCountEls = document.querySelectorAll('[id^="kv-views-count"]');
        if (viewCountEls.length > 0) {
          viewCountEls.forEach(el => {
            el.textContent = formatViews(count);
          });
        } else {
          const badge = document.createElement('span');
          badge.className = 'kv-live-views-badge';
          badge.style.cssText =
            'display:inline-flex;align-items:center;gap:5px;padding:3px 10px;border-radius:999px;background:rgba(245,197,66,0.12);border:1px solid rgba(245,197,66,0.35);color:#F5C542;font-size:0.85rem;font-weight:600;margin-left:8px;';
          badge.innerHTML = `👁️ <span>${formatViews(count)}</span> Views`;

          const shareBtn = createShareButton(document.title, window.location.href, false);

          const meta = document.querySelector('.article-meta, .article-meta-strip');
          if (meta) {
            meta.appendChild(badge);
            meta.appendChild(shareBtn);
          } else {
            const title = document.querySelector('.article-title, h1');
            if (title && title.parentNode) {
              const wrap = document.createElement('div');
              wrap.style.cssText = 'display:flex;align-items:center;flex-wrap:wrap;gap:6px;margin:8px 0 14px;';
              badge.style.marginLeft = '0';
              shareBtn.style.marginLeft = '0';
              wrap.appendChild(badge);
              wrap.appendChild(shareBtn);
              title.parentNode.insertBefore(wrap, title.nextSibling);
            }
          }
        }
      })
      .catch(() => {});
  }

  // 2. Outside on homepage / listing cards
  const cards = document.querySelectorAll('.article-card');
  if (cards.length > 0) {
    cards.forEach((card) => {
      const link = card.querySelector('a[href*="articles/"]');
      if (!link) return;
      const href = link.getAttribute('href');
      const slug = getSlugFromPath(href);
      if (!slug) return;

      const fullUrl = new URL(href, window.location.origin).href;
      const cardTitle = (card.querySelector('h2, h3, .article-card-title') || link).textContent.trim();

      fetch(`${BASE}/get/${NAMESPACE}/${encodeURIComponent(slug)}`)
        .then((r) => r.json())
        .then((data) => {
          const count = typeof data.value === 'number' ? data.value : 0;
          const wrap = document.createElement('span');
          wrap.style.cssText = 'display:inline-flex;align-items:center;margin-left:auto;';

          const badge = document.createElement('span');
          badge.className = 'kv-card-views-badge';
          badge.style.cssText =
            'display:inline-flex;align-items:center;gap:4px;font-size:0.8rem;color:#F5C542;font-weight:600;';
          badge.textContent = `👁️ ${formatViews(count)} Views`;

          const shareBtn = createShareButton(cardTitle, fullUrl, true);
          wrap.appendChild(badge);
          wrap.appendChild(shareBtn);

          const meta = card.querySelector('.article-card-meta, .card-meta, .article-meta');
          if (meta) {
            meta.appendChild(wrap);
          } else {
            const body = card.querySelector('.article-card-body, .card-body') || card;
            const row = document.createElement('div');
            row.style.cssText = 'display:flex;align-items:center;justify-content:flex-end;margin-top:8px;';
            row.appendChild(wrap);
            body.appendChild(row);
          }
        })
        .catch(() => {});
    });
  }
})();
