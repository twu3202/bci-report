/**
 * LaBraM at Scale, REVE Small and the Quark-G step as frozen probes on the core protocols
 * (foundation-checkpoints-update.json; areas/fm.md §5–§7, §9; Release Layout Plan M16, M25–M27, M32, §11).
 *
 * Every figure is a `Fig` read from its served leaf (percent blocks as pct1raw, macro F1 num3, idle counts and cohort
 * sizes count, window AUROC auc3, parameters m2, differences pp2, interval bounds sgn2). Every sentence the payload
 * states prints as the payload states it; the Quark-G sentences come from the payload's templates (quark_giant.templates)
 * with their slots filled here, and their Chinese from foundation-checkpoints-zh.ts by template id. Nothing on these
 * pages is typed that the payload does not give: model counts, sizes, widths, lists and the per-protocol readings are
 * computed from it, so a changed payload changes the words or stops the build.
 *
 * Guards (fm §5, §11): the schema; the flag on exactly the flagged cells; the label on every REVE Small cell; no
 * eeg-fm-masking anywhere; idle cells carry the cohort of four as a protocol fact (D58); the page claims "none of the
 * further cells lies above every published sleep row" and "none lies above standard CCA on BETA" hold for these cells,
 * Quark-G's included; the C4 rows and step as recorded; every template holding a C4 figure carries the width clause.
 */
import type { Locale } from './i18n';
import { formatFig, type Fig, type Fmt } from './entities';
import { fcReveSmall, fcGiant as fcGiantBlock } from './release-switches';
import { BETA4, BETA8, SLEEP, betaPublished, sleepPublished } from './foundation-topics';
import fc from './foundation-checkpoints-update.json';
import { fcTemplateZh, fcZh } from './foundation-checkpoints-zh';

const need = (ok: unknown, what: string) => { if (!ok) throw new Error(`foundation-checkpoints.ts: ${what}`); };

export const FC_JSON = 'foundation-checkpoints-update.json';
export const FC_ANCHOR = 'more-checkpoints';
export const FC_TOPIC_ANCHORS = { ladder: 'fc-ladder', step: 'fc-quark-g-step', flagged: 'fc-atom-molecule', reveSmall: 'fc-reve-small',
  idle: 'fc-idle', limits: 'fc-limits', terms: 'fc-terms' } as const;
export { fcReveSmall };

const P = fc as any;
need(P.schema_version === 'bci-report-foundation-checkpoints-update-v1', 'unexpected schema');
need(P.placement.topic_anchor === FC_ANCHOR && P.placement.protocol_anchor === FC_ANCHOR && P.placement.step_anchor === 'fc-quark-g-step'
  && P.placement.matrix === false, 'the payload places these rows elsewhere');
need(!/eeg-fm-masking/.test(JSON.stringify(P)), 'no eeg-fm-masking text in the payload');
export const fcRelease = { id: P.release_id as string, date: P.release_record.date as string, schema: P.schema_version as string };

const fig = (raw: number, fmt: Fmt): Fig => { need(typeof raw === 'number' && Number.isFinite(raw), `a figure is not a number (${raw})`); return { raw, fmt, src: FC_JSON }; };

/** A payload sentence in the page's language. */
export const fcText = (en: string, locale: Locale): string => {
  if (locale !== 'zh') return en;
  const zh = fcZh[en];
  if (!zh) throw new Error(`foundation-checkpoints.ts: no Chinese for "${en}"`);
  return zh;
};

/* --- Protocols ---------------------------------------------------------------------------------------------------- */

