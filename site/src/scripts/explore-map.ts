/**
 * Client-side progressive enhancement for /explore/ and PickTwoCompare.astro.
 *
 * Strict CSP guarantees:
 * - Zero inline style mutations or style attribute writes.
 * - Zero network requests (reads embedded JSON from application/json script block).
 * - Zero innerHTML string interpolation (uses DOM/SVG createElementNS helpers).
 * - Story-mode transitions animate SVG presentation attributes (`opacity`, `r`)
 *   via requestAnimationFrame and immediately snap under `prefers-reduced-motion: reduce`.
 */

type AccuracyProtocolId =
  | 'mi-rest'
  | 'beta-8ch'
  | 'beta-4ch'
  | 'arithmetic-rest'
  | 'p300-target'
  | 'semantic-target'
  | 'sleep-scalp';
type AnyProtocolId = AccuracyProtocolId | 'idle';
type MethodFamily = 'foundation' | 'compact' | 'classical';
type ExposureState = 'exposed' | 'not_exposed' | 'unknown';

interface ProtocolMeta {
  id: AnyProtocolId;
  type: 'accuracy' | 'tradeoff';
  titleEn: string;
  titleZh: string;
  shortEn: string;
  shortZh: string;
  dataset: string;
  subjects: number;
  chance: number | null;
  pageHref: string;
}

interface AccuracyCell {
  protocol: AccuracyProtocolId;
  ba: number;
  lo: number;
  hi: number;
  z: number;
  macroF1: number | null;
  exposure: ExposureState;
  sourceFile: string;
  noteTag?: string;
}

interface IdleCell {
  detectionPct: number;
  falseActivationPct: number;
  commandsDetected: number | null;
  commandTrials: number | null;
  falseActivations: number | null;
  idleTrials: number | null;
  cohortSize: number;
  exposure: ExposureState;
  sourceFile: string;
}

interface MethodRecord {
  id: string;
  name: string;
  shortName: string;
  family: MethodFamily;
  modeEn: string;
  modeZh: string;
  pageHref: string | null;
  complete: boolean;
  coveredCount: number;
  anyExposed: boolean;
  anyUnknownExposure: boolean;
  specialLabel: { en: string; zh: string } | null;
  cells: Partial<Record<AccuracyProtocolId, AccuracyCell>>;
  idle: IdleCell | null;
}

interface MdsPoint {
  id: string;
  name: string;
  shortName: string;
  family: MethodFamily;
  x: number;
  y: number;
  sx: number;
  sy: number;
  lx: number;
  ly: number;
  labelAnchor: 'start' | 'end' | 'middle';
  profile: Record<AccuracyProtocolId, number>;
  neighboursKept: number;
  trueNeighbours: string[];
  mapNeighbours: string[];
  flatProfile: boolean;
  hullPath: string;
  anyExposed: boolean;
  anyUnknownExposure: boolean;
  pageHref: string | null;
}

interface PairedContrast {
  id: string;
  protocol: AccuracyProtocolId;
  leftId: string;
  leftName: string;
  rightId: string;
  rightName: string;
  participants: number;
  meanPp: number;
  loPp: number;
  hiPp: number;
  levelPct: number;
  adjustmentEn: string;
  adjustmentZh: string;
  reading: 'higher' | 'lower' | 'unresolved';
  withinTwoPoints: boolean;
  comparatorLabelEn?: string;
  comparatorLabelZh?: string;
  sourceFile: string;
}

interface ExplorePayload {
  svg: { width: number; height: number; cx: number; cy: number };
  protocols: ProtocolMeta[];
  accuracyProtocols: AccuracyProtocolId[];
  methods: MethodRecord[];
  points: MdsPoint[];
  diagnostics: {
    completeCount: number;
    partialCount: number;
    varianceRetainedPct: number;
    axis1VariancePct: number;
    axis2VariancePct: number;
    distanceCorrelation: number;
    nnRetentionPct: number;
    flatProfileIds: string[];
    draws: number;
  };
  contrasts: PairedContrast[];
}

const SVG_NS = 'http://www.w3.org/2000/svg';

function el<K extends keyof HTMLElementTagNameMap>(
  tag: K,
  attrs?: Record<string, string>,
  text?: string,
): HTMLElementTagNameMap[K] {
  const node = document.createElement(tag);
  if (attrs) {
    for (const [k, v] of Object.entries(attrs)) node.setAttribute(k, v);
  }
  if (text !== undefined) node.textContent = text;
  return node;
}

function svgEl<K extends keyof SVGElementTagNameMap>(
  tag: K,
  attrs?: Record<string, string>,
  text?: string,
): SVGElementTagNameMap[K] {
  const node = document.createElementNS(SVG_NS, tag);
  if (attrs) {
    for (const [k, v] of Object.entries(attrs)) node.setAttribute(k, v);
  }
  if (text !== undefined) node.textContent = text;
  return node;
}

function prefersReducedMotion(): boolean {
  return typeof window !== 'undefined' && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
}

function fmt1(v: number): string {
  return v.toFixed(1);
}

function fmt2(v: number): string {
  return v < 0 ? `−${Math.abs(v).toFixed(2)}` : v.toFixed(2);
}

function fmtSigned2(v: number): string {
  if (Math.abs(v) < 0.005) return '0.00';
  return `${v > 0 ? '+' : '−'}${Math.abs(v).toFixed(2)}`;
}

function fmtSignedPp(v: number): string {
  const abs = Math.abs(v).toFixed(1);
  if (abs === '0.0') return '0.0 pp';
  return `${v > 0 ? '+' : '−'}${abs} pp`;
}

function fmtBound(v: number): string {
  const abs = Math.abs(v).toFixed(1);
  if (abs === '0.0') return '0.0';
  return `${v > 0 ? '+' : '−'}${abs}`;
}

function localizeHref(path: string, zh: boolean): string {
  if (!zh) return path;
  return path.startsWith('/zh/') ? path : `/zh${path}`;
}

