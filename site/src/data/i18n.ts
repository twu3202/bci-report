/**
 * Interface copy in English and Chinese.
 *
 * Scope, as decided: the interface, the topic pages, the dataset and method
 * pages, the release log and the data API page are translated.
 * /data-use/ and 404 stay English-only — a policy text in two parallel versions
 * invites the question of which one binds, and the answer is not worth having to
 * give. Every link from a Chinese page to /data-use/ says it leads to English.
 *
 * What is NOT translated anywhere: dataset names, licence identifiers,
 * attribution strings, DOIs and model names. Those are citation material —
 * "CC BY 4.0" has one spelling, a credit belongs to the person who earned it,
 * and a translated DOI is a broken link.
 *
 * Nor is the release payload. Protocol steps, limitations, table details and
 * attributions render in English on the Chinese pages too, marked
 * `lang="en"`. That is a hard constraint as well as a choice: check-workbench.mjs
 * asserts the page-data and downloadable copies of the topic export are
 * byte-identical, and check_site_artifact.py pins its SHA-256 against the
 * review audit. Short interface labels that happen to come from the payload —
 * protocol titles, metric names, statuses — are mapped for display below,
 * keyed by their English value, which leaves the data files untouched. So are
 * the home page's model-directory notes and licence and rights-review notes
 * (directory-zh.json, `directoryText`), which a Chinese reader needs in order
 * to use the directory at all; licence identifiers stay as written.
 */
/*
 * Chinese glossary. One rendering per concept, following Chinese EEG / BCI /
 * cognitive-neuroscience usage rather than a literal gloss of the English.
 * check-workbench.mjs fails the build if a rejected rendering reappears.
 *
 *   participant / subject        被试            not 参与者, 受试者
 *   balanced accuracy            平衡准确率
 *   chance level                 随机水平
 *   frozen encoder               冻结编码器
 *   readout head / head          分类头          not 读出头
 *   constructor-random           随机初始化      not 构造器随机
 *   abstain (reject a decision)  拒识            not 弃权
 *   false activation             误触发          not 误激活
 *   cue-gated                    提示同步        not 提示门控
 *   mental workload              脑力负荷        not 心理负荷
 *   cognitive load               认知负荷        (faithful to the English page)
 *   full range                   极差            not 全距
 *   block (experimental)         组块            not 区块
 *   future blocks                后续组块        not 未来区块
 *   labeled calibration trials   校准试次        not 有标注试次 / N 个标注,
 *                                                which reads as N classes on a
 *                                                12-target task
 *   analytic reference           免训练参考      not 解析参考
 *   pretraining exposure         是否出现在预训练数据中   not 暴露
 *   privacy / metadata exposure  隐私暴露 / 元数据暴露   the only two places 暴露
 *                                                stands (rights-review notes);
 *                                                the lint allows nothing else
 *   participant-disjoint         被试不重叠
 *   session                      会话            (跨会话 is established usage)
 *   confounded / entangled       相互混杂
 *   target-only                  仅用目标被试数据
 *   method names                 stay English: spectral ridge, eTRCA, CCA …
 *                                with a gloss at first use where helpful;
 *                                descriptive labels are translated:
 *                                单频带 eTRCA, CCA（按原作者设置）, 均匀随机,
 *                                同频功率 (modelLabel in topics.ts)
 *   channel                      通道            not 导 ("64 导 EEG"); 多导睡眠图
 *                                                is the established word for
 *                                                polysomnography and stays
 *   percentage points            pp              glossed 百分点 at its first use
 *                                                on a page; not 个百分点
 *   training epoch               轮              "训练 5 轮", not "5 个 epoch"
 *   epoch (ERP, a time window)   分段
 *   epoch (sleep, 30 s scoring)  帧 / 数据帧
 *   network block                Transformer 块（block）  the experimental block
 *                                                is 组块; the two meet on one page
 *   cross-validation fold        交叉验证折      "5 折"; not 数据折
 *   training prior (baseline)    训练集先验
 *   recall / precision           召回率 / 精确率
 *   consensus (sleep scoring)    共识分期
 *   derivation (EEG)             导联            a referenced or bipolar pair
 *                                                (C3-M2); a single channel is 通道
 *   coverage (selective)         覆盖率          the share of trials accepted
 *   error among accepted         被接受试次中的错误率
 *   reject option                拒识选项        "learned reject option" 可学习的拒识选项
 *   calibrated confidence        校准后的置信度
 *   temperature scaling          温度缩放        a personal temperature: 个人温度参数
 *   certified selective risk     经认证的选择性风险 / 经认证的风险
 *   recalibration                重新校准
 *   difference resolved          可以认定有差异  "no difference resolved": 不能认定有差异
 *   unstable (< 10 accepted)     不稳定
 *   outer fold                   外层折
 *   crude (ten-person protocol)  粗略
 *   institutions                 Chinese institutions by their standard Chinese
 *                                names (清华大学, 天津大学, 燕山大学); others as
 *                                they name themselves
 *   pilot (study)                试点            试点研究 for the page
 *   configuration (of a pipeline) 配置           "58 通道配置"
 *   fNIRS                        fNIRS           stays; 功能性近红外光谱 glossed at first use
 *   intracortical spiking        皮层内神经元放电 "intracortical" alone: 皮层内
 *   macaque                      猕猴
 *   functional ultrasound        功能超声
 *   inner speech                 内部言语        not 内心独白, 默读
 *   source-defined subject field 按数据源定义的被试字段  not proven distinct people
 *   nominal participant folder   标称被试文件夹  REFED's two folders
 *   digital rail (of a recorder) 数字量程边界    "停在数字量程边界上的平直通道"
 *   mask-aware (analysis)        掩码感知        the missingness mask: 缺失掩码
 *   released coded label         已发布的编码标签  not 字符 or 字形: glyph identity is unverified
 *   ethics approval / consent    伦理批准 / 知情同意  "没有找到……声明", never 未经伦理批准
 *   executed movement            实际动作        against 运动想象
 *   comparator                   对照            "训练集先验对照"
 *   source (training) data       训练集 / 训练数据  "只在训练数据上拟合的标准化"; not 源数据, which reads
 *                                                as raw data (数据源 is the provider)
 *   patch (transformer input)    片段            glossed 片段（patch） at first use on a page
 *   summary token                汇总 token
 */
import { contact, site } from './site';
import directoryZh from './directory-zh.json';
import { bingoReleased, handwritingReleased } from './pilot-switch';
// The 'new-ssvep-frequencies' topic card's counts of route 3's follow-ups, across both releases that carry them.
import { countWord, ssvepFollowUps } from './questions-in-language';
import { furtherCheckpoints, riEncoders, riTasks } from './fm-counts';
import eldbetaCohort from './eldbeta-cohort-update.json';

/** eldBETA's published participants, read from its cohort export (the data-quality card prints it). */
const eldbetaPeople: number = (eldbetaCohort as unknown as { cohort: { participants_published: number } }).cohort.participants_published;

/**
 * The pilot-studies card's summary, from what each publication switch releases (pilot-switch.ts): the released pilots
 * in page order, the last joined by "and", then the held ones, if any, named as held for their rights reviews.
 */
function pilotSummary(zh: boolean): string {
  const parts = zh
    ? ['同一队列中注入的矫形器错误事件，其中包括冻结的 EEG 基础模型与匹配的经典特征的比较',
       ...(bingoReleased ? ['希腊语与英语的内部言语，结果接近随机水平'] : []),
       ...(handwritingReleased ? ['一个手写数据集中停在数字量程边界上的平直通道，屏蔽之后 EEG 仅略高于随机水平'] : []),
       '一个情绪数据集上的存储片段核查，简单对照的误差都比 EEG 小']
    : ['injected orthosis errors in one cohort, including a frozen EEG foundation model against matched classical features',
       ...(bingoReleased ? ['inner speech in Greek and English, near its chance level'] : []),
       ...(handwritingReleased ? ['flat channels in a handwriting dataset, where masked EEG sits just above chance'] : []),
       'a stored-clip check on an emotion dataset, where simple controls have smaller errors than EEG'];
  const held = [...(bingoReleased ? [] : [zh ? '内部言语' : 'inner speech']), ...(handwritingReleased ? [] : [zh ? '手写' : 'handwriting'])];
  if (zh) {
    const tail = held.length === 2 ? `；另有${held.join('与')}两项，因权利审查暂缓` : held.length ? `；以及第四项（${held[0]}），因权利审查暂缓` : '';
    return `几项小规模试点：${held.length ? parts.join('；') : `${parts.slice(0, -1).join('；')}；以及${parts[parts.length - 1]}`}${tail}。`;
  }
  const tail = held.length === 2 ? `; and two more, on ${held.join(' and on ')}, held for their rights reviews`
    : held.length ? `; and a fourth, on ${held[0]}, held for its rights review` : '';
  return `Small pilots: ${held.length ? parts.join('; ') : `${parts.slice(0, -1).join('; ')}; and ${parts[parts.length - 1]}`}${tail}.`;
}

export const locales = ['en', 'zh'] as const;
export type Locale = (typeof locales)[number];
export const defaultLocale: Locale = 'en';

/** Written in each language's own name, which is what a switcher should show. */
export const localeNames: Record<Locale, string> = { en: 'English', zh: '中文' };

/** BCP 47 tags for `lang` and `hreflang`. */
export const htmlLang: Record<Locale, string> = { en: 'en', zh: 'zh-Hans' };
export const ogLocale: Record<Locale, string> = { en: 'en_US', zh: 'zh_CN' };

/** Pages that exist in every locale. Anything else is English-only. */
export const translatedPaths = [
  '/',
  // The Questions hub (2026-10-02): every topic, grouped, and the transfer-coverage map.
  '/topics/',
  '/topics/dry-vs-wet/',
  '/topics/screen-to-vr/',
  '/topics/fewer-electrodes/',
  '/topics/clinical-groups/',
  '/topics/on-the-move/',
  '/topics/calibration-budget/',
  '/topics/model-adaptation/',
  '/topics/does-pretraining-help/',
  '/topics/pretraining-exposure/',
  '/topics/model-scaling/',
  '/topics/online-adaptation/',
  '/topics/when-not-to-act/',
  '/topics/neural-or-artifact/',
  '/topics/who-does-not-respond/',
  '/topics/online-streaming/',
  '/topics/auditory-attention/',
  // Since 2026-10-03: Dreem sleep staging.
  '/topics/sleep-staging/',
  // Since 2026-10-07: route 2, one model for several questions.
  '/topics/shared-encoder/',
  // A decoder trained on an earlier session, tested on a later one.
  '/topics/later-sessions/',
  '/topics/cross-dataset-transfer/',
  '/topics/readout-and-finetuning/',
  '/topics/identity-and-privacy/',
  '/topics/electrode-failure/',
  // Route 3 of the decision-research plan, questions in language (owner approval of the results).
  '/topics/questions-in-language/',
  // Route 3's follow-ups on SSVEP frequencies the decoder never trained on (owner decision D1).
  '/topics/new-ssvep-frequencies/',
  '/topics/code-modulated-vep/',
  // The three routes in one place, with what "Jev-style" means here.
  '/jev-style/',
  // Beyond scalp EEG (fNIRS, macaque intracortical spiking) and the pilot studies, one site version (owner decisions).
  '/topics/beyond-scalp-eeg/',
  '/topics/eeg-ecg-fusion/',
  '/topics/pilot-studies/',
  // Public datasets checked end to end from their files (owner decision D1).
  '/topics/data-quality/',
  // The open register's two ladders (owner decision D1). The `[slug]` shape below matches them too; they are listed
  // here because they are not entity pages, so entities.ts `entityPaths` does not carry them into the sitemap.
  '/datasets/register/',
  '/methods/register/',
  '/methods/protocol-audit/',
  '/methods/pursue-ke-wang/',
  '/methods/eeg-decoder-tests/',
  // Interactive explorer (2D method profile map, protocol scatter, pick-two compare), guided start and glossary.
  '/explore/',
  '/benchmark/',
  '/publications/',
  '/start/',
  '/glossary/',
  '/releases/',
  // Every release's full record (owner decision D17, 2026-10-28): /releases/ keeps the newest days and a line for each
  // earlier release, and the archive carries each record as released.
  '/releases/archive/',
  '/api/',
] as const;

/**
 * Dataset, method and protocol pages exist in every locale too. They are
 * generated from the payloads (src/data/entities.ts, src/data/protocols.ts), so
 * they are matched by shape here rather than listed; the sitemap lists them
 * from those modules.
 */
export const isTranslated = (path: string) =>
  (translatedPaths as readonly string[]).includes(path) || /^\/(?:datasets|methods|protocols)\/(?:[a-z0-9-]+\/)?$/.test(path);

