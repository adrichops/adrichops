(function () {
  const mobile = window.matchMedia('(max-width: 760px), (pointer: coarse)');
  const viewers = new Set();
  let activeViewer = null;
  let nextId = 0;

  function setup(host) {
    if (host.dataset.mobileViewer) return;
    const kind = host.matches('.map-stage') ? 'map' : 'model';
    host.dataset.mobileViewer = kind;
    if (!host.id) host.id = 'mobile-viewer-' + (++nextId);

    const gate = document.createElement('div');
    gate.className = 'mobile-viewer-gate';
    const prompt = document.createElement('div');
    prompt.className = 'mobile-viewer-prompt';
    const activate = document.createElement('button');
    activate.type = 'button';
    activate.textContent = 'Interact with ' + kind;
    activate.setAttribute('aria-controls', host.id);
    const hint = document.createElement('span');
    hint.textContent = 'Swipe to scroll the page';
    prompt.append(activate, hint);
    gate.append(prompt);
    host.append(gate);

    // Keep the exit outside clipped / transformed viewer containers.
    const done = document.createElement('button');
    done.type = 'button';
    done.className = 'mobile-viewer-done';
    done.textContent = 'Done · return to scrolling';
    done.setAttribute('aria-controls', host.id);
    done.hidden = true;
    document.body.append(done);

    const originalInert = new Map();
    function syncChildren() {
      const locked = mobile.matches && host.dataset.viewerActive !== 'true';
      for (const child of host.children) {
        if (child === gate) continue;
        if (locked) {
          if (!originalInert.has(child)) originalInert.set(child, child.inert);
          child.inert = true;
        } else if (originalInert.has(child)) {
          child.inert = originalInert.get(child);
          originalInert.delete(child);
        }
      }
      for (const child of originalInert.keys()) {
        if (!host.contains(child)) originalInert.delete(child);
      }
    }
    function close(restoreFocus) {
      const wasActive = host.dataset.viewerActive === 'true';
      const exitHadFocus = document.activeElement === done;
      host.dataset.viewerActive = 'false';
      done.hidden = true;
      if (activeViewer === controller) activeViewer = null;
      syncChildren();
      if (wasActive && (restoreFocus || exitHadFocus)) {
        const target = mobile.matches ? activate : host.querySelector('[tabindex], canvas');
        if (target) target.focus({ preventScroll: true });
      }
    }
    const controller = { close };
    viewers.add(controller);
    activate.addEventListener('click', () => {
      if (!mobile.matches) return;
      if (activeViewer) activeViewer.close(false);
      host.dataset.viewerActive = 'true';
      activeViewer = controller;
      syncChildren();
      done.hidden = false;
      done.focus({ preventScroll: true });
    });
    done.addEventListener('click', () => close(true));
    new MutationObserver(syncChildren).observe(host, { childList: true });
    if ('IntersectionObserver' in window) {
      new IntersectionObserver(entries => {
        if (!entries[0].isIntersecting) close(false);
      }).observe(host);
    }
    close(false);
  }

  // The geography renderer wraps its canvas asynchronously. Observe only until
  // that wrapper is available, rather than watching its frequent marker updates.
  const scene = document.querySelector('[data-knife-scene]');
  if (scene) setup(scene);
  const canvas = document.querySelector('[data-maker-canvas]');
  if (canvas) {
    const attachMap = () => {
      const stage = canvas.closest('.map-stage');
      if (stage) setup(stage);
      return Boolean(stage);
    };
    if (!attachMap()) {
      const observer = new MutationObserver(() => {
        if (attachMap()) observer.disconnect();
      });
      observer.observe(canvas.parentElement, { childList: true, subtree: true });
    }
  }
  mobile.addEventListener('change', () => viewers.forEach(viewer => viewer.close(false)));
  // Capture Escape before the map's own listener moves focus into its canvas.
  window.addEventListener('keydown', event => {
    if (event.key === 'Escape' && activeViewer && !document.querySelector('dialog[open]')) {
      event.preventDefault();
      event.stopImmediatePropagation();
      activeViewer.close(true);
    }
  }, true);
})();
