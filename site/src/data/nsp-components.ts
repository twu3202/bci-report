/**
 * A local test of the components of Neural State Prediction (release nsp-components-update-20261106, owner decisions
 * D36, D41 and D63): a panel of its own on the pilot studies page, after the counted pilots, #nsp-components, in three
 * blocks — the components in a small local model (block 1), the trained model against the same model never trained
 * (block 2), and channels zeroed on two published eeg-fm-masking encoders and a log band-power ridge (block 3). Three
 * figure-free pointers lead to it (does-pretraining-help, /methods/eeg-fm-masking/, fewer-electrodes).
 *
 * Read from the served file and nothing else (nsp-components-update.json). Every printed value is a `Fig` naming that
 * file, printed through formatFig: levels and differences at two decimals, probe means at one, content-dependence drops
 * at three. Nothing is computed here; the sentences that summarise the export are checked against it below, and the
 * build stops if the numbers stop supporting them.
 *
 * The paper is cited as arXiv:2609.31167v1 only, and its reference code is credited without a link (D63). The export's
 * own sentences print as released on the English page; on the Chinese page through `nspZh`, keyed by the exact English,
 * each carrying exactly its English's numbers. The panel's comparator line links the log band-power ridge's row on
 * Arithmetic & rest and prints no figure of it.
 */
import X from './nsp-components-update.json';
import { PILOT_PATH } from './entities';
import type { Fig } from './entities';
import type { Locale } from './i18n';
import { NSP_ANCHOR, NSP_BLOCKS, NSP_JSON, nspReleased } from './pilot-switch';
import { LOGPOWER_ANCHOR } from './release-switches';
import { TEN_SECOND_ANCHOR } from './eegmat-ten-second';
import { neurolmFacts } from './neurolm-eegmat';
import { neurorvqFacts } from './neurorvq';

export { NSP_ANCHOR, NSP_BLOCKS, NSP_JSON, nspReleased };
export const NSP_PANEL_PATH = `${PILOT_PATH}#${NSP_ANCHOR}`;
/** The log band-power ridge's row on Arithmetic & rest, which the comparator line links (no figure of it prints here). */
export const NSP_COMPARATOR_PATH = `/protocols/arithmetic-rest/#${LOGPOWER_ANCHOR}`;
export const NSP_METHOD_PATH = '/methods/eeg-fm-masking/';

const need = (ok: unknown, what: string) => { if (!ok) throw new Error(`nsp-components.ts: ${what}`); };
const D = X as any;
export const nspRelease: { id: string; date: string } = { id: D.release_id, date: D.generated_at };
const fig = (raw: number, fmt: Fig['fmt']): Fig => ({ raw, fmt, src: NSP_JSON });
const pct2 = (v: number) => fig(v, 'pct2raw'), pct1 = (v: number) => fig(v, 'pct1raw'), pp = (v: number) => fig(v, 'ppr2'), bd = (v: number) => fig(v, 'sgr2');
const n = (v: number) => fig(v, 'count'), num3 = (v: number) => fig(v, 'num3'), m2 = (v: number) => fig(v, 'm2');
type Part = string | Fig;
const includesZero = (iv: number[]) => iv[0] <= 0 && 0 <= iv[1];

