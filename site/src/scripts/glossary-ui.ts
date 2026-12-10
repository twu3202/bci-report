/**
 * Progressive enhancement for /glossary/ live filtering and inline [popover]
 * glossary definition cards for <a data-term="id"> links.
 *
 * Strictly CSP-safe: no inline CSS properties and no network requests. All
 * filtering uses `hidden` and ARIA attributes.
 */

interface PopoverEntry {
  term: string;
  short: string;
  href: string;
}

interface PopoverPayload {
  fullEntryLabel: string;
  closeLabel: string;
  entries: Record<string, PopoverEntry>;
}

function setupGlossaryPage() {
  const root = document.querySelector<HTMLElement>('[data-glossary-controls]');
  if (!root) return;

  const pills = [...root.querySelectorAll<HTMLButtonElement>('[data-glossary-cat]')];
  const search = root.querySelector<HTMLInputElement>('[data-glossary-search]');
  const status = root.querySelector<HTMLElement>('[data-glossary-status]');
  const empty = document.querySelector<HTMLElement>('[data-glossary-empty]');
  const groups = [...document.querySelectorAll<HTMLElement>('[data-glossary-group]')];
  const entries = [...document.querySelectorAll<HTMLElement>('[data-glossary-entry]')];
  const tpl = status?.dataset.countTpl ?? 'Showing {shown} of {total} terms';

  let activeCat = 'all';
  const haystacks = new Map<HTMLElement, string>(
    entries.map((el) => [el, (el.dataset.search ?? el.textContent ?? '').toLowerCase()])
  );

  try {
    const params = new URLSearchParams(window.location.search);
    const paramCat = params.get('cat');
    if (paramCat && pills.some(p => p.dataset.glossaryCat === paramCat)) {
      activeCat = paramCat;
      for (const p of pills) p.setAttribute('aria-pressed', p.dataset.glossaryCat === activeCat ? 'true' : 'false');
    }
    const paramQ = params.get('q');
    if (paramQ && search) search.value = paramQ;
  } catch {
    // Ignore URL errors
  }

  function syncUrl() {
    try {
      const url = new URL(window.location.href);
      if (activeCat !== 'all') url.searchParams.set('cat', activeCat);
      else url.searchParams.delete('cat');
      const qVal = (search?.value ?? '').trim();
      if (qVal) url.searchParams.set('q', qVal);
      else url.searchParams.delete('q');
      window.history.replaceState(null, '', url.pathname + url.search + url.hash);
    } catch {
      // Ignore history errors
    }
  }

  function apply(pushUrl = true) {
    const tokens = (search?.value ?? '').trim().toLowerCase().split(/\s+/).filter(Boolean);
    let shown = 0;

    for (const el of entries) {
      const catOk = activeCat === 'all' || el.dataset.category === activeCat;
      const hay = haystacks.get(el) ?? '';
      const qOk = tokens.length === 0 || tokens.every((tok) => hay.includes(tok));
      const match = catOk && qOk;
      el.hidden = !match;
      if (match) shown++;
    }

    for (const group of groups) {
      const hasVisible = [...group.querySelectorAll<HTMLElement>('[data-glossary-entry]')].some((el) => !el.hidden);
      group.hidden = !hasVisible;
    }

    if (empty) empty.hidden = shown > 0;
    if (status) {
      status.textContent = tpl
        .replace('{shown}', String(shown))
        .replace('{total}', String(entries.length));
    }
    if (pushUrl) syncUrl();
  }

  for (const pill of pills) {
    pill.addEventListener('click', () => {
      activeCat = pill.dataset.glossaryCat ?? 'all';
      for (const p of pills) {
        p.setAttribute('aria-pressed', p === pill ? 'true' : 'false');
      }
      apply(true);
    });
  }

  search?.addEventListener('input', () => apply(true));

  function revealHash() {
    const id = decodeURIComponent(location.hash.slice(1));
    if (!id) return;
    const target = document.getElementById(id);
    if (!target || !target.hasAttribute('data-glossary-entry')) return;
    if (!target.hidden) return;
    activeCat = 'all';
    for (const p of pills) p.setAttribute('aria-pressed', p.dataset.glossaryCat === 'all' ? 'true' : 'false');
    if (search) search.value = '';
    apply(true);
    target.scrollIntoView();
  }

  window.addEventListener('hashchange', revealHash);
  root.hidden = false;
  apply(false);
  revealHash();
}

function setupTermPopovers() {
  const dataEl = document.querySelector<HTMLScriptElement>('script[type="application/json"][data-glossary-json]');
  const triggers = [...document.querySelectorAll<HTMLAnchorElement>('a[data-term]')];
  if (!dataEl || triggers.length === 0) return;

  // Feature-detect native HTML Popover API; fall back gracefully to direct links.
  if (!('popover' in HTMLElement.prototype)) return;

  let payload: PopoverPayload;
  try {
    payload = JSON.parse(dataEl.textContent ?? '{}') as PopoverPayload;
  } catch {
    return;
  }
  if (!payload.entries) return;

  const pop = document.createElement('div');
  pop.className = 'glossary-popover';
  pop.setAttribute('popover', 'auto');
  pop.setAttribute('role', 'dialog');

  const head = document.createElement('div');
  head.className = 'glossary-popover-head';

  const title = document.createElement('strong');
  title.className = 'glossary-popover-title';

  const closeBtn = document.createElement('button');
  closeBtn.type = 'button';
  closeBtn.className = 'glossary-popover-close';
  closeBtn.textContent = payload.closeLabel || 'Close';
  closeBtn.addEventListener('click', () => pop.hidePopover());

  head.append(title, closeBtn);

  const shortEl = document.createElement('p');
  shortEl.className = 'glossary-popover-short';

  const linkEl = document.createElement('a');
  linkEl.className = 'glossary-popover-link';
  linkEl.textContent = payload.fullEntryLabel || 'Full entry in Glossary →';

  pop.append(head, shortEl, linkEl);
  document.body.appendChild(pop);

  for (const a of triggers) {
    a.addEventListener('click', (e) => {
      if (e.metaKey || e.ctrlKey || e.shiftKey || e.altKey || e.button !== 0) return;
      const id = a.dataset.term ?? '';
      const entry = payload.entries[id];
      if (!entry) return;
      e.preventDefault();
      title.textContent = entry.term;
      shortEl.textContent = entry.short;
      linkEl.href = entry.href;
      pop.setAttribute('aria-label', entry.term);
      pop.showPopover();
    });
  }
}

function init() {
  setupGlossaryPage();
  setupTermPopovers();
}

if (document.readyState === 'loading') {
  document.addEventListener('DOMContentLoaded', init);
} else {
  init();
}
