(function () {
  const root = document.documentElement;
  const memory = new Map();
  const storage = {
    get(key) {
      if (memory.has(key)) return memory.get(key);
      try { return localStorage.getItem(key); } catch (_) { return null; }
    },
    set(key, value) {
      memory.set(key, value);
      try { localStorage.setItem(key, value); return true; } catch (_) { return false; }
    }
  };
  const storedTheme = storage.get('adrichops-theme') === 'light' ? 'light' : 'dark';
  root.setAttribute('data-theme', storedTheme);
  const themeButton = document.querySelector('[data-theme-toggle]');
  const brandLogo = document.querySelector('[data-brand-logo]');
  const themeFavicon = document.querySelector('[data-theme-favicon]');
  const moon = '<svg viewBox="0 0 24 24" fill="none" aria-hidden="true"><path d="M20 15.8A8.5 8.5 0 0 1 8.2 4 7 7 0 1 0 20 15.8Z" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>';
  const sun = '<svg viewBox="0 0 24 24" fill="none" aria-hidden="true"><circle cx="12" cy="12" r="4" stroke="currentColor" stroke-width="2"/><path d="M12 2v2m0 16v2M4.93 4.93l1.41 1.41m11.32 11.32 1.41 1.41M2 12h2m16 0h2M4.93 19.07l1.41-1.41M17.66 6.34l1.41-1.41" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg>';
  function syncThemeAssets(){
    const isDark = root.getAttribute('data-theme') === 'dark';
    if(themeButton) themeButton.innerHTML = isDark ? sun : moon;
    if(brandLogo) brandLogo.src = isDark ? brandLogo.dataset.logoDark : brandLogo.dataset.logoLight;
    if(themeFavicon) themeFavicon.href = isDark ? '/assets/brand/favicon-dark-32.png' : '/assets/brand/favicon-light-32.png';
  }
  syncThemeAssets();
  if (themeButton) themeButton.addEventListener('click', () => {
    const next = root.getAttribute('data-theme') === 'dark' ? 'light' : 'dark';
    root.setAttribute('data-theme', next);
    storage.set('adrichops-theme', next);
    syncThemeAssets();
  });

  const navToggle = document.querySelector('[data-nav-toggle]');
  const navMenu = document.querySelector('[data-nav-menu]');
  const navLinks = navMenu ? [...navMenu.querySelectorAll('a')] : [];
  const navScrim = document.createElement('button');
  navScrim.type = 'button';
  navScrim.className = 'nav-scrim';
  navScrim.setAttribute('aria-label', 'Close navigation menu');
  document.body.appendChild(navScrim);

  function openNav(){
    if (!navToggle || !navMenu) return;
    navMenu.classList.add('is-open');
    document.body.classList.add('nav-open');
    navToggle.setAttribute('aria-expanded', 'true');
    navToggle.setAttribute('aria-label', 'Close navigation menu');
    setTimeout(() => navLinks[0] && navLinks[0].focus(), 0);
  }
  function closeNav(restoreFocus){
    if (!navToggle || !navMenu) return;
    navMenu.classList.remove('is-open');
    document.body.classList.remove('nav-open');
    navToggle.setAttribute('aria-expanded', 'false');
    navToggle.setAttribute('aria-label', 'Open navigation menu');
    if (restoreFocus) navToggle.focus();
  }
  function toggleNav(){
    const isOpen = navToggle && navToggle.getAttribute('aria-expanded') === 'true';
    isOpen ? closeNav(false) : openNav();
  }
  if (navToggle) navToggle.addEventListener('click', toggleNav);
  navScrim.addEventListener('click', () => closeNav(true));
  navLinks.forEach(link => link.addEventListener('click', () => closeNav(false)));
  window.matchMedia('(min-width: 1061px)').addEventListener('change', e => {
    if (e.matches) closeNav(false);
  });

  // Native modal inertness plus explicit focus return and iOS scroll locking.
  let activeModal = null;
  let modalTrigger = null;
  let scrollPosition = 0;
  let bodyStyle = '';
  const isVisible = el => el.getClientRects().length > 0 && getComputedStyle(el).visibility !== 'hidden' && !el.closest('[hidden],[inert]');
  function sizeModal() {
    if (!activeModal) return;
    const viewport = window.visualViewport;
    activeModal.style.setProperty('--modal-height', `${viewport ? viewport.height : innerHeight}px`);
    activeModal.style.setProperty('--modal-top', `${viewport ? viewport.offsetTop : 0}px`);
  }
  function closeModal() {
    if (!activeModal) return;
    const modal = activeModal;
    const trigger = modalTrigger;
    activeModal = null;
    modal.classList.remove('is-open');
    modal.close();
    modal.setAttribute('aria-hidden', 'true');
    document.body.style.cssText = bodyStyle;
    window.scrollTo({ top: scrollPosition, behavior: 'instant' });
    if (trigger?.isConnected && isVisible(trigger)) trigger.focus({ preventScroll: true });
  }
  function openModal(modal, first, trigger) {
    if (!modal || activeModal === modal) return;
    if (activeModal) closeModal();
    modalTrigger = trigger || document.activeElement;
    closeNav(false);
    scrollPosition = window.scrollY;
    bodyStyle = document.body.style.cssText;
    Object.assign(document.body.style, { position: 'fixed', top: `-${scrollPosition}px`, width: '100%', overflow: 'hidden' });
    activeModal = modal;
    sizeModal();
    modal.setAttribute('aria-hidden', 'false');
    modal.classList.add('is-open');
    modal.showModal();
    (first || modal.querySelector('button,input,select,textarea'))?.focus({ preventScroll: true });
  }
  window.visualViewport?.addEventListener('resize', sizeModal);
  window.visualViewport?.addEventListener('scroll', sizeModal);
  window.addEventListener('resize', sizeModal);
  document.querySelectorAll('dialog').forEach(modal => {
    modal.addEventListener('cancel', event => { event.preventDefault(); closeModal(); });
    modal.addEventListener('click', event => {
      const link = event.target.closest('a[href]');
      if (activeModal === modal && link && !event.defaultPrevented && event.button === 0 &&
          !event.metaKey && !event.ctrlKey && !event.shiftKey && !event.altKey &&
          !link.hasAttribute('download') && (!link.target || link.target === '_self')) {
        // Restore document scroll before the browser records this history entry.
        closeModal();
      }
    });
    modal.addEventListener('keydown', event => {
      if (event.key !== 'Tab') return;
      const controls = [...modal.querySelectorAll('a[href],button,input,select,textarea,[tabindex]')]
        .filter(el => !el.disabled && el.tabIndex >= 0 && isVisible(el));
      const first = controls[0], last = controls[controls.length - 1];
      if (event.shiftKey && document.activeElement === first) { event.preventDefault(); last?.focus(); }
      else if (!event.shiftKey && document.activeElement === last) { event.preventDefault(); first?.focus(); }
    });
  });

  const searchButton = document.querySelector('[data-search-open]');
  const dialog = document.querySelector('[data-search-dialog]');
  const closeButton = document.querySelector('[data-search-close]');
  const input = document.querySelector('[data-search-input]');
  const results = document.querySelector('[data-search-results]');
  let posts = [];
  let postsLoading;
  async function loadPosts(){
    if (posts.length) return posts;
    if (!postsLoading) postsLoading = fetch('/data/search.json').then(res => {
      if (!res.ok) throw new Error('Search unavailable');
      return res.json();
    }).then(json => { posts = json.entries || []; return posts; }).finally(() => { postsLoading = null; });
    return postsLoading;
  }
  function openSearch(event){
    if (!dialog) return;
    openModal(dialog, input, event?.currentTarget || searchButton);
    results.textContent = 'Loading search…';
    loadPosts().then(() => { if (dialog.open) renderSearch(input.value); }).catch(() => {
      if (dialog.open) results.innerHTML = '<p class="search-result" role="status">Search could not load. Close and reopen to retry, or <a href="/knife-shapes/">browse knife shapes</a>.</p>';
    });
  }
  function closeSearch(){
    if (activeModal === dialog) closeModal();
  }
  function renderSearch(q){
    if (!results) return;
    const query = q.normalize('NFKC').trim().toLowerCase();
    const matches = posts.filter(p => {
      const hay = [p.title, p.summary, p.type, p.keywords].join(' ').normalize('NFKC').toLowerCase();
      return !query || hay.includes(query);
    }).slice(0, 9);
    results.innerHTML = matches.map(p => `<a class="search-result" href="${p.route}"><strong>${escapeHTML(p.title)}</strong><span>${escapeHTML(p.type || 'Reference')}</span></a>`).join('') || '<div class="search-result"><strong>No matching makers or shapes.</strong><span>Try Takada, Sakai, gyuto or nakiri.</span></div>';
  }
  function escapeHTML(str){ return String(str || '').replace(/[&<>"']/g, s => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[s])); }
  if (searchButton) searchButton.addEventListener('click', openSearch);
  if (closeButton) closeButton.addEventListener('click', closeSearch);
  if (dialog) dialog.addEventListener('click', e => { if (e.target === dialog) closeSearch(); });
  if (input) input.addEventListener('input', e => renderSearch(e.target.value));
  window.addEventListener('keydown', e => {
    if (e.key === '/' && !activeModal && !/input|textarea|select/i.test(document.activeElement.tagName)) { e.preventDefault(); openSearch(); }
    if (e.key === 'Escape') {
      if (activeModal) { e.preventDefault(); closeModal(); }
      else if (navToggle?.getAttribute('aria-expanded') === 'true') closeNav(true);
    }
  });

  document.querySelectorAll('[data-current-url]').forEach(input => {
    input.value = location.href;
  });
  document.querySelectorAll('[data-current-path]').forEach(input => {
    input.value = location.pathname;
  });

  const suggestionDialog = document.querySelector('[data-maker-suggestion-dialog]');
  const suggestionOpenButtons = document.querySelectorAll('[data-maker-suggestion-open]');
  const suggestionCloseButtons = document.querySelectorAll('[data-maker-suggestion-close]');
  function openSuggestionDialog(event){
    if (!suggestionDialog) return;
    openModal(suggestionDialog, null, event?.currentTarget);
  }
  function closeSuggestionDialog(){
    if (activeModal === suggestionDialog) closeModal();
  }
  suggestionOpenButtons.forEach(button => button.addEventListener('click', openSuggestionDialog));
  suggestionCloseButtons.forEach(button => button.addEventListener('click', closeSuggestionDialog));
  if (suggestionDialog) {
    suggestionDialog.addEventListener('click', event => {
      if (event.target === suggestionDialog) closeSuggestionDialog();
    });
  }

  function bindAsyncForm(selector, successMessage) {
    document.querySelectorAll(selector).forEach(form => {
      const status = form.querySelector('[data-form-status]');
      form.addEventListener('submit', async event => {
        event.preventDefault();
        const button = form.querySelector('button[type="submit"]');
        if (status) {
          status.textContent = 'Sending...';
          status.classList.remove('is-error');
        }
        if (button) button.disabled = true;
        try {
          const response = await fetch(form.action, {
            method: 'POST',
            body: new FormData(form),
            headers: { 'accept': 'application/json' }
          });
          const data = await response.json().catch(() => ({}));
          if (!response.ok) throw new Error(data.error || 'Something went wrong.');
          form.reset();
          form.querySelectorAll('[data-current-url]').forEach(input => { input.value = location.href; });
          form.querySelectorAll('[data-current-path]').forEach(input => { input.value = location.pathname; });
          if (status) status.textContent = data.message || successMessage;
        } catch (error) {
          if (status) {
            status.textContent = error.message || 'Could not send. Try again later.';
            status.classList.add('is-error');
          }
        } finally {
          if (button) button.disabled = false;
        }
      });
    });
  }
  bindAsyncForm('[data-maker-suggestion-form]', 'Suggestion sent for review.');
})();
