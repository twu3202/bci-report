// The open register's filter (components/RegisterTable.astro). The server renders every row and the filter's form
// hidden; this script shows the form and, whenever a choice or search query changes, sets or clears the `hidden`
// attribute on each row (by its data-g, data-step, data-terms, data-gap and text content), on each group whose rows
// are all hidden, and on the "no row matches" note, while updating the polite aria-live row count. No inline styles.
// Without it every row shows.
//
// A link to a row that the filter hides (#r-…, from another row or another page) clears the choices first, so the
// row it names is on screen.

function setup(form: HTMLFormElement) {
  const ladder = form.dataset.registerFilter;
  const table = document.querySelector<HTMLTableElement>(`table[data-register-table="${ladder}"]`);
  if (!table) return;
  const empty = form.querySelector<HTMLElement>('[data-register-empty]');
  const countEl = form.querySelector<HTMLElement>('[data-register-count]');
  const countTpl = countEl?.dataset.countTpl ?? 'Showing {shown} of {total} rows';
  const rows = [...table.querySelectorAll<HTMLTableRowElement>('tbody > tr[data-g]')];
  const haystacks = new Map<HTMLTableRowElement, string>(
    rows.map(tr => [tr, (tr.textContent ?? '').toLowerCase()])
  );

  const value = (name: string) => {
    const field = form.elements.namedItem(name);
    if (field instanceof HTMLInputElement) {
      if (field.type === 'checkbox') return field.checked ? field.value : '';
      return field.value.trim().toLowerCase();
    }
    return field instanceof HTMLSelectElement ? field.value : '';
  };

  const setField = (name: string, val: string) => {
    const field = form.elements.namedItem(name);
    if (field instanceof HTMLInputElement) {
      if (field.type === 'checkbox') field.checked = val === '1' || val === field.value;
      else field.value = val;
    } else if (field instanceof HTMLSelectElement) {
      if ([...field.options].some(o => o.value === val)) field.value = val;
    }
  };

  function restoreFromUrl() {
    try {
      const params = new URLSearchParams(window.location.search);
      for (const name of ['q', 'g', 'step', 'terms', 'gap']) {
        const v = params.get(name);
        if (v !== null) setField(name, v);
      }
    } catch {
      // Ignore URL parsing errors
    }
  }

  function syncUrl() {
    try {
      const url = new URL(window.location.href);
      for (const name of ['q', 'g', 'step', 'terms', 'gap']) {
        const v = value(name);
        if (v) url.searchParams.set(name, v);
        else url.searchParams.delete(name);
      }
      window.history.replaceState(null, '', url.pathname + url.search + url.hash);
    } catch {
      // Ignore history errors
    }
  }

  function apply(pushUrl = true) {
    const q = value('q');
    const tokens = q ? q.split(/\s+/).filter(Boolean) : [];
    const g = value('g'), step = value('step'), terms = value('terms'), gap = value('gap');
    let shown = 0;
    for (const tr of rows) {
      const d = tr.dataset;
      let show = (!g || d.g === g) && (!step || d.step === step) && (!terms || d.terms === terms) && (!gap || d.gap === '1');
      if (show && tokens.length > 0) {
        const hay = haystacks.get(tr) ?? '';
        show = tokens.every(tok => hay.includes(tok));
      }
      tr.hidden = !show;
      if (show) shown++;
    }
    for (const body of table!.tBodies) body.hidden = ![...body.rows].some(tr => 'g' in tr.dataset && !tr.hidden);
    if (empty) empty.hidden = shown > 0;
    if (countEl) {
      countEl.textContent = countTpl
        .replace('{shown}', shown.toLocaleString('en-US'))
        .replace('{total}', rows.length.toLocaleString('en-US'));
      countEl.hidden = false;
    }
    if (pushUrl) syncUrl();
  }

  function reveal() {
    const id = decodeURIComponent(location.hash.slice(1));
    const target = id ? document.getElementById(id) : null;
    if (!target || !table!.contains(target) || !target.closest('[hidden]')) return;
    form.reset();
    apply(true);
    target.scrollIntoView();
  }

  let inputTimer: number | undefined;
  const searchField = form.elements.namedItem('q');
  if (searchField instanceof HTMLInputElement) {
    searchField.addEventListener('input', () => {
      window.clearTimeout(inputTimer);
      inputTimer = window.setTimeout(() => apply(true), 60);
    });
  }

  form.addEventListener('change', () => apply(true));
  form.addEventListener('submit', e => e.preventDefault());
  // A reset changes the controls after the event; read them once it has.
  form.addEventListener('reset', () => {
    window.clearTimeout(inputTimer);
    setTimeout(() => apply(true));
  });
  window.addEventListener('hashchange', reveal);
  form.hidden = false;
  restoreFromUrl();
  // A browser may restore the choices of an earlier visit: the rows follow them.
  apply(false);
  reveal();
}

function run() {
  document.querySelectorAll<HTMLFormElement>('form[data-register-filter]').forEach(setup);
}

if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', run);
else run();
