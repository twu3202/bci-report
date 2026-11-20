/**
 * Data and bilingual copy for /start/ and /zh/start/ ("Start here" / "新手导览").
 *
 * Every numerical reading in the illustrative IntervalPlot slices and in the
 * six "Guess then Reveal" questions is read directly from the published data
 * modules (core-matrix.ts, foundation-models.ts, eegpt-core.ts) so numbers can
 * never drift from the served JSON and CSV files.
 */
import { coreContrasts, matrixTracks, type CoreContrast, type MatrixRow } from './core-matrix';
import { eegptCells } from './eegpt-core';
import { formatFig, type Fig } from './entities';
import { fmRowsByProtocol } from './foundation-models';
import type { Locale } from './i18n';

function needTrack(id: string) {
  const t = matrixTracks.find((x) => x.id === id);
  if (!t) throw new Error(`start-page.ts: missing track ${id}`);
  return t;
}

function needRow(trackId: string, name: string): MatrixRow {
  const r = needTrack(trackId).rows.find((x) => x.name === name);
  if (!r) throw new Error(`start-page.ts: missing row ${trackId}/${name}`);
  return r;
}

function needContrast(page: string, id: string): CoreContrast {
  const c = coreContrasts(page).find((x) => x.id === id);
  if (!c) throw new Error(`start-page.ts: missing contrast ${id} on ${page}`);
  return c;
}

function needFmRow(protocol: string, modelId: string) {
  const r = fmRowsByProtocol[protocol]?.find((x) => x.model.id === modelId);
  if (!r || !r.primary || !r.interval) throw new Error(`start-page.ts: missing FM row ${protocol}/${modelId}`);
  return r;
}

const pct1 = (v: number) => `${v.toFixed(1)}%`;
const ivText = (iv: number[]) => `${iv[0].toFixed(1)}–${iv[1].toFixed(1)}%`;
const rowFig = (r: MatrixRow): Fig => ({ raw: r.y, fmt: 'pct1raw', src: r.src });

/* --- Real published slices for Section 3 (Reading a result) --------------- */

const beta8 = needTrack('beta-8ch');
const p300 = needTrack('p300-target');

export interface IllustrativeRow {
  label: string;
  note: Record<Locale, string>;
  value: number;
  interval: [number, number];
  fig: Fig;
  tone: 'rust' | 'ink' | 'olive' | 'muted';
  chance: number;
  protocol: Record<Locale, string>;
}

const betaCbramod = needRow('beta-8ch', 'CBraMod');
const betaEegnet = needRow('beta-8ch', 'EEGNet');
const betaCca = needRow('beta-8ch', 'Standard CCA');
const betaFbcca = needRow('beta-8ch', 'FBCCA');

const p300Labram = needRow('p300-target', 'LaBraM');
const p300Spec = needRow('p300-target', 'Spectral ridge');
const p300Temp = needRow('p300-target', 'Temporal ridge');
const p300Xdawn = needRow('p300-target', 'XDAWNCov+TS+LR');

