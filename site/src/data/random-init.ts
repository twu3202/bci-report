/**
 * The random-initialization controls for five further checkpoints (random-init-controls-update.json; Release Layout
 * Plan M18, M41; the E3 interpretation review's placement and conditions C1–C4, C6). One section of the
 * does-pretraining-help page, #random-init-further, between the scores section and the training-seed section, and the
 * sentences the page's short answer, dek, limits and the v9 panel's lede use (variant B: the review allows the count of
 * readings under the fixed readout).
 *
 * Every figure is a `Fig` read from its served leaf and printed through formatFig. A pretrained value under the fixed
 * readout is the published frozen-probe cell, so it prints from foundation-models-update.json at the leaf the export
 * asserts it equal to (G4) and is checked here against the v9 CSV cell. Readings come from the rows' reading fields
 * (C1), never from a bound's sign; the guard below only confirms that the field and the interval rule agree.
 */
import type { Locale } from './i18n';
import { formatFig, type Fig, type Fmt } from './entities';
import { fmCell } from './foundation-topics';
import { datasetLabel } from './topics';
import { riPayload } from './release-switches';
import { furtherCheckpoints, riCheckpoints } from './fm-counts';
import fmJson from './foundation-models-update.json';
import { riZh } from './random-init-zh';

const need = (ok: unknown, what: string) => { if (!ok) throw new Error(`random-init.ts: ${what}`); };

type Case = 'above' | 'below' | 'overlap';
interface RawRow {
  encoder: string; protocol: string; readout: 'fixed' | 'selected'; role: string; people: number;
  pretrained: number; random_mean: number; difference: number; interval_95: [number, number];
  reading_case: Case; reading: string; note?: string;
}
interface Payload {
  schema_version: string; release_id: string; generated_at: string;
  placement: { page: string; anchor: string; matrix: boolean };
  print_formats: { balanced_accuracy: Fmt; difference: Fmt; interval_95: Fmt; counts: Fmt };
  design: {
    frozen_recipe: string;
    readouts: Record<'fixed' | 'selected', { label: string; text: string }>;
    random_init: { count: number; rule: string; only_mean_published: boolean };
    interval: { text: string; draws: number };
    reading_rules: Record<Case, { label: string; rule: string; phrase: string }>;
    multiplicity: { contrasts: number; note: string };
  };
  encoders: { id: string; name: string; family_slug: string; row_note: string | null }[];
  protocols: { id: string; dataset_id: string; people: number; windows: number }[];
  contrasts: RawRow[];
  sensitivity: RawRow[] | null;
  readings: { tally: Record<'fixed' | 'selected', Record<Case, number>>; readout_dependent: { encoder: string; protocol: string }[] };
  coverage: { checkpoints: number; models: number; protocols: string[] };
  pretrained_equals_published: boolean;
  methods_note: { id: string; text: string }[];
  exposure: { checked_on: string; text: string };
  required_limitations: { id: string; text: string }[];
  release_record: { date: string; rights: string };
}

// E3 has landed: no absent branch (the build throws without the payload).
need(riPayload, 'random-init-controls-update.json is missing');
const P = riPayload as unknown as Payload;
need(P.schema_version === 'bci-report-random-init-controls-update-v1', 'unexpected schema');
need(P.placement.page === '/topics/does-pretraining-help/' && P.placement.anchor === 'random-init-further' && P.placement.matrix === false,
  'the payload places the controls elsewhere');

export const RI_JSON = 'random-init-controls-update.json';
export const RI_ANCHOR = 'random-init-further';
export const riRelease = { id: P.release_id, date: P.release_record.date, schema: P.schema_version };
const FM_JSON = 'foundation-models-update.json';

const fig = (raw: number, fmt: Fmt, src = RI_JSON): Fig => ({ raw, fmt, src });
const F = P.print_formats;
need(F.balanced_accuracy === 'pct1' && F.difference === 'pp2' && F.interval_95 === 'sgn2' && F.counts === 'count', 'print formats changed');

/** A payload sentence in the page's language. */
export const riText = (en: string, locale: Locale): string => {
  if (locale !== 'zh') return en;
  const zh = riZh[en];
  if (!zh) throw new Error(`random-init.ts: no Chinese for "${en}"`);
  return zh;
};

/* --- Order, names, tasks ---------------------------------------------------------------------------------------------- */

