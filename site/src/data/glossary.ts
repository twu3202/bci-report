/**
 * Bilingual scientific glossary for BCI Report (/glossary/ and /zh/glossary/).
 *
 * Every entry defines one concept used across the benchmark matrices, protocol
 * pages, topic pages and open register, with a single-sentence summary for
 * progressive [popover] cards, a fuller explanation, and links to where the
 * concept matters on the site.
 *
 * Chinese terminology follows the canonical glossary at the top of i18n.ts.
 */
import type { Locale } from './i18n';

export type GlossaryCategory = 'signals' | 'evaluation' | 'methods' | 'governance';

export interface GlossaryLink {
  label: Record<Locale, string>;
  href: string;
}

export interface GlossaryEntry {
  id: string;
  term: Record<Locale, string>;
  abbrev?: string;
  category: GlossaryCategory;
  short: Record<Locale, string>;
  detail: Record<Locale, string>;
  links: GlossaryLink[];
}

export interface GlossaryCategoryMeta {
  id: GlossaryCategory;
  title: Record<Locale, string>;
  lede: Record<Locale, string>;
}

export const glossaryCategories: GlossaryCategoryMeta[] = [
  {
    id: 'signals',
    title: { en: 'Signals & tasks', zh: '信号与任务' },
    lede: {
      en: 'What the scalp electrodes record and which mental or sensory paradigms the protocols test.',
      zh: '头皮电极记录的信号类型，以及各评测协议所测量的心理或感觉范式。',
    },
  },
  {
    id: 'evaluation',
    title: { en: 'Evaluation & statistics', zh: '评测与统计' },
    lede: {
      en: 'How protocols split participants, measure accuracy against chance, and quantify variation.',
      zh: '协议如何划分被试、对照随机水平衡量指标，以及如何量化被试间的波动。',
    },
  },
  {
    id: 'methods',
    title: { en: 'Methods & models', zh: '方法与模型' },
    lede: {
      en: 'Classical signal-processing pipelines, compact neural networks, and frozen or adapted foundation encoders.',
      zh: '经典信号处理流程、轻量神经网络，以及冻结或适配后的基础模型编码器。',
    },
  },
  {
    id: 'governance',
    title: { en: 'Governance & data', zh: '治理与数据' },
    lede: {
      en: 'How datasets and models are audited, tracked on the open register, held back, or cited.',
      zh: '数据集与模型如何审计、在开放登记册上追踪、暂缓发布以及溯源引用。',
    },
  },
];