/** Prefix a path for a locale. English stays at the root. */
export function localizePath(path: string, locale: Locale): string {
  const clean = path.startsWith('/') ? path : `/${path}`;
  return locale === defaultLocale ? clean : `/${locale}${clean}`;
}

/**
 * Where a link to `path` should point from a page in `locale`. An English-only
 * page keeps its English address; prefixing it would link to a 404.
 */
export function hrefFor(path: string, locale: Locale): string {
  const [base, hash] = path.split('#');
  const target = isTranslated(base) ? localizePath(base, locale) : base;
  return hash === undefined ? target : `${target}#${hash}`;
}

/** `getStaticPaths` for a page that exists in every locale. */
export const localeParams = () =>
  locales.map((code) => ({ params: { lang: code === defaultLocale ? undefined : code } }));

export const localeOf = (lang: string | undefined): Locale =>
  (locales as readonly string[]).includes(lang ?? '') ? (lang as Locale) : defaultLocale;

/** hreflang alternates for a translated page, x-default pointing at English. */
export function alternates(path: string, origin: string) {
  if (!isTranslated(path)) return [];
  const abs = (p: string) => new URL(p, origin).href;
  return [
    ...locales.map((code) => ({ hreflang: htmlLang[code], href: abs(localizePath(path, code)) })),
    { hreflang: 'x-default', href: abs(localizePath(path, defaultLocale)) },
  ];
}

/* --- Shared chrome -------------------------------------------------------- */

/** The header link a page marks as current (SiteHeader.astro). */
export type NavKey = 'home' | 'explore' | 'benchmark' | 'publications' | 'topics' | 'protocols' | 'methods' | 'datasets' | 'register' | 'start' | 'glossary' | 'releases' | 'api' | 'data-use';

interface Chrome {
  skipToResults: string;
  skipToEvidence: string;
  mainNav: string;
  nav: { results: string; explore: string; questions: string; protocols: string; methods: string;
         datasets: string; register: string; start: string; glossary: string; releases: string; api: string; dataUse: string };
  languageLabel: string;
  /** Title on the switcher link when the current page has no translation. */
  onlyInEnglish: string;
  footerTagline: string;
  footerReport: string;
  footerDataUse: string;
  footerBack: string;
  footerTop: string;
  footerReleases: string;
  downloadData: string;
  /** Appended to any link that leaves a Chinese page for an English-only one. */
  englishMark: string;
  /**
   * The share card (public/og.png) in words: its own text and the core-matrix
   * counts it prints. The card is English; the Chinese alt describes it in Chinese.
   */
  shareAlt: (c: ShareCounts) => string;
  /** Footer links to the project's other public homes (site.ts). All three are English. */
  footerCode: string;
  footerMirror: string;
  footerCite: string;
  footerElsewhere: string;
}

/** The core-matrix counts printed on the share card (src/data/share-card.ts). */
export interface ShareCounts { protocols: number; datasets: number; comparisons: number; methods: number }

export const chrome: Record<Locale, Chrome> = {
  en: {
    skipToResults: 'Skip to results',
    skipToEvidence: 'Skip to evidence',
    mainNav: 'Main navigation',
    // One name for the topic section everywhere: nav, breadcrumb, hub and home eyebrow.
    nav: { results: 'Results', explore: 'Explore', questions: 'Questions', protocols: 'Protocols', methods: 'Methods',
           datasets: 'Datasets', register: 'Register', start: 'Start here', glossary: 'Glossary',
           releases: 'Releases', api: 'API', dataUse: 'Data use' },
    languageLabel: 'Language',
    onlyInEnglish: 'This page is available in English only',
    footerTagline: 'Aggregate results. Credited sources. Research use.',
    footerReport: 'Report an issue',
    footerDataUse: 'Data use & privacy',
    footerBack: 'Back to results ↑',
    footerTop: 'Back to top ↑',
    footerReleases: 'Releases & downloads',
    downloadData: 'Download data ↓',
    englishMark: '',
    shareAlt: c => `${site.name}: EEG results you can check. Core benchmark matrix: ` +
      `${c.protocols} protocols, ${c.datasets} datasets, ${c.comparisons} comparisons, ${c.methods} methods.`,
    footerCode: 'Code on GitHub',
    footerMirror: 'Data mirror on Hugging Face',
    footerCite: 'Cite: CITATION.cff',
    footerElsewhere: 'Elsewhere',
  },
  zh: {
    skipToResults: '跳至结果',
    skipToEvidence: '跳至证据',
    mainNav: '主导航',
    nav: { results: '结果', explore: '图谱', questions: '问题', protocols: '协议', methods: '方法',
           datasets: '数据集', register: '登记册', start: '新手导览', glossary: '术语表',
           releases: '发布记录', api: 'API', dataUse: '数据使用' },
    languageLabel: '语言',
    onlyInEnglish: '本页仅提供英文版',
    footerTagline: '聚合结果，标注来源，研究用途。',
    footerReport: '报告问题',
    footerDataUse: '数据使用与隐私',
    footerBack: '返回结果 ↑',
    footerTop: '返回顶部 ↑',
    footerReleases: '发布记录与下载',
    downloadData: '下载数据 ↓',
    englishMark: '（英文）',
    shareAlt: c => `${site.name}：经得起核对的 EEG 结果。核心基准矩阵：` +
      `${c.protocols} 个协议、${c.datasets} 个数据集、${c.comparisons} 项比较、${c.methods} 种方法。`,
    footerCode: 'GitHub 上的代码',
    footerMirror: 'Hugging Face 数据镜像',
    footerCite: '引用文件 CITATION.cff',
    footerElsewhere: '站外',
  },
};

/* --- "Cite this page" (topic, dataset and method pages) ------------------- */

/**
 * The block at the foot of every topic, dataset and method page, and its
 * Markdown copy. English gives an author-date line; Chinese follows GB/T 7714
 * for an online resource ([EB/OL], the date in brackets). Either way it names
 * the release whose files hold the page's figures, and sends the reader on to
 * the upstream dataset's own credit — the measurements are ours, the
 * recordings are not.
 */
export const citeCopy = {
  en: {
    heading: 'Cite this page',
    figuresFrom: (n: number) => (n === 1 ? 'Figures from release' : 'Figures from releases'),
    // A topic page draws on several datasets; a dataset page is about one.
    upstreamPage: 'Cite the upstream datasets as well: their credits are on this page.',
    upstreamDataset: 'Cite the upstream dataset as well: its credit is on this page.',
    upstreamDatasets: 'Cite the upstream datasets as well: each dataset’s page gives its credit.',
    archived: 'Zenodo deposits (concept DOI):',
    bibtex: 'BibTeX for the site and its releases →',
  },
  zh: {
    heading: '引用本页',
    figuresFrom: (_n: number) => '数字来自发布',
    upstreamPage: '也请同时引用上游数据集：署名就在本页。',
    upstreamDataset: '也请同时引用上游数据集：其署名就在本页。',
    upstreamDatasets: '也请同时引用上游数据集：每个数据集页面都写明了署名。',
    archived: 'Zenodo 存档（概念 DOI）：',
    bibtex: '本站及各次发布的 BibTeX →',
  },
} satisfies Record<Locale, unknown>;

/* --- Display labels for short payload strings ----------------------------- */

type LabelMap = Record<string, string>;
const zhLabel = (map: LabelMap) => (value: string, locale: Locale) =>
  locale === 'zh' ? map[value] ?? value : value;

/** Protocol titles, keyed by the English title the payload carries. */
export const trackTitle = zhLabel({
  'Motor imagery & rest': '运动想象与静息',
  'Idle & command': '空闲与指令',
  'SSVEP · 8 channels': 'SSVEP · 8 通道',
  'SSVEP · 4 channels': 'SSVEP · 4 通道',
  'Arithmetic & rest': '心算与静息',
  'P300 target ERP': 'P300 目标 ERP',
  'Semantic target ERP': '语义目标 ERP',
  'Sleep staging': '睡眠分期',
});

/** What a protocol's split generalises to, keyed by the payload's `short`. */
export const trackShort = zhLabel({
  'Transfer to a new person': '迁移到新被试',
  'False activation × detection': '误触发 × 检出率',
});

export const metricLabel = zhLabel({
  'Balanced accuracy': '平衡准确率',
  'Command detection ≤3s': '指令检出率 ≤3 秒',
  'Idle false activation': '空闲误触发率',
  'Macro F1': '宏平均 F1',
});

export const modelStatus = zhLabel({
  'Evaluated': '已评测',
  'Adapter needed': '需要适配器',
  'Access gated': '访问受限',
  // Display-only status (directory-status.ts): REVE Base from 2026-10-02 to 2026-10-04.
  'Licence review pending': '许可审查中',
  // The v9 directory entries (foundation-models.ts, 2026-10-04), as the export suggests them.
  'Evaluated (6 of 8 protocols)': '已评测（8 个协议中的 6 个）',
  'Evaluated (frozen probes, masking ablation)': '已评测（冻结探针，掩码消融）',
  'Evaluated (frozen probes)': '已评测（冻结探针）',
  'Evaluated (two protocols, beside the matrix)': '已评测（两个协议，核心矩阵旁）',
  'Catalogue only (not evaluated)': '仅列入目录（未评测）',
  'Access unverified': '访问未核实',
  'Research candidate': '研究候选',
  'Rights review pending': '权利审查中',
  // Display-only status (directory-status.ts): EEGPT from 2026-10-12 to 2026-10-13, one pilot comparison published (owner
  // decision); since 2026-10-13 it is shown as evaluated, from the EEGPT core release.
  'One pilot comparison published': '已发布一项试点比较',
});

export const datasetStatus = zhLabel({
  'Aggregate results': '已发布聚合结果',
  'Not in this release': '未纳入本次发布',
});

export const datasetTask = zhLabel({
  '40-target SSVEP': '40 目标 SSVEP',
  'Arithmetic / rest': '心算 / 静息',
  'Cue-gated idle / command': '提示同步的空闲 / 指令',
  'Five-stage sleep': '五期睡眠分期',
  'Motor imagery / rest': '运动想象 / 静息',
  'P300 target ERP': 'P300 目标 ERP',
  'Research source': '研究来源',
  'Semantic target ERP': '语义目标 ERP',
});

/**
 * A model-directory or data-register note (mvp.json `note`, `license`,
 * `detail`) as the page prints it. Chinese from directory-zh.json where the
 * exact English text has a translation; otherwise the English, with
 * `lang: 'en'` so the element can say so. The payload itself is never touched.
 *
 * `original` is the released English behind a translation. Rights-review and
 * licence notes print it beside the Chinese, marked lang="en" and visually
 * secondary (class "note-original"), because those notes are what a reader
 * relies on and the English is the reviewed text (decided 2026-10-02). Model
 * notes print the Chinese alone.
 */
export function directoryText(text: string, locale: Locale): { text: string; lang?: 'en'; original?: string } {
  if (locale === 'en') return { text };
  const zh = (directoryZh.text as Record<string, string>)[text];
  return zh ? { text: zh, original: text } : { text, lang: 'en' };
}

export const familyLabel = (family: string, locale: Locale) => ({
  en: { foundation: 'Foundation model', small: 'Compact model', classical: 'Classical method' },
  zh: { foundation: '基础模型', small: '轻量模型', classical: '经典方法' },
}[locale] as Record<string, string>)[family] ?? family;

/* --- Homepage ------------------------------------------------------------- */

interface HomeCounts { methods: number; protocols: number; datasets: number; comparisons: number; added: number }