export interface FcProtocol { id: string; title: string; dataset: string; type: 'accuracy' | 'tradeoff'; people: Fig; windows: Fig; chance?: Fig }
export const fcProtocols: FcProtocol[] = P.protocols.map((p: any, i: number) => ({
  id: p.id, title: p.title, dataset: p.dataset, type: p.type, people: fig(p.people, 'count'), windows: fig(p.windows, 'count'),
  chance: p.chance_level == null ? undefined : fig(p.chance_level, 'pct1'),
}));
need(fcProtocols.map(p => p.id).join() === 'mi-rest,idle,beta-8ch,beta-4ch,arithmetic-rest,p300-target,semantic-target,sleep-scalp', 'the eight core protocols, in order');
export const FC_SCORED = fcProtocols.filter(p => p.type === 'accuracy').map(p => p.id);
const IDLE = fcProtocols.find(p => p.type === 'tradeoff')!;
need(IDLE.id === 'idle' && IDLE.people.raw === 4, 'idle is the cohort of four (D58)');
/** The cohort size of the idle protocol, printed as a protocol fact beside the trial counts (D58). */
export const fcIdlePeople = IDLE.people;
/** A protocol as a sentence names it. */
const IN_SENTENCE: Record<string, { en: string; zh: string }> = {
  'mi-rest': { en: 'motor imagery and rest', zh: '运动想象与静息' }, 'beta-8ch': { en: '8-channel BETA', zh: '8 通道 BETA' },
  'beta-4ch': { en: '4-channel BETA', zh: '4 通道 BETA' }, 'arithmetic-rest': { en: 'arithmetic and rest', zh: '心算与静息' },
  'p300-target': { en: 'the P300 target', zh: 'P300 目标' }, 'semantic-target': { en: 'the semantic target', zh: '语义目标' },
  'sleep-scalp': { en: 'sleep staging', zh: '睡眠分期' },
};
export const fcProtocolWord = (id: string, locale: Locale) => IN_SENTENCE[id][locale === 'zh' ? 'zh' : 'en'];

/* --- Models -------------------------------------------------------------------------------------------------------- */

export interface FcModel {
  id: string; name: string; short: string; family: 'labram-at-scale' | 'reve'; collection: string | null; size: string | null; role: string;
  params: Fig; width: Fig; backend: string; label: string | null;
  checkpoint: { repository: string; revision: string; file: string; sha256: string };
  inputNorm: string | null; pooling: string | null; positions: string | null; giant: boolean;
}
const G = fcGiantBlock as any;
const modelOf = (m: any, giant: boolean): FcModel => ({
  id: m.id, name: m.name, short: m.name.replace(/^LaBraM at Scale /, ''), family: giant ? 'labram-at-scale' : m.family,
  collection: m.collection, size: m.size, role: m.role, params: fig(m.encoder_parameters, 'm2'), width: fig(m.pooled_width, 'count'),
  backend: m.backend, label: m.label ?? null,
  checkpoint: { repository: m.checkpoint.repository, revision: m.checkpoint.revision, file: m.checkpoint.file, sha256: m.checkpoint.sha256 },
  inputNorm: m.input_normalisation ?? null, pooling: m.pooling ?? null, positions: m.positions ?? null, giant,
});
const base = (P.models as any[]).map(m => modelOf(m, false));
const giantModel = modelOf(G.model, true);
need(giantModel.id === 'quark-giant' && giantModel.collection === 'quark' && giantModel.size === 'G' && giantModel.backend === 'Local Ubuntu / CUDA',
  'Quark-G is the Quark collection\'s G size, run on Local Ubuntu / CUDA');
need(G.model.checkpoint.repository === 'Pan-Junyu/LaBraM-at-Scale' && G.model.checkpoint.revision === 'a0b0ce27' && G.model.checkpoint.licence === 'MIT',
  'Quark-G\'s weights are Pan-Junyu/LaBraM-at-Scale @ a0b0ce27 under MIT');
