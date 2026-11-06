/**
 * The core-matrix protocols as pages: /protocols/ and /protocols/<id>/.
 *
 * Why: the home page served one protocol in its HTML and swapped the other
 * seven in with JavaScript (src/scripts/workbench.ts), so seven protocols had no
 * address. A reader on a method page who saw "BETA 10.8%" could not reach the
 * split, the electrodes or the training mode behind it, and a search for
 * "LaBraM BETA 4 channels" had no page to land on.
 *
 * Built from each track exactly as released (mvp.json is byte-identical to
 * /data/experiments.json, and each /data/<id>-protocol.json is the track without
 * its rows). The pages add no number. Every figure is a `Fig` that cites the
 * protocol's own download it is a leaf of — row figures its results CSV,
 * protocol-level figures its protocol JSON — and check-workbench.mjs re-reads
 * both files. Prose (protocol steps, limitation, attribution, notes) is the
 * payload's own English text, printed verbatim and marked lang="en" on the
 * Chinese pages, as on the home page.
 *
 * Never printed: the track's `status`. It still says "Research preview" in the
 * released bytes; that badge came off on 2026-10-01 (src/data/site.ts). Nor its
 * `privacyReview`, which reads as the reviewer's working notes: the page states
 * in one site-written sentence what is published and links the protocol JSON,
 * which holds the full note (decided 2026-10-02). Beside that sentence it prints
 * the dataset's reviewed rights note from the public-data register
 * (mvp.json `datasets[].detail`, `registerNote` below), as the home page's
 * register prints it — in Chinese with the English beside it on /zh/ — and,
 * where the review was amended for consent, a site-written consent caveat
 * (entity-copy.ts `consentCaveat`; review fix-up, 2026-10-02). And a JSON
 * fragment inside the `version` text is printed as its fields (`versionText`).
 */
import data from './mvp.json';
import { matrixTracks, matrixMethodOrder, cellStatus, coreCsvOf, CORE_MATRIX_JSON, type AddedIdle, type MatrixTrack } from './core-matrix';
import { corrections, requestedCitations, type Correction } from './releases';
import { datasetSlugOf, methodSlugOf, type Fig, type Fmt, type L, type MethodSlug } from './entities';
import { coreExposure, exposureOf, fmFileOf, fmRowsByProtocol, type FmRow } from './foundation-models';
import { trackTitle, type Locale } from './i18n';

type Track = MatrixTrack;

export interface ProtocolRow {
  id: string;
  name: string;
  family: string;
  methodSlug?: MethodSlug;
  /** Training mode as the payload states it, e.g. "Frozen encoder + ridge head". */
  mode: string;
  channels: Fig;
  people: Fig;
  primary: Fig;
  interval?: [Fig, Fig];
  secondary: Fig;
  /** Absent on the rows of core-matrix-update-20261106: their scoring time is not recorded (D61). */
  seconds?: Fig;
  /** Tradeoff protocol only: people whose calibrated threshold always abstains. */
  abstain?: Fig;
  primaryDetail: string;
  secondaryDetail: string;
  /** The home table's chance flags, worded without a second copy of the figure. */
  chanceFlag: 'at-or-below' | 'interval-reaches' | null;
  /** Where the retained seed sits among the seeds run, on the row that was re-run. */
  seedRank: 'highest' | 'lowest' | 'middle' | null;
  note: string;
  modelRights: string;
  /** A row of core-matrix-update-20261106 rather than of the released results CSV. */
  added?: { release: string; experiment: string; recipe: L; role: L | null; backend: string; label: L; note: L | null; idle?: AddedIdle };
}

