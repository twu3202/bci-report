/**
 * The transfer-coverage map: which kinds of transfer this site has evidence on,
 * and in what state.
 *
 * Rows are what changes between training and test (a new person, another
 * session or day, another sensor or montage, another context, another dataset).
 * Columns are the site's own state words: Measured, Status only, Held, Not
 * measured. A state says whether evidence exists, not whether transfer works.
 *
 * What a cell may hold: links, short labels, and cohort sizes. Never a score.
 * Every cohort size is a `Fig` — a leaf of the served file it comes from, printed
 * with data-fig and re-read by check-workbench.mjs, which also pins each one to
 * the payload field it must equal. Labels and notes carry no digit of their own
 * (names such as P300 aside); this module refuses to build if one does.
 *
 * A held entry links its own row of the holds register (/releases/#hold-<id>)
 * and prints no figure; it must stand for an open hold in releases.ts, as must a
 * status-only entry that names one, so a closed hold fails the build until the
 * map moves its entry. A paired comparison of two sensor sets scored on the same
 * data is marked `comparison`: it is not a train-on-one, test-on-the-other
 * transfer. `with` names what else changes in the same contrast (movement and
 * session together, a new person and a new sensor together); it is shown in both
 * modes, so the compact map cannot read as a clean single change.
 *
 * Shown compact on the home page (labels and n) and in full on /topics/#transfer
 * (with the row's gloss and a one-line note per entry). Since 2026-10-02.
 */
import data from './mvp.json';
import deployment from './deployment-topics.json';
import evidence from './evidence-update.json';
import clinical from './clinical-update.json';
import context from './context-update.json';
import adaptation from './adaptation-update.json';
import extension from './extension-update.json';
import large from './large-source-update.json';
import later from './later-sessions-update.json';
import beyond from './beyond-scalp-update.json';
import pilot from './pilot-studies-update.json';
import dqu from './data-quality-update.json';
import ies from './clinical-iesseeg-update.json';
import nsf from './new-ssvep-frequencies-update.json';
import nlm from './neurolm-eegmat-update.json';
import nrv from './neurorvq-update.json';
import cap from './electrode-shift-update.json';
import asg from './clinical-aseeg-update.json';
import m2 from './cross-dataset-transfer-20261219.json';
import { holds } from './releases';
import { bingoReleased, handwritingReleased } from './pilot-switch';
import { FM_JSON, fmAdaptation, fmAdaptationMeta, fmProtocols } from './foundation-models';
import type { Fig, L } from './entities';

export const mapStates = ['measured', 'status', 'held', 'absent'] as const;
export type MapState = typeof mapStates[number];

export interface MapEntry {
  /** `<row>:<entry>`, stable; printed as data-map so check-workbench can pin each n. */
  key: string;
  label: L;
  /** Locale-free. Held entries link their row of the holds register. */
  href?: string;
  /** Cohort sizes, largest first: each a leaf of its served file. */
  n?: Fig[];
  /** Two sensor sets scored on the same data: a paired comparison, not a transfer. */
  comparison?: boolean;
  /** What else changes at the same time, shown as a tag in both modes: the entry cannot isolate its row's change. */
  with?: L;
  /** Held and status-only entries: the open hold in releases.ts they stand for. */
  hold?: string;
  /** One line, on the full map only. */
  note?: L;
}

export interface MapRow {
  id: 'person' | 'session' | 'sensor' | 'context' | 'dataset';
  axis: L;
  gloss: L;
  cells: Record<MapState, MapEntry[]>;
}

const DEP = 'deployment-topics.json', EVI = 'evidence-update.json', CLI = 'clinical-update.json',
      CTX = 'context-update.json', ADA = 'adaptation-update.json', EXT = 'extension-update.json',
      LSU = 'large-source-update.json', LTS = 'later-sessions-update.json', BSU = 'beyond-scalp-update.json',
      PSU = 'pilot-studies-update.json', DQF = 'data-quality-update.json', IESF = 'clinical-iesseeg-update.json',
      NSFF = 'new-ssvep-frequencies-update.json', NLMF = 'neurolm-eegmat-update.json', NRVF = 'neurorvq-update.json',
      CAPF = 'electrode-shift-update.json', ASGF = 'clinical-aseeg-update.json', M2F = 'cross-dataset-transfer-20261219.json';
const count = (raw: number, src: string): Fig => ({ raw, fmt: 'count', src });

