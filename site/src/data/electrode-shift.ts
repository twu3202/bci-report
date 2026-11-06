/**
 * Fewer electrodes, #cap-shift (owner decision D38, release electrode-shift-update-20261106): a simulation on BETA's 70
 * people. Six decoders fitted at the eight posterior electrodes the site uses, tested with the whole cap read one
 * electrode spacing over (one row forward, one column left or right); the signals are those recorded at the neighbouring
 * cap sites. Twelve prespecified contrasts (shifted minus original, paired by person, Bonferroni intervals), the
 * accuracies behind them, deployed and recalibrated, the neighbour maps, and the secondary contrasts with nominal 95%
 * intervals.
 *
 * Read from the served file and nothing else (electrode-shift-update.json), except one cross-check: the core-matrix
 * payload's beta-8ch filter-bank CCA cell must equal this file's original-position value. Every figure is a `Fig`
 * naming that file, printed with data-fig and re-read by the checks; prose figures are marked by `mark`, which refuses a
 * number the file does not hold. The English of the export's sentences prints as released; their Chinese is keyed by that
 * English (`ZH`), so a changed export without a matching translation fails the build.
 *
 * Rules carried from the release reviews and the owner decisions: signed changes stated, no direction ranked against
 * another (the maps keep 3 or 6 of the eight sites and displace the read sites by different amounts); no interval for
 * the arm accuracies (they stay in the export); the original filter-bank CCA value prints once, with no interval, and
 * its interval is on the BETA pages from the core file (M40); CBraMod's terms as its official model card states them.
 */
import es from './electrode-shift-update.json';
import core from './core-matrix-20261106.json';
import { formatFig, pprFmt, type Fig, type Fmt } from './entities';
import type { Locale } from './i18n';

export const ES_FILE = 'electrode-shift-update.json';
export const ES_PATH = `/data/${ES_FILE}`;
export const ES_ANCHOR = 'cap-shift';
const X = es as any;
export type Part = string | Fig | { href: string; text: string };

const need = (ok: unknown, what: string) => { if (!ok) throw new Error(`electrode-shift.ts: ${what}`); };
export const fig = (raw: number, fmt: Fmt = 'count'): Fig => ({ raw, fmt, src: ES_FILE });
const n = (raw: number) => fig(raw, 'count');
const pa = (raw: number) => fig(raw, 'pct1raw');

/**
 * Text with its numbers marked: every number in it must print as one of `figs` (by its printed form, without a trailing
 * unit), and becomes that Fig. A number glued to a letter or hyphen (L2, 40-target, SHA-256) is part of a word and is
 * left alone; `plain` lists numerals that stay text because the other language spells them as words.
 */
export function mark(text: string, figs: Fig[], where: string, plain: string[] = []): Part[] {
  const byText = new Map<string, { f: Fig; unit: string }>();
  for (const f of figs) {
    const t = formatFig(f), u = /\s(pp|cm)$/.exec(t), key = u ? t.slice(0, u.index) : t, unit = u ? u[0] : '';
    const prev = byText.get(key);
    need(!prev || prev.f.raw === f.raw, `${where}: "${key}" prints two different values`);
    byText.set(key, { f, unit });
  }
  const out: Part[] = [];
  let at = 0;
  for (const m of text.matchAll(/(?<![\w.\-])\d(?:\d|,(?=\d{3}))*(?:\.\d+)?%?(?![\w\-])/g)) {
    if (plain.includes(m[0])) continue;
    const hit = byText.get(m[0]);
    need(hit, `${where}: "${m[0]}" is a figure of ${ES_FILE}`);
    const end = m.index! + m[0].length, eat = hit!.unit && text.startsWith(hit!.unit, end) ? hit!.unit.length : 0;
    need(!hit!.unit || eat, `${where}: "${m[0]}" is followed by its unit`);
    if (m.index! > at) out.push(text.slice(at, m.index));
    out.push(hit!.f);
    at = end + eat;
  }
  if (at < text.length) out.push(text.slice(at));
  return out;
}

// --- The export, and the facts the section rests on. ---------------------------------------------------------------
const C = X.cohort, S = X.statistics, PC = X.people_counts, SE = X.sensitivity, BR = X.bridges;
need(X.schema_version === 'bci-report-electrode-shift-update-v1' && X.release_id === 'electrode-shift-update-20261106', 'the served file is the electrode-shift release');
need(X.placement.page === '/topics/fewer-electrodes/' && X.placement.section === ES_ANCHOR && X.placement.after === 'v9-montage' && X.placement.before === 'methods-and-limits'
  && X.placement.leaderboard === false && X.placement.core_matrix === false && X.placement.dataset_page === false
  && X.placement.new_dataset_count === 0 && X.placement.new_model_count === 0, 'a section of the fewer-electrodes page after the BETA montage section, with no leaderboard, no matrix row and no dataset page');
