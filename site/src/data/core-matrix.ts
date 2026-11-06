/**
 * The single reader of core-matrix-20261106.json: the rows run under the core matrix's exact protocols (FBCCA on
 * both BETA protocols; TS+LR, MDM, xDAWN+LDA and XDAWNCov+TS+LR on their core protocols and idle; ShallowFBCSPNet,
 * Deep4Net and CSP+LDA in the blank cells), the paired differences their reviews approved, and the state of every
 * cell of the matrix (released, in this file, not applicable, not run).
 *
 * It builds the merged matrix (mvp.json's rows, bytes and order unchanged, then this file's rows) and guards it:
 * every guard throws, so a payload that disagrees with itself, with mvp.json or with its Chinese text stops the
 * build. Every figure it hands out is a `Fig`, a leaf of a served file (this file's JSON or its per-protocol CSV),
 * formatted by entities.ts formatFig; this module formats nothing itself. It imports types only from entities.ts,
 * so entities.ts can import it back without a cycle.
 *
 * What the payload does not say is not said here: rows carry no scoring time (D61), the idle rows carry the cohort
 * size of four as a protocol fact and an empty abstain count (D58), and a count of people meeting a criterion is
 * never derived (D45).
 */
import mvp from './mvp.json';
import cm from './core-matrix-20261106.json';
import { coreZhTable, coreZhWords } from './core-matrix-zh';
import type { Fig, Fmt, L } from './entities';

export const CORE_MATRIX_JSON = 'core-matrix-20261106.json';
export const coreCsvOf = (track: string) => `core-matrix-20261106-${track}.csv`;
export const coreMatrixRelease = { id: cm.release_id, date: '2026-11-06' };

// ---------------------------------------------------------------------------------------------------------------
// Loose payload types: the JSON is read, never reshaped on disk.

interface PInterval { level: number; adjustment: string; label: string; bounds: [number, number]; reading: Reading; governs: boolean }
type Reading = 'higher' | 'lower' | 'unresolved';
interface PContrast {
  id: string; experiment: string; protocol: string; role: string; group: string; table: string | null; anchor?: string;
  left: { method: string; name: string; label?: string; arm?: string; file: string };
  right: { method: string; name: string; label?: string; file: string };
  participants: number; mean_pp: number; interval_method: string; intervals: PInterval[]; reading: Reading; reading_level: number;
  comparator_label?: string; descriptive?: boolean; print_right_value?: boolean; within_two_points?: boolean;
  pages: string[]; pair_with: string[];
}
interface PCaveat { id: string; text: string; where: string; table?: string; pages: string[]; links?: string[]; unless_present?: string }
interface PRow {
  method: string; name: string; label: string; experiment: string; recipe: string; role: string | null; family: string; mode: string;
  channels: number; subjects: number; balanced_accuracy_pct: number | null; interval_95_pct: [number, number] | null;
  interval_method: string | null; macro_f1: number | null; parameters: number | null; backend: string; note: string | null;
  model_rights: string; csv: string; seconds: null; abstain: null;
  idle?: { commands_detected: number; command_trials: number; idle_false_activations: number; idle_trials: number;
           correct_command_pct: number; idle_false_activation_pct: number; scripted_idle_exposure_s: number };
}
interface PTrack { id: string; chance_pct: number | null; subjects: number; csv: string; rows: PRow[] }
interface PCell { track: string; method: string; method_id: string; status: 'released' | 'in_this_file' | 'not_applicable' | 'not_run'; reason?: string }
const P = cm as unknown as {
  release_id: string; title: string; decisions: Record<string, string>;
  comparator_labels: { one_seed_eegnet: string; csp_lda_idle: string };
  methods: { id: string; name: string; page: string; family: string; mode: string; implementation: string; code_licence: string | null;
             code_credit?: string; reference_pipeline?: string; references: { text: string; doi: string | null }[]; recipe_codes: string[] }[];
  rights: { datasets: string; scope: string; software: string[]; weights: string };
  experiments: any[]; tracks: PTrack[];
  matrix: { methods: { id: string; name: string }[]; counts: Record<string, number>; reasons: Record<string, { en: string }>; cells: PCell[] };
  contrasts: PContrast[]; sensitivity: any[]; idle_count_differences: any[]; not_published: string[];
  release_record: { date: string; decided: string; decision: string; rights: string; credits: string[] };
};

