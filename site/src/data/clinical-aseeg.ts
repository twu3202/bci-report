/**
 * ASEEG on the clinical-groups page (owner decision D52, release clinical-aseeg-update-20261106): a section with its
 * own question after the IESSEEG section, whose heading, short answer, description and card keep the Parkinson's
 * comparison's wording (D13). Seven arms in three blocks: four on the eyes-closed recordings (a comparator given only
 * age and sex, EEG spectra, EEG spectra with age and sex, EEG spectra after age-and-sex residualisation), frozen
 * CBraMod read by the same probe, and two on the eyes-open recordings of the same people. Six paired contrasts, each
 * with its descriptive interval. Balanced accuracy is the primary metric; AUROC sits beside it for every arm.
 *
 * Read from the served file and nothing else (clinical-aseeg-update.json). Every figure is a `Fig` naming that file,
 * printed with data-fig and re-read by the checks; prose figures are marked by `mark`, which refuses a number the file
 * does not hold. The English of the export's sentences prints as released; their Chinese is keyed by that English
 * (`ZH`), so a changed export without a matching translation fails the build, and a translation must carry exactly its
 * English's digits. The facts every sentence rests on are guarded below, and the build stops when the file no longer
 * supports them.
 *
 * Rules carried from the release review and the owner decisions: the comparator is labelled "Only age and sex" and
 * the page's own prose never uses the two refused phrasings of it; the internal arm of the original run is not in the
 * export and nothing here names it; the eyes-open recordings are the same people, so they are not a replication; the
 * interval of a contrast is descriptive and its reading is the export's; the clinical page's medical disclaimer is
 * reused; the data descriptor is CC BY-NC-ND 4.0, so only short quotes appear; CBraMod is cited from its arXiv paper;
 * nothing refers to a conference submission.
 */
import as from './clinical-aseeg-update.json';
import clinical from './clinical-update.json';
import { formatFig, type Fig, type Fmt } from './entities';
import type { Locale } from './i18n';

export const AS_FILE = 'clinical-aseeg-update.json';
export const AS_PATH = `/data/${AS_FILE}`;
const X = as as any;
type Part = string | Fig;

const need = (ok: unknown, what: string) => { if (!ok) throw new Error(`clinical-aseeg.ts: the copy says ${what}`); };
export const fig = (raw: number, fmt: Fmt = 'count'): Fig => ({ raw, fmt, src: AS_FILE });
const n = (raw: number) => fig(raw, 'count');
const ba = (raw: number) => fig(raw, 'pct2');
const au = (raw: number) => fig(raw, 'auc3');
const pp = (raw: number) => fig(raw, 'pp2');
const sg = (raw: number) => fig(raw, 'sgn2');

/**
 * Text with its numbers marked: every number in it must print as one of `figs` (by its printed form), and becomes that
 * Fig. A number glued to a letter or hyphen (L2, SHA-256) is part of a word and is left alone.
 */
export function mark(text: string, figs: Fig[], where: string): Part[] {
  const byText = new Map<string, Fig>();
  for (const f of figs) {
    const t = formatFig(f), prev = byText.get(t);
    need(!prev || prev.raw === f.raw, `${where}: "${t}" prints two different values`);
    byText.set(t, f);
  }
  const out: Part[] = [];
  let at = 0;
  for (const m of text.matchAll(/(?<![\w.\-])\d(?:\d|,(?=\d{3}))*(?:\.\d+)?%?(?![\w\-])/g)) {
    const f = byText.get(m[0]);
    need(f, `${where}: "${m[0]}" is a figure of ${AS_FILE}`);
    if (m.index! > at) out.push(text.slice(at, m.index));
    out.push(f!);
    at = m.index! + m[0].length;
  }
  if (at < text.length) out.push(text.slice(at));
  return out;
}

// --- The export, and the facts the section rests on. ---------------------------------------------------------------
const CO = X.cohorts, EC = CO.eyes_closed, EO = CO.eyes_open, SI = X.signals, FE = X.features, PR = X.probe, SP = X.split, UN = X.uncertainty, DS = X.dataset, RT = X.rights, CB = X.cbramod;
need(X.schema_version === 'bci-report-clinical-aseeg-update-v1' && X.release_id === 'clinical-aseeg-update-20261106', 'the served file is the ASEEG release');
need(X.placement.page === '/topics/clinical-groups/' && X.placement.section === 'aseeg' && X.placement.after === 'iesseeg'
  && X.placement.subsections.join() === 'aseeg-eyes-closed,aseeg-cbramod,aseeg-eyes-open' && X.placement.leaderboard === false && X.placement.dataset_page === false,
  'a section of the clinical-groups page after the IESSEEG section, with no leaderboard and no dataset page');