const ENCODER_ORDER = ['reve-large', 'steegformer-base', 'steegformer-large', 'singlem', 'eegmamba'];
const PROTOCOL_ORDER = ['mi-rest', 'arithmetic-rest', 'sleep-scalp'];
need(P.encoders.map(e => e.id).join() === ENCODER_ORDER.join(), 'encoders are not the five in family order');
need(P.protocols.map(p => p.id).join() === PROTOCOL_ORDER.join() && P.coverage.protocols.join() === PROTOCOL_ORDER.join(),
  'protocols are not motor imagery and rest, mental workload and sleep staging, in that order');
export const riEncoders = P.encoders;
export const riProtocols = P.protocols;

/** A task as a table labels it: the page's datasetLabel() where it has one ('Mental workload'), sleep staging otherwise. */
export const riTaskLabel = (protocol: string, locale: Locale): string => {
  const p = P.protocols.find(x => x.id === protocol)!;
  const l = datasetLabel(p.dataset_id, locale);
  return l !== p.dataset_id ? l : ({ en: 'Sleep staging', zh: '睡眠分期' } as const)[locale === 'zh' ? 'zh' : 'en'];
};
/** A task as a sentence names it. */
export const riTaskWord = (protocol: string, locale: Locale): string => ({
  'mi-rest': { en: 'motor imagery and rest', zh: '运动想象/静息' },
  'arithmetic-rest': { en: datasetLabel('physionet-eegmat-1.0.0', 'en').toLowerCase(), zh: datasetLabel('physionet-eegmat-1.0.0', 'zh') },
  'sleep-scalp': { en: 'sleep staging', zh: '睡眠分期' },
} as Record<string, { en: string; zh: string }>)[protocol][locale === 'zh' ? 'zh' : 'en'];
need(riTaskWord('arithmetic-rest', 'en') === 'mental workload', 'the page no longer calls EEGMAT mental workload');

const WORDS = ['zero', 'one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine', 'ten', 'eleven', 'twelve', 'thirteen',
  'fourteen', 'fifteen', 'sixteen', 'seventeen', 'eighteen', 'nineteen', 'twenty'];
const word = (n: number) => { need(Number.isInteger(n) && n >= 0 && n < WORDS.length, `no word for ${n}`); return WORDS[n]; };
const cap = (s: string) => s[0].toUpperCase() + s.slice(1);
const list = (xs: string[], locale: Locale) => xs.length < 2 ? xs.join('')
  : locale === 'zh' ? `${xs.slice(0, -1).join('、')}${/[A-Za-z0-9]$/.test(xs.at(-2)!) ? ' 和 ' : '和'}${xs.at(-1)}`
  : xs.length < 3 ? xs.join(' and ') : `${xs.slice(0, -1).join(', ')} and ${xs.at(-1)}`;

/* --- Rows ------------------------------------------------------------------------------------------------------------- */

export interface RiRow {
  encoder: { id: string; name: string; rowNote: string | null };
  protocol: string;
  readout: 'fixed' | 'selected';
  people: Fig;
  /** Fixed readout: the published frozen-probe cell (foundation-models-update.json); train-selected: this payload's leaf. */
  pretrained: Fig;
  random: Fig;
  difference: Fig;
  interval: [Fig, Fig];
  /** For the plot strip, in proportions. */
  value: number; bounds: [number, number];
  reading: Case;
  /** The payload's short label for the reading ('pretrained higher', …). */
  label: string;
  note: string | null;
}

const V9 = (fmJson as any).results['foundation-models-v9'];
const v9Leaf = (encoder: string, protocol: string): number => {
  const c = V9.frozen_probe.find((x: any) => x.model === encoder && x.protocol === protocol);
  need(c && typeof c.balanced_accuracy === 'number', `no published frozen-probe cell ${encoder} / ${protocol}`);
  return c.balanced_accuracy;
};