export const illustrativeSlices = {
  ssvep: {
    trackId: beta8.id,
    subjects: beta8.subjects,
    chance: beta8.chanceLevel ?? 2.5,
    rows: [
      {
        label: betaCbramod.name,
        note: { en: `Frozen encoder · 95% interval ${ivText(betaCbramod.interval!)}`, zh: `冻结编码器 · 95% 区间 ${ivText(betaCbramod.interval!)}` },
        value: betaCbramod.y,
        interval: [betaCbramod.interval![0], betaCbramod.interval![1]] as [number, number],
        fig: rowFig(betaCbramod),
        tone: 'rust' as const,
        chance: beta8.chanceLevel ?? 2.5,
        protocol: { en: 'SSVEP · 8 channels (40 classes)', zh: 'SSVEP · 8 通道（40 类）' },
      },
      {
        label: betaEegnet.name,
        note: { en: `Compact model · 95% interval ${ivText(betaEegnet.interval!)}`, zh: `轻量模型 · 95% 区间 ${ivText(betaEegnet.interval!)}` },
        value: betaEegnet.y,
        interval: [betaEegnet.interval![0], betaEegnet.interval![1]] as [number, number],
        fig: rowFig(betaEegnet),
        tone: 'olive' as const,
        chance: beta8.chanceLevel ?? 2.5,
        protocol: { en: 'SSVEP · 8 channels (40 classes)', zh: 'SSVEP · 8 通道（40 类）' },
      },
      {
        label: betaCca.name,
        note: { en: `Training-free reference · 95% interval ${ivText(betaCca.interval!)}`, zh: `免训练参考 · 95% 区间 ${ivText(betaCca.interval!)}` },
        value: betaCca.y,
        interval: [betaCca.interval![0], betaCca.interval![1]] as [number, number],
        fig: rowFig(betaCca),
        tone: 'ink' as const,
        chance: beta8.chanceLevel ?? 2.5,
        protocol: { en: 'SSVEP · 8 channels (40 classes)', zh: 'SSVEP · 8 通道（40 类）' },
      },
      {
        label: betaFbcca.name,
        note: { en: `Filter-bank reference · 95% interval ${ivText(betaFbcca.interval!)}`, zh: `滤波器组参考 · 95% 区间 ${ivText(betaFbcca.interval!)}` },
        value: betaFbcca.y,
        interval: [betaFbcca.interval![0], betaFbcca.interval![1]] as [number, number],
        fig: rowFig(betaFbcca),
        tone: 'ink' as const,
        chance: beta8.chanceLevel ?? 2.5,
        protocol: { en: 'SSVEP · 8 channels (40 classes)', zh: 'SSVEP · 8 通道（40 类）' },
      },
    ] satisfies IllustrativeRow[],
  },
  p300: {
    trackId: p300.id,
    subjects: p300.subjects,
    chance: p300.chanceLevel ?? 50.0,
    rows: [
      {
        label: p300Labram.name,
        note: { en: `Frozen encoder · 95% interval ${ivText(p300Labram.interval!)}`, zh: `冻结编码器 · 95% 区间 ${ivText(p300Labram.interval!)}` },
        value: p300Labram.y,
        interval: [p300Labram.interval![0], p300Labram.interval![1]] as [number, number],
        fig: rowFig(p300Labram),
        tone: 'muted' as const,
        chance: p300.chanceLevel ?? 50.0,
        protocol: { en: 'P300 target ERP (2 classes)', zh: 'P300 目标 ERP（2 类）' },
      },
      {
        label: p300Spec.name,
        note: { en: `Band-power baseline · 95% interval ${ivText(p300Spec.interval!)}`, zh: `频带功率基线 · 95% 区间 ${ivText(p300Spec.interval!)}` },
        value: p300Spec.y,
        interval: [p300Spec.interval![0], p300Spec.interval![1]] as [number, number],
        fig: rowFig(p300Spec),
        tone: 'muted' as const,
        chance: p300.chanceLevel ?? 50.0,
        protocol: { en: 'P300 target ERP (2 classes)', zh: 'P300 目标 ERP（2 类）' },
      },
      {
        label: p300Temp.name,
        note: { en: `Time-domain baseline · 95% interval ${ivText(p300Temp.interval!)}`, zh: `时域基线 · 95% 区间 ${ivText(p300Temp.interval!)}` },
        value: p300Temp.y,
        interval: [p300Temp.interval![0], p300Temp.interval![1]] as [number, number],
        fig: rowFig(p300Temp),
        tone: 'ink' as const,
        chance: p300.chanceLevel ?? 50.0,
        protocol: { en: 'P300 target ERP (2 classes)', zh: 'P300 目标 ERP（2 类）' },
      },
      {
        label: p300Xdawn.name,
        note: { en: `xDAWN + Riemannian · 95% interval ${ivText(p300Xdawn.interval!)}`, zh: `xDAWN + 黎曼几何 · 95% 区间 ${ivText(p300Xdawn.interval!)}` },
        value: p300Xdawn.y,
        interval: [p300Xdawn.interval![0], p300Xdawn.interval![1]] as [number, number],
        fig: rowFig(p300Xdawn),
        tone: 'rust' as const,
        chance: p300.chanceLevel ?? 50.0,
        protocol: { en: 'P300 target ERP (2 classes)', zh: 'P300 目标 ERP（2 类）' },
      },
    ] satisfies IllustrativeRow[],
  },
};

/* --- Six "Guess then Reveal" questions derived from real published data --- */

export interface QuizChoice {
  id: string;
  key: 'A' | 'B' | 'C';
  label: Record<Locale, string>;
}

export interface QuizQuestion {
  id: string;
  tag: Record<Locale, string>;
  prompt: Record<Locale, string>;
  choices: QuizChoice[];
  publishedChoiceId: string;
  figureLine: Record<Locale, string>;
  takeaway: Record<Locale, string>;
  linkLabel: Record<Locale, string>;
  href: string;
}

const c1 = needContrast('/protocols/beta-8ch/', 'E1/C1');
const c1Gov = c1.intervals.find((i) => i.governs) ?? c1.intervals[0];

const sleepSpec = needRow('sleep-scalp', 'Spectral ridge');
const sleepLabram = needRow('sleep-scalp', 'LaBraM');
const sleepSteegLarge = needFmRow('sleep-scalp', 'steegformer-large');
const sleepEegpt = eegptCells['sleep-scalp'];

const miEegnet = needRow('mi-rest', 'EEGNet');
const miWidth = miEegnet.interval![1] - miEegnet.interval![0];

const p3 = needContrast('/protocols/p300-target/', 'E5/P3');
const p3Gov = p3.intervals.find((i) => i.governs) ?? p3.intervals[0];

const idleEegnet = needRow('idle', 'EEGNet');
const idleShallow = needRow('idle', 'ShallowFBCSPNet');

const beta4Fbcca = needRow('beta-4ch', 'FBCCA');
const beta4Eegnet = needRow('beta-4ch', 'EEGNet');
const c4 = needContrast('/protocols/beta-4ch/', 'E1/C4');
const c4Gov = c4.intervals.find((i) => i.governs) ?? c4.intervals[0];