need(X.counts.new_canonical_datasets === 0 && X.counts.new_dataset_pages === 0 && X.counts.new_model_identity === false, 'no count changes');
need(X.medical_disclaimer === true && X.medical_disclaimer_wording.file === 'clinical-update.json' && X.medical_disclaimer_wording.field === 'medical_disclaimer'
  && typeof (clinical as any).medical_disclaimer === 'string', 'the clinical page\'s medical disclaimer applies, in its own wording');
export const AS_ANCHORS = { section: X.placement.section as string, ec: 'aseeg-eyes-closed', cb: 'aseeg-cbramod', eo: 'aseeg-eyes-open' } as const;
need(AS_ANCHORS.ec === X.placement.subsections[0] && AS_ANCHORS.cb === X.placement.subsections[1] && AS_ANCHORS.eo === X.placement.subsections[2], 'the three anchors');
// The cohorts: 101 = 51 + 50 and 97 = 47 + 50, the eyes-open recordings the same people's; no count of people below ten.
need(EC.people === 101 && EC.cases + EC.controls === EC.people && EC.cases === 51 && EC.controls === 50 && EC.primary === true
  && EO.people === 97 && EO.cases + EO.controls === EO.people && EO.cases === 47 && EO.controls === 50 && EO.same_people_as_eyes_closed === true
  && [EC.people, EC.cases, EC.controls, EO.people, EO.cases, EO.controls].every((x: number) => x >= 10), 'cohorts of 101 (51 and 50) and 97 (47 and 50), the same people, none below ten');
need(X.chance_level === 0.5, 'chance one half');
need(SI.channels === 19 && SI.sampling_hz === 128 && SI.seconds_analysed === 256 && SI.channel_labels === false && SI.reference === 'ear reference, as released', '19 channels at 128 Hz, the first 256 s, no channel labels');
need(FE.windows * FE.window_s === SI.seconds_analysed && FE.bands_hz.length === 5 && FE.features_per_person === 95 && FE.welch_segment_s === 2 && FE.overlap === 0.5 && FE.resolution_hz === 0.5
  && FE.bands_hz[0][0] === 1 && FE.bands_hz[4][1] === 45, '64 four-second windows, five bands from 1 to 45 Hz, 95 features per person');
need(PR.classifier === 'L2 logistic regression' && PR.C === 1 && PR.class_weight === 'balanced' && PR.tuning === false && PR.threshold === 0.5, 'the one probe, no tuning');
need(SP.folds === 5 && SP.split_seeds === 10 && SP.kind === 'stratified participant folds', 'five stratified participant folds, ten split seeds');
need(UN.draws === 10000 && UN.level === 0.95 && UN.descriptive === true && UN.multiplicity_correction === false && UN.ignores_fold_overlap === true, 'descriptive paired participant-bootstrap intervals');
// The arms, in order.
const IDS = 'C_AGE_SEX,E_SPECTRAL,E_SPECTRAL_PLUS_AGE_SEX,E_SPECTRAL_RESID,F_CBRAMOD,C_AGE_SEX_EO,E_SPECTRAL_EO';
need(X.arms.map((a: any) => a.id).join() === IDS, 'seven arms, in the export\'s order');
const A: Record<string, any> = Object.fromEntries(X.arms.map((a: any) => [a.id, a]));
for (const id of ['C_AGE_SEX', 'C_AGE_SEX_EO']) need(A[id].excluded_from_model_comparisons === true && A[id].eeg_input === false, `${id}: no EEG input, kept out of model comparisons`);
for (const id of ['E_SPECTRAL', 'E_SPECTRAL_PLUS_AGE_SEX', 'E_SPECTRAL_RESID', 'F_CBRAMOD', 'E_SPECTRAL_EO'])
  need(A[id].excluded_from_model_comparisons === false && A[id].eeg_input === true, `${id}: reads EEG`);