export const glossaryEntries: GlossaryEntry[] = [
  /* --- Signals & tasks (8) ------------------------------------------------ */
  {
    id: 'eeg',
    term: { en: 'Electroencephalography', zh: '脑电图（EEG）' },
    abbrev: 'EEG',
    category: 'signals',
    short: {
      en: 'Non-invasive recording of microvolt-scale electrical potentials from electrodes placed on the scalp.',
      zh: '通过头皮表面电极无创记录微伏级电势波动的脑电测量方法。',
    },
    detail: {
      en: 'Scalp EEG offers millisecond time resolution but mixes neural activity with eye blinks, muscle tension, and line noise. Every core protocol on this site evaluates scalp EEG; non-scalp modalities such as fNIRS and intracortical spiking are kept on their own page.',
      zh: '头皮 EEG 具备毫秒级时间分辨率，但信号同时混入眨眼、肌电和工频干扰。本站全部核心协议都评测头皮 EEG；fNIRS 与皮层内神经元放电等其他模态单独呈现在专门页面中。',
    },
    links: [
      { label: { en: 'Start here', zh: '新手导览' }, href: '/start/' },
      { label: { en: 'Beyond scalp EEG', zh: '头皮 EEG 之外' }, href: '/topics/beyond-scalp-eeg/' },
    ],
  },
  {
    id: 'bci',
    term: { en: 'Brain–computer interface', zh: '脑机接口（BCI）' },
    abbrev: 'BCI',
    category: 'signals',
    short: {
      en: 'A system that translates recorded brain signals into discrete selections, commands, or state estimates.',
      zh: '将记录到的脑信号转化为离散选择、控制指令或状态估计的系统。',
    },
    detail: {
      en: 'Offline decoding accuracy on laboratory recordings is only one part of a working BCI; real deployments also face sensor shifts, movement artifacts, calibration effort, and unwanted triggers during idle periods.',
      zh: '实验室记录上的离线解码准确率只是实用脑机接口的一部分；实际部署还要面对电极变化、运动伪迹、校准成本以及空闲期间的误触发问题。',
    },
    links: [
      { label: { en: 'Questions hub', zh: '问题总览' }, href: '/topics/' },
      { label: { en: 'When not to act', zh: '何时不该执行' }, href: '/topics/when-not-to-act/' },
    ],
  },
  {
    id: 'ssvep',
    term: { en: 'Steady-state visual evoked potential', zh: '稳态视觉诱发电位（SSVEP）' },
    abbrev: 'SSVEP',
    category: 'signals',
    short: {
      en: 'Periodic occipital brain response locked to the flickering frequency (and harmonics) of an attended visual target.',
      zh: '注视周期闪烁视觉目标时，枕叶皮层产生的与刺激频率及其谐波锁相的周期性脑电响应。',
    },
    detail: {
      en: 'Because the stimulus frequencies are known in advance, frequency-matching methods such as CCA and FBCCA can decode 40-target SSVEP without any training data. On BETA, uniform guessing across 40 targets is 2.5%.',
      zh: '由于刺激频率预先已知，CCA 和 FBCCA 等频率匹配方法无需训练数据即可解码 40 目标 SSVEP。在 BETA 协议上，40 类均匀猜测的随机水平为 2.5%。',
    },
    links: [
      { label: { en: 'SSVEP · 8 channels', zh: 'SSVEP · 8 通道' }, href: '/protocols/beta-8ch/' },
      { label: { en: 'New SSVEP frequencies', zh: '没见过的 SSVEP 频率' }, href: '/topics/new-ssvep-frequencies/' },
    ],
  },
  {
    id: 'p300-erp',
    term: { en: 'P300 & event-related potential', zh: 'P300 与事件相关电位（ERP）' },
    abbrev: 'ERP',
    category: 'signals',
    short: {
      en: 'Time-locked voltage deflection triggered by a specific stimulus; P300 is a positive peak roughly 300 ms after a rare or attended target.',
      zh: '由特定刺激触发的锁时电压偏转；P300 是在罕见或受注意目标出现后约 300 毫秒出现的正相波峰。',
    },
    detail: {
      en: 'Unlike steady rhythmic tasks, ERP decoding depends on the exact waveform timing within a short window after stimulus onset, which is why time-domain and xDAWN spatial-filter methods behave very differently from pure band-power features.',
      zh: '与持续节律任务不同，ERP 解码依赖刺激出现后短时间窗内的精确波形时序，因此时域方法与 xDAWN 空间滤波的表现与纯频带功率特征差别很大。',
    },
    links: [
      { label: { en: 'P300 target ERP', zh: 'P300 目标 ERP' }, href: '/protocols/p300-target/' },
      { label: { en: 'Semantic target ERP', zh: '语义目标 ERP' }, href: '/protocols/semantic-target/' },
    ],
  },
  {
    id: 'motor-imagery',
    term: { en: 'Motor imagery', zh: '运动想象' },
    abbrev: 'MI',
    category: 'signals',
    short: {
      en: 'Mentally rehearsing a hand or foot movement without moving, producing measurable changes in sensorimotor rhythms.',
      zh: '在没有实际肢体动作的情况下，在脑中想象手部或足部运动，从而在感觉运动节律中产生可测变化。',
    },
    detail: {
      en: 'Motor imagery alters mu (8–12 Hz) and beta (13–30 Hz) band power over motor cortex, though patterns vary strongly across individuals and recording sessions.',
      zh: '运动想象会改变运动皮层上方的 mu（8–12 Hz）与 beta（13–30 Hz）频带功率，但不同被试及不同记录会话之间的模式差异较大。',
    },
    links: [
      { label: { en: 'Motor imagery & rest', zh: '运动想象与静息' }, href: '/protocols/mi-rest/' },
      { label: { en: 'Later sessions', zh: '后续会话' }, href: '/topics/later-sessions/' },
    ],
  },
  {
    id: 'sleep-staging',
    term: { en: 'Sleep staging', zh: '睡眠分期' },
    category: 'signals',
    short: {
      en: 'Classifying consecutive 30-second overnight recording frames into five standard sleep stages: Wake, N1, N2, N3, and REM.',
      zh: '将整夜记录中连续的 30 秒数据帧划分为五个标准睡眠阶段：清醒、N1、N2、N3 与 REM。',
    },
    detail: {
      en: 'Because stages occur in unequal proportions (N2 is common while N1 is brief), plain accuracy can look reassuring even when a classifier misses an entire stage. Balanced accuracy weights all five stages equally.',
      zh: '由于各阶段在整夜中所占比例悬殊（N2 常见而 N1 短暂），即使分类器漏掉整类阶段，普通准确率也可能显得不低。平衡准确率对五个阶段赋予同等权重。',
    },
    links: [
      { label: { en: 'Sleep staging protocol', zh: '睡眠分期协议' }, href: '/protocols/sleep-scalp/' },
      { label: { en: 'Sleep-stage balance', zh: '睡眠分期的失衡' }, href: '/topics/sleep-staging/' },
    ],
  },
  {
    id: 'montage-channel',
    term: { en: 'Electrode montage & channel', zh: '电极布局与通道' },
    category: 'signals',
    short: {
      en: 'The count, scalp locations, and referencing scheme of the electrodes recorded in a protocol.',
      zh: '一个协议中所记录电极的数量、头皮位置以及参考方式。',
    },
    detail: {
      en: 'A single sensor recording is a channel; a referenced pair (such as C3–M2 in sleep polysomnography) is a derivation. Changing from 8 to 4 posterior electrodes or shifting a cap by one spacing alters signal quality directly.',
      zh: '单个传感器的记录称为通道；带参考的一对电极（如多导睡眠图中的 C3–M2）称为导联。将后部电极从 8 通道减至 4 通道，或电极帽整体偏移一个间距，都会直接影响解码表现。',
    },
    links: [
      { label: { en: 'Fewer electrodes', zh: '更少的电极' }, href: '/topics/fewer-electrodes/' },
      { label: { en: 'SSVEP · 4 channels', zh: 'SSVEP · 4 通道' }, href: '/protocols/beta-4ch/' },
    ],
  },
  {
    id: 'cognitive-workload',
    term: { en: 'Mental workload & arithmetic', zh: '脑力负荷与心算' },
    category: 'signals',
    short: {
      en: 'Comparing EEG recorded during sustained mental effort (such as serial subtraction) against a resting baseline.',
      zh: '将持续脑力任务（如连续心算）期间记录的 EEG 与静息基线进行区分。',
    },
    detail: {
      en: 'On the core matrix, the arithmetic-and-rest protocol evaluates 36 participants on EEGMAT across 21 channels, where spectral features, Riemannian covariance methods, compact networks, and frozen encoders are all measured under the same split.',
      zh: '在核心矩阵中，心算与静息协议在 EEGMAT 的 36 名被试、21 通道数据上进行评测，在同一划分下同时测量频谱特征、黎曼协方差方法、轻量网络与冻结编码器。',
    },
    links: [
      { label: { en: 'Arithmetic & rest', zh: '心算与静息' }, href: '/protocols/arithmetic-rest/' },
      { label: { en: 'Model adaptation', zh: '模型适配' }, href: '/topics/model-adaptation/' },
    ],
  },

  /* --- Evaluation & statistics (10) --------------------------------------- */
  {
    id: 'protocol',
    term: { en: 'Fixed protocol', zh: '固定协议' },
    category: 'evaluation',
    short: {
      en: 'A locked specification of dataset version, cohort, channels, windowing, preprocessing, data split, and metric.',
      zh: '锁定数据集版本、被试队列、通道集合、时间窗、预处理、划分方式与指标的完整评测规格。',
    },
    detail: {
      en: 'Scores are only directly comparable inside the same fixed protocol. Comparing two methods evaluated on different cohorts, electrode layouts, or split rules mixes method differences with task difficulty.',
      zh: '只有在同一个固定协议下得到的分数才可以直接比较。将不同队列、不同电极布局或不同划分规则下的分数拿来对比，会把方法差异与任务难度相互混杂。',
    },
    links: [
      { label: { en: 'All 8 core protocols', zh: '全部 8 个核心协议' }, href: '/protocols/' },
      { label: { en: 'Start here', zh: '新手导览' }, href: '/start/#fixed-protocol' },
    ],
  },
  {
    id: 'balanced-accuracy',
    term: { en: 'Balanced accuracy', zh: '平衡准确率' },
    category: 'evaluation',
    short: {
      en: 'The unweighted mean of per-class recall, giving every class equal influence regardless of how often it appears.',
      zh: '各类别召回率的等权平均，无论各类样本多少，每个类别所占权重相同。',
    },
    detail: {
      en: 'In an imbalanced task such as oddball P300 or five-stage sleep, a classifier that always predicts the majority class can score high plain accuracy while achieving only the uniform chance level in balanced accuracy.',
      zh: '在奇异刺激 P300 或五期睡眠分期等类别不平衡任务中，总是预测多数类的分类器可以获得较高的普通准确率，但平衡准确率只会停留在随机水平。',
    },
    links: [
      { label: { en: 'Sleep-stage balance', zh: '睡眠分期的失衡' }, href: '/topics/sleep-staging/' },
      { label: { en: 'Reading a result', zh: '读懂结果' }, href: '/start/#reading-a-result' },
    ],
  },
  {
    id: 'chance-level',
    term: { en: 'Chance level', zh: '随机水平' },
    category: 'evaluation',
    short: {
      en: 'The expected balanced accuracy of uniform random guessing: 100% divided by the number of classes.',
      zh: '均匀随机猜测所能达到的期望平衡准确率：100% 除以类别总数。',
    },
    detail: {
      en: 'Chance is 50% on two-class tasks, 20% on five-stage sleep staging, and 2.5% on 40-class SSVEP. A raw percentage cannot be interpreted without its protocol’s chance line.',
      zh: '二分类任务的随机水平为 50%，五期睡眠分期为 20%，40 类 SSVEP 为 2.5%。离开所在协议的随机水平，单个百分比数字本身无法解读。',
    },
    links: [
      { label: { en: 'Reading a result', zh: '读懂结果' }, href: '/start/#reading-a-result' },
      { label: { en: 'Explore map', zh: '交互图谱' }, href: '/explore/' },
    ],
  },
  {
    id: 'descriptive-interval',
    term: { en: 'Descriptive 95% interval', zh: '描述性 95% 区间' },
    category: 'evaluation',
    short: {
      en: 'An interval summarizing variation across held-out participants, explicitly labeled descriptive when training folds overlap.',
      zh: '刻画留出被试之间波动范围的区间；当交叉验证训练集存在重叠时，明确标为描述性区间。',
    },
    detail: {
      en: 'Because cross-validation folds share training participants, standard independence assumptions do not strictly hold. Printing the interval alongside the point estimate shows whether a result clears chance or overlaps another configuration.',
      zh: '由于交叉验证折共享部分训练被试，严格独立性假设并不完全成立。将区间与点估计并列展示，有助于判断结果是否离开随机水平，或与另一配置区间重叠。',
    },
    links: [
      { label: { en: 'Motor imagery & rest', zh: '运动想象与静息' }, href: '/protocols/mi-rest/' },
      { label: { en: 'Start here', zh: '新手导览' }, href: '/start/#reading-a-result' },
    ],
  },
  {
    id: 'participant-bootstrap',
    term: { en: 'Participant bootstrap', zh: '被试自助重采样' },
    category: 'evaluation',
    short: {
      en: 'Resampling held-out participants with replacement (typically 10,000 draws) to compute the 2.5th–97.5th percentiles of the equal-participant mean.',
      zh: '以被试为单位进行有放回重采样（通常 10,000 次），取等权被试均值的 2.5% 与 97.5% 分位数。',
    },
    detail: {
      en: 'Resampling trials instead of people would treat correlated windows from the same person as independent and produce misleadingly narrow intervals. Resampling people reflects real person-to-person spread.',
      zh: '如果按试次而非按被试重采样，会把同一被试高度相关的时间窗当成独立样本，导致区间偏窄。按被试重采样能更真实地反映个体间差异。',
    },
    links: [
      { label: { en: 'Core protocols', zh: '核心协议' }, href: '/protocols/' },
    ],
  },
  {
    id: 'paired-contrast',
    term: { en: 'Paired contrast', zh: '配对差值比较' },
    category: 'evaluation',
    short: {
      en: 'The per-participant difference between two methods scored on the exact same people and folds, summarized with its own interval.',
      zh: '两种方法在同一批被试和相同折上逐人相减得到的差值，并附该差值自身的区间。',
    },
    detail: {
      en: 'Two marginal intervals can overlap even when one method scores consistently above the other on almost every individual, because shared person-to-person variation cancels out in the paired difference. Where multiple planned contrasts are tested together, Bonferroni-adjusted intervals govern the reading.',
      zh: '由于被试个体基线差异在逐人配对相减时会抵消，两个边缘区间重叠时，配对差值区间仍可能完全离开零。同时检验多个计划内比较时，以经 Bonferroni 校正的区间为准。',
    },
    links: [
      { label: { en: 'SSVEP · 8 channels contrasts', zh: 'SSVEP · 8 通道配对差值' }, href: '/protocols/beta-8ch/' },
      { label: { en: 'P300 target contrasts', zh: 'P300 目标配对差值' }, href: '/protocols/p300-target/' },
    ],
  },
  {
    id: 'macro-f1',
    term: { en: 'Macro F1', zh: '宏平均 F1' },
    category: 'evaluation',
    short: {
      en: 'The unweighted average of the F1 score (harmonic mean of precision and recall) across all classes.',
      zh: '对所有类别的 F1 分数（精确率与召回率的调和平均）取等权平均。',
    },
    detail: {
      en: 'Reported beside balanced accuracy on every accuracy protocol to surface precision-versus-recall imbalances across classes.',
      zh: '在每个准确率协议上与平衡准确率并列报告，用于呈现不同类别间精确率与召回率的不均衡情况。',
    },
    links: [
      { label: { en: 'Core benchmark matrix', zh: '核心基准矩阵' }, href: '/#overview' },
    ],
  },
  {
    id: 'participant-disjoint',
    term: { en: 'Participant-disjoint split', zh: '被试不重叠划分' },
    category: 'evaluation',
    short: {
      en: 'A cross-validation split in which every recording from a given person stays strictly in either the training fold or the test fold.',
      zh: '同一被试的全部记录严格只出现在训练折或测试折一侧的交叉验证划分方式。',
    },
    detail: {
      en: 'Keeping people disjoint prevents a model from recognizing a person’s resting signature or cap impedance rather than the target mental state, directly measuring zero-shot transfer to an unseen person.',
      zh: '保持被试不重叠可防止模型依靠识别个人基线或电极阻抗而非目标脑状态得分，从而直接衡量向新被试的迁移能力。',
    },
    links: [
      { label: { en: 'Fixed protocols', zh: '固定协议' }, href: '/start/#fixed-protocol' },
      { label: { en: 'Later sessions (same person)', zh: '后续会话（同一被试）' }, href: '/topics/later-sessions/' },
    ],
  },
  {
    id: 'idle-false-activation',
    term: { en: 'Idle false activation & abstention', zh: '空闲误触发与拒识' },
    category: 'evaluation',
    short: {
      en: 'Firing a command when the user is idle (false activation) versus intentionally declining to output a command (abstention).',
      zh: '用户处于空闲状态时系统错误发出指令（误触发），以及解码器主动拒绝输出判断（拒识）。',
    },
    detail: {
      en: 'A decoder can show 0% false activations simply by abstaining on almost every command. On the idle protocol, command detection and idle false activation must always be read together as a two-axis trade-off.',
      zh: '一个几乎始终拒识的解码器也能拿到 0% 误触发率。在空闲协议上，指令检出率与空闲误触发率必须放在一起作为二维权衡来读。',
    },
    links: [
      { label: { en: 'Idle & command protocol', zh: '空闲与指令协议' }, href: '/protocols/idle/' },
      { label: { en: 'When not to act', zh: '何时不该执行' }, href: '/topics/when-not-to-act/' },
    ],
  },
  {
    id: 'percentage-points',
    term: { en: 'Percentage points', zh: '百分点（pp）' },
    abbrev: 'pp',
    category: 'evaluation',
    short: {
      en: 'The arithmetic difference between two percentages (for example, moving from 50% to 60% is a change of +10.0 pp).',
      zh: '两个百分数之间的算术差值（例如从 50% 变为 60%，变化量为 +10.0 pp）。',
    },
    detail: {
      en: 'Using percentage points avoids ambiguity with relative percent change. All paired contrasts and interval widths on this site are stated in pp.',
      zh: '使用百分点（pp）可避免与相对变化百分比混淆。本站所有配对差值与区间宽度均以 pp 表示。',
    },
    links: [
      { label: { en: 'Start here', zh: '新手导览' }, href: '/start/' },
    ],
  },

  /* --- Methods & models (12) ---------------------------------------------- */
  {
    id: 'frozen-probe',
    term: { en: 'Frozen probe', zh: '冻结探针' },
    category: 'methods',
    short: {
      en: 'Evaluating a pretrained encoder with all its weights locked, fitting only a lightweight linear classifier on its extracted features.',
      zh: '锁定预训练编码器的全部权重不更新，仅在其提取的特征上拟合一个轻量线性分类器的评测方式。',
    },
    detail: {
      en: 'A frozen probe tests what the pretrained representation makes linearly accessible under one reproducible recipe. It does not establish what task-specific fine-tuning might reach.',
      zh: '冻结探针在同一可复现配方下检验预训练表征在线性可分层面提供了什么信息，不代表针对任务微调后可能达到的水平。',
    },
    links: [
      { label: { en: 'Foundation-encoder overview', zh: '基础模型编码器总览' }, href: '/methods/#foundation' },
      { label: { en: 'Does pretraining help?', zh: '预训练有用吗？' }, href: '/topics/does-pretraining-help/' },
    ],
  },
  {
    id: 'foundation-encoder',
    term: { en: 'Foundation encoder', zh: '基础模型编码器' },
    category: 'methods',
    short: {
      en: 'A large neural network pretrained via self-supervised objectives on many public EEG corpora before being tested on downstream tasks.',
      zh: '先在大量公开 EEG 语料上经自监督预训练，再迁移到下游任务评测的大型神经网络编码器。',
    },
    detail: {
      en: 'Examples on this site include LaBraM, CBraMod, EEGPT, REVE, LUNA, ST-EEGFormer, BrainOmni, CodeBrain, EEGMamba, ERP-FM, SingLEM, and ZUNA. Each checkpoint is tracked with its parameter count, weights licence, and pretraining corpus record.',
      zh: '本站评测的代表模型包括 LaBraM、CBraMod、EEGPT、REVE、LUNA、ST-EEGFormer、BrainOmni、CodeBrain、EEGMamba、ERP-FM、SingLEM 与 ZUNA。每个检查点均记录参数量、权重许可及预训练数据清单核查结果。',
    },
    links: [
      { label: { en: 'Foundation-encoder overview', zh: '基础模型编码器总览' }, href: '/methods/#foundation' },
      { label: { en: 'Methods index', zh: '方法索引' }, href: '/methods/' },
    ],
  },
  {
    id: 'readout-head',
    term: { en: 'Readout head & ridge head', zh: '分类头与岭回归分类头' },
    category: 'methods',
    short: {
      en: 'The small final classifier attached to extracted features; a ridge head is an L2-regularized linear classifier fit on standardized training features.',
      zh: '接在特征提取之后的轻量末层分类器；岭回归分类头是在标准化训练特征上拟合的 L2 正则线性分类器。',
    },
    detail: {
      en: 'Standardizing features on the training fold alone prevents test-fold statistics from leaking into scaling. Fixing the ridge penalty keeps every frozen encoder on an identical readout budget.',
      zh: '仅在训练折上拟合标准化参数可避免测试折统计量泄露。固定岭回归正则系数让所有冻结编码器处于一致的分类头预算下。',
    },
    links: [
      { label: { en: 'Model adaptation', zh: '模型适配' }, href: '/topics/model-adaptation/' },
      { label: { en: 'Does pretraining help?', zh: '预训练有用吗？' }, href: '/topics/does-pretraining-help/' },
    ],
  },
  {
    id: 'spectral-ridge',
    term: { en: 'Spectral ridge', zh: 'Spectral ridge（频带特征岭回归）' },
    category: 'methods',
    short: {
      en: 'A fast classical baseline that summarizes EEG windows by their frequency-band power spectrum and fits an L2-regularized linear classifier.',
      zh: '提取 EEG 时间窗的频带功率特征，并用 L2 正则线性分类器拟合的快速经典基线方法。',
    },
    detail: {
      en: 'Spectral ridge captures steady rhythmic patterns such as sleep oscillations and alpha/beta shifts, while ignoring exact time-locked phase waveforms such as P300.',
      zh: 'Spectral ridge 能有效刻画睡眠节律及 alpha/beta 频带变化等稳态频谱模式，但会忽略 P300 等精确锁时的时域相位波形。',
    },
    links: [
      { label: { en: 'Other measured baselines (Methods)', zh: '其他已评测基线（方法页）' }, href: '/methods/#other-evaluated' },
      { label: { en: 'Sleep staging', zh: '睡眠分期' }, href: '/protocols/sleep-scalp/' },
    ],
  },
  {
    id: 'csp-lda',
    term: { en: 'CSP + LDA', zh: '共空间模式与线性判别分析（CSP + LDA）' },
    abbrev: 'CSP+LDA',
    category: 'methods',
    short: {
      en: 'Common Spatial Patterns projects multi-channel EEG to maximize variance contrast between two classes, followed by Linear Discriminant Analysis.',
      zh: '共空间模式（CSP）通过空间投影放大两类信号的方差对比，随后接线性判别分析（LDA）分类。',
    },
    detail: {
      en: 'A workhorse classical pipeline for motor imagery and oscillatory band-power tasks; extended via one-vs-rest for multiclass protocols and omitted on 40-class SSVEP where it does not apply.',
      zh: '运动想象与节律功率任务中的经典流程；在多分类协议中以一对多方式扩展，不适用于 40 类 SSVEP。',
    },
    links: [
      { label: { en: 'CSP+LDA method page', zh: 'CSP+LDA 方法页' }, href: '/methods/csp-lda/' },
    ],
  },
  {
    id: 'cca-fbcca',
    term: { en: 'CCA & FBCCA', zh: '典型相关分析与滤波器组 CCA（CCA 与 FBCCA）' },
    abbrev: 'FBCCA',
    category: 'methods',
    short: {
      en: 'Training-free frequency-matching methods that correlate scalp EEG against synthetic sine–cosine templates; Filter-Bank CCA weights multiple harmonic sub-bands.',
      zh: '无需训练数据的频率匹配方法，将头皮 EEG 与人工正余弦参考模板做相关；滤波器组 CCA（FBCCA）进一步对多个谐波子带加权融合。',
    },
    detail: {
      en: 'Because CCA and FBCCA rely on the known flicker frequencies rather than labeled calibration trials, they serve as strong training-free references on both 8-channel and 4-channel BETA SSVEP.',
      zh: '由于 CCA 与 FBCCA 依靠已知闪烁频率而非校准试次工作，它们在 BETA 的 8 通道与 4 通道 SSVEP 协议上都是重要的免训练参考方法。',
    },
    links: [
      { label: { en: 'FBCCA method page', zh: 'FBCCA 方法页' }, href: '/methods/fbcca/' },
      { label: { en: 'Standard CCA page', zh: 'Standard CCA 页面' }, href: '/methods/cca/' },
    ],
  },
  {
    id: 'etrca',
    term: { en: 'eTRCA', zh: '集成任务相关成分分析（eTRCA）' },
    abbrev: 'eTRCA',
    category: 'methods',
    short: {
      en: 'Ensemble Task-Related Component Analysis learns spatial filters from labeled SSVEP calibration trials to maximize reproducibility across repeats.',
      zh: '利用带标签的 SSVEP 校准试次学习空间滤波器，使同一目标在重复试次间具有高一致性。',
    },
    detail: {
      en: 'Unlike training-free CCA, eTRCA requires labeled calibration trials for each target frequency, making it a central baseline in the calibration-budget and dry-vs-wet transfer studies.',
      zh: '与免训练的 CCA 不同，eTRCA 需要每个目标频率的校准试次，因此常用于校准预算与干湿电极迁移专题评测。',
    },
    links: [
      { label: { en: 'Calibration budget', zh: '需要多少校准？' }, href: '/topics/calibration-budget/' },
      { label: { en: 'Dry vs. wet electrodes', zh: '干电极与湿电极' }, href: '/topics/dry-vs-wet/' },
    ],
  },
  {
    id: 'xdawn',
    term: { en: 'xDAWN spatial filtering', zh: 'xDAWN 空间滤波' },
    abbrev: 'xDAWN',
    category: 'methods',
    short: {
      en: 'A supervised spatial filter designed to enhance the signal-to-noise ratio of time-locked evoked potentials such as P300.',
      zh: '专门用于提升 P300 等锁时诱发电位信噪比的有监督空间滤波方法。',
    },
    detail: {
      en: 'On the core matrix, xDAWN appears in two classical ERP pipelines: xDAWN+LDA and XDAWNCov+TS+LR (which combines xDAWN-filtered template covariances with Riemannian tangent-space logistic regression).',
      zh: '在核心矩阵中，xDAWN 以两种经典 ERP 流程出现：xDAWN+LDA，以及将 xDAWN 模板协方差与黎曼切空间逻辑回归结合的 XDAWNCov+TS+LR。',
    },
    links: [
      { label: { en: 'xDAWN method page', zh: 'xDAWN 方法页' }, href: '/methods/xdawn/' },
      { label: { en: 'P300 target ERP', zh: 'P300 目标 ERP' }, href: '/protocols/p300-target/' },
    ],
  },
  {
    id: 'riemannian',
    term: { en: 'Riemannian TS+LR & MDM', zh: '黎曼几何 TS+LR 与 MDM' },
    abbrev: 'TS+LR',
    category: 'methods',
    short: {
      en: 'Geometry-aware classifiers operating directly on symmetric positive-definite channel covariance matrices: Tangent Space + Logistic Regression and Minimum Distance to Mean.',
      zh: '直接在对称正定通道协方差矩阵流形上工作的几何分类方法：切空间加逻辑回归（TS+LR）与最小均值距离（MDM）。',
    },
    detail: {
      en: 'Because EEG channel covariances lie on a curved manifold rather than flat Euclidean space, Riemannian metrics respect matrix geometry and often require no neural-network hyperparameter search.',
      zh: 'EEG 通道协方差矩阵位于弯曲的黎曼流形而非平坦欧氏空间中，黎曼度量尊重矩阵几何结构，且无需复杂的神经网络超参数搜索。',
    },
    links: [
      { label: { en: 'Riemannian methods page', zh: '黎曼方法页' }, href: '/methods/riemannian/' },
    ],
  },
  {
    id: 'compact-neural-net',
    term: { en: 'Compact neural network', zh: '轻量神经网络' },
    category: 'methods',
    short: {
      en: 'A small convolutional architecture (typically a few thousand to tens of thousands of parameters) trained from scratch on one protocol’s training folds.',
      zh: '参数量通常在数千到数万之间、直接从头在单个协议训练折上训练的小型卷积神经网络。',
    },
    detail: {
      en: 'Core-matrix compact networks include EEGNet, ShallowFBCSPNet, and Deep4Net. Each encodes temporal and spatial filtering layers tailored to multi-channel EEG.',
      zh: '核心矩阵中的轻量神经网络包括 EEGNet、ShallowFBCSPNet 与 Deep4Net，均包含针对多通道 EEG 设计的时间滤波与空间滤波层。',
    },
    links: [
      { label: { en: 'EEGNet page', zh: 'EEGNet 页面' }, href: '/methods/eegnet/' },
      { label: { en: 'ShallowFBCSPNet page', zh: 'ShallowFBCSPNet 页面' }, href: '/methods/shallowfbcspnet/' },
    ],
  },
  {
    id: 'lora-adaptation',
    term: { en: 'LoRA & model adaptation', zh: 'LoRA 与模型适配' },
    abbrev: 'LoRA',
    category: 'methods',
    short: {
      en: 'LoRA inserts small trainable factorized adapter matrices into a pretrained encoder instead of updating every parameter.',
      zh: '低秩适配（LoRA）在预训练编码器中插入少量可训练分解适配矩阵，而不必更新全部参数。',
    },
    detail: {
      en: 'The model-adaptation experiments compare head-only updates, last-block updates, and LoRA (r = 4) under a fixed recipe on EEGMAT, reporting paired changes and how many participants improved or declined.',
      zh: '模型适配实验在 EEGMAT 上按固定配方对比只训分类头、更新最后一个 Transformer 块与 LoRA（r = 4），并报告配对变化及上升与下降的被试人数。',
    },
    links: [
      { label: { en: 'Which part to update?', zh: '该更新哪一部分？' }, href: '/topics/model-adaptation/' },
    ],
  },
  {
    id: 'random-init-control',
    term: { en: 'Random-initialization control', zh: '随机初始化对照' },
    category: 'methods',
    short: {
      en: 'Running the exact same neural encoder architecture with fresh random weights instead of pretrained weights to isolate what pretraining actually adds.',
      zh: '保持神经网络编码器架构完全不变，将预训练权重替换为重新随机初始化的权重，以检验预训练本身带来的实际作用。',
    },
    detail: {
      en: 'A frozen random convolutional or transformer backbone can still act as a useful nonlinear feature projection. Comparing pretrained weights against three random initializations separates architecture bias from pretraining gains.',
      zh: '即使是随机初始化的冻结卷积或 Transformer 主干，也能起到非线性特征投影的作用。与三次随机初始化对照比较，可以将架构偏置与预训练收益区分开来。',
    },
    links: [
      { label: { en: 'Does pretraining help?', zh: '预训练有用吗？' }, href: '/topics/does-pretraining-help/' },
    ],
  },

  /* --- Governance & data (6) ---------------------------------------------- */
  {
    id: 'open-register',
    term: { en: 'Open register', zh: '开放登记册' },
    category: 'governance',
    short: {
      en: 'Two public catalogues — one for datasets and one for models — listing every EEG resource we track and how far it has been verified.',
      zh: '面向数据集与模型的两份公开目录，列出本站追踪的所有 EEG 资源及其核验进度。',
    },
    detail: {
      en: 'Anything can be listed on the register regardless of gating or rights status, whereas score tables only publish results that clear rights review and end-to-end file verification.',
      zh: '无论访问是否受限或条款状态如何，任何资源都可列入开放登记册；而分数表只发布通过权利审查并完成端到端文件核验的结果。',
    },
    links: [
      { label: { en: 'Dataset register', zh: '数据集登记册' }, href: '/datasets/register/' },
      { label: { en: 'Model register', zh: '模型登记册' }, href: '/methods/register/' },
    ],
  },
  {
    id: 'verification-ladder',
    term: { en: 'Verification ladder (Steps 1–5)', zh: '五步核验阶梯（第 1–5 步）' },
    category: 'governance',
    short: {
      en: 'A five-step scale tracking how thoroughly a dataset or model has been checked, from listing its official record (Step 1) to entering the core matrix (Step 5).',
      zh: '用五个步骤记录数据集或模型的核验深度：从第 1 步记录官方来源，到第 5 步进入核心协议矩阵。',
    },
    detail: {
      en: 'Datasets progress through Listed, Read, Traced, Run, and In the matrix; models progress through Identified, Terms recorded, Files checked, Scored here, and In the matrix. Gated data and suspected re-uploads stay capped at Step 1.',
      zh: '数据集依次经过已列出、已读取、已追溯、已运行、已进入核心矩阵；模型依次经过已识别、已记录条款、已检查文件、已在本站评分、已进入核心矩阵。需授权数据与疑似转传均停留在第 1 步。',
    },
    links: [
      { label: { en: 'Dataset steps', zh: '数据集核验步骤' }, href: '/datasets/register/#levels' },
      { label: { en: 'Model steps', zh: '模型核验步骤' }, href: '/methods/register/#levels' },
    ],
  },
  {
    id: 'pretraining-exposure',
    term: { en: 'Pretraining exposure', zh: '是否出现在预训练数据中' },
    category: 'governance',
    short: {
      en: 'A sourced record stating whether a benchmark dataset appears in a foundation model’s published pretraining corpus list, or whether no list is published.',
      zh: '基于来源记录的说明：标明某一评测数据集是否出现在基础模型作者公开的预训练数据清单中，或作者未公开清单。',
    },
    detail: {
      en: 'Exposure is documented per cell rather than hidden or treated as an automatic disqualification, so readers can interpret cells flagged “In pretraining list” or “Exposure unknown” with full context.',
      zh: '该信息按模型与数据集单元格逐一注明，既不隐瞒也不做机械剔除，让读者在看到“在作者的预训练清单中”或“未知”标注时有完整背景可依。',
    },
    links: [
      { label: { en: 'Foundation-encoder overview', zh: '基础模型编码器总览' }, href: '/methods/#foundation' },
    ],
  },
  {
    id: 'aggregate-only',
    term: { en: 'Aggregate-only publication', zh: '仅发布聚合结果' },
    category: 'governance',
    short: {
      en: 'Publishing only cohort-level summary statistics — never raw EEG recordings, individual participant scores, or redistributed model weights.',
      zh: '只发布队列层面的汇总统计量，绝不发布原始 EEG 记录、单个被试分数或再分发模型权重。',
    },
    detail: {
      en: 'This boundary protects participant privacy, respects upstream dataset and model licences, and keeps every downloadable JSON/CSV file lightweight and auditable.',
      zh: '这一边界既保护被试隐私、尊重上游数据集与模型的许可条款，也使每个可下载的 JSON/CSV 文件保持轻量且可审计。',
    },
    links: [
      { label: { en: 'Data use & privacy', zh: '数据使用与隐私（英文）' }, href: '/data-use/' },
      { label: { en: 'Data & API', zh: '数据与 API' }, href: '/api/' },
    ],
  },
  {
    id: 'hold',
    term: { en: 'Publication hold', zh: '暂缓发布' },
    category: 'governance',
    short: {
      en: 'Withholding scores when a dataset’s rights terms, timing integrity, consent record, or experimental sanity check has an unresolved problem.',
      zh: '当数据集的权利条款、时间对齐完整性、知情同意记录或实验核查存在未解问题时，暂缓发布分数。',
    },
    detail: {
      en: 'Held sources are listed openly with the specific reason rather than silently dropped, preventing survivorship bias in the benchmark record.',
      zh: '暂缓发布的来源都会公开列出并写明具体原因，而不会悄然删除，从而避免基准记录出现幸存者偏差。',
    },
    links: [
      { label: { en: 'Releases & holds register', zh: '发布记录与暂缓登记册' }, href: '/releases/' },
      { label: { en: 'Checked end to end', zh: '从头核到尾' }, href: '/topics/data-quality/' },
    ],
  },
  {
    id: 'provenance-hash',
    term: { en: 'Provenance & audit hash', zh: '溯源与审计哈希' },
    category: 'governance',
    short: {
      en: 'Cryptographic SHA-256 digests pinning each released JSON/CSV file, protocol specification, and archived Zenodo record.',
      zh: '使用 SHA-256 加密摘要锁定每次发布的 JSON/CSV 文件、协议定义以及 Zenodo 归档记录。',
    },
    detail: {
      en: 'Every published figure on the site traces back to a leaf value in a served data file whose SHA-256 digest is recorded in the release archive, letting anyone verify that a number has not drifted.',
      zh: '本站展示的每个已发布数字都可追溯到站内数据文件中的具体叶节点，其 SHA-256 摘要记录在发布归档中，任何人都可独立核对。',
    },
    links: [
      { label: { en: 'Release archive', zh: '发布归档' }, href: '/releases/archive/' },
      { label: { en: 'Data & API', zh: '数据与 API' }, href: '/api/' },
    ],
  },
];

