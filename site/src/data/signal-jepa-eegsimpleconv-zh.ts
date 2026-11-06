/**
 * The Chinese for the Signal-JEPA and EEGSimpleConv export's own prose (signal-jepa-eegsimpleconv-update.json), keyed by
 * the exact English: its notes (the comparator note with its slot), the comparison rule, the comparator label (owner
 * decision D57), the correction, the two directory notes, what is not published and the rights sentence. A pure map with
 * no imports, so a check module or a pipeline test can read it on its own; sjescText (signal-jepa-eegsimpleconv.ts)
 * throws on a missing key, and every translation carries exactly its English's numbers.
 *
 * Glossary (src/data/i18n.ts): a participant is 被试; three seeds are 三个随机种子; 20 epochs are 训练 20 轮 or 20 轮;
 * a readout head is 分类头.
 */
export const sjescZh: Record<string, string> = {
  // Notes, printed once under the section's table.
  'Signal-JEPA’s input: each window band-passed 0.5–40 Hz and resampled to 128 Hz, the format it was pretrained on, in microvolts, recorded channels only. The further-encoder panel follows its own input contract, so this row sits apart from it.':
    'Signal-JEPA 的输入：每个窗口先做 0.5–40 Hz 带通，再重采样到 128 Hz，即它预训练时的格式；保持微伏单位，只用记录到的通道。更多编码器一栏遵循另一套输入约定，所以这一行与它分开列出。',
  'Signal-JEPA’s difference is paired, on the same people, against this page’s EEGNet cell: 10,000 participant bootstrap draws, no multiplicity correction. EEGNet’s mean over its three seeds here is {eegnet_three_seed_mean}.':
    'Signal-JEPA 的差值是在同一批被试上与本页 EEGNet 单元格的配对比较：10,000 次被试 bootstrap 抽样，未做多重比较校正。EEGNet 在本协议上三个随机种子的均值为 {eegnet_three_seed_mean}。',
  'EEGSimpleConv: the mean of three seeds, at width 64 and the matrix’s 20-epoch budget, fixed before scoring. Its difference is from EEGNet’s mean over the same three seeds and is printed without an interval.':
    'EEGSimpleConv：三个随机种子的均值，宽度 64，矩阵的 20 轮训练预算，评分前固定。它的差值相对 EEGNet 在同样三个随机种子上的均值，不附区间。',
  'Signal-JEPA’s model card names Lee2019 (OpenBMI) as its pretraining data.':
    'Signal-JEPA 的模型卡写明其预训练数据为 Lee2019（OpenBMI）。',
  // The rule, once; the comparator label beside Signal-JEPA's difference (D57).
  'Each difference is a paired comparison with EEGNet on the same people.':
    '每个差值都是在同一批被试上与 EEGNet 的配对比较。',
  'against the matrix\'s one-seed EEGNet cell; training variance not included':
    '对照为矩阵中单种子的 EEGNet 单元格；未包含训练方差',
  // The correction to the released directory notes.
  'The model directory’s notes say Signal-JEPA was not downloaded or executed, and EEGSimpleConv not executed, for that release. Both were run the same day in a separate study on motor imagery & rest and arithmetic & rest; their results are on those two protocol pages.':
    '模型目录的备注说，那次发布没有下载或运行 Signal-JEPA，也没有运行 EEGSimpleConv。两者在同一天的另一项研究中，在运动想象与静息、心算与静息两个协议上运行；结果见这两个协议页面。',
  // The two directory notes (/methods/ cards).
  'Scored as a frozen encoder with a ridge head on motor imagery & rest and arithmetic & rest, beside the core matrix, with its own input adapter (0.5–40 Hz, 128 Hz). Aggregate results only; the weights are not redistributed. The note above is the released one.':
    '作为冻结编码器加岭回归分类头，在运动想象与静息、心算与静息两个协议上评分，列在核心矩阵旁边，使用它自己的输入适配（0.5–40 Hz、128 Hz）。只发布聚合结果，不再分发权重。上面的备注译自发布时的原文。',
  'Trained from scratch for 20 epochs on motor imagery & rest and arithmetic & rest, three seeds, beside the core matrix; the pages print the mean of the three seeds. The note above is the released one.':
    '在运动想象与静息、心算与静息两个协议上从零训练 20 轮，三个随机种子，列在核心矩阵旁边；页面给出三个随机种子的均值。上面的备注译自发布时的原文。',
  // What the release leaves out.
  'Per-person, per-fold and per-window values, predictions, features, fitted heads, trained weights and participant identifiers.':
    '逐被试、逐折与逐窗口的数值、预测、特征、拟合好的分类头、训练好的权重与被试标识。',
  'EEGSimpleConv’s per-seed balanced accuracies, their spread and range, and its per-seed intervals: only the mean of three seeds is published.':
    'EEGSimpleConv 每个随机种子的平衡准确率、它们的离散程度与范围，以及每个随机种子的区间：只发布三个随机种子的均值。',
  'An interval for EEGSimpleConv’s difference: the earlier study computed intervals per seed only.':
    'EEGSimpleConv 差值的区间：先前的研究只按每个随机种子计算了区间。',
  'Measured run times, and the machines and storage paths of the runs.':
    '实测的运行时间，以及运行所用的机器与存储路径。',
  'A partial fine-tuning arm, which was not run.':
    '部分微调的一组，它没有运行。',
  'The research aggregates, audits, reviews and handoffs themselves, pinned by SHA-256 in the release manifest because some carry private storage paths.':
    '研究汇总、审计、评审与交接记录本身；它们由发布清单中的 SHA-256 固定，因为其中一些带有私有存储路径。',
  // The rights sentence.
  'ds003810 (CC0-1.0) and EEGMAT (Open Data Commons Attribution License 1.0) keep their released records; aggregate results only. Signal-JEPA’s weights are MIT as its model card at revision 51232ee0 states; its code is BSD-3-Clause (braindecode 1.5.1); the weights are not redistributed. EEGSimpleConv’s code is BSD-3-Clause (braindecode 1.5.1) and the separate author repository’s licence is unclear; it was trained from scratch, and no trained weights are shared.':
    'ds003810（CC0-1.0）与 EEGMAT（Open Data Commons Attribution License 1.0）沿用已发布的记录；只发布聚合结果。Signal-JEPA 的权重为 MIT，依据其模型卡在版本 51232ee0 上的声明；代码为 BSD-3-Clause（braindecode 1.5.1）；不再分发权重。EEGSimpleConv 的代码为 BSD-3-Clause（braindecode 1.5.1），另有的作者代码仓库许可不明；它从零训练，不分享训练好的权重。',
};