need(X.placement.transfer_map.row === 'sensor' && X.placement.transfer_map.state === 'measured' && X.placement.transfer_map.key === 'sensor:cap-shift'
  && X.placement.transfer_map.comparison === false && X.placement.transfer_map.with === null, 'the transfer-map entry is a measured sensor transfer with no tags');
need(C.dataset === 'BETA' && C.people === 70 && C.targets === 40 && C.window_s === 2 && C.chance_pct === 2.5 && C.decoding_sites.length === 8
  && C.trials_per_person === 160 && C.people * C.trials_per_person === C.trials, 'BETA, 70 people, 40 targets, 2-second windows, eight sites');
need(X.decoders.map((d: any) => d.id).join() === 'cca,fbcca,etrca,ridge,eegnet,cbramod', 'six decoders in order');
need(X.neighbour_maps.map((m: any) => m.id).join() === 'NB-FORWARD-1,NB-LEFT-1,NB-RIGHT-1' && X.neighbour_maps.map((m: any) => m.sites_kept).join() === '3,6,6'
  && X.neighbour_maps.every((m: any) => m.reads.length === C.decoding_sites.length), 'three neighbour maps keeping 3, 6 and 6 of the eight sites');
// The contrasts.
const CON: Record<string, any> = Object.fromEntries(X.contrasts.map((c: any) => [c.id, c]));
const con = (id: string) => { const c = CON[id]; need(c, `contrast ${id}`); return c; };
const PRIMARY = X.contrasts.filter((c: any) => c.role === 'primary');
need(X.contrasts.length === 144 && PRIMARY.length === 12 && S.primary.family_size === 12 && PRIMARY.every((c: any) => c.family === 'P' && c.window_s === 2), 'twelve primary contrasts out of 144');
need(PRIMARY.filter((c: any) => c.direction === 'lower').length === 10 && PRIMARY.filter((c: any) => c.direction === 'unresolved').length === 2
  && con('P/cca/NB-RIGHT-1').direction === 'unresolved' && con('P/fbcca/NB-RIGHT-1').direction === 'unresolved', 'ten primary contrasts lower, CCA and filter-bank CCA to the right unresolved');
need(PRIMARY.every((c: any) => c.within_practical_band === false && !(c.interval_pp[0] >= -S.practical_band_pp && c.interval_pp[1] <= S.practical_band_pp)), 'no primary contrast lies inside the two-point band');
need(PRIMARY.every((c: any) => c.interval_level === S.primary.interval_level) && S.secondary.interval_level === 0.95 && S.secondary.familywise_claim === false
  && X.contrasts.filter((c: any) => c.role === 'secondary').every((c: any) => c.interval_level === 0.95), 'Bonferroni intervals for the twelve, nominal 95% for the rest');
need(PRIMARY.every((c: any) => (c.direction === 'lower') === (c.interval_pp[1] < 0) && (c.direction === 'unresolved') === (c.interval_pp[0] <= 0 && c.interval_pp[1] >= 0)), 'each direction word follows its interval');
for (const c of X.contrasts) need(c.interval_pp[0] <= c.mean_pp && c.mean_pp <= c.interval_pp[1], `${c.id}: the interval holds its mean`);
// The arms.
const arm = (method: string, variant: string, condition: string, window = 2) => {
  const a = X.arms.find((x: any) => x.method === method && x.variant === variant && x.condition === condition && x.window_s === window);
  need(a, `arm ${method}/${variant}/${condition}/${window}`);
  return a;
};
const NB = ['NB-FORWARD-1', 'NB-LEFT-1', 'NB-RIGHT-1'] as const;
const DEC = ['cca', 'fbcca', 'etrca', 'ridge', 'eegnet', 'cbramod'] as const;
const RECAL = ['etrca', 'ridge', 'eegnet', 'cbramod'] as const;
need(DEC.every(d => arm(d, 'deployed', 'ORIG') && NB.every(b => arm(d, 'deployed', b))) && RECAL.every(d => NB.every(b => arm(d, 'recalibrated', b))), 'arms for every table cell');
// The primary contrast is the arm difference, paired by person: its mean is the shifted minus the original arm (grid-snapped).
for (const c of PRIMARY) need(Math.abs(arm(c.decoder, 'deployed', c.condition).accuracy_pct - arm(c.decoder, 'deployed', 'ORIG').accuracy_pct - c.mean_pp) < 1e-6, `${c.id}: the mean is the difference of its arms`);
// People counts (descriptive, prespecified, audited).
need(PC.of === C.people && PC.descriptive === true && PC.prespecified === true && PC.threshold_pp === 10 && PC.threshold_trials * 100 === PC.threshold_pp * PC.trials_per_person
  && PC.eegnet_threshold_trials * 100 === PC.threshold_pp * PC.eegnet_trials_per_person && PC.trials_per_person === C.trials_per_person, 'counts of people out of 70, a change of 10 points in whole trials');