export const home = {
  en: {
    title: 'EEG Foundation Model Benchmark & BCI Evaluation',
    /** One source: the English description is the site's own. */
    description: site.description,
    // No date and no version label anywhere in visible text (owner decision 2026-10-08): the
    // release log (/releases/) is where dates live; check-workbench.mjs refuses one elsewhere.
    eyebrow: 'Open EEG evaluation',
    h1: 'EEG results you can check.',
    // What the protocol pages carry, counted from the data: the core matrix's methods
    // and the further frozen encoders, named apart and never summed (review of 2026-10-06).
    lede: (c: HomeCounts) =>
      `${c.protocols} fixed protocols on ${c.datasets} public datasets carry the core matrix’s ${c.methods} decoding methods ` +
      `and, beside them, ${c.added} foundation encoders as frozen probes. ` +
      `Questions beyond the matrix cover transfer, calibration and model adaptation, reliability, clinical groups and data quality, signals other than scalp EEG, and small pilot studies. ` +
      `The open register lists every EEG dataset and model we know of, with how far each has been checked.`,
    // A visible caption: the four counts are the core matrix's, not the site's.
    statsCaption: 'Core matrix shown below',
    // The line under them: the v9 encoders on the same protocols, a count of their own, never added in.
    // Before and after the count, which the page prints in a span of its own. No leading '+':
    // under 'Methods 9' it invited reading 9 + 13 (review of 2026-10-06).
    statsAdded: ['Also on these protocols: ', ' foundation encoders, frozen →'] as const,
    stats: { protocols: 'Protocols', datasets: 'Datasets', comparisons: 'Comparisons', methods: 'Methods' },
    // The whole site, counted from the pages it builds. No summed comparison count.
    siteCountsLead: 'Across the site:',
    siteCounts: { questions: 'questions', datasets: 'datasets with results', methods: 'methods with result pages' },
    topicsEyebrow: 'Questions',
    // Count-free: the number of topics grows, and a heading that states it goes stale.
    topicsH2: 'What the evidence can answer',
    // No summed count: the topics now draw on two exports that measure different
    // things (proportions, correlation, R²), and one total would add them up.
    topicsLede:
      'Figures under one question often share participants: they are repeated conditions within its protocols.',
    readEvidence: 'Read the evidence →',
    holdsEyebrow: 'Holds',
    holdsH2: 'What is held back, and why',
    holdsRegister: 'Full holds register →',
    correctionsLink: (n: number) => `Corrections (${n}) →`,
    matrixEyebrow: 'Core benchmark matrix · November 6, 2026',
    matrixH2: (c: HomeCounts) => `${c.methods} methods × ${c.protocols} protocols`,
    matrixLede: 'Balanced accuracy in percent, and command detection on idle.',
    matrixRegion: 'Coverage matrix of methods against protocols, scrolls horizontally',
    matrixCaption: 'Each method’s score on each protocol; each column heading gives the cohort size and chance level.',
    corner: 'Method',
    colDetection: 'detection',
    colChance: (c: number) => `chance ${c}%`,
    covered: (k: number, n: number) => `${k} of ${n}`,
    notRunCell: (m: string, t: string) => `See the November 22 result for ${m} on ${t}`,
    notApplicableCell: (m: string, t: string, why: string) => `${m} does not apply to ${t}: ${why}`,
    atChance: '≤ chance',
    // The encoders are the matrix checkpoints of the further models; the masking ablation's siblings make the release's
    // sixteen (review of 2026-10-05: the release log and data use count models and checkpoints).
    matrixAdded: (n: number, partly: string, models: number, ablation: number) => `${n} further foundation encoders, run as frozen probes on the same eight protocols${partly ? ` (${partly})` : ''}. They are checkpoints of ${models} models; ${ablation} more checkpoints of one of them form a masking ablation, ${n + ablation} in all. They sit outside the matrix.`,
    matrixAddedLink: 'The foundation-encoder rows on the first protocol →',
    keyBar: "Bar = position between that protocol's chance level and 100%",
    keyNotRun: '↗ Reported in the supplement',
    keyNotApplicable: 'Not applicable to this protocol',
    matrixDownload: 'Core matrix · JSON ↓',
    matrixCaveat:
      'Bars are comparable <strong>down</strong> a column and not <strong>across</strong> one: chance level is 50% for the two-class tasks, ' +
      '20% for sleep staging and 2.5% for 40-class SSVEP, and every protocol uses a different cohort and electrode layout. There is no overall score. ' +
      'Read the idle column with the false-activation rate in its protocol.',
    protocolsEyebrow: 'One protocol at a time',
    protocolsH2: 'The evidence behind each score',
    tabsLabel: 'Evaluation protocol',
    tabParticipants: (n: number) => `${n} participants`,
    subjects: 'subjects',
    viewProtocol: 'View protocol ↗',
    measuredHere: 'Measured here',
    atAGlance: 'Results at a glance',
    familyControl: 'Model family',
    allFamilies: 'All families',
    sortControl: 'Sort',
    sortName: 'Model name',
    sortPrimary: 'Primary metric ↓',
    sortSecondary: 'Secondary metric ↓',
    csv: 'CSV ↓',
    tableRegion: 'Results table, scrolls horizontally',
    colModel: 'Model / configuration',
    colCompute: 'Compute time',
    scrollHint: 'Scroll the table sideways for the remaining columns.',
    tableCaption: 'Compute time covers fitting and prediction, possibly with accelerator waiting, and excludes data preparation.',
    visualEyebrow: 'Visual comparison',
    chartTitle: 'Accuracy by configuration',
    rights: 'Aggregate research results',
    originalDataset: 'Original dataset ↗',
    usePrivacy: 'Use & privacy →',
    reportResult: 'Report an issue with this result →',
    readWithCare: 'Limits',
    methodsLink: 'Methods →',
    atOrBelow: (c: number) => `At or below the ${c}% chance level`,
    intervalReaches: (c: number) => `Interval reaches the ${c}% chance level`,
    singleSeed: (word: string, n: number, lo: string, hi: string, mean: string) =>
      `Single seed — the ${word} of ${n} runs (${lo}–${hi}%, mean ${mean}%)`,
    seedWord: { highest: 'highest', lowest: 'lowest', middle: 'middle' } as Record<string, string>,
    // The further frozen encoders in the per-protocol table. workbench.ts carries the same strings
    // (it cannot import this module); check-workbench.mjs compares the first paint with its render.
    fmGroup: (n: number, notRun = 0) => `${n} further foundation encoders, frozen${notRun ? ` · ${notRun} not run on this protocol` : ''}`,
    fmGroupLink: 'Every row with its footnote →',
    fmInterval: (lo: string, hi: string) => `Descriptive 95% interval: ${lo}–${hi}%`,
    fmF1: 'Mean across held-out participants',
    fmDetected: (d: number, n: number) => `${d} of ${n} commands`,
    fmIdle: (f: number, n: number) => `${f} of ${n} idle trials`,
    fmNotRun: 'Not run',
    fmNotPublished: 'not published',
    fmExposed: 'In the authors’ pretraining list',
    fmUnknown: 'Exposure unknown',
    fmResearchUse: 'Model card: research use only, not for diagnosis or clinical use.',
    fmAblation: 'Masking ablation: three sibling checkpoints of eeg-fm-masking',
    fmAblationLede: 'Read against the paper-recommended checkpoint, the matrix row above: the same architecture, corpus and recipe, with another masking framework or geometry.',
    fmAblationReference: 'matrix row above',
    fmCsv: 'Foundation-encoder rows · CSV ↓',
    fmTermsLink: 'Every weights licence and its terms →',
    fmAbstained: (a: number, n: number) => `${a} of ${n} participants always abstained`,
    // EEGPT (2026-10-13): a frozen row of its own release, after the further encoders' group. workbench.ts carries the
    // same strings; check-workbench.mjs compares the first paint with its render.
    matrixAddedEegpt: 'Beside them sits EEGPT, from the same runs as the published LaBraM rows and, except on idle, the CBraMod rows, with only the encoder swapped.',
    matrixAddedEegptLink: 'EEGPT’s row on the first protocol →',
    eegptGroup: 'EEGPT, frozen · the same runs as the published LaBraM and CBraMod rows',
    eegptGroupIdle: 'EEGPT, frozen · the same run as the published LaBraM row',
    eegptGroupLink: 'Its row with its footnotes →',
    eegptTerms: 'EEGPT: the checkpoint’s licence is unresolved, and no original or converted weights are distributed; Apache-2.0 covers the repository’s code only.',
    eegptTermsLink: 'Its licence and terms →',
    eegptJson: 'EEGPT’s cells · JSON ↓',
    // The directory band: one card per hub, each with a count read from the
    // module that builds it (entities.ts, releases.ts, files.ts).
    directoryEyebrow: 'Directory',
    directoryH2: 'Everything else, by what it is',
    directory: {
      methods: { title: 'Methods', count: 'methods with result pages',
        body: 'Every published figure for each method; the model directory, with why a catalogued model has no score; external field notes.' },
      datasets: { title: 'Datasets', count: 'datasets with results',
        body: 'Every figure measured on each dataset; the public-data register, with source terms, credit and what no release includes.' },
      releases: { title: 'Releases', count: 'reviewed releases',
        body: 'What the newest releases changed, a line for every earlier one, corrections, the holds register, and an archive with every file’s SHA-256.' },
      api: { title: 'Data & API', count: 'downloadable files',
        body: 'Every JSON and CSV file with what it holds, code examples, the release feed and how to cite.' },
    },
    methodsEyebrow: 'Evaluation',
    methodsH2: 'How these results were produced',
    // The released policy sentence is printed as it is on /; the Chinese page translates it and keeps the English beside it.
    evidencePolicyLocal: null as string | null,
    downloadAll: 'Download all results · JSON ↓',
    principles: [
      ['Status labels', 'Downloads, loading checks and scored evaluations have distinct status labels. Models awaiting an adapter have no result.'],
      ['Failure modes', 'Missed commands, false activations and abstention are reported.'],
      ['Same task, same protocol', 'Splits, channels, preprocessing and training modes travel with each protocol. Frozen encoders and scratch baselines are labeled separately.'],
      ['Fixed, audited local runs', 'Experiments run offline on a Mac or local GPU workstation. Timings are configuration-specific. This website performs no EEG inference or diagnosis.'],
    ] as [string, string][],
    dialogEyebrow: 'Experiment details',
    colon: ': ',
    closeDialog: 'Close details',
    payloadNote: '',
  },
  zh: {
    title: '脑电基础模型评测与脑机接口基准',
    description:
      '公开 EEG 基础模型与经典基线评测，附带完整协议、参数缩放阶梯、是否出现在预训练数据中、因果流式延迟、' +
      '运动想象、4 与 8 通道 SSVEP、P300、睡眠分期，以及 fNIRS、sEEG 与皮层内神经元放电实证。',
    eyebrow: '公开 EEG 评测',
    h1: '经得起核对的 EEG 结果',
    lede: (c: HomeCounts) =>
      `在 ${c.protocols} 个固定协议、${c.datasets} 个公开数据集上，既有核心矩阵的 ${c.methods} 种解码方法，` +
      `也有以冻结探针方式运行的 ${c.added} 个基础模型编码器。` +
      `矩阵之外的问题页涵盖迁移、校准与模型适配、可靠性、临床分组与数据质量、头皮 EEG 之外的信号，以及小规模试点研究。` +
      `开放登记册列出我们知道的每个 EEG 数据集和模型，并写明每一项核验到了哪一步。`,
    statsCaption: '下方核心矩阵',
    statsAdded: ['另有 ', ' 个基础模型编码器在同样的协议上（冻结）→'] as const,
    stats: { protocols: '协议', datasets: '数据集', comparisons: '比较', methods: '方法' },
    siteCountsLead: '全站：',
    siteCounts: { questions: '个问题', datasets: '个有结果的数据集', methods: '种方法有结果页' },
    topicsEyebrow: '问题',
    topicsH2: '证据能回答的问题',
    topicsLede:
      '同一问题下的数字常常来自同一批被试：它们是该问题所用协议内的重复条件。',
    readEvidence: '查看证据 →',
    holdsEyebrow: '暂缓发布',
    holdsH2: '暂缓发布的内容，以及原因',
    holdsRegister: '完整暂缓登记册 →',
    correctionsLink: (n: number) => `更正（${n}）→`,
    matrixEyebrow: '核心基准矩阵 · 2026 年 11 月 6 日',
    matrixH2: (c: HomeCounts) => `${c.methods} 种方法 × ${c.protocols} 个协议`,
    matrixLede: '数值为平衡准确率（%），空闲一列为指令检出率。',
    matrixRegion: '方法与协议的覆盖矩阵，可横向滚动',
    matrixCaption: '各方法在各协议上的分数；每列表头给出被试数与随机水平。',
    corner: '方法',
    colDetection: '检出率',
    colChance: (c: number) => `随机水平 ${c}%`,
    covered: (k: number, n: number) => `${k} / ${n}`,
    notRunCell: (m: string, t: string) => `查看 11 月 22 日补充发布的 ${m} 在「${t}」上的结果`,
    notApplicableCell: (m: string, t: string, why: string) => `${m} 不适用于「${t}」：${why}`,
    atChance: '≤ 随机',
    matrixAdded: (n: number, partly: string, models: number, ablation: number) => `另外 ${n} 个基础模型编码器，以冻结探针的方式在同样的 8 个协议上运行${partly ? `（${partly}）` : ''}。它们是 ${models} 个模型的检查点；其中一个模型另有 ${ablation} 个检查点组成掩码消融，共 ${n + ablation} 个。它们不在核心矩阵之内。`,
    matrixAddedLink: '第一个协议上的基础模型编码器各行 →',
    keyBar: '条长 = 在该协议随机水平与 100% 之间的位置',
    keyNotRun: '↗ 见补充结果',
    keyNotApplicable: '不适用于该协议',
    matrixDownload: '核心矩阵 · JSON ↓',
    matrixCaveat:
      '条形只能<strong>纵向</strong>比较，不能<strong>横向</strong>比较：二分类任务的随机水平是 50%，' +
      '睡眠分期是 20%，40 分类 SSVEP 是 2.5%，而且每个协议的队列和电极布局都不同。不存在总分。' +
      '空闲一列请结合该协议中的误触发率一起读。',
    protocolsEyebrow: '逐个协议',
    protocolsH2: '每个分数背后的证据',
    tabsLabel: '评测协议',
    tabParticipants: (n: number) => `${n} 名被试`,
    subjects: '名被试',
    viewProtocol: '查看协议 ↗',
    measuredHere: '本协议实测',
    atAGlance: '结果一览',
    familyControl: '模型类别',
    allFamilies: '全部类别',
    sortControl: '排序',
    sortName: '模型名称',
    sortPrimary: '主指标 ↓',
    sortSecondary: '次指标 ↓',
    csv: 'CSV ↓',
    tableRegion: '结果表，可横向滚动',
    colModel: '模型 / 配置',
    colCompute: '计算耗时',
    scrollHint: '横向滚动表格查看其余列。',
    tableCaption: '计算耗时包括拟合与预测（可能含加速器等待），不含数据准备。',
    visualEyebrow: '可视化比较',
    chartTitle: '各配置的准确率',
    rights: '聚合研究结果',
    originalDataset: '原始数据集 ↗',
    usePrivacy: '使用与隐私（英文）→',
    reportResult: '报告此结果的问题（英文）→',
    readWithCare: '局限',
    methodsLink: '方法 →',
    atOrBelow: (c: number) => `不高于 ${c}% 随机水平`,
    intervalReaches: (c: number) => `区间触及 ${c}% 随机水平`,
    singleSeed: (word: string, n: number, lo: string, hi: string, mean: string) =>
      `仅单个随机种子——为 ${n} 次运行中${word}（${lo}–${hi}%，均值 ${mean}%）`,
    seedWord: { highest: '最高的一次', lowest: '最低的一次', middle: '居中的一次' } as Record<string, string>,
    fmGroup: (n: number, notRun = 0) => `另外 ${n} 个基础模型编码器（冻结）${notRun ? `，其中 ${notRun} 个在这个协议上未运行` : ''}`,
    fmGroupLink: '每一行及其脚注 →',
    fmInterval: (lo: string, hi: string) => `描述性 95% 区间：${lo}–${hi}%`,
    fmF1: '各留出被试的均值',
    fmDetected: (d: number, n: number) => `检出 ${d} / ${n} 条指令`,
    fmIdle: (f: number, n: number) => `误触发 ${f} / ${n} 个空闲试次`,
    fmNotRun: '未运行',
    fmNotPublished: '不发布',
    fmExposed: '在作者的预训练清单中',
    fmUnknown: '是否出现在预训练数据中：未知',
    fmResearchUse: '模型卡：仅供研究使用，不可用于诊断或临床。',
    fmAblation: '掩码消融：eeg-fm-masking 的另外 3 个同系列检查点',
    fmAblationLede: '请对照论文推荐的检查点（即上表中的那一行）阅读：架构、语料与训练方案相同，只改变掩码框架或掩码几何。',
    fmAblationReference: '即上表中的那一行',
    fmCsv: '基础模型编码器各行 · CSV ↓',
    fmTermsLink: '全部权重许可与条款 →',
    fmAbstained: (a: number, n: number) => `${n} 名被试中有 ${a} 名始终拒识`,
    matrixAddedEegpt: '它们旁边还有 EEGPT，与已发布的 LaBraM 各行、以及除空闲协议外的 CBraMod 各行出自同一批运行，只替换了编码器。',
    matrixAddedEegptLink: '第一个协议上的 EEGPT 一行 →',
    eegptGroup: 'EEGPT（冻结）· 与已发布的 LaBraM、CBraMod 各行出自同一批运行',
    eegptGroupIdle: 'EEGPT（冻结）· 与已发布的 LaBraM 一行出自同一次运行',
    eegptGroupLink: '这一行及其脚注 →',
    eegptTerms: 'EEGPT：检查点的许可仍未厘清，不分发任何原始或转换后的权重；Apache-2.0 只涵盖代码仓库中的代码。',
    eegptTermsLink: '它的许可与条款 →',
    eegptJson: 'EEGPT 各单元格 · JSON ↓',
    directoryEyebrow: '目录',
    directoryH2: '其余内容，按类别查找',
    directory: {
      methods: { title: '方法', count: '种方法有结果页',
        body: '每种方法的全部已发布数字；模型目录，说明目录中的模型为什么没有分数；站外的领域动态。' },
      datasets: { title: '数据集', count: '个有结果的数据集',
        body: '在每个数据集上测得的全部数字；公开数据登记，附来源条款、署名，以及哪些数据没有纳入任何发布。' },
      releases: { title: '发布记录', count: '次经过审核的发布',
        body: '最近几次发布各改了什么，更早的每次发布各一行，更正、暂缓登记册，以及附每个文件 SHA-256 的归档。' },
      api: { title: '数据与 API', count: '个可下载文件',
        body: '每个 JSON 与 CSV 文件及其内容说明、代码示例、发布订阅源与引用方式。' },
    },
    methodsEyebrow: '评测方式',
    methodsH2: '这些结果是怎么得到的',
    evidencePolicyLocal: '只导出经过明确审核的队列层面研究结果。原始 EEG、个人结果和模型权重都不放到网站上。每项比较都写明来源、许可、协议和局限。没有跨任务的总分。' as string | null,
    downloadAll: '下载全部结果 · JSON ↓',
    principles: [
      ['状态标签', '下载、加载检查与完成评分的评测有各自的状态标签。仍待适配器的模型没有结果。'],
      ['失败模式', '报告漏检、误触发与拒识。'],
      ['同一任务、同一协议', '数据划分、通道、预处理与训练模式都随协议一起给出。冻结编码器与从头训练的基线分开标注。'],
      ['固定、经审计的本地运行', '实验在 Mac 或本地 GPU 工作站上离线运行。耗时只对该配置有效。本网站不做任何 EEG 推理或诊断。'],
    ] as [string, string][],
    dialogEyebrow: '实验详情',
    colon: '：',
    closeDialog: '关闭详情',
    /** Shown once above the payload-driven sections, which stay in English. */
    payloadNote: '协议步骤、局限说明、结果表中的配置说明与数据集署名保持发布数据的英文原文。',
  },
} as const;

