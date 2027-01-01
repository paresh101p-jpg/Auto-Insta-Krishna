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
    var isDesktop = window.innerWidth >= 768;
    var wrap = document.createElement('div');
    wrap.id = id;
    wrap.setAttribute('role', 'region'); wrap.setAttribute('aria-label', 'Advertisement');
    wrap.style.cssText = 'width:100%;display:flex;flex-direction:column;align-items:center;justify-content:center;padding:10px 8px;margin:14px auto;overflow:hidden;clear:both;';
    wrap.innerHTML = isDesktop
      ? '<span style="font-size:10px;letter-spacing:0.6px;text-transform:uppercase;color:#cbd5e1;margin-bottom:4px;">Advertisement</span><iframe src="/ads/ad-728x90.html" width="728" height="90" loading="lazy" title="Adsterra banner 728x90" scrolling="no" style="border:0;max-width:100%;display:block;overflow:hidden;"></iframe>'
      : '<span style="font-size:10px;letter-spacing:0.6px;text-transform:uppercase;color:#cbd5e1;margin-bottom:4px;">Advertisement</span><iframe src="/ads/ad-320x50.html" width="320" height="50" loading="lazy" title="Adsterra banner 320x50" scrolling="no" style="border:0;max-width:100%;display:block;overflow:hidden;"></iframe>';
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
    if (!document.getElementById('kv-top-header-ad')) {
      var nav = document.querySelector('nav.navbar') || document.querySelector('header');
      var topAd = makeBannerBox('kv-top-header-ad');
      if (nav && nav.parentNode) nav.parentNode.insertBefore(topAd, nav.nextSibling);
      else document.body.prepend(topAd);
    }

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

      if (!document.getElementById('kv-article-bottom-ad')) {
        var endAd = makeBannerBox('kv-article-bottom-ad');
        if (article.parentNode) article.parentNode.insertBefore(endAd, article.nextSibling);
      }
    }

    // 3. Left & Right Sticky 160x600 Skyscraper Ads on wide desktop screens (>= 1540px, zero overlap)
    var minW = document.querySelector('.article-wrap') ? 1220 : 1520;
    if (window.innerWidth >= minW && !document.getElementById('kv-sticky-ad-left')) {
      ['left', 'right'].forEach(function (side) {
        var box = document.createElement('div');
        box.id = 'kv-sticky-ad-' + side;
        box.setAttribute('role', 'region'); box.setAttribute('aria-label', 'Advertisement');
        box.style.cssText = 'position:fixed;' + side + ':10px;top:50%;transform:translateY(-50%);z-index:40;width:160px;display:flex;flex-direction:column;align-items:center;';
        box.innerHTML =
          '<span style="font-size:10px;letter-spacing:0.6px;text-transform:uppercase;color:#cbd5e1;margin-bottom:3px;">Ad</span>' +
          '<iframe src="/ads/ad-160x600.html" width="160" height="600" loading="lazy" title="Adsterra skyscraper ' + side + '" scrolling="no" style="border:0;width:160px;height:600px;display:block;overflow:hidden;border-radius:8px;"></iframe>';
        document.body.appendChild(box);
      });
    }

  }

  function bootKvExtras() {
    ensureSiteHeaderAndNav();
    var adsDone = false;
    function runAds() {
      if (adsDone) return;
      adsDone = true;
      mountArticleAndHeaderAds();
    }
    ['pointerdown', 'scroll', 'keydown', 'touchstart'].forEach(function (ev) {
      window.addEventListener(ev, runAds, { once: true, passive: true });
    });
    window.addEventListener('load', function () { setTimeout(runAds, document.querySelector('.article-wrap') ? 400 : 3500); });
    setTimeout(runCheck, 2500);
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', bootKvExtras);
  else bootKvExtras();
})();