/** The cohort sizes behind a deployment track (one regime, if given), largest first. */
function depPeople(track: string, regime?: string): Fig[] {
  const sizes = [...new Set(deployment.rows.filter(r => r.track === track && (!regime || r.training_regime === regime))
    .map(r => r.participants))].sort((a, b) => b - a);
  if (!sizes.length) throw new Error(`transfer-map.ts: no deployment rows for ${track}${regime ? ` / ${regime}` : ''}`);
  return sizes.map(n => count(n, DEP));
}
const statusOnly = <T extends { id: string }>(list: T[], id: string): T => {
  const hit = list.find(x => x.id === id);
  if (!hit) throw new Error(`transfer-map.ts: no status-only entry ${id}`);
  return hit;
};

const ada = adaptation.results['eegmat-labram-adaptation'];
const crossSession = statusOnly(context.status_only, 'stieger-longitudinal');
const clinicalCohort = clinical.results.ds004584.cohort.people;
const vr = (context.results as Record<string, any>)['vr-pc-p300'];
const ltrsvp = extension.results['ltrsvp-rate-transfer'];
// 2026-10-03. Dreem: each night is one person's and is held out once, scored by a
// model fitted on other people's nights of the same cohort, so it is new-person
// evidence — two cohorts, two experiments, one entry with both sizes. OpenBMI: the
// same person and task, trained on session 1 and tested on session 2; nothing else
// changes in that contrast, so it carries no `with` tag.
const dreemCohorts = Object.values(large.results['dreem-sleep-baselines'].cohorts).map(c => c.nights).sort((a, b) => b - a);
const openbmi = large.results['openbmi-cross-session-calibration'];
// 2026-10-04. The v9 EEGMAT adaptation: new people, same task, zero labels from the test person, as the
// LaBraM adaptation; one fixed recipe, not a ranking. BETA at eight against four electrodes: two core
// protocols, each trained and tested on its own, so a paired-design comparison, not a transfer.
if (fmAdaptation.length !== 9) throw new Error('transfer-map.ts: the v9 adaptation entry says nine encoders');
const betaPeople = fmProtocols.find(p => p.id === 'beta-4ch')!.people;
// The later-sessions question: each the same person, trained on an earlier session and tested on a later one with no
// labels from it. WBCIC-SHU has two cohorts (one entry, both sizes); the RSVP source one. Forenzo counts records,
// which the export says are not proven unique people, so its entry prints no n (the legend says n is people).
const wbcicCohorts = Object.values(later.results['wbcic-cross-session-cpu'].cohorts).map(c => c.people).sort((a, b) => b - a);
const rsvpPeople = later.results['rsvp-later-visits'].cohort.people;
if (later.results['forenzo-continuous-control'].coverage.counting_unit !== 'cohort records, not proven unique people')
  throw new Error('transfer-map.ts: the Forenzo entry prints no n because its export counts records, not people');
// Beyond scalp EEG (owner decision 1, 2026-10-12): Bak et al.'s fNIRS is new-person evidence — each person held out
// once, the classifier fitted on everyone else — so it sits in the person row, named as fNIRS, never beside an EEG
// figure. MC_RTT splits trials within one session (no transfer) and ds007420 is a coverage check, so neither appears.
const bak = beyond.results['bak-fnirs-loso'];
if (bak.species !== 'human' || bak.modality !== 'fNIRS' || bak.design.folds !== bak.cohort.people || bak.design.training_people !== bak.cohort.people - 1)
  throw new Error('transfer-map.ts: the Bak entry is human fNIRS with every person held out once');
// The pilot studies (owner decision 1, 2026-10-12). Orthosis holds each person out once, in all three configurations
// of its one cohort, so it is one new-person entry with the cohort counted once. BINGO holds a subject field out with
// both its languages, and trains in one language and tests in the other: a person entry, and a context entry where the
// language and the person change together; it counts source-defined fields, not proven people, so neither prints an n.
// REFED's two nominal folders are a computational diagnostic about stimulus identity, not transfer evidence: no entry.
// BINGO's two entries follow its publication switch (pilot-switch.ts): held, the map shows neither. The handwriting
// analysis holds each of its five people out once, so it is a person entry with its n while its switch releases it.
const orthosis = pilot.results['orthosis-64ch-classical'], bingoX = (pilot.results as Record<string, any>)['bingo-cross-language'];
const handX = (pilot.results as Record<string, any>)['handwriting-mask-aware'];
if (handwritingReleased && (!handX.cohort.split.startsWith('five leave-one-person-out folds') || handX.cohort.people !== 5))
  throw new Error('transfer-map.ts: the handwriting entry holds each of its five people out once');
if (!orthosis.cohort.split.startsWith('leave one whole person out') || !orthosis.cohort.counted_once.includes('one cohort')
    || !['orthosis-58ch-classical', 'orthosis-eegpt-vs-58ch'].every(id => pilot.results[id as 'orthosis-58ch-classical'].cohort.people === orthosis.cohort.people))
  throw new Error('transfer-map.ts: the Orthosis entry is one cohort, every person held out once');