/* --- Topic pages: shared layout ------------------------------------------- */

export const topicChrome = {
  en: {
    home: 'Home',
    // The section's one name, as in the navigation (chrome.nav.questions), the
    // hub's h1 and the home eyebrow. It used to be "Explore" here.
    questions: 'Questions',
    breadcrumb: 'Breadcrumb',
    reviewedJson: 'Reviewed aggregate JSON ↓',
    methodsLimits: 'Methods & limits ↓',
    keepExploring: 'Keep exploring',
    exploreNav: 'Other questions',
    allQuestions: 'All questions and the transfer-coverage map →',
    dataSource: 'Data source:',
    reviewedAggregate: 'reviewed aggregate JSON',
    // The data-source note names the file and its schema, never the date it was generated.
    schema: 'schema',
    datasetRecord: 'Dataset record ↗',
    sensorsPaper: 'Sensors paper ↗',
    sourceStudy: 'Source study ↗',
    methodsEyebrow: 'Methods & limits',
    shortAnswer: 'Short answer',
    interval95: '95% interval',
    to: 'to',
    period: '.',
    // The line under the hero naming the dataset and method pages the topic draws on.
    measuredOn: 'Measured on:',
    methodsUsed: 'Methods:',
    // Not a comma: dataset names carry their own ("…with motion, muscle and eye artifacts").
    listSep: '; ',
  },
  zh: {
    home: '首页',
    questions: '问题',
    breadcrumb: '面包屑导航',
    reviewedJson: '已审核的聚合 JSON ↓',
    methodsLimits: '方法与局限 ↓',
    keepExploring: '继续探索',
    exploreNav: '其他问题',
    allQuestions: '全部问题与迁移覆盖地图 →',
    dataSource: '数据来源：',
    reviewedAggregate: '已审核的聚合 JSON',
    schema: 'schema',
    datasetRecord: '数据集记录 ↗',
    sensorsPaper: 'Sensors 论文 ↗',
    sourceStudy: '原始研究 ↗',
    methodsEyebrow: '方法与局限',
    shortAnswer: '简答',
    interval95: '95% 区间',
    to: '至',
    period: '。',
    measuredOn: '测量所用数据集：',
    methodsUsed: '方法：',
    listSep: '、',
  },
} as const;

/**
 * The transfer-coverage map (src/data/transfer-map.ts, TransferMap.astro): its
 * column words are the site's state words, the ones the holds register uses.
 * No figure here; every cohort size in the map is a Fig from a payload.
 */
export const transferMapCopy = {
  en: {
    caption: 'What changes between training and test, and whether this site has evidence on it.',
    axis: 'What changes',
    states: { measured: 'Measured', status: 'Status only', held: 'Held', absent: 'Not measured' } as Record<string, string>,
    comparison: 'comparison',
    alsoChanges: 'also changes: ',
    none: 'None',
    legend: 'n is the number of people behind an entry; two sizes (n=24 / 17) are two analyses or cohorts in one entry, largest first. “comparison”: two electrode sets scored separately on the same data. “also changes”: what else changed in the same contrast.',
    fullMap: 'The full map, with what each entry measures →',
  },
  zh: {
    caption: '训练与测试之间改变了什么，以及本站对此有没有证据。',
    axis: '改变的是',
    states: { measured: '已测量', status: '只发状态', held: '暂缓', absent: '未测量' } as Record<string, string>,
    comparison: '配对比较',
    alsoChanges: '同时变化：',
    none: '无',
    legend: 'n 是每一项背后的被试数；两个数（n=24 / 17）表示同一项背后的两项分析或两个队列，大的在前。“配对比较”：两组电极在同一批数据上分别评分。“同时变化”：同一对比中还有什么一起变了。',
    fullMap: '完整的地图，附每一项测量的内容 →',
  },
} satisfies Record<Locale, unknown>;

/** The Questions hub, /topics/. */
export const topicsHubCopy = {
  en: {
    docTitle: 'Questions: what EEG decoding evidence can answer',
    h1: 'What the evidence can answer',
    description: 'Questions answered from BCI Report’s published decoding results — transfer, calibration and model adaptation, reliability, clinical groups and data quality, signals other than scalp EEG and small pilot studies — with a map of which kinds of transfer have been measured.',
    dek: 'Answers from published decoding results, each with its cohort, interval and limits.',
    mapEyebrow: 'Transfer coverage',
    mapH2: 'Which kinds of transfer have been measured',
    sources: 'Cohort sizes are read from the reviewed downloads:',
  },
  zh: {
    docTitle: '问题：EEG 解码证据能回答什么',
    h1: '证据能回答的问题',
    description: '根据 BCI Report 已发布的解码结果回答的问题：迁移、校准与模型适配、可靠性、临床分组与数据质量、头皮 EEG 之外的信号以及小规模试点研究，另附一张地图，说明哪些迁移已经测量过。',
    dek: '根据已发布的解码结果作答，每个回答都附被试数、区间与局限。',
    mapEyebrow: '迁移覆盖',
    mapH2: '哪些迁移已经测量过',
    sources: '被试数取自已审核的下载文件：',
  },
} satisfies Record<Locale, unknown>;

/**
 * The Jev-style card (JevCard.astro): under the core matrix on the home page and on the Questions hub, leading to
 * /jev-style/. It prints the definition of "Jev-style" (decision-research.ts `jevStyle`) before this body; no figure
 * here.
 */
export const jevCardCopy = {
  en: {
    eyebrow: 'Decision research',
    title: 'Jev-style questions on EEG: the evidence',
    body: 'Three routes, each answered by this site’s own runs on public EEG data.',
    link: 'Read the evidence →',
  },
  zh: {
    eyebrow: '决策研究',
    title: 'Jev 式提问用在脑电上：证据',
    body: '三条路线，每一条都由本站在公开 EEG 数据上自己的运行来回答。',
    link: '查看证据 →',
  },
} satisfies Record<Locale, unknown>;

/**
 * The groups the questions are listed under (topics.ts `topicGroups`), on the
 * home page, the Questions hub and each topic's switcher. No figure here.
 * `beyond` (owner decision 1, 2026-10-12) holds the two pages of that version:
 * signals other than scalp EEG, and the pilot studies.
 */
