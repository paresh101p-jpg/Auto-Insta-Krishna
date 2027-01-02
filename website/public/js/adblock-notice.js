(function(){
  function showAdblockPopup(){
    if (document.getElementById('kv-adblock-overlay')) return;
    var overlay = document.createElement('div');
    overlay.id = 'kv-adblock-overlay';
    overlay.style.cssText = 'position:fixed;inset:0;background:rgba(0,0,0,.72);z-index:999999;display:flex;align-items:center;justify-content:center;padding:16px;';
    overlay.innerHTML = '\
      <div style="max-width:420px;width:100%;background:#1a1408;color:#fff7df;border:1px solid #d4a017;border-radius:16px;padding:24px 20px;text-align:center;font-family:system-ui,-apple-system,sans-serif;box-shadow:0 10px 40px rgba(0,0,0,.5)">\
        <div style="font-size:28px;margin-bottom:8px">🙏</div>\
        <h2 style="margin:0 0 10px;font-size:22px;color:#ffd166">AdBlocker चालू है</h2>\
        <p style="margin:0 0 14px;line-height:1.6;font-size:15px;color:#f3e7c3">कृपया इस वेबसाइट के लिए AdBlocker बंद कर दें। इससे आपको विज्ञापन दिखेंगे और आप वेबसाइट बिना रुकावट इस्तेमाल कर पाएँगे।</p>\
        <p style="margin:0 0 18px;line-height:1.5;font-size:13px;color:#d8cfae">AdBlocker बंद करने के बाद नीचे बटन दबाएँ।</p>\
        <div style="display:flex;gap:10px;justify-content:center;flex-wrap:wrap">\
          <button id="kv-adblock-recheck" style="background:#f5c542;color:#1a1408;border:none;padding:11px 18px;border-radius:10px;font-weight:700;cursor:pointer;font-size:15px">मैंने AdBlock बंद कर दिया</button>\
          <button id="kv-adblock-close" style="background:transparent;color:#f3e7c3;border:1px solid #8a7a52;padding:11px 18px;border-radius:10px;cursor:pointer;font-size:14px">अभी जारी रखें</button>\
        </div>\
      </div>';
    document.body.appendChild(overlay);
    document.getElementById('kv-adblock-recheck').onclick = function(){
      overlay.remove();
      setTimeout(runCheck, 300);
    };
    document.getElementById('kv-adblock-close').onclick = function(){
      overlay.remove();
      // soft reminder later
      setTimeout(runCheck, 15000);
    };
  }

  function detectedByBait(){
    var bait = document.createElement('div');
    bait.className = 'adsbox ad-banner ad-unit ad-placement sponsored-banner';
    bait.style.cssText = 'position:absolute;left:-9999px;top:-9999px;width:1px;height:1px;pointer-events:none;';
    bait.innerHTML = '&nbsp;';
    document.body.appendChild(bait);
    var blocked = false;
    var style = window.getComputedStyle(bait);
    if (!bait || bait.offsetParent === null || bait.offsetHeight === 0 || style.display === 'none' || style.visibility === 'hidden') blocked = true;
    bait.remove();
    return blocked;
  }

  function runCheck(){
    if (!document.body) return;
    try {
      var blocked = detectedByBait();
      // also check if our ad script was blocked
      var adScript = document.querySelector('script[src*="bicea.org"],script[src*="quge5.com"]');
      var scriptBlocked = false;
      if (adScript) {
        // if script tag exists but global ad container didn't get expected fill, don't over-detect
      }
      if (blocked) showAdblockPopup();
    } catch(e) {}
  }


  function makeBannerBox(id) {
    var wrap = document.createElement('div');
    wrap.id = id;
    wrap.style.cssText = 'width:100%;display:flex;flex-direction:column;align-items:center;justify-content:center;padding:10px 0;margin:14px auto;overflow:hidden;clear:both;';
    return wrap;
  }


  function ensureSiteHeaderAndNav() {
    if (!document.body) return;
    // Fix relative assets/logo.png inside /articles/* pages
    document.querySelectorAll('.navbar img.brand-logo-img').forEach(function (im) {
      im.src = '/assets/logo-80.png';
      im.width = 40;
      im.height = 40;
      im.onerror = function () { im.onerror = null; im.src = '/assets/logo.png'; };
    });
    // Remove duplicate <header class="articles-hero"> on individual article pages
    if (document.querySelector('.article-wrap h1.article-title')) {
      var dupHdr = document.querySelector('header.articles-hero');
      if (dupHdr) dupHdr.remove();
    }
    if (!document.querySelector('link[href*="css/style.css"]')) {
      var st = document.createElement('link');
      st.rel = 'stylesheet';
      st.href = '/css/style.css?v=4.6';
      document.head.appendChild(st);
    }
    if (!document.querySelector('nav.navbar')) {
      var nav = document.createElement('nav');
      nav.className = 'navbar';
      nav.innerHTML =
        '<div class="nav-container">' +
          '<a href="/" class="brand-link">' +
            '<img src="/assets/logo-80.png" alt="Krishna Vibez Logo" class="brand-logo-img">' +
            '<div class="brand-text-wrap">' +
              '<span class="brand-name">KRISHNA VIBEZ</span>' +
              '<span class="brand-tagline">DIVINE INSPIRATION</span>' +
            '</div>' +
          '</a>' +
          '<div class="nav-center">' +
            '<a href="/" class="nav-link">होम (Home)</a>' +
            '<a href="/articles" class="nav-link active">ज्ञान लेख</a>' +
            '<a href="/feed" class="nav-link">दैनिक दर्शन</a>' +
            '<a href="/about" class="nav-link">हमारे बारे में</a>' +
            '<a href="/contact" class="nav-link">संपर्क</a>' +
          '</div>' +
          '<div class="nav-actions">' +
            '<a href="https://whatsapp.com/channel/0029VbDxJHk30LKNtj4Er62J" target="_blank" rel="noopener noreferrer" class="nav-social-btn whatsapp" title="WhatsApp Channel"><span>WhatsApp</span></a>' +
            '<a href="https://t.me/krishnavibezz" target="_blank" rel="noopener noreferrer" class="nav-social-btn telegram" title="Telegram Channel"><span>Telegram</span></a>' +
            '<a href="https://in.pinterest.com/MojiloMart/" target="_blank" rel="noopener noreferrer" class="nav-social-btn pinterest" title="Pinterest"><span>Pinterest</span></a>' +
          '</div>' +
        '</div>';
      document.body.prepend(nav);
    }
    if (!document.querySelector('script[src*="mobile-nav.js"]')) {
      var mn = document.createElement('script');
      mn.src = '/js/mobile-nav.js?v=20261021';
      mn.defer = true;
      document.body.appendChild(mn);
    }
  }

  function mountArticleAndHeaderAds() {
    if (!document.body) return;
    ensureSiteHeaderAndNav();
    // 1. Top Header Banner on any page (if not already mounted by mobile-nav.js)
    var topAd = document.getElementById('kv-top-header-ad');
    if (!topAd) {
      var nav = document.querySelector('nav.navbar') || document.querySelector('header');
      topAd = makeBannerBox('kv-top-header-ad');
      if (nav && nav.parentNode) nav.parentNode.insertBefore(topAd, nav.nextSibling);
      else document.body.prepend(topAd);
    }
    // The existing mobile-nav engine also invokes this one idempotent mount.
    window.kvMountExistingBanner(topAd);

    // 2. High-earning In-Article Placements on /articles/* pages
    var article = document.querySelector('article');
    if (article) {
      if (!document.getElementById('container-705b6a10fc0424ed4254274e8d414ada')) {
        var headings = article.querySelectorAll('h2');
        var anchor = headings.length >= 3 ? headings[2] : (headings.length >= 2 ? headings[1] : null);
        var nativeWrap = document.createElement('div');
        nativeWrap.className = 'kv-article-native-ad';
        nativeWrap.setAttribute('role', 'region'); nativeWrap.setAttribute('aria-label', 'Advertisement');
        nativeWrap.style.cssText = 'width:100%;max-width:100%;margin:22px auto;padding:12px 0;border-top:1px solid rgba(255,255,255,0.1);border-bottom:1px solid rgba(255,255,255,0.1);text-align:center;';
        var lbl = document.createElement('div');
        lbl.style.cssText = 'font-size:10px;letter-spacing:0.6px;text-transform:uppercase;color:#cbd5e1;margin-bottom:6px;';
        lbl.textContent = 'Sponsored';
        var cont = document.createElement('div');
        cont.id = 'container-705b6a10fc0424ed4254274e8d414ada';
        var sc = document.createElement('script');
        sc.async = true;
        sc.setAttribute('data-cfasync', 'false');
        sc.src = 'https://bicea.org/21/705b6a10fc0424ed4254274e8d414ada';
        nativeWrap.appendChild(lbl);
        nativeWrap.appendChild(sc);
        nativeWrap.appendChild(cont);
        if (anchor && anchor.parentNode) anchor.parentNode.insertBefore(nativeWrap, anchor);
        else article.appendChild(nativeWrap);
      }

      // A second horizontal placement would reuse the same banner code.
      // Existing static medium rectangles and native article placements remain unchanged.
    }

    ensureSingleSideBanner();
  }

  let sideAd = null, sideDismissed = false;
  function ensureSingleSideBanner() {
    const pc = matchMedia('(min-width: 1024px) and (hover: hover) and (pointer: fine)');
    const article = document.querySelector('.article-wrap');
    const minimumWidth = article ? 1220 : 1520;
    const main = Array.from(document.querySelectorAll('main, .main-container, .article-wrap, .articles-grid, .editorial-mission-section, .featured-articles-banner-wrap'))
      .filter(el => el.getClientRects().length && el.getBoundingClientRect().width > 0);
    const gutter = main.length ? Math.min(...main.map(el => document.documentElement.clientWidth - el.getBoundingClientRect().right)) : 0;
    const nav = document.querySelector('nav.navbar');
    const sticky = document.querySelector('.kv-desktop-banner-sticky:not([data-kv-banner-collapsed])');
    const headerHeight = Math.ceil((nav ? nav.getBoundingClientRect().height : 0) +
      (sticky ? sticky.getBoundingClientRect().height : 0));
    const top = headerHeight + 12;
    const available = innerHeight - top - 12;
    const fit = !sideDismissed && pc.matches && innerWidth >= minimumWidth && gutter >= 180 && available >= 644;
    if (!fit) {
      if (sideAd) sideAd.hidden = true;
      return;
    }
    if (!sideAd) {
      // Never request the same skyscraper unit twice, even if a legacy static frame exists.
      const existing = Array.from(document.querySelectorAll('iframe[src],iframe[data-kv-ad-src]')).find(frame => {
        try {
          const u = new URL(frame.getAttribute('data-kv-ad-src') || frame.getAttribute('src'), location.origin);
          return u.origin === location.origin && u.pathname === '/ads/ad-160x600.html';
        } catch (_) { return false; }
      });
      if (existing) return;
      sideAd = document.createElement('aside');
      sideAd.id = 'kv-sticky-ad-right';
      sideAd.className = 'kv-single-skyscraper';
      sideAd.setAttribute('role', 'region');
      sideAd.setAttribute('aria-label', 'Advertisement');
      const controls = document.createElement('div');
      controls.className = 'kv-side-ad-controls';
      const label = document.createElement('span');
      label.textContent = 'Advertisement';
      const close = document.createElement('button');
      close.type = 'button';
      close.setAttribute('aria-label', 'Close advertisement');
      close.textContent = '×';
      close.addEventListener('click', () => { sideDismissed = true; sideAd.hidden = true; });
      controls.append(label, close);
      const frame = document.createElement('iframe');
      frame.width = 160;
      frame.height = 600;
      frame.loading = 'lazy';
      frame.title = 'Adsterra skyscraper';
      frame.setAttribute('scrolling', 'no');
      sideAd.append(controls, frame);
      document.body.appendChild(sideAd);
    }
    sideAd.hidden = false;
    const sideHeight = Math.ceil(sideAd.getBoundingClientRect().height);
    if (sideHeight > available) { sideAd.hidden = true; return; }
    sideAd.style.top = Math.floor(top + (available - sideHeight) / 2) + 'px';
    const frame = sideAd.querySelector('iframe');
    if (!frame.getAttribute('src')) frame.src = '/ads/ad-160x600.html';
  }

  function bootKvExtras() {
    ensureSiteHeaderAndNav();
    var adsDone = false, requested = false;
    function runAds() {
      requested = true;
      if (adsDone || typeof window.kvMountExistingBanner !== 'function') return;
      adsDone = true;
      mountArticleAndHeaderAds();
    }
    window.addEventListener('kv:banner-ready', function () { if (requested) runAds(); });
    window.addEventListener('kv:banner-layout', function () { if (adsDone) ensureSingleSideBanner(); });
    window.addEventListener('resize', function () { if (adsDone) ensureSingleSideBanner(); }, {passive:true});
    ['pointerdown', 'scroll', 'keydown', 'touchstart'].forEach(function (ev) {
      window.addEventListener(ev, runAds, { once: true, passive: true });
    });
    function scheduleAds() { setTimeout(runAds, document.querySelector('.article-wrap') ? 400 : 3500); }
    if (document.readyState === 'complete') scheduleAds();
    else window.addEventListener('load', scheduleAds, {once:true});
    setTimeout(runCheck, 2500);
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', bootKvExtras);
  else bootKvExtras();
})();