if (bingoReleased && (!bingoX.task.includes('each source field is held out whole') || !bingoX.cohort.counting_unit.startsWith('source-defined subject fields')
    || !bingoX.directions.some((d: { kind: string }) => d.kind === 'cross-language')))
  throw new Error('transfer-map.ts: the BINGO entries hold a subject field out, count fields, and cross languages');

// 2026-11-06 entries. Each guard names the entry it protects and reads the payload's own statement of the design.
if (dqu.shin2022.method.evaluation !== 'leave-one-participant-out' || dqu.shin2022.method.folds !== dqu.shin2022.scope.participants)
  throw new Error('transfer-map.ts: the Shin2022 entry holds each participant out once');
if (!ies.cohort.split.includes('participant-disjoint') || ies.cohort.held_out_people * ies.cohort.folds !== ies.cohort.people)
  throw new Error('transfer-map.ts: the IESSEEG entry holds each person out once in participant-disjoint folds');
if (!nlm.cohort.split.startsWith('whole participants held out'))
  throw new Error('transfer-map.ts: the NeuroLM EEGMAT entry holds whole participants out');
if (!nrv.blocks.length || !nrv.blocks.every(b => b.split.startsWith('whole participants held out')))
  throw new Error('transfer-map.ts: the NeuroRVQ entry holds whole participants out on every task');
if (nsf.wearable.retraining !== false || nsf.wearable.source_dataset !== 'BETA')
  throw new Error('transfer-map.ts: the Wearable-102 entry is BETA-trained models run without retraining');
if (!(nsf.cohort.person_folds > 1 && nsf.cohort.held_out_frequencies > 0))
  throw new Error('transfer-map.ts: the held-out-frequencies entry leaves out people and frequencies together');
if (cap.placement.transfer_map.row !== 'sensor' || cap.placement.transfer_map.state !== 'measured' || cap.placement.transfer_map.comparison)
  throw new Error('transfer-map.ts: the cap-shift entry is a measured sensor transfer, not a comparison');
if (asg.split.folds !== 5)
  throw new Error('transfer-map.ts: the ASEEG entry holds each person out once in five participant folds');
const nrvPeople = nrv.blocks.map(b => b.cohort.people).sort((a, b) => b - a);

// The core matrix's new-person protocols are the ones its payload labels so.
if (!data.tracks.some(t => t.short === 'Transfer to a new person'))
  throw new Error('transfer-map.ts: the core matrix no longer labels any protocol "Transfer to a new person"');

const dryWet = depPeople('wearable-sensor-transfer', 'participant_disjoint_source_training');
const mobileErp = depPeople('mobile-erp');

