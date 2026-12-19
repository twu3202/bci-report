// Strictly CSP-safe global static search dialog (Cmd/Ctrl+K or '/' or Search button).
// Lazy-loads /search-index-{en,zh}.js via ES module import() under script-src 'self' — zero fetch(), zero inline styles.

interface SearchItem {
  u: string;
  t: string;
  k: 'topic' | 'protocol' | 'method' | 'dataset' | 'page';
  d: string;
  q?: string;
}

const KIND_LABELS: Record<'en' | 'zh', Record<SearchItem['k'], string>> = {
  en: { topic: 'Question', protocol: 'Protocol', method: 'Method', dataset: 'Dataset', page: 'Page' },
  zh: { topic: '问题', protocol: '协议', method: '方法', dataset: '数据集', page: '页面' },
};

function initSiteSearch(): void {
  const trigger = document.querySelector<HTMLButtonElement>('[data-search-open]');
  const dialog = document.querySelector<HTMLDialogElement>('[data-search-dialog]');
  if (!trigger || !dialog) return;

  const locale: 'en' | 'zh' = dialog.dataset.searchLocale === 'zh' ? 'zh' : 'en';
  const input = dialog.querySelector<HTMLInputElement>('[data-search-input]');
  const list = dialog.querySelector<HTMLUListElement>('[data-search-results]');
  const status = dialog.querySelector<HTMLElement>('[data-search-status]');
  const closeBtn = dialog.querySelector<HTMLButtonElement>('[data-search-close]');
  if (!input || !list || !status) return;

  let items: SearchItem[] | null = null;
  let haystacks: string[] = [];
  let loading = false;
  let activeIdx = 0;

  async function ensureIndex(): Promise<void> {
    if (items || loading) return;
    loading = true;
    status.textContent = locale === 'zh' ? '正在加载索引…' : 'Loading index…';
    try {
      const modUrl = locale === 'zh' ? '/search-index-zh.js' : '/search-index-en.js';
      const mod = await import(/* @vite-ignore */ modUrl);
      items = (mod.default ?? []) as SearchItem[];
      haystacks = items.map(it => `${it.t} ${it.d} ${it.q ?? ''} ${it.u} ${KIND_LABELS[locale][it.k]}`.toLowerCase());
    } catch {
      items = [];
      status.textContent = locale === 'zh' ? '索引加载失败。' : 'Could not load search index.';
    } finally {
      loading = false;
    }
  }

  function render(): void {
    if (!items) return;
    const raw = input.value.trim().toLowerCase();
    const tokens = raw ? raw.split(/\s+/).filter(Boolean) : [];
    const matched: { item: SearchItem; score: number }[] = [];

    for (let i = 0; i < items.length; i++) {
      const it = items[i];
      const hay = haystacks[i];
      if (tokens.length === 0) {
        if (it.k === 'topic' || it.k === 'protocol') matched.push({ item: it, score: it.k === 'topic' ? 2 : 1 });
        continue;
      }
      if (!tokens.every(tok => hay.includes(tok))) continue;
      const titleLow = it.t.toLowerCase();
      let score = 1;
      if (titleLow.includes(raw)) score += 6;
      for (const tok of tokens) {
        if (titleLow.includes(tok)) score += 3;
      }
      if (it.k === 'topic') score += 1.5;
      else if (it.k === 'method' || it.k === 'dataset') score += 1;
      matched.push({ item: it, score });
    }

    matched.sort((a, b) => b.score - a.score);
    const shown = matched.slice(0, 18);
    activeIdx = 0;

    list.textContent = '';
    for (let idx = 0; idx < shown.length; idx++) {
      const { item } = shown[idx];
      const li = document.createElement('li');
      const a = document.createElement('a');
      a.href = item.u;
      a.className = idx === 0 ? 'ss-item is-active' : 'ss-item';
      const head = document.createElement('span');
      head.className = 'ss-item-head';
      const badge = document.createElement('span');
      badge.className = `ss-kind ss-k-${item.k}`;
      badge.textContent = KIND_LABELS[locale][item.k];
      const title = document.createElement('strong');
      title.textContent = item.t;
      head.append(badge, title);
      a.append(head);
      if (item.d) {
        const desc = document.createElement('span');
        desc.className = 'ss-desc';
        desc.textContent = item.d;
        a.append(desc);
      }
      li.append(a);
      list.append(li);
    }

    if (tokens.length === 0) {
      status.textContent = locale === 'zh'
        ? `共索引 ${items.length} 个页面 — 输入关键词搜索问题、模型、数据集或协议`
        : `${items.length} pages indexed — type to search questions, models, datasets, or protocols`;
    } else if (matched.length === 0) {
      status.textContent = locale === 'zh' ? '没有匹配的页面。' : 'No matching pages.';
    } else {
      status.textContent = locale === 'zh'
        ? `找到 ${matched.length} 条结果（显示前 ${shown.length} 条）`
        : `${matched.length} matches (showing top ${shown.length})`;
    }
  }

  function highlight(nextIdx: number): void {
    const links = Array.from(list.querySelectorAll<HTMLAnchorElement>('a.ss-item'));
    if (!links.length) return;
    activeIdx = ((nextIdx % links.length) + links.length) % links.length;
    links.forEach((el, i) => el.classList.toggle('is-active', i === activeIdx));
    links[activeIdx].scrollIntoView({ block: 'nearest' });
  }

  async function openDialog(): Promise<void> {
    if (!dialog.open) dialog.showModal();
    input.focus();
    input.select();
    await ensureIndex();
    render();
  }

  trigger.addEventListener('click', () => { void openDialog(); });
  closeBtn?.addEventListener('click', () => dialog.close());
  dialog.addEventListener('click', (e) => {
    if (e.target === dialog) dialog.close();
  });

  input.addEventListener('input', render);
  input.addEventListener('keydown', (e) => {
    if (e.key === 'ArrowDown') {
      e.preventDefault();
      highlight(activeIdx + 1);
    } else if (e.key === 'ArrowUp') {
      e.preventDefault();
      highlight(activeIdx - 1);
    } else if (e.key === 'Enter') {
      const links = Array.from(list.querySelectorAll<HTMLAnchorElement>('a.ss-item'));
      if (links[activeIdx]) {
        e.preventDefault();
        window.location.href = links[activeIdx].href;
      }
    }
  });

  document.addEventListener('keydown', (e) => {
    const target = e.target as HTMLElement | null;
    const inField = target && (target.tagName === 'INPUT' || target.tagName === 'TEXTAREA' || target.tagName === 'SELECT' || target.isContentEditable);
    if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === 'k') {
      e.preventDefault();
      if (dialog.open) dialog.close();
      else void openDialog();
    } else if (!inField && e.key === '/' && !e.metaKey && !e.ctrlKey && !e.altKey) {
      e.preventDefault();
      void openDialog();
    }
  });
}

if (document.readyState === 'loading') {
  document.addEventListener('DOMContentLoaded', initSiteSearch);
} else {
  initSiteSearch();
}