for (const a of X.arms) {
  const lo = a.balanced_accuracy_interval_95[0], hi = a.balanced_accuracy_interval_95[1];
  need(lo <= a.balanced_accuracy && a.balanced_accuracy <= hi, `${a.id}: the interval holds the value`);
  need(a.auroc_interval_95[0] <= a.auroc && a.auroc <= a.auroc_interval_95[1], `${a.id}: the AUROC interval holds the value`);
  need(a.balanced_accuracy_interval_above_chance === (lo > X.chance_level), `${a.id}: above chance only when the interval is`);
  need(a.people === (a.block === 'eyes_open' ? EO.people : EC.people) && a.cases + a.controls === a.people, `${a.id}: its cohort`);
}
need(A.C_AGE_SEX.label === 'Only age and sex' && A.C_AGE_SEX_EO.label === 'Only age and sex, eyes open', 'the comparator\'s labels');
// The contrasts: ids, roles, and each difference the arms' difference (S2 against chance).
const K: Record<string, any> = Object.fromEntries(X.contrasts.map((c: any) => [c.id, c]));
need(X.contrasts.map((c: any) => c.id).join() === 'P1,S1,S2,S3,S4,S5' && K.P1.role === 'primary', 'contrasts P1 and S1 to S5, P1 primary');
for (const c of X.contrasts) {
  const b = c.b === 'chance' ? X.chance_level : A[c.b].balanced_accuracy;
  need(Math.abs(c.difference - (A[c.a].balanced_accuracy - b)) < 1e-9, `${c.id}: the arms' difference in balanced accuracy`);
  need(c.interval_95[0] <= c.difference && c.difference <= c.interval_95[1] && c.interval_excludes_zero === (c.interval_95[0] > 0 || c.interval_95[1] < 0), `${c.id}: the interval holds the difference; excludes zero only if it does`);
}
need(K.S2.b === 'chance' && X.contrasts.filter((c: any) => c.interval_excludes_zero).map((c: any) => c.id).join() === 'S2' && K.P1.interval_excludes_zero === false, 'only S2 excludes zero; S2 is against chance');
need(K.P1.a === 'E_SPECTRAL' && K.P1.b === 'C_AGE_SEX' && K.S1.a === 'E_SPECTRAL_PLUS_AGE_SEX' && K.S1.b === 'C_AGE_SEX' && K.S2.a === 'E_SPECTRAL_RESID'
  && K.S3.a === 'E_SPECTRAL_EO' && K.S3.b === 'C_AGE_SEX_EO' && K.S4.a === 'F_CBRAMOD' && K.S4.b === 'C_AGE_SEX' && K.S5.a === 'F_CBRAMOD' && K.S5.b === 'E_SPECTRAL', 'which arms each contrast sets side by side');
// The primary contrast prints as the handoff asks, and the readings are the export's.
need(formatFig(pp(K.P1.difference)) === '−0.05 pp', 'P1 prints −0.05 pp');
// CBraMod: frozen, not redistributed, cited from arXiv.
need(CB.name === 'CBraMod' && CB.frozen === true && CB.redistributed === false && CB.code_licence === 'MIT' && CB.weights_licence === 'Apache-2.0 (official model card)'
  && CB.paper === 'Wang et al., arXiv 2412.07236' && CB.paper_url === 'https://arxiv.org/abs/2412.07236' && CB.contract_line.approved === true && CB.contract_line.items.length === 5
  && /^[0-9a-f]{64}$/.test(CB.checkpoint_sha256) && CB.pretraining_corpus_stated === 'TUEG' && CB.checkpoint_predates_dataset === true, 'CBraMod frozen, MIT code and Apache-2.0 weights as its model card states, not redistributed');
// Rights: CC BY 4.0 for the record, CC BY-NC-ND 4.0 for the descriptor (short quotes only), not redistributed.
need(DS.licence === 'CC BY 4.0' && RT.license === DS.licence && RT.licenseUrl === DS.licence_url && DS.redistributed === false && DS.descriptor.licence === 'CC BY-NC-ND 4.0'
  && DS.descriptor.use.startsWith('short quotes only') && RT.attribution.endsWith('Derived analysis by BCI Report; not endorsed by the authors.') && RT.source === DS.url, 'CC BY 4.0 for the record, the descriptor CC BY-NC-ND 4.0 with short quotes only');
const QUOTES = [DS.source_quote, DS.retrospective_quote, DS.controls_quote, DS.sex_imbalance_quote, DS.ethics_as_stated.quote, DS.ethics_as_stated.consent_quote, DS.ethics_as_stated.minors_quote, DS.ethics_as_stated.body_quote];
need(QUOTES.every((q: string) => q.split(/\s+/).length < 25), 'every quote under 25 words');
const ES = DS.ethics_as_stated;
need(ES.code === 'IR.SBMU.MSP.REC.1404.441' && ES.quote.includes(ES.code) && ES.body_named === true && ES.body === 'Shahid Beheshti University of Medical Sciences' && ES.body_quote.includes(ES.body)
  && RT.privacyReview.includes(ES.body) && RT.privacyReview.includes(ES.code) && ES.consent_quote.includes('informed consent'), 'the ethics code, the board named, the consent quotes');
// Refusals: the original run\'s internal arm, the two phrasings of the comparator, any conference submission.
{
  const strings: string[] = [], keys: string[] = [];
  const walk = (v: unknown) => { if (typeof v === 'string') strings.push(v); else if (v && typeof v === 'object') for (const [k, x] of Object.entries(v)) { keys.push(k); walk(x); } };
  walk(X);
  need(![...strings, ...keys].some(s => /C_SEX|\bD1\b|sex[- ]only|sex alone|ICLR|OpenReview|submission/i.test(s)), 'the export names no internal arm and no submission');
}

