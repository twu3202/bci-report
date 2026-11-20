/**
 * Progressive enhancement for the six "Guess then Reveal" data checks on
 * /start/ and /zh/start/.
 *
 * Without JavaScript, every card prints its choices and a native
 * <details><summary>Show published result</summary>...</details> reveal.
 * With JavaScript, the static list swaps to interactive choice buttons; clicking
 * any choice opens the published result smoothly without timers or score tallies.
 *
 * Strictly CSP-safe: uses `hidden`, `open`, `aria-pressed`, data-* and CSS classes.
 */

function enhanceCard(card: HTMLElement) {
  const staticList = card.querySelector<HTMLElement>('[data-quiz-static]');
  const interactiveList = card.querySelector<HTMLElement>('[data-quiz-interactive]');
  const reveal = card.querySelector<HTMLDetailsElement>('[data-quiz-reveal]');
  const statusEl = card.querySelector<HTMLElement>('[data-quiz-status]');
  const publishedId = card.dataset.published ?? '';
  if (!interactiveList || !reveal) return;

  const buttons = [...interactiveList.querySelectorAll<HTMLButtonElement>('button[data-choice]')];
  if (buttons.length === 0) return;

  if (staticList) staticList.hidden = true;
  interactiveList.hidden = false;

  const matchLabel = statusEl?.dataset.matchLabel ?? 'Matches published result';
  const publishedLabel = statusEl?.dataset.publishedLabel ?? 'Published result';

  function selectChoice(pickedId: string) {
    const isMatch = pickedId === publishedId;

    for (const btn of buttons) {
      const cid = btn.dataset.choice ?? '';
      btn.setAttribute('aria-pressed', cid === pickedId ? 'true' : 'false');
      btn.classList.toggle('is-match', cid === publishedId);
      btn.classList.toggle('is-other-picked', cid === pickedId && !isMatch);
    }

    if (statusEl) {
      statusEl.textContent = isMatch ? matchLabel : publishedLabel;
      statusEl.classList.toggle('is-contrast', !isMatch);
      statusEl.hidden = false;
    }

    card.dataset.revealed = 'true';
    reveal!.open = true;
  }

  for (const btn of buttons) {
    btn.addEventListener('click', () => {
      const cid = btn.dataset.choice ?? '';
      selectChoice(cid);
    });
  }

  // If the user opens the native <details> summary directly, mark the published choice cleanly.
  reveal.addEventListener('toggle', () => {
    if (!reveal.open || card.dataset.revealed === 'true') return;
    for (const btn of buttons) {
      btn.classList.toggle('is-match', btn.dataset.choice === publishedId);
    }
    if (statusEl) {
      statusEl.textContent = publishedLabel;
      statusEl.classList.remove('is-contrast');
      statusEl.hidden = false;
    }
    card.dataset.revealed = 'true';
  });
}

function init() {
  document.querySelectorAll<HTMLElement>('[data-quiz-card]').forEach(enhanceCard);
}

if (document.readyState === 'loading') {
  document.addEventListener('DOMContentLoaded', init);
} else {
  init();
}