export const topicGroupLabels: Record<Locale, Record<string, { title: string; lede: string }>> = {
  en: {
    transfer: { title: 'Transfer',
      lede: 'Does a decoder still work after a change of sensor, display, electrode layout, body movement or session?' },
    adapting: { title: 'Adapting models',
      lede: 'How much calibration a decoder needs, which part of a pretrained model to update, whether pretraining helps, whether one model can answer several questions, including questions asked in words, and what lets a decoder answer an SSVEP frequency it never trained on.' },
    reliability: { title: 'Reliability & clinical',
      lede: 'When a decoder should not act, what accuracy hides in sleep staging, what resting-state EEG says about a clinical group, and what a public dataset’s files show when checked end to end.' },
    beyond: { title: 'Other signals & pilots',
      lede: 'What simple baselines show on signals other than scalp EEG, in people and in one macaque, and what small pilot studies show.' },
  },
  zh: {
    transfer: { title: '迁移',
      lede: '换了传感器、显示设备、电极布局或记录会话，或者人在运动时，解码器还管用吗？' },
    adapting: { title: '调整模型',
      lede: '解码器需要多少校准、预训练模型该更新哪一部分、预训练有没有帮助、一个模型能否回答多个问题（包括用文字提出的问题），以及解码器靠什么回答没训练过的 SSVEP 频率。' },
    reliability: { title: '可靠性与临床',
      lede: '解码器什么时候不该执行，睡眠分期中准确率掩盖了什么，静息态 EEG 对一个临床分组能说明什么，以及把公开数据集从头到尾核一遍后文件里能看到什么。' },
    beyond: { title: '其他信号与试点',
      lede: '简单基线在头皮 EEG 之外的信号上（人类与一只猕猴）表现如何，以及小规模试点研究能说明什么。' },
  },
};

/** Topic cards on the homepage, the Questions hub and the "keep exploring" strip. */
/**
 * `question` is the page's h1 and <title>: the question as a reader, or an
 * assistant searching on a reader's behalf, would type it. `title` stays the
 * short label used on cards, in breadcrumbs and in the topic switcher.
 *
 * Every number written in digits in a `summary` or `detail` ("102 people",
 * "EEGMAT, 36 people", "24 or 48") is checked by check-workbench.mjs in both
 * languages: cohort sizes are pinned to their payload field and must appear;
 * any other digit must be a value of the topic's payload. Numbers written as
 * words ("Twelve", "three update rules") are not checked — prefer digits for
 * anything that comes from the data.
 */