// --- Chinese for the export's sentences, keyed by their English. -------------------------------------------------
const ZH: Record<string, string> = {
  [X.question]: '静息态 EEG 区分精神分裂症与对照，比年龄和性别做得更好吗？',
  // Arm labels and inputs.
  'Only age and sex': '只用年龄和性别',
  'EEG spectra': 'EEG 频谱',
  'EEG spectra + age and sex': 'EEG 频谱 + 年龄和性别',
  'EEG spectra after age-and-sex residualisation': '回归掉年龄和性别后的 EEG 频谱',
  'Frozen CBraMod': '冻结的 CBraMod',
  'Only age and sex, eyes open': '只用年龄和性别，睁眼',
  'EEG spectra, eyes open': 'EEG 频谱，睁眼',
  'No EEG: age in years and sex': '不用 EEG：以年计的年龄与性别',
  'The 95 log relative band-power features': '95 个对数相对频带功率特征',
  'The 95 spectral features, age and sex': '95 个频谱特征加上年龄与性别',
  'The 95 spectral features with age and sex regressed out inside each training fold': '在每个训练折内回归掉年龄和性别后的 95 个频谱特征',
  'The person-mean of CBraMod’s frozen embeddings, read by the same probe': '每名被试 CBraMod 冻结嵌入的均值，用同一个分类头读取',
  'The 95 features of the eyes-open recording': '睁眼记录的 95 个特征',
  // The contrasts' readings.
  'The interval includes zero; the difference is not an equivalence test.': '区间包含零；这个差值不是等效性检验。',
  'The interval includes zero.': '区间包含零。',
  'The interval lies above zero; regressing out linear effects inside training folds does not show that confounding is gone.': '区间高于零；在训练折内回归掉线性效应，并不能说明混杂已经消除。',
  'The interval includes zero; the encoder has no age or sex input.': '区间包含零；编码器没有年龄或性别输入。',
  'Descriptive; the interval includes zero.': '描述性；区间包含零。',
  // Caveats.
  'One clinic and one device; the recordings were taken retrospectively from the clinic’s records, and the controls were people having routine EEG there for reasons unrelated to mental health. A group-level research comparison.':
    '单一诊所、单一设备；记录是从诊所档案中回顾性取得的，对照是在那里因与心理健康无关的原因做常规 EEG 的人。这是组层面的研究比较。',
  'The data descriptor reports that the groups differ in sex; the age-and-sex comparators and the residualised arm are shown, and residualising removes linear effects inside training folds only.':
    '数据描述论文报告两组的性别构成不同；页面给出了年龄与性别对照以及回归掉年龄和性别的一组，而这种回归只在训练折内去除线性效应。',
  'Medication and clinical scores are not released, so the patients’ treatment travels with the label.': '用药与临床量表分数都没有发布，所以患者所受的治疗会随标签一起进入模型。',
  'The curators band-passed the signals to 1–45 Hz, notched them, downsampled them to 128 Hz and removed recordings with severe artefacts or incomplete sessions; transient artefacts remain by design.':
    '数据整理者把信号带通滤波到 1–45 Hz、做了陷波、降采样到 128 Hz，并剔除了伪迹严重或记录不完整的数据；短暂的伪迹按设计保留。',
  'The released demographic sheet differs slightly from the descriptor’s summary and is used as released; ages and sexes pair with recordings by the shared subject number, which the arms combining EEG with age and sex rely on.':
    '发布的人口统计表与数据描述论文中的汇总略有出入，按发布原样使用；年龄和性别通过共同的被试编号与记录对应，把 EEG 与年龄和性别结合的各组都依赖这种对应。',
  'The channel order is undocumented, so no channel-specific reading is possible.': '通道顺序没有文档说明，所以无法做任何针对具体通道的解读。',
  'Every value is the mean over ten split seeds of five-fold participant-held-out cross-validation; intervals are descriptive paired participant-bootstrap ranges that ignore the overlap of training folds and carry no multiplicity correction.':
    '每个数值都是五折被试留出交叉验证在十个划分随机种子上的均值；区间是描述性的配对被试 bootstrap 范围，没有考虑训练折之间的重叠，也没有做多重比较校正。',
  'CBraMod is read as a frozen encoder by the same person-level probe. Its contract differs from the foundation-model panels: the curators’ 128 Hz recordings are resampled to 200 Hz; each channel’s mean is removed in every 2-second window; the channels are in the released, undocumented order; the probe reads the mean of 128 window embeddings per person; and the microvolt scale comes from the descriptor’s Figure 2 caption, checked by a label-free plausibility test set in advance; the files store no unit. The checkpoint predates the dataset’s release and its stated pretraining corpus is TUEG; a difference between CBraMod and the spectral probe mixes preprocessing with architecture.':
    'CBraMod 作为冻结编码器，由同一个按人的分类头读取。它的设置与基础模型各栏不同：整理者发布的 128 Hz 记录重采样到 200 Hz；每个 2 秒时间窗内去掉各通道的均值；通道按发布时未说明的顺序排列；分类头读取每人 128 个时间窗嵌入的均值；微伏尺度来自数据描述论文图 2 的图注，并经过事先设定、不看标签的合理性检验；文件中没有存储单位。检查点早于数据集的发布，其声明的预训练语料是 TUEG；CBraMod 与频谱分类头之间的差异混合了预处理与模型结构。',
  // How this differs from the Parkinson's and IESSEEG sections.
  'ten split seeds averaged': '对十个划分随机种子取平均',
  '10,000 bootstrap draws': '10,000 次 bootstrap 抽样',
  'the first 256 s in 64 four-second windows': '前 256 秒，切成 64 个四秒窗',
  '128 Hz as released, with 2-second Welch segments and 0.5 Hz bins': '按发布原样的 128 Hz，Welch 分段 2 秒，频率分辨率 0.5 Hz',
  '19 channels on the curators’ ear reference, in an undocumented order': '19 个通道，按整理者的耳参考，顺序没有文档说明',
  'five relative bands, no log total power': '五个相对频带，没有对数总功率',
  'age in years and sex as the confounds, with no recording-setting arm': '以年计的年龄与性别作为混杂变量，没有采集设置对照组',
  'each channel’s mean removed in every 2-second CBraMod window, and no age-and-sex-residualised CBraMod arm': '每个 2 秒的 CBraMod 时间窗内去掉各通道的均值，且没有回归掉年龄和性别的 CBraMod 组',
  // How it was checked.
  'The arms, contrasts, folds, split seeds and bootstrap were fixed in a protocol that an independent check passed before any score using the real labels existed.':
    '各个组、对比、折、划分随机种子与 bootstrap，是在使用真实标签的任何分数出现之前，写进一份经独立检查通过的方案里固定下来的。',
  'The out-of-fold predictions were sealed by SHA-256 before the independent audit read them.': '折外预测在独立审计读取之前，已用 SHA-256 封存。',
  'An independent program re-derived every spectral feature from the raw files, refitted every arm and re-extracted every CBraMod embedding, with zero difference.':
    '一个独立程序从原始文件重新推导了每个频谱特征，重新拟合了每个组，并重新提取了每个 CBraMod 嵌入，差异为零。',
  'An independent reader checked every reading printed here against the frozen reading rules.': '一位独立的读者对照事先冻结的解读规则，核对了这里印出的每一条解读。',
  // Rights, ethics and consent, quotes.
  'The participant group was sourced from the Atieh Clinic, a private facility located in Tehran, Iran.': '被试组来自 Atieh 诊所，一家位于伊朗德黑兰的私立机构。',
  'EEG signals were obtained retrospectively from the clinic’s medical records.': 'EEG 信号是从诊所的医疗档案中回顾性取得的。',
  'All studies and activities are conducted under the ethics code number IR.SBMU.MSP.REC.1404.441 and adhere to the principles of ethical research.':
    '所有研究与活动均在伦理编号 IR.SBMU.MSP.REC.1404.441 之下进行，并遵循伦理研究的原则。',
  'specific informed consent was obtained for the EEG recording procedure and for the subsequent sharing of de-identified data.': '针对 EEG 记录过程，以及随后对去标识数据的共享，均已取得专门的知情同意。',
  'a parent, legal guardian, or other directly responsible adult provided written authorization on a dedicated consent form.': '由一名家长、法定监护人或其他直接负责的成年人在专门的同意书上提供了书面授权。',
  [RT.privacyReview]:
    '数据描述论文写明，Shahid Beheshti University of Medical Sciences 的伦理审查委员会批准了这项研究，伦理编号为 IR.SBMU.MSP.REC.1404.441，并说明针对记录过程以及去标识数据的共享，均取得了专门的知情同意，需要时由家长、监护人或负责的成年人提供书面授权。发布边界与帕金森病及 IESSEEG 两节相同：只发布聚合分数，没有逐人记录或预测，也不发布各组的年龄或性别构成。',
};
/** The export's English on the English page; its Chinese on the Chinese page. English with no Chinese fails the build. */
const tr = (en: string, locale: Locale) => {
  if (locale === 'en') return en;
  need(en in ZH, `a Chinese rendering of "${en}"`);
  return ZH[en];
};
// A translation carries exactly its English's digits, and every key is a string of the export.
{
  const strings = new Set<string>();
  const walk = (v: unknown) => { if (typeof v === 'string') strings.add(v); else if (v && typeof v === 'object') Object.values(v).forEach(walk); };
  walk(X);
  const digits = (s: string) => [...s.matchAll(/\d+(?:\.\d+)?/g)].map(m => m[0]).sort().join(' ');
  for (const [en, zh] of Object.entries(ZH)) {
    need(strings.has(en), `the Chinese map has unknown English: "${en.slice(0, 80)}"`);
    need(digits(en) === digits(zh), `the Chinese for "${en.slice(0, 60)}" carries other digits`);
  }
}