// ---------------------------------------------------------------------------------------------------------------
// Chinese, keyed by the exact English; a missing key or a different digit stops the build.

const digits = (s: string) => (s.match(/\d+(?:[.,]\d+)*/g) ?? []).sort().join('|');
const seen = new Set<string>();
/** An English payload string with its Chinese; throws when the Chinese is missing or prints other figures. */
function lz(en: string): L {
  const zh = coreZhTable[en];
  if (zh === undefined) throw new Error(`core-matrix-zh.ts has no Chinese for: ${en.slice(0, 90)}`);
  if (!seen.has(en)) {
    if (digits(en) !== digits(zh)) throw new Error(`core-matrix-zh.ts prints other figures than its English: ${en.slice(0, 90)}`);
    seen.add(en);
  }
  return { en, zh };
}
const lzOpt = (en: string | null | undefined) => (en == null ? undefined : lz(en));

const fig = (raw: number, fmt: string): Fig => ({ raw, fmt: fmt as Fmt, src: CORE_MATRIX_JSON });
const csvFig = (raw: number, fmt: string, track: string): Fig => ({ raw, fmt: fmt as Fmt, src: coreCsvOf(track) });

// ---------------------------------------------------------------------------------------------------------------
// Guards that read the payload alone.

// Spelled in parts, so this source carries none of the tokens it refuses.
const PRIVATE = new RegExp(['/Us' + 'ers', '/ho' + 'me/', '/Vol' + 'umes', '/m' + 'nt/', '/ro' + 'ot/', '/priv' + 'ate/', '\\btr' + 'x', 'Ga' + 'l4', 'BCI_' + 'Arena', '\\btw' + 'u\\b', 'work' + 'station'].join('|'), 'i');
(function guardStrings() {
  const walk = (o: unknown, path: string) => {
    if (typeof o === 'string') { if (PRIVATE.test(o)) throw new Error(`core-matrix: a private string at ${path}`); }
    else if (Array.isArray(o)) o.forEach((v, i) => walk(v, `${path}[${i}]`));
    else if (o && typeof o === 'object') for (const [k, v] of Object.entries(o)) walk(v, `${path}.${k}`);
  };
  walk(cm, '$');
})();
if (cm.release_id !== 'core-matrix-update-20261106') throw new Error(`core-matrix: unexpected release id ${cm.release_id}`);
for (const e of ['e1', 'e2', 'e5']) if (!P.experiments.some(x => x.id === e)) throw new Error(`core-matrix: experiment ${e} is absent`);
for (const t of P.tracks) if (t.csv !== coreCsvOf(t.id)) throw new Error(`core-matrix: ${t.id} names ${t.csv}`);

export const coreMatrixFiles = [CORE_MATRIX_JSON, ...P.tracks.filter(t => t.rows.length).map(t => coreCsvOf(t.id))];

// ---------------------------------------------------------------------------------------------------------------
// Reasons, labels, readings.

const REASONS = Object.fromEntries(Object.entries(P.matrix.reasons).map(([k, v]) => [k, lz(v.en)])) as Record<string, L>;
export const coreReasons = REASONS;
export const coreComparatorLabels = {
  oneSeedEegnet: lz(P.comparator_labels.one_seed_eegnet),
  cspLdaIdle: lz(P.comparator_labels.csp_lda_idle),
};
const READING_WORD: Record<Reading, L> = {
  higher: { en: 'higher', zh: coreZhWords.reading.higher },
  lower: { en: 'lower', zh: coreZhWords.reading.lower },
  unresolved: { en: 'unresolved', zh: coreZhWords.reading.unresolved },
};
const READING_ZERO: Record<Reading, L> = {
  higher: { en: 'above zero', zh: coreZhWords.readingZero.higher },
  lower: { en: 'below zero', zh: coreZhWords.readingZero.lower },
  unresolved: { en: 'includes zero', zh: coreZhWords.readingZero.unresolved },
};
const WITHIN_TWO: L = { en: 'within two points of zero, sign unresolved', zh: '在零上下两个百分点以内，符号未定' };
export const coreWords = coreZhWords;