export const topicCards: Record<Locale, Record<string, { kicker: string; title: string; question: string; summary: string; detail: string }>> = {
  en: {
    'dry-vs-wet': { kicker: 'Sensor transfer', title: 'Dry vs. wet electrodes',
      question: 'Do dry EEG electrodes decode as well as wet ones?',
      summary: 'What changes when a decoder crosses between two native eight-channel recordings from the same 102 people?',
      detail: '2 s SSVEP · 12 targets · balanced accuracy' },
    'screen-to-vr': { kicker: 'Context transfer', title: 'Screen to VR',
      question: 'Does a P300 decoder calibrated on a screen still work in VR?',
      summary: 'The same 21 people calibrated on a PC screen and tested in a VR headset, and the reverse: the level reached after the switch, with no same-display score to compare. Plus: a P300 decoder trained at one image rate and tested at another.',
      detail: 'P300 · 21 people in VR · 9 people across image rates' },
    'fewer-electrodes': { kicker: 'Montage', title: 'Fewer electrodes',
      question: 'Can fewer electrodes, or electrodes in the ear, match a full scalp montage?',
      summary: 'In-ear against scalp for sleep, four posterior electrodes against sixteen for eyes open or closed, foundation encoders on BETA with eight and four electrodes, and a simulated cap shift of one electrode spacing on BETA: channel sets from specific research recordings.',
      detail: 'Two paired comparisons · 10 and 19 people · BETA, 8 and 4 electrodes, 70 people · a simulated cap shift' },
    'on-the-move': { kicker: 'Motion robustness', title: 'On the move',
      question: 'Does EEG decoding still work while walking or running?',
      summary: 'Standing, walking and running results, with scalp and ear recordings and incompatible time windows kept apart.',
      detail: 'SSVEP balanced accuracy · ERP ROC AUC' },
    // The large-source batch's later-session results. The Forenzo records are not proven unique people, so the card
    // counts people only where the export does (WBCIC-SHU's two cohorts, the RSVP cohort).
    'later-sessions': { kicker: 'Session transfer · same person', title: 'Later sessions',
      question: 'Does a decoder trained on an earlier session still work later?',
      summary: 'Trained on a person’s earlier session and tested on a later one, with no labels from it: motor imagery across recording sessions, with simple baselines and frozen CBraMod; target detection at the publisher’s nominal later visits; and continuous cursor tracking, where a constant baseline does better.',
      detail: 'Motor imagery, WBCIC-SHU, 51 and 11 people · RSVP, 15 people · cursor tracking, a negative result' },
    'cross-dataset-transfer': { kicker: 'Cross-lab & clinical transfer', title: 'Cross-dataset transfer',
      question: 'Does an EEG decoder trained in one lab still work on a different dataset or clinical cohort?',
      summary: 'Bidirectional zero-shot cross-dataset transfer on identical shared electrodes: sleep staging across BOAS and EESM19, motor imagery across OpenBMI and ds003810, and P300 ERP transfer between healthy adults and ALS patients on bigP3BCI.',
      detail: '3 cross-cohort pairs · sleep, motor imagery & ALS P300 · classical vs. frozen encoders' },
    'readout-and-finetuning': { kicker: 'Readout & fine-tuning', title: 'Frozen probes vs. fine-tuning',
      question: 'Do frozen mean-pool probes understate EEG foundation models—and how much is pretraining?',
      summary: 'A factorial audit on a zero-overlap 92.8M EEG foundation model (PRATIBHA-2) comparing frozen mean-pool ridge, Riemannian high-order pooling (RHOP), attention pooling, rank-8 LoRA, and full fine-tuning against matched random-initialization controls.',
      detail: '3 core protocols · 6 readout & update regimes · matched random-init full fine-tuning' },
    'identity-and-privacy': { kicker: 'Privacy & state erasure', title: 'Online de-identification',
      question: 'Can causal de-identification remove EEG user identity without erasing the brain state?',
      summary: 'Online causal de-identification audited across interleaved motor imagery, contiguous arithmetic, and overnight sleep: causal EMA removes identity but erases sustained states, fixed calibration-prefix centering backfires into a participant watermark, and training-only subspace erasure fails on unseen people.',
      detail: '3 tasks · 6 representations · 8 causal regimes · 4-way privacy-utility paradox' },
    'electrode-failure': { kicker: 'Hardware fault tolerance', title: 'Electrode failure & recovery',
      question: 'What happens when electrodes flatline or pop off at test time—and does interpolation rescue every decoder?',
      summary: 'Clean-trained decoders tested under channel omission, zero-masking, 50 Hz pop-off noise, and spherical spline recovery: omission exceeds zero-masking by up to 19 pp on foundation encoders, while splines rescue band-power yet collapse Riemannian tangent space.',
      detail: '3 core protocols · 5 models · omission vs. zero-mask vs. pop-off vs. spherical spline' },
    // Broadened on 2026-10-03 (owner decision): the OpenBMI next-session result
    // sits beside the wearable SSVEP one, which keeps every figure it had.
    'calibration-budget': { kicker: 'Calibration budget', title: 'How much calibration?',
      question: 'How much calibration data does an EEG decoder need?',
      summary: 'Twelve, 24 or 48 labeled trials on a wearable SSVEP task, and up to 40 from a person’s next motor-imagery session: the gain differs by method, and some people’s scores fall.',
      detail: 'SSVEP · 102 people · motor imagery, next session · 51 people' },
    // Split from calibration-budget on 2026-10-02: the LaBraM result adapts on
    // other people and uses no label from the test person, so it is not
    // calibration, and the next-day hold is a different question again.
    'model-adaptation': { kicker: 'Model adaptation', title: 'Which part to update?',
      question: 'New people, next day: which part of a pretrained model should you update?',
      summary: 'LaBraM on new people, same task, zero labels from the test person: head only, last block or LoRA, printed beside the core matrix’s frozen readout. Plus: the next-day experiment, run and held.',
      detail: 'EEGMAT, 36 people · three update rules · next day: held' },
    // "Jev-style" left this card on 2026-10-08; the Jev-style card under the core matrix and the /jev-style/ page
    // carry the name, each with its definition.
    'when-not-to-act': { kicker: 'Abstention · decision research', title: 'When not to act',
      question: 'How often does an EEG decoder fire when nobody is giving a command?',
      summary: 'Command detection read with its false-activation rate; when a decoder should decline to decide, on two protocols; and the decision-research plan, with its three routes.',
      detail: 'Idle, 4-person pilot · non-control, 20 people · reliable decisions, 36 and 70 people' },
    // Since 2026-10-03 (owner decision): Dreem, two cohorts kept apart.
    'sleep-staging': { kicker: 'Sleep staging · simple baselines', title: 'Sleep-stage balance',
      question: 'Why can a sleep stager be right most of the time and still miss whole stages?',
      summary: 'Two simple baselines in 25 healthy sleepers and 55 people with sleep apnoea, as two separate experiments: accuracy beside balanced accuracy, and the stage the stager never predicts.',
      detail: 'Dreem DOD-H and DOD-O · 25 and 55 nights · balanced accuracy' },
    'clinical-groups': { kicker: 'Clinical research', title: 'Clinical groups',
      question: 'Can resting-state EEG separate Parkinson\'s disease from controls?',
      summary: 'A 149-person Parkinson\'s and control comparison beside an age-and-sex-only comparator; neither is a diagnosis.',
      detail: '149 people · one site · balanced accuracy' },
    // Public datasets checked end to end (owner decision D1): Shin2022's people are the one cohort size on the card; eldBETA
    // and ZuCo 2.0 carry no score (D2 and the converted-run hold). Since 2026-10-28 also Kim beta-range, MIND, and Damm and
    // NeBULA as one-person cases (D15, D16, D18), named with no figure. From 2026-11-06 eldBETA is a worked case with all
    // its participants (counts from its cohort export) and the one-person cases are Damm and NeBULA.
    'data-quality': { kicker: 'Data quality and reproducibility', title: 'Checked end to end',
      question: 'What do the files show once a public EEG dataset is checked end to end?',
      summary: 'Public EEG datasets read from their own files: Shin2022’s runs, duplicates and valid windows counted before a participant-held-out check, where the EEG arm sits close to a control that reads only trial duration; training-free CCA on Kim beta-range SSVEP and on every eldBETA participant, with filter-bank CCA beside it there; MIND’s stored markers, read on record IDs; two one-person cases, Damm and NeBULA, with counts and no score; and a timing hold on one converted ZuCo run. The COG-BCI audit identifies exact N-back waveform repeats across release IDs.',
      detail: `Shin2022, 10 people · Kim beta-range · MIND · eldBETA, ${eldbetaPeople} people · one-person cases, counts only · ZuCo, status only` },
    'does-pretraining-help': { kicker: 'Representation controls', title: 'Does pretraining help?',
      question: 'Does pretraining help EEG foundation models like LaBraM and CBraMod?',
      summary: `Matched pretrained and constructor-random encoders under fixed and train-selected readout settings, and the same control for ${countWord(riEncoders, 'en')} further checkpoints on ${countWord(riTasks, 'en')} tasks. Plus further foundation models in the same frozen recipe: three checkpoints and, narrowly, EEGPT above every published row on sleep staging, none above training-free CCA on BETA.`,
      detail: `${countWord(riTasks, 'en', true)} tasks · ${countWord(3 + riEncoders, 'en')} encoders · three random initializations · ${furtherCheckpoints} further checkpoints` },
    'pretraining-exposure': { kicker: 'Provenance & controls', title: 'Pretraining exposure map',
      question: 'Which benchmark datasets do EEG checkpoints’ public pretraining lists name?',
      summary: 'Public pretraining disclosures for 17 selected frozen EEG checkpoints across eight core protocols, with links to exposure evidence for additional scored checkpoints.',
      detail: '17 frozen encoders · 8 core protocols · exposure provenance & random-init controls' },
    'model-scaling': { kicker: 'Parameter & data scale', title: 'Model scaling ladders',
      question: 'Does a larger EEG foundation model perform better?',
      summary: 'Four within-family parameter-scaling ladders (5.8M to 1.97B parameters across LaBraM Quark, REVE, ST-EEGFormer, and LUNA) plus one fixed-parameter corpus ladder on identical frozen-probe protocols: scaling returns depend on model family rather than parameter count alone.',
      detail: '4 families · 5.8M to 1.97B params · 7 core protocols · frozen probes' },
    'online-adaptation': { kicker: 'Online TTA · order control', title: 'Online adaptation & state erasure',
      question: 'Does unsupervised online adaptation help—or erase sustained brain states?',
      summary: 'Strictly causal trial-by-trial EMA Euclidean alignment and self-training across seven protocols, plus an order control on STEW workload (−14.9 pp in prepared order and +1.8 pp shuffled, both relative to static).',
      detail: '7 protocols · causal EMA-EA · participant harm & +16.7 pp replay-order difference' },
    'neural-or-artifact': { kicker: 'Shortcut & confound audit', title: 'Neural signal or artifact?',
      question: 'How much of an EEG decoder’s score comes from eye, muscle, or recording shortcuts?',
      summary: 'Paired ablations across seven core protocols comparing full scalp baselines against ocular/temporal rim channels alone, frequencies above 30 Hz alone, non-rim channels only, 4–40 Hz + drop-1s stripping, and pre-split global normalization.',
      detail: '7 core protocols · rim-only & >30 Hz proxy inputs · 10,000-draw paired CIs' },
    'who-does-not-respond': { kicker: 'Population coverage · equity', title: 'Who does not respond?',
      question: 'Who fails to get above-chance EEG control—and do newer models rescue them?',
      summary: 'Exact one-sided per-participant binomial non-responder prevalence across seven core protocols and three hearing cohorts (n=82), tracking changes in the proportion with detectable above-chance performance.',
      detail: '7 core protocols + 82-person AAD · exact binomial threshold · rescue decomposition' },
    'auditory-attention': { kicker: 'Hearing cohorts · speech AAD', title: 'Auditory attention across hearing cohorts',
      question: 'How does EEG auditory attention decoding compare across hearing cohorts?',
      summary: 'Three-cohort competing-speaker EEG decoding (typical hearing n=29, hearing aid n=29, cochlear implant n=24; CC BY 4.0) with causal IIR, single-to-competing transfer, and a lag ablation testing early stimulus-linked correlations in the implant cohort.',
      detail: '82 people · NH / HA / CI · causal IIR & cochlear-implant lag ablation' },
    'eeg-ecg-fusion': { kicker: 'Multimodal · EEG + ECG', title: 'Synchronized EEG & ECG fusion',
      question: 'Does synchronized ECG improve EEG decoding across cognitive and sleep tasks?',
      summary: 'Synchronized EEG and ECG decoding and frozen LingSante-Pulse-1.0 evaluations across EEGMAT (n=36), OpenNeuro ds008302 (n=117), OpenNeuro ds007262 (n=18), PhysioNet UCDDB clinical sleep (n=25), and COG-BCI version 4 (n=29) continuity gap audits.',
      detail: '5 permissive cohorts · frozen LingSante-Pulse-1.0 · additive vs. interaction fusion' },
    // Since 2026-10-07 (owner approval): route 2. No BOAS figure on the card: the home page and the hub do not
    // carry BOAS's three stated gaps, so the card names the dataset and prints OpenBMI's cohort only.
    'shared-encoder': { kicker: 'Shared encoder · route 2', title: 'One model, several questions',
      question: 'Can one EEG model answer several questions about the same data as well as separate models, and at what cost?',
      summary: 'One shared encoder with a fixed output per question, against a head told which question it is answering and against a separate model per question, at matched data and compute — with what each costs.',
      detail: 'Motor imagery, OpenBMI, 51 people · sleep, BOAS · EESM19, crude' },
    // Route 3 (owner approval of the results, 2026-10-08). No BOAS figure on the card, as on route 2's: the home page and
    // the hub do not carry BOAS's three stated gaps, so the card names BOAS and prints BETA's cohort only.
    'questions-in-language': { kicker: 'Questions in language · route 3', title: 'Questions in language',
      question: 'Can an EEG model answer questions asked in words?',
      summary: 'One small head over frozen EEG features, asked each question by a number, a label template or a description: it works only for questions it was trained on, and not on every dataset.',
      detail: 'SSVEP, BETA, 70 people · sleep, BOAS · secondary: EESM19, OpenBMI, Wearable-102' },
    // Route 3's follow-ups (owner decisions D1, D22, D28): every digit on the card is a value of
    // new-ssvep-frequencies-update.json (BETA's people, the held-out frequencies, Wearable-102's people; the kicker's 3 is
    // the training seeds' count too). The summary counts the follow-ups of both releases, that file's and
    // ssvep-followups-update.json's, in words computed in questions-in-language.ts, which also holds its sentences on
    // filter-bank CCA and the harmonic sum to the later file.
    'new-ssvep-frequencies': { kicker: 'Route 3 follow-ups', title: 'New SSVEP frequencies',
      question: 'What lets a decoder answer an SSVEP frequency it never trained on?',
      summary: `${countWord(ssvepFollowUps.total, 'en', true)} follow-ups: ${countWord(ssvepFollowUps.beta, 'en')} on route 3’s BETA cohort, ${countWord(ssvepFollowUps.wearable, 'en')} on Wearable-102, ${countWord(ssvepFollowUps.wearableOnly, 'en')} of them only there. Heads that read reference spectra or stimulus phase stayed far below CCA, which needs no training; a small learned correction on top of CCA added a few points on BETA and changed little on Wearable-102; filter-bank CCA, untrained too, scored above CCA in every setting tested, and an untrained harmonic sum came out nearly level with a learned eigenvalue head.`,
      detail: 'SSVEP, BETA, 70 people · 8 held-out frequencies · Wearable-102, 102 people' },
    'code-modulated-vep': { kicker: 'New paradigm · c-VEP', title: 'Code-modulated VEP',
      question: 'How well do code-modulated VEP decoders work across window lengths and calibration budgets?',
      summary: 'A 20-class Gold-code visual speller on 30 participants (8 channels, CC0-1.0): reconvolution CCA and forward ridge compared against naive class templates within-person and under zero-training cross-subject transfer, with 0.5–4.2 s window curves and 1–4 block calibration budgets.',
      detail: 'Thielen2021 · 30 people · 20 Gold-code targets · 8 channels' },
    'online-streaming': { kicker: 'Online deployment · latency', title: 'Online streaming & CPU latency',
      question: 'What changes when offline zero-phase filtering becomes strictly causal streaming?',
      summary: 'Paired deltas between zero-phase offline filtering and strictly causal IIR filtering across motor imagery, arithmetic, ERP and 7-band BETA FBCCA — including a matched-order ERP control — beside single-machine 1-thread CPU latency across classical, compact neural and frozen foundation models.',
      detail: '6 core protocols · causal vs. zero-phase · single-machine 1-thread CPU latency' },
    // Owner decisions: the non-scalp batch and the paired-biosignal pilots, one site version. Written with the
    // registrations so the dataset pages and the release log can name the pages they are read on; the pages' own
    // stage refines the copy. Species and modality stay on the card; nothing is ranked.
    // The page (topics/beyond-scalp-eeg.astro) asks it as a question about simple baselines, "signals" rather than
    // "brain signals": the fNIRS result does not exclude systemic effects, so the title claims no brain origin.
    'beyond-scalp-eeg': { kicker: 'Other signals · human and macaque', title: 'Beyond scalp EEG',
      question: 'Do simple baselines work on signals other than scalp EEG?',
      summary: 'fNIRS telling right-hand, left-hand and foot tapping apart in people the classifier never saw; finger velocity from one macaque’s motor-cortex spiking, where a ridge decoder lowers the squared error but not the absolute error; and a numerical coverage check of fNIRS recordings. Intracortical handwriting and functional ultrasound: status only.',
      detail: 'fNIRS, 30 people · intracortical spiking, 1 macaque · fNIRS coverage, 12 people' },
    'pilot-studies': { kicker: 'Pilot studies · small cohorts', title: 'Pilot studies',
      question: 'What can a small pilot show, and what can it not?',
      // BINGO and the handwriting analysis follow their publication switches (pilot-switch.ts); REFED's cohort is its two
      // nominal folders, its clips beside them.
      summary: pilotSummary(false),
      detail: `Orthosis, 8 people · ${bingoReleased ? 'inner speech, BINGO, 17 subject fields · ' : ''}${handwritingReleased ? 'handwriting, 5 people · ' : ''}REFED, 2 nominal folders, 30 clips` },
  },
  zh: {
    'dry-vs-wet': { kicker: '传感器迁移', title: '干电极与湿电极',
      question: '干电极的解码效果能和湿电极一样好吗？',
      summary: '同一批 102 名被试、两种原生八通道记录之间，解码器迁移过去会发生什么？',
      detail: '2 秒 SSVEP · 12 个目标 · 平衡准确率' },
    'screen-to-vr': { kicker: '场景迁移', title: '从屏幕到 VR',
      question: '在屏幕上校准的 P300 解码器，换到 VR 里还管用吗？',
      summary: '同样 21 名被试，在电脑屏幕上校准、在 VR 头显里测试，反之亦然：给出的是切换之后达到的水平，没有同一显示设备上的分数可供比较。另有：P300 解码器在一种图像呈现速率下训练、在另一种速率下测试。',
      detail: 'P300 · VR 中 21 名被试 · 跨图像速率 9 名被试' },
    'fewer-electrodes': { kicker: '电极布局', title: '更少的电极',
      question: '更少的电极、或耳道内电极，能比得上完整的头皮电极吗？',
      summary: '睡眠分期里耳道内对头皮，睁闭眼任务里后部 4 个对全部 16 个电极，基础模型编码器在 BETA 上用 8 个与 4 个电极，以及在 BETA 上模拟电极帽整体偏移一个电极间距：都是具体研究记录中的通道组合。',
      detail: '两项配对比较 · 10 名与 19 名被试 · BETA 8 与 4 个电极，70 名被试 · 模拟电极帽偏移' },
    'on-the-move': { kicker: '运动鲁棒性', title: '移动中的解码',
      question: '走路或跑步时，EEG 解码还管用吗？',
      summary: '站立、行走与跑动时的结果，头皮与耳部记录、互不兼容的时间窗分开呈现。',
      detail: 'SSVEP 平衡准确率 · ERP ROC AUC' },
    'later-sessions': { kicker: '跨会话迁移 · 同一被试', title: '后续会话',
      question: '在较早会话上训练的解码器，到后来还管用吗？',
      summary: '用同一个人较早的会话训练、在较晚的会话上测试，不使用后一次会话的任何标签：跨记录会话的运动想象（简单基线与冻结的 CBraMod）；在发布者标称的后续访次上的目标检测；以及连续光标追踪——在这里，一个常数基线反而更好。',
      detail: '运动想象，WBCIC-SHU，51 与 11 名被试 · RSVP，15 名被试 · 光标追踪，阴性结果' },
    'cross-dataset-transfer': { kicker: '跨实验室与临床迁移', title: '跨数据集与跨设备迁移',
      question: '在一个实验室训练的 EEG 解码器，换到另一个数据集或临床队列还管用吗？',
      summary: '在完全相同的共享电极上做双向零样本跨库迁移：BOAS 与 EESM19 睡眠分期、OpenBMI 与 ds003810 运动想象，以及 bigP3BCI 健康成人与渐冻症（ALS）患者之间的 P300 迁移。',
      detail: '3 组跨队列配对 · 睡眠、运动想象与 ALS P300 · 经典基线与冻结编码器' },
    'readout-and-finetuning': { kicker: '读出与微调机制', title: '冻结探针与端到端微调',
      question: '冻结均值池化探针会低估 EEG 基础模型吗——微调收益又有多少来自预训练？',
      summary: '在零数据重叠的 92.8M 基础模型（PRATIBHA-2）上做因素对照，比较冻结均值岭回归、黎曼高阶池化（RHOP）、注意力池化、秩 8 LoRA 与全参数微调，并配对随机初始化全参数微调对照。',
      detail: '3 项核心协议 · 6 种读出与更新方案 · 配对随机初始化全参数微调' },
    'identity-and-privacy': { kicker: '隐私与状态抹除', title: '在线去标识与隐私悖论',
      question: '因果在线去标识能消除 EEG 身份指纹而不抹掉脑状态吗？',
      summary: '在交替运动想象、连续心算与整夜睡眠上系统审计在线去标识：因果 EMA 去除身份却抹掉持续脑状态，固定校准前缀中心化反向制造高辨识度身份水印，而训练集子空间投影无法泛化到未见被试。',
      detail: '3 项任务 · 6 种表征 · 8 种因果策略 · 隐私×效用四重悖论' },
    'electrode-failure': { kicker: '硬件故障容错', title: '电极脱落与插值恢复',
      question: '测试时电极断连或脱落噪声会发生什么——球面样条插值能救回所有解码器吗？',
      summary: '干净数据训练的解码器在真实通道省略、置零掩码、未标记 50 Hz 脱落噪声与球面样条插值下的实测：坐标感知基础模型用真实省略比置零高出最多 19 pp；样条插值能救回频带功率与基础模型，却因协方差秩亏摧毁黎曼切空间分类器。',
      detail: '3 项核心协议 · 5 种模型 · 省略 vs. 置零 vs. 脱落噪声 vs. 球面样条' },
    'calibration-budget': { kicker: '校准预算', title: '需要多少校准？',
      question: 'EEG 解码器需要多少校准数据？',
      summary: '可穿戴 SSVEP 任务上的 12、24 或 48 个校准试次，以及同一被试下一次运动想象会话中最多 40 个校准试次：增益因方法而异，也有人下降。',
      detail: 'SSVEP · 102 名被试 · 运动想象，下一次会话 · 51 名被试' },
    'model-adaptation': { kicker: '模型适配', title: '该更新哪一部分？',
      question: '新被试、第二天：预训练模型该更新哪一部分？',
      summary: '新被试、同一任务、不使用测试被试的任何标签：LaBraM 只训分类头、最后一个 Transformer 块还是 LoRA，与核心矩阵中冻结编码器的结果并排给出。另有：次日实验，已运行，暂缓发布。',
      detail: 'EEGMAT，36 名被试 · 三种更新方式 · 次日：暂缓' },
    'when-not-to-act': { kicker: '拒识 · 决策研究', title: '何时不该执行',
      question: '没有人下指令时，EEG 解码器误触发有多频繁？',
      summary: '指令检出率与误触发率一起读；在两个协议上测量解码器什么时候该拒绝作出决定；以及决策研究计划和它的三条路线。',
      detail: '空闲，4 人试点 · 非控制状态，20 名被试 · 可靠的决策，36 与 70 名被试' },
    'online-streaming': { kicker: '在线流式 · 推理延迟', title: '在线实时流与 CPU 延迟',
      question: '把离线零相位滤波换成严格因果在线滤波，会发生什么？',
      summary: '在运动想象、心算、ERP 与 7 频带 BETA FBCCA 上配对对比零相位滤波与严格因果 IIR 滤波（附等阶 ERP 对照），并在同一台机器的单线程 CPU 上并排测量经典方法、紧凑神经网络与冻结基础模型的单窗推理耗时。',
      detail: '6 个核心协议 · 因果 vs. 零相位 · 同机单线程 CPU 延迟' },
    'sleep-staging': { kicker: '睡眠分期 · 简单基线', title: '睡眠分期的失衡',
      question: '为什么睡眠分期器大多数时候判对，却仍会漏掉整类睡眠阶段？',
      summary: '25 名健康被试与 55 名睡眠呼吸暂停患者，两个简单基线，作为两项独立实验：准确率与平衡准确率并排，以及分期器从未预测过的那一期。',
      detail: 'Dreem DOD-H 与 DOD-O · 25 晚与 55 晚 · 平衡准确率' },
    'clinical-groups': { kicker: '临床研究', title: '临床分组',
      question: '静息态 EEG 能把帕金森病患者和对照组区分开吗？',
      summary: '149 名被试的帕金森病与对照比较，与一个只用年龄和性别的对照基线并排给出；两者都不是诊断。',
      detail: '149 名被试 · 单中心 · 平衡准确率' },
    'data-quality': { kicker: '数据质量与可复现性', title: '从头核到尾',
      question: '把公开 EEG 数据集从头到尾核一遍，文件里能看到什么？',
      summary: '公开 EEG 数据集，都从文件本身读起：Shin2022 先清点 run、重复文件与有效时间窗，再做整名被试留出的检验，EEG 一组与只读试次时长的对照相差无几；Kim beta 频段 SSVEP 与 eldBETA 全部被试上不需要训练的 CCA，eldBETA 另附滤波器组 CCA；MIND 的存储标记，以记录编号为单位读取；Damm 与 NeBULA 两个单人案例，只给计数、没有分数；以及 ZuCo 一个转换后记录的时间问题，暂缓。COG-BCI 的 N-back 文件核查还发现不同发布编号下的精确波形重复。',
      detail: `Shin2022，10 名被试 · Kim beta 频段 · MIND · eldBETA，${eldbetaPeople} 名被试 · 单人案例，只给计数 · ZuCo，只发状态` },
    'does-pretraining-help': { kicker: '表征对照', title: '预训练有用吗？',
      question: '预训练对 LaBraM、CBraMod 这类 EEG 基础模型有帮助吗？',
      summary: `在固定与训练集内选定两种分类头设置下，对比匹配的预训练编码器与随机初始化编码器，另有${countWord(riEncoders, 'zh')}个检查点在${countWord(riTasks, 'zh')}个任务上做了同样的对照。另有更多基础模型按同样的冻结方案评测：睡眠分期上有 3 个检查点和 EEGPT（差距很窄）高于所有已发布的行，BETA 上没有一个高于免训练的 CCA。`,
      detail: `${countWord(riTasks, 'zh')}个任务 · ${countWord(3 + riEncoders, 'zh')}种编码器 · 三次随机初始化 · 另外 ${furtherCheckpoints} 个检查点` },
    'pretraining-exposure': { kicker: '预训练溯源与对照', title: '预训练数据核查图谱',
      question: 'EEG 检查点的公开预训练清单列出了哪些评测数据集？',
      summary: '汇集 17 个冻结 EEG 检查点在八项核心协议上的公开预训练披露，并链接到其他已评分检查点的核查记录。',
      detail: '17 个冻结编码器 · 8 个核心协议 · 预训练数据核查与随机初始化对照' },
    'model-scaling': { kicker: '参数与语料规模', title: '模型参数缩放阶梯',
      question: '脑电基础模型参数越多，下游表现越好吗？',
      summary: '在相同冻结线性探针协议下对照四个同家族参数阶梯（5.8M 到 1.97B，覆盖 LaBraM Quark、REVE、ST-EEGFormer 与 LUNA）及固定参数语料阶梯：缩放收益取决于模型家族与训练配方，而非参数越大必然越好。',
      detail: '4 个家族 · 5.8M 至 1.97B 参数 · 7 个核心协议 · 冻结探针' },
    'online-adaptation': { kicker: '在线 TTA · 顺序对照', title: '在线自适应与状态抹除',
      question: '无监督在线自适应究竟有效，还是会抹掉持续脑状态？',
      summary: '在七项协议上评测因果逐试次 EMA 欧氏对齐与自训练。STEW 认知负荷相对静态基线的差值为 −14.9 pp（预处理顺序）和 +1.8 pp（打乱顺序）。',
      detail: '7 项协议 · 因果 EMA-EA · 受损人数与 +16.7 pp 的回放顺序差值' },
    'neural-or-artifact': { kicker: '捷径与混杂审计', title: '脑电信号还是伪迹捷径？',
      question: 'EEG 解码分数里，有多少来自眼电、肌电或记录捷径？',
      summary: '在七项核心协议上配对比较全通道基线、仅眼周/颞叶边缘通道、仅 >30 Hz 肌电带、仅内皮层通道、4–40 Hz 去首秒瞬态与全局标准化泄漏对照。',
      detail: '7 项核心协议 · 边缘通道与 >30 Hz 肌电对照 · 配对 95% 区间' },
    'who-does-not-respond': { kicker: '群体覆盖 · 无响应审计', title: '谁没有获得有效控制？',
      question: '哪些人用 EEG 达不到高于随机的控制——新模型能救回他们吗？',
      summary: '用单侧精确二项检验统计七项核心协议与三听力队列（82 人）的无响应者比例，并把新模型的均值增益拆解为救回无响应者与原高分用户增益。',
      detail: '7 项核心协议 + 82 人听觉注意 · 精确二项阈值 · 救人分解' },
    'auditory-attention': { kicker: '听力队列 · 听觉注意', title: '跨听力队列的听觉注意解码',
      question: '听觉注意 EEG 解码在不同听力队列中表现如何？',
      summary: '覆盖 82 人的三听力队列（正常听力 29 人、助听器 29 人、人工耳蜗 24 人，CC BY 4.0）竞争说话人解码、严格因果 IIR、单说话人到竞争说话人迁移与人工耳蜗延迟窗对照。',
      detail: '82 名被试 · 正常听力 / 助听器 / 人工耳蜗 · 因果 IIR 与 0–31 ms 射频伪迹验证' },
    'eeg-ecg-fusion': { kicker: '多模态 · EEG 与 ECG', title: '同步脑电与心电融合',
      question: '同步心电信号能提升认知与睡眠任务上的 EEG 解码吗？',
      summary: '在五个开放许可队列（EEGMAT 36 人、ds008302 117 人、ds007262 18 人、UCDDB 临床睡眠 25 人与 COG-BCI 第 4 版 29 人间隙核查）上检验同步 EEG 与 ECG 解码及冻结 LingSante-Pulse-1.0 编码器的融合、回放与位置模板对照。',
      detail: '5 个开放许可队列 · 冻结 LingSante-Pulse-1.0 · 加性对比交互融合' },
    'shared-encoder': { kicker: '共享编码器 · 第二条路线', title: '一个模型，多个问题',
      question: '一个 EEG 模型回答同一份数据上的多个问题，能和分开的模型一样好吗，代价又是多少？',
      summary: '一个共享编码器、每个问题配一个固定输出，对比“知道自己在回答哪个问题”的分类头，以及每个问题单独一个模型，数据量与计算量保持一致——并给出每种设置的代价。',
      detail: '运动想象，OpenBMI，51 名被试 · 睡眠，BOAS · EESM19，粗略重复' },
    'questions-in-language': { kicker: '用语言提问 · 第三条路线', title: '用语言提问',
      question: 'EEG 模型能回答用文字提出的问题吗？',
      summary: '冻结 EEG 特征上的一个小分类头，每个问题分别用题号、标签模板或描述提出：只对训练过的问题成立，而且不是在每个数据集上都成立。',
      detail: 'SSVEP，BETA，70 名被试 · 睡眠，BOAS · 次要：EESM19、OpenBMI、Wearable-102' },
    'new-ssvep-frequencies': { kicker: '第三条路线 · 后续检验', title: '没见过的 SSVEP 频率',
      question: '解码器靠什么回答没训练过的 SSVEP 频率？',
      summary: `${countWord(ssvepFollowUps.total, 'zh')}项后续检验：${countWord(ssvepFollowUps.beta, 'zh')}项在第三条路线所用的 BETA 队列上，${countWord(ssvepFollowUps.wearable, 'zh')}项在 Wearable-102 上，其中${countWord(ssvepFollowUps.wearableOnly, 'zh')}项只在那里运行。读参考谱或刺激相位的分类头远低于无需训练的 CCA；在 CCA 之上加一个小的学习修正，在 BETA 上有所提高，在 Wearable-102 上变化很小；同样无需训练的滤波器组 CCA 在所测的每种设置下都高于 CCA，无需训练的谐波求和与学习得到的特征值分类头几乎持平。`,
      detail: 'SSVEP，BETA，70 名被试 · 8 个留出频率 · Wearable-102，102 名被试' },
    'code-modulated-vep': { kicker: '新范式 · c-VEP', title: '编码调制视觉诱发电位',
      question: '编码调制 VEP 解码器在不同窗口长度和校准预算下表现如何？',
      summary: '在 30 名被试、8 通道、20 目标 Gold 码拼写器（CC0-1.0）上，对比重卷积 CCA、前向岭回归与直接类模板在个体内留一区组和零校准跨被试迁移下的表现，并给出 0.5–4.2 秒窗口曲线与 1–4 区组校准曲线。',
      detail: 'Thielen2021 · 30 名被试 · 20 个 Gold 码目标 · 8 通道' },
    'beyond-scalp-eeg': { kicker: '其他信号 · 人类与猕猴', title: '头皮 EEG 之外',
      question: '在头皮 EEG 之外的信号上，简单基线管用吗？',
      summary: '用 fNIRS 在分类器从未见过的人身上区分右手、左手手指敲击与脚部敲击；从一只猕猴运动皮层的神经元放电中解码手指速度——岭回归降低了平方误差，却没有降低绝对误差；以及对 fNIRS 记录的数值覆盖核查。皮层内手写与功能超声：只发状态。',
      detail: 'fNIRS，30 名被试 · 皮层内神经元放电，1 只猕猴 · fNIRS 数值覆盖，12 名被试' },
    'pilot-studies': { kicker: '试点研究 · 小样本', title: '试点研究',
      question: '一个小规模试点能说明什么、不能说明什么？',
      summary: pilotSummary(true),
      detail: `Orthosis，8 名被试 · ${bingoReleased ? '内部言语，BINGO，17 个被试字段 · ' : ''}${handwritingReleased ? '手写，5 名被试 · ' : ''}REFED，2 个标称被试文件夹，30 个片段` },
  },
};

