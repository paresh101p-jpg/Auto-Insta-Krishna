/**
 * KRISHNA VIBEZ - Mobile Navigation Engine (mobile-nav.js)
 * Provides seamless mobile drawer navigation, hamburger menu, and app-like sticky bottom nav bar.
 */

(function () {
  'use strict';

  // One authority for fixed-size existing Adsterra banners. Exactly one horizontal creative
  // is requested per document; on a resize hide it rather than shrink or request it again.
  const BANNERS = {
    desktop: {width: 728, height: 90, file: 'ad-728x90.html'},
    mobile: {width: 320, height: 50, file: 'ad-320x50.html'}
  };
  const isArticleDetail = () => /^\/articles\/[^/]+(?:\/)?$/i.test(location.pathname) &&
    !/^\/articles\/(?:index|about|contact|privacy-policy|terms|disclaimer)(?:\.html)?\/?$/i.test(location.pathname);
  const pc = matchMedia('(min-width: 1024px) and (hover: hover) and (pointer: fine)');
  let horizontal = null, dismissed = false, requested = false;
  function bannerPath(frame) {
    const value = frame.getAttribute('data-kv-ad-src') || frame.getAttribute('src');
    try {
      const u = new URL(value, location.origin);
      return u.origin === location.origin ? u.pathname : '';
    } catch (_) { return ''; }
  }
  function exactFrames(file) {
    return Array.from(document.querySelectorAll('iframe[src], iframe[data-kv-ad-src]'))
      .filter(f => bannerPath(f) === '/ads/' + file);
  }
  function slot(frame) {
    return frame.closest('.ad-slot, #kv-top-header-ad, #kv-article-bottom-ad') || frame.parentElement;
  }
  function collapse(el, value) {
    if (el) el.toggleAttribute('data-kv-banner-collapsed', !!value);
  }
  function scrollOffset(navHeight, bannerHeight) {
    document.documentElement.style.setProperty('--kv-nav-height', navHeight + 'px');
    document.documentElement.style.setProperty('--kv-banner-offset', navHeight + bannerHeight + 12 + 'px');
  }
  function updateBannerGeometry() {
    const nav = document.querySelector('nav.navbar');
    const navHeight = nav ? Math.ceil(nav.getBoundingClientRect().height) : 0;
    if (!horizontal || dismissed) {
      scrollOffset(navHeight, 0);
      document.documentElement.classList.remove('kv-desktop-banner-active');
      return;
    }
    const {wrap, creative, frame} = horizontal;
    // Measure the selected slot itself, not merely its parent or the viewport.
    // This also allows a previously collapsed slot to recover without a new request.
    const fitsFormat = creative.width === 728 ? innerWidth >= 768 : innerWidth < 768;
    collapse(wrap, !fitsFormat);
    const actualWidth = Math.floor(wrap.getBoundingClientRect().width);
    const fits = fitsFormat && actualWidth >= creative.width;
    collapse(wrap, !fits);
    let sticky = fits && creative.width === 728 && isArticleDetail() && pc.matches && innerHeight >= 560;
    wrap.classList.toggle('kv-desktop-banner-sticky', sticky);
    // The separate close-control row is included in the measured banner height.
    const bannerHeight = sticky ? Math.ceil(wrap.getBoundingClientRect().height) : 0;
    if (sticky && innerHeight - navHeight - bannerHeight < 220) {
      sticky = false;
      wrap.classList.remove('kv-desktop-banner-sticky');
    }
    document.documentElement.classList.toggle('kv-desktop-banner-active', sticky);
    scrollOffset(navHeight, sticky ? bannerHeight : 0);
    // Do not even request a selected static creative until its slot actually fits.
    // A resize restores the existing iframe; it never assigns a second src.
    if (fits && frame.hasAttribute('data-kv-ad-src') && !frame.getAttribute('src')) {
      frame.src = frame.getAttribute('data-kv-ad-src');
    }
    window.dispatchEvent(new Event('kv:banner-layout'));
  }
  function activateHorizontal(wrap, creative) {
    if (dismissed || !creative || requested) return false;
    requested = true;
    const existing = exactFrames(creative.file);
    const existingFrame = existing[0];
    let frame = existingFrame;
    if (frame) {
      const originalWrap = slot(frame);
      if (originalWrap && originalWrap !== wrap) collapse(wrap, true);
      wrap = originalWrap || wrap;
    } else {
      frame = document.createElement('iframe');
      frame.width = creative.width;
      frame.height = creative.height;
      frame.title = 'Adsterra banner ' + creative.width + 'x' + creative.height;
      frame.setAttribute('scrolling', 'no');
      frame.setAttribute('data-kv-ad-src', '/ads/' + creative.file);
      wrap.appendChild(frame);
    }
    wrap.classList.add('kv-owned-horizontal-banner');
    wrap.style.boxSizing = 'border-box';
    wrap.style.width = '100%';
    wrap.style.paddingInline = '0';
    wrap.style.minWidth = '0';
    wrap.style.maxWidth = '100%';
    wrap.setAttribute('role', 'region');
    wrap.setAttribute('aria-label', 'Advertisement');
    frame.style.cssText += ';border:0;display:block;width:' + creative.width + 'px;height:' + creative.height + 'px;max-width:none;flex-shrink:0';
    // Keep dismiss controls in their own in-flow header above the creative; never
    // place a clickable overlay on top of any part of the paid ad iframe.
    let controls = wrap.querySelector('.kv-banner-controls');
    if (!controls) {
      controls = document.createElement('div');
      controls.className = 'kv-banner-controls';
      const label = document.createElement('span');
      label.className = 'kv-banner-label';
      label.textContent = 'Advertisement';
      controls.appendChild(label);
      wrap.prepend(controls);
    }
    if (creative.width === 728 && isArticleDetail() && !controls.querySelector('.kv-banner-close')) {
      const close = document.createElement('button');
      close.type = 'button';
      close.className = 'kv-banner-close';
      close.setAttribute('aria-label', 'Close advertisement');
      close.textContent = '×';
      close.addEventListener('click', function () {
        dismissed = true;
        collapse(wrap, true);
        updateBannerGeometry();
        window.dispatchEvent(new Event('kv:banner-layout'));
        const next = document.querySelector('nav.navbar a');
        if (next) next.focus({preventScroll: true});
      });
      controls.appendChild(close);
    }
    // Only selected creative is activated. Known static alternatives stay inert.
    for (const candidate of [...exactFrames(BANNERS.desktop.file), ...exactFrames(BANNERS.mobile.file)]) {
      if (candidate !== frame) {
        // Known alternate wrappers have inert data-src in corrected source.
        collapse(slot(candidate), true);
      }
    }
    horizontal = {wrap, creative, frame};
    updateBannerGeometry();
    return true;
  }
  window.kvMountExistingBanner = function (wrap) {
    if (!wrap || dismissed) return false;
    if (wrap.id === 'kv-article-bottom-ad') {
      collapse(wrap, true);
      return false; // the top placement already owns this code
    }
    if (wrap.id !== 'kv-top-header-ad') return false;
    if (horizontal) {
      if (wrap !== horizontal.wrap) collapse(wrap, true);
      updateBannerGeometry();
      return true;
    }
    wrap.style.paddingInline = '0';
    const available = Math.floor(wrap.clientWidth || wrap.parentElement?.clientWidth || 0);
    const creative = innerWidth >= 768 && available >= 728 ? BANNERS.desktop :
      (innerWidth < 768 && available >= 320 ? BANNERS.mobile : null);
    if (!creative) {
      collapse(wrap, true);
      for (const candidate of [...exactFrames(BANNERS.desktop.file), ...exactFrames(BANNERS.mobile.file)]) collapse(slot(candidate), true);
      return false;
    }
    collapse(wrap, false);
    return activateHorizontal(wrap, creative);
  };
  window.kvRefreshBannerLayout = updateBannerGeometry;
  window.addEventListener('resize', function () {
    const wrap = document.getElementById('kv-top-header-ad');
    if (!horizontal && !dismissed && wrap) window.kvMountExistingBanner(wrap);
    else updateBannerGeometry();
  }, {passive: true});
  if (pc.addEventListener) pc.addEventListener('change', updateBannerGeometry);
  if (typeof ResizeObserver === 'function') {
    const watchNav = () => {
      const nav = document.querySelector('nav.navbar');
      if (nav) new ResizeObserver(updateBannerGeometry).observe(nav);
    };
    if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', watchNav, {once:true});
    else watchNav();
  }
  window.dispatchEvent(new Event('kv:banner-ready'));

  let restoreDrawerFocus = null;
  function updateDrawerControls(open) {
    for (const id of ['mobileMenuBtn', 'bNavMenu']) {
      const btn = document.getElementById(id);
      if (btn) {
        btn.setAttribute('aria-controls', 'mobileDrawer');
        btn.setAttribute('aria-expanded', String(open));
      }
    }
  }

  // Toggle drawer state
  window.toggleMobileNav = function (e) {
    if (e) {
      e.preventDefault();
      e.stopPropagation();
    }
    const drawer = document.getElementById('mobileDrawer');
    const overlay = document.getElementById('mobileDrawerOverlay');
    const hamburger = document.getElementById('mobileMenuBtn');
    const isOpen = drawer && drawer.classList.contains('open');

    if (isOpen) {
      closeMobileNav();
    } else {
      openMobileNav();
    }
  };

  window.openMobileNav = function () {
    const drawer = document.getElementById('mobileDrawer');
    const overlay = document.getElementById('mobileDrawerOverlay');
    const hamburger = document.getElementById('mobileMenuBtn');

    if (!drawer) return;
    restoreDrawerFocus = document.activeElement;
    drawer.inert = false;
    drawer.setAttribute('aria-hidden', 'false');
    drawer.classList.add('open');
    updateDrawerControls(true);
    const close = drawer.querySelector('.drawer-close-btn');
    if (close) close.focus();
    if (overlay) overlay.classList.add('open');
    if (hamburger) hamburger.classList.add('active');
    document.body.classList.add('mobile-nav-lock');
  };

  window.closeMobileNav = function (e) {
    if (e && e.stopPropagation) e.stopPropagation();
    const drawer = document.getElementById('mobileDrawer');
    const overlay = document.getElementById('mobileDrawerOverlay');
    const hamburger = document.getElementById('mobileMenuBtn');

    if (!drawer || !drawer.classList.contains('open')) return;
    if (restoreDrawerFocus && restoreDrawerFocus.isConnected && restoreDrawerFocus.focus) restoreDrawerFocus.focus();
    restoreDrawerFocus = null;
    drawer.classList.remove('open');
    drawer.setAttribute('aria-hidden', 'true');
    drawer.inert = true;
    updateDrawerControls(false);
    if (overlay) overlay.classList.remove('open');
    if (hamburger) hamburger.classList.remove('active');
    document.body.classList.remove('mobile-nav-lock');
  };

  // Build and inject HTML components if missing
  function initMobileNav() {
    if (window.__kvMobileNavInitialized) return;
    window.__kvMobileNavInitialized = true;
    const currentPath = window.location.pathname.toLowerCase();
    const currentHash = window.location.hash.toLowerCase();

    // 1. Ensure Hamburger Button in Top Navbar
    const navContainer = document.querySelector('.navbar .nav-container');
    if (navContainer && !document.getElementById('mobileMenuBtn')) {
      const navActions = navContainer.querySelector('.nav-actions');
      const btn = document.createElement('button');
      btn.id = 'mobileMenuBtn';
      btn.className = 'mobile-menu-btn';
      btn.setAttribute('aria-label', 'मेनू खोलें (Open Menu)');
      btn.innerHTML = `
        <span class="bar bar-1"></span>
        <span class="bar bar-2"></span>
        <span class="bar bar-3"></span>
      `;
      btn.addEventListener('click', window.toggleMobileNav);

      if (navActions) {
        navActions.appendChild(btn);
      } else {
        navContainer.appendChild(btn);
      }
    }

    // 2. Ensure Mobile Drawer Overlay & Drawer in Body
    if (!document.getElementById('mobileDrawer')) {
      const overlay = document.createElement('div');
      overlay.id = 'mobileDrawerOverlay';
      overlay.className = 'mobile-drawer-overlay';
      overlay.addEventListener('click', window.closeMobileNav);

      const drawer = document.createElement('div');
      drawer.id = 'mobileDrawer';
      drawer.className = 'mobile-drawer';
      drawer.setAttribute('role', 'dialog');
      drawer.setAttribute('aria-modal', 'true');
      drawer.setAttribute('aria-label', 'मुख्य मेनू');
      drawer.setAttribute('aria-hidden', 'true');
      drawer.inert = true;
      drawer.innerHTML = `
        <div class="drawer-header">
          <a href="/" class="drawer-brand" onclick="closeMobileNav()">
            <img src="/assets/logo-80.png" alt="Krishna Vibez" class="drawer-logo">
            <div class="drawer-brand-text">
              <span class="drawer-brand-name">KRISHNA VIBEZ</span>
              <span class="drawer-brand-sub">दैनिक दिव्य दर्शन</span>
            </div>
          </a>
          <button class="drawer-close-btn" onclick="closeMobileNav()" aria-label="बंद करें">✕</button>
        </div>

        <div class="drawer-body">
          <div class="drawer-nav-group">
            <div class="drawer-group-title">मुख्य मेनू</div>
            <a href="/" class="drawer-nav-link ${currentPath.endsWith('index.html') || currentPath === '/' || currentPath.endsWith('/') ? 'active' : ''}" onclick="closeMobileNav()">
              <span class="nav-ico">🏠</span>
              <span class="nav-txt">मुख्य पृष्ठ (Home)</span>
            </a>
            <a href="/articles" class="drawer-nav-link ${currentPath.includes('article') ? 'active' : ''}" onclick="closeMobileNav()">
              <span class="nav-ico">📖</span>
              <span class="nav-txt">विशेष आध्यात्मिक लेख</span>
              <span class="nav-badge">नया</span>
            </a>
            <a href="/feed" class="drawer-nav-link" onclick="closeMobileNav()">
              <span class="nav-ico">🪷</span>
              <span class="nav-txt">दैनिक दिव्य दर्शन</span>
            </a>
            <a href="/about" class="drawer-nav-link ${currentPath.includes('about') ? 'active' : ''}" onclick="closeMobileNav()">
              <span class="nav-ico">🕉️</span>
              <span class="nav-txt">हमारे बारे में (About Us)</span>
            </a>
            <a href="/contact" class="drawer-nav-link ${currentPath.includes('contact') ? 'active' : ''}" onclick="closeMobileNav()">
              <span class="nav-ico">✉️</span>
              <span class="nav-txt">संपर्क करें (Contact)</span>
            </a>
          </div>

          <div class="drawer-divider"></div>

          <div class="drawer-nav-group">
            <div class="drawer-group-title">कानूनी नीतियां (Policies)</div>
            <a href="/privacy-policy" class="drawer-nav-link sub ${currentPath.includes('privacy') ? 'active' : ''}" onclick="closeMobileNav()">
              <span class="nav-ico">🛡️</span>
              <span class="nav-txt">गोपनीयता नीति (Privacy Policy)</span>
            </a>
            <a href="/terms" class="drawer-nav-link sub ${currentPath.includes('terms') ? 'active' : ''}" onclick="closeMobileNav()">
              <span class="nav-ico">⚖️</span>
              <span class="nav-txt">नियम एवं शर्तें (Terms)</span>
            </a>
            <a href="/disclaimer" class="drawer-nav-link sub ${currentPath.includes('disclaimer') ? 'active' : ''}" onclick="closeMobileNav()">
              <span class="nav-ico">⚠️</span>
              <span class="nav-txt">अस्वीकरण (Disclaimer)</span>
            </a>
          </div>

          <div class="drawer-divider"></div>

          <div class="drawer-social-section">
            <div class="drawer-group-title">✨ सोशल मीडिया पर जुड़ें</div>
            <div class="drawer-social-grid">
              <a href="https://whatsapp.com/channel/0029VbDxJHk30LKNtj4Er62J" target="_blank" rel="noopener noreferrer" class="d-soc-btn whatsapp">
                <span>WhatsApp</span>
              </a>
              <a href="https://t.me/krishnavibezz" target="_blank" rel="noopener noreferrer" class="d-soc-btn telegram">
                <span>Telegram</span>
              </a>
              <a href="https://www.instagram.com/krishnavibez/" target="_blank" rel="noopener noreferrer" class="d-soc-btn instagram">
                <span>Instagram</span>
              </a>
              <a href="https://www.facebook.com/1808917602588221" target="_blank" rel="noopener noreferrer" class="d-soc-btn facebook">
                <span>Facebook</span>
              </a>
              <a href="https://in.pinterest.com/MojiloMart/" target="_blank" rel="noopener noreferrer" class="d-soc-btn pinterest">
                <span>Pinterest</span>
              </a>
            </div>
          </div>
        </div>
      `;

      document.body.appendChild(overlay);
      document.body.appendChild(drawer);
    }

    // 3. Ensure App-Style Sticky Bottom Nav Bar
    if (!document.getElementById('mobileBottomNav')) {
      const bottomNav = document.createElement('nav');
      bottomNav.id = 'mobileBottomNav';
      bottomNav.className = 'mobile-bottom-nav';

      const isHome = currentPath.endsWith('index.html') || currentPath === '/' || currentPath.endsWith('/');
      const isArticles = currentPath.includes('article');

      bottomNav.innerHTML = `
        <a href="/" class="b-nav-item ${isHome && !window.location.hash.includes('feed') ? 'active' : ''}" id="bNavHome">
          <span class="b-nav-icon">🏠</span>
          <span class="b-nav-label">होम</span>
        </a>
        <a href="/articles" class="b-nav-item ${isArticles ? 'active' : ''}" id="bNavArticles">
          <span class="b-nav-icon">📖</span>
          <span class="b-nav-label">ज्ञान लेख</span>
        </a>
        <a href="/feed" class="b-nav-item ${currentPath === '/feed' || currentPath === '/feed.html' ? 'active' : ''}" id="bNavFeed">
          <span class="b-nav-icon">🪷</span>
          <span class="b-nav-label">दर्शन</span>
        </a>
        <a href="https://whatsapp.com/channel/0029VbDxJHk30LKNtj4Er62J" target="_blank" rel="noopener noreferrer" class="b-nav-item b-nav-wa" id="bNavWa" title="WhatsApp Channel">
          <span class="b-nav-icon">💬</span>
          <span class="b-nav-label">WhatsApp</span>
        </a>
        <button type="button" class="b-nav-item b-nav-menu-btn" onclick="toggleMobileNav(event)" id="bNavMenu">
          <span class="b-nav-icon">☰</span>
          <span class="b-nav-label">मेनू</span>
        </button>
      `;

      document.body.appendChild(bottomNav);
    }
    updateDrawerControls(false);
    // 4. Top Header Responsive Adsterra Banner (deferred until first interaction or 3.5s for 95+ PageSpeed)
    function mountTopAdLazy() {
      const navbar = document.querySelector('nav.navbar');
      let adWrap = document.getElementById('kv-top-header-ad');
      if (!adWrap) {
        adWrap = document.createElement('div');
        adWrap.id = 'kv-top-header-ad';
        adWrap.style.cssText = 'width:100%;display:flex;flex-direction:column;align-items:center;justify-content:center;padding:8px 0 4px;margin:0 auto;overflow:hidden;position:relative;z-index:5;';
        if (navbar && navbar.parentNode) navbar.parentNode.insertBefore(adWrap, navbar.nextSibling);
        else if (document.body) document.body.prepend(adWrap);
      }
      window.kvMountExistingBanner(adWrap);
    }
    ['pointerdown', 'scroll', 'keydown', 'touchstart'].forEach(function (ev) {
      window.addEventListener(ev, mountTopAdLazy, { once: true, passive: true });
    });
    if (document.readyState === 'complete') setTimeout(mountTopAdLazy, 3500);
    else window.addEventListener('load', function () { setTimeout(mountTopAdLazy, 3500); }, {once: true});


    // Close on Escape key
    document.addEventListener('keydown', function (e) {
      const drawer = document.getElementById('mobileDrawer');
      if (!drawer || !drawer.classList.contains('open')) return;
      if (e.key === 'Escape') {
        closeMobileNav();
      } else if (e.key === 'Tab') {
        const controls = Array.from(drawer.querySelectorAll('a[href], button:not([disabled])'));
        if (!controls.length) return;
        const first = controls[0], last = controls[controls.length - 1];
        if (e.shiftKey && document.activeElement === first) { e.preventDefault(); last.focus(); }
        else if (!e.shiftKey && document.activeElement === last) { e.preventDefault(); first.focus(); }
      }
    });
  }

  // Auto initialize on DOM ready
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', initMobileNav);
  } else {
    initMobileNav();
  }
})();