/** Every encoder of the release, Quark-G after Quark-H (size order): B, L, H, G, Atom-L, Molecule-L, then REVE Small. */
export const fcModels: FcModel[] = (() => {
  const i = base.findIndex(m => m.id === 'quark-huge');
  need(i >= 0 && base.slice(0, 3).map(m => m.id).join() === 'quark-base,quark-large,quark-huge', 'the ladder Quark-B, L, H first');
  return [...base.slice(0, i + 1), giantModel, ...base.slice(i + 1)];
})();
need(fcModels.every(m => m.id !== 'reve-small') === !fcReveSmall, 'REVE Small follows its switch (M26)');
export const fcModelById: Record<string, FcModel> = Object.fromEntries(fcModels.map(m => [m.id, m]));
/** The payload's LaBraM at Scale models and Quark-G. */
export const lasModels = fcModels.filter(m => m.family === 'labram-at-scale');
need(lasModels.length === 6, 'six LaBraM at Scale encoders');
export const quarkModels = fcModels.filter(m => m.collection === 'quark');
export const flaggedModels = fcModels.filter(m => m.family === 'labram-at-scale' && m.collection !== 'quark');
export const reveSmall: FcModel | null = fcModels.find(m => m.id === 'reve-small') ?? null;
const andList = (xs: string[], locale: Locale) => locale === 'zh'
  ? (xs.length < 2 ? xs.join('') : `${xs.slice(0, -1).join('、')} 与 ${xs.at(-1)}`)
  : xs.length < 3 ? xs.join(' and ') : `${xs.slice(0, -1).join(', ')} and ${xs.at(-1)}`;
/** 'B, L, H and G' / 'B、L、H 与 G'. */
export const quarkSizes = (locale: Locale) => andList(quarkModels.map(m => m.size!), locale);
/** 'Quark-B, Quark-L, Quark-H and Quark-G'. */
export const quarkNames = (locale: Locale) => andList(quarkModels.map(m => m.short), locale);
/** '200 to 400 to 800 to 1600', from each Quark size's pooled width. */
export const quarkWidths = quarkModels.map(m => String(m.width.raw)).join(' to ');
export const FC_FLAG: string = P.exposure.flag_text;
export const FC_LABEL: string | null = reveSmall?.label ?? null;
need(FC_FLAG === "its pretraining corpus includes this protocol's dataset", 'the flag text');
need(!fcReveSmall || FC_LABEL === 'early checkpoint (epoch 15 of 200)', 'REVE Small\'s label');

/* --- Cells --------------------------------------------------------------------------------------------------------- */

export interface FcCell {
  model: FcModel; protocol: string; backend: string; people: Fig; width: Fig;
  ba?: Fig; interval?: [Fig, Fig]; macroF1?: Fig; chanceIncluded?: boolean;
  idle?: { falseTriggers: Fig; idleTrials: Fig; detected: Fig; miTrials: Fig; windowBa: Fig; windowAuroc: Fig };
  flagged: boolean; label: string | null;
}
const cellOf = (c: any, model: FcModel): FcCell => {
  need(c.status === 'complete', `${c.model} / ${c.protocol} is not complete`);
  const flagged = c.exposure.flag === FC_FLAG;
  need(c.exposure.flag === null || flagged, `${c.model} / ${c.protocol}: a flag other than the payload's`);
  const out: FcCell = { model, protocol: c.protocol, backend: c.backend, people: fig(c.people, 'count'), width: fig(c.feature_width, 'count'),
    flagged, label: c.label ?? null };
  need(c.backend === model.backend, `${c.model} / ${c.protocol}: the backend is not its model's`);
  if (c.protocol === 'idle') {
    need(c.people === IDLE.people.raw, 'an idle cell\'s cohort is not the protocol\'s four (D58)');
    out.idle = { falseTriggers: fig(c.idle_false_trigger_trials, 'count'), idleTrials: fig(c.idle_trials, 'count'),
      detected: fig(c.mi_detected_trials, 'count'), miTrials: fig(c.mi_trials, 'count'),
      windowBa: fig(c.percent.mean_window_balanced_accuracy, 'pct1raw'), windowAuroc: fig(c.mean_window_auroc, 'auc3') };
  } else {
    out.ba = fig(c.percent.balanced_accuracy, 'pct1raw');
    out.interval = [fig(c.percent.interval_95[0], 'pct1raw'), fig(c.percent.interval_95[1], 'pct1raw')];
    out.macroF1 = fig(c.macro_f1, 'num3');
    out.chanceIncluded = c.interval_includes_chance === true;
  }
  return out;
};
const rawCells: any[] = [...P.cells, ...G.cells];
need(G.cells.length === 8 && P.cells.length === base.length * 8, 'eight cells per encoder');
/** The cells of each protocol, in the model order above. */
export const fcCells: Record<string, FcCell[]> = Object.fromEntries(fcProtocols.map(p => [p.id, fcModels.map(m => {
  const c = rawCells.find(x => x.model === m.id && x.protocol === p.id);
  need(c, `no cell ${m.id} / ${p.id}`);
  return cellOf(c, m);
})]));
export const fcCell = (protocol: string, model: string) => fcCells[protocol].find(c => c.model.id === model)!;
// The flag on exactly the payload's flagged cells, and those are Atom-L's and Molecule-L's.
{
  const flagged = Object.values(fcCells).flat().filter(c => c.flagged).map(c => `${c.model.id}|${c.protocol}`).sort();
  const listed = (P.exposure.flagged as { model: string; protocol: string }[]).map(x => `${x.model}|${x.protocol}`).sort();
  need(flagged.join() === listed.join() && flagged.length === 10 && flagged.every(k => /^(atom|molecule)-large\|/.test(k)), 'the flag sits on exactly the ten listed cells');
}
need(!reveSmall || Object.values(fcCells).flat().filter(c => c.model.id === 'reve-small').every(c => c.label === FC_LABEL), 'every REVE Small cell carries its label');

