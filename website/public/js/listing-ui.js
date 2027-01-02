/* Existing KrishnaVibez listing only: a progressive compact header + finite-control
   paginator. All original article cards stay in the HTML and in exact original order. */
(function () {
  'use strict';
  const PER_PAGE = 9;          // retain the existing card count per page
  const NUMBER_WINDOW = 10;    // controls, NOT a cap on the available article pages
  const STATE_KEY = 'kvHomeArticlePage';

  function compactHeader() {
    if (!document.body.classList.contains('kv-listing-view')) return;
    const menu = document.getElementById('mobileMenuBtn');
    const drawer = document.getElementById('mobileDrawer');
    const bottom = document.getElementById('mobileBottomNav');
    if (menu && drawer && bottom) {
      document.body.classList.add('kv-compact-nav-ready');
    }
  }

  function initPagination() {
    const grid = document.getElementById('articlesGrid');
    const host = document.getElementById('loadMoreWrap');
    const loadMore = document.getElementById('loadMoreBtn');
    if (!grid || !host || !loadMore || grid.dataset.kvPaginationInitialized) return;
    const cards = Array.from(grid.querySelectorAll(':scope > .article-card, :scope > article'));
    if (!cards.length) return;
    grid.dataset.kvPaginationInitialized = 'true';
    const totalPages = Math.ceil(cards.length / PER_PAGE);
    // Some earlier cards were hidden inline behind Load More; restore those on their actual page.
    const originalDisplay = cards.map(card => card.style.display === 'none' ? '' : card.style.display);
    const normalizePage = value => {
      const n = Number(value);
      return Number.isInteger(n) ? Math.min(totalPages, Math.max(1, n)) : 1;
    };
    let current = normalizePage(history.state && history.state[STATE_KEY]);
    let nav, status, controls;
    function remember(page, push) {
      const state = history.state && typeof history.state === 'object' && !Array.isArray(history.state)
        ? Object.assign({}, history.state) : {};
      state[STATE_KEY] = page;
      try {
        // Same URL: no canonical/query/hash change, and back/forward can restore article pages.
        if (push) history.pushState(state, '');
        else history.replaceState(state, '');
      } catch (_) { /* listing still works if History API is restricted */ }
    }
    function firstNumber(page) {
      // Stable groups of ten, with the final group shifted so the last page retains useful numbers.
      const group = Math.floor((page - 1) / NUMBER_WINDOW) * NUMBER_WINDOW + 1;
      return Math.min(group, Math.max(1, totalPages - NUMBER_WINDOW + 1));
    }
    function control(label, page, action) {
      const b = document.createElement('button');
      b.type = 'button';
      b.className = 'kv-page-control';
      b.textContent = label;
      b.dataset.kvAction = action;
      b.dataset.page = String(page);
      if (action === 'number') {
        b.setAttribute('aria-label', 'पेज ' + page + ' (Page ' + page + ')');
        if (page === current) b.setAttribute('aria-current', 'page');
      } else if (action === 'prev') {
        b.setAttribute('aria-label', 'पिछला पेज (Previous page)');
        b.title = 'पिछला पेज';
        b.disabled = current === 1;
      } else {
        b.setAttribute('aria-label', 'अगला पेज (Next page)');
        b.title = 'अगला पेज';
        b.disabled = current === totalPages;
      }
      b.addEventListener('click', () => {
        if (b.disabled || page === current) return;
        renderPage(page, true, action);
      });
      return b;
    }
    function renderPage(page, userAction = false, focusAction = '') {
      current = normalizePage(page);
      const start = (current - 1) * PER_PAGE;
      const end = Math.min(start + PER_PAGE, cards.length);
      cards.forEach((card, i) => {
        card.style.display = i >= start && i < end ? originalDisplay[i] : 'none';
      });
      if (status && controls) {
        status.textContent = 'पेज ' + current + ' / ' + totalPages + ' · लेख ' + (start + 1) + '–' + end + ' / ' + cards.length;
        nav.dataset.currentPage = String(current);
        nav.dataset.totalPages = String(totalPages);
        const f = document.createDocumentFragment();
        f.appendChild(control('‹', Math.max(1, current - 1), 'prev'));
        const first = firstNumber(current);
        const limit = Math.min(totalPages, first + NUMBER_WINDOW - 1);
        for (let page = first; page <= limit; page++) f.appendChild(control(String(page), page, 'number'));
        f.appendChild(control('›', Math.min(totalPages, current + 1), 'next'));
        controls.replaceChildren(f);
      }
      if (userAction) {
        remember(current, true);
        if (controls) {
          let focus = focusAction === 'number' ? controls.querySelector('[aria-current="page"]') :
            controls.querySelector('[data-kv-action="' + focusAction + '"]:not([disabled])');
          if (!focus) focus = controls.querySelector('[aria-current="page"]');
          if (focus) focus.focus({preventScroll:true});
        }
        grid.scrollIntoView({block:'start',behavior:matchMedia('(prefers-reduced-motion: reduce)').matches?'auto':'smooth'});
      }
    }

    // Keep the old Load More DOM and handler as a progressive fallback; hide only after init.
    loadMore.hidden = true;
    if (totalPages > 1) {
      nav = document.createElement('nav');
      nav.className = 'kv-pagination';
      nav.setAttribute('aria-label','लेख के पेज (Article pages)');
      status = document.createElement('p');
      status.className = 'kv-page-status';
      status.setAttribute('role','status');
      status.setAttribute('aria-live','polite');
      controls = document.createElement('div');
      controls.className = 'kv-page-controls';
      nav.append(status, controls);
      host.appendChild(nav);
    }
    renderPage(current);
    remember(current, false);
    window.addEventListener('popstate', event => {
      renderPage(normalizePage(event.state && event.state[STATE_KEY]));
    });
  }

  function init() {
    if (!document.body || !document.body.classList.contains('kv-listing-view')) return;
    compactHeader();
    initPagination();
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init, {once:true});
  else init();
})();