export interface Protocol {
  id: string;
  title: string;
  short: string;
  subtitle: string;
  dataset: string;
  datasetSlug?: string;
  type: 'accuracy' | 'tradeoff';
  subjects: Fig;
  /** Absent on the tradeoff protocol, whose detection is read with false activations. */
  chance?: Fig;
  observations: string;
  exposure: string;
  yLabel: string;
  xLabel: string;
  limitation: string;
  steps: string[];
  selection: string;
  seed?: { model: string; values: Fig[]; mean: Fig; scope: string };
  pretrainingOverlap: string;
  protocolId: string;
  version: string;
  backend: string;
  elapsed: Fig;
  auditSha: string;
  /** Recorded on some protocols only. */
  summarySha?: string;
  protocolSha?: string;
  license: string;
  licenseUrl: string;
  attribution: string;
  privacyReview: string;
  /** The dataset's reviewed rights note in the public-data register (mvp.json `datasets[].detail`). */
  registerNote?: string;
  rightsScope: string;
  reviewedAt: string;
  reviewBasis: string[];
  source: string;
  rows: ProtocolRow[];
  /** Matrix methods with no result under this protocol, in matrix order: a method that does not apply is told apart from one not run. */
  blank: { notApplicable: { name: string; methodSlug?: MethodSlug; reason: L }[]; notRun: { name: string; methodSlug?: MethodSlug }[] };
  /** The not-run methods only; kept until the protocol page reads `blank` (p-core-protocol). */
  notRun: { name: string; methodSlug?: MethodSlug }[];
  /** `added` is this protocol's CSV of core-matrix-update-20261106, `json` its payload. */
  files: { results: string; protocol: string; fm: string; added?: string; json: string };
  requested?: { text: string; url: string; basis: string };
  corrections: Correction[];
  /**
   * The v9 foundation-model rows (2026-10-04), from the protocol's own v9 CSV: thirteen
   * matrix rows and the three masking-ablation siblings, never merged into `rows`.
   */
  fm: { matrix: FmRow[]; ablation: FmRow[] };
  /** LaBraM's and CBraMod's sourced exposure statement on this protocol's dataset (owner decision 2026-10-04). */
  coreExposure: { model: 'LaBraM' | 'CBraMod'; statement: string; urls: string[] }[];
  /** When the exposure was checked. */
  exposureChecked: string;
}

const fig = (raw: number, fmt: Fmt, src: string): Fig => ({ raw, fmt, src });

/** Every method in the matrix, in the order the matrix first meets it, with its page. */
const matrixMethods = matrixMethodOrder.map(m => ({ name: m.name, methodSlug: methodSlugOf(m.id) }));

