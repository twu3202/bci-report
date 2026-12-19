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
  const originalOrder = new Map<HTMLTableRowElement, number>(rows.map((tr, i) => [tr, i]));
  const haystacks = new Map<HTMLTableRowElement, string>(
    rows.map(tr => [tr, (tr.textContent ?? '').toLowerCase()])
  );
  const nameKey = (tr: HTMLTableRowElement) => (tr.cells[0]?.textContent ?? '').trim().toLowerCase();
  const stepNum = (tr: HTMLTableRowElement) => {
    const m = (tr.dataset.step ?? '').match(/(\d+)/);
    return m ? Number(m[1]) : 0;
  };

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

  let statusFilter = '';

  function restoreFromUrl() {
    try {
      const params = new URLSearchParams(window.location.search);
      for (const name of ['q', 'g', 'step', 'terms', 'gap', 'sort']) {
        const v = params.get(name);
        if (v !== null) setField(name, v);
      }
      const st = params.get('status');
      if (st === 'published') statusFilter = 'published';
    } catch {
      // Ignore URL parsing errors
    }
  }

  function syncUrl() {
    try {
      const url = new URL(window.location.href);
      for (const name of ['q', 'g', 'step', 'terms', 'gap', 'sort']) {
        const v = value(name);
        if (v && !(name === 'sort' && v === 'default')) url.searchParams.set(name, v);
        else url.searchParams.delete(name);
      }
      if (statusFilter) url.searchParams.set('status', statusFilter);
      else url.searchParams.delete('status');
      window.history.replaceState(null, '', url.pathname + url.search + url.hash);
    } catch {
      // Ignore history errors
    }
  }

  function applySort() {
    const mode = value('sort') || 'default';
    for (const body of Array.from(table!.tBodies)) {
      const groupRows = [...body.querySelectorAll<HTMLTableRowElement>(':scope > tr[data-g]')];
      if (groupRows.length < 2) continue;
      groupRows.sort((a, b) => {
        if (mode === 'name') return nameKey(a).localeCompare(nameKey(b));
        if (mode === 'step-desc') return stepNum(b) - stepNum(a) || nameKey(a).localeCompare(nameKey(b));
        if (mode === 'step-asc') return stepNum(a) - stepNum(b) || nameKey(a).localeCompare(nameKey(b));
        return (originalOrder.get(a) ?? 0) - (originalOrder.get(b) ?? 0);
      });
      for (const tr of groupRows) body.appendChild(tr);
    }
  }

  function apply(pushUrl = true) {
    applySort();
    const q = value('q');
    const tokens = q ? q.split(/\s+/).filter(Boolean) : [];
    const g = value('g'), step = value('step'), terms = value('terms'), gap = value('gap');
    let shown = 0;
    for (const tr of rows) {
      const d = tr.dataset;
      let show = (!g || d.g === g) && (!step || d.step === step) && (!statusFilter || d.status === statusFilter) && (!terms || d.terms === terms) && (!gap || d.gap === '1');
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

  const exportBtn = form.querySelector<HTMLButtonElement>('[data-register-export]');
  if (exportBtn) {
    exportBtn.addEventListener('click', () => {
      const esc = (s: string) => `"${s.replace(/\s+/g, ' ').trim().replace(/"/g, '""')}"`;
      const headers = [...table!.querySelectorAll<HTMLTableCellElement>('thead th')].map(th => esc(th.textContent ?? ''));
      const lines = [headers.join(',')];
      for (const body of Array.from(table!.tBodies)) {
        if (body.hidden) continue;
        for (const tr of Array.from(body.querySelectorAll<HTMLTableRowElement>(':scope > tr[data-g]'))) {
          if (tr.hidden) continue;
          const cells = Array.from(tr.cells).map(td => esc(td.textContent ?? ''));
          lines.push(cells.join(','));
        }
      }
      const blob = new Blob(['\uFEFF' + lines.join('\n') + '\n'], { type: 'text/csv;charset=utf-8' });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `bci-report-register-${ladder ?? 'filtered'}.csv`;
      document.body.appendChild(a);
      a.click();
      a.remove();
      window.setTimeout(() => URL.revokeObjectURL(url), 1000);
    });
  }

  for (const presetBtn of Array.from(form.querySelectorAll<HTMLButtonElement>('[data-rg-preset]'))) {
    presetBtn.addEventListener('click', () => {
      const key = presetBtn.dataset.rgPreset;
      form.reset();
      statusFilter = '';
      if (key === 'published') statusFilter = 'published';
      else if (key === 'terms') setField('terms', '1');
      else if (key === 'gaps') setField('gap', '1');
      apply(true);
    });
  }

  function reveal() {
    let id = '';
    try {
      id = decodeURIComponent(location.hash.slice(1));
    } catch {
      return;
    }
    const target = id ? document.getElementById(id) : null;
    if (!target || !table!.contains(target) || !target.closest('[hidden]')) return;
    form.reset();
    statusFilter = '';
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

  form.addEventListener('change', (e) => {
    const target = e.target;
    if (target instanceof HTMLSelectElement && target.name === 'step') statusFilter = '';
    apply(true);
  });
  form.addEventListener('submit', e => e.preventDefault());
  // A reset changes the controls after the event; read them once it has.
  form.addEventListener('reset', () => {
    statusFilter = '';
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