export const mapRows: MapRow[] = [
  {
    id: 'person',
    axis: { en: 'Person', zh: '被试' },
    gloss: { en: 'New people: trained on others, tested on someone the model never saw', zh: '新被试：用其他人训练，在训练中没见过的人身上测试' },
    cells: {
      measured: [
        { key: 'person:core-matrix', label: { en: 'Core matrix · new-person protocols', zh: '核心矩阵 · 新被试协议' }, href: '/#overview',
          note: { en: 'Every protocol whose split is “transfer to a new person”: participant-disjoint folds.', zh: '数据划分为“迁移到新被试”的每个协议：被试不重叠的折。' } },
        { key: 'person:dry-vs-wet', label: { en: 'Dry vs. wet electrodes', zh: '干电极与湿电极' }, href: '/topics/dry-vs-wet/', n: dryWet, with: { en: 'sensor', zh: '传感器' },
          note: { en: 'Source models trained on other people, so the new person and the new sensor arrive together.', zh: '源模型用其他被试训练，所以新被试与新传感器是同时出现的。' } },
        { key: 'person:model-adaptation', label: { en: 'LaBraM adaptation · EEGMAT', zh: 'LaBraM 适配 · EEGMAT' }, href: '/topics/model-adaptation/#adaptation',
          n: [count(ada.cohort.people, ADA)],
          note: { en: 'New people, same task, zero labels from the test person.', zh: '新被试、同一任务、不使用测试被试的任何标签。' } },
        { key: 'person:mobile-ssvep', label: { en: 'Standing to walking and running, SSVEP', zh: '从站立到行走与跑动，SSVEP' }, href: '/topics/on-the-move/',
          n: depPeople('mobile-ssvep-2s', 'standing_other_participants_only'), with: { en: 'movement', zh: '运动' },
          note: { en: 'Trained on other people standing, tested on a new person on the move.', zh: '用其他被试站立时的数据训练，在运动中的新被试身上测试。' } },
        { key: 'person:pretraining', label: { en: 'Pretraining controls', zh: '预训练对照' }, href: '/topics/does-pretraining-help/',
          n: depPeople('pretraining-attribution-fixed'),
          note: { en: 'Frozen encoders with a readout fitted on other people, on a motor-imagery and a mental-workload task.', zh: '冻结编码器，分类头在其他被试上拟合，分别用于运动想象任务和脑力负荷任务。' } },
        { key: 'person:v9-adaptation', label: { en: 'Nine encoders adapted · EEGMAT', zh: '九个编码器的适配 · EEGMAT' }, href: '/topics/does-pretraining-help/#v9-adaptation',
          n: [count(fmAdaptationMeta.people.raw, FM_JSON)],
          note: { en: 'A head on the frozen encoder against LoRA, new people, zero labels from the test person, one fixed recipe.', zh: '冻结编码器上的分类头对比 LoRA，新被试，不使用测试被试的任何标签，一个固定方案。' } },
        { key: 'person:clinical', label: { en: 'Parkinson’s disease vs. controls', zh: '帕金森病与对照' }, href: '/topics/clinical-groups/',
          n: [count(clinicalCohort, CLI)],
          note: { en: 'Every person held out once; one site.', zh: '每名被试各留出一次；单中心。' } },
        { key: 'person:iesseeg', label: { en: 'Infantile spasms vs. controls · IESSEEG', zh: '婴儿癫痫性痉挛与对照 · IESSEEG' }, href: '/topics/clinical-groups/#iesseeg',
          n: [count(ies.cohort.people, IESF)],
          note: { en: 'The publisher’s participant-disjoint folds: each person held out once; one institution.', zh: '发布者给出的被试不重叠的折：每名被试各留出一次；单一机构。' } },
        { key: 'person:aseeg', label: { en: 'Schizophrenia vs. controls · ASEEG', zh: '精神分裂症与对照 · ASEEG' }, href: '/topics/clinical-groups/#aseeg',
          n: [count(asg.cohorts.eyes_closed.people, ASGF)],
          note: { en: 'Each person held out once in stratified participant folds, averaged over split seeds; one clinic.', zh: '在分层的被试折中每名被试各留出一次，并对划分随机种子取平均；单一诊所。' } },
        { key: 'person:sleep-staging', label: { en: 'Sleep staging · Dreem, two cohorts', zh: '睡眠分期 · Dreem，两个队列' }, href: '/topics/sleep-staging/',
          n: dreemCohorts.map(n => count(n, LSU)),
          note: { en: 'Each night held out once and scored by a model fitted on other people’s nights of the same cohort; the two cohorts are separate experiments.', zh: '每一晚各留出一次，由同一队列中其他人的夜晚拟合的模型评分；两个队列是两项独立实验。' } },
        { key: 'person:bak-fnirs', label: { en: 'fNIRS, executed tapping · Bak et al.', zh: 'fNIRS，实际敲击动作 · Bak 等人' }, href: '/topics/beyond-scalp-eeg/#bak-fnirs',
          n: [count(bak.cohort.people, BSU)],
          note: { en: 'Human fNIRS: each person held out once and classified by a model fitted on everyone else.', zh: '人类 fNIRS：每名被试各留出一次，由用其余所有人拟合的模型分类。' } },
        { key: 'person:shin2022', label: { en: 'Cursor control, dry electrodes · Shin2022', zh: '光标控制，干电极 · Shin2022' }, href: '/topics/data-quality/#shin2022',
          n: [count(dqu.shin2022.scope.participants, DQF)],
          note: { en: 'Each participant held out once and scored by a ridge fitted on the others.', zh: '每名被试各留出一次，由用其余被试拟合的岭回归评分。' } },
        { key: 'person:orthosis', label: { en: 'Orthosis device errors · EEG pilot', zh: '矫形器设备错误 · EEG 试点' }, href: '/topics/pilot-studies/#orthosis',
          n: [count(orthosis.cohort.people, PSU)],
          note: { en: 'Each person held out once, with a probe fitted on the other seven: classical features on two channel sets and frozen EEGPT, one cohort counted once.', zh: '每名被试各留出一次，分类头用其余七名被试拟合：两组通道上的经典特征与冻结的 EEGPT，同一个队列只计一次。' } },
        ...(bingoReleased ? [{ key: 'person:bingo', label: { en: 'Inner speech, Greek and English · BINGO', zh: '内部言语，希腊语与英语 · BINGO' }, href: '/topics/pilot-studies/#bingo',
          note: { en: 'A negative result near chance, a subject field left out at a time. Counted in subject fields as the source defines them, not proven distinct people, so no n is shown.', zh: '阴性结果，接近随机水平，每次留出一个被试字段。按数据源定义的被试字段计数，不能证明是不同的人，所以不标 n。' } }] : []),
        ...(handwritingReleased ? [{ key: 'person:handwriting', label: { en: 'Imagined handwriting, four coded labels · EEG pilot', zh: '想象书写，四个编码标签 · EEG 试点' }, href: '/topics/pilot-studies/#handwriting',
          n: [count(handX.cohort.people, PSU)],
          note: { en: 'Each person held out once, with a model fitted on the other four: a reused development cohort and a data-quality case study, just above chance.', zh: '每名被试各留出一次，模型用其余四名被试拟合：重复使用的开发队列，一项数据质量案例研究，结果仅略高于随机水平。' } }] : []),
        { key: 'person:neurolm-eegmat', label: { en: 'Frozen NeuroLM, arithmetic and rest · EEGMAT', zh: '冻结的 NeuroLM，心算与静息 · EEGMAT' }, href: '/topics/pilot-studies/#neurolm-eegmat',
          n: [count(nlm.cohort.people, NLMF)],
          note: { en: 'Whole participants held out across folds; a separate pilot panel.', zh: '整名被试跨折留出；单独的试点一栏。' } },
        { key: 'person:neurorvq', label: { en: 'Frozen NeuroRVQ on three tasks', zh: '冻结的 NeuroRVQ，三项任务' }, href: '/topics/pilot-studies/#neurorvq',
          n: nrvPeople.map(n => count(n, NRVF)),
          note: { en: 'Whole participants held out on each task; a separate pilot panel.', zh: '每项任务都整名被试留出；单独的试点一栏。' } },
      ],
      status: [],
      held: [
        { key: 'person:dreem-amplitude-sensitive-models', hold: 'dreem-amplitude-sensitive-models', href: '/releases/#hold-dreem-amplitude-sensitive-models',
          label: { en: 'Neural and foundation models on the Dreem cohorts', zh: 'Dreem 队列上的神经网络与基础模型' },
          note: { en: 'Not run: the source’s physical units disagree.', zh: '未运行：数据源的物理单位说法不一致。' } },
        { key: 'person:clinical-foundation-models', hold: 'clinical-foundation-models', href: '/releases/#hold-clinical-foundation-models',
          label: { en: 'Foundation models on the clinical cohort', zh: '临床队列上的基础模型' },
          note: { en: 'Not run: the source states no physical amplitude unit.', zh: '未运行：数据源没有说明物理幅值单位。' } },
      ],
      absent: [],
    },
  },
  {
    id: 'session',
    axis: { en: 'Session / day', zh: '会话 / 天' },
    gloss: { en: 'The same person, another session or another day', zh: '同一被试，换一次会话或换一天' },
    cells: {
      measured: [
        { key: 'session:mobile-erp', label: { en: 'Mobile ERP · first session to the others', zh: '移动 ERP · 第一次会话到其余会话' },
          href: '/topics/on-the-move/#erp-heading', n: mobileErp, with: { en: 'movement', zh: '运动' },
          note: { en: 'Fitted on the person’s first session, standing; the session and the movement change together.', zh: '在该被试第一次会话（站立）上拟合；会话与运动一起变化，相互混杂。' } },
        { key: 'session:openbmi', label: { en: 'OpenBMI motor imagery · first session to the second', zh: 'OpenBMI 运动想象 · 第一次会话到第二次' },
          href: '/topics/calibration-budget/#next-session', n: [count(openbmi.cohort.evaluated, LSU)],
          note: { en: 'The same person and task: trained on the first session, tested on the second, with and without a few of its labelled trials.', zh: '同一被试、同一任务：在第一次会话上训练、在第二次会话上测试，加入或不加入该会话的少量校准试次。' } },
        { key: 'session:wbcic', label: { en: 'WBCIC-SHU motor imagery · an earlier session to a later one', zh: 'WBCIC-SHU 运动想象 · 较早会话到较晚会话' },
          href: '/topics/later-sessions/#wbcic-shu', n: wbcicCohorts.map(n => count(n, LTS)),
          note: { en: 'Two cohorts kept apart: simple baselines, and frozen CBraMod with a readout, fitted on each person’s first recording session and tested on their third with no labels from it.', zh: '两个队列分开分析：简单基线，以及带分类头的冻结 CBraMod，都在每名被试的第一次记录会话上拟合，在其第三次会话上测试，不使用该会话的标签。' } },
        { key: 'session:rsvp', label: { en: 'Longitudinal RSVP · first visit to later visits', zh: '纵向 RSVP · 第一次访次到后续访次' },
          href: '/topics/later-sessions/#longitudinal-rsvp', n: [count(rsvpPeople, LTS)],
          note: { en: 'One decoder per person, trained at the first visit and scored at the publisher’s nominal later visits.', zh: '每名被试一个解码器，在第一次访次训练，在发布者标称的后续访次上评分。' } },
        { key: 'session:forenzo', label: { en: 'Continuous cursor tracking · earliest to latest session', zh: '连续光标追踪 · 最早会话到最晚会话' },
          href: '/topics/later-sessions/#forenzo',
          note: { en: 'A negative result: a constant baseline did better. Counted in records, not proven unique people, so no n is shown.', zh: '阴性结果：一个常数基线反而更好。按记录计数，不能证明是不同的人，所以不标 n。' } },
      ],
      status: [
        { key: 'session:cross-session', label: { en: 'Cross-session pilot', zh: '跨会话试点' }, href: '/topics/model-adaptation/#cross-session', hold: 'stieger-longitudinal',
          n: [count(crossSession.feasibility.people, CTX)],
          note: { en: 'One person: every score would be that person’s, so none is published.', zh: '只有一名被试：任何分数都是这个人的分数，所以不发布。' } },
      ],
      held: [
        { key: 'session:next-day', hold: 'bnci2015-001-crossday', href: '/releases/#hold-bnci2015-001-crossday',
          label: { en: 'Next-day adaptation', zh: '次日适配' },
          note: { en: 'Run and independently replayed; held for a licence and ethics review.', zh: '已运行并通过独立复核；因许可与伦理审查暂缓。' } },
      ],
      absent: [],
    },
  },
  {
    id: 'sensor',
    axis: { en: 'Sensor / montage', zh: '传感器 / 电极布局' },
    gloss: { en: 'Another sensor type or another set of electrodes', zh: '换一种传感器或另一组电极' },
    cells: {
      measured: [
        { key: 'sensor:dry-vs-wet', label: { en: 'Dry ⇄ wet electrodes', zh: '干电极 ⇄ 湿电极' }, href: '/topics/dry-vs-wet/', n: dryWet, with: { en: 'person', zh: '被试' },
          note: { en: 'Trained on one sensor type, tested on the other, in both directions.', zh: '在一种电极上训练、在另一种上测试，两个方向都做了。' } },
        { key: 'sensor:in-ear', label: { en: 'In-ear vs. scalp, sleep', zh: '耳道内与头皮，睡眠' }, href: '/topics/fewer-electrodes/#montage-finding',
          n: [count(evidence.results.eesm23.cohort.people, EVI)], comparison: true,
          note: { en: 'Both electrode sets scored on the same epochs.', zh: '两组电极在相同数据帧上评分。' } },
        { key: 'sensor:posterior-subset', label: { en: 'Posterior subset vs. all electrodes', zh: '后部子集与全部电极' }, href: '/topics/fewer-electrodes/#posterior-subset',
          n: [count(evidence.results.alphawaves.cohort.people, EVI)], comparison: true,
          note: { en: 'A software subset of one headset.', zh: '同一设备上的软件子集。' } },
        { key: 'sensor:beta-montage', label: { en: 'BETA, eight vs. four electrodes', zh: 'BETA，八个与四个电极' }, href: '/topics/fewer-electrodes/#v9-montage',
          n: [count(betaPeople, FM_JSON)], comparison: true,
          note: { en: 'Two core protocols on the same people and folds, each trained and tested on its own.', zh: '同一批被试、同样的折上的两个核心协议，各自训练、各自测试。' } },
        { key: 'sensor:cap-shift', label: { en: 'Cap shifted by one electrode spacing, BETA', zh: 'BETA，电极帽整体偏移一个电极间距' }, href: '/topics/fewer-electrodes/#cap-shift',
          n: [count(cap.cohort.people, CAPF)],
          note: { en: 'Simulated on the same recordings: decoders fitted at the original positions, tested with each electrode read one position over.', zh: '在同一批记录上模拟：在原位置拟合的解码器，用整体挪了一个位置的电极读数来测试。' } },
        { key: 'sensor:headsets', label: { en: 'Cross-lab amplifier transfer (BOAS ⇄ EESM19, OpenBMI ⇄ ds003810)', zh: '跨实验室放大器迁移（BOAS ⇄ EESM19、OpenBMI ⇄ ds003810）' }, href: '/topics/cross-dataset-transfer/',
          n: [
            count(m2.pairs.sleep_boas_eesm19.n_participants_a, M2F),
            count(m2.pairs.sleep_boas_eesm19.n_participants_b, M2F),
            count(m2.pairs.mi_openbmi_ds003810.n_participants_a, M2F),
            count(m2.pairs.mi_openbmi_ds003810.n_participants_b, M2F),
          ],
          with: { en: 'dataset and person', zh: '数据集与被试' },
          note: { en: 'Different laboratories and EEG amplifiers aligned on exact shared scalp electrodes in sleep staging and motor imagery.', zh: '不同实验室与放大器在完全相同的共享头皮电极上做睡眠分期与运动想象双向零样本迁移。' } },
      ],
      status: [],
      held: [],
      absent: [],
    },
  },
  {
    id: 'context',
    axis: { en: 'Context', zh: '场景' },
    gloss: { en: 'Another display, movement, image rate, language or stimulus frequency', zh: '换显示设备、身体运动、图像速率、语言或刺激频率' },
    cells: {
      measured: [
        { key: 'context:screen-to-vr', label: { en: 'Screen ⇄ VR, P300', zh: '屏幕 ⇄ VR，P300' }, href: '/topics/screen-to-vr/',
          n: [count(vr.cohort.people, CTX)],
          note: { en: 'The same people, calibrated on one display and tested on the other.', zh: '同样的被试，在一种显示设备上校准、在另一种上测试。' } },
        { key: 'context:mobile-ssvep', label: { en: 'Standing to walking and running, SSVEP', zh: '从站立到行走与跑动，SSVEP' }, href: '/topics/on-the-move/',
          n: depPeople('mobile-ssvep-2s', 'standing_other_participants_only'), with: { en: 'person', zh: '被试' },
          note: { en: 'Trained on other people standing, tested on a new person on the move.', zh: '用其他被试站立时的数据训练，在运动中的新被试身上测试。' } },
        { key: 'context:mobile-erp', label: { en: 'Standing to walking and running, ERP', zh: '从站立到行走与跑动，ERP' }, href: '/topics/on-the-move/#erp-heading',
          n: mobileErp, with: { en: 'session', zh: '会话' },
          note: { en: 'The same person; movement and session change together.', zh: '同一被试；运动与会话一起变化。' } },
        { key: 'context:image-rate', label: { en: 'Image rate, P300', zh: '图像速率，P300' }, href: '/topics/screen-to-vr/#image-rate',
          n: [count(ltrsvp.cohort.people, EXT)], with: { en: 'recording', zh: '记录' },
          note: { en: 'Trained on one recording at one rate, tested on a different recording: rate and recording change together.', zh: '在一种速率的一段记录上训练、在另一段记录上测试：速率与记录一起变化。' } },
        ...(bingoReleased ? [{ key: 'context:bingo-language', label: { en: 'Greek ⇄ English inner speech', zh: '希腊语 ⇄ 英语内部言语' }, href: '/topics/pilot-studies/#bingo', with: { en: 'person', zh: '被试' },
          note: { en: 'Trained in one language and tested in the other, on a subject field left out: the language and the person change together. A negative result near chance.', zh: '用一种语言训练、在另一种语言上测试，测试的是留出的被试字段：语言与被试一起变化。阴性结果，接近随机水平。' } }] : []),
        { key: 'context:held-out-frequencies', label: { en: 'SSVEP frequencies left out of training · BETA', zh: '训练中留出的 SSVEP 频率 · BETA' }, href: '/topics/new-ssvep-frequencies/',
          n: [count(nsf.cohort.people, NSFF)], with: { en: 'person', zh: '被试' },
          note: { en: 'Tested on frequencies and people left out of training together.', zh: '在训练中同时留出的频率与被试上测试。' } },
      ],
      status: [],
      held: [],
      absent: [],
    },
  },
  {
    id: 'dataset',
    axis: { en: 'Dataset', zh: '数据集' },
    gloss: { en: 'Trained on one dataset, tested on another', zh: '在一个数据集上训练，在另一个上测试' },
    cells: {
      measured: [
        { key: 'dataset:beta-to-wearable', label: { en: 'BETA to Wearable-102, SSVEP', zh: '从 BETA 到 Wearable-102，SSVEP' }, href: '/topics/new-ssvep-frequencies/#wearable-transfer',
          n: [count(nsf.wearable.people, NSFF)], with: { en: 'sensor', zh: '传感器' },
          note: { en: 'Models trained on BETA, run unchanged on Wearable-102’s dry and wet headbands; the documentation cannot rule out that some people are in both.', zh: '在 BETA 上训练的模型原样用于 Wearable-102 的干、湿两种头带；数据文档无法排除有些人同时出现在两个数据集里。' } },
        { key: 'dataset:sleep-boas-eesm19', label: { en: 'BOAS ⇄ EESM19, sleep staging', zh: 'BOAS ⇄ EESM19，睡眠分期' }, href: '/topics/cross-dataset-transfer/#sleep-boas-eesm19',
          n: [count(m2.pairs.sleep_boas_eesm19.n_participants_a, M2F), count(m2.pairs.sleep_boas_eesm19.n_participants_b, M2F)],
          with: { en: 'sensor and person', zh: '传感器与被试' },
          note: { en: 'Bidirectional zero-shot transfer across Spanish and Danish sleep laboratories on identical shared scalp channels.', zh: '西班牙与丹麦睡眠实验室在相同共享头皮通道上的双向零样本迁移。' } },
        { key: 'dataset:mi-openbmi-ds003810', label: { en: 'OpenBMI ⇄ ds003810, motor imagery', zh: 'OpenBMI ⇄ ds003810，运动想象' }, href: '/topics/cross-dataset-transfer/#mi-openbmi-ds003810',
          n: [count(m2.pairs.mi_openbmi_ds003810.n_participants_a, M2F), count(m2.pairs.mi_openbmi_ds003810.n_participants_b, M2F)],
          with: { en: 'sensor and person', zh: '传感器与被试' },
          note: { en: 'Bidirectional zero-shot motor-imagery transfer across Korean and Argentinian laboratories; collapses near chance across all tested decoders.', zh: '韩国与阿根廷实验室的双向零样本运动想象迁移，所有解码器均跌回随机附近。' } },
        { key: 'dataset:bigp3bci-als', label: { en: 'Healthy ⇄ ALS patients, bigP3BCI P300', zh: '健康成人 ⇄ ALS 患者，bigP3BCI P300' }, href: '/topics/cross-dataset-transfer/#bigp3bci-als-transfer',
          n: [count(m2.pairs.p300_healthy_vs_als_bigp3bci.cohort_a.n_participants, M2F), count(m2.pairs.p300_healthy_vs_als_bigp3bci.cohort_b.n_participants, M2F)],
          with: { en: 'clinical group', zh: '临床人群' },
          note: { en: 'Bidirectional zero-shot clinical P300 transfer between healthy adults and ALS patients on shared channels.', zh: '健康成人与渐冻症患者在共享通道上的双向零样本 P300 迁移。' } },
      ],
      status: [],
      held: [],
      absent: [],
    },
  },
];

