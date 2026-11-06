/**
 * The log band-power ridge (5 bands, visible channels): BCI Report's own comparator beside the Spectral ridge row on
 * seven core protocols (release logpower-ridge-update-20261106, owner decisions D38, D41 and D51). It is no row of the core
 * matrix, the home matrix, any leaderboard or the register: one section on each protocol page (#logpower-ridge, after the
 * core sections and before the further encoders), one section on /methods/ (#log-band-power-ridge) and one figure-free
 * pointer on does-pretraining-help.
 *
 * Every figure is a leaf of logpower-ridge-update.json, of the protocol's results CSV (the Spectral ridge row, repeated)
 * or of its protocol JSON (the chance level), printed through formatFig. The comparison rows' own levels never print here:
 * each difference names its row and links it on the page (plan M41), so no section of this module cites
 * foundation-models-update.json. With the NSP component study served, a figure-free line on mi-rest and arithmetic-rest
 * says the same comparator is the third block's of that panel; the build holds the two values equal to 1e-9 (plan M13).
 */
import X from './logpower-ridge-update.json';
import mvp from './mvp.json';
import fmJson from './foundation-models-update.json';
import type { Fig } from './entities';
import type { Locale } from './i18n';
import { LOGPOWER_ANCHOR, LOGPOWER_METHODS_ANCHOR, NSP_BLOCKS, NSP_PANEL_NAME, nspReleased, nspStageAComparator } from './release-switches';
import { logpowerZh } from './logpower-ridge-zh';

export { LOGPOWER_ANCHOR, LOGPOWER_METHODS_ANCHOR, logpowerZh };
export const LOGPOWER_JSON = 'logpower-ridge-update.json';
export const logpowerRelease: { id: string; date: string } = { id: X.release_id, date: X.release_record.date };
/** The label of owner decision D41, as the export carries it. */
export const LOGPOWER_LABEL = 'log band-power ridge (5 bands, visible channels)';

const need = (ok: unknown, what: string) => { if (!ok) throw new Error(`logpower-ridge.ts: ${what}`); };
const fig = (raw: number, fmt: Fig['fmt'], src: string): Fig => ({ raw, fmt, src });
const F = LOGPOWER_JSON;

// --- The export --------------------------------------------------------------------------------------------------------
need(X.schema_version === 'bci-report-logpower-ridge-update-v1' && X.release_id === 'logpower-ridge-update-20261106', 'the served file is not the log band-power ridge release');
need(X.label === LOGPOWER_LABEL, 'the label is the exact D41 string');
const P = X.placement;
need(P.core_matrix_row === false && P.register_row === false && P.home_matrix === false && P.leaderboard === false
  && P.new_model_count === 0 && P.new_dataset_count === 0, 'beside the matrix: no matrix, home, leaderboard or register row, no new model or dataset');
need(P.anchor === LOGPOWER_ANCHOR && P.methods_entry === `/methods/#${LOGPOWER_METHODS_ANCHOR}` && P.pointer_carries_figures === false
  && P.pointer_from.join() === '/topics/does-pretraining-help/', 'the anchors and the one figure-free pointer');
need(!/nsp|stage a|iclr|openreview|zuna|eeg-fm-masking/i.test(JSON.stringify(X)), 'the export names nothing of the NSP study');
need(X.rights.third_party_weights_run === false, 'no third-party weights were run');

const tracks = new Map(mvp.tracks.map(t => [t.id, t]));
type Contrast = { id: string; against: string; difference_pp: number; interval_pp: number[]; reading: string };
const readingOf = (lo: number, hi: number) => lo > 0 ? 'above' : hi < 0 ? 'below' : 'not separated';
const flagOf = (y: number, lo: number, chance: number): 'at-or-below' | 'interval-reaches' | null =>
  y <= chance ? 'at-or-below' : lo <= chance ? 'interval-reaches' : null;
