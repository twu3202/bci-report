/**
 * Chinese for every English sentence of random-init-controls-update.json that the page prints, keyed by the exact
 * English (a pure map; random-init.ts looks a sentence up and throws when one is missing). Digits as the English
 * writes them: 1,200, 10,000, 2.6e-6, N(0, 0.02), 250 Hz, 0.25 s.
 */
export const riZh: Record<string, string> = {
  // design
  'The published frozen-probe recipe with only the weights changed: the published 250 Hz microvolt windows (2 s; a 30 s sleep epoch is the mean of the pooled features of 15 two-second segments), recorded channels only, each encoder’s published input view and pooling, strict fp32, and the published participant-disjoint folds, five per task.':
    '沿用已发布的冻结探针方案，只换权重：已发布的 250 Hz 微伏时间窗（2 s；一个 30 s 的睡眠片段取 15 个两秒段池化特征的均值），只用记录到的通道，每个编码器沿用已发布的输入视图与池化方式，严格 fp32，以及已发布的被试互不重叠的折，每个任务五折。',
  'Fixed readout': '固定分类头',
  'Train-selected readout': '训练集内选定分类头',
  'The published rows’ head: ridge, alpha 100, on features standardized on the training folds, class-balanced.':
    '已发布各行的分类头：岭回归，alpha 100，特征在训练折上标准化，类别平衡。',
  'Alpha chosen among 100, 10,000 and 1 on inner-validation people drawn from the outer-training people only, then refit on all outer-training people.':
    'alpha 在 100、10,000 和 1 之间选择，只用从外层训练被试中抽出的内层验证被试，然后在全部外层训练被试上重新拟合。',
  'Each encoder’s own upstream constructor, built on CPU after fixed seeds (the published controls’ seeds); every parameter and buffer of the encoder is replaced, and the input view, channel tables, electrode positions, pooling, head and folds stay as published.':
    '每个编码器用其上游自带的构造函数，在设定固定随机种子（与已发布对照相同的种子）之后于 CPU 上构建；编码器的每个参数和缓冲区都被替换，输入视图、通道表、电极位置、池化、分类头和折都保持已发布的设置。',
  '10,000 paired participant draws (seed 20260920), 2.5 and 97.5 percentiles; each draw keeps a person’s pretrained and random values together.':
    '10,000 次被试配对抽样（随机种子 20260920），取 2.5 与 97.5 百分位；每次抽样都把同一个人的预训练值与随机初始化值放在一起。',
  'pretrained higher': '预训练更高',
  'random initializations higher': '随机初始化更高',
  'no difference shown': '未显示差别',
  // encoders' row notes (the published rows' footnotes)
  'Input removes the per-segment per-channel mean, as in the published row.': '输入去掉每段每通道的均值，与已发布的那一行相同。',
  'The authors’ downstream class uses a 1-based temporal index and Large may have been pretrained with a 0-based one, so its temporal sinusoid may sit one position off; this concerns the pretrained arm’s input handling.':
    '作者的下游类使用从 1 开始的时间索引，而 Large 预训练时可能用的是从 0 开始的索引，所以它的时间正弦编码可能错开一个位置；这涉及预训练组的输入处理。',
  'Each channel is encoded independently, and the tokenizer leaves the last 0.25 s of each 2 s segment unseen, as in the published row.':
    '每个通道独立编码，分词器不读取每个 2 s 段的最后 0.25 s，与已发布的那一行相同。',
  // row notes
  'Its published pretrained interval includes chance.': '它已发布的预训练区间包含机会水平。',
  'A five-class extension of the published binary train-selected readout, with no published reproduction.':
    '这是已发布的二分类训练集内选定分类头向五分类的扩展，没有已发布的复现。',
  'The lower bound is exactly zero in exact arithmetic, so the interval includes zero.': '按精确算术，下限正好为零，所以区间包含零。',
  // methods notes
  'Every arm ran on Local Ubuntu / CUDA with deterministic settings; the pretrained and random arms of a cell share the device and the session.':
    '每一组都在 Local Ubuntu / CUDA 上以确定性设置运行；同一单元格的预训练组与随机初始化组使用同一设备、同一会话。',
  'Each pretrained arm was re-extracted and matched its published cell before its random arms ran: identical predictions in all 15 cells, features bitwise equal in 12 and within 2.6e-6 for EEGMamba (CUDA kernel arithmetic).':
    '每个预训练组都在其随机初始化组运行之前重新提取，并与已发布的单元格一致：全部 15 个单元格的预测相同，其中 12 个的特征逐位相等，EEGMamba 的特征相差在 2.6e-6 以内（CUDA 内核运算所致）。',
  'SingLEM is its downstream-excluded checkpoint (singlem_downstream_excluded.pt), the checkpoint of the published row; ST-EEGFormer Base and Large are the official release files checkpoint-288.pth and large_weights_only_196.pth.':
    'SingLEM 使用排除了下游数据的检查点（singlem_downstream_excluded.pt），即已发布那一行的检查点；ST-EEGFormer Base 与 Large 为官方发布文件 checkpoint-288.pth 与 large_weights_only_196.pth。',
  'The published head reproduced all 15 published cells from their saved features; every random state matched its digest, frozen before the run; the train-selected head reproduced the 4 published LaBraM and CBraMod train-selected values.':
    '已发布的分类头从保存的特征复现了全部 15 个已发布的单元格；每个随机状态都与运行前固定的摘要一致；训练集内选定分类头复现了 LaBraM 与 CBraMod 的 4 个已发布的选定值。',
  'An export check rebuilt one of REVE Large’s three random initializations on CPU, re-extracted 64 of the 1,200 motor-imagery windows and matched the sealed features.':
    '一项导出检查在 CPU 上重建了 REVE Large 三次随机初始化中的一次，重新提取了 1,200 个运动想象时间窗中的 64 个，结果与封存的特征一致。',
  // required limitations
  'Each difference is for frozen encoders read by the published ridge head (alpha 100 on features standardized on the training folds, class-balanced); fine-tuning and adaptation are separate questions.':
    '每个差值都针对冻结编码器，由已发布的岭回归分类头读取（alpha 100，特征在训练折上标准化，类别平衡）；微调与适配是另外的问题。',
  'The random arm is each upstream constructor’s own initialization in the pinned environment (for example, REVE’s linear weights drawn from N(0, 0.02) and ST-EEGFormer’s channel-embedding projection starting at zero); three initializations with the published controls’ seeds, mean only, and the intervals are paired participant bootstraps conditional on those three.':
    '随机初始化组是每个上游构造函数在固定环境中自带的初始化（例如 REVE 的线性层权重取自 N(0, 0.02)，ST-EEGFormer 的通道嵌入投影从零开始）；三次初始化使用已发布对照的随机种子，只报告均值，区间是以这三次为条件的被试配对 bootstrap。',
  'Both arms of an encoder share its input view, pooling and feature width. Widths differ across encoders (EEGMamba keeps channels × 200 dimensions; SingLEM concatenates per-channel tokens), and random features can score well under a wide linear readout, so each difference is read within its encoder.':
    '同一编码器的两组共用输入视图、池化方式和特征宽度。不同编码器的宽度不同（EEGMamba 保留通道数 × 200 维；SingLEM 把各通道的 token 拼接起来），而在宽的线性读出下随机特征也可能得分不低，所以每个差值只在本编码器内解读。',
  'The train-selected readout changes the reading of three cells: ST-EEGFormer Large on MI/rest and on mental workload, and EEGMamba on mental workload.':
    '换成训练集内选定分类头后，有三个单元格的解读改变：ST-EEGFormer Large 在运动想象/静息和脑力负荷上，以及 EEGMamba 在脑力负荷上。',
  'Cohorts of 10 people on MI/rest, 36 on mental workload and 20 on sleep staging; the intervals are descriptive participant bootstraps that ignore cross-validation dependence, and with 15 intervals without multiplicity correction about one in twenty can exclude zero by chance.':
    '运动想象/静息有 10 名被试，脑力负荷 36 名，睡眠分期 20 名；区间是描述性的被试 bootstrap，没有考虑交叉验证带来的相关性；15 个区间未做多重比较校正，大约每二十个中会有一个仅因偶然而不包含零。',
  'Same task and recording setup with held-out people; cross-dataset, cross-day and deployment questions lie outside these results.':
    '同一任务、同一记录设置，被试为留出的被试；跨数据集、跨天和部署的问题不在这些结果的范围内。',
  // exposure and terms (the same Chinese as the release log's entry)
  'None of the three datasets is in these four models’ published pretraining lists (checked 2026-10-04; EEGMamba’s list read from its official code).':
    '这三个数据集都不在这四个模型已公布的预训练清单中（核查于 2026-10-04；EEGMamba 的清单读自其官方代码）。',
  'REVE Large under the REVE Responsible Use License v1.0 (reve-large @ 317531c7): aggregate scientific results only. ST-EEGFormer, SingLEM and EEGMamba under MIT. Downloaded and random weights stay local.':
    'REVE Large 适用 REVE Responsible Use License v1.0（reve-large @ 317531c7）：只发布聚合的科学结果。ST-EEGFormer、SingLEM 与 EEGMamba 为 MIT。下载的权重与随机权重都留在本地。',
};