// --- Figures. ------------------------------------------------------------------------------------------------------
const cohortFigs = [n(EC.people), n(EC.cases), n(EC.controls), n(EO.people), n(EO.cases), n(EO.controls), n(SI.seconds_analysed), n(SI.channels), n(SP.folds), n(SP.split_seeds)];
const featureFigs = [n(FE.features_per_person)];

export interface AsRow { id: string; label: string; inputs: Part[]; eeg: boolean; ba: Fig; lo: Fig; hi: Fig; auroc: Fig }
const row = (a: any, locale: Locale): AsRow => ({
  id: a.id, label: tr(a.label, locale), inputs: mark(tr(a.inputs, locale), featureFigs, `${a.id} inputs`), eeg: a.eeg_input,
  ba: ba(a.balanced_accuracy), lo: ba(a.balanced_accuracy_interval_95[0]), hi: ba(a.balanced_accuracy_interval_95[1]), auroc: au(a.auroc),
});
export interface AsContrast { id: string; name: string; role: string; diff: Fig; lo: Fig; hi: Fig; excludes: boolean; reading: string; eoNote: boolean }
const ROLE: Record<string, Record<Locale, string>> = {
  primary: { en: 'Primary', zh: '主要' },
  secondary: { en: 'Secondary', zh: '次要' },
  secondary_sensitivity: { en: 'Sensitivity', zh: '敏感性分析' },
  secondary_second_condition: { en: 'Second condition', zh: '第二种条件' },
  secondary_frozen_encoder: { en: 'Frozen encoder', zh: '冻结编码器' },
  descriptive_frozen_encoder: { en: 'Descriptive', zh: '描述性' },
};
need(X.contrasts.every((c: any) => ROLE[c.role]), 'a name for every role of a contrast');
const sideName = (id: string, locale: Locale) => id === 'chance' ? (locale === 'zh' ? '随机水平' : 'chance') : tr(A[id].label, locale);
const contrast = (c: any, locale: Locale): AsContrast => ({
  id: c.id, name: `${sideName(c.a, locale)} − ${sideName(c.b, locale)}`, role: ROLE[c.role][locale], diff: pp(c.difference), lo: sg(c.interval_95[0]), hi: pp(c.interval_95[1]),
  excludes: c.interval_excludes_zero, reading: tr(c.reading, locale), eoNote: c.id === 'S3',
});