need(PRIMARY.every((c: any) => PC.primary[c.id] && PC.primary[c.id].losing_10pp_or_more_exact <= PC.of && PC.primary[c.id].gaining_10pp_or_more_exact <= PC.of), 'a count for each primary contrast');
// Sensitivity, bridges.
need(SE.people + SE.people_flagged === C.people && SE.people_flagged === 3 && SE.primary_means_keep_sign === true && SE.max_abs_shift_of_primary_means_pp.toFixed(1) === '1.1', 'without the three flagged people every primary mean moves by at most 1.1 points and keeps its sign');
need(BR.cca.equal === true && BR.ridge.equal === true && BR.cbramod.equal === true && BR.cca.original_pct === arm('cca', 'deployed', 'ORIG').accuracy_pct
  && BR.ridge.original_pct === arm('ridge', 'deployed', 'ORIG').accuracy_pct && BR.cbramod.original_pct === arm('cbramod', 'deployed', 'ORIG').accuracy_pct
  && BR.eegnet.three_seed_mean_pct === arm('eegnet', 'deployed', 'ORIG').accuracy_pct && BR.eegnet.published_device === 'another device'
  && BR.fbcca_original_pct === arm('fbcca', 'deployed', 'ORIG').accuracy_pct, 'the bridges: three exact, the EEGNet cell on another device, filter-bank CCA at its original arm');
// E1 consistency: the core payload's beta-8ch filter-bank CCA cell is this file's original-position value.
const coreFbcca = (core as any).tracks.find((t: any) => t.id === 'beta-8ch')?.rows.find((r: any) => r.method === 'fbcca');
need(coreFbcca && coreFbcca.balanced_accuracy_pct === BR.fbcca_original_pct, 'the core matrix carries beta-8ch filter-bank CCA at this file’s original-position value');
// CBraMod's terms and the rights record.
const CB = X.decoders.find((d: any) => d.id === 'cbramod');
need(CB.code_licence === 'MIT' && CB.weights_licence === 'Apache-2.0' && CB.weights_licence_source === 'official model card' && CB.weights_distributed === false
  && X.rights.cbramod.code === 'MIT' && X.rights.cbramod.weights === 'Apache-2.0 (official model card)' && X.rights.cbramod.distributed === false, 'CBraMod: code MIT, weights Apache-2.0 per its official model card, not distributed');
need(X.rights.dataset.license === 'CC BY 4.0' && X.rights.dataset.repository === 'Bingchuan/BETA' && /^[0-9a-f]{40}$/.test(X.rights.dataset.revision), 'the released BETA rights record at its pinned revision');
need(X.how_checked.length === 4 && X.how_checked.every((h: any) => h.state === 'pass') && X.how_checked.find((h: any) => h.id === 'audit').checks_passed === X.how_checked.find((h: any) => h.id === 'audit').checks, 'the four checks passed');
need(X.release_record.date === '2026-11-06' && X.release_record.decision === 'D38', 'released 2026-11-06 by decision D38');
// The caveats: the five of the limits grid, and the two that sit beside their tables.
const CAV: Record<string, string> = Object.fromEntries(X.caveats.map((c: any) => [c.id, c.text]));
const LIMIT_IDS = ['rigid-shift', 'template-positions', 'conditional-intervals', 'one-dataset', 'baselines'] as const;
need(X.caveats.map((c: any) => c.id).join() === [...LIMIT_IDS, 'interpolation', 'recalibration-known-shift'].join(), 'seven caveats in order');
// Nothing in the printed strings points at a submission, a host or a verdict word the reviews refused.
{
  const printed = JSON.stringify([X.question, X.caveats, X.how_checked, X.rights, X.release_record]);
  need(!/ICLR|OpenReview|openreview|submission|pre-registered|keeps its direction|in every direction|no loss|robust/i.test(printed), 'nothing about a submission and none of the refused words');
}