const rowOf = (r: RawRow, i: number, kind: 'contrasts' | 'sensitivity'): RiRow => {
  const enc = P.encoders.find(e => e.id === r.encoder)!;
  const rule = P.design.reading_rules[r.reading_case];
  need(rule && r.reading === rule.phrase, `${kind}[${i}]: the reading field is not its rule's phrase`);
  // The field and the interval rule agree (an interval touching zero includes it).
  const [lo, hi] = r.interval_95;
  need(r.reading_case === 'above' ? lo > 0 : r.reading_case === 'below' ? hi < 0 : lo <= 0 && hi >= 0, `${kind}[${i}]: the reading and the interval disagree`);
  need(r.readout === (kind === 'contrasts' ? 'fixed' : 'selected'), `${kind}[${i}]: readout`);
  const people = P.protocols.find(p => p.id === r.protocol)!.people;
  need(r.people === people, `${kind}[${i}]: cohort`);
  let pretrained: Fig;
  if (r.readout === 'fixed') {
    // G4 (M41): the pretrained arm is the published cell, the leaf of foundation-models-update.json, and the v9 CSV's row.
    const leaf = v9Leaf(r.encoder, r.protocol);
    need(leaf === r.pretrained, `${kind}[${i}]: the pretrained value is not the published frozen-probe leaf`);
    const cell = fmCell(r.protocol, r.encoder);
    need(cell.status === 'complete' && cell.primary && Math.abs(cell.primary.raw - 100 * r.pretrained) < 1e-9,
      `${kind}[${i}]: the pretrained value is not the v9 CSV cell`);
    need(cell.model.name === enc.name, `${kind}[${i}]: the display name is not the v9 row's`);
    pretrained = fig(leaf, F.balanced_accuracy, FM_JSON);
  } else {
    pretrained = fig(r.pretrained, F.balanced_accuracy);
  }
  return {
    encoder: { id: enc.id, name: enc.name, rowNote: enc.row_note }, protocol: r.protocol, readout: r.readout,
    people: fig(r.people, F.counts), pretrained, random: fig(r.random_mean, F.balanced_accuracy), difference: fig(r.difference, F.difference),
    interval: [fig(lo, F.interval_95), fig(hi, F.interval_95)], value: r.difference, bounds: [lo, hi],
    reading: r.reading_case, label: rule.label, note: r.note ?? null,
  };
};

const ORDER = PROTOCOL_ORDER.flatMap(p => ENCODER_ORDER.map(e => `${e}|${p}`));
const ordered = (rows: RawRow[], what: string) => {
  need(rows.length === ORDER.length && rows.every((r, i) => `${r.encoder}|${r.protocol}` === ORDER[i]),
    `${what} are not the 15 cells in protocol order, encoders in family order`);
  return rows;
};

/** The fifteen fixed-readout rows, protocol by protocol (motor imagery and rest, mental workload, sleep staging), the
 *  encoders in family order inside each: the payload's order. */
export const riRows: RiRow[] = ordered(P.contrasts, 'the fixed-readout rows').map((r, i) => rowOf(r, i, 'contrasts'));
/** The train-selected sensitivity rows, in the same order, or null when the payload has none. */
export const riSensitivity: RiRow[] | null = P.sensitivity ? ordered(P.sensitivity, 'the sensitivity rows').map((r, i) => rowOf(r, i, 'sensitivity')) : null;

need(P.pretrained_equals_published === true, 'the pretrained arms are not the published cells');
need(P.design.multiplicity.contrasts === riRows.length, 'the multiplicity count is not the number of rows');
need(P.design.random_init.only_mean_published === true, 'more than the mean of the random initializations is published');

/* --- Readings --------------------------------------------------------------------------------------------------------- */

const tally = (rows: RiRow[]) => ({ above: rows.filter(r => r.reading === 'above').length, below: rows.filter(r => r.reading === 'below').length,
  overlap: rows.filter(r => r.reading === 'overlap').length });
for (const [k, rows] of [['fixed', riRows], ['selected', riSensitivity]] as const) {
  if (!rows) continue;
  const t = tally(rows), p = P.readings.tally[k];
  need(t.above === p.above && t.below === p.below && t.overlap === p.overlap, `the ${k} tally is not the rows' readings`);
}
/** The fixed-readout readings as published counts (readings.tally.fixed) and the number of intervals. */
export const riTally = {
  above: fig(P.readings.tally.fixed.above, F.counts), below: fig(P.readings.tally.fixed.below, F.counts),
  overlap: fig(P.readings.tally.fixed.overlap, F.counts), intervals: fig(P.design.multiplicity.contrasts, F.counts),
};
need(P.design.multiplicity.note === `With ${formatFig(riTally.intervals)} uncorrected intervals, about one in twenty can exclude zero by chance.`,
  'the multiplicity note changed');
const belowRows = riRows.filter(r => r.reading === 'below');
need(belowRows.length === 1 && belowRows[0].encoder.id === 'singlem' && belowRows[0].protocol === 'sleep-scalp',
  'the one interval below zero is no longer SingLEM on sleep staging');