const READING_KEY: Record<string, 'above' | 'below' | 'notSeparated'> = { above: 'above', below: 'below', 'not separated': 'notSeparated' };

export interface LogpowerContrast { difference: Fig; lo: Fig; hi: Fig; reading: 'above' | 'below' | 'notSeparated' }
export interface LogpowerCell {
  id: string;
  people: Fig; channels: Fig; primary: Fig; interval: [Fig, Fig]; macroF1: Fig;
  chanceFlag: 'at-or-below' | 'interval-reaches' | null;
  negativeControl: boolean;
  /** The protocol's chance level, from its protocol JSON. */
  chance: Fig;
  /** The Spectral ridge row, repeated from the protocol's results CSV at two decimals. */
  ref: { name: string; mode: string; primary: Fig; interval: [Fig, Fig]; macroF1: Fig; channels: Fig; people: Fig; chanceFlag: 'at-or-below' | 'interval-reaches' | null };
  p1: LogpowerContrast;
  /** The frozen-encoder (or, on p300-target, core) row: named and linked on the page, never printed as a level. */
  s1: LogpowerContrast & { compName: string; compHref: '#foundation-v9' | '#results'; candidates?: Fig; selection: 'highest-of-specified' | 'chosen-on-same-folds' };
  /** Caveat ids in the export's order; 'reproduction' last while the NSP study is served. */
  caveats: string[];
}

const V9 = (fmJson as any).results['foundation-models-v9'];
const contrastOf = (c: Contrast): LogpowerContrast => {
  const [lo, hi] = c.interval_pp;
  need(c.reading === readingOf(lo, hi) && lo <= c.difference_pp && c.difference_pp <= hi, `${c.id}: the reading follows its interval`);
  return { difference: fig(c.difference_pp, 'ppr2', F), lo: fig(lo, 'sgr2', F), hi: fig(hi, 'sgr2', F), reading: READING_KEY[c.reading] };
};
/** The two protocols the NSP study's third block shares with this comparator. */
export const LOGPOWER_REPRODUCED = ['mi-rest', 'arithmetic-rest'] as const;

export const logpowerProtocols: string[] = X.protocols.map(p => p.id);
need(logpowerProtocols.join() === 'mi-rest,beta-8ch,beta-4ch,arithmetic-rest,p300-target,semantic-target,sleep-scalp'
  && P.pages.join() === logpowerProtocols.map(id => `/protocols/${id}/`).join(), 'seven protocols, every core protocol but idle, each with its page');

