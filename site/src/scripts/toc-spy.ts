/**
 * Progressive enhancement for PageToc.astro:
 * - Auto-populates `[data-toc-auto]` from `main` section headings when >= 4 are found.
 * - Closes `<details class="toc-box">` on initial load below 1120px using `.open = false`.
 * - Tracks reading position via IntersectionObserver and marks the active link
 *   with `aria-current="location"`.
 *
 * Strictly CSP-safe: zero inline styles or style property writes.
 */

const NARROW_QUERY = '(max-width: 1119px)';
const MIN_AUTO_HEADINGS = 4;

interface TocEntry {
  id: string;
  label: string;
  target: HTMLElement;
}

function collectAutoEntries(): TocEntry[] {
  const main = document.querySelector('main');
  if (!main) return [];
  const headings = [...main.querySelectorAll<HTMLElement>('section h2, h2[id]')];
  const seen = new Set<string>();
  const entries: TocEntry[] = [];

  for (const h of headings) {
    if (h.closest('.short-answer, .cite-page, .topic-switcher, details, dialog')) continue;
    const section = h.closest<HTMLElement>('section[id]');
    const id = h.id && h.id !== 'short-answer-heading' ? (section?.id ?? h.id) : section?.id ?? '';
    if (!id || seen.has(id)) continue;
    const label = (h.textContent ?? '').replace(/\s+/g, ' ').trim();
    if (!label) continue;
    const target = document.getElementById(id) ?? h;
    seen.add(id);
    entries.push({ id, label, target });
  }
  return entries;
}

function initToc(nav: HTMLElement): void {
  const box = nav.querySelector<HTMLDetailsElement>('details.toc-box');
  const list = nav.querySelector<HTMLOListElement>('ol.toc-list');
  if (!box || !list) return;

  // Auto-populate when server passed an empty items array.
  if (nav.hasAttribute('data-toc-auto') && list.children.length === 0) {
    const entries = collectAutoEntries();
    if (entries.length < MIN_AUTO_HEADINGS) return;
    for (const entry of entries) {
      const li = document.createElement('li');
      const a = document.createElement('a');
      a.setAttribute('href', `#${entry.id}`);
      a.setAttribute('data-toc-link', entry.id);
      a.textContent = entry.label;
      li.appendChild(a);
      list.appendChild(li);
    }
    nav.hidden = false;
  }

  // Collapse the drawer on narrow screens on initial load so mobile stays uncluttered.
  const narrow = window.matchMedia(NARROW_QUERY);
  if (narrow.matches) box.open = false;

  const links = [...list.querySelectorAll<HTMLAnchorElement>('a[href^="#"]')];
  if (!links.length) return;

  const linkById = new Map<string, HTMLAnchorElement>();
  const targets: { id: string; el: HTMLElement }[] = [];
  for (const a of links) {
    const id = a.getAttribute('href')?.slice(1) ?? '';
    if (!id) continue;
    const el = document.getElementById(id);
    if (!el) continue;
    linkById.set(id, a);
    targets.push({ id, el });
  }
  if (!targets.length) return;

  let activeId = '';
  const setActive = (id: string) => {
    if (!id || id === activeId) return;
    if (activeId) linkById.get(activeId)?.removeAttribute('aria-current');
    activeId = id;
    linkById.get(id)?.setAttribute('aria-current', 'location');
  };

  // Close mobile TOC after jumping to a section.
  list.addEventListener('click', e => {
    const a = (e.target as HTMLElement | null)?.closest<HTMLAnchorElement>('a[href^="#"]');
    if (!a) return;
    const id = a.getAttribute('href')?.slice(1) ?? '';
    if (id) setActive(id);
    if (narrow.matches) box.open = false;
  });

  const visible = new Set<string>();
  const pickCurrent = () => {
    // Prefer the first target currently in the observation band, in document order.
    for (const t of targets) {
      if (visible.has(t.id)) {
        setActive(t.id);
        return;
      }
    }
    // Otherwise pick the last target whose top has scrolled past the sticky masthead.
    const cutoff = 128;
    let passed = targets[0].id;
    for (const t of targets) {
      if (t.el.getBoundingClientRect().top <= cutoff) passed = t.id;
      else break;
    }
    setActive(passed);
  };

  if (typeof IntersectionObserver === 'function') {
    const io = new IntersectionObserver(
      entries => {
        for (const entry of entries) {
          const id = (entry.target as HTMLElement).id;
          if (!id) continue;
          if (entry.isIntersecting) visible.add(id);
          else visible.delete(id);
        }
        pickCurrent();
      },
      { rootMargin: '-12% 0px -70% 0px', threshold: 0 },
    );
    for (const t of targets) io.observe(t.el);
  }

  pickCurrent();
}

for (const nav of document.querySelectorAll<HTMLElement>('nav.toc-nav')) {
  initToc(nav);
}