export const startQuizQuestions: QuizQuestion[] = [
  {
    id: 'q-ssvep-fbcca',
    tag: { en: '40-class SSVEP · 70 people', zh: '40 类 SSVEP · 70 名被试' },
    prompt: {
      en: 'On 40-class SSVEP with 8 posterior electrodes, does the paired interval of FBCCA minus Standard CCA sit above zero?',
      zh: '在 8 个后部电极的 40 类 SSVEP 上，FBCCA 减去 Standard CCA 的配对差值区间是否完全位于零以上？',
    },
    choices: [
      { id: 'above', key: 'A', label: { en: 'Yes — the adjusted interval sits cleanly above zero', zh: '是的——校正后区间完全位于零以上' } },
      { id: 'includes', key: 'B', label: { en: 'No — the interval crosses zero, so the difference is unresolved', zh: '不是——区间跨越零，差异未定' } },
      { id: 'below', key: 'C', label: { en: 'No — Standard CCA stays higher than FBCCA', zh: '不是——Standard CCA 保持高于 FBCCA' } },
    ],
    publishedChoiceId: 'above',
    figureLine: {
      en: `FBCCA ${pct1(betaFbcca.y)} vs. Standard CCA ${pct1(betaCca.y)} · paired mean ${formatFig(c1.mean)} (98.75% interval +${formatFig(c1Gov.lo)} to +${formatFig(c1Gov.hi)} pp)`,
      zh: `FBCCA ${pct1(betaFbcca.y)} 对 Standard CCA ${pct1(betaCca.y)} · 配对均值 ${formatFig(c1.mean)}（98.75% 区间 +${formatFig(c1Gov.lo)} 至 +${formatFig(c1Gov.hi)} pp）`,
    },
    takeaway: {
      en: 'Weighting multiple harmonic sub-bands separates FBCCA from single-band CCA across the 70-person cohort, while neither method requires training data.',
      zh: '对多个谐波子带加权融合，使 FBCCA 在 70 名被试队列上与单频带 CCA 明显分开，且两种方法都无需训练数据。',
    },
    linkLabel: { en: 'Inspect SSVEP · 8 channels protocol →', zh: '查看 SSVEP · 8 通道协议 →' },
    href: '/protocols/beta-8ch/',
  },
  {
    id: 'q-sleep-frozen',
    tag: { en: '5-stage sleep · 20 people', zh: '五期睡眠分期 · 20 名被试' },
    prompt: {
      en: 'On five-stage sleep staging (chance 20%), does every frozen foundation encoder separate above classical Spectral ridge?',
      zh: '在五期睡眠分期（随机水平 20%）上，是不是所有冻结基础模型编码器都与经典的 Spectral ridge 分开且高于它？',
    },
    choices: [
      { id: 'all', key: 'A', label: { en: 'Yes — every frozen foundation encoder sits above Spectral ridge', zh: '是的——每个冻结基础模型编码器都高于 Spectral ridge' } },
      { id: 'mixed', key: 'B', label: { en: 'No — results split by encoder: some separate above it, others overlap or sit below', zh: '不是——不同编码器分化明显：一部分区间分开并高于它，另一部分重叠或更低' } },
      { id: 'none', key: 'C', label: { en: 'No — Spectral ridge sits above every frozen encoder', zh: '不是——Spectral ridge 高于所有冻结编码器' } },
    ],
    publishedChoiceId: 'mixed',
    figureLine: {
      en: `Spectral ridge ${pct1(sleepSpec.y)} (${ivText(sleepSpec.interval!)}) · LaBraM ${pct1(sleepLabram.y)} (${ivText(sleepLabram.interval!)}) · ST-EEGFormer Large ${formatFig(sleepSteegLarge.primary!)} (${formatFig(sleepSteegLarge.interval![0])}–${formatFig(sleepSteegLarge.interval![1])}) · EEGPT ${formatFig(sleepEegpt.primary!)}`,
      zh: `Spectral ridge ${pct1(sleepSpec.y)}（${ivText(sleepSpec.interval!)}）· LaBraM ${pct1(sleepLabram.y)}（${ivText(sleepLabram.interval!)}）· ST-EEGFormer Large ${formatFig(sleepSteegLarge.primary!)}（${formatFig(sleepSteegLarge.interval![0])}–${formatFig(sleepSteegLarge.interval![1])}）· EEGPT ${formatFig(sleepEegpt.primary!)}`,
    },
    takeaway: {
      en: 'Foundation models do not act as a single monolith: some checkpoints overlap a fast spectral baseline while others separate above it under the same frozen ridge head.',
      zh: '基础模型并非铁板一块：在相同的冻结岭回归分类头下，部分检查点与快速频谱基线区间重叠，另一些则清晰分开。',
    },
    linkLabel: { en: 'Inspect sleep staging protocol →', zh: '查看睡眠分期协议 →' },
    href: '/protocols/sleep-scalp/',
  },
  {
    id: 'q-mi-interval',
    tag: { en: 'Motor imagery · 10 people', zh: '运动想象 · 10 名被试' },
    prompt: {
      en: 'On 2-class motor imagery vs. rest with 10 participants, roughly how wide is EEGNet’s descriptive 95% participant-bootstrap interval?',
      zh: '在只有 10 名被试的二分类运动想象与静息任务上，EEGNet 的描述性 95% 被试自助重采样区间大约有多宽？',
    },
    choices: [
      { id: 'narrow', key: 'A', label: { en: 'Narrow — roughly 1 to 2 percentage points wide', zh: '很窄——大约 1 到 2 pp 宽' } },
      { id: 'wide', key: 'B', label: { en: 'Wide — more than 11 percentage points across the 10 people', zh: '很宽——在 10 名被试上超过 11 pp' } },
      { id: 'zero', key: 'C', label: { en: 'Zero width — a fixed random seed has no interval', zh: '宽度为零——固定随机种子没有区间' } },
    ],
    publishedChoiceId: 'wide',
    figureLine: {
      en: `EEGNet ${pct1(miEegnet.y)} · 95% interval ${ivText(miEegnet.interval!)} (width ${miWidth.toFixed(1)} pp across ${miEegnet.subjects} people)`,
      zh: `EEGNet ${pct1(miEegnet.y)} · 95% 区间 ${ivText(miEegnet.interval!)}（${miEegnet.subjects} 名被试上的宽度为 ${miWidth.toFixed(1)} pp）`,
    },
    takeaway: {
      en: 'On small cohorts, person-to-person spread spans over ten percentage points, so tiny differences in point estimates cannot be over-interpreted.',
      zh: '在小样本队列中，个体差异可跨越十余 pp，因此不能过度解读点估计之间微小差别的含义。',
    },
    linkLabel: { en: 'Inspect motor imagery & rest protocol →', zh: '查看运动想象与静息协议 →' },
    href: '/protocols/mi-rest/',
  },
  {
    id: 'q-p300-xdawn',
    tag: { en: 'P300 target ERP · 21 people', zh: 'P300 目标 ERP · 21 名被试' },
    prompt: {
      en: 'On 2-class P300 target ERP (chance 50%), does XDAWNCov+TS+LR separate from Spectral ridge?',
      zh: '在二分类 P300 目标 ERP（随机水平 50%）上，XDAWNCov+TS+LR 是否与 Spectral ridge 清晰分开？',
    },
    choices: [
      { id: 'yes', key: 'A', label: { en: 'Yes — time-locked xDAWN filtering separates cleanly above Spectral ridge', zh: '是的——面向锁时波形的 xDAWN 滤波明显高于 Spectral ridge' } },
      { id: 'tie', key: 'B', label: { en: 'No — band power captures P300 just as well', zh: '不是——频带功率同样能捕捉 P300' } },
      { id: 'spec', key: 'C', label: { en: 'No — Spectral ridge sits higher than XDAWNCov+TS+LR', zh: '不是——Spectral ridge 高于 XDAWNCov+TS+LR' } },
    ],
    publishedChoiceId: 'yes',
    figureLine: {
      en: `XDAWNCov+TS+LR ${pct1(p300Xdawn.y)} vs. Spectral ridge ${pct1(p300Spec.y)} · paired mean ${formatFig(p3.mean)} (98.75% interval +${formatFig(p3Gov.lo)} to +${formatFig(p3Gov.hi)} pp)`,
      zh: `XDAWNCov+TS+LR ${pct1(p300Xdawn.y)} 对 Spectral ridge ${pct1(p300Spec.y)} · 配对均值 ${formatFig(p3.mean)}（98.75% 区间 +${formatFig(p3Gov.lo)} 至 +${formatFig(p3Gov.hi)} pp）`,
    },
    takeaway: {
      en: 'P300 is a brief time-locked deflection rather than a steady spectral oscillation; Spectral ridge sits right on the 50% chance line while xDAWN extracts the evoked response.',
      zh: 'P300 是短促的锁时电压偏转而非稳态节律；Spectral ridge 贴近 50% 随机水平，而 xDAWN 专门增强诱发响应。',
    },
    linkLabel: { en: 'Inspect P300 target ERP protocol →', zh: '查看 P300 目标 ERP 协议 →' },
    href: '/protocols/p300-target/',
  },
  {
    id: 'q-idle-tradeoff',
    tag: { en: 'Idle & command · 4-person pilot', zh: '空闲与指令 · 4 人试点' },
    prompt: {
      en: 'On the cue-gated idle protocol, EEGNet recorded 0.0% idle false activations. Why is that single number misleading on its own?',
      zh: '在提示同步的空闲协议上，EEGNet 的空闲误触发率为 0.0%。为什么单看这一个数字会产生误导？',
    },
    choices: [
      { id: 'silent', key: 'A', label: { en: 'Its command detection was only 1.7% — it almost always abstained', zh: '它的指令检出率只有 1.7%——几乎始终拒识' } },
      { id: 'no-idle', key: 'B', label: { en: 'The protocol contained no idle trials to trigger on', zh: '该协议里没有可供触发的空闲试次' } },
      { id: 'forty', key: 'C', label: { en: 'Idle protocols have 40 classes so 0.0% is chance', zh: '空闲协议有 40 个类别，所以 0.0% 就是随机水平' } },
    ],
    publishedChoiceId: 'silent',
    figureLine: {
      en: `EEGNet: ${pct1(idleEegnet.y)} command detection at ${pct1(idleEegnet.x)} idle false activation · ShallowFBCSPNet: ${pct1(idleShallow.y)} detection at ${pct1(idleShallow.x)} false activation`,
      zh: `EEGNet：指令检出率 ${pct1(idleEegnet.y)}，空闲误触发率 ${pct1(idleEegnet.x)} · ShallowFBCSPNet：检出率 ${pct1(idleShallow.y)}，误触发率 ${pct1(idleShallow.x)}`,
    },
    takeaway: {
      en: 'A silent decoder never fires falsely, but never executes commands either — idle safety and command detection must always be read as a pair.',
      zh: '沉默的解码器不会误触发，但也几乎不执行指令——空闲安全与指令检出率必须成对阅读。',
    },
    linkLabel: { en: 'Inspect idle & command protocol →', zh: '查看空闲与指令协议 →' },
    href: '/protocols/idle/',
  },
  {
    id: 'q-beta-4ch',
    tag: { en: 'Montage reduction · 8 ch → 4 ch', zh: '电极缩减 · 8 通道 → 4 通道' },
    prompt: {
      en: 'When posterior EEG coverage on 40-class SSVEP drops from 8 channels to 4 channels on the same 70 people, what happens to FBCCA and EEGNet?',
      zh: '在同一批 70 名被试的 40 类 SSVEP 上，后部电极从 8 通道减到 4 通道后，FBCCA 与 EEGNet 会发生什么变化？',
    },
    choices: [
      { id: 'flat', key: 'A', label: { en: 'Both stay unchanged — 4 channels carry identical spatial information', zh: '两者保持不变——4 通道携带完全相同的空间信息' } },
      { id: 'both-drop', key: 'B', label: { en: 'Both decline, and FBCCA stays separated well above EEGNet', zh: '两者均下降，且 FBCCA 仍明显高于 EEGNet' } },
      { id: 'flip', key: 'C', label: { en: 'EEGNet overtakes FBCCA once channel count halves', zh: '通道数减半后，EEGNet 反超 FBCCA' } },
    ],
    publishedChoiceId: 'both-drop',
    figureLine: {
      en: `FBCCA ${pct1(betaFbcca.y)} → ${pct1(beta4Fbcca.y)} · EEGNet ${pct1(betaEegnet.y)} → ${pct1(beta4Eegnet.y)} · 4-ch paired difference ${formatFig(c4.mean)} (98.75% interval +${formatFig(c4Gov.lo)} to +${formatFig(c4Gov.hi)} pp)`,
      zh: `FBCCA ${pct1(betaFbcca.y)} → ${pct1(beta4Fbcca.y)} · EEGNet ${pct1(betaEegnet.y)} → ${pct1(beta4Eegnet.y)} · 4 通道配对差值 ${formatFig(c4.mean)}（98.75% 区间 +${formatFig(c4Gov.lo)} 至 +${formatFig(c4Gov.hi)} pp）`,
    },
    takeaway: {
      en: 'Cutting posterior electrodes in half lowers accuracy across methods, yet the training-free filter-bank structure still preserves strong frequency separation.',
      zh: '后部电极减半会拉低各方法的准确率，但免训练滤波器组结构依然保持清晰的频率分辨能力。',
    },
    linkLabel: { en: 'Inspect SSVEP · 4 channels protocol →', zh: '查看 SSVEP · 4 通道协议 →' },
    href: '/protocols/beta-4ch/',
  },
];