// Page claims (handoff §9; e4g X5): no further cell, Quark-G's included, lies above every published sleep row, and none
// lies above standard CCA on either BETA montage. "Above" is the site's interval rule: the lower bound above the upper.
for (const c of fcCells[SLEEP]) {
  need(!sleepPublished.every(r => c.interval![0].raw > r.interval[1].raw), `${c.model.name} lies above every published sleep row; the page says none of these does`);
}
for (const t of [BETA8, BETA4]) {
  const cca = betaPublished(t).find(r => r.id === 'cca');
  need(cca, `no published CCA row on ${t}`);
  for (const c of fcCells[t]) need(!(c.interval![0].raw > cca!.interval[1].raw), `${c.model.name} lies above standard CCA on ${t}; the page says none does`);
}

/* --- The ladder (C1–C3) and the Quark-G step (C4) ------------------------------------------------------------------- */

export interface FcStep { id: string; a: string; b: string; protocol?: string; cohort?: Fig; difference: Fig; interval: [Fig, Fig]; excludesZero: boolean; raw: number }
const stepOf = (x: any, cohort?: number): FcStep => ({
  id: x.id, a: x.a, b: x.b, protocol: x.protocol, cohort: cohort == null ? undefined : fig(cohort, 'count'),
  difference: fig(x.difference, 'pp2'), interval: [fig(x.interval_95[0], 'sgn2'), fig(x.interval_95[1], 'sgn2')], excludesZero: x.excludes_zero, raw: x.difference,
});
const L = P.ladder;
need(L.primary.map((x: any) => x.id).join() === 'C1-avg,C2-avg', 'the two prespecified averages');
export const fcLadder = {
  primary: L.primary.map((x: any) => stepOf(x)) as FcStep[],
  perProtocol: L.per_protocol.map((x: any) => stepOf(x, x.people)) as FcStep[],
  multiplicity: { intervals: fig(L.multiplicity.intervals, 'count'), expected: fig(L.multiplicity.expected_excluding_zero_by_chance, 'count') },
  reading: L.reading as { holds: boolean; sentence: string },
};
need(['C1', 'C2', 'C3'].every(id => fcLadder.perProtocol.filter(r => r.id === id).map(r => r.protocol).join() === FC_SCORED.join()),
  'C1, C2 and C3 on the seven scored protocols, in order');
for (const s of [...fcLadder.primary, ...fcLadder.perProtocol]) {
  const [lo, hi] = [s.interval[0].raw, s.interval[1].raw];
  need(s.excludesZero === (lo > 0 || hi < 0), `${s.id}${s.protocol ? ' ' + s.protocol : ''}: excludes_zero and the interval disagree`);
}
const QG = G as any;
/** The seven C4 rows exactly as recorded: Quark-G minus Quark-H re-run on the same GPU. */
export const fcC4Rows: FcStep[] = QG.per_protocol.map((x: any) => stepOf(x, x.cohort_size));
need(fcC4Rows.length === 7 && fcC4Rows.every(r => r.id === 'C4' && r.a === 'quark-giant' && r.b === 'quark-huge') && fcC4Rows.map(r => r.protocol).join() === FC_SCORED.join(),
  'seven C4 rows, Quark-G minus Quark-H, on the scored protocols in order');