/**
 * Where a Chinese topic question may break across lines. Headings use
 * `word-break: keep-all` (global.css) so 协议 never splits between two lines,
 * which also makes a run of Chinese with no punctuation one unbreakable word;
 * on a phone that run is wider than the line, and `overflow-wrap` then cut it
 * wherever the space ran out — "有多常误触|发". Each "|" marks a phrase
 * boundary and renders as <wbr>. The marks are checked against `question` at
 * build time, so the heading and the <title> can never say different things.
 * Keep each phrase at eight characters or fewer: that is what fits a 320px
 * screen at the phone size (topics.css).
 */
export const topicQuestionPhrases: Record<string, string> = {
  'dry-vs-wet': '干电极的|解码效果|能和湿电极|一样好吗？',
  'screen-to-vr': '在屏幕上|校准的 P300 解码器，换到 VR 里|还管用吗？',
  'fewer-electrodes': '更少的电极、|或耳道内电极，|能比得上|完整的|头皮电极吗？',
  'on-the-move': '走路或跑步时，EEG 解码|还管用吗？',
  'later-sessions': '在较早会话上|训练的解码器，|到后来|还管用吗？',
  'cross-dataset-transfer': '在一个实验室|训练的 EEG 解码器，|换到另一个|数据集或|临床队列|还管用吗？',
  'readout-and-finetuning': '冻结均值池化|探针会低估 EEG 基础模型吗——|微调收益|又有多少|来自预训练？',
  'identity-and-privacy': '因果在线去标识|能消除 EEG 身份指纹|而不抹掉|脑状态吗？',
  'electrode-failure': '测试时电极断连|或脱落噪声|会发生什么——|球面样条插值|能救回所有|解码器吗？',
  'calibration-budget': 'EEG 解码器|需要多少|校准数据？',
  'model-adaptation': '新被试、|第二天：|预训练模型|该更新|哪一部分？',
  'when-not-to-act': '没有人下指令时，EEG 解码器|误触发|有多频繁？',
  'online-streaming': '把离线零相位|滤波换成|严格因果|在线滤波，|会发生什么？',
  'sleep-staging': '为什么睡眠分期器|大多数时候判对，|却仍会漏掉|整类睡眠阶段？',
  'clinical-groups': '静息态 EEG 能把|帕金森病患者|和对照组|区分开吗？',
  'does-pretraining-help': '预训练对 LaBraM、CBraMod 这类 EEG 基础模型|有帮助吗？',
  'pretraining-exposure': 'EEG 检查点的|公开预训练清单|列出了哪些|评测数据集？',
  'model-scaling': '脑电基础模型|参数越多，|下游表现|越好吗？',
  'online-adaptation': '无监督在线|自适应究竟|有效，还是会|抹掉持续|脑状态？',
  'neural-or-artifact': 'EEG 解码分数里，|有多少来自|眼电、肌电|或记录捷径？',
  'who-does-not-respond': '哪些人用 EEG |达不到高于|随机的控制——|新模型能|救回他们吗？',
  'auditory-attention': '听觉注意 EEG |解码在不同|听力队列中|表现如何？',
  'eeg-ecg-fusion': '同步心电信号|能提升认知与|睡眠任务上的 |EEG 解码吗？',
  'shared-encoder': '一个 EEG 模型|回答同一份|数据上的|多个问题，|能和分开的模型|一样好吗，|代价又是多少？',
  'questions-in-language': 'EEG 模型|能回答|用文字提出的|问题吗？',
  'new-ssvep-frequencies': '解码器|靠什么|回答|没训练过的 SSVEP 频率？',
  'code-modulated-vep': '编码调制 VEP 解码器|在不同窗口长度|和校准预算下|表现如何？',
  'data-quality': '把公开 EEG 数据集|从头到尾|核一遍，|文件里|能看到什么？',
  'beyond-scalp-eeg': '在头皮 EEG 之外的|信号上，|简单基线|管用吗？',
  'pilot-studies': '一个小规模试点|能说明什么、|不能说明什么？',
};

