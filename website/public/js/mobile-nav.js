/**
 * KRISHNA VIBEZ - Mobile Navigation Engine (mobile-nav.js)
 * Provides seamless mobile drawer navigation, hamburger menu, and app-like sticky bottom nav bar.
 */

(function () {
  'use strict';

  // One shared mount authority for existing header/end banner placements.  
  // Measure the actual container, not just the viewport, before requesting the
  // vendor's existing fixed creative. Never crop or stretch a 320/728 banner.
  window.kvMountExistingBanner = function (wrap, lazy = false) {
    if (!wrap || !['kv-top-header-ad', 'kv-article-bottom-ad'].includes(wrap.id)) return false;
    if (wrap.dataset.kvBannerMounted || wrap.querySelector('iframe')) return true;
    wrap.style.boxSizing = 'border-box';
    wrap.style.width = '100%';
    wrap.style.maxWidth = '100%';
    wrap.style.minWidth = '0';
    // A 320px phone cannot accommodate 320px + 16px of padding.
    wrap.style.paddingLeft = '0';
    wrap.style.paddingRight = '0';
    const width = Math.floor(wrap.clientWidth);
    const desktop = window.innerWidth >= 768 && width >= 728;
    const creative = desktop ? {width: 728, height: 90, file: 'ad-728x90.html'} :
      (width >= 320 ? {width: 320, height: 50, file: 'ad-320x50.html'} : null);
    // Hidden/narrow/zero-width containers get no request, not a clipped ad.
    if (!creative || wrap.getClientRects().length === 0) return false;
    wrap.setAttribute('role', 'region');
    wrap.setAttribute('aria-label', 'Advertisement');
    const label = document.createElement('span');
    label.textContent = 'Advertisement';
    label.style.cssText = 'font-size:10px;letter-spacing:0.6px;text-transform:uppercase;color:#cbd5e1;margin-bottom:3px;';
    const iframe = document.createElement('iframe');
    iframe.width = creative.width;
    iframe.height = creative.height;
    iframe.title = 'Adsterra banner ' + creative.width + 'x' + creative.height;
    iframe.setAttribute('scrolling', 'no');
    if (lazy) iframe.loading = 'lazy';
    iframe.style.cssText = 'border:0;display:block;max-width:100%;overflow:hidden;';
    iframe.style.width = creative.width + 'px';
    iframe.style.height = creative.height + 'px';
    // Mark first to prevent competing bootstraps requesting another iframe.
    wrap.dataset.kvBannerMounted = creative.width + 'x' + creative.height;
    iframe.src = '/ads/' + creative.file;
    wrap.append(label, iframe);
    return true;
  };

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
    window.addEventListener('load', function () { setTimeout(mountTopAdLazy, 3500); });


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
