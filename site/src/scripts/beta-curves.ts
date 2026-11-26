// Strictly CSP-safe interactive controller for BetaCurves.astro.
// Uses only SVG attributes, textContent, hidden, and classList — zero .style.* writes.

interface MethodPt {
  balanced_accuracy_pct: number;
  interval_95_pct: [number, number];
  derived_itr_bpm?: number;
}

interface WinPt {
  window_s: number;
  methods: Record<string, MethodPt>;
}

interface ElecPt {
  channels: number;
  channel_names: string[];
  methods: Record<string, MethodPt>;
}

interface BetaCurvesPayload {
  locale: 'en' | 'zh';
  e6: Record<'beta-8ch' | 'beta-4ch', WinPt[]>;
  e7: ElecPt[];
}

const METHODS = ['fbcca', 'cca', 'etrca', 'tdca'] as const;

function initBetaCurves(root: HTMLElement): void {
  const dataEl = root.querySelector<HTMLScriptElement>('script.r22-beta-data');
  if (!dataEl?.textContent) return;
  const payload = JSON.parse(dataEl.textContent) as BetaCurvesPayload;
  const zh = payload.locale === 'zh';

  // --- E6 Window-Length Curve ---
  let regime: 'beta-8ch' | 'beta-4ch' = 'beta-8ch';
  const winSlider = root.querySelector<HTMLInputElement>('[data-beta-win-slider]');
  const winValEl = root.querySelector<HTMLElement>('[data-beta-win-val]');
  const regBtns = Array.from(root.querySelectorAll<HTMLButtonElement>('[data-beta-regime]'));
  const winSvg8 = root.querySelector<SVGSVGElement>('[data-beta-svg="beta-8ch"]');
  const winSvg4 = root.querySelector<SVGSVGElement>('[data-beta-svg="beta-4ch"]');

  const x0 = 48;
  const plotW = 368;
  const xForWinIdx = (i: number, n: number) => x0 + (i / Math.max(1, n - 1)) * plotW;

  function renderWindow() {
    const pts = payload.e6[regime];
    const idx = Math.min(pts.length - 1, Math.max(0, Number(winSlider?.value ?? pts.length - 1)));
    const pt = pts[idx];
    if (winValEl) winValEl.textContent = `${pt.window_s.toFixed(2)} s`;

    if (winSvg8 && winSvg4) {
      winSvg8.toggleAttribute('hidden', regime !== 'beta-8ch');
      winSvg4.toggleAttribute('hidden', regime !== 'beta-4ch');
      const activeSvg = regime === 'beta-8ch' ? winSvg8 : winSvg4;
      const line = activeSvg.querySelector<SVGLineElement>('[data-beta-cursor]');
      if (line) {
        const cx = xForWinIdx(idx, pts.length).toFixed(1);
        line.setAttribute('x1', cx);
        line.setAttribute('x2', cx);
      }
    }

    for (const m of METHODS) {
      const mData = pt.methods[m];
      const valNode = root.querySelector<HTMLElement>(`[data-win-val="${m}"]`);
      const subNode = root.querySelector<HTMLElement>(`[data-win-sub="${m}"]`);
      if (valNode && mData) valNode.textContent = `${mData.balanced_accuracy_pct.toFixed(1)}%`;
      if (subNode && mData) {
        const itr = mData.derived_itr_bpm !== undefined ? `${mData.derived_itr_bpm.toFixed(1)} bpm` : '—';
        subNode.textContent = zh ? `ITR ${itr}` : `ITR ${itr}`;
      }
    }
  }

  for (const btn of regBtns) {
    btn.addEventListener('click', () => {
      const r = btn.dataset.betaRegime;
      if (r !== 'beta-8ch' && r !== 'beta-4ch') return;
      regime = r;
      for (const b of regBtns) b.classList.toggle('is-active', b === btn);
      renderWindow();
    });
  }
  winSlider?.addEventListener('input', renderWindow);
  renderWindow();

  // --- E7 Electrode-Count Curve ---
  const elecSlider = root.querySelector<HTMLInputElement>('[data-beta-elec-slider]');
  const elecValEl = root.querySelector<HTMLElement>('[data-beta-elec-val]');
  const elecListEl = root.querySelector<HTMLElement>('[data-beta-elec-names]');
  const elecSvg = root.querySelector<SVGSVGElement>('[data-beta-elec-svg]');

  // Ordered ascending by channel count for intuitive slider movement (1ch -> 8ch)
  const elecAsc = [...payload.e7].sort((a, b) => a.channels - b.channels);
  const full8 = elecAsc[elecAsc.length - 1];

  function renderElec() {
    const idx = Math.min(elecAsc.length - 1, Math.max(0, Number(elecSlider?.value ?? elecAsc.length - 1)));
    const pt = elecAsc[idx];
    if (elecValEl) elecValEl.textContent = zh ? `${pt.channels} 导` : `${pt.channels} ch`;
    if (elecListEl) elecListEl.textContent = pt.channel_names.join(', ');
    if (elecSvg) {
      const line = elecSvg.querySelector<SVGLineElement>('[data-beta-elec-cursor]');
      if (line) {
        const cx = xForWinIdx(idx, elecAsc.length).toFixed(1);
        line.setAttribute('x1', cx);
        line.setAttribute('x2', cx);
      }
    }
    for (const m of METHODS) {
      const mData = pt.methods[m];
      const base8 = full8.methods[m];
      const valNode = root.querySelector<HTMLElement>(`[data-elec-val="${m}"]`);
      const subNode = root.querySelector<HTMLElement>(`[data-elec-sub="${m}"]`);
      if (valNode && mData) valNode.textContent = `${mData.balanced_accuracy_pct.toFixed(1)}%`;
      if (subNode && mData && base8) {
        const diff = mData.balanced_accuracy_pct - base8.balanced_accuracy_pct;
        if (pt.channels === full8.channels) {
          subNode.textContent = zh ? '基线 (8 导)' : 'Baseline (8 ch)';
        } else {
          subNode.textContent = `${diff >= 0 ? '+' : '−'}${Math.abs(diff).toFixed(1)} pp`;
        }
      }
    }
  }

  elecSlider?.addEventListener('input', renderElec);
  renderElec();
}

for (const el of Array.from(document.querySelectorAll<HTMLElement>('[data-beta-curves]'))) {
  initBetaCurves(el);
}
