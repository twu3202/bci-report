/**
 * Chinese for foundation-checkpoints-update.json (LaBraM at Scale, REVE Small and the Quark-G step).
 *
 * fcZh: every payload sentence the pages print, keyed by its exact English. fcTemplateZh: the Quark-G templates
 * (Release Layout Plan §11.3), keyed by template id, with the same {slot} names as the payload's English templates;
 * foundation-checkpoints.ts throws on a missing id or a slot mismatch. Typed digits as the English writes them; where
 * the English says "six datasets" the Chinese says 六个数据集. Glossary: exposure 是否出现在预训练数据中, epoch 轮,
 * pp 百分点.
 */
export const fcZh: Record<string, string> = {
  // labels and the flag
  'early checkpoint (epoch 15 of 200)': '早期检查点（共 200 轮中的第 15 轮）',
  "its pretraining corpus includes this protocol's dataset": '其预训练语料包含本协议的数据集',
  // design
  'The published 250 Hz microvolt windows, resampled from 250 to 200 Hz (resample_poly 4, 5); 1 s and 2 s windows are one or two patches; sleep is the mean of the pooled features of 15 two-second segments; recorded channels only, with no padding or interpolation.':
    '已发布的 250 Hz 微伏时间窗，从 250 Hz 重采样到 200 Hz（resample_poly 4, 5）；1 s 与 2 s 的时间窗分别是一个或两个片段；睡眠取 15 个两秒段池化特征的均值；只用记录到的通道，不做填充或插值。',
  'Ridge, α = 100 (Cholesky), on train-fold-standardised features, class-balanced except on BETA; idle: a per-person logistic head with a calibration-only threshold and a trigger after two consecutive decisions.':
    '岭回归，α = 100（Cholesky），特征在训练折上标准化，除 BETA 外类别平衡；空闲协议：每人一个逻辑回归分类头，阈值只用校准数据设定，连续两次判定后触发。',
  'Participant-held-out: 5 folds, 7 on BETA.': '按被试留出：5 折，BETA 为 7 折。',
  "Cells: a descriptive participant bootstrap of the equal-person mean, 10,000 draws. Paired differences: a paired participant bootstrap, 10,000 draws, one draw matrix per dataset, with BETA's two montages resampled jointly.":
    '单元格：对按人等权的均值做描述性的被试 bootstrap，10,000 次抽样。配对差值：被试配对 bootstrap，10,000 次抽样，每个数据集一个抽样矩阵，BETA 的两种导联一起重抽。',
  'Extraction and heads are deterministic: each cell has one value.': '特征提取与分类头都是确定性的：每个单元格只有一个值。',
  // methods notes
  'The audit re-extracted sample windows of two LaBraM at Scale encoders, Quark-B and Molecule-L, with its own code and matched them.':
    '审计用自己的代码重新提取了 LaBraM at Scale 两个编码器（Quark-B 与 Molecule-L）的部分时间窗，结果一致。',
  'An export-stage check re-extracted sample windows of REVE Small on CPU and matched them.': '导出阶段的一项检查在 CPU 上重新提取了 REVE Small 的部分时间窗，结果一致。',
  'REVE Base, arithmetic and rest': 'REVE Base，心算与静息',
  'LaBraM, arithmetic and rest': 'LaBraM，心算与静息',
  // required limitations printed as the payload words them
  'If no true difference existed, about one in twenty of the per-protocol intervals would exclude zero by chance; the near-zero average of Quark-H minus Quark-L is made of differences in both directions, and the two BETA montages are the same people.':
    '如果真实差别都不存在，分协议的区间中大约每二十个会有一个因偶然而不含零；Quark-H 减 Quark-L 的平均接近零，是正负两个方向的差值相互抵消的结果；两种 BETA 导联是同一批被试。',
  "The Large encoders of LaBraM at Scale's Atom and Molecule collections are read the same way. Their pretraining lists include five of the core datasets, so their cells on motor imagery and rest, idle, arithmetic and rest, P300 target and semantic target carry the flag \"its pretraining corpus includes this protocol's dataset\". Atom and Molecule differ from Quark in corpus size, composition and input normalisation, so these rows stand on their own.":
    'LaBraM at Scale 的 Atom 与 Molecule 两个语料集的 Large 编码器，读取方式相同。它们的预训练数据清单包含五个核心数据集，所以它们在运动想象与静息、空闲、心算与静息、P300 目标与语义目标上的单元格带有标记「其预训练语料包含本协议的数据集」。Atom、Molecule 与 Quark 在语料规模、构成与输入归一化上都不同，所以这些行单独列出。',
  'REVE Small\'s encoder was released at epoch 15 of a 200-epoch schedule; every REVE Small value carries the label "early checkpoint (epoch 15 of 200)".':
    'REVE Small 的编码器发布于 200 轮训练计划中的第 15 轮；REVE Small 的每个数值都带有标签「早期检查点（共 200 轮中的第 15 轮）」。',
  "REVE Small's card does not restate its corpus; its exposure is read from the REVE corpus list (checked 2026-10-04), which includes none of the core datasets.":
    'REVE Small 的模型卡没有重述其语料；它是否出现在预训练数据中，依据 REVE 的语料清单（2026-10-04 核查），其中不含任何核心数据集。',
  "REVE Small reads its input as the REVE Base and Large rows do: each segment's per-channel mean is removed before dividing by 100; no sensitivity run was made for Small.":
    'REVE Small 的输入处理与 REVE Base、Large 各行相同：先去掉每个片段各通道的均值，再除以 100；没有为 Small 做敏感性分析。',
  "LaBraM at Scale's pooled features are global on idle; the published LaBraM idle row kept the channel axis.":
    '在空闲协议上，LaBraM at Scale 的池化特征是全局的；已发布的 LaBraM 空闲行保留了通道维。',
  'Idle is a within-person protocol: each row gives the cohort size, trial counts and window metrics, with no contrast.':
    '空闲是被试内的协议：每行给出队列人数、试次计数与窗口指标，不做对比。',
  // models
  'divided by 100': '除以 100',
  'a per-channel z-score over each segment, clipped at ±15': '每个片段内按通道做 z 分数，截断在 ±15',
  "each segment's per-channel mean removed, then divided by 100": '先去掉每个片段各通道的均值，再除以 100',
  'the mean of the patch tokens after the pretrained final LayerNorm': '经预训练的最后一层 LayerNorm 之后各片段 token 的均值',
  'attention pooling with the pretrained query token': '用预训练的查询 token 做注意力池化',
};