// --- Chinese for the export's own sentences, keyed by the exact English -------------------------------------------------
export const nspZh: Record<string, string> = {
  'A separate panel: the components of Neural State Prediction, tested locally': '单独一栏：在本地检验 Neural State Prediction 的组件',
  'Do the target components Neural State Prediction proposes change decoding in a small model trained here, and how much of a frozen encoder’s drop under zeroed channels returns when its head is refitted?':
    'Neural State Prediction 提出的目标组件，会改变在本站训练的小模型的解码表现吗？通道置零后冻结编码器掉的分数，在重新拟合分类头之后能回来多少？',
  'With ResID on: topology minus random': 'ResID 开时：拓扑分离减随机',
  'With topology: ResID on minus off': '拓扑分离下：ResID 开减关',
  'ResID × geometry interaction': 'ResID 与上下文几何的交互',
  // Block 1.
  'A local model of 1,378,105 parameters, trained on one cohort for 500 steps per job: not the authors’ model, weights or setting (about 42.83M parameters pretrained on TUEG and evaluated on 30 downstream datasets), so it neither replicates nor refutes NSP.':
    '一个本地模型，参数量 1,378,105，只在一个队列上训练，每个任务 500 步：不是作者的模型、权重或设置（约 42.83M 参数，在 TUEG 上预训练，在 30 个下游数据集上评测），所以它既不是对 NSP 的复现，也不是反驳。',
  'Intervals are descriptive paired-participant bootstraps (10,000 draws) over overlapping training folds and 3 seeds, with no p-value; the 60 jobs are not 60 independent samples.':
    '区间是描述性的被试配对 bootstrap（10,000 次抽样），以相互重叠的训练折和 3 个随机种子为条件，不计算 p 值；60 个任务并不是 60 个独立样本。',
  'The 2-point line is a convention fixed before the runs, not an equivalence bound.': '2 pp 这条线只是运行前约定的实用尺度，不是等效界限。',
  'Topology follows the reference code’s rule (a spatial expansion, then a temporal one, cross terms included), not the paper’s simpler union formula.':
    '拓扑分离按参考代码的规则构造（先空间扩展，再时间扩展，包含交叉项），而不是论文中较简单的并集公式。',
  'The position probes read channel and time position, not participant identity, and a lower probe of the Target’s channel does not by itself establish a purer neural state.':
    '位置探针读取的是通道与时间位置，不是被试身份；目标表示的通道探针降低，本身并不说明神经状态更纯。',
  'Each drop compares one model with its own fixed Target, so it is read within a cell, not across cells; the absolute cosines are not comparable between cells and are not published.':
    '每个下降值都是同一模型与它自己固定的目标表示比较，所以只在同一种设置内解读，不跨设置比较；余弦的绝对值在设置之间不可比，也不发布。',
  'The independent numeric audit replayed 60 task heads, 300 diagnostic heads, 25,920 predictions and 30,000 training steps; it did not recompute encoder outputs or optimizer updates. The first audit of this block stopped as incomplete because the auditor’s own reference rounded a training-only statistic in single precision; it is kept. A corrected auditor, checked independently, then passed all 60 jobs in double precision with the same tolerances; the producer and the aggregate are unchanged.':
    '独立的数值审计重放了 60 个任务分类头、300 个诊断分类头、25,920 个预测与 30,000 个训练步；没有重新计算编码器输出或优化器更新。这一块的第一次审计以“未完成”终止，原因是审计方自己的参考计算把一个只用训练集的统计量按单精度舍入了；这一记录予以保留。之后修正了审计方（经独立核对，改用双精度，容差不变），全部 60 个任务通过；生产代码与聚合结果都没有改变。',
  'Held-out test people only: within each seed the folds are weighted by their test people, then the paired seeds are averaged.':
    '只用留出的测试被试：在每个随机种子内按各折的测试被试数加权，再对配对的随机种子取平均。',
  // Block 2.
  'The same architecture from the same initial states as the four trained cells, never trained, read by the same ridge head.':
    '与四种训练后设置同一架构、从同样的初始状态出发但从未训练的模型，用同样的岭回归分类头读出。',
  'These 18 comparisons were made after the main results; their intervals are descriptive, conditional on fixed label subsets, overlapping folds and three seeds.':
    '这 18 个比较是在主要结果之后做的；区间是描述性的，以固定的标签子集、相互重叠的折和三个随机种子为条件。',
  'The baseline is the untrained model at 56.62% with every label, not the 50% chance level.': '基线是未训练模型在使用全部标签时的 56.62%，不是 50% 的随机水平。',
  'A fitting-label budget is the share of outer-training windows that fit the scaler and the head; every training person is kept and the full labels set the stratification, so it is not a label-acquisition cost.':
    '拟合标签预算指用来拟合标准化与分类头的外层训练窗口比例；所有训练被试都保留，分层依据完整标签，所以它不是标签采集成本。',
  'An independent forward replay of 4 final checkpoints, one per cell, matched all 40 array comparisons with a maximum scaled error of 0; it covers 4 of the 60 checkpoints and no optimizer step, and read no task label.':
    '对 4 个最终检查点（每种设置一个）做的独立前向重放，40 个数组比较全部一致，最大缩放误差为 0；它只覆盖 60 个检查点中的 4 个，没有重放优化器步骤，也没有读取任务标签。',
  // Block 3.
  'five log band powers per visible channel (1–4, 4–8, 8–13, 13–30 and 30–45 Hz, from a Hann periodogram of each two-second window at 200 Hz) with an indicator for each zeroed channel, read by the same ridge head (alpha 100)':
    '每个可见通道五个对数频带功率（1–4、4–8、8–13、13–30 与 30–45 Hz，来自每个两秒、200 Hz 时间窗的 Hann 周期图），每个被置零的通道另加一个指示变量，用同样的岭回归分类头读出（alpha 100）',
  'The scaler and ridge head trained on clean windows, kept fixed for the zeroed windows.': '用完整输入训练的标准化与岭回归分类头，对置零后的时间窗保持不变。',
  'A scaler and ridge head refitted on the zeroed training windows of the outer-training people only, each original window’s 8 views weighted equally.':
    '只用外层训练被试置零后的训练窗口重新拟合的标准化与岭回归分类头，每个原始时间窗的 8 个视图权重相同。',
  'Channels are zeroed after preprocessing, at each model’s input: not a physical montage.': '置零发生在预处理之后、每个模型的输入端：不是实际的电极布局。',
  'Readout mismatch is a competing explanation for the fixed head’s drop, not a unique causal decomposition; the recovery does not show that the zeroed channels carried no task signal.':
    '读出失配是固定分类头掉分的一个竞争解释，不是唯一的因果分解；分数回升并不说明被置零的通道不含任务信号。',
  'Near-minus-random directions differ between MAE and JEPA.': '邻近减随机的方向在 MAE 与 JEPA 之间不同。',
  'Motor imagery against rest has 10 people, and its band-power ridge starts at 57.33%, near the 50% chance level.':
    '运动想象对静息只有 10 名被试，它的频带功率岭回归在全部通道时为 57.33%，与 50% 的随机水平相近。',
  'The log band-power ridge is a different recipe from the core Spectral ridge row.': '对数频带功率岭回归与核心矩阵中的 Spectral ridge 一行是不同的做法。',
  'MAE and JEPA here are eeg-fm-masking’s published weights, not NSP weights. On all channels, MAE’s two scores and JEPA’s motor-imagery score equal the published frozen-probe cells of these checkpoints; JEPA’s EEGMAT score differs from its published cell.':
    '这里的 MAE 与 JEPA 是 eeg-fm-masking 已发布的权重，不是 NSP 的权重。在全部通道下，MAE 的两个分数和 JEPA 的运动想象分数与这两个检查点已发布的冻结探针结果相同；JEPA 的 EEGMAT 分数与它已发布的结果不同。',
  // Shared, not run, not published, the release record.
  'EEGMAT’s recording order (rest before arithmetic), the source’s prior ICA cleaning and EEGMAT’s use as a development cohort are stated in the NeuroLM panel and bind all three blocks.':
    'EEGMAT 的记录顺序（静息在心算之前）、数据源事先做过的 ICA 清理，以及 EEGMAT 在本站作为开发队列的用途，见 NeuroLM 一栏，同样限定这三块。',
  'The numeric audits replayed heads, predictions and summaries from sealed features; they did not rerun the encoders or the training, and the historical raw recordings were not re-hashed.':
    '数值审计从封存的特征重放了分类头、预测与汇总；没有重新运行编码器或训练，历史原始记录也没有重新计算哈希。',
  'The paper’s own encoder: no author checkpoint was found in the sources checked (the paper, its reference code, and model and code searches).':
    '论文作者自己的编码器：在核查过的来源（论文、参考代码，以及模型与代码检索）中没有找到作者的检查点。',
  'The discriminating controls the design names: shuffled coordinates and distance-matched random context; normalisation-only, channel-only and time-only ResID; batch-partner and global-statistics controls; spectrum- and power-matched mismatch; regulariser controls; a subject-identity probe; longer or larger training and other cohorts.':
    '方案中列出的鉴别性对照：打乱坐标与按距离匹配的随机上下文；只做归一化、只减通道、只减时间的 ResID；批内配对与全局统计量对照；频谱与功率匹配的错配；正则项对照；被试身份探针；更长或更大的训练，以及其他队列。',
  'Per-person, per-fold, per-seed and per-window values of any kind: fold and seed-by-fold results, each job’s diagnostics and their spread, participant identifiers, the selected label rows of the fitting-label subsets, features, fitted heads, predictions, checkpoints and the sealed files. Only equal-person means, paired differences with their descriptive intervals, probe and cosine-drop means over jobs, and counts are published.':
    '任何逐人、逐折、逐随机种子与逐时间窗的数值：各折以及各随机种子各折的结果、每个任务的诊断值及其离散程度、被试标识、拟合标签子集中选中的行、特征、拟合好的分类头、预测、检查点与封存文件。只发布按被试等权的均值、配对差值及其描述性区间、跨任务的探针与余弦下降均值，以及计数。',
  'Any figure or text of the NSP paper, which is cited only.': 'NSP 论文中的任何图表或文字；这篇论文只作引用。',
  'Compute, hosts, storage, paths, run times and memory.': '算力、主机、存储、路径、运行时长与内存。',
  'Checkpoints and weights: none is distributed; each SHA-256 identifies the file used and grants nothing.': '检查点与权重：不分发任何权重；每个 SHA-256 只用于标识所用的文件，不授予任何权利。',
  'The study’s records mark it complete, independently audited and checked for interpretation; they do not themselves authorise publication. Publication on the site rests on the site owner’s decision of 2026-11-05.':
    '该研究的记录标明它已完成、经过独立审计，并核对过结果解释；这些记录本身并不授权发布。在本站发布依据的是站点所有者 2026-11-05 的决定。',
};
const numbersOf = (s: string) => [...s.matchAll(/\d+(?:[.,]\d+)*/g)].map(m => m[0].replace(/,/g, '')).sort().join(' ');
for (const [en, zh] of Object.entries(nspZh)) need(numbersOf(en) === numbersOf(zh), `the Chinese for "${en.slice(0, 60)}" carries exactly its English's numbers`);
/** One of the export's sentences as the page prints it: the English as released, or its Chinese. */
export function nspText(en: string, locale: Locale): string {
  if (locale === 'en') return en;
  const zh = nspZh[en];
  if (zh === undefined) throw new Error(`nsp-components.ts: no Chinese for "${en.slice(0, 80)}"`);
  return zh;
}