// ---------------------------------------------------------------------------------------------------------------
// The merged matrix.

export interface AddedIdle {
  commandsDetected: Fig; commandTrials: Fig; idleFalseActivations: Fig; idleTrials: Fig;
}
export interface AddedMeta {
  release: string; experiment: string; recipe: L; role: L | null; backend: string; csv: string;
  label: L; note: L | null; noteEn: string; mode: L; modelRights: L; idle?: AddedIdle;
}
export interface MatrixRow {
  id: string; name: string; family: string; parameters: number | null; channels: number; mode: string;
  x: number; y: number; xDetail: string; yDetail: string; interval: number[] | null; abstain: number | null;
  seconds: number | null; subjects: number; note: string; modelRights: string;
  /** The results CSV this row is a leaf of. */
  src: string;
  added?: AddedMeta;
}
type MvpTrack = typeof mvp.tracks[number];
export type MatrixTrack = Omit<MvpTrack, 'rows'> & { rows: MatrixRow[] };

function addedRow(t: PTrack, r: PRow): MatrixRow {
  const idle = r.idle;
  const csv = coreCsvOf(t.id);
  return {
    id: r.method, name: r.name, family: r.family, parameters: r.parameters, channels: r.channels, mode: r.mode,
    // An idle row's two axes are command detection and idle false activation; an accuracy row's are balanced accuracy and macro F1.
    y: (idle ? idle.correct_command_pct : r.balanced_accuracy_pct) as number,
    x: (idle ? idle.idle_false_activation_pct : r.macro_f1) as number,
    // The page words the detail lines from the figures (counts and interval) in its own language.
    xDetail: '', yDetail: '',
    interval: r.interval_95_pct, abstain: null, seconds: null, subjects: r.subjects, note: r.note ?? '', modelRights: r.model_rights,
    src: csv,
    added: {
      release: cm.release_id, experiment: r.experiment, recipe: lz(r.recipe), role: lzOpt(r.role), backend: r.backend, csv,
      label: lz(r.label), note: lzOpt(r.note), noteEn: r.note ?? '', mode: lz(r.mode), modelRights: lz(r.model_rights),
      idle: idle ? {
        commandsDetected: csvFig(idle.commands_detected, 'count', t.id), commandTrials: csvFig(idle.command_trials, 'count', t.id),
        idleFalseActivations: csvFig(idle.idle_false_activations, 'count', t.id), idleTrials: csvFig(idle.idle_trials, 'count', t.id),
      } : undefined,
    },
  };
}

/** mvp.json tracks with this file's rows appended; released rows keep their order and bytes. */
export const matrixTracks: MatrixTrack[] = mvp.tracks.map(t => {
  const added = P.tracks.find(x => x.id === t.id);
  if (!added) throw new Error(`core-matrix: no track ${t.id} in the payload`);
  const names = new Set(t.rows.map(r => r.name));
  for (const r of added.rows) if (names.has(r.name)) throw new Error(`core-matrix: ${t.id}/${r.name} is already in mvp.json`);
  if (added.subjects !== t.subjects) throw new Error(`core-matrix: ${t.id} has ${added.subjects} people here and ${t.subjects} in mvp.json`);
  const chance = (t as { chanceLevel?: number | null }).chanceLevel ?? null;
  if (added.chance_pct !== chance) throw new Error(`core-matrix: ${t.id} chance differs from mvp.json`);
  const rows: MatrixRow[] = [
    ...t.rows.map(r => ({ ...r, src: `${t.id}-results.csv` }) as unknown as MatrixRow),
    ...added.rows.map(r => addedRow(added, r)),
  ];
  return { ...t, rows } as MatrixTrack;
});
if (matrixTracks.length !== P.tracks.length) throw new Error('core-matrix: the payload and mvp.json hold different protocols');

