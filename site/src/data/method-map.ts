/**
 * Build-time mathematical engine for the interactive 2D Method Profile Map,
 * Protocol × Protocol Scatter, 7×7 Protocol Agreement Matrix, and Pick-Two
 * Protocol Comparator (/explore/ and PickTwoCompare.astro).
 *
 * Design invariants (D67 — explorable without ranking):
 * - 100% deterministic at build time (mulberry32 seeded PRNG, Jacobi eigensolver).
 * - Level-removed profile MDS: standardizes each of the 7 accuracy protocols
 *   across complete methods, then subtracts each method's own mean across the 7
 *   standardized scores so overall level is removed and only behavioral profile
 *   shape remains.
 * - Idle protocol is kept strictly separate for Pick-Two comparison only and
 *   NEVER enters MDS or protocol correlation.
 * - Zero per-person fields and zero `always_abstain_participants` counts enter
 *   any exported or serialized structure.
 * - Methods are ordered by family then alphabetically by name — NEVER by score.
 */
import mvp from './mvp.json';
import cm from './core-matrix-20261106.json';
import cm22 from './core-matrix-20261122.json';
import fp22 from './foundation-probes-20261122.json';
import fp1210 from './foundation-probes-20261210.json';
import fp1219 from './foundation-probes-20261219.json';
import { coreZhTable } from './core-matrix-zh';
import { matrixTracks } from './core-matrix';
import { coreExposure, fmRowsByProtocol } from './foundation-models';
import { fcCells, fcLadder, fcModels } from './foundation-checkpoints';
import { eegptCells, eegptModel } from './eegpt-core';
import { logpowerCells, LOGPOWER_JSON } from './logpower-ridge';
import { methodSlugOf } from './entities';

export const ACCURACY_PROTOCOL_IDS = [
  'mi-rest',
  'beta-8ch',
  'beta-4ch',
  'arithmetic-rest',
  'p300-target',
  'semantic-target',
  'sleep-scalp',
] as const;

export type AccuracyProtocolId = (typeof ACCURACY_PROTOCOL_IDS)[number];
export type AnyProtocolId = AccuracyProtocolId | 'idle';
export type MethodFamily = 'foundation' | 'compact' | 'classical';
export type ExposureState = 'exposed' | 'not_exposed' | 'unknown';