/* --- The open register (owner decision D1) --------------------------------- */

/**
 * The open register's two ladders, as /datasets/register/ and /methods/register/ print them: each step's name and
 * what the step needs, in both languages. The dataset ladder and the model ladder have distinct names, and every badge
 * names its ladder. Pretraining exposure is a field of a model row, never a step. The register file
 * (open-register-<D>.json `level_definitions`, `rules`) carries the same step names, the same words for what each step
 * needs (`needs_en`, `needs_zh`) and the same rules (the third, on re-upload findings, is owner decision D3), word for
 * word in both languages; #levels prints the file's own words. open-register.ts checks the names, the English and the
 * rules on every build, and the Chinese for what a step needs once the file is final: the provisional file's Chinese
 * still differs at dataset step 2 (说明卡, where the site says 数据卡片) and on every model step, and the freeze
 * takes the Chinese below.
 * No figure here: every count on a register page is a value of the register file.
 */
export interface RegisterStep { step: number; name: Record<Locale, string>; needs: Record<Locale, string> }

export const datasetLadder: RegisterStep[] = [
  { step: 1, name: { en: 'Listed', zh: '已列出' },
    needs: { en: 'Host record read: host, licence as stated and by whom, size, whether access is gated',
             zh: '已读取托管记录：托管方、所声明的许可及声明者、数据规模、是否需要授权访问' } },
  { step: 2, name: { en: 'Read', zh: '已读取' },
    needs: { en: 'Files opened; a specification sheet from the files, compared with the card',
             zh: '已打开文件；根据文件整理规格表，并与数据卡片对照' } },
  { step: 3, name: { en: 'Traced', zh: '已追溯' },
    needs: { en: 'Derivation, original terms against declared terms, consent or ethics statement, pinned revision',
             zh: '来源链、原始条款与声明条款的对照、知情同意或伦理声明、固定版本' } },
  { step: 4, name: { en: 'Run', zh: '已运行' },
    needs: { en: 'Fixed-protocol baseline here, chance from trial counts, share of participants above chance, result or hold on a page',
             zh: '本站按固定协议运行的基线、按试次数计算的随机水平、高于随机水平的被试比例、页面上的结果或暂缓说明' } },
  { step: 5, name: { en: 'In the matrix', zh: '已进入核心矩阵' },
    needs: { en: 'Comparable on a protocol page', zh: '可在协议页上比较' } },
];

export const modelLadder: RegisterStep[] = [
  { step: 1, name: { en: 'Identified', zh: '已识别' },
    needs: { en: 'Official record matched: paper, repository or model page',
             zh: '与官方记录对上：论文、代码仓库或模型页面' } },
  { step: 2, name: { en: 'Terms recorded', zh: '已记录条款' },
    needs: { en: 'Licence for each part (code, weights, data); file listing read',
             zh: '逐部分记下许可（代码、权重、数据）；读过文件清单' } },
  { step: 3, name: { en: 'Files checked', zh: '已检查文件' },
    needs: { en: 'Downloaded, hash-checked, restored or smoke-tested',
             zh: '已下载、核对哈希、加载恢复或做过试运行' } },
  { step: 4, name: { en: 'Scored here', zh: '已在本站评分' },
    needs: { en: 'A result computed here and published on a page',
             zh: '在本站算出结果，并发布在页面上' } },
  { step: 5, name: { en: 'In the matrix', zh: '已进入核心矩阵' },
    needs: { en: 'Comparable on the core protocol pages', zh: '可在核心协议页面上比较' } },
];

/** A row's correction route: a mail to the corrections address naming the row's opaque id, and nothing else. */
export const registerCorrectionHref = (rowId: string) => {
  if (!/^r-[a-z0-9-]+$/.test(rowId)) throw new Error(`i18n.ts: ${rowId} is not an opaque register row id`);
  return `mailto:${contact.corrections}?subject=${encodeURIComponent(`Register row ${rowId}`)}`;
};

/** The register pages' shared words. Badge texts are built here so both ladders say their name the same way. */
export const registerCopy = {
  en: {
    datasets: {
      title: 'Open register · datasets',
      h1: 'Every EEG dataset we know of, and how far we checked it',
      lede: 'Every EEG dataset we know of, with the furthest step we have checked and what that step showed. Anything can be listed here. The score tables keep their own rules: rights review, aggregate results only, no redistribution.',
    },
    methods: {
      title: 'Open register · models',
      h1: 'Every EEG model and paper we track, and how far we checked it',
      lede: 'Every EEG model and paper we track, with the furthest step we have checked, what that step showed and the terms of its code, weights and data.',
    },
    levelsH2: 'The steps',
    ladderName: { dataset: 'Dataset ladder', model: 'Model ladder' },
    rules: [
      'Gated data, or data that needs a signed or requested agreement, stays at step 1 unless we accept its terms.',
      'Suspected re-uploads stay at step 1 whatever their gating. They are compared by metadata only, and none of their files is downloaded.',
      'A finding about a re-upload is stated only when an independent check confirms it and a captured page of the original terms backs it.',
      'Rows state facts.',
      'Every row has a correction route.',
    ],
    datasetBadge: (step: number, gap?: { step: number; item: string }) =>
      `Step ${step} of 5 · ${datasetLadder[step - 1].name.en}${gap ? ` · gap at step ${gap.step}: ${gap.item}` : ''}`,
    modelBadge: (step: number) => `Model ladder · step ${step} of 5 · ${modelLadder[step - 1].name.en}`,
    status: { published: 'Published', score_held: 'Score held', status_only: 'Status only', planned: 'Planned', listed: 'Listed' } as Record<string, string>,
    groups: { hf: 'Hugging Face uploads', eegdash: 'OpenNeuro via EEGDash', site: 'This site’s datasets', moabb: 'MOABB catalog',
              agreement: 'Corpora that require an agreement or request' } as Record<string, string>,
    datasetColumns: ['Dataset', 'Signal · task', 'Terms as stated', 'Checked to', 'What we found'],
    modelColumns: ['Model or paper', 'Kind · signal', 'Terms by part (code / weights / data)', 'Checked to', 'What we found'],
    rows: 'rows',
    correct: 'Correct this row',
    rowLink: 'Row in the open register →',
    datasetsLink: 'The open register: every EEG dataset we know of, and how far we checked it →',
    methodsLink: 'The model register: every EEG model and paper we track, and how far we checked it →',
  },
  zh: {
    datasets: {
      title: '开放登记册 · 数据集',
      h1: '我们知道的每个 EEG 数据集，以及核验到了哪一步',
      lede: '我们知道的每个 EEG 数据集，核验到了哪一步、那一步看到了什么。任何数据集都可以列在这里；分数表照旧按自己的规则：权利审查、只发布聚合结果、不再分发数据。',
    },
    methods: {
      title: '开放登记册 · 模型',
      h1: '我们关注的每个 EEG 模型与论文，以及核验到了哪一步',
      lede: '我们关注的每个 EEG 模型与论文，核验到了哪一步、那一步看到了什么，以及其代码、权重与数据各自的条款。',
    },
    levelsH2: '核验的步骤',
    ladderName: { dataset: '数据集核验', model: '模型核验' },
    rules: [
      '需要授权才能获取的数据，或需要签署、申请协议的数据，除非我们接受其条款，否则停留在第 1 步。',
      '疑似转传的数据无论是否需要授权都停留在第 1 步。它们只按元数据比对，不下载任何文件。',
      '关于转传的发现，只有经独立核查确认、并有原始条款页面的存档为据时才会写出。',
      '每一行只陈述事实。',
      '每一行都有更正途径。',
    ],
    datasetBadge: (step: number, gap?: { step: number; item: string }) =>
      `第 ${step} 步（共 5 步）· ${datasetLadder[step - 1].name.zh}${gap ? ` · 第 ${gap.step} 步缺：${gap.item}` : ''}`,
    modelBadge: (step: number) => `模型核验 · 第 ${step} 步（共 5 步）· ${modelLadder[step - 1].name.zh}`,
    status: { published: '已发布', score_held: '分数暂缓', status_only: '只发状态', planned: '计划中', listed: '已列出' } as Record<string, string>,
    groups: { hf: 'Hugging Face 上的上传', eegdash: '经 EEGDash 镜像的 OpenNeuro 数据', site: '本站的数据集', moabb: 'MOABB 目录',
              agreement: '需要签署协议或提出申请的语料' } as Record<string, string>,
    datasetColumns: ['数据集', '信号 · 任务', '所述条款', '核验到', '核验所见'],
    modelColumns: ['模型或论文', '类型 · 信号', '各部分条款（代码 / 权重 / 数据）', '核验到', '核验所见'],
    rows: '行',
    correct: '更正这一行',
    rowLink: '开放登记册中的这一行 →',
    datasetsLink: '开放登记册：我们知道的每个 EEG 数据集，以及核验到了哪一步 →',
    methodsLink: '模型登记册：我们关注的每个 EEG 模型与论文，以及核验到了哪一步 →',
  },
} satisfies Record<Locale, unknown>;

/** The h1 of a topic page as phrases, to be joined with <wbr>. */
export function questionPhrases(slug: string, locale: Locale): string[] {
  const question = topicCards[locale][slug].question;
  const marked = locale === 'zh' ? topicQuestionPhrases[slug] : undefined;
  if (!marked) return [question];
  if (marked.replace(/\|/g, '') !== question)
    throw new Error(`i18n.ts: topicQuestionPhrases['${slug}'] no longer matches its question`);
  return marked.split('|');
}