/** Every method, in the order the matrix first meets it: the released rows, then this file's. */
export const matrixMethodOrder: { name: string; id: string }[] = (() => {
  const m = new Map<string, string>();
  for (const t of matrixTracks) for (const r of t.rows) if (!r.added && !m.has(r.name)) m.set(r.name, r.id);
  for (const t of matrixTracks) for (const r of t.rows) if (r.added && !m.has(r.name)) m.set(r.name, r.id);
  return [...m].map(([name, id]) => ({ name, id }));
})();
if (JSON.stringify(matrixMethodOrder) !== JSON.stringify(P.matrix.methods.map(m => ({ name: m.name, id: m.id }))))
  throw new Error('core-matrix: the matrix method order differs from the payload');

// Cells.
const cellKey = (track: string, name: string) => `${track}\u0000${name}`;
const CELLS = new Map(P.matrix.cells.map(c => [cellKey(c.track, c.method), c]));
export type CellStatus = { status: 'released' | 'added' | 'not_applicable' | 'not_run'; reason?: L };
export function cellStatus(track: string, methodName: string): CellStatus {
  const c = CELLS.get(cellKey(track, methodName));
  if (!c) throw new Error(`core-matrix: no cell ${track}/${methodName}`);
  if (c.status === 'released') return { status: 'released' };
  if (c.status === 'in_this_file') return { status: 'added' };
  if (c.status === 'not_applicable') {
    const reason = c.reason ? REASONS[c.reason] : undefined;
    if (!reason) throw new Error(`core-matrix: ${track}/${methodName} is not applicable without a reason`);
    return { status: 'not_applicable', reason };
  }
  return { status: 'not_run' };
}

export const matrixCounts = (() => {
  let filled = 0, notApplicable = 0, notRun = 0, released = 0, added = 0;
  for (const t of matrixTracks) {
    const present = new Map(t.rows.map(r => [r.name, r]));
    for (const m of matrixMethodOrder) {
      const s = cellStatus(t.id, m.name).status, row = present.get(m.name);
      if ((s === 'released' || s === 'added') !== !!row) throw new Error(`core-matrix: ${t.id}/${m.name} is ${s} but ${row ? 'has' : 'has no'} a row`);
      if (row && (s === 'added') !== !!row.added) throw new Error(`core-matrix: ${t.id}/${m.name} is ${s} but its source differs`);
      if (s === 'released') released++; else if (s === 'added') added++; else if (s === 'not_applicable') notApplicable++; else notRun++;
    }
  }
  filled = released + added;
  const out = {
    protocols: matrixTracks.length,
    datasets: new Set(matrixTracks.map(t => t.dataset)).size,
    comparisons: filled,
    methods: matrixMethodOrder.length,
    notApplicable, notRun,
  };
  const c = P.matrix.counts;
  const same = c.cells === matrixTracks.length * matrixMethodOrder.length && c.filled === filled && c.released === released
    && c.in_this_file === added && c.not_applicable === notApplicable && c.not_run === notRun && c.methods === out.methods && c.protocols === out.protocols;
  if (!same) throw new Error(`core-matrix: the cells add up to ${JSON.stringify(out)}, the payload says ${JSON.stringify(c)}`);
  // D64: temporal ridge, xDAWN+LDA and XDAWNCov+TS+LR are not run on the two BETA protocols.
  for (const t of ['beta-8ch', 'beta-4ch'])
    for (const m of ['Temporal ridge', 'xDAWN+LDA', 'XDAWNCov+TS+LR'])
      if (cellStatus(t, m).status !== 'not_run') throw new Error(`core-matrix: ${t}/${m} must be not run (D64)`);
  if (out.comparisons !== 69 || notApplicable !== 26 || notRun !== 17) throw new Error('core-matrix: expected 69 filled, 26 not applicable, 17 not run');
  return out;
})();

