(() => {
  const form = document.querySelector('[data-shape-filters]');
  if (!form) return;
  const cards = [...document.querySelectorAll('[data-shape-card]')];
  const count = document.querySelector('[data-shape-count]');
  const empty = document.querySelector('[data-shape-empty]');
  const normalize = text => text.normalize('NFKC').toLowerCase().trim();
  function render(updateURL = true) {
    const query = normalize(form.elements.q.value);
    const category = form.elements.use.value;
    const bevel = form.elements.bevel.value;
    let visible = 0;
    cards.forEach(card => {
      const match = query.split(/\s+/).every(word => normalize(card.dataset.keywords).includes(word)) && (!category || category === card.dataset.category) && (!bevel || bevel === card.dataset.bevel);
      card.hidden = !match;
      if (match) visible++;
    });
    count.textContent = visible === cards.length ? `${visible} shapes` : `${visible} of ${cards.length} shapes`;
    empty.hidden = visible !== 0;
    if (updateURL) {
      const params = new URLSearchParams();
      if (query) params.set('q', form.elements.q.value.trim());
      if (category) params.set('use', category);
      if (bevel) params.set('bevel', bevel);
      history.replaceState(null, '', location.pathname + (params.size ? '?' + params : ''));
    }
  }
  function restore() {
    const params = new URLSearchParams(location.search);
    for (const name of ['q','use','bevel']) form.elements[name].value = params.get(name) || '';
    render(false);
  }
  form.hidden = false;
  restore();
  form.addEventListener('input', () => render());
  form.addEventListener('change', () => render());
  form.addEventListener('submit', event => event.preventDefault());
  form.addEventListener('reset', event => {
    event.preventDefault();
    for (const name of ['q', 'use', 'bevel']) form.elements[name].value = '';
    render();
  });
  document.querySelector('[data-shape-reset]').addEventListener('click', () => { form.reset(); form.elements.q.focus(); });
  window.addEventListener('popstate', restore);
})();