// --- Guards: the export and the sentences that summarise it --------------------------------------------------------------
const P = D.placement, C = D.c, S = D.supplement, A = D.a, R = D.rights;
const CELLS = ['ResID0_Random', 'ResID1_Random', 'ResID0_Topology', 'ResID1_Topology'];
const BUDGETS = [10, 25, 100];
if (nspReleased) {
  need(D.schema_version === 'bci-report-nsp-components-update-v1' && D.release_id === 'nsp-components-update-20261106' && D.publication === 'released', 'the served file is the NSP component release');
  need(P.page === PILOT_PATH && P.anchor === NSP_ANCHOR && P.after_anchor === TEN_SECOND_ANCHOR
    && P.blocks.map((b: any) => `${b.id}:${b.anchor}`).join() === Object.entries(NSP_BLOCKS).map(([k, v]) => `${k}:${v}`).join()
    && P.counted_in_pilots === false && P.leaderboard === false && P.core_matrix_row === false && P.pointers_carry_figures === false
    && P.new_dataset_count === 0 && P.new_model_count === 0, 'a panel of its own after the counted pilots, in three blocks, with figure-free pointers');
  need(P.pointers_from.map((p: any) => `${p.page}#${p.block}`).join() === '/topics/does-pretraining-help/#supplement,/methods/eeg-fm-masking/#a,/topics/fewer-electrodes/#a', 'the three pointers');
  need(D.paper.cited_only === true && D.paper.reproduced === false && D.paper.reference_code.linked === false && D.paper.reference_code.licence === 'MIT'
    && D.paper.author_checkpoint_found === false && D.paper.url === `https://arxiv.org/abs/${D.paper.arxiv_id}v1` && D.paper.version === 'v1',
    'the paper cited as arXiv v1 only, its reference code credited without a link, no author checkpoint found');
  need(R.terms.code === 'MIT (reference code, not linked)' && R.terms.record === D.paper.url && R.models['eeg-fm-masking'].weights_distributed === false,
    'the terms: reference code not linked, no weights distributed');
  need(R.summary.includes('The local model follows the paper’s MIT-licensed reference code.') && R.summary === D.release_record.rights, 'the rights sentence names the reference code without a link');
  // Block 1.
  need(C.cells.map((c: any) => c.id).join() === CELLS.join() && C.cells.every((c: any) => c.people === C.cohort.people), 'four cells on the same people');
  need(C.contrasts.length === 3 && C.contrasts[0].role === 'primary' && C.contrasts.every((c: any) => includesZero(c.interval_95_pp) === c.interval_includes_zero && c.interval_includes_zero
    && c.reaches_practical_margin === false && Math.abs(c.difference_pp) < C.practical_margin_pp && c.interval_95_pp[0] <= c.difference_pp && c.difference_pp <= c.interval_95_pp[1]),
    'block 1: every interval spans zero and no estimate reaches the margin, as the finding says');
  need(C.audit.first_audit.status === 'incomplete' && C.audit.first_audit.kept === true && C.audit.corrected_audit.status === 'passed'
    && C.audit.corrected_audit.tolerance_relaxed === false && C.audit.corrected_audit.producer_unchanged && C.audit.corrected_audit.aggregate_unchanged, 'block 1: the first audit kept as incomplete, the corrected one passed');
  need(C.model.cells * C.model.folds * C.model.seeds === C.model.jobs && C.probes.jobs_per_cell * C.model.cells === C.model.jobs, 'block 1: cells × folds × seeds = jobs');
  const pr = (id: string) => C.probes.cells.find((c: any) => c.id === id);
  need(['ResID1_Random', 'ResID1_Topology'].every(id => pr(id).target_channel_pct > C.probes.chance_pct.channel && pr(id).target_channel_pct < 10)
    && ['ResID0_Random', 'ResID0_Topology'].every(id => pr(id).target_channel_pct > 70), 'block 1: ResID moves the Target channel probe down, still above chance');
  // Block 2.
  need(S.budgets_pct.join() === BUDGETS.join() && S.comparisons_after_main_results === S.trained_minus_random_init.length + S.mechanism.length && S.posthoc === true, 'block 2: three budgets, eighteen comparisons after the main results');
  const tmr = (m: string, b: number) => S.trained_minus_random_init.find((x: any) => x.model === m && x.budget_pct === b);
  need(S.trained_minus_random_init.length === 12 && S.trained_minus_random_init.every((x: any) => x.difference_pp > 0 && includesZero(x.interval_95_pp) === x.interval_includes_zero), 'block 2: all twelve trained-minus-untrained differences positive');
  need(CELLS.every(m => !tmr(m, 10).interval_includes_zero && tmr(m, 25).interval_includes_zero)
    && CELLS.filter(m => tmr(m, 100).interval_includes_zero).join() === 'ResID1_Random', 'block 2: the 10% intervals above zero, the 25% ones spanning it, at 100% only ResID1_Random spanning it');
  const full = CELLS.map(m => tmr(m, 100).difference_pp);
  need(Math.min(...full) === tmr('ResID1_Random', 100).difference_pp && Math.max(...full) === tmr('ResID0_Topology', 100).difference_pp, 'block 2: the range at every label runs from ResID1_Random to ResID0_Topology');
  need(S.mechanism.length === 6 && S.mechanism.every((x: any) => x.interval_includes_zero && includesZero(x.interval_95_pp)), 'block 2: all six component contrasts span zero');
  const curve = (m: string, b: number) => S.curves.find((x: any) => x.model === m && x.budget_pct === b).balanced_accuracy_pct;
  need(CELLS.every(m => Math.abs(curve(m, 100) - C.cells.find((c: any) => c.id === m).balanced_accuracy_pct) < 1e-10), 'block 2: the 100% curves are block 1’s cells');
  need(S.replay.optimizer_replayed === false && S.replay.task_labels_read === false, 'block 2: the replay read no task label');
  // Block 3.
  need(A.encoders.map((e: any) => e.id).join() === 'mae,jepa' && A.comparator.id === 'bandpower' && A.comparator.label === 'log band-power ridge (5 bands, visible channels)', 'block 3: two encoders and the log band-power ridge');
  const prim = A.contrasts.filter((c: any) => c.role === 'primary');
  need(A.contrasts.length === 36 && prim.length === 2 && prim.every((c: any) => c.task === 'eegmat' && c.head === 'fixed' && c.contrast === 'near-minus-random')
    && prim[0].model === 'mae' && prim[0].difference_pp < 0 && prim[1].model === 'jepa' && prim[1].difference_pp > 0, 'block 3: two primaries on EEGMAT, MAE negative and JEPA positive');
  need(A.contrasts.every((c: any) => includesZero(c.interval_95_pp) === c.interval_includes_zero), 'block 3: each reading follows its interval');
  need(A.cells.length === 30 && A.chance_pct === 50, 'block 3: six rows of five');
  // Rights records: EEGMAT's is the NeuroLM panel's and ds003810's the NeuroRVQ panel's, word for word.
  const NL = (neurolmFacts.rights as any).dataset, NR = (neurorvqFacts.rights as any).datasets['mi-rest'];
  const KEYS = ['name', 'source', 'license', 'licenseUrl', 'attribution', 'privacyReview', 'rightsScope'];
  need(KEYS.every(k => NL[k] === R.datasets.eegmat[k]) && KEYS.every(k => NR[k] === R.datasets.ds003810[k]), 'the two rights records are the released ones, word for word');
  need(D.shared_limitations[0].id === 'eegmat-order' && D.shared_limitations[0].text.includes('stated in the NeuroLM panel'), 'EEGMAT’s shared facts point to the NeuroLM panel');
}