need(QG.per_protocol.every((x: any) => x.b_note === 're-run on the same GPU'), 'every C4 baseline is the GPU re-run');
/** C4-avg. */
export const fcStep: FcStep = stepOf(QG.step);
need(QG.step.id === 'C4-avg' && QG.step.averaging === 'dataset-weighted', 'C4-avg, dataset-weighted');
need(JSON.stringify(QG.step.weights) === JSON.stringify(L.primary[0].weights), 'C4-avg weighs the datasets as C1-avg does');
const ex = fcC4Rows.filter(r => r.excludesZero);
need(QG.multiplicity.intervals === 7 && QG.multiplicity.excluding_zero === ex.length, 'the C4 multiplicity counts');
need(QG.device_note.beta4ch_step === fcC4Rows.find(r => r.protocol === BETA4)!.raw, 'the device note\'s beta-4ch step is the recorded C4 row');
export const fcDevice = { b4step: fig(QG.device_note.beta4ch_step, 'pp2'), b4disp: fig(QG.device_note.beta4ch_against_displayed, 'pp2') };
// No value on these pages may equal a sum of the averages or a G − B / G − L (none is computed; this keeps it so).
{
  const sums = [fcLadder.primary[0].raw + fcLadder.primary[1].raw, fcStep.raw + fcLadder.primary[0].raw, fcStep.raw + fcLadder.primary[1].raw,
    fcStep.raw + fcLadder.primary[0].raw + fcLadder.primary[1].raw];
  const printed = [...fcLadder.primary, ...fcLadder.perProtocol, ...fcC4Rows, fcStep].flatMap(s => [s.raw, s.interval[0].raw, s.interval[1].raw]);
  need(!printed.some(v => sums.some(s => Math.abs(v - s) < 1e-12)), 'a printed step equals a sum of steps');
}
/** The C1/C2 per-protocol readings, from excludes_zero and sign. */
export const fcPerProtocolReadings = (['C1', 'C2'] as const).map(id => {
  const rows = fcLadder.perProtocol.filter(r => r.id === id);
  return { id, a: rows[0].a, b: rows[0].b, lower: rows.filter(r => r.excludesZero && r.raw < 0).map(r => r.protocol!),
    higher: rows.filter(r => r.excludesZero && r.raw > 0).map(r => r.protocol!) };
});

/* --- Templates ----------------------------------------------------------------------------------------------------- */