// ---------------------------------------------------------------------------------------------------------------
// Methods, rights, experiments.

export const coreMethodFamily: Record<string, string> = {
  ...Object.fromEntries(P.methods.map(m => [m.id, m.family])),
  riemannian: 'classical', xdawn: 'classical',
};
export interface CoreMethod {
  id: string; name: string; page: string; family: string; mode: L; implementation: L; codeLicence: string | null;
  codeCredit?: L; referencePipeline?: L; references: { text: string; doi: string | null }[]; recipeCodes: L[];
}
export const coreMethods: CoreMethod[] = P.methods.map(m => ({
  id: m.id, name: m.name, page: m.page, family: m.family, mode: lz(m.mode), implementation: lz(m.implementation),
  codeLicence: m.code_licence, codeCredit: lzOpt(m.code_credit), referencePipeline: lzOpt(m.reference_pipeline),
  references: m.references, recipeCodes: m.recipe_codes.map(lz),
}));
export const coreRights = {
  datasets: lz(P.rights.datasets), scope: lz(P.rights.scope), software: P.rights.software.map(lz), weights: lz(P.rights.weights),
};
export const coreNotPublished: L[] = P.not_published.map(lz);
export const coreReleaseRecord = {
  date: P.release_record.date, decided: P.release_record.decided, decision: lz(P.release_record.decision),
  rights: lz(P.release_record.rights), credits: P.release_record.credits.map(lz),
};
export const coreTitle = lz(P.title);
/** E2's heading names the recipe its rows ran under; on the BETA pages, where CSP+LDA has no row, it names the two networks. */
const E2_TITLE: L = { en: 'ShallowFBCSPNet, Deep4Net and CSP+LDA under the matrix recipe', zh: '按矩阵配方运行的 ShallowFBCSPNet、Deep4Net 与 CSP+LDA' };
const E2_TITLE_BETA: L = { en: 'ShallowFBCSPNet and Deep4Net under the matrix recipe', zh: '按矩阵配方运行的 ShallowFBCSPNet 与 Deep4Net' };
export const experimentTitle = (e: { id: string; title: L }, protocol?: string): L =>
  e.id !== 'e2' ? e.title : /(^|\/)beta-/.test(protocol ?? '') ? E2_TITLE_BETA : E2_TITLE;

export interface CoreCaveat { id: string; experiment: string; text: L; where: string; table?: string; pages: string[]; links?: string[]; unlessPresent?: string }
export interface CoreExperiment {
  id: string; record: string; title: L; methods: string[]; protocols: string[];
  recipe: L | Record<string, L>; protocolLine: L; protocolLineIdle?: L; selection?: L; backendLabels: string[]; software?: L[];
  intervalMethod: L; contrastIntervalMethod: L; adjustment: L; caveats: CoreCaveat[]; errata: { id: string; text: L }[];
}
export const coreExperiments: CoreExperiment[] = P.experiments.map(e => ({
  id: e.id, record: e.record, title: e.id === 'e2' ? E2_TITLE : lz(e.title), methods: e.methods, protocols: e.protocols,
  recipe: typeof e.recipe === 'string' ? lz(e.recipe) : Object.fromEntries(Object.entries(e.recipe as Record<string, string>).map(([k, v]) => [k, lz(v)])),
  protocolLine: lz(e.protocol_line), protocolLineIdle: lzOpt(e.protocol_line_idle), selection: lzOpt(e.selection),
  backendLabels: e.backend_labels, software: e.software?.map(lz),
  intervalMethod: lz(e.interval_method), contrastIntervalMethod: lz(e.contrast_interval_method),
  adjustment: lz(e.reading_rule.adjustment),
  caveats: (e.caveats as PCaveat[]).map(c => ({ id: c.id, experiment: e.id, text: lz(c.text), where: c.where, table: c.table, pages: c.pages,
                                                links: c.links, unlessPresent: c.unless_present })),
  errata: (e.errata ?? []).map((x: { id: string; text: string }) => ({ id: x.id, text: lz(x.text) })),
}));
// Everything the interval labels and the secondary adjustment words print.
for (const e of P.experiments) {
  if (e.reading_rule?.beside_adjustment) lz(e.reading_rule.beside_adjustment);
  if (e.reading_rule?.secondary_adjustment) lz(e.reading_rule.secondary_adjustment);
}
if (coreExperiments.find(e => e.id === 'e1')!.caveats.some(c => c.id === 'c3')) throw new Error('core-matrix: E1 has no c3 (M22)');