// --- Copy. ----------------------------------------------------------------------------------------------------------
/** The dek's added clause (the Parkinson's dek and the IESSEEG clause keep their words before it). */
export const ASEEG_DEK = {
  en: 'resting EEG in schizophrenia and controls beside age and sex',
  zh: '还有一项静息态 EEG 上的精神分裂症与对照比较，与年龄和性别并列',
} as const;

export function aseegCopy(locale: Locale) {
  const zh = locale === 'zh';
  const R = (id: string) => A[id];
  const rowsOf = (ids: string[]) => ids.map(id => row(A[id], locale));
  const contrastsOf = (ids: string[]) => ids.map(id => contrast(K[id], locale));
  const cav = (id: string) => X.caveats.find((c: any) => c.id === id).text as string;
  need(X.caveats.map((c: any) => c.id).join() === 'setting,sex-imbalance,medication,curation,sheet,channels,uncertainty,frozen-encoder', 'eight caveats, the frozen-encoder one last');
  const body = RT.privacyReview.includes(ES.body) ? ES.body as string : '';
  const baOf = (id: string) => ba(R(id).balanced_accuracy);
  return {
    eyebrow: zh ? '精神分裂症病例对照比较 · 静息态 EEG' : 'Schizophrenia case-control comparison · resting EEG',
    h2: tr(X.question, locale),
    lede: mark(zh
      ? `ASEEG 是一个来自单一诊所的公开静息态 EEG 数据集：${EC.people} 名被试有闭眼记录，其中 ${EC.cases} 名精神分裂症患者、${EC.controls} 名对照；同一批人中有 ${EO.people} 名还有睁眼记录（${EO.cases} 名与 ${EO.controls} 名）。每段记录按发布原样读取前 ${SI.seconds_analysed} 秒、${SI.channels} 个通道。每个组都在 ${SP.folds} 个分层的被试折上做折外评分，并对 ${SP.split_seeds} 个划分随机种子取平均。`
      : `ASEEG is a public resting-EEG dataset from one clinic: ${EC.people} people with eyes-closed recordings, ${EC.cases} with schizophrenia and ${EC.controls} controls, and eyes-open recordings for ${EO.people} of the same people (${EO.cases} and ${EO.controls}). Each recording is read for its first ${SI.seconds_analysed} s on its ${SI.channels} channels as released. Every arm is scored out of fold on ${SP.folds} stratified participant folds, averaged over ${SP.split_seeds} split seeds.`,
      cohortFigs, 'lede'),
    // The reading, as parts: the comparator is named "the comparator given only age and sex" (the refused phrasings are avoided).
    reading: zh
      ? ['在闭眼记录上，只用 EEG 频谱的平衡准确率为 ', baOf('E_SPECTRAL'), '，只用年龄和性别的对照为 ', baOf('C_AGE_SEX'), '：差值 ', pp(K.P1.difference), '（', sg(K.P1.interval_95[0]), ' 至 ', pp(K.P1.interval_95[1]),
         '）。EEG 频谱加上年龄和性别为 ', baOf('E_SPECTRAL_PLUS_AGE_SEX'), '，与只用年龄和性别的对照相差 ', pp(K.S1.difference), '（', sg(K.S1.interval_95[0]), ' 至 ', pp(K.S1.interval_95[1]),
         '）。在每个训练折内回归掉年龄和性别后，EEG 频谱为 ', baOf('E_SPECTRAL_RESID'), '（', ba(R('E_SPECTRAL_RESID').balanced_accuracy_interval_95[0]), '–', ba(R('E_SPECTRAL_RESID').balanced_accuracy_interval_95[1]), '）。'] as Part[]
      : ['In the eyes-closed recordings, EEG spectra reached ', baOf('E_SPECTRAL'), ' balanced accuracy and the comparator given only age and sex ', baOf('C_AGE_SEX'), ': a difference of ', pp(K.P1.difference), ' (', sg(K.P1.interval_95[0]), ' to ', pp(K.P1.interval_95[1]),
         '). EEG spectra with age and sex reached ', baOf('E_SPECTRAL_PLUS_AGE_SEX'), ', a difference of ', pp(K.S1.difference), ' from that comparator (', sg(K.S1.interval_95[0]), ' to ', pp(K.S1.interval_95[1]),
         '). With age and sex regressed out inside each training fold, EEG spectra reached ', baOf('E_SPECTRAL_RESID'), ' (', ba(R('E_SPECTRAL_RESID').balanced_accuracy_interval_95[0]), '–', ba(R('E_SPECTRAL_RESID').balanced_accuracy_interval_95[1]), ').'] as Part[],
    caption: zh
      ? ['对划分随机种子取平均的折外分数，附描述性的 95% 配对被试 bootstrap 区间；平衡准确率的随机水平为 ', ba(X.chance_level), '，AUROC 为 ', fig(X.chance_level, 'num1'), '。平衡准确率是主要指标；每个组都同时给出 AUROC。'] as Part[]
      : ['Seed-averaged out-of-fold scores with descriptive 95% paired participant-bootstrap intervals; chance is ', ba(X.chance_level), ' for balanced accuracy and ', fig(X.chance_level, 'num1'), ' for AUROC. Balanced accuracy is the primary metric; AUROC is shown beside it for every arm.'] as Part[],
    // The tables.
    colArm: zh ? '组' : 'Arm',
    colBa: zh ? '平衡准确率（95% 区间）' : 'Balanced accuracy (95% interval)',
    colAuroc: 'AUROC',
    groupNoEeg: zh ? '不用 EEG' : 'Without EEG',
    groupEeg: zh ? '使用 EEG' : 'With EEG',
    contrastCols: zh ? ['对比', '角色', '平衡准确率差值（95% 区间）', '区间是否不含零'] : ['Contrast', 'Role', 'Difference in balanced accuracy (95% interval)', 'Interval excludes zero'],
    to: zh ? ' 至 ' : ' to ',
    yes: zh ? '是' : 'Yes', no: zh ? '否' : 'No',
    ecH3: zh ? ['闭眼，', n(EC.people), ' 名被试'] as Part[] : ['Eyes closed, ', n(EC.people), ' people'] as Part[],
    cbH3: zh ? '冻结的 CBraMod，闭眼' : 'Frozen CBraMod, eyes closed',
    eoH3: zh ? ['睁眼，同一批人中的 ', n(EO.people), ' 名'] as Part[] : ['Eyes open, ', n(EO.people), ' of the same people'] as Part[],
    eoNote: zh ? '这些与上面是同一批人，所以这不是独立的重复验证。' : 'These are the same people as above, so this is not an independent replication.',
    ecRows: rowsOf(['C_AGE_SEX', 'E_SPECTRAL', 'E_SPECTRAL_PLUS_AGE_SEX', 'E_SPECTRAL_RESID']),
    cbRows: rowsOf(['F_CBRAMOD']),
    eoRows: rowsOf(['C_AGE_SEX_EO', 'E_SPECTRAL_EO']),
    ecContrasts: contrastsOf(['P1', 'S1', 'S2']),
    cbContrasts: contrastsOf(['S4', 'S5']),
    eoContrasts: contrastsOf(['S3']),
    ecCaption: zh ? '闭眼记录上的四个组' : 'Four arms on the eyes-closed recordings',
    cbCaption: zh ? '用同一个分类头读冻结 CBraMod 的一个组' : 'One arm reading frozen CBraMod with the same probe',
    eoCaption: zh ? '睁眼记录上的两个组' : 'Two arms on the eyes-open recordings',
    contrastsCaption: zh ? '配对对比' : 'Paired contrasts',
    ecRegion: zh ? 'ASEEG 闭眼记录，可横向滚动' : 'ASEEG, eyes closed, scrolls horizontally',
    cbRegion: zh ? 'ASEEG 冻结的 CBraMod，可横向滚动' : 'ASEEG, frozen CBraMod, scrolls horizontally',
    eoRegion: zh ? 'ASEEG 睁眼记录，可横向滚动' : 'ASEEG, eyes open, scrolls horizontally',
    contrastsRegion: zh ? 'ASEEG 的配对对比，可横向滚动' : 'ASEEG, paired contrasts, scrolls horizontally',
    // The frozen-encoder line beside the CBraMod block.
    frozen: tr(cav('frozen-encoder'), locale),
    // Limits, each once.
    limitsH3: zh ? '本节的局限' : 'Limits of this section',
    limits: X.caveats.filter((c: any) => c.id !== 'frozen-encoder').map((c: any) => ({ id: c.id, text: tr(c.text, locale) })) as { id: string; text: string }[],
    methodH3: zh ? '与帕金森病及 IESSEEG 两节的不同之处' : 'How this differs from the Parkinson’s and IESSEEG sections',
    methodDifferences: X.method_differences.map((m: any) => ({ id: m.id, text: tr(m.text, locale) })) as { id: string; text: string }[],
    // The checks and the audit.
    auditH3: zh ? '经过独立复现' : 'Independently reproduced',
    checks: X.how_checked.map((h: any) => ({ id: h.id, state: h.state, text: tr(h.text, locale) })) as { id: string; state: string; text: string }[],
    pass: zh ? '通过' : 'Pass',
    // Credits and consent.
    rightsName: RT.name as string,
    attribution: RT.attribution as string,
    consentBody: body,
    consent: tr(RT.privacyReview, locale),
    quotesH: zh ? '数据描述论文的原话：' : 'The data descriptor says:',
    quotes: [DS.source_quote, DS.retrospective_quote, ES.quote, ES.consent_quote, ES.minors_quote].map((q: string) => ({ zh: tr(q, 'zh'), en: q, text: tr(q, locale) })),
    descriptorLicence: zh ? '数据描述论文采用 CC BY-NC-ND 4.0 许可，所以这里只引用简短的原文。' : 'The data descriptor is CC BY-NC-ND 4.0, so only short quotes appear here.',
    cbramodLine: zh
      ? `CBraMod：代码为 ${CB.code_licence} 许可，权重为 Apache-2.0，见其官方模型卡；不转发；${CB.paper}。`
      : `CBraMod: code ${CB.code_licence}, weights Apache-2.0 as its official model card states; not redistributed; ${CB.paper}.`,
    links: {
      record: { href: DS.url as string, text: zh ? 'Zenodo 记录 ↗' : 'Zenodo record ↗' },
      descriptor: { href: DS.descriptor.url as string, text: zh ? '数据描述论文 ↗' : 'Data descriptor ↗' },
      paper: { href: CB.paper_url as string, text: 'CBraMod, arXiv ↗' },
      licence: { href: RT.licenseUrl as string, text: RT.license as string },
      dataUse: { href: '/data-use/#sources-clinical-aseeg', text: zh ? '数据使用说明（英文）' : 'Data use' },
    },
    schema: X.schema_version as string,
  };
}