/* --- Editorial copy for the 5 sections of /start/ ------------------------- */

export const startPageCopy = {
  en: {
    docTitle: 'Start here: how to read EEG decoding results',
    eyebrow: 'Start here',
    h1: 'How to read EEG decoding results',
    dek: 'A five-minute field guide to scalp EEG tasks, fixed protocols, chance levels, and descriptive intervals — paired with six interactive checks drawn straight from published runs.',
    toc: [
      { id: 'what-it-checks', step: '01', label: 'What EEG decoding checks' },
      { id: 'fixed-protocol', step: '02', label: 'Fixed protocols' },
      { id: 'reading-a-result', step: '03', label: 'Chance & 95% intervals' },
      { id: 'check-your-intuition', step: '04', label: 'Six data checks' },
      { id: 'no-overall-score', step: '05', label: 'Why no overall score' },
      { id: 'where-next', step: '06', label: 'Where to go next' },
    ],
    s1: {
      eyebrow: '01 · Signals & scope',
      h2: 'What EEG decoding is, and what this site checks',
      p1: 'Electroencephalography (EEG) records tiny electrical voltage changes across sensors placed on the scalp. A brain–computer interface (BCI) turns those noisy waveforms into discrete selections or state estimates — such as choosing a flickering target on a screen, detecting a rare flash, distinguishing imagined hand movement from rest, or scoring sleep stages.',
      p2: 'BCI Report runs classical signal-processing methods, compact neural networks, and frozen or adapted foundation encoders offline on public datasets under audited recipes. Every figure is aggregate cohort-level evidence: this site never performs live EEG inference, never publishes individual-person scores, and makes no clinical or diagnostic claim.',
      paradigms: [
        {
          id: 'ssvep',
          tag: 'Visual frequency',
          title: 'SSVEP',
          body: 'Steady-state visual evoked potentials track flickering visual targets at distinct frequencies over posterior scalp sites.',
          meta: '40 targets · 2.5% chance',
        },
        {
          id: 'erp',
          tag: 'Time-locked wave',
          title: 'P300 / ERP',
          body: 'Event-related potentials are brief voltage deflections ~300 ms after a rare or attended visual or semantic target.',
          meta: '2 classes · 50.0% chance',
        },
        {
          id: 'mi',
          tag: 'Sensorimotor rhythm',
          title: 'Motor imagery',
          body: 'Imagining a limb movement without moving shifts mu and beta power over motor cortex, though patterns vary widely across people.',
          meta: '2 classes · 50.0% chance',
        },
        {
          id: 'sleep',
          tag: 'Overnight frames',
          title: 'Sleep staging',
          body: 'Scoring 30-second overnight windows into five sleep stages (Wake, N1, N2, N3, REM) where rare stages matter as much as common ones.',
          meta: '5 stages · 20.0% chance',
        },
      ],
    },
    s2: {
      eyebrow: '02 · Comparability',
      h2: 'How a fixed protocol works',
      p1: 'Two papers both labeled “motor imagery” or “sleep staging” are rarely interchangeable. Changing the dataset, electrode layout, window length, or split rule can swing accuracy by twenty percentage points even for the exact same code.',
      p2: 'Every core benchmark table on BCI Report therefore locks four ingredients into a fixed protocol before any method runs:',
      pillars: [
        {
          num: '01',
          title: 'Cohort',
          body: 'Exact dataset version and participant count — from a 4-person idle pilot to 70 people on BETA SSVEP.',
        },
        {
          num: '02',
          title: 'Electrode montage',
          body: 'Fixed channel set and scalp layout (for instance, 8 vs. 4 posterior electrodes on BETA, or 6 scalp derivations on sleep).',
        },
        {
          num: '03',
          title: 'Participant-disjoint split',
          body: 'All recordings from one person stay together on one side of a fold, testing transfer to unseen people rather than memorizing one person’s baseline.',
        },
        {
          num: '04',
          title: 'Locked recipe',
          body: 'Identical windowing, preprocessing, training budget, and metric across every method compared inside that column.',
        },
      ],
    },
    s3: {
      eyebrow: '03 · Reading a number',
      h2: 'Always read chance level and the 95% interval together',
      p1: 'A percentage on its own tells you very little. A 33.7% score on a 40-class SSVEP task sits more than 31 percentage points above its 2.5% chance line, whereas 51.0% on a 2-class P300 task sits right on its 50.0% chance line.',
      p2: 'Beside every point estimate, BCI Report prints a descriptive 95% participant-bootstrap interval showing how much scores vary across the held-out people in that cohort. Compare the two real published slices below:',
      ssvepTitle: '40-class SSVEP (BETA · 8 ch · 70 people)',
      ssvepChanceBadge: 'Chance 2.5%',
      ssvepCaption: 'Published core-matrix rows on beta-8ch.',
      ssvepLegend: 'Dashed line = 2.5% uniform chance; bar = descriptive 95% participant-bootstrap interval.',
      ssvepTakeaway: 'Even the 33.7% row (CBraMod) stands more than 30 percentage points clear of uniform guessing across 40 targets.',
      p300Title: '2-class P300 target ERP (21 people)',
      p300ChanceBadge: 'Chance 50.0%',
      p300Caption: 'Published core-matrix rows on p300-target.',
      p300Legend: 'Dashed line = 50.0% uniform chance; bar = descriptive 95% participant-bootstrap interval.',
      p300Takeaway: 'Spectral ridge prints 51.0% — a larger raw number than 33.7% above — yet its 95% interval (49.6–52.4%) crosses the 50% chance line.',
      tableCaption: 'Published values shown in the two illustrative plots above.',
      tableCols: ['Protocol', 'Method', 'Balanced accuracy', 'Descriptive 95% interval', 'Chance level'],
    },
    s4: {
      eyebrow: '04 · Interactive check',
      h2: 'Guess then reveal: six checks from published results',
      p1: 'Before looking at the full matrices, test your intuition on six real findings from our published runs. Pick an answer to reveal the exact figures and protocol link — there is no timer and no score tally.',
      showResult: 'Show published result',
      matchesLabel: 'Matches published result',
      publishedLabel: 'Published result',
    },
    s5: {
      eyebrow: '05 · No single number',
      h2: 'Why there is no overall score',
      p1: 'Different EEG paradigms obey different physics: frequency-locked visual responses (SSVEP), brief time-locked peaks (P300), slow spectral shifts (sleep staging), and idle false-activation trade-offs do not share one scale. Averaging them into a composite leaderboard number would erase which methods succeed on which signal.',
      p2: 'Instead of collapsing protocols, inspect how methods cluster across tasks on the interactive 2D Method Map and Protocol Agreement view, or compare all frozen foundation encoders side by side across the eight core protocols.',
      exploreCta: 'Open the 2D Method Map & Protocol Agreement →',
      fmCta: 'View the Foundation-Encoder Overview →',
    },
    s6: {
      eyebrow: '06 · Next steps',
      h2: 'Where to go next',
      routes: [
        {
          kicker: 'Visual comparison',
          title: 'Explore the 2D Method Map',
          body: 'Plot method profiles across protocols, inspect where protocols agree or diverge, and compare any two methods side by side.',
          cta: 'Open Explore →',
          href: '/explore/',
        },
        {
          kicker: 'Evidence by question',
          title: 'Browse the 17 Questions',
          body: 'Read focused answers on dry vs. wet sensors, VR transfer, calibration budgets, model adaptation, pretraining controls, and dataset audits.',
          cta: 'Browse Questions →',
          href: '/topics/',
        },
        {
          kicker: 'Full provenance',
          title: 'Check the Open Register',
          body: 'Search every EEG dataset and model tracked by BCI Report, see its step on the 5-step verification ladder, and inspect recorded terms.',
          cta: 'Open Dataset Register →',
          href: '/datasets/register/',
        },
      ],
      glossaryPrompt: 'Looking for a definition? Browse all 36 terms in the bilingual Glossary →',
    },
  },
  zh: {
    docTitle: '新手导览：如何读懂 EEG 解码结果',
    eyebrow: '新手导览',
    h1: '如何读懂 EEG 解码结果',
    dek: '五分钟入门指南：头皮 EEG 任务、固定协议、随机水平与描述性区间，并附六道直接取自已发布数据的互动检验。',
    toc: [
      { id: 'what-it-checks', step: '01', label: '本站测什么' },
      { id: 'fixed-protocol', step: '02', label: '固定协议' },
      { id: 'reading-a-result', step: '03', label: '随机水平与区间' },
      { id: 'check-your-intuition', step: '04', label: '六道数据检验' },
      { id: 'no-overall-score', step: '05', label: '为何没有总分' },
      { id: 'where-next', step: '06', label: '下一步去哪' },
    ],
    s1: {
      eyebrow: '01 · 信号与范围',
      h2: '什么是 EEG 解码，本站检验什么',
      p1: '脑电图（EEG）通过头皮表面的电极记录微伏级的电势波动。脑机接口（BCI）将这些混杂噪声的波形转化为离散选择或状态判断——例如识别正在注视的闪烁目标、检测罕见视觉闪光、区分运动想象与静息，或划分整夜睡眠阶段。',
      p2: 'BCI Report 在公开数据集上按经过审计的固定配方离线运行经典信号处理方法、轻量神经网络以及冻结或适配后的基础模型编码器。所有结果均为队列层面的聚合统计：本站不做实时 EEG 推理，不发布单个被试分数，也不提供任何临床或诊断结论。',
      paradigms: [
        {
          id: 'ssvep',
          tag: '视觉闪烁频率',
          title: 'SSVEP',
          body: '稳态视觉诱发电位通过枕叶后部电极捕捉注视不同闪烁频率目标时产生的锁相响应。',
          meta: '40 目标 · 随机水平 2.5%',
        },
        {
          id: 'erp',
          tag: '锁时诱发波形',
          title: 'P300 / ERP',
          body: '事件相关电位是在罕见或受注意的视觉或语义目标出现后约 300 毫秒出现的短促电压偏转。',
          meta: '2 分类 · 随机水平 50.0%',
        },
        {
          id: 'mi',
          tag: '感觉运动节律',
          title: '运动想象',
          body: '在不动肢体的前提下想象手部动作，改变运动皮层 mu/beta 频带功率，但个体差异明显。',
          meta: '2 分类 · 随机水平 50.0%',
        },
        {
          id: 'sleep',
          tag: '整夜 30 秒数据帧',
          title: '睡眠分期',
          body: '将整夜连续 30 秒数据帧划分为清醒、N1、N2、N3、REM 五期，罕见阶段与常见阶段同等重要。',
          meta: '5 阶段 · 随机水平 20.0%',
        },
      ],
    },
    s2: {
      eyebrow: '02 · 可比性前提',
      h2: '固定协议是如何工作的',
      p1: '两篇同样写着“运动想象”或“睡眠分期”的研究，分数几乎不能直接互换。哪怕代码完全不变，只要换了数据集、电极布局、时间窗长度或划分方式，准确率就可能波动二十余 pp（百分点）。',
      p2: '因此，BCI Report 上每一列核心评测在运行任何方法之前，都会把四个要素锁死在一个固定协议中：',
      pillars: [
        {
          num: '01',
          title: '被试队列',
          body: '锁定数据集版本与被试人数——从 4 人的空闲试点到 BETA SSVEP 的 70 名被试。',
        },
        {
          num: '02',
          title: '电极布局',
          body: '固定通道集合与头皮位置（例如 BETA 上的 8 通道与 4 通道后部电极，或睡眠分期的 6 导联）。',
        },
        {
          num: '03',
          title: '被试不重叠划分',
          body: '同一名被试的全部记录必须同处训练折或测试折一侧，检验向未见过被试的迁移，而非记住某人的基线。',
        },
        {
          num: '04',
          title: '固定配方',
          body: '同一列内所有方法共用完全相同的时间窗、预处理、训练预算与评价指标。',
        },
      ],
    },
    s3: {
      eyebrow: '03 · 读懂数字',
      h2: '把随机水平和描述性 95% 区间放在一起读',
      p1: '离开随机水平，单个百分数几乎没有意义。40 类 SSVEP 上的 33.7% 高出 2.5% 随机水平超过 31 pp，而 2 分类 P300 上的 51.0% 却几乎贴在 50.0% 随机线上。',
      p2: '在每个点估计旁，BCI Report 都会附带基于留出被试自助重采样的描述性 95% 区间，展示个体间的波动幅度。对照下面两组来自本站已发布数据的实测切片：',
      ssvepTitle: '40 类 SSVEP（BETA · 8 通道 · 70 名被试）',
      ssvepChanceBadge: '随机水平 2.5%',
      ssvepCaption: 'beta-8ch 协议上的已发布核心矩阵各行。',
      ssvepLegend: '虚线 = 2.5% 随机水平；横线 = 描述性 95% 被试自助重采样区间。',
      ssvepTakeaway: '即使是 33.7% 这一行（CBraMod），也高出 40 目标均匀猜测超过 30 pp。',
      p300Title: '2 分类 P300 目标 ERP（21 名被试）',
      p300ChanceBadge: '随机水平 50.0%',
      p300Caption: 'p300-target 协议上的已发布核心矩阵各行。',
      p300Legend: '虚线 = 50.0% 随机水平；横线 = 描述性 95% 被试自助重采样区间。',
      p300Takeaway: 'Spectral ridge 为 51.0%——数字本身大于上面的 33.7%——但其 95% 区间（49.6–52.4%）跨越了 50% 随机线。',
      tableCaption: '上方两组示例图所对应的已发布数值。',
      tableCols: ['协议', '方法', '平衡准确率', '描述性 95% 区间', '随机水平'],
    },
    s4: {
      eyebrow: '04 · 互动检验',
      h2: '先猜再看：六道来自已发布结果的检验',
      p1: '在深入完整矩阵之前，用六道来自真实已发布数据的题目检验直觉。点击任意选项即可展开实测数字与协议页面链接——不计时，也不计分。',
      showResult: '查看已发布结果',
      matchesLabel: '与已发布结果一致',
      publishedLabel: '已发布结果',
    },
    s5: {
      eyebrow: '05 · 不设总分',
      h2: '为什么没有跨任务总分',
      p1: '不同 EEG 范式遵循不同的信号物理机制：锁频视觉响应（SSVEP）、短促锁时波峰（P300）、整夜频谱节律（睡眠分期）以及空闲误触发权衡，彼此不在同一标尺上。把它们平均成一个总分，只会掩盖各类方法在具体信号上的真实表现。',
      p2: '你可以直接在交互式二维方法图谱与协议一致性视图中观察各方法的分布，或在基础模型编码器总览中跨 8 个核心协议横向对照全部冻结编码器。',
      exploreCta: '打开二维方法图谱与协议一致性 →',
      fmCta: '查看基础模型编码器总览 →',
    },
    s6: {
      eyebrow: '06 · 继续探索',
      h2: '下一步去哪里',
      routes: [
        {
          kicker: '交互图谱',
          title: '探索二维方法图谱',
          body: '跨协议观察方法分布、查看协议之间的一致与分歧，并任选两种方法并排对比。',
          cta: '进入图谱 →',
          href: '/explore/',
        },
        {
          kicker: '按问题查证据',
          title: '浏览 17 个专题问题',
          body: '查看关于干湿电极、VR 迁移、校准预算、模型适配、预训练对照与数据质量核查的实证回答。',
          cta: '浏览全部问题 →',
          href: '/topics/',
        },
        {
          kicker: '完整溯源',
          title: '检索开放登记册',
          body: '按名称搜索本站追踪的所有 EEG 数据集与模型，查看各自在五步核验阶梯上的进度与条款记录。',
          cta: '打开数据集登记册 →',
          href: '/datasets/register/',
        },
      ],
      glossaryPrompt: '想查某个术语的定义？浏览包含 36 条中英词条的术语表 →',
    },
  },
} satisfies Record<Locale, unknown>;