function parseHash(): Record<string, string> {
  const raw = window.location.hash.replace(/^#/, '');
  const out: Record<string, string> = {};
  if (!raw || !raw.includes('=')) return out;
  for (const part of raw.split('&')) {
    const idx = part.indexOf('=');
    if (idx <= 0) continue;
    const k = decodeURIComponent(part.slice(0, idx));
    const v = decodeURIComponent(part.slice(idx + 1));
    out[k] = v;
  }
  return out;
}

function writeHashParams(updates: Record<string, string | null>) {
  const cur = parseHash();
  for (const [k, v] of Object.entries(updates)) {
    if (v === null || v === '') delete cur[k];
    else cur[k] = v;
  }
  const encoded = Object.entries(cur)
    .map(([k, v]) => `${encodeURIComponent(k)}=${encodeURIComponent(v)}`)
    .join('&');
  if (encoded) {
    history.replaceState(null, '', `#${encoded}`);
  }
}

async function copyUrlWithFeedback(btn: HTMLButtonElement, defaultText: string, copiedText: string) {
  const url = window.location.href;
  try {
    if (navigator.clipboard?.writeText) {
      await navigator.clipboard.writeText(url);
    }
  } catch {
    // Clipboard may be unavailable in restricted contexts; URL hash is already updated.
  }
  btn.textContent = copiedText;
  btn.setAttribute('data-copied', '1');
  window.setTimeout(() => {
    btn.textContent = defaultText;
    btn.removeAttribute('data-copied');
  }, 1800);
}

function lookupContrast(
  contrasts: PairedContrast[],
  protocol: AccuracyProtocolId,
  leftId: string,
  rightId: string,
): (PairedContrast & { reversed: boolean }) | null {
  if (leftId === rightId) return null;
  for (const c of contrasts) {
    if (c.protocol !== protocol) continue;
    if (c.leftId === leftId && c.rightId === rightId) return { ...c, reversed: false };
    if (c.leftId === rightId && c.rightId === leftId) {
      return {
        ...c,
        leftId: c.rightId,
        leftName: c.rightName,
        rightId: c.leftId,
        rightName: c.leftName,
        meanPp: -c.meanPp,
        loPp: -c.hiPp,
        hiPp: -c.loPp,
        reading: c.reading === 'higher' ? 'lower' : c.reading === 'lower' ? 'higher' : 'unresolved',
        reversed: true,
      };
    }
  }
  return null;
}

function averageRanks(xs: number[]): number[] {
  const idx = xs.map((v, i) => ({ v, i })).sort((a, b) => a.v - b.v);
  const out = new Array<number>(xs.length);
  let i = 0;
  while (i < idx.length) {
    let j = i;
    while (j + 1 < idx.length && Math.abs(idx[j + 1].v - idx[i].v) < 1e-12) j++;
    const avg = (i + j) / 2 + 1;
    for (let k = i; k <= j; k++) out[idx[k].i] = avg;
    i = j + 1;
  }
  return out;
}

function spearman(xs: number[], ys: number[]): number {
  if (xs.length < 2) return 0;
  const rx = averageRanks(xs);
  const ry = averageRanks(ys);
  const mx = rx.reduce((a, b) => a + b, 0) / rx.length;
  const my = ry.reduce((a, b) => a + b, 0) / ry.length;
  let num = 0;
  let dx = 0;
  let dy = 0;
  for (let i = 0; i < rx.length; i++) {
    const a = rx[i] - mx;
    const b = ry[i] - my;
    num += a * b;
    dx += a * a;
    dy += b * b;
  }
  const den = Math.sqrt(dx * dy);
  return den > 1e-15 ? num / den : 0;
}

/* --------------------------------------------------------------------------
 * Pick-Two Protocol Comparator controller
 * -------------------------------------------------------------------------- */

const DEFAULT_PAIRS: Record<AnyProtocolId, [string, string]> = {
  'mi-rest': ['shallowfbcspnet', 'eegnet'],
  'beta-8ch': ['fbcca', 'cca'],
  'beta-4ch': ['fbcca', 'cca'],
  'arithmetic-rest': ['ts-lr', 'spectral-ridge'],
  'p300-target': ['xdawncov-ts-lr', 'temporal-ridge'],
  'semantic-target': ['xdawncov-ts-lr', 'temporal-ridge'],
  'sleep-scalp': ['shallowfbcspnet', 'eegnet'],
  idle: ['csp-lda', 'labram'],
};

interface PickTwoHandle {
  setSelection: (protocol: AnyProtocolId, aId: string, bId: string) => void;
}

function initPickTwo(root: HTMLElement, payload: ExplorePayload): PickTwoHandle {
  const zh = root.dataset.locale === 'zh';
  const fixedProtocol = (root.dataset.fixedProtocol || '') as AnyProtocolId | '';
  const protoSel = root.querySelector<HTMLSelectElement>('[data-pt-protocol]');
  const selA = root.querySelector<HTMLSelectElement>('[data-pt-a]');
  const selB = root.querySelector<HTMLSelectElement>('[data-pt-b]');
  const swapBtn = root.querySelector<HTMLButtonElement>('[data-pt-swap]');
  const copyBtn = root.querySelector<HTMLButtonElement>('[data-pt-copy]');
  const sourceA = root.querySelector<HTMLAnchorElement>('[data-pt-source="a"]');
  const sourceB = root.querySelector<HTMLAnchorElement>('[data-pt-source="b"]');
  const pageLink = root.querySelector<HTMLAnchorElement>('[data-pt-page]');
  const svg = root.querySelector<SVGSVGElement>('[data-pt-svg]');
  const contrastBox = root.querySelector<HTMLElement>('[data-pt-contrast]');
  const summaryEl = root.querySelector<HTMLElement>('[data-pt-summary]');
  const allColA = root.querySelector<HTMLElement>('[data-pt-col-a]');
  const allColB = root.querySelector<HTMLElement>('[data-pt-col-b]');
  const allBody = root.querySelector<HTMLTableSectionElement>('[data-pt-all-body]');
  const csvBtn = root.querySelector<HTMLButtonElement>('[data-pt-csv]');

  const protoById = new Map(payload.protocols.map(p => [p.id, p]));
  const methodById = new Map(payload.methods.map(m => [m.id, m]));
  const famOrder: MethodFamily[] = ['foundation', 'compact', 'classical'];
  const famLabel: Record<MethodFamily, string> = zh
    ? { foundation: '基础模型', compact: '轻量神经网络', classical: '经典方法' }
    : { foundation: 'Foundation models', compact: 'Compact neural nets', classical: 'Classical methods' };

  let currentProtocol = (fixedProtocol || root.dataset.initialProtocol || 'mi-rest') as AnyProtocolId;
  let currentA = root.dataset.initialA || 'shallowfbcspnet';
  let currentB = root.dataset.initialB || 'eegnet';

  const X0 = 166;
  const X1 = 516;
  const xOf = (pct: number) => X0 + (Math.max(0, Math.min(100, pct)) / 100) * (X1 - X0);

  function availableFor(pid: AnyProtocolId): MethodRecord[] {
    return payload.methods.filter(m =>
      pid === 'idle' ? m.idle !== null : Boolean(m.cells[pid as AccuracyProtocolId]),
    );
  }

  function populateSelect(select: HTMLSelectElement | null, items: MethodRecord[], selectedId: string) {
    if (!select) return;
    select.replaceChildren();
    for (const fam of famOrder) {
      const groupItems = items.filter(m => m.family === fam);
      if (groupItems.length === 0) continue;
      const og = el('optgroup', { label: famLabel[fam] });
      for (const m of groupItems) {
        const opt = el('option', { value: m.id }, m.name);
        if (m.id === selectedId) opt.selected = true;
        og.appendChild(opt);
      }
      select.appendChild(og);
    }
  }

  function render() {
    const proto = protoById.get(currentProtocol);
    const items = availableFor(currentProtocol);
    if (!proto || items.length === 0) return;

    const availSet = new Set(items.map(m => m.id));
    const [defA, defB] = DEFAULT_PAIRS[currentProtocol];
    if (!availSet.has(currentA)) currentA = availSet.has(defA) ? defA : items[0].id;
    if (!availSet.has(currentB)) {
      currentB = availSet.has(defB) && defB !== currentA
        ? defB
        : (items.find(m => m.id !== currentA) ?? items[0]).id;
    }

    if (protoSel) protoSel.value = currentProtocol;
    populateSelect(selA, items, currentA);
    populateSelect(selB, items, currentB);

    if (pageLink) pageLink.href = localizeHref(proto.pageHref, zh);

    const mA = methodById.get(currentA)!;
    const mB = methodById.get(currentB)!;
    const isIdle = currentProtocol === 'idle';
    const setSource = (link: HTMLAnchorElement | null, method: MethodRecord, side: 'A' | 'B') => {
      const cell = isIdle ? method.idle : method.cells[currentProtocol as AccuracyProtocolId];
      if (!link || !cell) return;
      link.href = `/data/${cell.sourceFile}`;
      link.setAttribute('aria-label', `${side} · ${zh ? '数据来源' : 'Source data'} · ${method.name}`);
    };
    setSource(sourceA, mA, 'A');
    setSource(sourceB, mB, 'B');

    // Redraw SVG cleanly
    if (svg) {
      svg.replaceChildren();
      const gridG = svgEl('g', { class: 'pt-grid' });
      for (const t of [0, 25, 50, 75, 100]) {
        const tx = xOf(t).toFixed(1);
        gridG.appendChild(svgEl('line', { x1: tx, y1: '16', x2: tx, y2: '104', class: 'pt-grid-line' }));
        gridG.appendChild(svgEl('text', { x: tx, y: '121', 'text-anchor': 'middle', class: 'pt-axis-tick' }, `${t}%`));
      }
      svg.appendChild(gridG);

      if (!isIdle && proto.chance !== null) {
        const chG = svgEl('g', { class: 'pt-chance-group' });
        const cx = xOf(proto.chance);
        chG.appendChild(svgEl('line', { x1: cx.toFixed(1), y1: '14', x2: cx.toFixed(1), y2: '104', class: 'pt-chance-line' }));
        chG.appendChild(
          svgEl(
            'text',
            { x: Math.min(cx + 5, X1 - 60).toFixed(1), y: '11', class: 'pt-chance-label' },
            `${zh ? '随机水平' : 'Chance'} ${fmt1(proto.chance)}%`,
          ),
        );
        svg.appendChild(chG);
      }

      const drawRow = (m: MethodRecord, yMid: number) => {
        const rowG = svgEl('g');
        rowG.appendChild(svgEl('text', { x: '8', y: String(yMid + 4), class: 'pt-method-label' }, m.shortName));
        const famG = svgEl('g', { class: `fam-${m.family}` });
        if (!isIdle) {
          const c = m.cells[currentProtocol as AccuracyProtocolId]!;
          const xL = xOf(c.lo).toFixed(1);
          const xH = xOf(c.hi).toFixed(1);
          const xP = xOf(c.ba).toFixed(1);
          famG.appendChild(svgEl('line', { x1: xL, y1: String(yMid), x2: xH, y2: String(yMid), class: 'pt-ci-bar' }));
          famG.appendChild(svgEl('line', { x1: xL, y1: String(yMid - 6), x2: xL, y2: String(yMid + 6), class: 'pt-ci-cap' }));
          famG.appendChild(svgEl('line', { x1: xH, y1: String(yMid - 6), x2: xH, y2: String(yMid + 6), class: 'pt-ci-cap' }));
          famG.appendChild(svgEl('circle', { cx: xP, cy: String(yMid), r: '5.5', class: 'pt-dot' }));
          famG.appendChild(
            svgEl(
              'text',
              { x: '632', y: String(yMid + 4), 'text-anchor': 'end', class: 'pt-val-label' },
              `${fmt1(c.ba)}% [${fmt1(c.lo)}–${fmt1(c.hi)}]`,
            ),
          );
        } else {
          const ic = m.idle!;
          const wDet = Math.max(2, xOf(ic.detectionPct) - X0).toFixed(1);
          const wFa = Math.max(2, xOf(ic.falseActivationPct) - X0).toFixed(1);
          famG.appendChild(svgEl('rect', { x: X0.toFixed(1), y: String(yMid - 9), width: wDet, height: '8', rx: '1.5', class: 'pt-idle-det' }));
          famG.appendChild(svgEl('rect', { x: X0.toFixed(1), y: String(yMid + 1), width: wFa, height: '6', rx: '1.5', class: 'pt-idle-fa' }));
          famG.appendChild(
            svgEl(
              'text',
              { x: '632', y: String(yMid + 3), 'text-anchor': 'end', class: 'pt-val-label' },
              `${fmt1(ic.detectionPct)}% / ${fmt1(ic.falseActivationPct)}%`,
            ),
          );
        }
        rowG.appendChild(famG);
        svg.appendChild(rowG);
      };

      drawRow(mA, 42);
      drawRow(mB, 80);
    }

    // Update paired contrast box
    if (contrastBox) {
      contrastBox.replaceChildren();
      if (isIdle) {
        contrastBox.appendChild(
          el(
            'p',
            { class: 'pt-contrast-empty' },
            zh
              ? '空闲与指令协议不提供配对差值区间；仅报告 4 名被试汇总试次下的检出率与误触发率。'
              : 'No paired interval is published on the idle protocol; compare summed trial rates (n = 4 cohort fact) directly.',
          ),
        );
      } else if (mA.id === mB.id) {
        contrastBox.appendChild(
          el(
            'p',
            { class: 'pt-contrast-empty' },
            zh ? '请选择两个不同的方法进行对比。' : 'Select two distinct methods to inspect a paired contrast.',
          ),
        );
      } else {
        const hit = lookupContrast(payload.contrasts, currentProtocol as AccuracyProtocolId, mA.id, mB.id);
        if (hit) {
          const wrap = el('div', { class: 'pt-contrast-published' });
          const mainRow = el('div', { class: 'pt-contrast-main' });
          mainRow.appendChild(el('span', { class: 'pt-contrast-tag' }, zh ? '已发布的配对差值' : 'Published paired contrast'));
          mainRow.appendChild(el('strong', { class: 'pt-contrast-diff' }, `${mA.name} − ${mB.name}: ${fmtSignedPp(hit.meanPp)}`));
          mainRow.appendChild(el('span', { class: 'pt-contrast-iv' }, `[${fmtBound(hit.loPp)}, ${fmtBound(hit.hiPp)} pp]`));
          wrap.appendChild(mainRow);

          const meta = el('p', { class: 'pt-contrast-meta' });
          meta.appendChild(el('span', {}, zh ? hit.adjustmentZh : hit.adjustmentEn));
          meta.appendChild(document.createTextNode(' · '));
          meta.appendChild(el('span', {}, zh ? `n = ${hit.participants} 名被试` : `n = ${hit.participants} participants`));
          meta.appendChild(document.createTextNode(' · '));
          const readText = hit.withinTwoPoints
            ? (zh ? '在零上下 2 pp 以内，方向未定' : 'Within two points of zero; direction unresolved')
            : hit.reading === 'unresolved'
              ? (zh ? '配对区间包含零' : 'Paired interval includes zero')
              : (zh ? '配对区间不含零' : 'Paired interval excludes zero');
          meta.appendChild(
            el('span', { class: hit.reading === 'unresolved' ? 'pt-reading-unresolved' : 'pt-reading-resolved' }, readText),
          );
          wrap.appendChild(meta);

          if (hit.comparatorLabelEn) {
            wrap.appendChild(el('p', { class: 'pt-contrast-caveat' }, zh ? (hit.comparatorLabelZh ?? hit.comparatorLabelEn) : hit.comparatorLabelEn));
          }
          contrastBox.appendChild(wrap);
        } else {
          contrastBox.appendChild(
            el(
              'p',
              { class: 'pt-contrast-empty' },
              zh
                ? '这一对方法未发布配对差值区间；各自边际区间是否重叠不能作为检验。'
                : 'No paired interval is published for this pair; overlapping marginal intervals are not a test.',
            ),
          );
        }
      }
    }

    // Update accessible summary sentence
    if (summaryEl) {
      if (!isIdle) {
        const cA = mA.cells[currentProtocol as AccuracyProtocolId]!;
        const cB = mB.cells[currentProtocol as AccuracyProtocolId]!;
        summaryEl.textContent = zh
          ? `当前对比（${proto.titleZh}）：${mA.name} 平衡准确率 ${fmt1(cA.ba)}%（95% 区间 ${fmt1(cA.lo)}–${fmt1(cA.hi)}%）；${mB.name} ${fmt1(cB.ba)}%（95% 区间 ${fmt1(cB.lo)}–${fmt1(cB.hi)}%）；随机水平 ${fmt1(proto.chance!)}%。`
          : `Current comparison (${proto.titleEn}): ${mA.name} balanced accuracy ${fmt1(cA.ba)}% (95% interval ${fmt1(cA.lo)}–${fmt1(cA.hi)}%); ${mB.name} ${fmt1(cB.ba)}% (95% interval ${fmt1(cB.lo)}–${fmt1(cB.hi)}%); chance ${fmt1(proto.chance!)}%.`;
      } else {
        const iA = mA.idle!;
        const iB = mB.idle!;
        summaryEl.textContent = zh
          ? `当前对比（${proto.titleZh}，队列 n = 4）：${mA.name} 指令检出 ${fmt1(iA.detectionPct)}%，空闲误触发 ${fmt1(iA.falseActivationPct)}%；${mB.name} 指令检出 ${fmt1(iB.detectionPct)}%，空闲误触发 ${fmt1(iB.falseActivationPct)}%。`
          : `Current comparison (${proto.titleEn}, cohort n = 4): ${mA.name} command detection ${fmt1(iA.detectionPct)}%, idle false activation ${fmt1(iA.falseActivationPct)}%; ${mB.name} command detection ${fmt1(iB.detectionPct)}%, idle false activation ${fmt1(iB.falseActivationPct)}%.`;
      }
    }

    // Update all-8-protocols side-by-side comparison table (never summed)
    if (allBody) {
      if (allColA) allColA.textContent = mA.name;
      if (allColB) allColB.textContent = mB.name;
      allBody.replaceChildren();
      for (const p of payload.protocols) {
        const idleP = p.id === 'idle';
        const aCell = idleP ? null : mA.cells[p.id as AccuracyProtocolId];
        const bCell = idleP ? null : mB.cells[p.id as AccuracyProtocolId];
        const aIdle = idleP ? mA.idle : null;
        const bIdle = idleP ? mB.idle : null;
        const pairHit = idleP ? null : lookupContrast(payload.contrasts, p.id as AccuracyProtocolId, mA.id, mB.id);
        const tr = document.createElement('tr');
        const th = el('th', { scope: 'row' }, zh ? p.titleZh : p.titleEn);
        const tdA = el(
          'td',
          { class: 'num-cell' },
          idleP
            ? (aIdle ? `${fmt1(aIdle.detectionPct)}% / FA ${fmt1(aIdle.falseActivationPct)}%` : '—')
            : (aCell ? `${fmt1(aCell.ba)}% (${fmt1(aCell.lo)}–${fmt1(aCell.hi)}%)` : '—'),
        );
        const tdB = el(
          'td',
          { class: 'num-cell' },
          idleP
            ? (bIdle ? `${fmt1(bIdle.detectionPct)}% / FA ${fmt1(bIdle.falseActivationPct)}%` : '—')
            : (bCell ? `${fmt1(bCell.ba)}% (${fmt1(bCell.lo)}–${fmt1(bCell.hi)}%)` : '—'),
        );
        const tdC = el('td', { class: 'num-cell' }, p.chance !== null ? `${fmt1(p.chance)}%` : '—');
        const tdD = el(
          'td',
          { class: 'num-cell' },
          pairHit ? `${fmtSignedPp(pairHit.meanPp)} [${fmtBound(pairHit.loPp)}, ${fmtBound(pairHit.hiPp)}]` : '—',
        );
        tr.append(th, tdA, tdB, tdC, tdD);
        allBody.appendChild(tr);
      }
    }
  }

  csvBtn?.addEventListener('click', () => {
    const mA = methodById.get(currentA);
    const mB = methodById.get(currentB);
    if (!mA || !mB) return;
    const esc = (s: string) => `"${s.replace(/"/g, '""')}"`;
    const rows = [
      ['protocol_id', 'protocol_title', 'chance_pct', 'method_a', 'a_value', 'a_ci95', 'method_b', 'b_value', 'b_ci95', 'paired_contrast_pp'].join(','),
    ];
    for (const p of payload.protocols) {
      const idleP = p.id === 'idle';
      const aCell = idleP ? null : mA.cells[p.id as AccuracyProtocolId];
      const bCell = idleP ? null : mB.cells[p.id as AccuracyProtocolId];
      const aIdle = idleP ? mA.idle : null;
      const bIdle = idleP ? mB.idle : null;
      const pairHit = idleP ? null : lookupContrast(payload.contrasts, p.id as AccuracyProtocolId, mA.id, mB.id);
      rows.push([
        p.id,
        esc(p.titleEn),
        p.chance !== null ? p.chance.toFixed(1) : '',
        esc(mA.name),
        idleP ? (aIdle ? `${aIdle.detectionPct.toFixed(1)}/${aIdle.falseActivationPct.toFixed(1)}` : '') : (aCell ? aCell.ba.toFixed(1) : ''),
        idleP ? '' : (aCell ? `${aCell.lo.toFixed(1)}-${aCell.hi.toFixed(1)}` : ''),
        esc(mB.name),
        idleP ? (bIdle ? `${bIdle.detectionPct.toFixed(1)}/${bIdle.falseActivationPct.toFixed(1)}` : '') : (bCell ? bCell.ba.toFixed(1) : ''),
        idleP ? '' : (bCell ? `${bCell.lo.toFixed(1)}-${bCell.hi.toFixed(1)}` : ''),
        pairHit ? `${pairHit.meanPp.toFixed(2)} [${pairHit.loPp.toFixed(2)}, ${pairHit.hiPp.toFixed(2)}]` : '',
      ].join(','));
    }
    const blob = new Blob([rows.join('\n') + '\n'], { type: 'text/csv;charset=utf-8' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `bci-report-compare-${mA.id}-vs-${mB.id}.csv`;
    a.click();
    window.setTimeout(() => URL.revokeObjectURL(url), 1000);
  });

  protoSel?.addEventListener('change', () => {
    currentProtocol = protoSel.value as AnyProtocolId;
    render();
    writeHashParams({ p: currentProtocol, a: currentA, b: currentB });
  });
  selA?.addEventListener('change', () => {
    currentA = selA.value;
    render();
    writeHashParams({ p: currentProtocol, a: currentA, b: currentB });
  });
  selB?.addEventListener('change', () => {
    currentB = selB.value;
    render();
    writeHashParams({ p: currentProtocol, a: currentA, b: currentB });
  });
  swapBtn?.addEventListener('click', () => {
    const tmp = currentA;
    currentA = currentB;
    currentB = tmp;
    render();
    writeHashParams({ p: currentProtocol, a: currentA, b: currentB });
  });
  copyBtn?.addEventListener('click', () => {
    writeHashParams({ p: currentProtocol, a: currentA, b: currentB });
    copyUrlWithFeedback(copyBtn, zh ? '复制对比链接' : 'Copy link', zh ? '已复制链接' : 'Link copied');
  });

  // Restore from URL hash if present
  const hash = parseHash();
  if (!fixedProtocol && hash.p && protoById.has(hash.p as AnyProtocolId)) {
    currentProtocol = hash.p as AnyProtocolId;
  }
  if (hash.a && methodById.has(hash.a)) currentA = hash.a;
  if (hash.b && methodById.has(hash.b)) currentB = hash.b;
  if (hash.p || hash.a || hash.b) render();

  return {
    setSelection(protocol: AnyProtocolId, aId: string, bId: string) {
      if (!fixedProtocol) currentProtocol = protocol;
      currentA = aId;
      currentB = bId;
      render();
      writeHashParams({ p: currentProtocol, a: currentA, b: currentB });
    },
  };
}

/* --------------------------------------------------------------------------
 * Protocol × Protocol 2D Scatter controller
 * -------------------------------------------------------------------------- */

interface ScatterHandle {
  setAxes: (xPid: AccuracyProtocolId, yPid: AccuracyProtocolId) => void;
}

function initScatter(
  root: HTMLElement,
  payload: ExplorePayload,
  pickTwo: PickTwoHandle | null,
): ScatterHandle {
  const zh = root.dataset.locale === 'zh';
  const selX = root.querySelector<HTMLSelectElement>('[data-scatter-x]');
  const selY = root.querySelector<HTMLSelectElement>('[data-scatter-y]');
  const swapBtn = root.querySelector<HTMLButtonElement>('[data-scatter-swap]');
  const statsEl = root.querySelector<HTMLElement>('[data-scatter-stats]');
  const svg = root.querySelector<SVGSVGElement>('[data-scatter-svg]');
  const detailBox = root.querySelector<HTMLElement>('[data-scatter-detail]');

  const protoById = new Map(payload.protocols.map(p => [p.id, p]));
  const methodById = new Map(payload.methods.map(m => [m.id, m]));
  const famLabel: Record<MethodFamily, string> = zh
    ? { foundation: '基础模型', compact: '轻量神经网络', classical: '经典方法' }
    : { foundation: 'Foundation models', compact: 'Compact neural nets', classical: 'Classical methods' };

  let xPid: AccuracyProtocolId = (selX?.value as AccuracyProtocolId) || 'mi-rest';
  let yPid: AccuracyProtocolId = (selY?.value as AccuracyProtocolId) || 'sleep-scalp';
  let activeMethodId = 'eegnet';

  const W = 720;
  const H = 440;
  const PL = 68;
  const PR = 34;
  const PT = 28;
  const PB = 56;
  const scX = (pct: number) => PL + (Math.max(0, Math.min(100, pct)) / 100) * (W - PL - PR);
  const scY = (pct: number) => H - PB - (Math.max(0, Math.min(100, pct)) / 100) * (H - PT - PB);

  function renderDetail(id: string) {
    if (!detailBox) return;
    const m = methodById.get(id);
    const pX = protoById.get(xPid)!;
    const pY = protoById.get(yPid)!;
    if (!m || !m.cells[xPid] || !m.cells[yPid]) return;
    activeMethodId = id;

    const cX = m.cells[xPid]!;
    const cY = m.cells[yPid]!;
    detailBox.replaceChildren();
    detailBox.appendChild(el('span', { class: `fam-badge fam-${m.family}` }, famLabel[m.family]));
    detailBox.appendChild(el('h3', {}, m.name));
    detailBox.appendChild(el('p', { class: 'inspector-mode' }, zh ? m.modeZh : m.modeEn));

    const dl = el('dl', { class: 'scatter-dl' });
    const addMetric = (proto: ProtocolMeta, c: AccuracyCell) => {
      const box = el('div');
      box.appendChild(el('dt', {}, zh ? proto.titleZh : proto.titleEn));
      box.appendChild(el('dd', {}, `${fmt1(c.ba)}%`));
      box.appendChild(el('small', {}, `95%: ${fmt1(c.lo)}–${fmt1(c.hi)}%`));
      if (c.exposure === 'exposed') {
        box.appendChild(el('small', { class: 'exp-flag is-exposed' }, zh ? '预训练清单含该数据集' : 'In published pretraining list'));
      } else if (c.exposure === 'unknown') {
        box.appendChild(el('small', { class: 'exp-flag is-unknown' }, zh ? '预训练清单未公开' : 'Pretraining list unpublished'));
      }
      dl.appendChild(box);
    };
    addMetric(pX, cX);
    addMetric(pY, cY);
    detailBox.appendChild(dl);

    const actions = el('div', { class: 'inspector-actions' });
    if (m.pageHref) {
      actions.appendChild(
        el('a', { class: 'inspector-link', href: localizeHref(m.pageHref, zh) }, zh ? '查看方法页 →' : 'Open method page →'),
      );
    }
    if (pickTwo) {
      const cmpBtn = el('button', { type: 'button', class: 'button' }, zh ? '在两两对比中查看 ↓' : 'Open in Pick-Two ↓');
      cmpBtn.addEventListener('click', () => {
        const partner = m.id === 'eegnet' ? 'cbramod' : 'eegnet';
        pickTwo.setSelection(xPid, m.id, partner);
        document.getElementById('pick-two')?.scrollIntoView({ behavior: prefersReducedMotion() ? 'auto' : 'smooth' });
      });
      actions.appendChild(cmpBtn);
    }
    detailBox.appendChild(actions);

    svg?.querySelectorAll<SVGGElement>('.sc-pt').forEach(node => {
      node.classList.toggle('is-inspected', node.dataset.scatterId === id);
    });
  }

  function renderScatter() {
    const pX = protoById.get(xPid)!;
    const pY = protoById.get(yPid)!;
    const shared = payload.methods.filter(m => m.cells[xPid] && m.cells[yPid]);
    const rho = xPid === yPid
      ? 1
      : spearman(
          shared.map(m => m.cells[xPid]!.ba),
          shared.map(m => m.cells[yPid]!.ba),
        );

    if (selX) selX.value = xPid;
    if (selY) selY.value = yPid;
    if (statsEl) {
      statsEl.textContent = zh
        ? `斯皮尔曼相关 ρ = ${fmtSigned2(rho)} · 共同方法 n = ${shared.length}`
        : `Spearman ρ = ${fmtSigned2(rho)} · shared methods n = ${shared.length}`;
    }

    if (svg) {
      svg.replaceChildren();
      svg.appendChild(svgEl('rect', { x: '1', y: '1', width: String(W - 2), height: String(H - 2), rx: '4', class: 'mds-frame' }));

      const gridG = svgEl('g', { class: 'sc-grid' });
      for (const t of [0, 20, 40, 60, 80, 100]) {
        const gx = scX(t).toFixed(1);
        const gy = scY(t).toFixed(1);
        gridG.appendChild(svgEl('line', { x1: gx, y1: String(PT), x2: gx, y2: String(H - PB), class: 'sc-grid-line' }));
        gridG.appendChild(svgEl('text', { x: gx, y: String(H - PB + 18), 'text-anchor': 'middle', class: 'sc-tick' }, `${t}%`));
        gridG.appendChild(svgEl('line', { x1: String(PL), y1: gy, x2: String(W - PR), y2: gy, class: 'sc-grid-line' }));
        gridG.appendChild(svgEl('text', { x: String(PL - 10), y: String(Number(gy) + 4), 'text-anchor': 'end', class: 'sc-tick' }, `${t}%`));
      }
      svg.appendChild(gridG);

      svg.appendChild(
        svgEl(
          'text',
          { x: ((PL + W - PR) / 2).toFixed(1), y: String(H - 12), 'text-anchor': 'middle', class: 'sc-axis-title' },
          `${zh ? pX.titleZh : pX.titleEn} (${zh ? '平衡准确率 %' : 'Balanced accuracy %'})`,
        ),
      );
      const yMid = ((PT + H - PB) / 2).toFixed(1);
      svg.appendChild(
        svgEl(
          'text',
          { x: '18', y: yMid, 'text-anchor': 'middle', transform: `rotate(-90 18 ${yMid})`, class: 'sc-axis-title' },
          `${zh ? pY.titleZh : pY.titleEn} (%)`,
        ),
      );

      const chG = svgEl('g', { class: 'sc-chance-layer' });
      if (pX.chance !== null) {
        const cx = scX(pX.chance);
        chG.appendChild(svgEl('line', { x1: cx.toFixed(1), y1: String(PT), x2: cx.toFixed(1), y2: String(H - PB), class: 'sc-chance-line' }));
        chG.appendChild(svgEl('text', { x: (cx + 5).toFixed(1), y: String(PT + 13), class: 'sc-chance-label' }, `${zh ? '随机' : 'Chance'} ${fmt1(pX.chance)}%`));
      }
      if (pY.chance !== null) {
        const cy = scY(pY.chance);
        chG.appendChild(svgEl('line', { x1: String(PL), y1: cy.toFixed(1), x2: String(W - PR), y2: cy.toFixed(1), class: 'sc-chance-line' }));
        chG.appendChild(svgEl('text', { x: String(W - PR - 4), y: (cy - 5).toFixed(1), 'text-anchor': 'end', class: 'sc-chance-label' }, `${zh ? '随机' : 'Chance'} ${fmt1(pY.chance)}%`));
      }
      svg.appendChild(chG);

      const ptsG = svgEl('g', { class: 'sc-points-layer' });
      for (const m of shared) {
        const cX = m.cells[xPid]!;
        const cY = m.cells[yPid]!;
        const px = scX(cX.ba);
        const py = scY(cY.ba);
        const g = svgEl('g', {
          class: `sc-pt fam-${m.family}${m.id === activeMethodId ? ' is-inspected' : ''}`,
          tabindex: '0',
          role: 'button',
          'data-scatter-id': m.id,
          'aria-label': `${m.name}: ${fmt1(cX.ba)}% × ${fmt1(cY.ba)}%`,
        });
        g.appendChild(svgEl('line', { x1: scX(cX.lo).toFixed(1), y1: py.toFixed(1), x2: scX(cX.hi).toFixed(1), y2: py.toFixed(1), class: 'sc-err' }));
        g.appendChild(svgEl('line', { x1: px.toFixed(1), y1: scY(cY.lo).toFixed(1), x2: px.toFixed(1), y2: scY(cY.hi).toFixed(1), class: 'sc-err' }));
        g.appendChild(svgEl('circle', { cx: px.toFixed(1), cy: py.toFixed(1), r: '12', class: 'mds-hit' }));
        g.appendChild(svgEl('circle', { cx: px.toFixed(1), cy: py.toFixed(1), r: '5', class: 'sc-dot' }));

        const onSelect = () => renderDetail(m.id);
        g.addEventListener('mouseenter', onSelect);
        g.addEventListener('focus', onSelect);
        g.addEventListener('click', onSelect);
        g.addEventListener('keydown', e => {
          if (e.key === 'Enter' || e.key === ' ') {
            e.preventDefault();
            onSelect();
          }
        });
        ptsG.appendChild(g);
      }
      svg.appendChild(ptsG);
    }

    const fallback = shared.find(m => m.id === activeMethodId) ?? shared[0];
    if (fallback) renderDetail(fallback.id);
  }

  // Bind initial server-rendered points before any change
  svg?.querySelectorAll<SVGGElement>('.sc-pt').forEach(node => {
    const id = node.dataset.scatterId!;
    const onSelect = () => renderDetail(id);
    node.addEventListener('mouseenter', onSelect);
    node.addEventListener('focus', onSelect);
    node.addEventListener('click', onSelect);
  });

  selX?.addEventListener('change', () => {
    xPid = selX.value as AccuracyProtocolId;
    renderScatter();
    writeHashParams({ sx: xPid, sy: yPid });
  });
  selY?.addEventListener('change', () => {
    yPid = selY.value as AccuracyProtocolId;
    renderScatter();
    writeHashParams({ sx: xPid, sy: yPid });
  });
  swapBtn?.addEventListener('click', () => {
    const tmp = xPid;
    xPid = yPid;
    yPid = tmp;
    renderScatter();
    writeHashParams({ sx: xPid, sy: yPid });
  });

  const hash = parseHash();
  if (
    hash.sx &&
    hash.sy &&
    payload.accuracyProtocols.includes(hash.sx as AccuracyProtocolId) &&
    payload.accuracyProtocols.includes(hash.sy as AccuracyProtocolId)
  ) {
    xPid = hash.sx as AccuracyProtocolId;
    yPid = hash.sy as AccuracyProtocolId;
    renderScatter();
  }

  return {
    setAxes(nextX: AccuracyProtocolId, nextY: AccuracyProtocolId) {
      xPid = nextX;
      yPid = nextY;
      renderScatter();
      writeHashParams({ sx: xPid, sy: yPid });
    },
  };
}

/* --------------------------------------------------------------------------
 * 2D Method Profile Map controller + 5-Step Guided Story Mode
 * -------------------------------------------------------------------------- */

interface StoryStepSpec {
  titleEn: string;
  titleZh: string;
  textEn: string;
  textZh: string;
  family: 'all' | MethodFamily;
  clouds: boolean;
  biplot: boolean;
  exposure: boolean;
  spotlightIds: string[] | null;
  inspectId: string;
}

const STORY_STEPS: StoryStepSpec[] = [
  {
    titleEn: 'Profile shape with overall level removed',
    titleZh: '去除整体水平后的行为轮廓形状',
    textEn:
      'Every method is standardized on each protocol and then centered to its own 7-protocol mean. Position reflects relative strengths across tasks rather than a composite score.',
    textZh:
      '每个方法先在 7 个协议上分别标准化，再减去自身七协议均值。点的位置只反映跨范式的相对行为形状，不构成单一综合分。',
    family: 'all',
    clouds: true,
    biplot: false,
    exposure: false,
    spotlightIds: null,
    inspectId: 'eegnet',
  },
  {
    titleEn: 'Compact neural nets separate from frozen foundation encoders',
    titleZh: '轻量神经网络与冻结基础模型自然分化',
    textEn:
      'EEGNet, ShallowFBCSPNet and Deep4Net (deep pine-teal) sit on the right with relative strength on motor imagery and fast responses, while most frozen foundation encoders sit on the left with a sleep-staging and arithmetic tilt.',
    textZh:
      '从头训练的轻量神经网络 EEGNet、ShallowFBCSPNet 与 Deep4Net（松绿）位于右侧，偏向运动想象与快速诱发任务；多数冻结基础模型编码器聚集在左侧，偏向睡眠分期与心算负荷。',
    family: 'all',
    clouds: false,
    biplot: false,
    exposure: false,
    spotlightIds: ['eegnet', 'shallowfbcspnet', 'deep4net', 'labram', 'cbramod', 'eegpt', 'reve-base', 'luna-base'],
    inspectId: 'eegnet',
  },
  {
    titleEn: 'Protocol vectors explain the vertical SSVEP vs. semantic split',
    titleZh: '协议方向向量解释纵向的 SSVEP 与语义分化',
    textEn:
      'BETA 4-channel and 8-channel vectors point strongly upward (pulling Spectral ridge to the upper edge), while Semantic ERP points toward the lower right and Sleep staging points straight left.',
    textZh:
      'BETA 4 通道与 8 通道向量强烈向上（将 Spectral ridge 拉向画布上方），语义 ERP 指向右下方，而睡眠分期水平向左。',
    family: 'all',
    clouds: false,
    biplot: true,
    exposure: false,
    spotlightIds: ['spectral-ridge', 'logpower-ridge', 'eeg-fm-masking/mae-r9cm-L2', 'singlem'],
    inspectId: 'spectral-ridge',
  },
  {
    titleEn: 'Pretraining overlap and the outlier profile',
    titleZh: '预训练数据重合与离群轮廓',
    textEn:
      'Highlighting pretraining exposure marks models whose authors’ pretraining list includes a benchmark dataset (amber dashed ring) or whose list is unpublished (dotted ring). Notice SingLEM far to the right-lower edge: TMNRED is in its published list.',
    textZh:
      '开启预训练重合高亮后，琥珀色虚线环标出作者公开清单中含评测数据集的模型，点状环标出清单未公开的模型。注意右下角的 SingLEM：其公开预训练清单包含语义协议数据集 TMNRED。',
    family: 'all',
    clouds: false,
    biplot: false,
    exposure: true,
    spotlightIds: ['singlem', 'steegformer-base', 'steegformer-large', 'atom-large', 'molecule-large', 'zuna'],
    inspectId: 'singlem',
  },
  {
    titleEn: 'Uncertainty clouds and flatter profiles',
    titleZh: '80% 重采样不确定性轮廓与较平轮廓点',
    textEn:
      'Resampling 200 times within published 95% intervals produces an 80% cloud around each point. Four methods drawn hollow have small cross-protocol variation relative to their intervals, making their exact position less informative.',
    textZh:
      '在已发布的 95% 区间内重采样 200 次得到每个点的 80% 位置轮廓。四个空心点的跨协议波动相对于区间宽度较小，因此其在地图上的具体落点参考意义较弱。',
    family: 'all',
    clouds: true,
    biplot: false,
    exposure: false,
    spotlightIds: ['reve-large', 'erp-fm-base', 'quark-large', 'molecule-large'],
    inspectId: 'reve-large',
  },
];

function initMethodMap(
  root: HTMLElement,
  payload: ExplorePayload,
  pickTwo: PickTwoHandle | null,
) {
  const zh = root.dataset.locale === 'zh';
  const svg = root.querySelector<SVGSVGElement>('[data-mds-svg]');
  const cloudsLayer = root.querySelector<SVGGElement>('[data-mds-clouds]');
  const biplotLayer = root.querySelector<SVGGElement>('[data-mds-biplot]');
  const compareLine = root.querySelector<SVGLineElement>('[data-mds-compare-line]');
  const inspectorBody = root.querySelector<HTMLElement>('[data-inspector-body]');
  const filterBtns = [...root.querySelectorAll<HTMLButtonElement>('[data-family-filter]')];
  const toggleClouds = root.querySelector<HTMLButtonElement>('[data-toggle-clouds]');
  const toggleBiplot = root.querySelector<HTMLButtonElement>('[data-toggle-biplot]');
  const toggleExposure = root.querySelector<HTMLButtonElement>('[data-toggle-exposure]');
  const copyBtn = root.querySelector<HTMLButtonElement>('[data-map-copy-link]');

  const tourStartBtn = root.querySelector<HTMLButtonElement>('[data-tour-start]');
  const storyBar = root.querySelector<HTMLElement>('[data-story-bar]');
  const storyStepLabel = root.querySelector<HTMLElement>('[data-story-step-label]');
  const storyTitle = root.querySelector<HTMLElement>('[data-story-title]');
  const storyText = root.querySelector<HTMLElement>('[data-story-text]');
  const storyPrev = root.querySelector<HTMLButtonElement>('[data-story-prev]');
  const storyNext = root.querySelector<HTMLButtonElement>('[data-story-next]');
  const storyExit = root.querySelector<HTMLButtonElement>('[data-story-exit]');
  const storyDots = [...root.querySelectorAll<HTMLButtonElement>('[data-story-jump]')];

  const nodes = [...root.querySelectorAll<SVGGElement>('[data-node-id]')];
  const hulls = [...root.querySelectorAll<SVGPathElement>('[data-hull-id]')];
  const pointById = new Map(payload.points.map(p => [p.id, p]));
  const methodById = new Map(payload.methods.map(m => [m.id, m]));
  const protoById = new Map(payload.protocols.map(p => [p.id, p]));
  const nodeById = new Map(nodes.map(n => [n.dataset.nodeId!, n]));
  const hullById = new Map(hulls.map(h => [h.dataset.hullId!, h]));

  const famLabel: Record<MethodFamily, string> = zh
    ? { foundation: '基础模型', compact: '轻量神经网络', classical: '经典方法' }
    : { foundation: 'Foundation models', compact: 'Compact neural nets', classical: 'Classical methods' };

  let familyFilter: 'all' | MethodFamily = 'all';
  let showClouds = true;
  let showBiplot = false;
  let showExposure = false;
  let inspectedId = 'eegnet';
  let pinnedIds: string[] = [];
  let storyIndex: number | null = null;
  let animFrame = 0;

  // Track current numeric SVG attributes for smooth rAF interpolation
  const curOpacity = new Map<string, number>();
  const curDotR = new Map<string, number>();
  for (const pt of payload.points) {
    curOpacity.set(pt.id, 1);
    curDotR.set(pt.id, 6);
  }

  function animateVisualTargets(
    targetOpacity: Map<string, number>,
    targetDotR: Map<string, number>,
  ) {
    if (animFrame) cancelAnimationFrame(animFrame);
    const applyImmediate = () => {
      for (const pt of payload.points) {
        const op = targetOpacity.get(pt.id) ?? 1;
        const r = targetDotR.get(pt.id) ?? 6;
        curOpacity.set(pt.id, op);
        curDotR.set(pt.id, r);
        const g = nodeById.get(pt.id);
        if (g) {
          g.setAttribute('opacity', op.toFixed(3));
          const dot = g.querySelector<SVGCircleElement>('.mds-dot');
          if (dot) dot.setAttribute('r', r.toFixed(2));
        }
        const h = hullById.get(pt.id);
        if (h) h.setAttribute('opacity', (op * 0.85).toFixed(3));
      }
    };

    if (prefersReducedMotion()) {
      applyImmediate();
      return;
    }

    const startOp = new Map(curOpacity);
    const startR = new Map(curDotR);
    const t0 = performance.now();
    const DUR = 260;

    const tick = (now: number) => {
      const u = Math.min(1, (now - t0) / DUR);
      // Cubic ease-out
      const ease = 1 - Math.pow(1 - u, 3);
      for (const pt of payload.points) {
        const sO = startOp.get(pt.id) ?? 1;
        const eO = targetOpacity.get(pt.id) ?? 1;
        const op = sO + (eO - sO) * ease;
        const sR = startR.get(pt.id) ?? 6;
        const eR = targetDotR.get(pt.id) ?? 6;
        const r = sR + (eR - sR) * ease;
        curOpacity.set(pt.id, op);
        curDotR.set(pt.id, r);

        const g = nodeById.get(pt.id);
        if (g) {
          g.setAttribute('opacity', op.toFixed(3));
          const dot = g.querySelector<SVGCircleElement>('.mds-dot');
          if (dot) dot.setAttribute('r', r.toFixed(2));
        }
        const h = hullById.get(pt.id);
        if (h) h.setAttribute('opacity', (op * 0.85).toFixed(3));
      }
      if (u < 1) {
        animFrame = requestAnimationFrame(tick);
      }
    };
    animFrame = requestAnimationFrame(tick);
  }

  function updateMapVisuals() {
    if (cloudsLayer) cloudsLayer.toggleAttribute('hidden', !showClouds);
    if (biplotLayer) biplotLayer.toggleAttribute('hidden', !showBiplot);
    svg?.classList.toggle('is-exposure-on', showExposure);

    toggleClouds?.classList.toggle('is-on', showClouds);
    toggleClouds?.setAttribute('aria-pressed', String(showClouds));
    toggleBiplot?.classList.toggle('is-on', showBiplot);
    toggleBiplot?.setAttribute('aria-pressed', String(showBiplot));
    toggleExposure?.classList.toggle('is-on', showExposure);
    toggleExposure?.setAttribute('aria-pressed', String(showExposure));

    for (const btn of filterBtns) {
      const on = btn.dataset.familyFilter === familyFilter;
      btn.classList.toggle('is-active', on);
      btn.setAttribute('aria-pressed', String(on));
    }

    const spotlight = storyIndex !== null ? STORY_STEPS[storyIndex].spotlightIds : null;
    const spotSet = spotlight ? new Set(spotlight) : null;
    const pinnedSet = new Set(pinnedIds);

    const targetOp = new Map<string, number>();
    const targetR = new Map<string, number>();

    for (const pt of payload.points) {
      const g = nodeById.get(pt.id);
      if (!g) continue;
      const famMatch = familyFilter === 'all' || pt.family === familyFilter;
      const isPinned = pinnedSet.has(pt.id);
      const isInspected = pt.id === inspectedId;
      const inSpotlight = !spotSet || spotSet.has(pt.id);

      let op = 1;
      if (!famMatch) op = 0.14;
      else if (spotSet && !inSpotlight && !isPinned) op = 0.22;
      else if (showExposure && !pt.anyExposed && !pt.anyUnknownExposure && !isPinned && !spotSet) op = 0.42;

      const r = isPinned ? 7.6 : isInspected ? 7.2 : spotSet && inSpotlight ? 7.0 : 6.0;
      targetOp.set(pt.id, op);
      targetR.set(pt.id, r);

      g.classList.toggle('is-inspected', isInspected);
      g.classList.toggle('is-pinned', isPinned);
      g.classList.toggle('is-dimmed', op < 0.35);
    }

    animateVisualTargets(targetOp, targetR);

    // Connector line between 2 pinned methods
    if (compareLine) {
      if (pinnedIds.length === 2) {
        const pA = pointById.get(pinnedIds[0]);
        const pB = pointById.get(pinnedIds[1]);
        if (pA && pB) {
          compareLine.setAttribute('x1', pA.sx.toFixed(1));
          compareLine.setAttribute('y1', pA.sy.toFixed(1));
          compareLine.setAttribute('x2', pB.sx.toFixed(1));
          compareLine.setAttribute('y2', pB.sy.toFixed(1));
          compareLine.removeAttribute('hidden');
        }
      } else {
        compareLine.setAttribute('hidden', '');
      }
    }
  }

  function renderSingleInspector(id: string) {
    if (!inspectorBody) return;
    const m = methodById.get(id);
    const pt = pointById.get(id);
    if (!m || !pt) return;

    inspectorBody.replaceChildren();

    const hint = el(
      'p',
      { class: 'inspector-hint' },
      pinnedIds.length === 1
        ? zh
          ? `已固定 ${methodById.get(pinnedIds[0])?.shortName} — 再点击任意第二个节点即可展开并排对比。`
          : `Pinned ${methodById.get(pinnedIds[0])?.shortName} — click any second node to compare side by side.`
        : zh
          ? '悬停或使用方向键聚焦节点查看详情；点击任意两个节点可并排对比。'
          : 'Hover or arrow-key to inspect any node. Click any two nodes to compare side by side.',
    );
    inspectorBody.appendChild(hint);

    const head = el('div', { class: 'inspector-head' });
    const left = el('div');
    left.appendChild(el('span', { class: `fam-badge fam-${m.family}` }, famLabel[m.family]));
    left.appendChild(el('h3', {}, m.name));
    left.appendChild(el('p', { class: 'inspector-mode' }, zh ? m.modeZh : m.modeEn));
    head.appendChild(left);
    if (m.pageHref) {
      head.appendChild(
        el('a', { class: 'inspector-link', href: localizeHref(m.pageHref, zh) }, zh ? '查看方法页 →' : 'Open method page →'),
      );
    }
    inspectorBody.appendChild(head);

    // Status pills (neighbour retention, flat profile, pretraining exposure)
    const metaRow = el('div', { class: 'inspector-pills' });
    metaRow.appendChild(
      el(
        'span',
        { class: 'info-pill' },
        zh ? `二维保留 ${pt.neighboursKept}/3 个 7 维近邻` : `${pt.neighboursKept}/3 nearest 7D neighbours kept`,
      ),
    );
    if (pt.flatProfile) {
      metaRow.appendChild(
        el('span', { class: 'info-pill is-warn' }, zh ? '轮廓较平 · 落点参考意义较弱' : 'Flatter profile · position less informative'),
      );
    }
    if (m.anyExposed) {
      metaRow.appendChild(
        el('span', { class: 'info-pill is-exposed' }, zh ? '含预训练数据重合协议' : 'Published pretraining overlap'),
      );
    } else if (m.anyUnknownExposure) {
      metaRow.appendChild(
        el('span', { class: 'info-pill is-unknown' }, zh ? '预训练清单未公开' : 'Pretraining list unpublished'),
      );
    }
    if (m.specialLabel) {
      metaRow.appendChild(el('span', { class: 'info-pill' }, zh ? m.specialLabel.zh : m.specialLabel.en));
    }
    inspectorBody.appendChild(metaRow);

    // 7-protocol mini sparkline profile strip
    inspectorBody.appendChild(
      el('p', { class: 'inspector-subhead' }, zh ? '七协议平衡准确率与相对轮廓' : '7-protocol accuracy & relative profile'),
    );
    const sparkList = el('div', { class: 'spark-list' });
    for (const pid of payload.accuracyProtocols) {
      const proto = protoById.get(pid)!;
      const cell = m.cells[pid]!;
      const prof = pt.profile[pid];
      const row = el('div', { class: 'spark-row' });
      row.appendChild(el('span', { class: 'spark-name' }, zh ? proto.shortZh : proto.shortEn));

      const sSvg = svgEl('svg', { class: `spark-svg fam-${m.family}`, viewBox: '0 0 160 16', 'aria-hidden': 'true' });
      const xLo = ((cell.lo / 100) * 160).toFixed(1);
      const xHi = ((cell.hi / 100) * 160).toFixed(1);
      const xPt = ((cell.ba / 100) * 160).toFixed(1);
      const xCh = (((proto.chance ?? 0) / 100) * 160).toFixed(1);
      sSvg.appendChild(svgEl('line', { x1: '0', y1: '8', x2: '160', y2: '8', class: 'spark-track' }));
      sSvg.appendChild(svgEl('line', { x1: xCh, y1: '1', x2: xCh, y2: '15', class: 'spark-chance' }));
      sSvg.appendChild(svgEl('line', { x1: xLo, y1: '8', x2: xHi, y2: '8', class: 'spark-ci' }));
      sSvg.appendChild(svgEl('circle', { cx: xPt, cy: '8', r: '3.2', class: 'spark-dot' }));
      row.appendChild(sSvg);

      row.appendChild(el('span', { class: 'spark-val' }, `${fmt1(cell.ba)}%`));
      row.appendChild(el('span', { class: prof >= 0 ? 'spark-z is-pos' : 'spark-z is-neg' }, `${fmtSigned2(prof)}σ`));
      sparkList.appendChild(row);
    }
    inspectorBody.appendChild(sparkList);

    // 3 nearest neighbours in true 7D profile space
    inspectorBody.appendChild(
      el('p', { class: 'inspector-subhead' }, zh ? '真实 7 维空间中最近的 3 个方法' : '3 nearest neighbours in true 7D profile space'),
    );
    const nnUl = el('ul', { class: 'nn-list' });
    for (const nid of pt.trueNeighbours) {
      const nm = methodById.get(nid);
      if (!nm) continue;
      const kept = pt.mapNeighbours.includes(nid);
      const li = el('li');
      const chip = el('button', { type: 'button', class: 'nn-chip', 'data-jump-node': nid });
      chip.appendChild(el('span', {}, nm.shortName));
      chip.appendChild(el('small', {}, kept ? (zh ? '二维保留' : 'kept in 2D') : (zh ? '仅 7 维' : '7D only')));
      chip.addEventListener('click', () => {
        pinnedIds = [m.id, nid];
        inspectedId = nid;
        updateMapVisuals();
        renderInspector();
      });
      li.appendChild(chip);
      nnUl.appendChild(li);
    }
    inspectorBody.appendChild(nnUl);

    // Pin button
    const actRow = el('div', { class: 'inspector-actions' });
    const isPinned = pinnedIds.includes(m.id);
    const pinBtn = el(
      'button',
      { type: 'button', class: isPinned ? 'button primary' : 'button' },
      isPinned
        ? (zh ? '取消固定' : 'Unpin')
        : (zh ? '固定用于对比' : 'Pin to compare'),
    );
    pinBtn.addEventListener('click', () => togglePin(m.id));
    actRow.appendChild(pinBtn);
    inspectorBody.appendChild(actRow);
  }

  function renderCompareInspector(aId: string, bId: string) {
    if (!inspectorBody) return;
    const mA = methodById.get(aId);
    const mB = methodById.get(bId);
    const pA = pointById.get(aId);
    const pB = pointById.get(bId);
    if (!mA || !mB || !pA || !pB) return;

    const d7 = Math.sqrt(
      payload.accuracyProtocols.reduce((acc, pid) => {
        const diff = pA.profile[pid] - pB.profile[pid];
        return acc + diff * diff;
      }, 0),
    );
    const d2 = Math.hypot(pA.x - pB.x, pA.y - pB.y);

    inspectorBody.replaceChildren();
    const topBar = el('div', { class: 'cmp-header' });
    topBar.appendChild(el('span', { class: 'eyebrow' }, zh ? '已固定两个方法对比' : 'Quick side-by-side compare'));
    const clearBtn = el('button', { type: 'button', class: 'cmp-clear-btn' }, zh ? '清除对比 ×' : 'Clear ×');
    clearBtn.addEventListener('click', () => {
      pinnedIds = [];
      updateMapVisuals();
      renderInspector();
    });
    topBar.appendChild(clearBtn);
    inspectorBody.appendChild(topBar);

    const pairRow = el('div', { class: 'cmp-pair-names' });
    const boxA = el('div', { class: `cmp-method-pill fam-${mA.family}` });
    boxA.appendChild(el('strong', {}, mA.shortName));
    boxA.appendChild(el('small', {}, famLabel[mA.family]));
    const boxB = el('div', { class: `cmp-method-pill fam-${mB.family}` });
    boxB.appendChild(el('strong', {}, mB.shortName));
    boxB.appendChild(el('small', {}, famLabel[mB.family]));
    pairRow.appendChild(boxA);
    pairRow.appendChild(el('span', { class: 'cmp-vs' }, 'vs'));
    pairRow.appendChild(boxB);
    inspectorBody.appendChild(pairRow);

    inspectorBody.appendChild(
      el(
        'p',
        { class: 'cmp-dist-note' },
        zh
          ? `真实 7 维轮廓距离 ${fmt2(d7)}（二维投影距离 ${fmt2(d2)}）`
          : `True 7D profile distance ${fmt2(d7)} (2D map distance ${fmt2(d2)})`,
      ),
    );

    const list = el('div', { class: 'cmp-rows' });
    for (const pid of payload.accuracyProtocols) {
      const proto = protoById.get(pid)!;
      const cA = mA.cells[pid]!;
      const cB = mB.cells[pid]!;
      const contrast = lookupContrast(payload.contrasts, pid, mA.id, mB.id);

      const row = el('div', { class: 'cmp-row' });
      const labelCol = el('div', { class: 'cmp-row-head' });
      labelCol.appendChild(el('span', { class: 'cmp-proto' }, zh ? proto.shortZh : proto.shortEn));
      if (contrast) {
        labelCol.appendChild(
          el(
            'span',
            { class: contrast.reading === 'unresolved' ? 'cmp-badge is-unresolved' : 'cmp-badge is-resolved' },
            `${fmtSignedPp(contrast.meanPp)} [${fmtBound(contrast.loPp)}, ${fmtBound(contrast.hiPp)}]`,
          ),
        );
      }
      row.appendChild(labelCol);

      const vals = el('div', { class: 'cmp-row-vals' });
      vals.appendChild(el('span', { class: `cmp-val fam-${mA.family}` }, `${fmt1(cA.ba)}% (${fmt1(cA.lo)}–${fmt1(cA.hi)})`));
      vals.appendChild(el('span', { class: `cmp-val fam-${mB.family}` }, `${fmt1(cB.ba)}% (${fmt1(cB.lo)}–${fmt1(cB.hi)})`));
      row.appendChild(vals);

      if (pickTwo) {
        row.classList.add('is-clickable');
        row.setAttribute('role', 'button');
        row.setAttribute('tabindex', '0');
        const jump = () => {
          pickTwo.setSelection(pid, mA.id, mB.id);
          document.getElementById('pick-two')?.scrollIntoView({ behavior: prefersReducedMotion() ? 'auto' : 'smooth' });
        };
        row.addEventListener('click', jump);
        row.addEventListener('keydown', e => {
          if (e.key === 'Enter' || e.key === ' ') {
            e.preventDefault();
            jump();
          }
        });
      }
      list.appendChild(row);
    }
    inspectorBody.appendChild(list);

    if (pickTwo) {
      const actions = el('div', { class: 'inspector-actions' });
      const openBtn = el('button', { type: 'button', class: 'button primary' }, zh ? '在两两对比器中打开 ↓' : 'Open in Pick-Two ↓');
      openBtn.addEventListener('click', () => {
        pickTwo.setSelection('mi-rest', mA.id, mB.id);
        document.getElementById('pick-two')?.scrollIntoView({ behavior: prefersReducedMotion() ? 'auto' : 'smooth' });
      });
      actions.appendChild(openBtn);
      inspectorBody.appendChild(actions);
    }
  }

  function renderInspector() {
    if (pinnedIds.length === 2) {
      renderCompareInspector(pinnedIds[0], pinnedIds[1]);
    } else {
      renderSingleInspector(inspectedId);
    }
  }

  function togglePin(id: string) {
    if (pinnedIds.includes(id)) {
      pinnedIds = pinnedIds.filter(x => x !== id);
    } else if (pinnedIds.length < 2) {
      pinnedIds = [...pinnedIds, id];
    } else {
      pinnedIds = [pinnedIds[1], id];
    }
    inspectedId = id;
    updateMapVisuals();
    renderInspector();
    writeHashParams({
      a: pinnedIds[0] ?? null,
      b: pinnedIds[1] ?? null,
    });
  }

  function applyStoryStep(stepIdx: number | null) {
    storyIndex = stepIdx;
    if (stepIdx === null) {
      storyBar?.setAttribute('hidden', '');
      tourStartBtn?.classList.remove('is-on');
      tourStartBtn?.setAttribute('aria-pressed', 'false');
      updateMapVisuals();
      return;
    }

    const spec = STORY_STEPS[stepIdx];
    familyFilter = spec.family;
    showClouds = spec.clouds;
    showBiplot = spec.biplot;
    showExposure = spec.exposure;
    pinnedIds = [];
    inspectedId = spec.inspectId;

    storyBar?.removeAttribute('hidden');
    tourStartBtn?.classList.add('is-on');
    tourStartBtn?.setAttribute('aria-pressed', 'true');
    if (storyStepLabel) {
      storyStepLabel.textContent = zh
        ? `第 ${stepIdx + 1} / ${STORY_STEPS.length} 步`
        : `Step ${stepIdx + 1} of ${STORY_STEPS.length}`;
    }
    if (storyTitle) storyTitle.textContent = zh ? spec.titleZh : spec.titleEn;
    if (storyText) storyText.textContent = zh ? spec.textZh : spec.textEn;
    if (storyPrev) storyPrev.disabled = stepIdx === 0;
    if (storyNext) {
      storyNext.textContent =
        stepIdx === STORY_STEPS.length - 1
          ? (zh ? '完成导览' : 'Finish tour')
          : (zh ? '下一步' : 'Next');
    }
    storyDots.forEach((dot, i) => {
      dot.classList.toggle('is-current', i === stepIdx);
      dot.setAttribute('aria-selected', String(i === stepIdx));
    });

    updateMapVisuals();
    renderInspector();
  }

  // Spatial arrow-key navigation across 2D nodes
  function moveFocusSpatially(fromId: string, key: string) {
    const cur = pointById.get(fromId);
    if (!cur) return;
    let dxDir = 0;
    let dyDir = 0;
    if (key === 'ArrowRight') dxDir = 1;
    else if (key === 'ArrowLeft') dxDir = -1;
    else if (key === 'ArrowDown') dyDir = 1;
    else if (key === 'ArrowUp') dyDir = -1;
    else return;

    let chosenId: string | null = null;
    let minScore = Infinity;
    for (const pt of payload.points) {
      if (pt.id === fromId) continue;
      if (familyFilter !== 'all' && pt.family !== familyFilter) continue;
      const vx = pt.sx - cur.sx;
      const vy = pt.sy - cur.sy;
      const proj = vx * dxDir + vy * dyDir;
      if (proj <= 2) continue;
      const perp = Math.abs(vx * dyDir - vy * dxDir);
      // Prefer points cleanly within directional cone
      const score = proj + perp * 2.2;
      if (score < minScore) {
        minScore = score;
        chosenId = pt.id;
      }
    }
    if (chosenId) {
      nodeById.get(chosenId)?.focus();
    }
  }

  // Node event listeners
  for (const g of nodes) {
    const id = g.dataset.nodeId!;
    g.addEventListener('mouseenter', () => {
      inspectedId = id;
      updateMapVisuals();
      if (pinnedIds.length < 2) renderSingleInspector(id);
    });
    g.addEventListener('focus', () => {
      inspectedId = id;
      updateMapVisuals();
      if (pinnedIds.length < 2) renderSingleInspector(id);
    });
    g.addEventListener('click', () => togglePin(id));
    g.addEventListener('keydown', e => {
      if (e.key === 'Enter' || e.key === ' ') {
        e.preventDefault();
        togglePin(id);
      } else if (e.key === 'Escape') {
        if (storyIndex !== null) applyStoryStep(null);
        else {
          pinnedIds = [];
          updateMapVisuals();
          renderInspector();
        }
      } else if (e.key.startsWith('Arrow')) {
        e.preventDefault();
        moveFocusSpatially(id, e.key);
      }
    });
  }

  // Bind server-rendered neighbour jump buttons in default inspector
  root.querySelectorAll<HTMLButtonElement>('[data-jump-node]').forEach(btn => {
    btn.addEventListener('click', () => {
      const nid = btn.dataset.jumpNode;
      if (!nid) return;
      pinnedIds = [inspectedId, nid];
      inspectedId = nid;
      updateMapVisuals();
      renderInspector();
    });
  });

  // Control bar listeners
  for (const btn of filterBtns) {
    btn.addEventListener('click', () => {
      storyIndex = null;
      storyBar?.setAttribute('hidden', '');
      tourStartBtn?.classList.remove('is-on');
      familyFilter = (btn.dataset.familyFilter as 'all' | MethodFamily) || 'all';
      updateMapVisuals();
      writeHashParams({ fam: familyFilter === 'all' ? null : familyFilter });
    });
  }

  toggleClouds?.addEventListener('click', () => {
    showClouds = !showClouds;
    updateMapVisuals();
    writeHashParams({ cld: showClouds ? null : '0' });
  });

  toggleBiplot?.addEventListener('click', () => {
    showBiplot = !showBiplot;
    updateMapVisuals();
    writeHashParams({ bio: showBiplot ? '1' : null });
  });

  toggleExposure?.addEventListener('click', () => {
    showExposure = !showExposure;
    updateMapVisuals();
    writeHashParams({ exp: showExposure ? '1' : null });
  });

  tourStartBtn?.addEventListener('click', () => {
    applyStoryStep(storyIndex === null ? 0 : null);
  });
  storyPrev?.addEventListener('click', () => {
    if (storyIndex !== null && storyIndex > 0) applyStoryStep(storyIndex - 1);
  });
  storyNext?.addEventListener('click', () => {
    if (storyIndex === null) return;
    if (storyIndex + 1 < STORY_STEPS.length) applyStoryStep(storyIndex + 1);
    else applyStoryStep(null);
  });
  storyExit?.addEventListener('click', () => applyStoryStep(null));
  storyDots.forEach((dot, i) => dot.addEventListener('click', () => applyStoryStep(i)));

  copyBtn?.addEventListener('click', () => {
    writeHashParams({
      fam: familyFilter === 'all' ? null : familyFilter,
      cld: showClouds ? null : '0',
      bio: showBiplot ? '1' : null,
      exp: showExposure ? '1' : null,
      a: pinnedIds[0] ?? null,
      b: pinnedIds[1] ?? null,
    });
    copyUrlWithFeedback(copyBtn, zh ? '复制视图链接' : 'Copy link', zh ? '已复制链接' : 'Link copied');
  });

  // Restore hash state on load
  const hash = parseHash();
  if (hash.fam === 'foundation' || hash.fam === 'compact' || hash.fam === 'classical') {
    familyFilter = hash.fam;
  }
  if (hash.cld === '0') showClouds = false;
  if (hash.bio === '1') showBiplot = true;
  if (hash.exp === '1') showExposure = true;
  if (hash.a && pointById.has(hash.a) && hash.b && pointById.has(hash.b) && hash.a !== hash.b) {
    pinnedIds = [hash.a, hash.b];
    inspectedId = hash.a;
  }
  updateMapVisuals();
  if (pinnedIds.length === 2) renderInspector();
}

/* --------------------------------------------------------------------------
 * Page bootstrap
 * -------------------------------------------------------------------------- */

function boot() {
  const exploreScript = document.getElementById('explore-data');
  const sharedPayload: ExplorePayload | null = exploreScript?.textContent
    ? (JSON.parse(exploreScript.textContent) as ExplorePayload)
    : null;

  // 1. Initialize all Pick-Two comparators on the page
  let mainPickTwo: PickTwoHandle | null = null;
  document.querySelectorAll<HTMLElement>('[data-picktwo-root]').forEach(root => {
    if (root.dataset.exploreBound === '1') return;
    root.dataset.exploreBound = '1';

    let payload = sharedPayload;
    if (!payload) {
      const sibling = root.nextElementSibling;
      const localJson =
        (sibling?.matches('script.picktwo-data') ? sibling : null) ??
        document.querySelector('script.picktwo-data');
      if (localJson?.textContent) {
        payload = JSON.parse(localJson.textContent) as ExplorePayload;
      }
    }
    if (!payload) return;
    const handle = initPickTwo(root, payload);
    if (!mainPickTwo) mainPickTwo = handle;
  });

  if (!sharedPayload) return;

  // 2. Initialize 2D Method Profile Map
  const mapRoot = document.querySelector<HTMLElement>('[data-explore-map-root]');
  if (mapRoot && mapRoot.dataset.exploreBound !== '1') {
    mapRoot.dataset.exploreBound = '1';
    initMethodMap(mapRoot, sharedPayload, mainPickTwo);
  }

  // 3. Initialize Protocol × Protocol Scatter + link Agreement Matrix cells to Scatter
  const scatterRoot = document.querySelector<HTMLElement>('[data-scatter-root]');
  let scatterHandle: ScatterHandle | null = null;
  if (scatterRoot && scatterRoot.dataset.exploreBound !== '1') {
    scatterRoot.dataset.exploreBound = '1';
    scatterHandle = initScatter(scatterRoot, sharedPayload, mainPickTwo);
  }

  const agreeTable = document.querySelector<HTMLTableElement>('[data-agreement-table]');
  if (agreeTable && agreeTable.dataset.exploreBound !== '1' && scatterHandle) {
    agreeTable.dataset.exploreBound = '1';
    agreeTable.querySelectorAll<HTMLButtonElement>('[data-agree-x][data-agree-y]').forEach(btn => {
      btn.addEventListener('click', () => {
        const x = btn.dataset.agreeX as AccuracyProtocolId;
        const y = btn.dataset.agreeY as AccuracyProtocolId;
        scatterHandle!.setAxes(x, y);
        document
          .getElementById('protocol-scatter')
          ?.scrollIntoView({ behavior: prefersReducedMotion() ? 'auto' : 'smooth' });
      });
    });
  }
}

if (document.readyState === 'loading') {
  document.addEventListener('DOMContentLoaded', boot);
} else {
  boot();
}