export const logpowerCells: Record<string, LogpowerCell> = Object.fromEntries(X.protocols.map(p => {
  const t = tracks.get(p.id);
  need(t && t.type === 'accuracy' && t.chanceLevel != null, `${p.id}: a core accuracy protocol with a chance level`);
  const results = `${p.id}-results.csv`, protocol = `${p.id}-protocol.json`;
  const r = t!.rows.find(x => x.id === 'spectral-ridge');
  need(r && r.interval, `${p.id}: the Spectral ridge row`);
  const sr = p.spectral_ridge;
  need(sr.row === 'spectral-ridge' && sr.file === results && sr.recomputed_equal === true && sr.balanced_accuracy_percent === r!.y, `${p.id}: the Spectral ridge row equals mvp.json`);
  need(p.people === r!.subjects && p.channels === r!.channels && p.chance_level * 100 === t!.chanceLevel, `${p.id}: the same people, channels and chance level as the Spectral ridge row`);
  const chance = t!.chanceLevel as number;
  const cmp = p.comparator, pc = cmp.percent;
  need(pc.chance_level === chance && cmp.validity_gate === 'pass', `${p.id}: the comparator's chance level and validity gate`);
  const flag = flagOf(pc.balanced_accuracy, pc.interval_95[0], chance);
  need(flag === cmp.chance_flag, `${p.id}: the comparator's chance flag follows the core rule`);
  const [p1, s1] = p.contrasts as Contrast[];
  need(p.contrasts.length === 2 && p1.id === 'P1' && p1.against === 'spectral_ridge' && s1.id === 'S1' && s1.against === 'comparison_row', `${p.id}: P1 then S1`);
  const row = p.comparison_row as { model_id: string; name: string; file: string; balanced_accuracy: number; selection: string; candidates?: number };
  const beta = p.id.startsWith('beta-');
  need(beta === (row.selection === 'chosen-on-same-folds') && beta === (row.candidates === undefined) && beta === p.negative_control,
    `${p.id}: the BETA rows are chosen on the same folds, with no candidate count, as a negative control`);
  need(beta || row.selection === 'highest-of-specified', `${p.id}: the selection rule`);
  // The comparison row is the served leaf the page links: a further-encoder cell (G4), or p300's core CBraMod row.
  let compHref: '#foundation-v9' | '#results';
  if (row.file === 'foundation-models-update.json') {
    const cell = V9.frozen_probe.find((x: any) => x.model === row.model_id && x.protocol === p.id);
    need(cell && cell.status === 'complete' && cell.balanced_accuracy === row.balanced_accuracy, `${p.id}: ${row.name} equals its served frozen-encoder cell`);
    compHref = '#foundation-v9';
  } else {
    const core = t!.rows.find(x => x.name === row.name);
    need(row.file === results && core && core.y / 100 === row.balanced_accuracy, `${p.id}: ${row.name} equals its core row`);
    compHref = '#results';
  }
  const iv = r!.interval as number[];
  const cell: LogpowerCell = {
    id: p.id,
    people: fig(p.people, 'count', F), channels: fig(p.channels, 'count', F),
    primary: fig(pc.balanced_accuracy, 'pct2raw', F),
    interval: [fig(pc.interval_95[0], 'pct2raw', F), fig(pc.interval_95[1], 'pct2raw', F)],
    macroF1: fig(cmp.macro_f1, 'num3', F),
    chanceFlag: flag, negativeControl: p.negative_control,
    chance: fig(chance, 'pct1raw', protocol),
    ref: {
      name: r!.name, mode: r!.mode,
      primary: fig(r!.y, 'pct2raw', results), interval: [fig(iv[0], 'pct2raw', results), fig(iv[1], 'pct2raw', results)],
      macroF1: fig(r!.x, 'num3', results), channels: fig(r!.channels, 'count', results), people: fig(r!.subjects, 'count', results),
      chanceFlag: flagOf(r!.y, iv[0], chance),
    },
    p1: contrastOf(p1),
    s1: { ...contrastOf(s1), compName: row.name, compHref, candidates: beta ? undefined : fig(row.candidates!, 'count', F),
          selection: row.selection as 'highest-of-specified' | 'chosen-on-same-folds' },
    caveats: [...p.caveats, ...(nspReleased && (LOGPOWER_REPRODUCED as readonly string[]).includes(p.id) ? ['reproduction'] : [])],
  };
  return [p.id, cell];
}));

