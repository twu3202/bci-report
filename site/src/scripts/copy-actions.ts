// Strictly CSP-safe clipboard copy helper for citation and code snippet buttons.
// Uses only dataset attributes, classList, and textContent — zero inline styles or handlers.

async function copyString(text: string): Promise<boolean> {
  if (navigator.clipboard?.writeText) {
    try {
      await navigator.clipboard.writeText(text);
      return true;
    } catch {
      // Fall through to execCommand fallback
    }
  }
  const ta = document.createElement('textarea');
  ta.value = text;
  ta.setAttribute('readonly', '');
  ta.className = 'visually-hidden';
  document.body.appendChild(ta);
  ta.select();
  let ok = false;
  try {
    ok = document.execCommand('copy');
  } catch {
    ok = false;
  }
  ta.remove();
  return ok;
}

function wireCopyButton(btn: HTMLButtonElement): void {
  if (btn.dataset.copyWired === '1') return;
  btn.dataset.copyWired = '1';
  const defaultLabel = btn.textContent ?? '';
  const copiedLabel = btn.dataset.copiedLabel ?? 'Copied';
  let timer: number | undefined;

  btn.addEventListener('click', async () => {
    let payload = btn.dataset.copyText ?? '';
    const targetId = btn.dataset.copyTarget;
    if (!payload && targetId) {
      const target = document.getElementById(targetId);
      payload = target?.textContent?.trim() ?? '';
    }
    if (!payload) return;
    const ok = await copyString(payload);
    if (!ok) return;
    btn.classList.add('is-copied');
    btn.textContent = copiedLabel;
    if (timer !== undefined) window.clearTimeout(timer);
    timer = window.setTimeout(() => {
      btn.classList.remove('is-copied');
      btn.textContent = defaultLabel;
    }, 1800);
  });
}

function wireDownloadButton(btn: HTMLButtonElement): void {
  if (btn.dataset.downloadWired === '1') return;
  btn.dataset.downloadWired = '1';
  btn.addEventListener('click', () => {
    const text = btn.dataset.downloadText ?? '';
    const filename = btn.dataset.downloadFilename ?? 'bci-report-citation.txt';
    const mime = btn.dataset.downloadMime ?? 'text/plain;charset=utf-8';
    if (!text) return;
    const blob = new Blob([text + '\n'], { type: mime });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    a.remove();
    window.setTimeout(() => URL.revokeObjectURL(url), 1000);
  });
}

for (const el of Array.from(document.querySelectorAll<HTMLButtonElement>('[data-copy-text], [data-copy-target]'))) {
  wireCopyButton(el);
}
for (const el of Array.from(document.querySelectorAll<HTMLButtonElement>('[data-download-text]'))) {
  wireDownloadButton(el);
}