// --- Figures and words the page prints -------------------------------------------------------------------------------
const cellOf = (task: string, model: string, condition: string, head: string | null) => A.cells.find((c: any) => c.task === task && c.model === model && c.condition === condition && c.head === head);
const tmrOf = (m: string, b: number) => S.trained_minus_random_init.find((x: any) => x.model === m && x.budget_pct === b);
const diffParts = (d: { difference_pp: number; interval_95_pp: number[] }, zh: boolean): Part[] => [pp(d.difference_pp), zh ? '（' : ' (', bd(d.interval_95_pp[0]), zh ? ' 至 ' : ' to ', bd(d.interval_95_pp[1]), zh ? '）' : ')'];
const limits = (xs: { id: string; text: string }[], locale: Locale) => xs.map(l => ({ id: l.id, text: nspText(l.text, locale) }));

export interface NspRow { id: string; label: string; labelLang?: 'en'; cells: Part[][] }
const CELL_COLS = { en: ['ResID off', 'ResID on'], zh: ['ResID 关', 'ResID 开'] };
const GEOMETRY = { en: { random: 'random', topology: 'topology' }, zh: { random: '随机', topology: '拓扑分离' } } as Record<string, Record<string, string>>;
const MODEL_NAME = { en: { mae: 'MAE', jepa: 'JEPA', bandpower: 'Log band-power ridge' }, zh: { mae: 'MAE', jepa: 'JEPA', bandpower: '对数频带功率岭回归' } } as Record<string, Record<string, string>>;
const TASK_NAME = { en: { eegmat: 'EEGMAT', mi: 'ds003810' }, zh: { eegmat: 'EEGMAT', mi: 'ds003810' } } as Record<string, Record<string, string>>;
const HEAD_NAME = { en: { fixed: 'kept', matched: 'refitted' }, zh: { fixed: '保持', matched: '重新拟合' } } as Record<string, Record<string, string>>;
const CONTRAST_NAME = { en: { 'near-minus-random': 'near minus random zeroing', 'near-minus-clean': 'near zeroed minus all channels', 'random-minus-clean': 'random zeroed minus all channels' },
  zh: { 'near-minus-random': '邻近置零减随机置零', 'near-minus-clean': '邻近置零减全部通道', 'random-minus-clean': '随机置零减全部通道' } } as Record<string, Record<string, string>>;

/** Block 1: the four cells, the probes and the drops. */
export function nspBlockC(locale: Locale) {
  const zh = locale === 'zh';
  return {
    cells: C.cells.map((c: any): NspRow => ({ id: c.id, label: c.id, labelLang: 'en', cells: [[CELL_COLS[locale][c.resid ? 1 : 0]], [GEOMETRY[locale][c.geometry]], [pct2(c.balanced_accuracy_pct)]] })),
    probes: C.probes.cells.map((c: any): NspRow => ({ id: c.id, label: c.id, labelLang: 'en', cells: [c.target_channel_pct, c.context_channel_pct, c.target_time_pct, c.context_time_pct].map((v: number) => [pct1(v)]) })),
    drops: C.content_dependence.cells.map((c: any): NspRow => ({ id: c.id, label: c.id, labelLang: 'en', cells: [[num3(c.native_minus_zero_signal)], [num3(c.native_minus_different_subject)]] })),
    weighting: nspText(C.content_dependence.weighting, locale),
    limits: limits(C.limitations, locale),
    audit: nspText(C.audit.text, locale),
    contrasts: C.contrasts.map((c: any) => ({ id: c.id, label: nspText(c.label, locale), parts: diffParts(c, zh) })),
  };
}
/** Block 2: the curves, trained minus never trained, and the component contrasts at each budget. */
export function nspSupplement(locale: Locale) {
  const zh = locale === 'zh';
  const never = zh ? '从未训练' : 'Never trained';
  return {
    budgets: BUDGETS.map(b => n(b)),
    curves: [...CELLS, 'RandomInit'].map((m): NspRow => ({ id: m, label: m === 'RandomInit' ? never : m, labelLang: m === 'RandomInit' ? undefined : 'en',
      cells: BUDGETS.map(b => [pct2(S.curves.find((x: any) => x.model === m && x.budget_pct === b).balanced_accuracy_pct)]) })),
    trained: CELLS.map((m): NspRow => ({ id: m, label: m, labelLang: 'en', cells: BUDGETS.map(b => diffParts(tmrOf(m, b), zh)) })),
    mechanism: C.contrasts.map((c: any): NspRow => ({ id: c.id, label: nspText(c.label, locale),
      cells: [...[10, 25].map(b => diffParts(S.mechanism.find((x: any) => x.id === c.id && x.budget_pct === b), zh)), diffParts(c, zh)] })),
    definition: nspText(S.random_init.definition, locale),
    limits: limits(S.limitations, locale),
  };
}
/** Block 3: the six rows of five, the two prespecified contrasts and the other thirty-four. */
export function nspBlockA(locale: Locale) {
  const zh = locale === 'zh';
  const rows: NspRow[] = [];
  for (const task of ['eegmat', 'mi']) for (const model of ['mae', 'jepa', 'bandpower'])
    rows.push({ id: `${task}-${model}`, label: `${TASK_NAME[locale][task]} · ${MODEL_NAME[locale][model]}`,
      cells: [cellOf(task, model, 'clean', null), cellOf(task, model, 'near', 'fixed'), cellOf(task, model, 'near', 'matched'), cellOf(task, model, 'random', 'fixed'), cellOf(task, model, 'random', 'matched')]
        .map(c => { need(c, `block 3: a cell for ${task} ${model}`); return [pct2(c.balanced_accuracy_pct)]; }) });
  return {
    rows,
    others: A.contrasts.filter((c: any) => c.role !== 'primary').map((c: any) => ({ task: TASK_NAME[locale][c.task], model: MODEL_NAME[locale][c.model], head: HEAD_NAME[locale][c.head],
      contrast: CONTRAST_NAME[locale][c.contrast], parts: diffParts(c, zh) })),
    limits: limits(A.limitations, locale),
    heads: { fixed: nspText(A.heads.fixed, locale), matched: nspText(A.heads.matched, locale) },
    definition: nspText(A.comparator.definition, locale),
  };
}
export const nspShared = (locale: Locale) => limits(D.shared_limitations.filter((l: any) => l.id !== 'eegmat-order'), locale);
export const nspNotRun = (locale: Locale) => limits(D.not_run, locale);
/** What is not published; the last item (checkpoints and weights) prints as the credits' weights line. */
export const nspNotPublished = (locale: Locale) => (D.not_published as string[]).slice(0, -1).map(x => nspText(x, locale));
export const nspWeights = (locale: Locale) => nspText(D.not_published.at(-1), locale);
export const nspFacts = { schema: D.schema_version as string, paper: D.paper, rights: R, checkpoints: D.provenance.checkpoints_as_run, question: D.question as string,
  title: D.title as string, notPublished: D.not_published as string[], record: D.release_record };