// --- Caveats -------------------------------------------------------------------------------------------------------------
type Caveat = { id: string; text: string; where: string[] };
export const logpowerCaveats: Record<string, string> = Object.fromEntries((X.caveats as Caveat[]).map(c => [c.id, c.text]));
for (const c of X.caveats as Caveat[]) {
  const on = c.where.map(w => w.match(/^\/protocols\/([a-z0-9-]+)\/#logpower-ridge$/)?.[1]);
  if (on.every(Boolean)) need(logpowerProtocols.every(id => logpowerCells[id].caveats.includes(c.id) === on.includes(id)), `the caveat ${c.id} prints exactly where the export places it`);
  else need(c.where.join() === `/methods/#${LOGPOWER_METHODS_ANCHOR}`, `the caveat ${c.id} belongs to the methods section`);
}

// --- The NSP component study's third block (D36 switch, plan M13) ---------------------------------------------------------
if (nspReleased) {
  for (const id of LOGPOWER_REPRODUCED) {
    const a = nspStageAComparator![id], b = X.protocols.find(p => p.id === id)!.comparator.balanced_accuracy;
    need(Math.abs(a - b) < 1e-9, `${id}: the NSP study's band-power comparator equals this one (${a} against ${b})`);
  }
}
/** The figure-free line on mi-rest and arithmetic-rest, and where it lands. */
export const logpowerReproduction = {
  en: `On these windows and folds this is the same comparator as the third block of ${NSP_PANEL_NAME.en} on the pilot studies page →`,
  path: `/topics/pilot-studies/#${NSP_BLOCKS.a}`,
};
need(logpowerZh[logpowerReproduction.en]?.includes(NSP_PANEL_NAME.zh), 'the reproduction line names the NSP panel in Chinese as the panel does');

// --- The methods section (/methods/#log-band-power-ridge) ----------------------------------------------------------------
const D = X.differences_from_spectral_ridge, ML = X.methods_lines;
need(D.core_protocols.length === 9 && D.core_protocols.every(r => r.aspect && r.spectral_ridge && r.comparator), 'nine aspects in which the two rows differ');
need(ML.d1.protocol === 'beta-4ch' && ML.d1.interval_pp.length === 2 && ML.d1.text_before.endsWith(' was') && ML.d1.text_after === ', a small difference.', 'D1: the one protocol whose interval excluded zero');
export const logpowerMethods = {
  definition: X.definition,
  rows: D.core_protocols.map(r => [r.aspect, r.spectral_ridge, r.comparator] as [string, string, string]),
  beta: D.beta,
  /** Caveat 12 and the S2 line, in that order. */
  alpha: logpowerCaveats['fixed-alpha'],
  s2: ML.s2.text,
  sleep: logpowerCaveats['sleep-periodogram'],
  d1: {
    before: ML.d1.text_before, diff: fig(ML.d1.difference_pp, 'ppr2', F),
    open: ' (95% interval ', lo: fig(ML.d1.interval_pp[0], 'sgr2', F), to: ' to ', hi: fig(ML.d1.interval_pp[1], 'sgr2', F), close: ')', after: ML.d1.text_after,
  },
  /** The seven protocol sections the methods section lists. */
  where: logpowerProtocols.map(id => `/protocols/${id}/#${LOGPOWER_ANCHOR}`),
};
need(/train-only rule/.test(logpowerMethods.s2) && /included zero on all seven protocols/.test(logpowerMethods.s2), 'S2: the train-selected alpha line');

// --- Words ---------------------------------------------------------------------------------------------------------------
export const logpowerNotPublished: string[] = X.not_published;
export const logpowerRights = X.rights;
export const logpowerRecord = X.release_record;

/** The export's English, or its Chinese from logpower-ridge-zh.ts; a sentence without its translation stops the build. */
export function logpowerText(en: string, locale: Locale): string {
  if (locale === 'en') return en;
  const zh = logpowerZh[en];
  if (zh === undefined) throw new Error(`logpower-ridge-zh.ts: no Chinese for "${en.slice(0, 80)}"`);
  return zh;
}
// Every sentence that prints has its Chinese, with the same typed numbers.
const printed = [X.definition, ...(X.caveats as Caveat[]).map(c => c.text), ML.s2.text, ML.d1.text_before, ML.d1.text_after,
  logpowerMethods.d1.open, logpowerMethods.d1.to, logpowerMethods.d1.close, ...X.not_published, logpowerReproduction.en];
const digits = (s: string) => (s.match(/\d+(?:[.,]\d+)*/g) ?? []).sort().join(' ');
for (const en of printed) need(logpowerZh[en] !== undefined && digits(logpowerZh[en]) === digits(en), `the Chinese of "${en.slice(0, 60)}" carries its numbers`);
need(Object.keys(logpowerZh).every(k => printed.includes(k)), 'logpower-ridge-zh.ts holds no key that prints nowhere');
