// Interactive "Which protocol & baseline fits my setup?" decision workbench on /start/.
// Strictly progressive enhancement: the static HTML carries every scenario card;
// this script reveals the filter controls and shows the card matching (paradigm, channels, calibration).
// Never ranks models globally — routes readers to the exact protocol, classical comparator, and failure mode.

function wireWorkbench(root: HTMLElement): void {
  const form = root.querySelector<HTMLFormElement>('[data-setup-wb-form]');
  const cards = Array.from(root.querySelectorAll<HTMLElement>('[data-setup-card]'));
  const statusEl = root.querySelector<HTMLElement>('[data-setup-wb-status]');
  const emptyEl = root.querySelector<HTMLElement>('[data-setup-wb-empty]');
  if (!form || cards.length === 0) return;

  const getVal = (name: string) => {
    const el = form.elements.namedItem(name);
    return el instanceof HTMLSelectElement ? el.value : '';
  };

  function update() {
    const paradigm = getVal('paradigm');
    const channels = getVal('channels');
    const calib = getVal('calibration');
    let shown = 0;

    for (const card of cards) {
      const p = (card.dataset.paradigm ?? '').split(',').filter(Boolean);
      const c = (card.dataset.channels ?? '').split(',').filter(Boolean);
      const b = (card.dataset.calibration ?? '').split(',').filter(Boolean);
      const match =
        (!paradigm || p.includes(paradigm)) &&
        (!channels || c.includes(channels)) &&
        (!calib || b.includes(calib));
      card.hidden = !match;
      if (match) shown++;
    }

    if (statusEl) {
      const tpl = statusEl.dataset.tpl ?? 'Showing {shown} of {total} matching setups';
      statusEl.textContent = tpl.replace('{shown}', String(shown)).replace('{total}', String(cards.length));
      statusEl.hidden = false;
    }
    if (emptyEl) {
      emptyEl.hidden = shown > 0;
    }
  }

  form.hidden = false;
  form.addEventListener('change', update);
  form.addEventListener('reset', () => window.setTimeout(update));
  update();
}

function run() {
  document.querySelectorAll<HTMLElement>('[data-setup-workbench]').forEach(wireWorkbench);
}

if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', run);
else run();