function build(t: Track): Protocol {
  const results = `${t.id}-results.csv`, protocol = `${t.id}-protocol.json`;
  const tradeoff = t.type === 'tradeoff';
  const chance = (t as { chanceLevel?: number | null }).chanceLevel ?? null;
  const ss = (t as { seedSensitivity?: { model: string; balancedAccuracyPercent: number[]; meanPercent: number; scope: string } }).seedSensitivity;
  const rank = (): ProtocolRow['seedRank'] => {
    if (!ss) return null;
    const v = ss.balancedAccuracyPercent, hi = Math.max(...v), lo = Math.min(...v);
    return v[0] >= hi ? 'highest' : v[0] <= lo ? 'lowest' : 'middle';
  };
  const rows: ProtocolRow[] = t.rows.map(r => {
    const results = r.src;
    const iv = (r as { interval?: number[] | null }).interval ?? null;
    const flag: ProtocolRow['chanceFlag'] = chance === null || tradeoff ? null
      : r.y <= chance ? 'at-or-below' : iv && iv[0] <= chance ? 'interval-reaches' : null;
    return {
      id: r.id, name: r.name, family: r.family, methodSlug: methodSlugOf(r.id), mode: r.mode,
      channels: fig(r.channels, 'count', results), people: fig(r.subjects, 'count', results),
      primary: fig(r.y, 'pct1raw', results),
      interval: iv ? [fig(iv[0], 'pct1raw', results), fig(iv[1], 'pct1raw', results)] : undefined,
      secondary: fig(r.x, tradeoff ? 'pct1raw' : 'num3', results),
      seconds: r.seconds != null ? fig(r.seconds, 's1', results) : undefined,
      abstain: tradeoff && r.abstain != null ? fig(r.abstain, 'count', results) : undefined,
      // An added row's detail lines are worded by the page from its figures; an accuracy row reads as the released ones do.
      primaryDetail: r.yDetail, secondaryDetail: r.added && tradeoff ? '' : r.added ? 'Mean across held-out participants' : r.xDetail,
      chanceFlag: flag, seedRank: ss && ss.model === r.name ? rank() : null,
      note: r.note, modelRights: r.modelRights,
      added: r.added ? { release: r.added.release, experiment: r.added.experiment, recipe: r.added.recipe, role: r.added.role,
                         backend: r.added.backend, label: r.added.label, note: r.added.note, idle: r.added.idle } : undefined,
    };
  });
  const names = new Set(t.rows.map(r => r.name));
  const blank: Protocol['blank'] = { notApplicable: [], notRun: [] };
  for (const m of matrixMethods) {
    if (names.has(m.name)) continue;
    const c = cellStatus(t.id, m.name);
    if (c.status === 'not_applicable') blank.notApplicable.push({ ...m, reason: c.reason! });
    else if (c.status === 'not_run') blank.notRun.push(m);
    else throw new Error(`protocols: ${t.id}/${m.name} is ${c.status} but has no row`);
  }
  const datasetSlug = datasetSlugOf(t.dataset);
  return {
    id: t.id, title: t.title, short: t.short, subtitle: t.subtitle, dataset: t.dataset, datasetSlug,
    type: tradeoff ? 'tradeoff' : 'accuracy',
    subjects: fig(t.subjects, 'count', protocol),
    chance: chance === null ? undefined : fig(chance, 'pct1raw', protocol),
    observations: t.observations, exposure: t.exposure, yLabel: t.yLabel, xLabel: t.xLabel,
    limitation: t.limitation, steps: t.protocol, selection: t.selection,
    seed: ss ? { model: ss.model, values: ss.balancedAccuracyPercent.map(v => fig(v, 'pct2raw', protocol)),
                 mean: fig(ss.meanPercent, 'pct2raw', protocol), scope: ss.scope } : undefined,
    pretrainingOverlap: t.pretrainingOverlap, protocolId: t.protocolId, version: t.version, backend: t.backend,
    elapsed: fig(t.elapsed, 's1', protocol),
    auditSha: t.auditSha,
    summarySha: (t as { summarySha?: string }).summarySha || undefined,
    protocolSha: (t as { protocolSha?: string }).protocolSha || undefined,
    license: t.license, licenseUrl: t.licenseUrl, attribution: t.attribution, privacyReview: t.privacyReview,
    registerNote: data.datasets.find(d => d.name === t.dataset)?.detail,
    rightsScope: t.rightsScope, reviewedAt: t.reviewedAt, reviewBasis: t.reviewBasis, source: t.source,
    rows, blank, notRun: blank.notRun,
    files: { results, protocol, fm: fmFileOf(t.id), added: t.rows.some(r => r.added) ? coreCsvOf(t.id) : undefined, json: CORE_MATRIX_JSON },
    requested: datasetSlug ? requestedCitations[datasetSlug] : undefined,
    fm: { matrix: fmRowsByProtocol[t.id].filter(r => r.model.panel === 'matrix'),
          ablation: fmRowsByProtocol[t.id].filter(r => r.model.panel !== 'matrix') },
    coreExposure: (['labram', 'cbramod'] as const).map(k => {
      const cell = exposureOf(k, t.id);
      return { model: k === 'labram' ? 'LaBraM' as const : 'CBraMod' as const, statement: cell.statement, urls: cell.urls };
    }),
    exposureChecked: coreExposure('labram').checkedOn,
    // A correction that amends this protocol's own downloads (releases.ts).
    corrections: corrections.filter(c => c.files.includes(results) || c.files.includes(protocol)),
  };
}

/**
 * A dataset release version as a reader should see it. Two tracks carry a JSON
 * fragment in the released text ('… v3 · {"mirror": "d429…", "upstream": "…"}');
 * printed raw it showed braces and quotes. Each fragment becomes its fields,
 * "mirror d429… · upstream …"; text without one is returned unchanged.
 */
export function versionText(version: string): string {
  return version.replace(/\{[^{}]*\}/g, fragment => {
    try {
      const fields = JSON.parse(fragment) as Record<string, unknown>;
      return Object.entries(fields).map(([k, v]) => `${k} ${String(v)}`).join(' · ');
    } catch {
      return fragment;
    }
  });
}

export const protocols: Protocol[] = matrixTracks.map(build);
export const protocolById = Object.fromEntries(protocols.map(p => [p.id, p])) as Record<string, Protocol>;

export const protocolPaths = ['/protocols/', ...protocols.map(p => `/protocols/${p.id}/`)];

/**
 * First published in this site update. The figures are the 2026-09-20 core
 * release; the pages, and the links to them from the dataset and method pages
 * and the matrix, are new. Sitemap `lastmod` only.
 */
export const protocolPagesDate = '2026-10-02';

/** The protocol's name as a link label: "Core-matrix protocol: SSVEP · 8 channels". */
export function protocolLinkLabel(path: string, locale: Locale): string | null {
  const id = path.match(/^\/protocols\/([^/#]+)\//)?.[1];
  const p = id ? protocolById[id] : undefined;
  if (!p) return null;
  return locale === 'zh' ? `核心矩阵协议：${trackTitle(p.title, locale)}` : `Core-matrix protocol: ${p.title}`;
}