export const glossaryById = Object.fromEntries(glossaryEntries.map(e => [e.id, e])) as Record<string, GlossaryEntry>;

export const glossaryCopy = {
  en: {
    docTitle: 'Glossary: EEG decoding, evaluation & governance terms',
    h1: 'Glossary',
    eyebrow: 'Reference',
    dek: 'Plain-language definitions of the signals, statistical intervals, decoding families, and verification rules used across BCI Report.',
    allCategory: 'All terms',
    searchLabel: 'Filter',
    searchPlaceholder: 'Search terms, abbreviations, or definitions…',
    countTpl: 'Showing {shown} of {total} terms',
    empty: 'No glossary term matches that filter. Try clearing the search box or switching category.',
    whereItMatters: 'Where it matters:',
    fullEntry: 'Full entry in Glossary →',
    closePopover: 'Close',
    permalinkLabel: 'Link to term',
    startLink: 'New to EEG decoding? Read the five-minute Start here guide →',
  },
  zh: {
    docTitle: '术语表：EEG 解码、评测与治理概念',
    h1: '术语表',
    eyebrow: '参考',
    dek: '用平实语言说明 BCI Report 全站使用的脑电信号、统计区间、解码方法与核验规则。',
    allCategory: '全部术语',
    searchLabel: '筛选',
    searchPlaceholder: '搜索术语、缩写或解释…',
    countTpl: '显示 {shown} / {total} 条术语',
    empty: '没有符合条件的术语。可以清空搜索框或切换分类。',
    whereItMatters: '相关页面：',
    fullEntry: '在术语表中查看完整词条 →',
    closePopover: '关闭',
    permalinkLabel: '链接到此术语',
    startLink: '初次接触 EEG 解码？阅读五分钟新手导览 →',
  },
} satisfies Record<Locale, unknown>;