// --- Chinese for the export's sentences, keyed by their English. -------------------------------------------------
const ZH: Record<string, string> = {
  'What if the cap sits one electrode off?': '电极帽偏了一个电极位置会怎样？',
  [CAV['rigid-shift']]: '模拟把整个电极帽当作一个整体移动，参考电极保持不动；真实的滑动可能只是局部的，会改变接触与阻抗，参考电极也可能一起移动。不模拟向后滑动，也不模拟向一侧耳朵滑动。',
  [CAV['template-positions']]: 'BETA 只给出模板电极位置，所以每个人的真实位移并不知道。相邻位置映射使读数位置平均向前移动 3.48 cm、向两侧移动 2.82 cm，分别保留了 8 个原始位置中的 3 个和 6 个，所以不同方向之间不作比较。',
  [CAV['conditional-intervals']]: '区间对被试重抽样，拟合好的模型保持不变；训练本身带来的变异不包括在内。',
  [CAV['one-dataset']]: '只有一个数据集，是离线的 40 目标分类，没有测量延迟或在线信息传输率；不能据此对任何头戴设备下结论。',
  [CAV['baselines']]: '各解码器的起点准确率相差很大，所以以 pp 计的变化要与各自的基线一起看。',
  [CAV['interpolation']]: '插值得到的位置是若干实际记录位置的加权组合，所以对于按位置拟合的解码器，样条插值得到的剂量效应混合了位移与插值本身的影响，只作参考。',
  [CAV['recalibration-known-shift']]: '重新校准用的是这名被试自己偏移后的试次（eTRCA），或是用同样偏移记录的其他被试（ridge、EEGNet、CBraMod）；两者都假定事先知道偏移，所以它们显示的是损失了多少，而不是一种实际可行的补救。',
  // Decoder training.
  'none': '无需训练',
  'per person, leave one block out (three training trials per target)': '按人训练，留出一个组块（每个目标三个训练试次）',
  'across people, seven participant folds': '跨被试训练，七个被试折',
  'across people, seven participant folds, from scratch; three training seeds averaged': '跨被试从头训练，七个被试折；三个训练随机种子取平均',
  'frozen encoder, ridge readout across people, seven participant folds': '冻结编码器，跨被试拟合岭回归读出，七个被试折',
  // Shifts and rights.
  'forward one row': '向前一行', 'left one column': '向左一列', 'right one column': '向右一列',
  'participant consent described non-commercial scientific research': '被试同意书中描述的用途为非商业科学研究',
};
/** The export's English on the English page; its Chinese on the Chinese page. English with no Chinese fails the build. */
const tr = (en: string, locale: Locale) => {
  if (locale === 'en') return en;
  need(en in ZH, `a Chinese rendering of "${en}"`);
  return ZH[en];
};
// The Chinese carries every number of the English (a word in the English may be a numeral in the Chinese).
for (const [en, zh] of Object.entries(ZH)) {
  const digits = (s: string) => (s.match(/\d+(?:\.\d+)?/g) ?? []).sort();
  const z = digits(zh).slice();
  for (const d of digits(en)) { const i = z.indexOf(d); need(i >= 0, `the Chinese of "${en.slice(0, 40)}…" carries the number ${d}`); z.splice(i, 1); }
}

// --- Figures. ------------------------------------------------------------------------------------------------------
const label = (id: string) => X.decoders.find((d: any) => d.id === id);
const DEC_NAME: Record<string, { en: string; zh: string }> = {
  cca: { en: 'CCA', zh: 'CCA' }, fbcca: { en: 'Filter-bank CCA', zh: '滤波器组 CCA' }, etrca: { en: 'eTRCA', zh: 'eTRCA' },
  ridge: { en: 'Spectral ridge', zh: 'Spectral ridge' }, eegnet: { en: 'EEGNet', zh: 'EEGNet' }, cbramod: { en: 'CBraMod', zh: 'CBraMod' },
};
need(DEC.every(d => label(d).name === DEC_NAME[d].en), 'decoder names as the export gives them');
const dir = { forward: 'NB-FORWARD-1', left: 'NB-LEFT-1', right: 'NB-RIGHT-1' } as const;
const DIRS = ['forward', 'left', 'right'] as const;
const SHIFT_WORD = { en: { forward: 'Forward one row', left: 'Left one column', right: 'Right one column' }, zh: { forward: '向前一行', left: '向左一列', right: '向右一列' } };
need(DIRS.every((d, i) => X.neighbour_maps[i].id === dir[d]), 'the maps in the order forward, left, right');
/** A bound of an interval in percentage points: a second decimal where one decimal would print ±0.0. */
const bound = (raw: number, last: boolean): Fig => fig(raw, Math.abs(raw) < 0.05 ? (last ? 'ppr2' : 'sgr2') : (last ? 'ppr1' : 'sgr1'));
const changeFig = (raw: number): Fig => fig(raw, pprFmt(raw));
const READING = { en: { lower: 'Lower', unresolved: 'Unresolved', higher: 'Higher' }, zh: { lower: '更低', unresolved: '无法判定', higher: '更高' } };

export interface Change { mean: Fig; lo: Fig; hi: Fig; word?: string; direction: string }
const changeOf = (id: string, locale: Locale): Change => {
  const c = con(id);
  return { mean: changeFig(c.mean_pp), lo: bound(c.interval_pp[0], false), hi: bound(c.interval_pp[1], true), word: (READING as any)[locale][c.direction], direction: c.direction };
};

export interface PrimaryRow { id: string; decoder: string; href?: string; orig: Fig; shifted: Fig; change: Change; losing: Fig }
export interface Group { key: string; label: string; rows: PrimaryRow[] }

const href = (d: string) => label(d).method_page as string | undefined;