// What the map may not say. Checked when the site builds, so a cell cannot
// carry a hand-typed figure, a held entry cannot name or link its source, and a
// held entry cannot outlive its hold.
{
  const openHolds = new Set(holds.filter(h => !h.closed).map(h => h.id));
  const keys = new Set<string>();
  const digitFree = (s: string) => !/\d/.test(s.replace(/[A-Za-z]+-?\d+/g, ''));
  for (const row of mapRows) for (const state of mapStates) for (const e of row.cells[state]) {
    if (keys.has(e.key) || !e.key.startsWith(`${row.id}:`)) throw new Error(`transfer-map.ts: bad or repeated key ${e.key}`);
    keys.add(e.key);
    for (const text of [e.label.en, e.label.zh ?? '', e.note?.en ?? '', e.note?.zh ?? '', e.with?.en ?? '', e.with?.zh ?? '', row.axis.en, row.axis.zh ?? '', row.gloss.en, row.gloss.zh ?? ''])
      if (!digitFree(text)) throw new Error(`transfer-map.ts: ${e.key} prints a figure that is not a cohort size: "${text}"`);
    if (state === 'held' && (!e.hold || e.href !== `/releases/#hold-${e.hold}`))
      throw new Error(`transfer-map.ts: ${e.key} must stand for a hold and link its row in the holds register`);
    // An entry standing for a hold follows it: once the hold closes, the build fails until the map moves the entry.
    if (e.hold && !openHolds.has(e.hold)) throw new Error(`transfer-map.ts: ${e.key} stands for ${e.hold}, which is not an open hold`);
    if (e.hold && state !== 'held' && state !== 'status') throw new Error(`transfer-map.ts: ${e.key} names a hold outside the Held and Status-only columns`);
    // Hold cards carry no figures (releases.ts), and a held entry is a hold card in miniature.
    if (state === 'held' && e.n) throw new Error(`transfer-map.ts: ${e.key} is held, so it prints no cohort size`);
    if ((state === 'measured' || state === 'status') && !e.href) throw new Error(`transfer-map.ts: ${e.key} needs a link to its evidence`);
    if (state === 'absent' && (e.href || e.n)) throw new Error(`transfer-map.ts: ${e.key} is not measured, so it has no link or cohort`);
  }
}