/** The Quark-G templates by id: the payload's English ids and slots, in Chinese. */
export const fcTemplateZh: Record<string, string> = {
  'T-LADDER-H3': 'Quark 序列：B、L、H 与 G',
  'T-READ': '在这个探针下，在 Quark-B、Quark-L 与 Quark-H 之间，发布的更大的编码器在这些协议上没有达到更高的平均平衡准确率。',
  'T-C4AVG': 'Quark-G 减 Quark-H（两个编码器在同一块 GPU 上运行）在六个数据集上按数据集加权平均为 {c4}（95% 区间 {lo} 至 {hi}）；探针的输入宽度在同一个固定惩罚下从 800 增至 1600，这一级差值包含这一变化。',
  'T-W': '同一个固定的岭回归探针（训练折上标准化的特征，α = 100）读取每个编码器；特征宽度从 200 到 400、800 再到 1600，所以每一级差值（包括 Quark-G 这一级）都包含同一惩罚下探针宽度的影响。',
  'T-REL': '每个 Quark 规模（包括 Quark-G）都有自己的预训练方案；这里比较的是发布时的编码器。',
  'T-AVG': '六个数据集各占六分之一；两种 BETA 导联是同一批 70 名被试，各占十二分之一。数值是 2 类、5 类与 40 类协议上平衡准确率的百分点，不是归一化的效应。区间只在这些数据集内重抽被试，不涵盖数据集的选择；三个分级汇总分别在两份协议中预先设定，没有做多重比较校正。',
  'T-C4CAP': 'Quark-G 减 Quark-H（两者在同一块 GPU 上）：被试配对 bootstrap，10,000 次抽样；探针的输入宽度在同一个固定惩罚下从 800 增至 1600。',
  'T-C4PP': '分协议看：Quark-G 在{lower_list}上低于 Quark-H，在{higher_list}上高于 Quark-H，每一级都包含探针输入宽度在同一个固定惩罚下从 800 增至 1600 的变化；其余 {k} 个区间包含零。如果真实差别都不存在，{intervals} 个区间中预计约有 {expected} 个会因偶然而不含零；平均值主要来自{top_two}，两种 BETA 导联是同一批被试。',
  'T-DEV': 'Quark-G 及其这一级所用的 Quark-H 对照在 Local Ubuntu / CUDA 上运行；表中的 Quark-H 单元格在 Local Ubuntu / CPU 上运行。GPU 上的重跑复现了这些单元格，只有 beta-4ch 上两个时间窗的预测不同：这一级相对 GPU 对照为 {b4step}（相对表中的单元格为 {b4disp}），与 Quark-G 的每一级一样，包含探针输入宽度在同一个固定惩罚下从 800 增至 1600 的变化。',
  'T-DEV-SHORT': '在 Local Ubuntu / CUDA 上运行；这一级以 GPU 上重跑的 Quark-H 为对照，并包含探针输入宽度在同一个固定惩罚下从 800 增至 1600 的变化（见主题页）。',
  'T-METH': '在 GPU 流程上，一个已发布的单元格（LaBraM，心算与静息）经重新提取，与已发布的数值一致。',
  'T-R4': 'Quark-G 减 Quark-H（两个编码器在同一块 GPU 上）：在六个数据集上按数据集加权平均为 {c4}（95% 区间 {lo} 至 {hi}）；探针的输入宽度在同一个固定惩罚下从 800 增至 1600，这一级差值包含这一变化。',
};