/* Theme enhancement is independent of navigation and the banner engine above. */
(function () {
  'use strict';
  if (window.top !== window.self || window.__kvThemeStarted) return;
  window.__kvThemeStarted = true;
  const key = 'kv-theme-v1';
  const root = document.documentElement;
  // Preserve an explicitly selected Dark mode; fresh, corrupt, or unavailable storage defaults to Light.
  const getTheme = () => { try { return localStorage.getItem(key) === 'dark' ? 'dark' : 'light'; } catch (_) { return 'light'; } };
  const apply = (theme, button) => {
    root.dataset.kvTheme = theme;
    if (button) {
      const light = theme === 'light';
      button.setAttribute('aria-pressed', String(light));
      const next = light ? 'Dark mode / डार्क थीम' : 'Light mode / लाइट थीम';
      button.setAttribute('aria-label', next);
      button.title = next;
      button.querySelector('.kv-theme-icon').textContent = light ? '☾' : '☀';
      button.querySelector('.kv-theme-label').textContent = light ? 'Dark' : 'Light';
    }
  };
  function start() {
    const navbar = document.querySelector('.navbar .nav-container');
    const article = document.querySelector('.article-wrap, .article-page-wrapper');
    if (!navbar && !article) return;
    // Select the stored/default mode before requesting the theme layer so it
    // can paint the correct palette immediately, rather than swapping after load.
    apply(getTheme());
    const link = document.createElement('link');
    link.rel = 'stylesheet';
    link.setAttribute('blocking', 'render');
    link.href = '/css/theme.css?v=20270102-1';
    link.id = 'kv-theme-css';
    link.addEventListener('load', function () {
      if (document.getElementById('kv-theme-toggle')) return;
      const button = document.createElement('button');
      button.type = 'button';
      button.id = 'kv-theme-toggle';
      button.className = 'kv-theme-toggle';
      button.innerHTML = '<span aria-hidden="true" class="kv-theme-icon"></span><span aria-hidden="true" class="kv-theme-label"></span>';
      if (navbar) {
        const parent = navbar.querySelector('.nav-actions') || navbar;
        const menu = parent.querySelector('.mobile-menu-btn');
        parent.insertBefore(button, menu || null);
      } else {
        // A number of older article pages have no top navigation. Give the
        // preference its own in-flow row inside the content, never an ad overlay.
        const row = document.createElement('div');
        row.className = 'kv-theme-legacy-row';
        row.appendChild(button);
        article.prepend(row);
      }
      apply(getTheme(), button);
      button.addEventListener('click', function () {
        const mode = root.dataset.kvTheme === 'light' ? 'dark' : 'light';
        apply(mode, button);
        try { localStorage.setItem(key, mode); } catch (_) {}
      });
      window.addEventListener('storage', function (e) {
        if (e.key === key || e.key === null) apply(getTheme(), button);
      });
      // Only decoration animates once on actual visibility. Content is never
      // hidden. No continuous animation loop or scrolling listener.
      if ('IntersectionObserver' in window && !matchMedia('(prefers-reduced-motion: reduce)').matches) {
        const observer = new IntersectionObserver(entries => {
          for (const entry of entries) {
            if (!entry.isIntersecting) continue;
            if (!matchMedia('(prefers-reduced-motion: reduce)').matches) entry.target.classList.add('kv-wave-seen');
            observer.unobserve(entry.target);
          }
        }, {threshold: 0.18});
        for (const card of document.querySelectorAll('.article-card, .home-article-card, .post-card')) observer.observe(card);
      }
      root.classList.add('kv-theme-ready');
    }, {once:true});
    document.head.appendChild(link);
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start, {once:true});
  else start();
})();