/** The cells whose reading the train-selected readout changes (named in the readout-dependence limitation). */
export const riReadoutDependent = P.readings.readout_dependent;
if (riSensitivity) {
  const changed = riRows.filter((r, i) => r.reading !== riSensitivity[i].reading).map(r => `${r.encoder.id}|${r.protocol}`);
  need(changed.join() === riReadoutDependent.map(x => `${x.encoder}|${x.protocol}`).join(), 'readout_dependent is not the cells whose reading changes');
}

/* --- Notes, methods, limits -------------------------------------------------------------------------------------------- */

/** The encoders' row notes (the published rows' footnotes), each printed once. */
export const riEncoderNotes = P.encoders.filter(e => e.row_note).map(e => ({ id: e.id, name: e.name, text: e.row_note! }));
/** The note the train-selected sleep rows share, printed once beside them. */
const sleepNotes = [...new Set((riSensitivity ?? []).filter(r => r.protocol === 'sleep-scalp').map(r => r.note))];
need(!riSensitivity || (sleepNotes.length === 1 && sleepNotes[0]), 'the train-selected sleep rows do not share one note');
export const riSleepSensitivityNote: string | null = riSensitivity ? sleepNotes[0] : null;

export const riReadouts = P.design.readouts;
export const riFrozenRecipe = P.design.frozen_recipe;
export const riRandomRule = P.design.random_init.rule;
export const riIntervalText = P.design.interval.text;
export const riExposure = P.exposure;
export const riRights = P.release_record.rights;
export const riRandomCount = fig(P.design.random_init.count, F.counts);

// The methods notes, as printed. One sentence of the 'pretrained-arm' note stays in the file only: it says what the
// sentence before it already shows, in a word the page's copy avoids for a release.
const PRETRAINED_ARM_TAIL = ' Only the random arms are new.';
export const riMethods: string[] = P.methods_note.map(m => {
  if (m.id !== 'pretrained-arm') return m.text;
  need(m.text.endsWith(PRETRAINED_ARM_TAIL), 'the pretrained-arm note changed');
  return m.text.slice(0, -PRETRAINED_ARM_TAIL.length);
});
need(P.methods_note.some(m => m.id === 'checkpoints' && /singlem_downstream_excluded\.pt/.test(m.text)), 'the methods no longer name SingLEM\'s checkpoint (C6)');

// The required limitations, once, in the payload's order. The scope line names the evaluation people as the site does
// elsewhere ('held-out'); the guard holds the payload's sentence to the one this replaces.
const SCOPE_EN = 'Same task and recording setup with new people; cross-dataset, cross-day and deployment questions lie outside these results.';
export const riLimits: { id: string; text: string }[] = P.required_limitations.map(l => {
  if (l.id !== 'scope') return l;
  need(l.text === SCOPE_EN, 'the scope limitation changed');
  return { id: l.id, text: l.text.replace('with new people', 'with held-out people') };
});
need(riLimits.map(l => l.id).join() === 'frozen-readout,random-baseline,within-encoder,readout-dependence,cohorts-multiplicity,scope',
  'the required limitations changed');
need(!riLimits.some(l => /EEGMAT|recording order/i.test(l.text)), 'the EEGMAT order line is the page\'s, not the section\'s');

/* --- Variant B: the sentences the page's answer, dek, limits and the v9 lede use (M18) ------------------------------ */

need(riCheckpoints < furtherCheckpoints, 'the controls cover as many checkpoints as the further encoders');
need(riCheckpoints === P.coverage.checkpoints && riCheckpoints === P.encoders.length, 'checkpoints');
const MODELS = P.coverage.models;
need(new Set(P.encoders.map(e => e.family_slug)).size === MODELS, 'the five checkpoints are not of four models');
const encoderNames = (locale: Locale) => {
  // ST-EEGFormer Base and Large as one family, the others by name.
  const zh = locale === 'zh';
  return ['REVE Large', zh ? 'ST-EEGFormer Base 与 Large' : 'ST-EEGFormer Base and Large', 'SingLEM', 'EEGMamba'];
};
need(P.encoders.map(e => e.name).join() === 'REVE Large,ST-EEGFormer Base,ST-EEGFormer Large,SingLEM,EEGMamba', 'encoder names changed');
const tasks = (locale: Locale) => list(PROTOCOL_ORDER.map(p => riTaskWord(p, locale)), locale);
const mark = (f: Fig) => `[[${formatFig(f)}]]`;
const belowName = (locale: Locale) => locale === 'zh'
  ? `${belowRows[0].encoder.name} 在${riTaskWord(belowRows[0].protocol, locale)}上`
  : `${belowRows[0].encoder.name} on ${riTaskWord(belowRows[0].protocol, locale)}`;

