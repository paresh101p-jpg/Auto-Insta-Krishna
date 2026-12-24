/**
 * KRISHNA VIBEZ - Mobile Navigation Engine (mobile-nav.js)
 * Provides seamless mobile drawer navigation, hamburger menu, and app-like sticky bottom nav bar.
 */

(function () {
  'use strict';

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

    if (drawer) drawer.classList.add('open');
    if (overlay) overlay.classList.add('open');
    if (hamburger) hamburger.classList.add('active');
    document.body.classList.add('mobile-nav-lock');
  };

  window.closeMobileNav = function (e) {
    if (e && e.stopPropagation) e.stopPropagation();
    const drawer = document.getElementById('mobileDrawer');
    const overlay = document.getElementById('mobileDrawerOverlay');
    const hamburger = document.getElementById('mobileMenuBtn');

    if (drawer) drawer.classList.remove('open');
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
            <a href="/#feed" class="drawer-nav-link" onclick="closeMobileNav()">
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
        <a href="/#feed" class="b-nav-item ${window.location.hash.includes('feed') ? 'active' : ''}" id="bNavFeed">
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
    // 4. Top Header Responsive Adsterra Banner (deferred until first interaction or 3.5s for 95+ PageSpeed)
    function mountTopAdLazy() {
      if (window.__kvTopAdMounted) return;
      window.__kvTopAdMounted = true;
      const navbar = document.querySelector('nav.navbar');
      const isDesktop = window.innerWidth >= 768;
      let adWrap = document.getElementById('kv-top-header-ad');
      if (!adWrap) {
        adWrap = document.createElement('div');
        adWrap.id = 'kv-top-header-ad';
        adWrap.style.cssText = 'width:100%;display:flex;flex-direction:column;align-items:center;justify-content:center;padding:8px 8px 4px;margin:0 auto;overflow:hidden;position:relative;z-index:5;';
        if (navbar && navbar.parentNode) navbar.parentNode.insertBefore(adWrap, navbar.nextSibling);
        else if (document.body) document.body.prepend(adWrap);
      }
      adWrap.setAttribute('role', 'region');
      adWrap.setAttribute('aria-label', 'Advertisement');
      adWrap.innerHTML = isDesktop
        ? '<span style="font-size:10px;letter-spacing:0.6px;text-transform:uppercase;color:#cbd5e1;margin-bottom:3px;">Advertisement</span><iframe src="/ads/ad-728x90.html" width="728" height="90" title="Adsterra banner 728x90" scrolling="no" style="border:0;max-width:100%;display:block;overflow:hidden;"></iframe>'
        : '<span style="font-size:10px;letter-spacing:0.6px;text-transform:uppercase;color:#cbd5e1;margin-bottom:3px;">Advertisement</span><iframe src="/ads/ad-320x50.html" width="320" height="50" title="Adsterra banner 320x50" scrolling="no" style="border:0;max-width:100%;display:block;overflow:hidden;"></iframe>';
    }
    ['pointerdown', 'scroll', 'keydown', 'touchstart'].forEach(function (ev) {
      window.addEventListener(ev, mountTopAdLazy, { once: true, passive: true });
    });
    window.addEventListener('load', function () { setTimeout(mountTopAdLazy, 3500); });


    // Close on Escape key
    document.addEventListener('keydown', function (e) {
      if (e.key === 'Escape') {
        closeMobileNav();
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