if (nspReleased) need(D.not_published.at(-1) === 'Checkpoints and weights: none is distributed; each SHA-256 identifies the file used and grants nothing.', 'the weights line');

const c1 = C.contrasts, cm = C.model, co = C.cohort;
const prb = (id: string) => C.probes.cells.find((c: any) => c.id === id);
const prim = A.contrasts.filter((c: any) => c.role === 'primary');
const eegmatCohort = A.cohorts.find((c: any) => c.task === 'eegmat'), miCohort = A.cohorts.find((c: any) => c.task === 'mi');
const ctxCh = C.probes.cells.map((c: any) => c.context_channel_pct), tm = C.probes.cells.flatMap((c: any) => [c.target_time_pct, c.context_time_pct]);
const at = (vals: number[], f: (...v: number[]) => number) => vals.find(v => v === f(...vals))!;

export const nspCopy = {
  en: {
    eyebrow: 'Human · scalp EEG · mental arithmetic and rest; motor imagery and rest · EEGMAT, ds003810 · a local model and two frozen encoders',
    h2: D.title as string,
    label: 'Locally executed experiment · offline · whole participants held out · a panel of its own after the counted pilots',
    lede: (): Part[] => [D.question, ' Neural State Prediction (NSP), an EEG pretraining proposal cited below, builds its prediction target with channel and time position subtracted (ResID) and keeps the context apart from the target’s neighbourhood (topology). Block 1 trains a model of ',
      n(cm.parameters), ' parameters on EEGMAT with each component on or off; block 2 sets the trained models against the same model never trained; block 3 zeroes channels at the input of two published eeg-fm-masking encoders and of a log band-power ridge. Every score is an equal-person mean on people held out whole; each difference carries a descriptive paired-participant interval.'],
    cH3: 'Block 1 · The components in a small local model',
    model: (): Part[] => [n(cm.parameters), ' parameters (', n(cm.layers), ' layers, width ', n(cm.width), '), trained on EEGMAT alone: ', n(co.people), ' people, ', n(co.windows), ' two-second windows, ', n(co.channels), ' channels resampled to ', n(co.sampling_hz), ' Hz. ',
      n(cm.cells), ' cells × ', n(cm.folds), ' participant-disjoint folds × ', n(cm.seeds), ' paired seeds = ', n(cm.jobs), ' jobs of ', n(cm.steps_per_job), ' steps. Each fold’s test people are left out of the unsupervised training and of the ridge readout (alpha ', n(cm.readout.alpha), ', read at the final step).'],
    cellsRegion: 'Block 1, the four cells, scrolls horizontally',
    cellsCaption: (): Part[] => ['Balanced accuracy, equal-person means over the ', n(co.people), ' people, each scored by heads fitted without them.'],
    cellsCols: ['Cell', 'Target residualised (ResID)', 'Context geometry', 'Balanced accuracy'],
    cFinding: (): Part[] => ['Fixed in advance as the primary contrast, with ResID on, topology minus random: ', pp(c1[0].difference_pp), ' (descriptive 95% interval ', bd(c1[0].interval_95_pp[0]), ' to ', bd(c1[0].interval_95_pp[1]), '). With topology, ResID on minus off: ',
      ...diffParts(c1[1], false), '; the interaction: ', ...diffParts(c1[2], false), '. Each interval spans zero and no point estimate reaches the ', n(C.practical_margin_pp), '-point convention fixed in advance: no clear downstream gain was established under this local, fixed protocol.'],
    cFindingH3: 'Each interval spans zero',
    cFindingLabel: (): Part[] => ['with ResID on, topology minus random'],
    probesRegion: 'Block 1, position probes, scrolls horizontally',
    probesCaption: (): Part[] => ['Linear probes for channel and time position, mean of the ', n(C.probes.jobs_per_cell), ' jobs in each cell; chance is ', pct2(C.probes.chance_pct.channel), ' for channel and ', pct1(C.probes.chance_pct.time), ' for time.'],
    probesCols: ['Cell', 'Target · channel', 'Context · channel', 'Target · time', 'Context · time'],
    probes: (): Part[] => ['ResID moved the probe of the Target’s channel from ', pct1(prb('ResID0_Random').target_channel_pct), ' and ', pct1(prb('ResID0_Topology').target_channel_pct), ' to ', pct1(prb('ResID1_Random').target_channel_pct), ' and ', pct1(prb('ResID1_Topology').target_channel_pct),
      ', still above chance; the Context’s channel probe stayed between ', pct1(at(ctxCh, Math.min)), ' and ', pct1(at(ctxCh, Math.max)), '; the time probes stayed between ', pct1(at(tm, Math.min)), ' and ', pct1(at(tm, Math.max)), ' in every cell. The Target’s position statistics changed sharply.'],
    dropsRegion: 'Block 1, content-dependence drops, scrolls horizontally',
    dropsCaption: 'Drop in mean cosine similarity between each model’s predictions and its own fixed Target when its input is changed. ',
    dropsCols: ['Cell', 'Input zeroed', 'Another person’s input'],
    drops: 'A fixed-Target intervention supports dependence on visible content.',
    sH3: 'Block 2 · The trained model against the same model never trained',
    sIntro: (): Part[] => ['Each head is fitted on ', n(10), '%, ', n(25), '% or ', n(100), '% of the outer-training windows; analysed after the main results were known.'],
    curvesRegion: 'Block 2, balanced accuracy by fitting-label budget, scrolls horizontally',
    curvesCaption: (): Part[] => ['Balanced accuracy by the share of outer-training windows that fit the head; equal-person means over the ', n(co.people), ' people.'],
    colModel: 'Model', colBudget: (b: Fig): Part[] => [b, '% of labels'],
    trainedRegion: 'Block 2, trained minus never trained, scrolls horizontally',
    trainedCaption: 'Trained minus never trained, with descriptive 95% intervals.',
    sFinding: (): Part[] => ['All twelve trained-minus-untrained differences are positive on the mean. With ', n(10), '% of the labels, all four intervals lie above zero; with ', n(25), '%, all four span zero; with every label the differences run from ',
      pp(tmrOf('ResID1_Random', 100).difference_pp), ' to ', pp(tmrOf('ResID0_Topology', 100).difference_pp), ', and the interval of ResID1_Random (', bd(tmrOf('ResID1_Random', 100).interval_95_pp[0]), ' to ', bd(tmrOf('ResID1_Random', 100).interval_95_pp[1]), ') spans zero.'],
    sFindingH3: 'Positive on the mean at every budget',
    mechRegion: 'Block 2, the component contrasts by budget, scrolls horizontally',
    mechCaption: (): Part[] => ['The three component contrasts at each fitting-label budget: ', n(10), '% and ', n(25), '% analysed after the main results, every label fixed in advance (block 1).'],
    colContrast: 'Contrast', colEvery: 'Every label (block 1)',
    mech: 'All six component contrasts with heads fitted on part of the labels span zero: no clear component gain was established at any measured fitting-label budget.',
    sAudit: (): Part[] => ['The numeric audit refitted ', n(S.audit.new_heads), ' new heads, re-checked the ', n(S.audit.reused_heads), ' reused ones and replayed ', n(S.audit.predictions_replayed), ' predictions.'],
    aH3: 'Block 3 · Channels zeroed on two published encoders, head kept or refitted',
    aIntro: (def: string): Part[] => ['The frozen eeg-fm-masking encoders MAE and JEPA (r = 9 cm, L = 2), and a log band-power ridge (5 bands, visible channels): ', def, '. On EEGMAT (', n(eegmatCohort.people), ' people, ', n(eegmatCohort.zeroed), ' of ', n(eegmatCohort.channels),
      ' channels zeroed in each window) and on ds003810’s motor imagery against rest (', n(miCohort.people), ' people, ', n(miCohort.zeroed), ' of ', n(miCohort.channels), ' zeroed). Each window gets ', n(A.draws_per_window),
      ' label-independent draws of its nearest channels (near) and of as many random channels (random), shared by the three models.'],
    headKept: 'Head kept:', headRefit: 'Head refitted:',
    aRegion: 'Block 3, balanced accuracy with channels zeroed, scrolls horizontally',
    aCaption: (): Part[] => ['Balanced accuracy, equal-person means; chance is ', n(A.chance_pct), '%.'],
    aCols: ['Task · model', 'All channels', 'Near zeroed, head kept', 'Near zeroed, head refitted', 'Random zeroed, head kept', 'Random zeroed, head refitted'],
    aFinding: (): Part[] => ['Fixed in advance on EEGMAT with the clean-trained head, near minus random zeroing: MAE ', ...diffParts(prim[0], false), '; JEPA ', ...diffParts(prim[1], false),
      '. With the head refitted, EEGMAT’s near-zeroed scores return to ', pct2(cellOf('eegmat', 'mae', 'near', 'matched').balanced_accuracy_pct), ' for MAE and ', pct2(cellOf('eegmat', 'jepa', 'near', 'matched').balanced_accuracy_pct),
      ' for JEPA, against ', pct2(cellOf('eegmat', 'mae', 'clean', null).balanced_accuracy_pct), ' and ', pct2(cellOf('eegmat', 'jepa', 'clean', null).balanced_accuracy_pct), ' on all channels; the band-power ridge’s near-zeroed score moves from ',
      pct2(cellOf('eegmat', 'bandpower', 'near', 'fixed').balanced_accuracy_pct), ' to ', pct2(cellOf('eegmat', 'bandpower', 'near', 'matched').balanced_accuracy_pct), '.'],
    aFindingH3: 'Two prespecified contrasts',
    others: 'The other thirty-four contrasts',
    othersRegion: 'Block 3, the other contrasts, scrolls horizontally',
    othersCols: ['Task', 'Model', 'Head', 'Contrast', 'Difference (95% interval)'],
    comparatorLink: 'The same comparator beside the core rows of each core protocol →',
    methodLink: 'Method page →',
    aAudit: (): Part[] => ['The numeric audit replayed ', n(A.audit.heads), ' heads and ', n(A.audit.predictions_replayed), ' predictions; it did not recompute encoder outputs.'],
    limitsH3: 'Limits of this block',
    otherH3: 'What else bounds this panel',
    sharedRef: { lead: 'EEGMAT’s recording order (rest before arithmetic), the source’s prior ICA cleaning and EEGMAT’s use as a development cohort are ', link: 'stated in the NeuroLM panel', rest: ' and bind all three blocks.' },
    notRunH3: 'Not run',
    notPubH3: 'Not published here',
    dataUse: 'what this release publishes, on the data-use page →',
    creditsH3: 'Credits, licences and consent',
    paperH: 'Neural State Prediction (NSP)',
    paperNote: ': cited only; no text or figure is reproduced.',
    referenceCode: 'The local model follows the paper’s MIT-licensed reference code.',
    maskingH: 'eeg-fm-masking, the two encoders',
    asRun: 'As run in this panel:', at: 'at', sha: 'SHA-256',
    maskingTerms: (w: string, note: string, code: string): string => `Weights ${w} (${note}); code ${code}`,
    eegmatH: 'EEGMAT, the recordings', ds003810H: 'ds003810, the recordings', datasetPage: 'Dataset page →',
    eegmatCreditRef: 'Credit, ethics and consent: in the NeuroLM panel’s credits above ↑',
    ds003810CreditRef: 'Credit, ethics and consent: in the NeuroRVQ panel’s credits above ↑',
    endorse: 'Derived analysis by BCI Report, aggregates only; not endorsed by the authors of either paper or the data’s authors, and no raw data are redistributed.',
    dataSource: 'Data source:', schema: 'schema',
  },
  zh: {
    eyebrow: '人类 · 头皮 EEG · 心算与静息；运动想象与静息 · EEGMAT、ds003810 · 一个本地模型与两个冻结编码器',
    h2: nspText(D.title, 'zh'),
    label: '本站在本地运行的实验 · 离线 · 整名被试留出 · 在计数的试点之后单独成一栏',
    lede: (): Part[] => [nspText(D.question, 'zh'), 'Neural State Prediction（NSP，见下方引用）这一 EEG 预训练方案，在构造预测目标时减去通道与时间位置的成分（ResID），并让上下文与目标的邻域分开（拓扑分离）。第 1 块在 EEGMAT 上训练一个参数量为 ',
      n(cm.parameters), ' 的模型，分别开启或关闭这两个组件；第 2 块把训练后的模型与从未训练的同一模型比较；第 3 块在两个已发布的 eeg-fm-masking 编码器和一个对数频带功率岭回归的输入端把通道置零。所有分数都是在整名留出的被试上按被试等权的均值；每个差值都附有描述性的被试配对区间。'],
    cH3: '第 1 块 · 小型本地模型中的组件',
    model: (): Part[] => ['参数量 ', n(cm.parameters), '（', n(cm.layers), ' 层，宽度 ', n(cm.width), '），只在 EEGMAT 上训练：', n(co.people), ' 名被试，', n(co.windows), ' 个两秒时间窗，', n(co.channels), ' 个通道，重采样到 ', n(co.sampling_hz), ' Hz。',
      n(cm.cells), ' 种设置 × ', n(cm.folds), ' 个被试不重叠的折 × ', n(cm.seeds), ' 个配对随机种子 = ', n(cm.jobs), ' 个任务，每个 ', n(cm.steps_per_job), ' 步。每折的测试被试既不参与无监督训练，也不参与岭回归读出（alpha ', n(cm.readout.alpha), '，在最后一步读出）。'],
    cellsRegion: '第 1 块，四种设置，可横向滚动',
    cellsCaption: (): Part[] => ['平衡准确率，', n(co.people), ' 名被试按被试等权的均值，每名被试都由不含其数据的分类头评分。'],
    cellsCols: ['设置', '目标残差化（ResID）', '上下文几何', '平衡准确率'],
    cFinding: (): Part[] => ['事先设定的主要对比（ResID 开时，拓扑分离减随机）：', pp(c1[0].difference_pp), '（描述性 95% 区间 ', bd(c1[0].interval_95_pp[0]), ' 至 ', bd(c1[0].interval_95_pp[1]), '）。拓扑分离下，ResID 开减关：',
      ...diffParts(c1[1], true), '；交互：', ...diffParts(c1[2], true), '。每个区间都跨过零，没有一个点估计达到事先约定的 ', n(C.practical_margin_pp), ' pp 实用尺度：在这一本地、固定的方案下，没有确立明确的下游收益。'],
    cFindingH3: '每个区间都跨过零',
    cFindingLabel: (): Part[] => ['ResID 开时，拓扑分离减随机'],
    probesRegion: '第 1 块，位置探针，可横向滚动',
    probesCaption: (): Part[] => ['通道位置与时间位置的线性探针，每种设置取 ', n(C.probes.jobs_per_cell), ' 个任务的均值；通道的随机水平为 ', pct2(C.probes.chance_pct.channel), '，时间为 ', pct1(C.probes.chance_pct.time), '。'],
    probesCols: ['设置', '目标 · 通道', '上下文 · 通道', '目标 · 时间', '上下文 · 时间'],
    probes: (): Part[] => ['ResID 把目标表示的通道探针从 ', pct1(prb('ResID0_Random').target_channel_pct), ' 与 ', pct1(prb('ResID0_Topology').target_channel_pct), ' 降到 ', pct1(prb('ResID1_Random').target_channel_pct), ' 与 ', pct1(prb('ResID1_Topology').target_channel_pct),
      '，仍高于随机水平；上下文表示的通道探针保持在 ', pct1(at(ctxCh, Math.min)), ' 至 ', pct1(at(ctxCh, Math.max)), ' 之间；时间探针在每种设置下都在 ', pct1(at(tm, Math.min)), ' 至 ', pct1(at(tm, Math.max)), ' 之间。目标表示的位置统计量发生了大幅变化。'],
    dropsRegion: '第 1 块，内容依赖下降，可横向滚动',
    dropsCaption: '改变输入时，每个模型的预测与它自己固定的目标表示之间平均余弦相似度的下降。',
    dropsCols: ['设置', '输入置零', '换成另一名被试的输入'],
    drops: '固定目标表示的干预支持“预测依赖可见内容”。',
    sH3: '第 2 块 · 训练后的模型与从未训练的同一模型',
    sIntro: (): Part[] => ['每个分类头分别用外层训练窗口的 ', n(10), '%、', n(25), '% 或 ', n(100), '% 拟合；这些分析是在主要结果已知之后做的。'],
    curvesRegion: '第 2 块，按拟合标签预算的平衡准确率，可横向滚动',
    curvesCaption: (): Part[] => ['按用来拟合分类头的外层训练窗口比例给出的平衡准确率；', n(co.people), ' 名被试按被试等权的均值。'],
    colModel: '模型', colBudget: (b: Fig): Part[] => [b, '% 的标签'],
    trainedRegion: '第 2 块，训练后减从未训练，可横向滚动',
    trainedCaption: '训练后减从未训练，附描述性 95% 区间。',
    sFinding: (): Part[] => ['全部十二个“训练后减未训练”的差值，均值都为正。用 ', n(10), '% 标签时，四个区间都在零以上；用 ', n(25), '% 时，四个区间都跨过零；用全部标签时，差值在 ',
      pp(tmrOf('ResID1_Random', 100).difference_pp), ' 至 ', pp(tmrOf('ResID0_Topology', 100).difference_pp), ' 之间，其中 ResID1_Random 的区间（', bd(tmrOf('ResID1_Random', 100).interval_95_pp[0]), ' 至 ', bd(tmrOf('ResID1_Random', 100).interval_95_pp[1]), '）跨过零。'],
    sFindingH3: '在每个预算下均值都为正',
    mechRegion: '第 2 块，按预算的组件对比，可横向滚动',
    mechCaption: (): Part[] => ['每个拟合标签预算下的三个组件对比：', n(10), '% 与 ', n(25), '% 是在主要结果之后分析的，全部标签的一列为事先设定（第 1 块）。'],
    colContrast: '对比', colEvery: '全部标签（第 1 块）',
    mech: '只用部分标签拟合分类头时，六个组件对比全部跨过零：在测量过的任何拟合标签预算下，都没有确立明确的组件收益。',
    sAudit: (): Part[] => ['数值审计重新拟合了 ', n(S.audit.new_heads), ' 个新分类头，复核了 ', n(S.audit.reused_heads), ' 个沿用的分类头，并重放了 ', n(S.audit.predictions_replayed), ' 个预测。'],
    aH3: '第 3 块 · 两个已发布编码器上的通道置零：分类头保持或重新拟合',
    aIntro: (def: string): Part[] => ['冻结的 eeg-fm-masking 编码器 MAE 与 JEPA（r = 9 cm，L = 2），以及一个对数频带功率岭回归（5 个频带，可见通道）：', def, '。用于 EEGMAT（', n(eegmatCohort.people), ' 名被试，每个时间窗 ', n(eegmatCohort.channels), ' 个通道中置零 ', n(eegmatCohort.zeroed),
      ' 个）和 ds003810 的运动想象对静息（', n(miCohort.people), ' 名被试，', n(miCohort.channels), ' 个通道中置零 ', n(miCohort.zeroed), ' 个）。每个时间窗有 ', n(A.draws_per_window),
      ' 次与标签无关的抽取：置零最近邻的通道（邻近），或置零同样数量的随机通道（随机），三个模型共用。'],
    headKept: '分类头保持：', headRefit: '分类头重新拟合：',
    aRegion: '第 3 块，通道置零后的平衡准确率，可横向滚动',
    aCaption: (): Part[] => ['平衡准确率，按被试等权的均值；随机水平为 ', n(A.chance_pct), '%。'],
    aCols: ['任务 · 模型', '全部通道', '邻近置零，分类头保持', '邻近置零，分类头重新拟合', '随机置零，分类头保持', '随机置零，分类头重新拟合'],
    aFinding: (): Part[] => ['在 EEGMAT 上、用完整输入训练的分类头，事先设定的“邻近减随机置零”：MAE ', ...diffParts(prim[0], true), '；JEPA ', ...diffParts(prim[1], true),
      '。重新拟合分类头后，EEGMAT 上邻近置零的分数回到 MAE ', pct2(cellOf('eegmat', 'mae', 'near', 'matched').balanced_accuracy_pct), '、JEPA ', pct2(cellOf('eegmat', 'jepa', 'near', 'matched').balanced_accuracy_pct),
      '，全部通道时分别为 ', pct2(cellOf('eegmat', 'mae', 'clean', null).balanced_accuracy_pct), ' 与 ', pct2(cellOf('eegmat', 'jepa', 'clean', null).balanced_accuracy_pct), '；频带功率岭回归邻近置零的分数从 ',
      pct2(cellOf('eegmat', 'bandpower', 'near', 'fixed').balanced_accuracy_pct), ' 变为 ', pct2(cellOf('eegmat', 'bandpower', 'near', 'matched').balanced_accuracy_pct), '。'],
    aFindingH3: '两个事先设定的对比',
    others: '其余三十四个对比',
    othersRegion: '第 3 块，其余对比，可横向滚动',
    othersCols: ['任务', '模型', '分类头', '对比', '差值（95% 区间）'],
    comparatorLink: '同一对照在各核心协议上、与核心各行并列 →',
    methodLink: '方法页面 →',
    aAudit: (): Part[] => ['数值审计重放了 ', n(A.audit.heads), ' 个分类头与 ', n(A.audit.predictions_replayed), ' 个预测；没有重新计算编码器输出。'],
    limitsH3: '这一块的局限',
    otherH3: '限定这一栏的其他因素',
    sharedRef: { lead: 'EEGMAT 的记录顺序（静息在心算之前）、数据源事先做过的 ICA 清理，以及 EEGMAT 在本站作为开发队列的用途，', link: '见 NeuroLM 一栏', rest: '，同样限定这三块。' },
    notRunH3: '没有运行的部分',
    notPubH3: '这里不发布的内容',
    dataUse: '本次发布公开了什么，见数据使用页面（英文）→',
    creditsH3: '署名、许可与知情同意',
    paperH: 'Neural State Prediction（NSP）',
    paperNote: '：只作引用；没有转载任何文字或图表。',
    referenceCode: '本地模型依照论文附带的 MIT 许可参考代码实现。',
    maskingH: 'eeg-fm-masking，两个编码器',
    asRun: '本栏实际运行的版本：', at: '版本', sha: 'SHA-256',
    maskingTerms: (w: string, note: string, code: string): string => `权重 ${w}（${note.replace('cite ', '引用 ')}）；代码 ${code}`,
    eegmatH: 'EEGMAT，记录数据', ds003810H: 'ds003810，记录数据', datasetPage: '数据集页面 →',
    eegmatCreditRef: '署名、伦理与知情同意：见上面 NeuroLM 一栏的署名 ↑',
    ds003810CreditRef: '署名、伦理与知情同意：见上面 NeuroRVQ 一栏的署名 ↑',
    endorse: '以上为 BCI Report 的衍生分析，只发布聚合结果；不代表两篇论文的作者以及数据作者的认可，也不再分发任何原始数据。',
    dataSource: '数据来源：', schema: '数据结构',
  },
};
if (nspReleased) {
  for (const l of ['en', 'zh'] as const) {
    const r = nspCopy[l].sharedRef;
    need(`${r.lead}${r.link}${r.rest}` === nspText(D.shared_limitations[0].text, l), `the EEGMAT line is the export's (${l})`);
    need(!/\d/.test(`${r.lead}${r.link}${r.rest}${nspCopy[l].eegmatCreditRef}${nspCopy[l].ds003810CreditRef}`), `no digit in the pointers to the other panels (${l})`);
  }
  need(nspCopy.en.referenceCode === 'The local model follows the paper’s MIT-licensed reference code.' && nspCopy.zh.referenceCode === '本地模型依照论文附带的 MIT 许可参考代码实现。', 'the reference-code sentence (D63)');
}

