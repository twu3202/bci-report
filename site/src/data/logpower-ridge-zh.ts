/**
 * The Chinese for the log band-power ridge's own prose (logpower-ridge-update.json) and for the few sentences the site
 * module adds to it, keyed by the exact English, as eegpt-core-zh.ts is for EEGPT. A pure map with no imports, so a check
 * module can evaluate it on its own: logpowerText (logpower-ridge.ts) throws on a missing key, and every translation
 * carries exactly its English's numbers.
 *
 * Glossary (src/data/i18n.ts): a participant is 被试; a readout head is 分类头; "Spectral ridge" stays in English.
 */
export const logpowerZh: Record<string, string> = {
  // The definition, printed as the lede of each protocol section and of the methods section.
  'Five log band powers (1–4, 4–8, 8–13, 13–30 and 30–45 Hz) per channel on all recorded channels of the protocol, from one Hann periodogram of each published window after removing each channel\'s window mean and a per-window robust amplitude scaling, read by the core ridge head (alpha 100) on the published windows and participant-held-out folds.':
    '在协议的全部记录通道上，每个通道取五个对数频带功率（1–4、4–8、8–13、13–30 与 30–45 Hz）：对每个已发布的窗口先去除各通道的窗口均值，并做逐窗口的稳健幅度缩放，再计算一次 Hann 周期图；由核心的岭回归分类头（alpha 100）在已发布的窗口与留出被试的折上读出。',
  // Caveats: four on the protocol pages, two in the methods section.
  'Run as a broad-band control stated before scoring: 5 broad bands cannot resolve 40 targets 0.2 Hz apart.':
    '这是评分前就说明的宽频带对照：5 个宽频带无法分辨相隔 0.2 Hz 的 40 个目标。',
  'On these 1-second windows the 1–4 Hz band partly carries slow drift within the window and the slow ERP itself, as the Spectral ridge row’s lowest bins do.':
    '在这些 1 秒窗口上，1–4 Hz 频带部分反映窗口内的慢漂移和慢速 ERP 本身，Spectral ridge 一行最低的几个频点也是如此。',
  'The band-power rows in the pilot studies panels on this cohort come from their own input chains and are read on their own.':
    '试点研究页面各栏中这一队列上的频带功率各行来自它们自己的输入流程，单独阅读。',
  'Recording order on this protocol: the limits below ↓':
    '本协议的记录顺序：见下方“局限” ↓',
  'On sleep staging the 30-second spectrum is one long periodogram; the Spectral ridge row averages 29 Welch segments of 2 seconds, and the frozen encoders average 15 segments of 2 seconds.':
    '在睡眠分期上，30 秒的频谱是一个长周期图；Spectral ridge 一行平均 29 个 2 秒 Welch 段，冻结编码器平均 15 个 2 秒段。',
  'Alpha is fixed at 100, as for every published ridge row; it was not tuned for 5 features per channel.':
    'alpha 固定为 100，与每个已发布的岭回归行相同；没有针对每个通道 5 个特征调参。',
  // The two checks of the methods section: S2 (the train-selected alpha) and D1 (the microvolt view), parts around D1's figures.
  'Choosing the ridge alpha by the project\'s train-only rule (from 1, 100 and 10,000) in place of the fixed alpha 100 gave paired differences whose 95% intervals included zero on all seven protocols.':
    '按本项目只用训练数据的规则（从 1、100 与 10,000 中）选择岭回归的 alpha，而不是固定为 100，在全部七个协议上得到的配对差值，其 95% 区间都包含零。',
  'Computing the same 5 bands on the microvolt windows (250 Hz, no per-window scaling or clipping) in place of the scaled 200 Hz view gave paired differences whose 95% intervals included zero on six protocols; on the 4-channel BETA protocol the difference, scaled view minus microvolt view, was':
    '在微伏窗口上（250 Hz，不做逐窗口缩放或截断）计算相同的 5 个频带，代替缩放后的 200 Hz 视图，在六个协议上得到的配对差值，其 95% 区间都包含零；在 4 通道 BETA 协议上，缩放视图减微伏视图之差为',
  ' (95% interval ': '（95% 区间 ',
  ' to ': ' 至 ',
  ')': '）',
  ', a small difference.': '，差异很小。',
  // What the release leaves out.
  'Per-window predictions, per-person scores, per-fold values and row identifiers.':
    '逐窗口的预测、每名被试的分数、每折的数值与行标识。',
  'Features, fitted scalers and heads, the ridge alpha chosen in each fold, and the inner validation scores.':
    '特征、拟合好的标准化器与分类头、每折选出的岭回归 alpha，以及内部验证分数。',
  'The values of two internal checks, a train-selected alpha and a microvolt input view, and their per-protocol differences: the methods entry prints their two approved summary lines.':
    '两项内部检查（按训练集选出的 alpha 与微伏输入视图）的数值及其逐协议差值：方法条目只给出它们经批准的两行汇总。',
  'An input view without window-mean removal, which was never scored.':
    '不去除窗口均值的输入视图，它从未评分。',
  'Bridge and validity-gate receipts beyond pass or fail.':
    '桥接检查与有效性门槛的记录中，通过或未通过之外的内容。',
  'Compute, hosts, paths and run times.':
    '计算资源、主机、路径与运行时间。',
  'The research protocol, aggregate, audit, reviews and handoffs themselves, pinned by SHA-256 in the release manifest.':
    '研究方案、汇总结果、审计、评审与交接记录本身；它们由发布清单中的 SHA-256 固定。',
  // The site module's line on mi-rest and arithmetic-rest while the NSP component study is served (plan M13): no figure.
  'On these windows and folds this is the same comparator as the third block of the panel on the components of Neural State Prediction on the pilot studies page →':
    '在这些窗口与折上，它与试点研究页面上 Neural State Prediction 组件一栏第三块中的对照是同一个 →',
};