/** The caveats an experiment prints on `page`, optionally for one place (`core-rows`, `paired-differences`, `record`, ...). */
export function coreCaveats(page: string, where?: string): CoreCaveat[] {
  return coreExperiments.flatMap(e => e.caveats).filter(c => c.pages.includes(page) && (where === undefined || c.where === where));
}

// ---------------------------------------------------------------------------------------------------------------
// Paired differences.

export interface CoreInterval { label: L; level: number; adjustment: L; lo: Fig; hi: Fig; reading: Reading; governs: boolean }
export interface CoreContrast {
  id: string; experiment: string; protocol: string; role: string; group: string; table: string | null; anchor?: string;
  left: { method: string; name: string; label?: L; arm?: string };
  right: { method: string; name: string; label?: L; file: string };
  /** The people the difference is over. */
  participants: Fig;
  /** Mean paired difference, percentage points. */
  mean: Fig;
  intervals: CoreInterval[];
  reading: Reading; readingWord: L; readingZero: L;
  /** The reading as a protocol page prints it: the two-point line replaces `unresolved` where the payload says so. */
  readingText: L;
  comparatorLabel?: L;
  /** The comparator's own value prints beside the difference (P3/P4 and S19/S21). */
  printRightValue: boolean; withinTwoPoints: boolean; descriptive: boolean;
  pairWith: string[]; pages: string[];
}
const intervalOf = (i: PInterval): CoreInterval => ({
  label: lz(i.label), level: i.level, adjustment: lz(i.adjustment),
  lo: fig(i.bounds[0], 'bnd1'), hi: fig(i.bounds[1], 'bnd1'), reading: i.reading, governs: i.governs,
});
const CONTRASTS: CoreContrast[] = P.contrasts.map(c => {
  if (c.right.method === 'eegnet' && !c.comparator_label) throw new Error(`core-matrix: ${c.id} compares with an EEGNet cell without the comparator label (D57)`);
  if (c.experiment === 'e5' && c.protocol === 'idle') throw new Error(`core-matrix: ${c.id} is an idle contrast; idle differences are counts only (D46)`);
  const lone = !!c.within_two_points;
  return {
    id: c.id, experiment: c.experiment, protocol: c.protocol, role: c.role, group: c.group, table: c.table, anchor: c.anchor,
    left: { method: c.left.method, name: c.left.name, label: lzOpt(c.left.label), arm: c.left.arm },
    right: { method: c.right.method, name: c.right.name, label: lzOpt(c.right.label), file: c.right.file },
    participants: fig(c.participants, 'count'), mean: fig(c.mean_pp, 'ppr1'),
    intervals: c.intervals.map(intervalOf),
    reading: c.reading, readingWord: READING_WORD[c.reading], readingZero: READING_ZERO[c.reading],
    readingText: lone ? WITHIN_TWO : READING_ZERO[c.reading],
    comparatorLabel: lzOpt(c.comparator_label),
    printRightValue: !!c.print_right_value, withinTwoPoints: lone, descriptive: !!c.descriptive,
    pairWith: c.pair_with, pages: c.pages,
  };
});
lz(P.experiments.find(e => e.id === 'e5').contrast_interval_method);
// Every P3/P4 pair has its partner on the same page.
for (const c of CONTRASTS) for (const w of c.pairWith) for (const page of c.pages) {
  const other = CONTRASTS.find(x => x.id === w);
  if (!other || !other.pages.includes(page)) throw new Error(`core-matrix: ${c.id} pairs with ${w}, which is not on ${page}`);
}