/** The figure-free pointers from three pages, each linking one block; their link texts are the blocks' headings. */
export const nspPointers = {
  supplement: {
    en: { lead: 'A small model trained on EEGMAT alone is also set against the same model never trained, with heads fitted on part or all of the training labels: ', link: 'The trained model against the same model never trained →' },
    zh: { lead: '一个只在 EEGMAT 上训练的小模型，也与从未训练的同一模型做了比较，分类头分别用部分或全部训练标签拟合：', link: '训练后的模型与从未训练的同一模型 →' },
  },
  masking: {
    en: { lead: 'The paper-recommended MAE checkpoint and its JEPA sibling are also read with channels zeroed at the input, with the head kept or refitted: ', link: 'Channels zeroed on two published encoders, head kept or refitted →' },
    zh: { lead: '论文推荐的 MAE 检查点及其同几何的 JEPA 检查点，也在输入端通道置零后读取过，分类头保持不变或重新拟合：', link: '两个已发布编码器上的通道置零：分类头保持或重新拟合 →' },
  },
  electrodes: {
    en: { lead: 'Two frozen encoders and a log band-power ridge are also read with some channels zeroed (channels zeroed after preprocessing, not a physical montage), with the head kept or refitted: ', link: 'Channels zeroed on two published encoders, head kept or refitted →' },
    zh: { lead: '两个冻结编码器和一个对数频带功率岭回归，也在部分通道置零后读取过（是在预处理之后把通道置零，不是实际的电极布局），分类头保持不变或重新拟合：', link: '两个已发布编码器上的通道置零：分类头保持或重新拟合 →' },
  },
} as const;
export const NSP_POINTER_BLOCK = { supplement: NSP_BLOCKS.supplement, masking: NSP_BLOCKS.a, electrodes: NSP_BLOCKS.a } as const;
need(Object.values(nspPointers).every(p => Object.values(p).every(x => !/\d/.test(`${x.lead}${x.link}`))), 'the pointers carry no digit');
need(nspPointers.supplement.en.link.startsWith(nspCopy.en.sH3.replace(/^Block 2 · /, '')) && nspPointers.masking.en.link.startsWith(nspCopy.en.aH3.replace(/^Block 3 · /, '')), 'each pointer names its block by its heading');

/**
 * The panel's results as it prints them at two decimals, unsigned: the four cells, the curves and the block-3 table.
 * A text that prints one of them, or names the study, carries the panel.
 */
export const nspResultNumbers: Set<string> = new Set([...C.cells.map((c: any) => c.balanced_accuracy_pct), ...S.curves.map((c: any) => c.balanced_accuracy_pct),
  ...A.cells.map((c: any) => c.balanced_accuracy_pct)].map((v: number) => Math.abs(v).toFixed(2)));
export const carriesNsp = (text: string): boolean =>
  /\bNSP\b|Neural State Prediction|ResID|RandomInit/.test(text) || [...text.matchAll(/\d+(?:\.\d+)?/g)].some(m => nspResultNumbers.has(m[0]));