export interface RiCopy {
  /** The answer's scope clause, after "were run in the same frozen recipe;" (lower case, ends with a full stop). */
  scope: string;
  /** The same as a sentence of its own. */
  scopeSentence: string;
  /** The fixed-readout readings for the short answer, figures marked [[…]], with the multiplicity clause. */
  readings: string;
  /** The dek's tail. */
  dekTail: string;
  /** The description's tail (the meta description is short; the counts only). */
  descriptionTail: string;
  /** The v9 panel's lede: replaces ", and no random-initialization control." — [before the link, link text, after]. */
  v9Lede: [string, string, string];
  /** The page limits: appended to 'Task-specific evidence' and to the exposure limit. */
  limitTask: string;
  limitExposure: string;
}
const sleep = P.protocols.find(p => p.id === 'sleep-scalp')!;
const sleepPeople = fig(sleep.people, F.counts), sleepEpochs = fig(sleep.windows, F.counts);

export const riCopy: Record<Locale, RiCopy> = {
  en: {
    scope: `${word(riCheckpoints)} of those checkpoints, of ${word(MODELS)} models (${list(encoderNames('en'), 'en')}), also have a random-initialization control on ${tasks('en')} (below), and the others have none.`,
    scopeSentence: `${cap(word(riCheckpoints))} of the further checkpoints, of ${word(MODELS)} models (${list(encoderNames('en'), 'en')}), have a random-initialization control on ${tasks('en')} (below), and the others have none.`,
    readings: `Under the fixed readout, ${mark(riTally.above)} of their ${mark(riTally.intervals)} paired intervals lie wholly above zero, ${mark(riTally.below)} wholly below (${belowName('en')}) and ${mark(riTally.overlap)} include zero.`,
    dekTail: `${cap(word(riCheckpoints))} of their checkpoints also have random-initialization controls.`,
    descriptionTail: `${cap(word(riCheckpoints))} have random-initialization controls.`,
    v9Lede: ['; ', `${word(riCheckpoints)} of these checkpoints have a random-initialization control`, ' (above), and the others have none.'],
    limitTask: ` Sleep staging, in the further encoders’ controls, contains ${formatFig(sleepPeople)} participants and ${formatFig(sleepEpochs)} epochs.`,
    limitExposure: ' The lists of REVE, ST-EEGFormer, SingLEM and EEGMamba, checked for the three datasets of their random-initialization controls, are stated with those controls.',
  },
  zh: {
    scope: `其中 ${riCheckpoints} 个检查点（来自 ${MODELS} 个模型：${list(encoderNames('zh'), 'zh')}）还在${tasks('zh')}上有随机初始化对照（见下文），其余没有。`,
    scopeSentence: `另外的检查点中有 ${riCheckpoints} 个（来自 ${MODELS} 个模型：${list(encoderNames('zh'), 'zh')}）在${tasks('zh')}上有随机初始化对照（见下文），其余没有。`,
    readings: `在固定分类头下，它们有 ${mark(riTally.above)} 个配对区间整体高于零（共 ${mark(riTally.intervals)} 个），${mark(riTally.below)} 个整体低于零（${belowName('zh')}），${mark(riTally.overlap)} 个包含零。`,
    dekTail: `其中 ${riCheckpoints} 个检查点还有随机初始化对照。`,
    descriptionTail: `其中 ${riCheckpoints} 个有随机初始化对照。`,
    v9Lede: ['；', `其中 ${riCheckpoints} 个检查点有随机初始化对照`, '（见上文），其余没有。'],
    limitTask: `睡眠分期（其余编码器的对照）有 ${formatFig(sleepPeople)} 名被试、${formatFig(sleepEpochs)} 个睡眠片段。`,
    limitExposure: 'REVE、ST-EEGFormer、SingLEM 与 EEGMamba 的预训练清单（针对其随机初始化对照所用的三个数据集）的核查结果，见该对照部分。',
  },
} as Record<Locale, RiCopy>;
for (const l of ['en', 'zh'] as const) {
  const c = riCopy[l];
  need(l === 'en' ? /and the others have none\.$/.test(c.scope) && !/other eleven/.test(c.scope + c.scopeSentence) : /其余没有。$/.test(c.scope),
    `${l}: the scope sentence`);
  need(!/\b(best|top|winner|beats?|leads?|strongest|weakest|new|added|updated|v9|later|pending|will)\b/i.test(Object.values(c).flat().join(' ')),
    `${l}: a word the new copy avoids`);
}