/** The paired differences printed on `page`, in the payload's order. */
export const coreContrasts = (page: string): CoreContrast[] => CONTRASTS.filter(c => c.pages.includes(page));

export interface CoreContrastTable {
  /** The payload's `table` (protocol pages) or `group` (method pages): the anchor of the table. */
  key: string;
  contrasts: CoreContrast[];
  /** The comparator label, once per table (D57); absent when no contrast in it is against an EEGNet cell. */
  comparatorLabel?: L;
  /** Caveats printed beside this table. */
  caveats: CoreCaveat[];
}
/**
 * `coreContrasts(page)` grouped for printing. A protocol page groups by the payload's `table`, so E1 gives two tables
 * on each BETA page, `vs-cca` (C1, C3; no label) and `vs-eegnet` (C2, C4; the D57 label); a method page groups by `group`,
 * which carries the anchors of core §5.8 (`#vs-spectral-ridge`, `#vs-csp`, `#vs-temporal-ridge`, `#vs-frozen`, `#arms`, ...),
 * and S1-S8 sit under `vs-eegnet`.
 */
export function coreContrastTables(page: string): CoreContrastTable[] {
  const method = page.startsWith('/methods/');
  const map = new Map<string, CoreContrast[]>();
  for (const c of coreContrasts(page)) {
    const key = (method ? c.group : c.table) ?? c.group;
    (map.get(key) ?? map.set(key, []).get(key)!).push(c);
  }
  const caveats = coreCaveats(page, 'paired-differences');
  return [...map].map(([key, contrasts]) => {
    const labels = [...new Set(contrasts.map(c => c.comparatorLabel?.en).filter(Boolean))];
    if (labels.length > 1) throw new Error(`core-matrix: ${page} table ${key} mixes comparator labels`);
    const comparatorLabel = contrasts.find(c => c.comparatorLabel)?.comparatorLabel;
    return { key, contrasts, comparatorLabel, caveats: caveats.filter(c => c.table === undefined || c.table === key) };
  });
}

// Sensitivity lines.
export interface SensLine {
  experiment: string; protocol: string; method: string; name: string; arm: string; label: L; participants: Fig;
  balancedAccuracy: Fig; interval: [Fig, Fig]; macroF1: Fig; intervalMethod: L;
}
const SENS: (SensLine & { pages: string[] })[] = P.sensitivity.map((s: any) => ({
  experiment: s.experiment, protocol: s.protocol, method: s.method, name: s.name, arm: s.arm, label: lz(s.label),
  participants: fig(s.subjects, 'count'), balancedAccuracy: fig(s.balanced_accuracy_pct, 'pct1raw'),
  interval: [fig(s.interval_95_pct[0], 'pct1raw'), fig(s.interval_95_pct[1], 'pct1raw')], macroF1: fig(s.macro_f1, 'num3'),
  intervalMethod: lz(s.interval_method), pages: s.pages,
}));
export const coreSensitivity = (slug: string): SensLine[] => SENS.filter(s => s.pages.includes(`/methods/${slug}/`));

// Idle count differences.
export interface IdleDifference {
  method: string; name: string; versus: string; falseTriggerTrials: Fig; detectedTrials: Fig; unit: L; comparatorLabel: L; pages: string[];
}
/** Differences in summed test trials on the idle protocol, as counts; no interval is printed (D46, D58). */
export const coreIdleDifferences = (): IdleDifference[] => P.idle_count_differences.map((x: any) => ({
  method: x.method, name: x.name, versus: x.versus.name,
  falseTriggerTrials: fig(x.idle_false_trigger_trials_difference, 'int0'), detectedTrials: fig(x.mi_detected_trials_difference, 'int0'),
  unit: lz(x.unit), comparatorLabel: lz(x.comparator_label), pages: x.pages,
}));
coreIdleDifferences();