// --- Copy. ----------------------------------------------------------------------------------------------------------
export function capShiftSummary(locale: Locale) {
  const f = formatFig(changeFig(con('P/cca/NB-FORWARD-1').mean_pp));
  return locale === 'zh'
    ? { sentence: `在 BETA 上，基础模型编码器在 4 个电极时准确率下降；模拟电极帽整体偏移一个电极位置，CCA 向前移时变化 ${f}。`,
        eyebrow: '电极布局 · 两项配对比较与一项电极帽偏移模拟 · BETA 与睡眠分期的电极布局',
        dekAppend: '最后一节在 BETA 上模拟电极帽整体偏移一个电极间距。' }
    : { sentence: `On BETA, foundation encoders lost accuracy at four electrodes, and a simulated one-electrode cap shift changed CCA by ${f} forward.`,
        eyebrow: 'Montage · two paired comparisons and a simulated cap shift · BETA and sleep montages',
        dekAppend: ' A last section simulates the whole cap shifted by one electrode spacing on BETA.' };
}

export function capShiftCopy(locale: Locale) {
  const zh = locale === 'zh';
  const pick = <T,>(en: T, z: T): T => zh ? z : en;
  const P = (id: string) => changeFig(con(id).mean_pp);
  const range = (xs: number[]): Part[] => [pa(Math.min(...xs)), '–', pa(Math.max(...xs))];
  const nbAcc = (d: string, v = 'deployed') => NB.map(b => arm(d, v, b).accuracy_pct);

  // Table 1: the twelve prespecified contrasts, grouped by shift.
  const groups: Group[] = DIRS.map(d => ({
    key: d, label: SHIFT_WORD[locale][d],
    rows: (['cca', 'fbcca', 'etrca', 'eegnet'] as const).map(dec => {
      const id = `P/${dec}/${dir[d]}`;
      return { id, decoder: DEC_NAME[dec][locale], href: href(dec), orig: pa(arm(dec, 'deployed', 'ORIG').accuracy_pct), shifted: pa(arm(dec, 'deployed', dir[d]).accuracy_pct),
               change: changeOf(id, locale), losing: n(PC.primary[id].losing_10pp_or_more_exact) };
    }),
  }));
  need(groups.every(g => g.rows.length === 4), 'four decoders under each shift');

  const reading: Part[] = zh
    ? ['整体向前移一行时，不需要训练的 CCA 变化 ', P('P/cca/NB-FORWARD-1'), '，滤波器组 CCA 变化 ', P('P/fbcca/NB-FORWARD-1'), '；向左移一列时分别为 ', P('P/cca/NB-LEFT-1'), ' 与 ', P('P/fbcca/NB-LEFT-1'),
       '；向右移一列时分别为 ', P('P/cca/NB-RIGHT-1'), ' 与 ', P('P/fbcca/NB-RIGHT-1'), '，两者都无法判定。按人校准、在原位置拟合的 eTRCA 从 ', pa(arm('etrca', 'deployed', 'ORIG').accuracy_pct), ' 降到 ', ...range(nbAcc('etrca')),
       '；跨被试训练的 EEGNet 从 ', pa(arm('eegnet', 'deployed', 'ORIG').accuracy_pct), ' 降到 ', ...range(nbAcc('eegnet')), '。在偏移后的电极帽上重新校准，eTRCA 为 ', ...range(nbAcc('etrca', 'recalibrated')), '。']
    : ['One row forward, training-free CCA changed by ', P('P/cca/NB-FORWARD-1'), ' and filter-bank CCA by ', P('P/fbcca/NB-FORWARD-1'), '; one column to the left, by ', P('P/cca/NB-LEFT-1'), ' and ', P('P/fbcca/NB-LEFT-1'),
       '; to the right, by ', P('P/cca/NB-RIGHT-1'), ' and ', P('P/fbcca/NB-RIGHT-1'), ', both unresolved. eTRCA, calibrated per person at the original positions, fell from ', pa(arm('etrca', 'deployed', 'ORIG').accuracy_pct), ' to ', ...range(nbAcc('etrca')),
       ', and EEGNet, trained across people, from ', pa(arm('eegnet', 'deployed', 'ORIG').accuracy_pct), ' to ', ...range(nbAcc('eegnet')), '. Recalibrated on the shifted cap, eTRCA reached ', ...range(nbAcc('etrca', 'recalibrated')), '.'];
  need(['etrca', 'eegnet'].every(d => NB.every(b => con(`P/${d}/${b}`).direction === 'lower')), 'eTRCA and EEGNet fell under every shift');

  const lede: Part[] = zh
    ? ['在 BETA 的 ', n(C.people), ' 名被试上做的模拟（', n(C.targets), ' 个目标，', n(C.window_s), ' 秒时间窗，随机水平 ', pa(C.chance_pct), '）。六种解码器都在本站使用的 8 个后部电极上拟合，再把每个电极换成相邻位置的读数来测试：整体向前移一行，或向左、向右移一列。偏移后的读数是电极帽上相邻位置实际记录的信号，没有重新采集。']
    : ['A simulation on BETA’s ', n(C.people), ' people (', n(C.targets), ' targets, ', n(C.window_s), '-second windows, chance ', pa(C.chance_pct), '). Six decoders were fitted at the eight posterior electrodes the site uses and then tested with every electrode read one position over: one row forward, or one column to the left or right. The shifted readings are signals recorded at the neighbouring cap sites; nothing was re-recorded.'];

  const level = fig(S.primary.interval_level, 'pct1');
  const nominal = fig(S.secondary.interval_level, 'pct1');
  const t1Caption: Part[] = zh
    ? ['12 项预先设定的对比：同一名被试偏移后减原位置的准确率，解码器在原位置拟合，', n(C.window_s), ' 秒时间窗。区间为对 ', n(C.people), ' 名被试做百分位 bootstrap 得到的 ', level, ' 区间（对 12 项做 Bonferroni 校正），拟合好的模型保持不变。']
    : ['The twelve prespecified contrasts: shifted minus original accuracy, paired by person, decoders fitted at the original positions, ', n(C.window_s), '-second windows. Intervals are ', level, ' percentile bootstrap intervals over the ', n(C.people), ' people (Bonferroni over the twelve), with the fitted models held fixed.'];
  const thr = n(PC.threshold_pp);
  const countsNote: Part[] = zh
    ? ['下降至少 ', thr, ' pp 的人数按每名被试的试次统计，只作描述；恰好变化 ', thr, ' pp（', n(PC.trials_per_person), ' 个试次中的 ', n(PC.threshold_trials), ' 个；EEGNet 合并三个训练随机种子，为 ', n(PC.eegnet_trials_per_person), ' 个中的 ', n(PC.eegnet_threshold_trials), ' 个）也计入。']
    : ['People losing ', thr, ' pp or more are counted from each person’s trials, as a description; a change of exactly ', thr, ' pp (', n(PC.threshold_trials), ' of ', n(PC.trials_per_person), ' trials; ', n(PC.eegnet_threshold_trials), ' of ', n(PC.eegnet_trials_per_person), ' for EEGNet, which pools three training seeds) counts.'];
  const t1Cols: Part[][] = zh
    ? [['解码器'], ['原位置'], ['偏移后'], ['变化（', level, ' 区间）'], ['判读'], ['下降至少 ', thr, ' pp 的人数，共 ', n(C.people), ' 人']]
    : [['Decoder'], ['Original'], ['Shifted'], ['Change (', level, ' interval)'], ['Reading'], ['People losing ≥', thr, ' pp, of ', n(C.people)]];

  // Table 2: the accuracies.
  const trainingOf = (d: string) => tr(label(d).training, locale);
  const row2 = (d: string, variant: string) => ({
    id: d, decoder: DEC_NAME[d][locale], href: href(d), training: trainingOf(d),
    orig: variant === 'deployed' ? pa(arm(d, 'deployed', 'ORIG').accuracy_pct) : null,
    cells: DIRS.map(g => pa(arm(d, variant, dir[g]).accuracy_pct)),
  });
  const t2 = {
    caption: (zh ? [n(C.people), ' 名被试的平均准确率，', n(C.window_s), ' 秒时间窗。'] : ['Mean accuracy over the ', n(C.people), ' people, ', n(C.window_s), '-second windows.']) as Part[],
    cols: zh ? ['解码器', '训练方式', '原位置', '向前一行', '向左一列', '向右一列'] : ['Decoder', 'Training', 'Original', 'Forward one row', 'Left one column', 'Right one column'],
    deployed: { label: zh ? '直接使用：在原位置拟合' : 'Deployed: fitted at the original positions', rows: DEC.map(d => row2(d, 'deployed')) },
    recalibrated: { label: zh ? '在偏移后的电极帽上重新校准' : 'Recalibrated on the shifted cap', rows: RECAL.map(d => row2(d, 'recalibrated')) },
  };

  // The maps.
  const maps = {
    caption: zh ? '相邻位置映射：哪些实际记录的位置替代了原来的 8 个位置。' : 'The neighbour maps: which recorded sites stand in for the eight original ones.',
    cols: zh ? ['偏移', `读取的位置（依次替代 ${C.decoding_sites.join(' ')}）`, '保留的原始位置（共 8 个）', '读数位置的平均位移'] : ['Shift', `Sites read, in the order ${C.decoding_sites.join(' ')}`, 'Original sites kept, of eight', 'Mean read-site displacement'],
    rows: X.neighbour_maps.map((m: any) => ({ id: m.id, shift: tr(m.shift, locale), reads: m.reads.join(' '), kept: n(m.sites_kept), displacement: fig(m.read_site_displacement_cm.mean, 'cm2') })),
  };

  const sensitivity: Part[] = zh
    ? ['去掉解码之前一项不看标签的通道检查所标出的三名被试（剩 ', n(SE.people), ' 人），每项主要对比的均值最多变化 ', fig(SE.max_abs_shift_of_primary_means_pp, 'num1'), ' pp，符号都不变。']
    : ['Without the three people flagged by a label-free channel check made before decoding (', n(SE.people), ' people), every primary mean moves by at most ', fig(SE.max_abs_shift_of_primary_means_pp, 'num1'), ' pp and keeps its sign.'];
  const bridges: Part[] = zh
    ? ['在原位置上，CCA（', pa(BR.cca.original_pct), '）、spectral ridge（', pa(BR.ridge.original_pct), '）与 CBraMod（', pa(BR.cbramod.original_pct), '）完全复现了已发布的 2 秒、8 电极单元格，滤波器组 CCA（', pa(BR.fbcca_original_pct), '）与其',
       { href: '/protocols/beta-8ch/#core-rows', text: '核心矩阵中的单元格' }, '相等；EEGNet 3 个训练随机种子的均值为 ', pa(BR.eegnet.three_seed_mean_pct), '，已发布的单种子单元格为 ', pa(BR.eegnet.published_one_seed_pct), '，后者在另一种设备上运行。']
    : ['At the original positions CCA (', pa(BR.cca.original_pct), '), spectral ridge (', pa(BR.ridge.original_pct), ') and CBraMod (', pa(BR.cbramod.original_pct), ') reproduce their published two-second, eight-electrode cells exactly, and filter-bank CCA (', pa(BR.fbcca_original_pct), ') equals its ',
       { href: '/protocols/beta-8ch/#core-rows', text: 'core-matrix cell' }, '; EEGNet’s mean over three training seeds is ', pa(BR.eegnet.three_seed_mean_pct), ' beside the published one-seed cell, ', pa(BR.eegnet.published_one_seed_pct), ', which ran on another device.'];

  // Secondary results (each with a nominal 95% interval): every table has four or more columns.
  const cell = (id: string): Change => changeOf(id, locale);
  const dirCols = DIRS.map(d => SHIFT_WORD[locale][d]);
  const byShift = (family: string, decs: readonly string[], names?: (d: string) => string) =>
    decs.map(d => ({ id: `${family}/${d}`, decoder: names ? names(d) : DEC_NAME[d][locale], href: href(d), cells: DIRS.map(g => cell(`${family}/${d}/${dir[g]}`)) }));
  const doseRows = (g: 'FORWARD' | 'LEFT' | 'RIGHT') => DEC.map(d => ({ id: `S4-spline/${d}/${g}`, decoder: DEC_NAME[d][locale], href: href(d), cells: [1, 2, 3].map(k => cell(`S4-spline/${d}/${g}-${k}cm`)) }));
  const cm = (i: number) => fig(X.spline.doses_cm[i], 'count');
  const doseCols = zh ? [['解码器'], [cm(0), ' cm'], [cm(1), ' cm'], [cm(2), ' cm']] as Part[][] : [['Decoder'], [cm(0), ' cm'], [cm(1), ' cm'], [cm(2), ' cm']] as Part[][];
  need(X.spline.doses_cm.join() === '1,2,3', 'spline doses of 1, 2 and 3 cm');
  const loo = DEC.map(d => ({ name: DEC_NAME[d][locale], change: changeFig(con(`S5-loo/${d}`).mean_pp) }));
  const stepR = con('S5-step-vs-nb/etrca/RIGHT'), stepL = con('S5-step-vs-nb/etrca/LEFT');
  need(stepR.mean_pp > 0 && stepL.mean_pp > 0, 'the spline at the maps’ angles gave eTRCA more than the right and left maps');
  const looText: Part[] = zh
    ? ['不做任何偏移、只用其余位置重建每个原始位置，', ...loo.flatMap((l, i) => [i ? '，' : '', l.name, ' ', l.change]), '。在相邻位置映射对应的角度上，样条插值给 eTRCA 的结果比向右的映射高 ', changeFig(stepR.mean_pp), '，向左高 ', changeFig(stepL.mean_pp), '。']
    : ['Rebuilding each original site from the other sites with no shift changes ', ...loo.flatMap((l, i) => [i ? (i === loo.length - 1 ? ' and ' : ', ') : '', l.name, ' by ', l.change]), '. At the neighbour maps’ angles the spline gave eTRCA ', changeFig(stepR.mean_pp), ' more than the right-hand map and ', changeFig(stepL.mean_pp), ' more on the left.'];
  const sec = {
    summary: zh ? ['次要结果，各带名义 ', nominal, ' 区间'] as Part[] : ['Secondary results, each with a nominal ', nominal, ' interval'] as Part[],
    intro: zh ? ['次要结果没有做多重比较校正，区间为名义水平，不作整体结论。'] : ['The secondary results carry no correction across contrasts; their intervals are nominal and support no claim across the family.'],
    cols: [pick('Decoder', '解码器'), ...dirCols],
    dropsH3: zh ? 'Spectral ridge 与 CBraMod：偏移后减原位置' : 'Spectral ridge and CBraMod: shifted minus original',
    drops: byShift('S1-drop', ['ridge', 'cbramod']),
    mismatchH3: zh ? '失配：原位置拟合的解码器直接使用减重新校准' : 'Mismatch: deployed minus recalibrated',
    mismatch: byShift('S2-mismatch', RECAL),
    refitH3: zh ? '重新校准后仍剩的损失' : 'Loss remaining after recalibrating',
    refit: byShift('S3-refit-loss', RECAL),
    recalNote: tr(CAV['recalibration-known-shift'], locale),
    splineH3: zh ? '样条插值位移：插值后的电极帽减原位置' : 'Spline doses: interpolated cap minus original',
    splineDirs: (['FORWARD', 'LEFT', 'RIGHT'] as const).map((g, i) => ({ id: g, label: SHIFT_WORD[locale][DIRS[i]], rows: doseRows(g) })),
    doseCols,
    interpolationNote: tr(CAV['interpolation'], locale),
    looText,
    oneSecondH3: zh ? [n(C.secondary_window_s), ' 秒时间窗：偏移后减原位置'] as Part[] : [n(C.secondary_window_s), '-second windows: shifted minus original'] as Part[],
    oneSecond: byShift('S6-1s-drop', ['cca', 'fbcca', 'etrca']),
    didH3: zh ? '下降幅度之差：同一偏移下，前一个解码器的变化减后一个的变化' : 'Differences in drop: the first decoder’s change minus the second’s, same shift',
    did: [['etrca', 'fbcca'], ['eegnet', 'cca']].map(([a, b]) => ({ id: `S7-did/${a}-vs-${b}`, decoder: `${DEC_NAME[a][locale]} − ${DEC_NAME[b][locale]}`, href: undefined as string | undefined, cells: DIRS.map(g => cell(`S7-did/${a}-vs-${b}/${dir[g]}`)) })),
  };
  need(X.spline.doses_cm.length === 3 && X.contrasts.filter((c: any) => c.family === 'S6-1s-drop').length === 9 && X.contrasts.filter((c: any) => c.family === 'S7-did').length === 6, 'the secondary families are all present');

  const limits = LIMIT_IDS.map(id => {
    const fig3 = id === 'template-positions'
      ? [fig(X.neighbour_maps[0].read_site_displacement_cm.mean, 'cm2'), fig(X.neighbour_maps[1].read_site_displacement_cm.mean, 'cm2'), n(X.neighbour_maps[0].sites_kept), n(X.neighbour_maps[1].sites_kept)]
      : [];
    need(X.neighbour_maps[1].read_site_displacement_cm.mean === X.neighbour_maps[2].read_site_displacement_cm.mean && X.neighbour_maps[1].sites_kept === X.neighbour_maps[2].sites_kept, 'the left and right maps are alike');
    return { id, parts: mark(tr(CAV[id], locale), fig3, `caveat ${id}`, zh && id === 'template-positions' ? ['8'] : zh && id === 'one-dataset' ? ['40'] : []) };
  });

  const terms = zh ? '冻结的 CBraMod：代码为 MIT 许可，权重按其官方模型卡为 Apache-2.0；不分发。' : 'CBraMod, frozen: code MIT, weights Apache-2.0 as its official model card states; not distributed.';
  const D = X.rights.dataset;
  return {
    eyebrow: pick('Simulated cap shift · BETA · six decoders', '模拟电极帽偏移 · BETA · 六种解码器'),
    h2: tr(X.question, locale), lede, reading,
    prespecified: zh
      ? '解码器、偏移方向、时间窗与各项对比都在得到任何偏移分数之前预先设定，并经过独立审核；一次独立审计从封存的预测重新计算了每名被试的准确率、12 项主要对比的区间以及人数统计。'
      : 'The decoders, shifts, windows and contrasts were prespecified and independently reviewed before any shifted score; an independent audit recomputed every person’s accuracy, the twelve primary intervals and the counts of people from the sealed predictions.',
    t1: { caption: t1Caption, cols: t1Cols, groups }, countsNote, t2, maps, sensitivity, bridges, sec,
    limitsH3: pick('Limits of the simulation', '模拟的局限'), limits,
    credits: {
      datasetName: D.name as string, attribution: D.attribution as string, license: { text: D.license as string, href: D.licenseUrl as string },
      consent: tr(D.consent_use, locale), repo: { text: D.repository as string, href: `https://huggingface.co/datasets/${D.repository}` },
      cbramod: terms, cbramodHref: '/methods/cbramod/', methods: X.rights.methods as string[],
      creditsH3: pick('Data and method credits', '数据与方法的来源'),
    },
    schema: X.schema_version as string,
    regions: { t1: pick('The twelve prespecified contrasts, scrolls horizontally', '12 项预先设定的对比，可横向滚动'), t2: pick('Mean accuracy by decoder and shift, scrolls horizontally', '各解码器、各偏移下的平均准确率，可横向滚动'), maps: pick('The neighbour maps, scrolls horizontally', '相邻位置映射，可横向滚动'), sec: pick('Secondary results, scrolls horizontally', '次要结果，可横向滚动') },
    method: { label: pick('Method page', '方法页') },
  };
}
export type CapShiftCopy = ReturnType<typeof capShiftCopy>;