const T: Record<string, string> = QG.templates;
const IDS = ['T-LADDER-H3', 'T-READ', 'T-C4AVG', 'T-W', 'T-REL', 'T-AVG', 'T-C4CAP', 'T-C4PP', 'T-DEV', 'T-DEV-SHORT', 'T-METH', 'T-R4'];
need(Object.keys(T).join() === IDS.join(), 'the twelve templates, in order');
const slotsOf = (s: string) => [...s.matchAll(/\{([a-z_0-9]+)\}/g)].map(m => m[1]).sort().join();
for (const id of IDS) {
  need(fcTemplateZh[id], `no Chinese template ${id}`);
  need(slotsOf(T[id]) === slotsOf(fcTemplateZh[id]), `${id}: the Chinese template's slots differ from the English`);
  need(!/\b6 个数据集|6个数据集/.test(fcTemplateZh[id]), `${id}: the Chinese writes 六个数据集`);
  need(!/six datasets/.test(T[id]) || /六个数据集/.test(fcTemplateZh[id]), `${id}: six datasets / 六个数据集`);
}
// Every template that holds a C4 figure or a C4 list, and T-DEV-SHORT, which names the step, carries the width clause.
for (const id of ['T-C4AVG', 'T-C4CAP', 'T-C4PP', 'T-DEV', 'T-DEV-SHORT', 'T-R4']) {
  need(/800 to 1600/.test(T[id]) && /从 800 增至 1600/.test(fcTemplateZh[id]), `${id}: the probe-width clause`);
}
need(T['T-W'].includes(`from ${quarkWidths},`), 'T-W names the Quark widths');
need(T['T-LADDER-H3'] === `The Quark ladder: ${quarkSizes('en')}` && fcTemplateZh['T-LADDER-H3'] === `Quark 序列：${quarkSizes('zh')}`, 'the ladder heading names the Quark sizes');
need(fcLadder.reading.holds === false || fcLadder.reading.sentence === T['T-READ'], 'the ladder reading is T-READ');
need(T['T-METH'] === P.methods_note.gpu_check && T['T-METH'] === QG.methods_clause.gpu_path, 'T-METH is the GPU methods note');
const lim = Object.fromEntries((P.required_limitations as { id: string; text: string }[]).map(l => [l.id, l.text]));
need(lim['probe-width'] === T['T-W'] && lim['released-encoders'] === T['T-REL'] && lim['averages'] === T['T-AVG'], 'the limitations T-W, T-REL and T-AVG');
const slotPaths: Record<string, string> = QG.slots;
const SLOT_FMT: Record<string, Fmt> = { c4: 'pp2', lo: 'sgn2', hi: 'sgn2', b4step: 'pp2', b4disp: 'pp2', expected: 'count', intervals: 'count' };
const leafAt = (path: string): any => path.split('.').reduce((x: any, k) => x?.[/^\d+$/.test(k) ? Number(k) : k], P);
/** The protocols ranked by |weight × difference|, for {top_two} (a computation, never printed as a figure). */
const weighted = fcC4Rows.map(r => ({ p: r.protocol!, w: Math.abs(QG.step.weights[r.protocol!] * r.raw) })).sort((a, b) => b.w - a.w);
const c4Lower = fcC4Rows.filter(r => r.excludesZero && r.raw < 0).map(r => r.protocol!);
const c4Higher = fcC4Rows.filter(r => r.excludesZero && r.raw > 0).map(r => r.protocol!);
need(c4Lower.length > 0 && c4Higher.length > 0, 'T-C4PP needs a lower and a higher list');
const onList = (ids: string[], locale: Locale) => locale === 'zh' ? ids.map(id => fcProtocolWord(id, locale)).join('、')
  : ids.map(id => fcProtocolWord(id, locale)).join(' and on ');
const computed = (slot: string, locale: Locale): string => {
  const zh = locale === 'zh';
  switch (slot) {
    case 'lower_list': return onList(c4Lower, locale);
    case 'higher_list': return onList(c4Higher, locale);
    case 'k': return String(fcC4Rows.length - ex.length);
    case 'top_two': {
      const [a, b] = weighted.slice(0, 2).map(x => fcProtocolWord(x.p, locale));
      return zh ? `${a}、${b}这两行` : `the rows for ${a} and for ${b}`;
    }
  }
  throw new Error(`foundation-checkpoints.ts: no slot ${slot}`);
};
/** Fill one template: words and figures, the English from the payload, the Chinese by id, every figure through formatFig. */
export function fillTemplate(id: string, locale: Locale): (string | Fig)[] {
  const t = locale === 'zh' ? fcTemplateZh[id] : T[id];
  need(t, `no template ${id}`);
  const out: (string | Fig)[] = [];
  let at = 0;
  for (const m of t.matchAll(/\{([a-z_0-9]+)\}/g)) {
    out.push(t.slice(at, m.index));
    const slot = m[1];
    need(slotPaths[slot], `${id}: the payload has no slot ${slot}`);
    if (SLOT_FMT[slot]) {
      const leaf = leafAt(slotPaths[slot]);
      need(typeof leaf === 'number', `${id}: slot ${slot} is not a leaf`);
      out.push(fig(leaf, SLOT_FMT[slot]));
    } else out.push(computed(slot, locale));
    at = m.index! + m[0].length;
  }
  out.push(t.slice(at));
  // Chinese typesetting: a space where Chinese meets a Latin name or a figure, as the site's Chinese does.
  const merged = out.filter(x => x !== '').reduce<(string | Fig)[]>((acc, x) => {
    if (typeof x === 'string' && typeof acc.at(-1) === 'string') acc[acc.length - 1] += x; else acc.push(x);
    return acc;
  }, []);
  return merged.map(x => typeof x === 'string' && locale === 'zh' ? zhSpace(x) : x);
}
/** A space where Chinese meets Latin letters or digits, none between Chinese words. */
export const zhSpace = (s: string) => s.replace(/([\u4e00-\u9fff])([A-Za-z0-9])/g, '$1 $2').replace(/([A-Za-z0-9%)])([\u4e00-\u9fff])/g, '$1 $2');
/** A filled template as plain text (formatFig for each figure). */
export const templateText = (id: string, locale: Locale) => fillTemplate(id, locale).map(x => typeof x === 'string' ? x : formatFig(x)).join('');

