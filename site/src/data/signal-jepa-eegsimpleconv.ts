/**
 * Signal-JEPA and EEGSimpleConv beside the core matrix (release signal-jepa-eegsimpleconv-update-20261106, owner decisions
 * D38, D46, D51 and D57): Signal-JEPA as a frozen encoder with a ridge head, EEGSimpleConv trained from scratch (the mean
 * of three seeds), on motor imagery & rest and arithmetic & rest, each compared with EEGNet on the same people.
 *
 * A presence switch (release-switches.ts): with the export not served nothing here prints, the directory keeps its
 * released status and both models stay in /methods/#unmeasured. Served, every figure is a leaf of the export, of the
 * protocol's results CSV (EEGNet's one-seed cell) or of its protocol JSON (EEGNet's three-seed mean), printed through
 * formatFig. Signal-JEPA's difference carries the D57 label; EEGSimpleConv's is from EEGNet's three-seed mean, with no
 * interval and no label.
 */
import mvp from './mvp.json';
import type { Fig, L } from './entities';
import type { Locale } from './i18n';
import { sjescPayload, sjescReleased } from './release-switches';
import { sjescZh } from './signal-jepa-eegsimpleconv-zh';

export { sjescReleased, sjescZh };
export const SJESC_JSON = 'signal-jepa-eegsimpleconv-update.json';
export const SJESC_ANCHOR = 'signal-jepa-eegsimpleconv';
/** The two li ids on /methods/ (#unmeasured while held, #scored-beside while served). */
export const SJESC_METHODS_ANCHORS = { 'Signal-JEPA': 'signal-jepa', EEGSimpleConv: 'eegsimpleconv' } as const;
export const SJESC_PROTOCOLS = ['mi-rest', 'arithmetic-rest'] as const;

const need = (ok: unknown, what: string) => { if (!ok) throw new Error(`signal-jepa-eegsimpleconv.ts: ${what}`); };
const fig = (raw: number, fmt: Fig['fmt'], src: string): Fig => ({ raw, fmt, src });
const X = sjescPayload as any;

export interface SjescCell {
  id: string;
  sj: { primary: Fig; interval: [Fig, Fig]; macroF1: Fig; params: Fig; chanceFlag: 'at-or-below' | 'interval-reaches' | null;
        diff: Fig; lo: Fig; hi: Fig; eegnetCell: Fig; eegnetMean: Fig; mode: string; input: string };
  esc: { primary: Fig; macroF1: Fig; params: Fig; chanceFlag: 'at-or-below' | null; diff: Fig; mode: string; input: string };
}

/** The export's English, or its Chinese from signal-jepa-eegsimpleconv-zh.ts; a sentence without one stops the build. */
export function sjescText(en: string, locale: Locale): string {
  if (locale === 'en') return en;
  const zh = sjescZh[en];
  if (zh === undefined) throw new Error(`signal-jepa-eegsimpleconv-zh.ts: no Chinese for "${en.slice(0, 80)}"`);
  return zh;
}

export const sjescRelease: { id: string; date: string } | null = X ? { id: X.release_id, date: X.release_record.date } : null;
export const sjescCells: Record<string, SjescCell> = {};
export let sjescModels: { sj: any; esc: any } | null = null;
export let sjescNotes: { id: string; text: string; slot?: string }[] = [];
export let sjescRule = '';
export let sjescLabel = '';
export let sjescTerms: { revision: string; braindecode: string; sjPaper: string; sjCard: string; escPaper: string } | null = null;
export let sjescNotPublished: string[] = [];
export let sjescRecord: { rights: string; decision: string } | null = null;
/** The correction to the released directory notes (releases.ts prints it). */
export let sjescCorrection: { date: string; text: string; files: string[]; href: string; releasedNotes: Record<string, string> } | null = null;
/** The directory overrides (directory-status.ts). */
export let sjescDirectory: { released: string; status: string; page: string; notes: Record<string, L> } | null = null;