export interface ProtocolMeta {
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

export interface AccuracyCell {
  protocol: AccuracyProtocolId;
  /** Balanced accuracy in percent (0–100). */
  ba: number;
  /** 95% descriptive interval [lo, hi] in percent. */
  lo: number;
  hi: number;
  /** Chance-normalised score (ba - chance) / (100 - chance). */
  z: number;
  macroF1: number | null;
  exposure: ExposureState;
  sourceFile: string;
  noteTag?: string;
}

export interface IdleCell {
  detectionPct: number;
  falseActivationPct: number;
  commandsDetected: number | null;
  commandTrials: number | null;
  falseActivations: number | null;
  idleTrials: number | null;
  /** Protocol cohort size (n = 4, printed as a protocol fact per D58). */
  cohortSize: number;
  exposure: ExposureState;
  sourceFile: string;
}

export interface MethodRecord {
  id: string;
  name: string;
  shortName: string;
  family: MethodFamily;
  modeEn: string;
  modeZh: string;
  pageHref: string | null;
  sourceGroup: 'core' | 'fm' | 'fc' | 'eegpt' | 'logpower';
  complete: boolean;
  coveredCount: number;
  anyExposed: boolean;
  anyUnknownExposure: boolean;
  cells: Partial<Record<AccuracyProtocolId, AccuracyCell>>;
  idle?: IdleCell;
  specialLabel?: { en: string; zh: string };
}

export interface MdsPoint {
  id: string;
  name: string;
  shortName: string;
  family: MethodFamily;
  /** Raw MDS coordinates in profile-distance units. */
  x: number;
  y: number;
  /** Projected SVG coordinates in viewBox 0 0 760 520. */
  sx: number;
  sy: number;
  /** Label anchor coordinates in viewBox 0 0 760 520. */
  lx: number;
  ly: number;
  labelAnchor: 'start' | 'end' | 'middle';
  /** Level-removed standardized profile vector (length 7, mean 0). */
  profile: Record<AccuracyProtocolId, number>;
  /** 3-nearest-neighbour retention count in 2D vs 7D (0..3). */
  neighboursKept: number;
  /** Nearest 3 neighbour IDs in true 7D profile space. */
  trueNeighbours: string[];
  /** Nearest 3 neighbour IDs in 2D MDS projection. */
  mapNeighbours: string[];
  /** True when profile variation across protocols is small relative to cell uncertainty. */
  flatProfile: boolean;
  profileSd: number;
  resampleSd: number;
  /** 80% resampling uncertainty hull polygon in SVG coordinates (d path). */
  hullPath: string;
  /** Resampling cloud radius (median distance in SVG px) for fallback / diagnostics. */
  cloudRadiusPx: number;
  anyExposed: boolean;
  anyUnknownExposure: boolean;
  pageHref: string | null;
}

export interface BiplotVector {
  protocol: AccuracyProtocolId;
  shortEn: string;
  shortZh: string;
  /** Correlation of protocol's standardized level-removed profile with Axis 1 and Axis 2. */
  rx: number;
  ry: number;
  /** Projected arrow tip in SVG coordinates from map center. */
  tx: number;
  ty: number;
  /** Label coordinate past arrow tip. */
  lx: number;
  ly: number;
}

export interface AgreementCell {
  row: AccuracyProtocolId;
  col: AccuracyProtocolId;
  rho: number;
  disagreement: number;
  sharedCount: number;
  /** Discrete heatmap bucket 0..5 for CSS class .hm-0 .. .hm-5 (zero inline styles). */
  bucket: 0 | 1 | 2 | 3 | 4 | 5;
}

export interface PairedContrast {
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

export interface AxisSemantics {
  xNegEn: string;
  xPosEn: string;
  yNegEn: string;
  yPosEn: string;
  xNegZh: string;
  xPosZh: string;
  yNegZh: string;
  yPosZh: string;
}

export interface MethodMapData {
  svg: {
    width: number;
    height: number;
    cx: number;
    cy: number;
    padL: number;
    padR: number;
    padT: number;
    padB: number;
    scale: number;
    meanX: number;
    meanY: number;
  };
  protocols: ProtocolMeta[];
  accuracyProtocols: ProtocolMeta[];
  methods: MethodRecord[];
  completeMethods: MethodRecord[];
  partialMethods: MethodRecord[];
  points: MdsPoint[];
  biplot: BiplotVector[];
  axisSemantics: AxisSemantics;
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
  /** Pairwise 7D profile distances for complete methods, keyed by sorted pair `${a}|${b}`. */
  pairwiseDistances: { a: string; b: string; d7: number; d2: number }[];
  agreement: AgreementCell[][];
  agreementSummary: {
    minRho: number;
    minPair: [AccuracyProtocolId, AccuracyProtocolId];
    maxOffDiagRho: number;
    maxOffDiagPair: [AccuracyProtocolId, AccuracyProtocolId];
    medianOffDiagRho: number;
  };
  contrasts: PairedContrast[];
}

/* --------------------------------------------------------------------------
 * Protocol metadata
 * -------------------------------------------------------------------------- */

const PROTOCOL_ZH: Record<AnyProtocolId, { title: string; short: string }> = {
  'mi-rest': { title: '运动想象与静息', short: '运动想象' },
  'beta-8ch': { title: 'SSVEP · 8 通道', short: 'BETA 8通道' },
  'beta-4ch': { title: 'SSVEP · 4 通道', short: 'BETA 4通道' },
  'arithmetic-rest': { title: '心算与静息', short: '心算负荷' },
  'p300-target': { title: 'P300 目标 ERP', short: 'P300 ERP' },
  'semantic-target': { title: '语义目标 ERP', short: '语义 ERP' },
  'sleep-scalp': { title: '头皮睡眠分期', short: '睡眠分期' },
  idle: { title: '空闲与指令', short: '空闲/指令' },
};

const PROTOCOL_SHORT_EN: Record<AnyProtocolId, string> = {
  'mi-rest': 'MI / rest',
  'beta-8ch': 'BETA 8ch',
  'beta-4ch': 'BETA 4ch',
  'arithmetic-rest': 'Arithmetic',
  'p300-target': 'P300 ERP',
  'semantic-target': 'Semantic ERP',
  'sleep-scalp': 'Sleep',
  idle: 'Idle / cmd',
};

const SHORT_NAMES: Record<string, string> = {
  'eeg-fm-masking/mae-r9cm-L2': 'eeg-fm-masking',
  'quark-base': 'Quark-B',
  'quark-large': 'Quark-L',
  'quark-huge': 'Quark-H',
  'quark-giant': 'Quark-G',
  'atom-large': 'Atom-L',
  'molecule-large': 'Molecule-L',
  'steegformer-base': 'ST-EEGFormer B',
  'steegformer-large': 'ST-EEGFormer L',
  'shallowfbcspnet': 'ShallowFBCSPNet',
  'logpower-ridge': 'Log band-power ridge',
  'xdawncov-ts-lr': 'XDAWNCov+TS+LR',
};

const MODE_ZH: Record<string, string> = {
  'Supervised fit': '监督拟合',
  'Frozen encoder + ridge head': '冻结编码器 + 岭回归分类头',
  'Frozen encoder + linear head': '冻结编码器 + 线性分类头',
  'Scratch · 20 epochs': '从头训练 · 20 轮',
  'Known-frequency reference · no fitting': '已知频率参考 · 无需拟合',
  'Analytic reference': '免训练参考',
  'Band-power ridge comparator': '对数频带功率岭回归对照',
};

const translateMode = (mode: string): string => {
  if (MODE_ZH[mode]) return MODE_ZH[mode];
  if (/frozen/i.test(mode)) return '冻结编码器 + 岭回归分类头';
  if (/scratch/i.test(mode)) return '从头训练';
  if (/known-frequency|analytic|no fitting/i.test(mode)) return '免训练参考';
  return '监督拟合';
};

const normalizeFamily = (raw: string): MethodFamily => {
  if (raw === 'foundation') return 'foundation';
  if (raw === 'small' || raw === 'compact') return 'compact';
  return 'classical';
};

const pageHrefFor = (id: string): string | null => {
  if (id === 'logpower-ridge') return '/methods/#log-band-power-ridge';
  if (/^(quark|atom|molecule)-/.test(id)) return '/methods/labram/';
  if (id === 'reve-small') return '/methods/reve/';
  const slug = methodSlugOf(id);
  return slug ? `/methods/${slug}/` : null;
};

/* --------------------------------------------------------------------------
 * Deterministic math utilities
 * -------------------------------------------------------------------------- */

/** Seeded PRNG (mulberry32) — 100% deterministic across runtimes. */
function mulberry32(seed: number): () => number {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

function normalSampler(rng: () => number): () => number {
  let spare: number | null = null;
  return () => {
    if (spare !== null) {
      const v = spare;
      spare = null;
      return v;
    }
    let u = 0;
    let v = 0;
    while (u <= 1e-12) u = rng();
    v = rng();
    const mag = Math.sqrt(-2 * Math.log(u));
    spare = mag * Math.sin(2 * Math.PI * v);
    return mag * Math.cos(2 * Math.PI * v);
  };
}

function mean(xs: number[]): number {
  return xs.reduce((a, b) => a + b, 0) / xs.length;
}

function sampleSd(xs: number[]): number {
  const m = mean(xs);
  const v = xs.reduce((acc, x) => acc + (x - m) * (x - m), 0) / (xs.length - 1);
  return Math.sqrt(Math.max(v, 1e-18));
}

function popSd(xs: number[]): number {
  const m = mean(xs);
  const v = xs.reduce((acc, x) => acc + (x - m) * (x - m), 0) / xs.length;
  return Math.sqrt(Math.max(v, 0));
}

function pearson(xs: number[], ys: number[]): number {
  const mx = mean(xs);
  const my = mean(ys);
  let num = 0;
  let dx = 0;
  let dy = 0;
  for (let i = 0; i < xs.length; i++) {
    const a = xs[i] - mx;
    const b = ys[i] - my;
    num += a * b;
    dx += a * a;
    dy += b * b;
  }
  const denom = Math.sqrt(dx * dy);
  return denom > 1e-15 ? num / denom : 0;
}

/** Average-rank transformation for Spearman correlation. */
function averageRanks(xs: number[]): number[] {
  const indexed = xs.map((v, i) => ({ v, i })).sort((a, b) => a.v - b.v);
  const out = new Array<number>(xs.length);
  let i = 0;
  while (i < indexed.length) {
    let j = i;
    while (j + 1 < indexed.length && Math.abs(indexed[j + 1].v - indexed[i].v) < 1e-12) j++;
    const avg = (i + j) / 2 + 1;
    for (let k = i; k <= j; k++) out[indexed[k].i] = avg;
    i = j + 1;
  }
  return out;
}

function spearman(xs: number[], ys: number[]): number {
  if (xs.length < 2) return 0;
  return pearson(averageRanks(xs), averageRanks(ys));
}

/**
 * Deterministic Jacobi eigendecomposition for a real symmetric n×n matrix.
 * Returns eigenvalues and unit eigenvectors sorted by eigenvalue descending.
 */
function jacobiEigenSymmetric(matrix: number[][]): { values: number[]; vectors: number[][] } {
  const n = matrix.length;
  const A = matrix.map(row => [...row]);
  const V: number[][] = Array.from({ length: n }, (_, i) =>
    Array.from({ length: n }, (_, j) => (i === j ? 1 : 0)),
  );

  const maxSweeps = 120;
  for (let sweep = 0; sweep < maxSweeps; sweep++) {
    let maxOff = 0;
    let p = 0;
    let q = 1;
    for (let i = 0; i < n; i++) {
      for (let j = i + 1; j < n; j++) {
        const val = Math.abs(A[i][j]);
        if (val > maxOff) {
          maxOff = val;
          p = i;
          q = j;
        }
      }
    }
    if (maxOff < 1e-12) break;

    const app = A[p][p];
    const aqq = A[q][q];
    const apq = A[p][q];
    const tau = (aqq - app) / (2 * apq);
    const t = tau >= 0 ? 1 / (tau + Math.sqrt(1 + tau * tau)) : -1 / (-tau + Math.sqrt(1 + tau * tau));
    const c = 1 / Math.sqrt(1 + t * t);
    const s = t * c;

    A[p][p] = app - t * apq;
    A[q][q] = aqq + t * apq;
    A[p][q] = 0;
    A[q][p] = 0;

    for (let k = 0; k < n; k++) {
      if (k !== p && k !== q) {
        const akp = A[k][p];
        const akq = A[k][q];
        A[k][p] = c * akp - s * akq;
        A[p][k] = A[k][p];
        A[k][q] = s * akp + c * akq;
        A[q][k] = A[k][q];
      }
    }
    for (let k = 0; k < n; k++) {
      const vkp = V[k][p];
      const vkq = V[k][q];
      V[k][p] = c * vkp - s * vkq;
      V[k][q] = s * vkp + c * vkq;
    }
  }

  const order = Array.from({ length: n }, (_, i) => i).sort((a, b) => A[b][b] - A[a][a]);
  const values = order.map(idx => A[idx][idx]);
  // vectors[i][k] is component i of eigenvector k
  const vectors = Array.from({ length: n }, (_, row) => order.map(col => V[row][col]));
  return { values, vectors };
}

/**
 * Classical MDS on an N×P level-removed profile matrix.
 * Returns 2D coordinates and eigenspectrum diagnostics.
 */
function classicalMds2D(profiles: number[][]): {
  coords: [number, number][];
  dist7: number[][];
  eigVals: number[];
  varianceRetainedPct: number;
  axis1Pct: number;
  axis2Pct: number;
} {
  const n = profiles.length;
  const p = profiles[0].length;
  const dist7: number[][] = Array.from({ length: n }, () => new Array<number>(n).fill(0));
  const d2: number[][] = Array.from({ length: n }, () => new Array<number>(n).fill(0));

  for (let i = 0; i < n; i++) {
    for (let j = i + 1; j < n; j++) {
      let s = 0;
      for (let k = 0; k < p; k++) {
        const diff = profiles[i][k] - profiles[j][k];
        s += diff * diff;
      }
      d2[i][j] = s;
      d2[j][i] = s;
      const d = Math.sqrt(s);
      dist7[i][j] = d;
      dist7[j][i] = d;
    }
  }

  // Double centering: B = -0.5 * J * D^2 * J
  const rowMeans = d2.map(row => mean(row));
  const grandMean = mean(rowMeans);
  const B: number[][] = Array.from({ length: n }, (_, i) =>
    Array.from({ length: n }, (_, j) => -0.5 * (d2[i][j] - rowMeans[i] - rowMeans[j] + grandMean)),
  );

  const { values, vectors } = jacobiEigenSymmetric(B);
  const posSum = values.filter(v => v > 1e-10).reduce((a, b) => a + b, 0) || 1;
  const l1 = Math.max(values[0], 0);
  const l2 = Math.max(values[1], 0);
  const s1 = Math.sqrt(l1);
  const s2 = Math.sqrt(l2);
  const coords: [number, number][] = Array.from({ length: n }, (_, i) => [vectors[i][0] * s1, vectors[i][1] * s2]);

  return {
    coords,
    dist7,
    eigVals: values,
    varianceRetainedPct: ((l1 + l2) / posSum) * 100,
    axis1Pct: (l1 / posSum) * 100,
    axis2Pct: (l2 / posSum) * 100,
  };
}

/**
 * Orthogonal 2D Procrustes alignment (rotation + optional reflection + translation,
 * preserving distance scale) mapping `source` onto `target`.
 */
function procrustes2D(target: [number, number][], source: [number, number][]): [number, number][] {
  const n = target.length;
  const tx = mean(target.map(p => p[0]));
  const ty = mean(target.map(p => p[1]));
  const sx = mean(source.map(p => p[0]));
  const sy = mean(source.map(p => p[1]));

  const T = target.map(([x, y]) => [x - tx, y - ty]);
  const S = source.map(([x, y]) => [x - sx, y - sy]);

  // Try both proper rotation (det=+1) and reflection (det=-1) and pick smaller Frobenius residual.
  const solve = (reflectY: boolean): { pts: [number, number][]; err: number } => {
    let a = 0;
    let b = 0;
    for (let i = 0; i < n; i++) {
      const x = S[i][0];
      const y = reflectY ? -S[i][1] : S[i][1];
      a += x * T[i][0] + y * T[i][1];
      b += x * T[i][1] - y * T[i][0];
    }
    const theta = Math.atan2(b, a);
    const c = Math.cos(theta);
    const s = Math.sin(theta);
    let err = 0;
    const pts: [number, number][] = new Array(n);
    for (let i = 0; i < n; i++) {
      const x = S[i][0];
      const y = reflectY ? -S[i][1] : S[i][1];
      const rx = c * x - s * y + tx;
      const ry = s * x + c * y + ty;
      pts[i] = [rx, ry];
      const dx = rx - target[i][0];
      const dy = ry - target[i][1];
      err += dx * dx + dy * dy;
    }
    return { pts, err };
  };

  const rot = solve(false);
  const ref = solve(true);
  return rot.err <= ref.err ? rot.pts : ref.pts;
}

/** Andrew's monotone chain convex hull in 2D. */
function convexHull(pts: [number, number][]): [number, number][] {
  if (pts.length <= 2) return pts;
  const sorted = [...pts].sort((a, b) => (a[0] === b[0] ? a[1] - b[1] : a[0] - b[0]));
  const cross = (o: [number, number], a: [number, number], b: [number, number]) =>
    (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0]);

  const lower: [number, number][] = [];
  for (const p of sorted) {
    while (lower.length >= 2 && cross(lower[lower.length - 2], lower[lower.length - 1], p) <= 0) lower.pop();
    lower.push(p);
  }
  const upper: [number, number][] = [];
  for (let i = sorted.length - 1; i >= 0; i--) {
    const p = sorted[i];
    while (upper.length >= 2 && cross(upper[upper.length - 2], upper[upper.length - 1], p) <= 0) upper.pop();
    upper.push(p);
  }
  lower.pop();
  upper.pop();
  return [...lower, ...upper];
}

/** Closed smooth SVG path (quadratic midpoint curve) around hull vertices. */
function smoothHullPath(hull: [number, number][]): string {
  if (hull.length < 3) return '';
  const n = hull.length;
  const fmt = (v: number) => v.toFixed(1);
  const mid = (a: [number, number], b: [number, number]): [number, number] => [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2];
  const start = mid(hull[n - 1], hull[0]);
  const parts: string[] = [`M${fmt(start[0])},${fmt(start[1])}`];
  for (let i = 0; i < n; i++) {
    const cur = hull[i];
    const next = hull[(i + 1) % n];
    const m = mid(cur, next);
    parts.push(`Q${fmt(cur[0])},${fmt(cur[1])} ${fmt(m[0])},${fmt(m[1])}`);
  }
  parts.push('Z');
  return parts.join(' ');
}

/* --------------------------------------------------------------------------
 * Assemble all cells from the 5 served sources
 * -------------------------------------------------------------------------- */

function buildMethodMap(): MethodMapData {
  // 1. Protocols metadata
  const protocols: ProtocolMeta[] = mvp.tracks.map(t => {
    const id = t.id as AnyProtocolId;
    return {
      id,
      type: t.type as 'accuracy' | 'tradeoff',
      titleEn: t.title,
      titleZh: PROTOCOL_ZH[id].title,
      shortEn: PROTOCOL_SHORT_EN[id],
      shortZh: PROTOCOL_ZH[id].short,
      dataset: t.dataset,
      subjects: t.subjects,
      chance: (t as { chanceLevel?: number | null }).chanceLevel ?? null,
      pageHref: `/protocols/${t.id}/`,
    };
  });

  const chanceByProtocol = new Map<AccuracyProtocolId, number>();
  for (const p of protocols) {
    if (p.type === 'accuracy' && p.chance !== null) {
      chanceByProtocol.set(p.id as AccuracyProtocolId, p.chance);
    }
  }

  const accuracyProtocols = ACCURACY_PROTOCOL_IDS.map(id => protocols.find(p => p.id === id)!);

  // 2. Method registry with strict deduplication
  const registry = new Map<string, MethodRecord>();
  const seenCells = new Set<string>();

  function ensureMethod(init: {
    id: string;
    name: string;
    family: MethodFamily;
    modeEn: string;
    sourceGroup: MethodRecord['sourceGroup'];
    specialLabel?: { en: string; zh: string };
  }): MethodRecord {
    const existing = registry.get(init.id);
    if (existing) return existing;
    const rec: MethodRecord = {
      id: init.id,
      name: init.name,
      shortName: SHORT_NAMES[init.id] ?? init.name,
      family: init.family,
      modeEn: init.modeEn,
      modeZh: translateMode(init.modeEn),
      pageHref: pageHrefFor(init.id),
      sourceGroup: init.sourceGroup,
      complete: false,
      coveredCount: 0,
      anyExposed: false,
      anyUnknownExposure: false,
      cells: {},
      specialLabel: init.specialLabel,
    };
    registry.set(init.id, rec);
    return rec;
  }

  function addAccuracyCell(rec: MethodRecord, cell: AccuracyCell) {
    const key = `${rec.id}\u0000${cell.protocol}`;
    if (seenCells.has(key)) {
      throw new Error(`method-map.ts: duplicate cell for ${rec.id} on ${cell.protocol}`);
    }
    seenCells.add(key);
    rec.cells[cell.protocol] = cell;
  }

  // Exposure check for core foundation models (LaBraM, CBraMod)
  coreExposure('labram');
  coreExposure('cbramod');

  // Source 1: Core matrix (mvp.json + core-matrix-20261106.json)
  for (const track of matrixTracks) {
    const pid = track.id as AnyProtocolId;
    for (const row of track.rows) {
      const fam = normalizeFamily(row.family);
      const rec = ensureMethod({
        id: row.id,
        name: row.name,
        family: fam,
        modeEn: row.mode,
        sourceGroup: 'core',
      });
      const exposure: ExposureState = 'not_exposed';
      if (pid === 'idle') {
        const idleCounts = row.added?.idle;
        // Parse released counts from xDetail/yDetail ("14 / 60 command trials") when added is absent
        const parsePair = (s: string): [number | null, number | null] => {
          const m = s.match(/(\d+)\s*\/\s*(\d+)/);
          return m ? [Number(m[1]), Number(m[2])] : [null, null];
        };
        const [det, cmdT] = idleCounts
          ? [idleCounts.commandsDetected.raw, idleCounts.commandTrials.raw]
          : parsePair(row.yDetail);
        const [fa, idT] = idleCounts
          ? [idleCounts.idleFalseActivations.raw, idleCounts.idleTrials.raw]
          : parsePair(row.xDetail);
        rec.idle = {
          detectionPct: row.y,
          falseActivationPct: row.x,
          commandsDetected: det,
          commandTrials: cmdT,
          falseActivations: fa,
          idleTrials: idT,
          cohortSize: 4,
          exposure,
          sourceFile: row.src,
        };
      } else {
        const accPid = pid as AccuracyProtocolId;
        const chance = chanceByProtocol.get(accPid)!;
        const iv = row.interval;
        if (!iv || iv.length !== 2) {
          throw new Error(`method-map.ts: missing interval for core cell ${row.id} on ${accPid}`);
        }
        addAccuracyCell(rec, {
          protocol: accPid,
          ba: row.y,
          lo: iv[0],
          hi: iv[1],
          z: (row.y - chance) / (100 - chance),
          macroF1: Number.isFinite(row.x) ? row.x : null,
          exposure,
          sourceFile: row.src,
        });
      }
    }
  }

  // Source 2: Further foundation encoders (matrix panel, complete only)
  for (const pid of [...ACCURACY_PROTOCOL_IDS, 'idle' as const]) {
    for (const row of fmRowsByProtocol[pid] ?? []) {
      if (row.model.panel !== 'matrix' || row.status !== 'complete') continue;
      const rec = ensureMethod({
        id: row.model.id,
        name: row.model.name,
        family: 'foundation',
        modeEn: row.mode,
        sourceGroup: 'fm',
      });
      if (pid === 'idle') {
        const i = row.idle!;
        const detPct = i.commandTrials.raw > 0 ? (i.detected.raw / i.commandTrials.raw) * 100 : 0;
        const faPct = i.idleTrials.raw > 0 ? (i.falseActivations.raw / i.idleTrials.raw) * 100 : 0;
        // Strictly omit i.abstain (always_abstain_participants)
        rec.idle = {
          detectionPct: detPct,
          falseActivationPct: faPct,
          commandsDetected: i.detected.raw,
          commandTrials: i.commandTrials.raw,
          falseActivations: i.falseActivations.raw,
          idleTrials: i.idleTrials.raw,
          cohortSize: 4,
          exposure: row.exposure.status,
          sourceFile: row.file,
        };
      } else {
        const chance = chanceByProtocol.get(pid)!;
        const ba = row.primary!.raw;
        const [lo, hi] = [row.interval![0].raw, row.interval![1].raw];
        addAccuracyCell(rec, {
          protocol: pid,
          ba,
          lo,
          hi,
          z: (ba - chance) / (100 - chance),
          macroF1: row.secondary?.raw ?? null,
          exposure: row.exposure.status,
          sourceFile: row.file,
        });
      }
    }
  }

  // Source 3: Foundation checkpoints (LaBraM at Scale Quark B/L/H/G, Atom-L, Molecule-L, REVE Small)
  for (const model of fcModels) {
    const rec = ensureMethod({
      id: model.id,
      name: model.name,
      family: 'foundation',
      modeEn: 'Frozen encoder + ridge head',
      sourceGroup: 'fc',
      specialLabel: model.label
        ? { en: model.label, zh: '早期检查点（第 15 / 200 轮）' }
        : undefined,
    });
    for (const pid of ACCURACY_PROTOCOL_IDS) {
      const c = fcCells[pid].find(x => x.model.id === model.id);
      if (!c || !c.ba || !c.interval) continue;
      const chance = chanceByProtocol.get(pid)!;
      const ba = c.ba.raw;
      addAccuracyCell(rec, {
        protocol: pid,
        ba,
        lo: c.interval[0].raw,
        hi: c.interval[1].raw,
        z: (ba - chance) / (100 - chance),
        macroF1: c.macroF1?.raw ?? null,
        exposure: c.flagged ? 'exposed' : 'not_exposed',
        sourceFile: c.ba.src,
        noteTag: c.label ?? undefined,
      });
    }
    const idleCell = fcCells.idle.find(x => x.model.id === model.id);
    if (idleCell?.idle) {
      const i = idleCell.idle;
      rec.idle = {
        detectionPct: i.miTrials.raw > 0 ? (i.detected.raw / i.miTrials.raw) * 100 : 0,
        falseActivationPct: i.idleTrials.raw > 0 ? (i.falseTriggers.raw / i.idleTrials.raw) * 100 : 0,
        commandsDetected: i.detected.raw,
        commandTrials: i.miTrials.raw,
        falseActivations: i.falseTriggers.raw,
        idleTrials: i.idleTrials.raw,
        cohortSize: 4,
        exposure: idleCell.flagged ? 'exposed' : 'not_exposed',
        sourceFile: i.detected.src,
      };
    }
  }

  // Source 4: EEGPT
  {
    const rec = ensureMethod({
      id: 'eegpt',
      name: eegptModel.name,
      family: 'foundation',
      modeEn: eegptModel.mode,
      sourceGroup: 'eegpt',
    });
    for (const pid of ACCURACY_PROTOCOL_IDS) {
      const c = eegptCells[pid];
      if (!c?.primary || !c.interval) continue;
      const chance = chanceByProtocol.get(pid)!;
      const ba = c.primary.raw;
      addAccuracyCell(rec, {
        protocol: pid,
        ba,
        lo: c.interval[0].raw,
        hi: c.interval[1].raw,
        z: (ba - chance) / (100 - chance),
        macroF1: c.macroF1?.raw ?? null,
        exposure: (c.exposure.status as ExposureState) ?? 'not_exposed',
        sourceFile: c.primary.src,
      });
    }
    const ic = eegptCells.idle;
    if (ic?.idle) {
      // Strictly omit ic.idle.abstain
      rec.idle = {
        detectionPct: ic.idle.detection.raw,
        falseActivationPct: ic.idle.falseActivation.raw,
        commandsDetected: ic.idle.detected.raw,
        commandTrials: ic.idle.commandTrials.raw,
        falseActivations: ic.idle.falseActivations.raw,
        idleTrials: ic.idle.idleTrials.raw,
        cohortSize: 4,
        exposure: (ic.exposure.status as ExposureState) ?? 'not_exposed',
        sourceFile: ic.idle.detected.src,
      };
    }
  }

  // Source 5: Log band-power ridge comparator (7 accuracy protocols)
  {
    const rec = ensureMethod({
      id: 'logpower-ridge',
      name: 'Log band-power ridge',
      family: 'classical',
      modeEn: 'Band-power ridge comparator',
      sourceGroup: 'logpower',
      specialLabel: {
        en: '5 bands, visible channels · comparator beside matrix',
        zh: '5 个频带、可见通道 · 矩阵旁对照',
      },
    });
    for (const pid of ACCURACY_PROTOCOL_IDS) {
      const c = logpowerCells[pid];
      if (!c) continue;
      const chance = chanceByProtocol.get(pid)!;
      const ba = c.primary.raw;
      addAccuracyCell(rec, {
        protocol: pid,
        ba,
        lo: c.interval[0].raw,
        hi: c.interval[1].raw,
        z: (ba - chance) / (100 - chance),
        macroF1: c.macroF1.raw,
        exposure: 'not_exposed',
        sourceFile: LOGPOWER_JSON,
      });
    }
  }

  // Source 6: Core matrix 2026-11-22 (E1 gap fills, E2 Group eTRCA/TDCA, E9 modern braindecode 2.0 architectures)
  for (const track of (cm22 as any).tracks as Array<any>) {
    const pid = track.id as AnyProtocolId;
    for (const row of track.rows as Array<any>) {
      const fam = normalizeFamily(row.family);
      const rec = ensureMethod({
        id: row.method,
        name: row.name,
        family: fam,
        modeEn: row.mode.replace(/^\d+-fold /, ''),
        sourceGroup: 'core',
      });
      if (pid === 'idle') {
        if (row.idle && !rec.idle) {
          rec.idle = {
            detectionPct: row.idle.correct_command_pct,
            falseActivationPct: row.idle.idle_false_activation_pct,
            commandsDetected: row.idle.commands_detected,
            commandTrials: row.idle.command_trials,
            falseActivations: row.idle.idle_false_activations,
            idleTrials: row.idle.idle_trials,
            cohortSize: 4,
            exposure: 'not_exposed',
            sourceFile: row.csv,
          };
        }
      } else {
        const accPid = pid as AccuracyProtocolId;
        if (rec.cells[accPid]) continue;
        const chance = chanceByProtocol.get(accPid)!;
        const iv = row.interval_95_pct as [number, number];
        addAccuracyCell(rec, {
          protocol: accPid,
          ba: row.balanced_accuracy_pct,
          lo: iv[0],
          hi: iv[1],
          z: (row.balanced_accuracy_pct - chance) / (100 - chance),
          macroF1: Number.isFinite(row.macro_f1) ? row.macro_f1 : null,
          exposure: 'not_exposed',
          sourceFile: row.csv,
        });
      }
    }
  }

  // Source 7: Foundation probes 2026-11-22 (E3 PhysioWave-T + E5 ST-EEGFormer Small & LargeV2)
  for (const [slug, m] of Object.entries((fp22 as any).models as Record<string, any>)) {
    const rec = ensureMethod({
      id: slug,
      name: m.name,
      family: 'foundation',
      modeEn: 'Frozen encoder + ridge head',
      sourceGroup: 'fc',
    });
    for (const pid of ACCURACY_PROTOCOL_IDS) {
      const c = m.cells[pid];
      if (!c) continue;
      const chance = chanceByProtocol.get(pid)!;
      const exp = (m.exposure_by_protocol[pid] ?? 'unknown') as ExposureState;
      addAccuracyCell(rec, {
        protocol: pid,
        ba: c.balanced_accuracy_pct,
        lo: c.interval_95_pct[0],
        hi: c.interval_95_pct[1],
        z: (c.balanced_accuracy_pct - chance) / (100 - chance),
        macroF1: c.macro_f1 ?? null,
        exposure: exp,
        sourceFile: 'foundation-probes-20261122.json',
      });
    }
    const ic = m.cells.idle;
    if (ic) {
      rec.idle = {
        detectionPct: ic.correct_command_pct,
        falseActivationPct: ic.idle_false_activation_pct,
        commandsDetected: ic.commands_detected,
        commandTrials: ic.command_trials,
        falseActivations: ic.idle_false_activations,
        idleTrials: ic.idle_trials,
        cohortSize: 4,
        exposure: (m.exposure_by_protocol.idle ?? 'unknown') as ExposureState,
        sourceFile: 'foundation-probes-20261122.json',
      };
    }
  }

  // Source 8: Wave 2 & Wave 3 zero-overlap foundation probes (2026-12-10 & 2026-12-19)
  for (const [srcFile, payload] of [
    ['foundation-probes-20261210.json', fp1210],
    ['foundation-probes-20261219.json', fp1219],
  ] as const) {
    for (const [slug, m] of Object.entries((payload as any).models as Record<string, any>)) {
      const rec = ensureMethod({
        id: slug,
        name: m.name,
        family: 'foundation',
        modeEn: 'Frozen encoder + ridge head',
        sourceGroup: 'fc',
      });
      for (const pid of ACCURACY_PROTOCOL_IDS) {
        const c = m.cells[pid];
        if (!c || c.status === 'not_applicable' || c.balanced_accuracy_pct == null) continue;
        const chance = chanceByProtocol.get(pid)!;
        const ci = c.interval_95_pct ?? c.ci95_pct ?? [c.balanced_accuracy_pct, c.balanced_accuracy_pct];
        addAccuracyCell(rec, {
          protocol: pid,
          ba: c.balanced_accuracy_pct,
          lo: ci[0],
          hi: ci[1],
          z: (c.balanced_accuracy_pct - chance) / (100 - chance),
          macroF1: c.macro_f1 ?? null,
          exposure: (m.exposure_by_protocol?.[pid] ?? 'not_exposed') as ExposureState,
          sourceFile: srcFile,
        });
      }
      const ic = m.cells.idle;
      if (ic && ic.detection_rate_pct != null) {
        rec.idle = {
          detectionPct: ic.detection_rate_pct,
          falseActivationPct: ic.false_activation_pct,
          commandsDetected: ic.commands_detected ?? null,
          commandTrials: ic.command_trials ?? null,
          falseActivations: ic.false_activations ?? null,
          idleTrials: ic.idle_trials ?? null,
          cohortSize: 4,
          exposure: (m.exposure_by_protocol?.idle ?? 'not_exposed') as ExposureState,
          sourceFile: srcFile,
        };
      }
    }
  }

  // Finalize flags & deterministic non-ranking ordering (family -> alphabetical name)
  const familyOrder: Record<MethodFamily, number> = { foundation: 0, compact: 1, classical: 2 };
  const methods: MethodRecord[] = [...registry.values()]
    .map(m => {
      const accCells = ACCURACY_PROTOCOL_IDS.map(pid => m.cells[pid]).filter(Boolean) as AccuracyCell[];
      m.coveredCount = accCells.length;
      m.complete = accCells.length === ACCURACY_PROTOCOL_IDS.length;
      m.anyExposed = accCells.some(c => c.exposure === 'exposed');
      m.anyUnknownExposure = accCells.some(c => c.exposure === 'unknown');
      return m;
    })
    .sort((a, b) => {
      const fo = familyOrder[a.family] - familyOrder[b.family];
      if (fo !== 0) return fo;
      return a.name.localeCompare(b.name, 'en');
    });

  const completeMethods = methods.filter(m => m.complete);
  const partialMethods = methods.filter(m => !m.complete);
  const N = completeMethods.length;
  const P = ACCURACY_PROTOCOL_IDS.length;

  // 3. Level-removed profile matrix for complete methods
  const rawZ: number[][] = completeMethods.map(m =>
    ACCURACY_PROTOCOL_IDS.map(pid => m.cells[pid]!.z),
  );

  // Column SDs across complete methods (used for standardized interval resampling SD)
  const colSds = Array.from({ length: P }, (_, j) => sampleSd(rawZ.map(row => row[j])));

  function toLevelRemovedProfiles(zMat: number[][]): number[][] {
    const cMeans = Array.from({ length: P }, (_, j) => mean(zMat.map(row => row[j])));
    const cSds = Array.from({ length: P }, (_, j) => sampleSd(zMat.map(row => row[j])));
    return zMat.map(row => {
      const std = row.map((v, j) => (v - cMeans[j]) / cSds[j]);
      const rMean = mean(std);
      return std.map(v => v - rMean);
    });
  }

  const baseProfiles = toLevelRemovedProfiles(rawZ);
  const baseMds = classicalMds2D(baseProfiles);

  // Deterministic sign convention:
  // Axis 1: positive correlation with mi-rest profile (index 0)
  // Axis 2: positive correlation with sleep-scalp profile (index 6)
  const xsRaw = baseMds.coords.map(c => c[0]);
  const ysRaw = baseMds.coords.map(c => c[1]);
  const signX = pearson(xsRaw, baseProfiles.map(r => r[0])) < 0 ? -1 : 1;
  const signY = pearson(ysRaw, baseProfiles.map(r => r[6])) < 0 ? -1 : 1;
  const baseCoords: [number, number][] = baseMds.coords.map(([x, y]) => [x * signX, y * signY]);

  const xs = baseCoords.map(c => c[0]);
  const ys = baseCoords.map(c => c[1]);

  // 4. Distance correlation & 3-nearest-neighbour retention
  const d7Flat: number[] = [];
  const d2Flat: number[] = [];
  const dist2: number[][] = Array.from({ length: N }, () => new Array<number>(N).fill(0));
  const pairwiseDistances: { a: string; b: string; d7: number; d2: number }[] = [];

  for (let i = 0; i < N; i++) {
    for (let j = i + 1; j < N; j++) {
      const d7 = baseMds.dist7[i][j];
      const dx = xs[i] - xs[j];
      const dy = ys[i] - ys[j];
      const d2 = Math.sqrt(dx * dx + dy * dy);
      dist2[i][j] = d2;
      dist2[j][i] = d2;
      d7Flat.push(d7);
      d2Flat.push(d2);
      pairwiseDistances.push({ a: completeMethods[i].id, b: completeMethods[j].id, d7, d2 });
    }
  }
  const distanceCorrelation = pearson(d7Flat, d2Flat);

  const kNN = (mat: number[][], i: number, k = 3): number[] =>
    Array.from({ length: N }, (_, j) => j)
      .filter(j => j !== i)
      .sort((a, b) => mat[i][a] - mat[i][b])
      .slice(0, k);

  let totalKept = 0;
  const nnInfo = Array.from({ length: N }, (_, i) => {
    const t3 = kNN(baseMds.dist7, i, 3);
    const m3 = kNN(dist2, i, 3);
    const setT = new Set(t3);
    const kept = m3.filter(idx => setT.has(idx)).length;
    totalKept += kept;
    return {
      kept,
      trueNeighbours: t3.map(idx => completeMethods[idx].id),
      mapNeighbours: m3.map(idx => completeMethods[idx].id),
    };
  });
  const nnRetentionPct = (totalKept / (3 * N)) * 100;

  // 5. 200-draw seeded resampling within published 95% intervals + Procrustes alignment
  const DRAWS = 200;
  const rng = mulberry32(20261106);
  const randn = normalSampler(rng);
  const resampledCoords: [number, number][][] = Array.from({ length: N }, () => []);

  for (let d = 0; d < DRAWS; d++) {
    const zDraw: number[][] = completeMethods.map(m =>
      ACCURACY_PROTOCOL_IDS.map(pid => {
        const cell = m.cells[pid]!;
        const chance = chanceByProtocol.get(pid)!;
        const sd = Math.max((cell.hi - cell.lo) / 3.92, 0.05);
        const ySim = Math.min(100, Math.max(0, cell.ba + randn() * sd));
        return (ySim - chance) / (100 - chance);
      }),
    );
    const profDraw = toLevelRemovedProfiles(zDraw);
    const mdsDraw = classicalMds2D(profDraw);
    const aligned = procrustes2D(baseCoords, mdsDraw.coords);
    for (let i = 0; i < N; i++) {
      resampledCoords[i].push(aligned[i]);
    }
  }

  // 6. Isotropic SVG projection (viewBox 0 0 760 520)
  const SVG_W = 760;
  const SVG_H = 520;
  const PAD_L = 78;
  const PAD_R = 78;
  const PAD_T = 56;
  const PAD_B = 64;
  const plotW = SVG_W - PAD_L - PAD_R;
  const plotH = SVG_H - PAD_T - PAD_B;

  const minX = Math.min(...xs);
  const maxX = Math.max(...xs);
  const minY = Math.min(...ys);
  const maxY = Math.max(...ys);
  const midX = (minX + maxX) / 2;
  const midY = (minY + maxY) / 2;
  const spanX = Math.max(maxX - minX, 0.5);
  const spanY = Math.max(maxY - minY, 0.5);
  // Leave ~14% breathing room for uncertainty hulls & edge labels while staying 1:1 isotropic
  const scale = Math.min((plotW * 0.86) / spanX, (plotH * 0.84) / spanY);
  const cx = PAD_L + plotW / 2;
  const cy = PAD_T + plotH / 2;

  const project = (x: number, y: number): [number, number] => [
    cx + (x - midX) * scale,
    cy - (y - midY) * scale, // SVG y grows downward
  ];

  // Build points with 80% uncertainty hulls & flat-profile flags
  const rawPoints: Omit<MdsPoint, 'lx' | 'ly' | 'labelAnchor'>[] = completeMethods.map((m, i) => {
    const [bx, by] = baseCoords[i];
    const [sx, sy] = project(bx, by);

    // 80% inner cloud around base position
    const cloud = resampledCoords[i]
      .map(([rx, ry]) => {
        const [psx, psy] = project(rx, ry);
        const dist = Math.hypot(psx - sx, psy - sy);
        return { psx, psy, dist };
      })
      .sort((a, b) => a.dist - b.dist);

    const keepCount = Math.max(8, Math.round(DRAWS * 0.8));
    const innerPts: [number, number][] = cloud.slice(0, keepCount).map(c => [c.psx, c.psy]);
    const hull = convexHull(innerPts);
    const hullPath = smoothHullPath(hull);
    const cloudRadiusPx = cloud[Math.floor(DRAWS * 0.5)].dist;

    // Flat-profile check: compare profile SD across the 7 protocols vs. cell resampling SD in standardized space
    const profileSd = popSd(baseProfiles[i]);
    const resampleVars = ACCURACY_PROTOCOL_IDS.map((pid, j) => {
      const cell = m.cells[pid]!;
      const chance = chanceByProtocol.get(pid)!;
      const sdZ = (cell.hi - cell.lo) / 3.92 / (100 - chance);
      const sdStd = sdZ / colSds[j];
      return sdStd * sdStd;
    });
    const resampleSd = Math.sqrt(mean(resampleVars));
    const flatProfile = profileSd < 1.5 * resampleSd;

    const profileObj = Object.fromEntries(
      ACCURACY_PROTOCOL_IDS.map((pid, j) => [pid, baseProfiles[i][j]]),
    ) as Record<AccuracyProtocolId, number>;

    return {
      id: m.id,
      name: m.name,
      shortName: m.shortName,
      family: m.family,
      x: bx,
      y: by,
      sx,
      sy,
      profile: profileObj,
      neighboursKept: nnInfo[i].kept,
      trueNeighbours: nnInfo[i].trueNeighbours,
      mapNeighbours: nnInfo[i].mapNeighbours,
      flatProfile,
      profileSd,
      resampleSd,
      hullPath,
      cloudRadiusPx,
      anyExposed: m.anyExposed,
      anyUnknownExposure: m.anyUnknownExposure,
      pageHref: m.pageHref,
    };
  });

  // 7. Deterministic anti-overlap smart label placement
  const placedBoxes: { x1: number; y1: number; x2: number; y2: number }[] = [];
  // Order outer points first so central cluster labels fill remaining whitespace cleanly
  const placementOrder = rawPoints
    .map((pt, idx) => ({ idx, r: Math.hypot(pt.sx - cx, pt.sy - cy) }))
    .sort((a, b) => b.r - a.r)
    .map(o => o.idx);

  const labelPos = new Array<{ lx: number; ly: number; anchor: 'start' | 'end' | 'middle' }>(N);
  const candidates: { dx: number; dy: number; anchor: 'start' | 'end' | 'middle' }[] = [
    { dx: 10, dy: -6, anchor: 'start' },
    { dx: -10, dy: -6, anchor: 'end' },
    { dx: 10, dy: 12, anchor: 'start' },
    { dx: -10, dy: 12, anchor: 'end' },
    { dx: 0, dy: -13, anchor: 'middle' },
    { dx: 0, dy: 18, anchor: 'middle' },
    { dx: 14, dy: 3, anchor: 'start' },
    { dx: -14, dy: 3, anchor: 'end' },
    { dx: 18, dy: -18, anchor: 'start' },
    { dx: -18, dy: -18, anchor: 'end' },
    { dx: 18, dy: 22, anchor: 'start' },
    { dx: -18, dy: 22, anchor: 'end' },
    { dx: 28, dy: -26, anchor: 'start' },
    { dx: -28, dy: -26, anchor: 'end' },
    { dx: 28, dy: 30, anchor: 'start' },
    { dx: -28, dy: 30, anchor: 'end' },
    { dx: -38, dy: -8, anchor: 'end' },
    { dx: 38, dy: -8, anchor: 'start' },
    { dx: -38, dy: 16, anchor: 'end' },
    { dx: 38, dy: 16, anchor: 'start' },
    { dx: 0, dy: -32, anchor: 'middle' },
    { dx: 0, dy: 36, anchor: 'middle' },
  ];

  const boxOverlap = (
    a: { x1: number; y1: number; x2: number; y2: number },
    b: { x1: number; y1: number; x2: number; y2: number },
  ): number => {
    const ox = Math.max(0, Math.min(a.x2, b.x2) - Math.max(a.x1, b.x1));
    const oy = Math.max(0, Math.min(a.y2, b.y2) - Math.max(a.y1, b.y1));
    return ox * oy;
  };

  for (const idx of placementOrder) {
    const pt = rawPoints[idx];
    const approxW = Math.max(42, pt.shortName.length * 6.3 + 6);
    const approxH = 13;
    let bestCand = candidates[0];
    let minPenalty = Infinity;
    let chosenBox = { x1: 0, y1: 0, x2: 0, y2: 0 };

    for (let ci = 0; ci < candidates.length; ci++) {
      const c = candidates[ci];
      const lx = pt.sx + c.dx;
      const ly = pt.sy + c.dy;
      const x1 = c.anchor === 'start' ? lx : c.anchor === 'end' ? lx - approxW : lx - approxW / 2;
      const x2 = x1 + approxW;
      const y1 = ly - approxH + 2;
      const y2 = ly + 3;
      const box = { x1, y1, x2, y2 };

      let penalty = ci * 0.4;
      // Keep inside viewBox margins
      if (x1 < 14) penalty += (14 - x1) * 40;
      if (x2 > SVG_W - 14) penalty += (x2 - (SVG_W - 14)) * 40;
      if (y1 < 22) penalty += (22 - y1) * 40;
      if (y2 > SVG_H - 28) penalty += (y2 - (SVG_H - 28)) * 40;

      // Penalize overlapping placed labels strongly so tight clusters fan out cleanly
      for (const pb of placedBoxes) {
        penalty += boxOverlap(box, pb) * 9.0;
      }
      // Penalize overlapping any point circle
      for (let j = 0; j < N; j++) {
        if (j === idx) continue;
        const other = rawPoints[j];
        const pBox = { x1: other.sx - 8, y1: other.sy - 8, x2: other.sx + 8, y2: other.sy + 8 };
        penalty += boxOverlap(box, pBox) * 5.0;
      }

      if (penalty < minPenalty) {
        minPenalty = penalty;
        bestCand = c;
        chosenBox = box;
      }
    }

    placedBoxes.push(chosenBox);
    labelPos[idx] = {
      lx: pt.sx + bestCand.dx,
      ly: pt.sy + bestCand.dy,
      anchor: bestCand.anchor,
    };
  }

  const points: MdsPoint[] = rawPoints.map((pt, i) => ({
    ...pt,
    lx: labelPos[i].lx,
    ly: labelPos[i].ly,
    labelAnchor: labelPos[i].anchor,
  }));

  // 8. Protocol Biplot Loadings
  const biplotRadius = Math.min(plotW, plotH) * 0.39;
  const biplot: BiplotVector[] = ACCURACY_PROTOCOL_IDS.map((pid, j) => {
    const col = baseProfiles.map(row => row[j]);
    const rx = pearson(col, xs);
    const ry = pearson(col, ys);
    const tx = cx + rx * biplotRadius;
    const ty = cy - ry * biplotRadius;
    const norm = Math.hypot(rx, ry) || 1;
    const lx = tx + (rx / norm) * 16;
    const ly = ty - (ry / norm) * 14;
    return {
      protocol: pid,
      shortEn: PROTOCOL_SHORT_EN[pid],
      shortZh: PROTOCOL_ZH[pid].short,
      rx,
      ry,
      tx,
      ty,
      lx,
      ly,
    };
  });

  // Semantic axis end labels derived directly from strongest positive & negative biplot loadings
  const byX = [...biplot].sort((a, b) => a.rx - b.rx);
  const byY = [...biplot].sort((a, b) => a.ry - b.ry);
  const join2 = (items: BiplotVector[], lang: 'en' | 'zh') =>
    items.map(b => (lang === 'zh' ? b.shortZh : b.shortEn)).join(lang === 'zh' ? ' / ' : ' & ');

  const xNegVecs = byX.slice(0, 2);
  const xPosVecs = byX.slice(-2).reverse();
  const yNegVecs = byY.slice(0, 2);
  const yPosVecs = byY.slice(-2).reverse();

  const axisSemantics: AxisSemantics = {
    xNegEn: `Relatively stronger on ${join2(xNegVecs, 'en')}`,
    xPosEn: `Relatively stronger on ${join2(xPosVecs, 'en')}`,
    yNegEn: `Relatively stronger on ${join2(yNegVecs, 'en')}`,
    yPosEn: `Relatively stronger on ${join2(yPosVecs, 'en')}`,
    xNegZh: `相对偏向 ${join2(xNegVecs, 'zh')}`,
    xPosZh: `相对偏向 ${join2(xPosVecs, 'zh')}`,
    yNegZh: `相对偏向 ${join2(yNegVecs, 'zh')}`,
    yPosZh: `相对偏向 ${join2(yPosVecs, 'zh')}`,
  };

  // 9. 7×7 Protocol Agreement Matrix (Spearman rho & 1 - rho across ALL shared methods)
  const bucketOf = (rho: number, isDiag: boolean): 0 | 1 | 2 | 3 | 4 | 5 => {
    if (isDiag) return 5;
    if (rho < 0.0) return 0;
    if (rho < 0.25) return 1;
    if (rho < 0.5) return 2;
    if (rho < 0.75) return 3;
    return 4;
  };

  const offDiag: { p1: AccuracyProtocolId; p2: AccuracyProtocolId; rho: number }[] = [];
  const agreement: AgreementCell[][] = ACCURACY_PROTOCOL_IDS.map((rowId, ri) =>
    ACCURACY_PROTOCOL_IDS.map((colId, ci) => {
      const shared = methods.filter(m => m.cells[rowId] && m.cells[colId]);
      const v1 = shared.map(m => m.cells[rowId]!.ba);
      const v2 = shared.map(m => m.cells[colId]!.ba);
      const rho = ri === ci ? 1 : spearman(v1, v2);
      if (ci > ri) offDiag.push({ p1: rowId, p2: colId, rho });
      return {
        row: rowId,
        col: colId,
        rho,
        disagreement: ri === ci ? 0 : 1 - rho,
        sharedCount: shared.length,
        bucket: bucketOf(rho, ri === ci),
      };
    }),
  );

  const sortedOff = [...offDiag].sort((a, b) => a.rho - b.rho);
  const midOff = sortedOff[Math.floor(sortedOff.length / 2)];
  const agreementSummary = {
    minRho: sortedOff[0].rho,
    minPair: [sortedOff[0].p1, sortedOff[0].p2] as [AccuracyProtocolId, AccuracyProtocolId],
    maxOffDiagRho: sortedOff[sortedOff.length - 1].rho,
    maxOffDiagPair: [sortedOff[sortedOff.length - 1].p1, sortedOff[sortedOff.length - 1].p2] as [
      AccuracyProtocolId,
      AccuracyProtocolId,
    ],
    medianOffDiagRho: midOff.rho,
  };

  // 10. Published paired contrasts lookup (core-matrix-20261106.json + logpower P1 + fc ladder C1–C3)
  const contrasts: PairedContrast[] = [];
  const seenContrastPair = new Set<string>();

  const cmContrasts = (cm as any).contrasts as any[];
  for (const c of cmContrasts) {
    if (c.left.method === c.right.method) continue;
    // Keep only main matrix arms (exclude sensitivity arms raw / bp8-32)
    if (c.left.arm && c.left.arm !== 'bp4-40' && c.left.arm !== 'erp50') continue;
    if (c.right.arm && c.right.arm !== 'bp4-40' && c.right.arm !== 'erp50') continue;
    if (!(ACCURACY_PROTOCOL_IDS as readonly string[]).includes(c.protocol)) continue;

    const gov = c.intervals.find((iv: any) => iv.governs) ?? c.intervals[0];
    const pairKey = [c.protocol, ...[c.left.method, c.right.method].sort()].join('|');
    if (seenContrastPair.has(pairKey)) continue;
    seenContrastPair.add(pairKey);

    const adjEn: string = gov.label;
    const adjZh: string = coreZhTable[adjEn] ?? adjEn;
    const compEn: string | undefined = c.comparator_label;
    const compZh: string | undefined = compEn ? (coreZhTable[compEn] ?? compEn) : undefined;

    contrasts.push({
      id: c.id,
      protocol: c.protocol as AccuracyProtocolId,
      leftId: c.left.method,
      leftName: c.left.name,
      rightId: c.right.method,
      rightName: c.right.name,
      participants: c.participants,
      meanPp: c.mean_pp,
      loPp: gov.bounds[0],
      hiPp: gov.bounds[1],
      levelPct: Math.round(gov.level * 10000) / 100,
      adjustmentEn: adjEn,
      adjustmentZh: adjZh,
      reading: c.reading,
      withinTwoPoints: !!c.within_two_points,
      comparatorLabelEn: compEn,
      comparatorLabelZh: compZh,
      sourceFile: 'core-matrix-20261106.json',
    });
  }

  // Add Log band-power ridge P1 paired contrasts (vs Spectral ridge)
  for (const pid of ACCURACY_PROTOCOL_IDS) {
    const lp = logpowerCells[pid];
    if (!lp) continue;
    const pairKey = [pid, ...['logpower-ridge', 'spectral-ridge'].sort()].join('|');
    if (seenContrastPair.has(pairKey)) continue;
    seenContrastPair.add(pairKey);
    const reading: PairedContrast['reading'] =
      lp.p1.reading === 'above' ? 'higher' : lp.p1.reading === 'below' ? 'lower' : 'unresolved';
    contrasts.push({
      id: `LP/P1/${pid}`,
      protocol: pid,
      leftId: 'logpower-ridge',
      leftName: 'Log band-power ridge',
      rightId: 'spectral-ridge',
      rightName: 'Spectral ridge',
      participants: lp.people.raw,
      meanPp: lp.p1.difference.raw,
      loPp: lp.p1.lo.raw,
      hiPp: lp.p1.hi.raw,
      levelPct: 95,
      adjustmentEn: '95% paired participant bootstrap interval, unadjusted',
      adjustmentZh: '95% 配对被试自助法区间（未校正）',
      reading,
      withinTwoPoints: false,
      sourceFile: LOGPOWER_JSON,
    });
  }

  // Add Foundation Checkpoints ladder contrasts C1, C2, C3 (Quark-B / L / H)
  const fcNameById = Object.fromEntries(fcModels.map(m => [m.id, m.name]));
  for (const step of fcLadder.perProtocol) {
    if (!step.protocol || !(ACCURACY_PROTOCOL_IDS as readonly string[]).includes(step.protocol)) continue;
    const pid = step.protocol as AccuracyProtocolId;
    const pairKey = [pid, ...[step.a, step.b].sort()].join('|');
    if (seenContrastPair.has(pairKey)) continue;
    seenContrastPair.add(pairKey);
    const meanPp = step.raw * 100;
    const loPp = step.interval[0].raw * 100;
    const hiPp = step.interval[1].raw * 100;
    const reading: PairedContrast['reading'] =
      loPp > 0 ? 'higher' : hiPp < 0 ? 'lower' : 'unresolved';
    contrasts.push({
      id: `FC/${step.id}/${pid}`,
      protocol: pid,
      leftId: step.a,
      leftName: fcNameById[step.a] ?? step.a,
      rightId: step.b,
      rightName: fcNameById[step.b] ?? step.b,
      participants: step.cohort?.raw ?? accuracyProtocols.find(p => p.id === pid)!.subjects,
      meanPp,
      loPp,
      hiPp,
      levelPct: 95,
      adjustmentEn: '95% paired participant bootstrap interval, unadjusted (21 ladder contrasts)',
      adjustmentZh: '95% 配对被试自助法区间（未校正；共 21 项阶梯对比）',
      reading,
      withinTwoPoints: false,
      sourceFile: 'foundation-checkpoints-update.json',
    });
  }

  return {
    svg: {
      width: SVG_W,
      height: SVG_H,
      cx,
      cy,
      padL: PAD_L,
      padR: PAD_R,
      padT: PAD_T,
      padB: PAD_B,
      scale,
      meanX: midX,
      meanY: midY,
    },
    protocols,
    accuracyProtocols,
    methods,
    completeMethods,
    partialMethods,
    points,
    biplot,
    axisSemantics,
    diagnostics: {
      completeCount: completeMethods.length,
      partialCount: partialMethods.length,
      varianceRetainedPct: baseMds.varianceRetainedPct,
      axis1VariancePct: baseMds.axis1Pct,
      axis2VariancePct: baseMds.axis2Pct,
      distanceCorrelation,
      nnRetentionPct,
      flatProfileIds: points.filter(p => p.flatProfile).map(p => p.id),
      draws: DRAWS,
    },
    pairwiseDistances,
    agreement,
    agreementSummary,
    contrasts,
  };
}

export const methodMapData: MethodMapData = buildMethodMap();

/** Look up a published paired contrast for (protocol, leftId, rightId), handling reversed direction cleanly. */
export function lookupPairedContrast(
  protocol: AccuracyProtocolId,
  leftId: string,
  rightId: string,
): (PairedContrast & { reversed: boolean }) | null {
  if (leftId === rightId) return null;
  for (const c of methodMapData.contrasts) {
    if (c.protocol !== protocol) continue;
    if (c.leftId === leftId && c.rightId === rightId) {
      return { ...c, reversed: false };
    }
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

/** Compact, strictly whitelisted JSON payload for client-side explore-map.ts (zero private fields). */
export function buildClientPayload() {
  const d = methodMapData;
  return {
    svg: d.svg,
    protocols: d.protocols,
    accuracyProtocols: d.accuracyProtocols.map(p => p.id),
    methods: d.methods.map(m => ({
      id: m.id,
      name: m.name,
      shortName: m.shortName,
      family: m.family,
      modeEn: m.modeEn,
      modeZh: m.modeZh,
      pageHref: m.pageHref,
      complete: m.complete,
      coveredCount: m.coveredCount,
      anyExposed: m.anyExposed,
      anyUnknownExposure: m.anyUnknownExposure,
      specialLabel: m.specialLabel ?? null,
      cells: m.cells,
      idle: m.idle ?? null,
    })),
    points: d.points.map(p => ({
      id: p.id,
      name: p.name,
      shortName: p.shortName,
      family: p.family,
      x: Number(p.x.toFixed(4)),
      y: Number(p.y.toFixed(4)),
      sx: Number(p.sx.toFixed(2)),
      sy: Number(p.sy.toFixed(2)),
      lx: Number(p.lx.toFixed(2)),
      ly: Number(p.ly.toFixed(2)),
      labelAnchor: p.labelAnchor,
      profile: p.profile,
      neighboursKept: p.neighboursKept,
      trueNeighbours: p.trueNeighbours,
      mapNeighbours: p.mapNeighbours,
      flatProfile: p.flatProfile,
      hullPath: p.hullPath,
      anyExposed: p.anyExposed,
      anyUnknownExposure: p.anyUnknownExposure,
      pageHref: p.pageHref,
    })),
    biplot: d.biplot.map(b => ({
      protocol: b.protocol,
      shortEn: b.shortEn,
      shortZh: b.shortZh,
      rx: Number(b.rx.toFixed(3)),
      ry: Number(b.ry.toFixed(3)),
      tx: Number(b.tx.toFixed(2)),
      ty: Number(b.ty.toFixed(2)),
      lx: Number(b.lx.toFixed(2)),
      ly: Number(b.ly.toFixed(2)),
    })),
    axisSemantics: d.axisSemantics,
    diagnostics: d.diagnostics,
    contrasts: d.contrasts,
  };
}