/* --- Limits, methods, exposure, rights ------------------------------------------------------------------------------ */

/** A required limitation by id, as the payload words it. */
export const fcLimit = (id: string): string => { need(lim[id], `no limitation ${id}`); return lim[id]; };
need(fcReveSmall === ['reve-small-label', 'reve-small-exposure', 'reve-small-input'].every(id => lim[id]), 'the REVE Small limitations follow its switch');
export const fcDesign = { frozenProbe: P.design.frozen_probe as string, head: P.design.head as string, folds: P.design.folds as string,
  intervals: P.design.intervals as string, determinism: P.design.determinism as string };
export const fcMethods = {
  reextraction: (P.methods_note.reextraction as { published_cell: string; result: string }[]),
  adapterCheck: P.methods_note.adapter_check as string,
  reveSmallCheck: (P.methods_note.reve_small_check ?? null) as string | null,
};
need(fcMethods.reextraction.every(r => r.result === 'matched'), 'every re-extracted published cell matched');
export const fcExposure = {
  checkedLas: P.exposure.checked_on.labram_at_scale as string, checkedReve: P.exposure.checked_on.reve as string,
  manifest: P.exposure.source.file as string, revision: P.exposure.source.revision as string, quarkSources: P.exposure.quark_sources as string[],
};
const R = P.rights;
export const fcRights = {
  las: { code: R.labram_at_scale.code as string, weights: R.labram_at_scale.weights as string, access: R.labram_at_scale.access as string,
    codeRepo: R.labram_at_scale.code_repository as string, weightsRepo: R.labram_at_scale.weights_repository as string,
    paper: R.labram_at_scale.paper as string, citeAlso: R.labram_at_scale.cite_also as string,
    /** The authors as the payload's citation lists them, surnames only ("Pan, Yin, Lu, Li, Zheng and Wang"). */
    authors: (R.labram_at_scale.citation as string).split('.')[0].split(', ').map(a => a.split(' ')[0]) },
  reveSmall: R.reve_small ? { licence: R.reve_small.licence as string, version: R.reve_small.version as string, paper: R.reve_small.paper as string,
    conditions: R.reve_small.conditions as string[] } : null,
  weightsDistributed: R.weights_distributed as boolean,
};
need(fcRights.las.code === 'MIT' && fcRights.las.weights === 'MIT' && fcRights.weightsDistributed === false, 'LaBraM at Scale is MIT and no weights are distributed');
need(fcRights.las.weightsRepo === `${G.model.checkpoint.repository} @ ${G.model.checkpoint.revision}`, 'Quark-G\'s weights are the release\'s repository and revision');
need(!fcReveSmall || (fcRights.reveSmall?.licence === 'REVE Responsible Use License v1.0' && fcRights.reveSmall.version === 'reve-small @ 3565bdcb'), 'REVE Small\'s terms');
/** An arXiv link as the page prints it: "arXiv 2611.03165". */
export const arxivId = (url: string) => url.replace(/^https:\/\/arxiv\.org\/abs\//, '');