if (X) {
  need(X.schema_version === 'bci-report-signal-jepa-eegsimpleconv-update-v1' && X.release_id === 'signal-jepa-eegsimpleconv-update-20261106', 'the served file is not the Signal-JEPA and EEGSimpleConv release');
  const P = X.placement;
  need(P.anchor === SJESC_ANCHOR && P.pages.join() === SJESC_PROTOCOLS.map(id => `/protocols/${id}/`).join()
    && P.core_matrix_row === false && P.foundation_encoder_table === false && P.matrix_plot === false && P.leaderboard === false
    && P.methods_anchors.join() === Object.values(SJESC_METHODS_ANCHORS).join() && P.directory_entries.join() === Object.keys(SJESC_METHODS_ANCHORS).join(),
    'beside the matrix on two protocol pages, with the two directory entries and their anchors');
  // No per-seed value and no seed number anywhere in the export (D46).
  const keys: string[] = []; const walk = (v: any) => { if (Array.isArray(v)) v.forEach(walk); else if (v && typeof v === 'object') for (const [k, x] of Object.entries(v)) { keys.push(k); walk(x); } };
  walk(X);
  need(!keys.some(k => /per[_-]?seed|^seed$|^seed_(?!mean)|seed_values|by_seed|seed_scores/i.test(k)), 'no per-seed key');
  need(!/20260919|20260920|20260921/.test(JSON.stringify(X)), 'no seed number');
  const SJ = X.models.signal_jepa, ESC = X.models.eegsimpleconv;
  need(SJ.name === 'Signal-JEPA' && SJ.weights_distributed === false && SJ.weights_licence === 'MIT' && SJ.code_licence === 'BSD-3-Clause'
    && ESC.name === 'EEGSimpleConv' && ESC.weights_distributed === false && ESC.code_licence === 'BSD-3-Clause' && ESC.seeds === 3 && ESC.configuration.training_epochs === 20,
    'the two models as released: no weights distributed, MIT weights and BSD-3-Clause code, three seeds of 20 epochs');
  sjescModels = { sj: SJ, esc: ESC };
  const tracks = new Map(mvp.tracks.map(t => [t.id, t]));
  for (const p of X.protocols) {
    const t: any = tracks.get(p.id);
    need(t && SJESC_PROTOCOLS.includes(p.id), `${p.id}: one of the two protocols`);
    const results = `${p.id}-results.csv`, protocol = `${p.id}-protocol.json`, F = SJESC_JSON;
    const eegnet = t.rows.find((r: any) => r.id === 'eegnet'), ss = t.seedSensitivity;
    const s = p.signal_jepa, sc = s.comparison, e = p.eegsimpleconv, ec = e.comparison;
    // EEGNet's anchors are the released ones (mvp.json, served as experiments.json and the protocol's files).
    need(eegnet && sc.comparator === 'eegnet-cell' && sc.comparator_row === 'eegnet' && sc.comparator_file === results && sc.comparator_percent === eegnet.y,
      `${p.id}: Signal-JEPA's comparator is this page's EEGNet cell`);
    need(ss && ss.model === 'EEGNet' && sc.eegnet_mean_file === protocol && sc.eegnet_three_seed_mean_percent === ss.meanPercent
      && ec.comparator === 'eegnet-three-seed-mean' && ec.comparator_file === protocol && ec.comparator_percent === ss.meanPercent,
      `${p.id}: EEGNet's three-seed mean is the released one`);
    need(sc.comparator_label === X.protocols[0].signal_jepa.comparison.comparator_label && sc.paired_on_same_people === true && sc.multiplicity === 'none'
      && sc.bootstrap.draws === 10000 && sc.bootstrap.unit === 'participant', `${p.id}: one paired participant bootstrap, labelled`);
    need(ec.interval === null && !('comparator_label' in ec), `${p.id}: EEGSimpleConv's difference has no interval and no label`);
    need(p.people === t.subjects && p.chance_level * 100 === t.chanceLevel, `${p.id}: the same people and chance level as the protocol`);
    const chance = t.chanceLevel as number, [lo, hi] = s.percent.interval_95;
    const flag = s.percent.balanced_accuracy <= chance ? 'at-or-below' : lo <= chance ? 'interval-reaches' : null;
    need((flag !== null) === s.interval_includes_chance, `${p.id}: Signal-JEPA's chance flag is the export's`);
    need(sc.interval_pp[0] <= sc.difference_pp && sc.difference_pp <= sc.interval_pp[1], `${p.id}: the difference lies in its interval`);
    sjescCells[p.id] = {
      id: p.id,
      sj: {
        primary: fig(s.percent.balanced_accuracy, 'pct2raw', F), interval: [fig(lo, 'pct2raw', F), fig(hi, 'pct2raw', F)],
        macroF1: fig(s.macro_f1, 'num3', F), params: fig(SJ.parameters, 'count', F), chanceFlag: flag,
        diff: fig(sc.difference_pp, 'ppr2', F), lo: fig(sc.interval_pp[0], 'sgr2', F), hi: fig(sc.interval_pp[1], 'sgr2', F),
        eegnetCell: fig(eegnet.y, 'pct1raw', results), eegnetMean: fig(ss.meanPercent, 'pct2raw', protocol),
        mode: SJ.mode, input: SJ.input_short,
      },
      esc: {
        primary: fig(e.percent.seed_mean_balanced_accuracy, 'pct2raw', F), macroF1: fig(e.seed_mean_macro_f1, 'num3', F),
        params: fig(e.parameters, 'count', F), chanceFlag: e.percent.seed_mean_balanced_accuracy <= chance ? 'at-or-below' : null,
        diff: fig(ec.mean_of_seed_matched_differences_pp, 'ppr2', F), mode: ESC.mode, input: ESC.input_short,
      },
    };
  }
  need(Object.keys(sjescCells).join() === SJESC_PROTOCOLS.join(), 'both protocols, in order');
  sjescNotes = X.notes.map((n: any) => ({ id: n.id, text: n.text, slot: n.slots ? Object.keys(n.slots)[0] : undefined }));
  need(sjescNotes.map(n => n.id).join() === 'input,sj-comparator,esc-seeds,pretraining-data', 'four notes');
  need(sjescNotes[1].slot === 'eegnet_three_seed_mean' && sjescNotes[1].text.split(`{${sjescNotes[1].slot}}`).length === 2, 'the comparator note has one slot');
  sjescRule = X.comparison_rule;
  sjescLabel = X.protocols[0].signal_jepa.comparison.comparator_label;
  const rev = X.rights.signal_jepa.weights_basis.match(/revision ([0-9a-f]{8})$/)?.[1], bd = X.rights.signal_jepa.code_basis.match(/^braindecode (\d+\.\d+\.\d+)$/)?.[1];
  need(rev && SJ.checkpoint.revision.startsWith(rev) && bd && X.rights.eegsimpleconv.code_basis === `braindecode ${bd}`, 'the revision and braindecode version the terms name');
  sjescTerms = { revision: rev!, braindecode: bd!, sjPaper: SJ.paper, sjCard: SJ.model_card, escPaper: ESC.paper };
  sjescNotPublished = X.not_published;
  sjescRecord = { rights: X.release_record.rights, decision: X.release_record.decision };
  // The correction: its strings are the released notes' own words.
  const C = X.correction;
  for (const [name, words] of Object.entries(C.released_notes as Record<string, string>)) {
    const m: any = mvp.models.find(x => x.name === name);
    need(m && m.note.includes(words) && m.status === C.released_status[name], `the correction quotes ${name}'s released note and status`);
  }
  need(C.files.join() === 'experiments.json' && C.href === `/protocols/mi-rest/#${SJESC_ANCHOR}`, 'the correction amends experiments.json and lands on the section');
  sjescCorrection = { date: C.date, text: C.text_en, files: C.files, href: C.href, releasedNotes: C.released_notes };
  const DS = X.directory_status;
  need(DS.released_status === 'Research candidate' && DS.suggested_status === 'Evaluated (two protocols, beside the matrix)' && DS.page === C.href
    && Object.values(DS.notes as Record<string, string>).every(n => n.endsWith('The note above is the released one.')), 'the directory overrides');
  sjescDirectory = { released: DS.released_status, status: DS.suggested_status, page: DS.page,
    notes: Object.fromEntries(Object.entries(DS.notes as Record<string, string>).map(([k, en]) => [k, { en, zh: sjescText(en, 'zh') }])) };
  // Every sentence that prints, and every one the pipeline's map test names, has its Chinese with the same numbers.
  const printed = [...X.notes.map((n: any) => n.text), sjescRule, sjescLabel, C.text_en, ...Object.values(DS.notes as Record<string, string>), ...X.not_published, X.release_record.rights];
  const digits = (s: string) => (s.match(/\d+(?:[.,]\d+)*/g) ?? []).sort().join(' ');
  for (const en of printed) need(sjescZh[en] !== undefined && digits(sjescZh[en]) === digits(en), `the Chinese of "${en.slice(0, 60)}" carries its numbers`);
  need(Object.keys(sjescZh).every(k => printed.includes(k)), 'signal-jepa-eegsimpleconv-zh.ts holds no key that prints nowhere');
}
need(sjescReleased === (X !== null), 'the switch and the payload agree');
