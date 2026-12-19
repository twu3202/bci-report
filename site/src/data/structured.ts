/**
 * schema.org Dataset markup, built from the published payloads.
 *
 * Why this exists: the site was not discoverable through the channel its
 * audience actually uses. Google Dataset Search indexes `Dataset` markup
 * specifically, and this project publishes exactly that — licensed, downloadable,
 * cohort-level measurements with named sources. Plain pages carrying the numbers
 * in a table are invisible to it.
 *
 * Every field is derived from `mvp.json` or `deployment-topics.json` rather than
 * written out here, because markup that drifts from the page is worse than no
 * markup: it is a claim to a crawler that the page does not support.
 *
 * `citation` credits the upstream datasets by DOI. The recordings are not
 * redistributed here, so this is the only place the machine-readable record can
 * point a reader back to the people who collected them.
 *
 * The home Dataset is the umbrella record: its version and dates come from the
 * release log (releases.ts), the same newest release CITATION.cff and /api/
 * cite, and its `distribution` is every file the releases ship. Until
 * 2026-10-02 it carried the core snapshot's 2026-09-20 version and only the
 * core files, so the record Dataset Search would show disagreed with the
 * citation the project asks for.
 */
import data from './mvp.json';
import deployment from './deployment-topics.json';
import evidence from './evidence-update.json';
import clinical from './clinical-update.json';
import context from './context-update.json';
import adaptation from './adaptation-update.json';
import extension from './extension-update.json';
import large from './large-source-update.json';
import shared from './shared-representation-update.json';
import reliable from './reliable-decisions-update.json';
import later from './later-sessions-update.json';
import language from './questions-in-language-update.json';
import beyond from './beyond-scalp-update.json';
import pilot from './pilot-studies-update.json';
// The open-register release's four result files (owner decision D1).
import ssvepFollowUps from './new-ssvep-frequencies-update.json';
import dataQuality from './data-quality-update.json';
import sourceIntake from './source-intake-20261212.json';
import clinicalIesseeg from './clinical-iesseeg-update.json';
import neurolmEegmat from './neurolm-eegmat-update.json';
// The 2026-10-28 round's four result files (owner decisions D14–D29).
import ssvepCards from './ssvep-followups-update.json';
import neurorvq from './neurorvq-update.json';
import eegmatTen from './eegmat-ten-second-update.json';
import datasetChecks from './dataset-checks-update.json';
import { archive, site } from './site';
import { plainAnswer } from './answer';
import { betaSplitErratum, latestRelease, releases } from './releases';
import { servedFiles } from './files';
import { topicPages } from './topics';
import { topicCards } from './i18n';
import { datasets as datasetEntities } from './entities';
import { FM_JSON, fmFileOf, fmMatrixModels, fmRelease } from './foundation-models';
import { EEGPT_JSON, eegptModel, eegptRelease } from './eegpt-core';
// The 2026-11-06 release's payloads (release-switches.ts says which of them are present).
import coreMatrix from './core-matrix-20261106.json';
import logpowerRidge from './logpower-ridge-update.json';
import foundationCheckpoints from './foundation-checkpoints-update.json';
import electrodeShift from './electrode-shift-update.json';
import eldbetaCohort from './eldbeta-cohort-update.json';
import clinicalAseeg from './clinical-aseeg-update.json';
import { matrixCounts, matrixTracks } from './core-matrix';
import { NSP_PAYLOAD, nspReleased, riPayload, sjescPayload } from './release-switches';
import { citeFilesFor } from './cite-files-1106';

/** The aggregate results carry the licence the Hugging Face mirror declares. */
const LICENSE = 'https://creativecommons.org/licenses/by/4.0/';

const abs = (path: string) => new URL(path, site.origin).href;

/** A project byline, not a person: schema.org's Organization, which Google accepts for `creator`. */
export const creator = {
  '@type': 'Organization',
  name: site.name,
  url: site.origin,
} as const;

/** The same project elsewhere: the code repository and the Hugging Face mirror of the data. */
const sameAs = [site.mirror, site.repository];

/** DOIs and source URLs of the datasets that actually contributed a number. */
function sourceCitations(): string[] {
  const used = new Set(data.tracks.map(t => t.dataset));
  const core = data.datasets
    .filter(d => used.has(d.name))
    .map(d => d.source)
    .filter((s): s is string => Boolean(s));
  // Every dataset with a page has a published result in some release; its
  // sources are the credit the later batches carry.
  return [...new Set([...core, ...datasetEntities.flatMap(d => d.sources)])];
}

const formatOf = (file: string) => (file.endsWith('.csv') ? 'text/csv' : 'application/json');

function download(path: string, format: string) {
  return { '@type': 'DataDownload', encodingFormat: format, contentUrl: abs(path) };
}

export function homeDataset() {
  const protocols = data.tracks.length;
  // The matrix's filled cells: the released rows and core-matrix-update-20261106's (core-matrix.ts matrixCounts).
  const comparisons = matrixCounts.comparisons;
  const questions = topicPages.map(t => topicCards.en[t.slug].title.replace(/\?$/, ''));
  return {
    '@context': 'https://schema.org',
    '@type': 'Dataset',
    name: `${site.name}: aggregate EEG decoding results`,
    description:
      `Cohort-level results for ${protocols} public EEG decoding protocols — ` +
      `${comparisons} model-by-protocol comparisons covering motor imagery, SSVEP at four ` +
      'and eight electrodes, P300 and semantic ERP, cognitive load, sleep staging and idle ' +
      'false activations. Every score is reported with the protocol that produced it: cohort ' +
      'size, electrode count, evaluation mode, chance level and training budget. ' +
      `Separately reviewed batches bear on ${topicPages.length} deployment questions (${questions.join('; ')}), ` +
      'each in its own file and never summed with the matrix. No raw EEG, no per-participant scores.',
    url: abs('/'),
    sameAs,
    license: LICENSE,
    creator,
    isAccessibleForFree: true,
    version: latestRelease.id,
    // The Zenodo concept DOI: it resolves to the newest archived release.
    identifier: archive.conceptUrl,
    datePublished: releases.at(-1)!.date,
    dateModified: latestRelease.date,
    measurementTechnique: HOME_TECHNIQUE,
    keywords: ['EEG', 'brain-computer interface', 'benchmark', 'motor imagery', 'SSVEP',
               'P300', 'sleep staging', 'electroencephalography', 'EEG foundation models',
               'dry electrodes', 'calibration'],
    citation: sourceCitations(),
    // Every file any release ships, newest release first: the later batches are
    // part of this record, not only of the topic pages that print them.
    distribution: [...new Set(servedFiles.map(f => f.file))].map(f => download(`/data/${f}`, formatOf(f))),
    hasPart: topicPages.map(t => ({
      '@type': 'Dataset',
      name: `${site.name}: ${topicCards.en[t.slug].title}`,
      description: `${topicCards.en[t.slug].question} ${topicCards.en[t.slug].summary}`,
      url: abs(`/topics/${t.slug}/`),
      license: LICENSE,
      creator,
    })),
  };
}

/**
 * Topics whose figures come from a later export than deployment-topics.json,
 * and what they measure. A topic can use both (on-the-move), only the evidence
 * update (fewer-electrodes), or only the clinical update (clinical-groups);
 * `distribution` must name whichever actually holds its numbers.
 * calibration-budget gained one on 2026-10-01, when its adaptation roadmap was
 * replaced by measured results; until then it was absent on purpose, because a
 * Dataset entity must not imply a result a roadmap does not have. On 2026-10-02
 * those results moved to model-adaptation, and calibration-budget went back to
 * deployment-topics.json alone, until 2026-10-03 added the OpenBMI next-session
 * result (large-source-update.json) beside it. sleep-staging (2026-10-03) reads
 * that file only. model-adaptation also prints, for scale, the
 * core matrix's frozen LaBraM readout (experiments.json) and the adapter's
 * parameter counts from the 2026-09-22 engineering check (evidence-update.json),
 * so their releases are named too. Its next-day statuses carry no figure.
 * `metrics` feeds variableMeasured, which names what the page measures: a
 * parameter count is a property of the adapter, not a measurement, so the
 * engineering check has none (2026-10-02 review). It stays in `distribution`
 * and in the cite block, which name the files the printed figures come from.
 */
type LaterExport = { file: string; release: string; generated: string; metrics: string[] };
const contextExport = (metrics: string[]): LaterExport =>
  ({ file: '/data/context-update.json', release: context.release_id, generated: context.generated_at, metrics });
// The 2026-10-02 batch: the YSU extension on when-not-to-act, LTRSVP on screen-to-vr.
const extensionExport = (metrics: string[]): LaterExport =>
  ({ file: '/data/extension-update.json', release: extension.release_id, generated: extension.generated_at, metrics });
// The 2026-10-03 batch: Dreem on sleep-staging, OpenBMI on calibration-budget.
const largeSourceExport = (metrics: string[]): LaterExport =>
  ({ file: '/data/large-source-update.json', release: large.release_id, generated: large.generated_at, metrics });
// The 2026-10-04 v9 batch: its JSON (adaptation arms and the export's comparisons) and the CSV of each
// protocol a topic prints, then the core release whose rows they are read against.
const fmExports = (protocols: string[], core: boolean): LaterExport[] => [
  { file: `/data/${FM_JSON}`, release: fmRelease.id, generated: fmRelease.date, metrics: ['balanced_accuracy'] },
  ...protocols.map(p => ({ file: `/data/${fmFileOf(p)}`, release: fmRelease.id, generated: fmRelease.date, metrics: ['balanced_accuracy'] })),
  ...(core ? [{ file: '/data/experiments.json', release: data.releaseId, generated: data.generatedAt, metrics: ['balanced_accuracy'] }] : []),
];
// EEGPT on the core matrix (2026-10-13): its own export, whose attribution rows does-pretraining-help prints beside the
// published LaBraM and CBraMod rows (and whose frozen cells the protocol pages print).
const eegptExport: LaterExport = { file: `/data/${EEGPT_JSON}`, release: eegptRelease.id, generated: eegptRelease.date,
                                   metrics: ['balanced_accuracy', 'participant_mean_balanced_accuracy'] };
// The open-register release (owner decision D1, 2026-10-20): IESSEEG's section on clinical-groups and NeuroLM's separate
// panel on pilot-studies, each from its own export, beside the page's earlier one.
const iesseegExport: LaterExport = { file: '/data/clinical-iesseeg-update.json', release: clinicalIesseeg.release_id,
                                     generated: clinicalIesseeg.generated_at, metrics: ['balanced_accuracy', 'auroc'] };
const neurolmExport: LaterExport = { file: '/data/neurolm-eegmat-update.json', release: neurolmEegmat.release_id,
                                     generated: neurolmEegmat.generated_at,
                                     metrics: ['balanced_accuracy', 'macro_f1', 'paired_difference_balanced_accuracy'] };
// The 2026-10-28 round (owner decisions D14–D29): each page that prints the round's figures names the round's export
// after the page's earlier one, whose release opened the page and keeps its question, short answer and card. The
// protocol pages, fewer-electrodes, questions-in-language, /jev-style/ and Wearable-102's page point to them with no figure.
const ssvepCardsExport: LaterExport = { file: '/data/ssvep-followups-update.json', release: ssvepCards.release_id, generated: ssvepCards.generated_at,
  metrics: ['accuracy', 'balanced_accuracy', 'paired_difference_accuracy', 'paired_difference_balanced_accuracy', 'decision_change_share',
            'harmonic_gap_squared_correlation', 'pairwise_win_fraction', 'component_wall_time_ms'] };
const neurorvqExport: LaterExport = { file: '/data/neurorvq-update.json', release: neurorvq.release_id, generated: neurorvq.generated_at,
  metrics: ['balanced_accuracy', 'macro_f1', 'paired_difference_balanced_accuracy'] };
const eegmatTenExport: LaterExport = { file: '/data/eegmat-ten-second-update.json', release: eegmatTen.release_id, generated: eegmatTen.generated_at,
  metrics: ['balanced_accuracy', 'paired_difference_balanced_accuracy'] };
const datasetChecksExport: LaterExport = { file: '/data/dataset-checks-update.json', release: datasetChecks.release_id, generated: datasetChecks.generated_at,
  metrics: ['mean_participant_accuracy', 'record_id_mean_balanced_accuracy', 'difference_balanced_accuracy'] };
// 2026-11-06: each page that prints a figure of the day's files names the file's release after the page's earlier one. The
// NSP study is present only while released, the Signal-JEPA export only while served, and the controls and checkpoints always.
const fcExport: LaterExport = { file: '/data/foundation-checkpoints-update.json', release: foundationCheckpoints.release_id,
  generated: foundationCheckpoints.generated_at, metrics: ['balanced_accuracy', 'macro_f1', 'paired_difference_balanced_accuracy'] };
const riExport: LaterExport = { file: '/data/random-init-controls-update.json', release: riPayload.release_id, generated: riPayload.generated_at,
  metrics: ['participant_mean_balanced_accuracy', 'paired_difference_balanced_accuracy'] };
const nspExport = (): LaterExport[] => nspReleased ? [{ file: '/data/nsp-components-update.json', release: NSP_PAYLOAD.release_id,
  generated: NSP_PAYLOAD.generated_at, metrics: ['balanced_accuracy', 'paired_difference_balanced_accuracy', 'probe_accuracy', 'cosine_drop'] }] : [];
const electrodeShiftExport: LaterExport = { file: '/data/electrode-shift-update.json', release: electrodeShift.release_id, generated: electrodeShift.generated_at,
  metrics: ['accuracy', 'paired_difference_accuracy', 'people_losing_10pp_or_more'] };
const eldbetaCohortExport: LaterExport = { file: '/data/eldbeta-cohort-update.json', release: eldbetaCohort.release_id, generated: eldbetaCohort.generated_at,
  metrics: ['mean_participant_accuracy', 'paired_difference_accuracy', 'people_at_or_above_binomial_threshold'] };
const aseegExport: LaterExport = { file: '/data/clinical-aseeg-update.json', release: clinicalAseeg.release_id, generated: clinicalAseeg.generated_at,
  metrics: ['balanced_accuracy', 'auroc', 'paired_difference_balanced_accuracy'] };
const LATER_EXPORTS: Record<string, LaterExport | LaterExport[]> = {
  // Route 3's follow-ups on SSVEP frequencies the decoder never trained on: its own export, and since 2026-10-28 cards 8
  // to 14 from theirs (ssvep-followups-update.json supersedes card 8's status entry; the earlier file keeps its bytes).
  // The route 3 page links it with no figure, so questions-in-language's entry below is unchanged.
  'new-ssvep-frequencies': [{ file: '/data/new-ssvep-frequencies-update.json', release: ssvepFollowUps.release_id,
                              generated: ssvepFollowUps.generated_at,
                              metrics: ['accuracy', 'balanced_accuracy', 'paired_difference_accuracy', 'paired_difference_balanced_accuracy',
                                        'decision_transition_share'] },
                            ssvepCardsExport],
  // Public datasets checked end to end: its own export (Shin2022's arms and coverage chain; eldBETA's counts), and since
  // 2026-10-28 the dataset checks (Kim beta-range's CCA baseline, MIND's conditional case; Damm and NeBULA held).
  'data-quality': [{ file: '/data/data-quality-update.json', release: dataQuality.release_id, generated: dataQuality.generated_at,
                     metrics: ['participant_mean_balanced_accuracy', 'pooled_balanced_accuracy', 'window_counts'] },
                   datasetChecksExport, eldbetaCohortExport,
                   { file: '/data/deployment-checks-20261122.json', release: 'deployment-checks-update-20261122',
                     generated: '2026-11-22T06:30:00Z', metrics: ['pooled_fault_window_share'] },
                   { file: '/data/cog-bci-audit-20261201.json', release: 'cog-bci-audit-20261201',
                     generated: '2026-12-01', metrics: ['file_coverage_counts', 'exact_waveform_repeat_groups'] },
                   { file: '/data/source-intake-20261212.json', release: sourceIntake.release_id,
                     generated: sourceIntake.release_date, metrics: ['event_rows', 'indexed_files_matching_sha256_and_size'] }],
  // Beyond scalp EEG (owner decision, 2026-10-12): its own export only — human fNIRS, one macaque's intracortical
  // spiking and an fNIRS coverage check, each its own species, signal and metric; two sources status only.
  // Since 2026-11-29 also hybrid EEG+fNIRS+ECG (ds007554), Brain Treebank sEEG, and FALCON H2 diagnostics.
  'beyond-scalp-eeg': [{ file: '/data/beyond-scalp-update.json', release: beyond.release_id, generated: beyond.generated_at,
                         metrics: ['balanced_accuracy', 'class_recall', 'r_squared', 'rmse', 'mae', 'optical_value_counts'] },
                       { file: '/data/real-world-multimodal-20261201.json', release: 'real-world-multimodal-20261201',
                         generated: '2026-12-01',
                         metrics: ['balanced_accuracy', 'auroc', 'pearson_r', 'firing_rate_correlation'] }],
  // The pilot studies (owner decision, 2026-10-12): its own export only, every pilot outside every leaderboard and
  // model ranking. EEGPT's directory card on /methods/ links the Orthosis section and prints none of its figures.
  // Since 2026-10-20 also NeuroLM's frozen features on EEGMAT, a separate panel outside the pilot count (its own export);
  // since 2026-10-28 two more such panels, NeuroRVQ on three tasks and the ten-second EEGMAT probes (D19), each its own export.
  'pilot-studies': [{ file: '/data/pilot-studies-update.json', release: pilot.release_id, generated: pilot.generated_at,
                      metrics: ['balanced_accuracy', 'auroc', 'average_precision', 'paired_difference_balanced_accuracy',
                                'top3_accuracy', 'equal_axis_mae'] },
                    neurolmExport, neurorvqExport, eegmatTenExport, ...nspExport()],
  // A decoder trained on an earlier session, tested on a later one: its own export only (WBCIC-SHU, the longitudinal
  // RSVP source and Forenzo). does-pretraining-help links the page and prints none of its figures.
  'later-sessions': { file: '/data/later-sessions-update.json', release: later.release_id, generated: later.generated_at,
                      metrics: ['balanced_accuracy', 'accuracy', 'macro_f1', 'paired_difference_balanced_accuracy', 'auroc', 'average_precision', 'log_loss',
                                'brier_score', 'expected_calibration_error', 'paired_difference_auroc', 'joint_source_sd_normalized_rmse',
                                'paired_difference_normalized_rmse', 'raw_rmse', 'r_squared', 'pearson_correlation'] },
  // Since 2026-10-07: route 2 of the decision-research plan, its own export only. when-not-to-act's roadmap links
  // the page and prints no figure of it, so its entry below is unchanged.
  'shared-encoder': { file: '/data/shared-representation-update.json', release: shared.release_id, generated: shared.generated_at,
                      metrics: ['balanced_accuracy', 'paired_difference_balanced_accuracy', 'log_remaining_error_ratio', 'auroc'] },
  // Route 3, questions in language: its export, and the wordings file it prints the count of (one release).
  'questions-in-language': [{ file: '/data/questions-in-language-update.json', release: language.release_id, generated: language.generated_at,
                              metrics: ['balanced_accuracy', 'paired_difference_balanced_accuracy', 'log_remaining_error_ratio', 'auroc',
                                        'paired_difference_auroc', 'answer_flip_rate', 'log_loss'] },
                            { file: '/data/questions-in-language-wordings.json', release: language.release_id, generated: language.generated_at, metrics: [] }],
  'sleep-staging': largeSourceExport(['accuracy', 'balanced_accuracy', 'macro_f1', 'cohen_kappa', 'recall', 'precision', 'f1']),
  'calibration-budget': largeSourceExport(['balanced_accuracy']),
  'screen-to-vr': [contextExport(['balanced_accuracy', 'auroc']), extensionExport(['balanced_accuracy', 'auroc'])],
  // Since 2026-10-04 also BETA at eight and four electrodes and the six-channel sleep column for the
  // v9 encoders (their CSVs, and the export's four-minus-eight comparison), beside the released rows; since
  // 2026-10-13 EEGPT's row there too, from its own export.
  'fewer-electrodes': [{ file: '/data/evidence-update.json', release: evidence.release_id,
                         generated: evidence.generated_at,
                         metrics: ['person_mean_balanced_accuracy', 'macro_f1'] },
                       ...fmExports(['beta-8ch', 'beta-4ch', 'sleep-scalp'], true), eegptExport, electrodeShiftExport,
                       { file: '/data/beta-curves-20261122.json', release: 'beta-curves-update-20261122',
                         generated: '2026-11-22T06:30:00Z', metrics: ['balanced_accuracy', 'derived_itr_bpm'] },
                       { file: '/data/protocol-audit-20261201.json', release: 'protocol-audit-20261201',
                         generated: '2026-12-01', metrics: ['balanced_accuracy', 'paired_difference_balanced_accuracy'] }],
  // Since 2026-10-04: the v9 frozen encoders on sleep, BETA and EEGMAT, REVE Base against Large and the
  // masking ablation (every scored core protocol's CSV), with the released rows they are read against. Since
  // 2026-10-13 also EEGPT's attribution rows, beside the published LaBraM and CBraMod rows, and its sleep and BETA rows.
  'does-pretraining-help': [...fmExports(['mi-rest', 'beta-8ch', 'beta-4ch', 'arithmetic-rest', 'p300-target', 'semantic-target', 'sleep-scalp'], true), eegptExport,
                            fcExport, riExport,
                            { file: '/data/foundation-increment-20261210.json', release: 'foundation-increment-20261210',
                              generated: '2026-12-10', metrics: ['balanced_accuracy', 'paired_difference_balanced_accuracy'] },
                            { file: '/data/foundation-probes-20261210.json', release: 'foundation-probes-20261210',
                              generated: '2026-12-10', metrics: ['balanced_accuracy', 'paired_difference_balanced_accuracy'] }],
  'pretraining-exposure': [{ file: '/data/foundation-probes-20261122.json', release: 'foundation-probes-update-20261122',
                             generated: '2026-11-22T06:30:00Z', metrics: ['balanced_accuracy', 'macro_f1'] },
                           { file: '/data/foundation-probes-20261210.json', release: 'foundation-probes-20261210',
                             generated: '2026-12-10', metrics: ['balanced_accuracy', 'macro_f1', 'cpu_latency_ms'] },
                           { file: '/data/foundation-probes-20261219.json', release: 'foundation-probes-20261219',
                             generated: '2026-12-19', metrics: ['balanced_accuracy', 'macro_f1', 'cpu_latency_ms'] },
                           { file: '/data/errata-20261130.json', release: 'errata-20261130',
                             generated: '2026-11-30', metrics: [] },
                           ...fmExports([], false), fcExport],
  'code-modulated-vep': { file: '/data/cvep-thielen2021-20261122.json', release: 'cvep-thielen2021-update-20261122',
                          generated: '2026-11-22T06:30:00Z', metrics: ['balanced_accuracy', 'macro_f1', 'derived_itr_bpm'] },
  'online-streaming': [{ file: '/data/online-streaming-20261122.json', release: 'online-streaming-update-20261122',
                         generated: '2026-11-22T06:30:00Z', metrics: ['balanced_accuracy', 'paired_difference_balanced_accuracy', 'cpu_latency_ms'] },
                       { file: '/data/real-world-multimodal-20261201.json', release: 'real-world-multimodal-20261201',
                         generated: '2026-12-01', metrics: ['balanced_accuracy', 'auroc', 'flash_bytes', 'peak_sram_bytes'] }],
  'on-the-move': [{ file: '/data/evidence-update.json', release: evidence.release_id,
                    generated: evidence.generated_at,
                    metrics: ['signed_correlation_r', 'predictive_r_squared'] },
                  contextExport(['balanced_accuracy', 'macro_f1']),
                  { file: '/data/deployment-checks-20261122.json', release: 'deployment-checks-update-20261122',
                    generated: '2026-11-22T06:30:00Z', metrics: ['balanced_accuracy', 'auroc', 'paired_difference_balanced_accuracy'] },
                  { file: '/data/real-world-multimodal-20261201.json', release: 'real-world-multimodal-20261201',
                    generated: '2026-12-01', metrics: ['auroc', 'imu_explained_variance_r2', 'selective_abstention_auroc'] }],
  // 2026-11-29 five new topics
  'model-scaling': { file: '/data/model-scaling-20261129.json', release: 'model-scaling-20261129',
                     generated: '2026-11-29T00:00:00Z', metrics: ['balanced_accuracy', 'paired_difference_balanced_accuracy', 'parameter_count'] },
  'neural-or-artifact': [{ file: '/data/neural-or-artifact-20261129.json', release: 'neural-or-artifact-20261129',
                           generated: '2026-11-29T00:00:00Z', metrics: ['balanced_accuracy', 'paired_difference_balanced_accuracy'] },
                         { file: '/data/identity-shortcut-20261210.json', release: 'identity-shortcut-20261210',
                           generated: '2026-12-10', metrics: ['reidentification_accuracy', 'balanced_accuracy', 'paired_difference_balanced_accuracy'] }],
  'online-adaptation': [{ file: '/data/online-adaptation-20261129.json', release: 'online-adaptation-20261129',
                          generated: '2026-11-29T00:00:00Z', metrics: ['balanced_accuracy', 'paired_difference_balanced_accuracy'] },
                        { file: '/data/protocol-audit-20261201.json', release: 'protocol-audit-20261201',
                          generated: '2026-12-01', metrics: ['balanced_accuracy', 'paired_difference_balanced_accuracy'] },
                        { file: '/data/online-adaptation-20261210.json', release: 'online-adaptation-20261210',
                          generated: '2026-12-10', metrics: ['balanced_accuracy', 'paired_difference_balanced_accuracy'] },
                        { file: '/data/hmc-sleep-order-20261219.json', release: 'hmc-sleep-order-20261219',
                          generated: '2026-12-19', metrics: ['balanced_accuracy', 'paired_difference_balanced_accuracy'] }],
  'auditory-attention': [{ file: '/data/auditory-attention-20261129.json', release: 'auditory-attention-20261129',
                           generated: '2026-11-29T00:00:00Z', metrics: ['decoding_accuracy', 'pearson_r'] },
                         { file: '/data/clinical-wearable-20261219.json', release: 'clinical-wearable-20261219',
                           generated: '2026-12-19', metrics: ['balanced_accuracy', 'paired_difference_balanced_accuracy'] }],
  'eeg-ecg-fusion': [{ file: '/data/eeg-ecg-fusion-20261210.json', release: 'eeg-ecg-fusion-20261210',
                       generated: '2026-12-10', metrics: ['balanced_accuracy', 'paired_difference_balanced_accuracy', 'inter_block_gap_seconds'] },
                     { file: '/data/clinical-wearable-20261219.json', release: 'clinical-wearable-20261219',
                       generated: '2026-12-19', metrics: ['balanced_accuracy', 'auroc'] }],
  // 2026-12-19 Plan C four new flagship topics
  'identity-and-privacy': { file: '/data/causal-deid-20261219.json', release: 'causal-deid-20261219',
                            generated: '2026-12-19', metrics: ['reidentification_accuracy', 'balanced_accuracy', 'paired_difference_balanced_accuracy'] },
  'cross-dataset-transfer': { file: '/data/cross-dataset-transfer-20261219.json', release: 'cross-dataset-transfer-20261219',
                              generated: '2026-12-19', metrics: ['balanced_accuracy', 'auroc', 'paired_difference_balanced_accuracy'] },
  'electrode-failure': { file: '/data/electrode-failure-20261219.json', release: 'electrode-failure-20261219',
                         generated: '2026-12-19', metrics: ['balanced_accuracy', 'paired_difference_balanced_accuracy'] },
  'readout-and-finetuning': { file: '/data/readout-finetune-20261219.json', release: 'readout-finetune-20261219',
                              generated: '2026-12-19', metrics: ['balanced_accuracy', 'paired_difference_balanced_accuracy', 'trainable_parameters'] },
  'who-does-not-respond': [{ file: '/data/who-does-not-respond-20261129.json', release: 'who-does-not-respond-20261129',
                             generated: '2026-11-29T00:00:00Z', metrics: ['non_responder_share', 'balanced_accuracy', 'paired_rescue_count'] },
                           { file: '/data/pediatric-ssvep-20261210.json', release: 'pediatric-ssvep-20261210',
                             generated: '2026-12-10', metrics: ['paired_accuracy', 'cca_correlation', 'comfort_score', 'valid_bci_command_share'] }],
  // The idle protocol of the core snapshot, the non-control batches, and since
  // 2026-10-04 route 1 of the roadmap, reliable decisions (its own export). The
  // roadmap section itself prints no figure and contributes nothing here.
  'when-not-to-act': [{ file: '/data/experiments.json', release: data.releaseId,
                        generated: data.generatedAt,
                        metrics: ['command_detection_within_3s', 'idle_false_activation'] },
                      contextExport(['control_window_acceptance', 'non_control_false_acceptance']),
                      extensionExport(['detection_balanced_accuracy', 'control_window_acceptance',
                                       'correct_and_accepted_rate', 'non_control_false_acceptance']),
                      { file: '/data/reliable-decisions-update.json', release: reliable.release_id,
                        generated: reliable.generated_at,
                        metrics: ['selective_coverage', 'selective_error', 'aurc', 'negative_log_likelihood',
                                  'expected_calibration_error', 'brier_score'] }],
  'model-adaptation': [{ file: '/data/adaptation-update.json', release: adaptation.release_id,
                         generated: adaptation.generated_at, metrics: ['balanced_accuracy', 'macro_f1'] },
                       { file: '/data/experiments.json', release: data.releaseId, generated: data.generatedAt,
                         metrics: ['balanced_accuracy'] },
                       { file: '/data/evidence-update.json', release: evidence.release_id, generated: evidence.generated_at,
                         metrics: [] }],
  // Since 2026-10-20 also IESSEEG's section (D13), after the Parkinson's comparison, whose release stays first: the
  // page's question, short answer and card are the 2026-09-23 release's.
  'clinical-groups': [{ file: '/data/clinical-update.json', release: clinical.release_id,
                        generated: clinical.generated_at,
                        metrics: ['balanced_accuracy', 'macro_f1', 'auroc'] },
                      iesseegExport, aseegExport,
                      { file: '/data/clinical-wearable-20261219.json', release: 'clinical-wearable-20261219',
                        generated: '2026-12-19', metrics: ['balanced_accuracy', 'auroc', 'false_alarm_windows_per_hour'] }],
};

/**
 * The reviewed exports a topic's figures come from, as served paths. The topic
 * Dataset's `distribution` and the page's "cite this page" block both read this,
 * so the release a reader is asked to cite is the one whose file the markup names.
 */
export function topicFiles(id: string): string[] {
  const topic = deployment.topics.find(t => t.id === id);
  const later = [LATER_EXPORTS[id] ?? []].flat();
  return [...new Set([...(topic ? ['/data/deployment-topics.json'] : []), ...later.map(l => l.file)])];
}

/**
 * What a topic measured, where it is not EEG alone (2026-10-12): beyond-scalp-eeg reads fNIRS and intracortical
 * spiking, never scalp EEG. Every other topic is EEG.
 */
const TOPIC_TECHNIQUE: Record<string, string[]> = {
  'beyond-scalp-eeg': ['Functional near-infrared spectroscopy', 'Intracortical microelectrode array recording', 'Stereoelectroencephalography', 'Electrocardiography'],
};
/** Every technique a released figure was measured with: the home Dataset's distribution carries them all. */
const HOME_TECHNIQUE = ['Electroencephalography', ...new Set(Object.values(TOPIC_TECHNIQUE).flat())];

export function topicDataset(id: string, name: string, description: string, path: string) {
  const topic = deployment.topics.find(t => t.id === id);
  const tracks = new Set(topic?.tracks ?? []);
  const rows = deployment.rows.filter(r => tracks.has(r.track));
  const later = [LATER_EXPORTS[id] ?? []].flat();
  const files = topicFiles(id).map(f => download(f, formatOf(f)));
  const dates = [...(topic ? [deployment.generated_at] : []), ...later.map(l => l.generated)];
  return {
    '@context': 'https://schema.org',
    '@type': 'Dataset',
    name: `${site.name}: ${name}`,
    description,
    url: abs(path),
    license: LICENSE,
    creator,
    isAccessibleForFree: true,
    version: topic ? deployment.release_id : later[0].release,
    dateModified: dates.sort().at(-1)!.slice(0, 10),
    ...(id === 'pretraining-exposure' ? {
      correction: {
        '@type': 'CorrectionComment',
        datePublished: '2026-11-30',
        text: 'Corrects SingLEM pretraining-exposure labels in foundation-probes-20261122.json (BETA 8-ch/4-ch not_exposed; TMNRED semantic-target exposed).',
        url: abs('/data/errata-20261130.json'),
      },
    } : {}),
    measurementTechnique: TOPIC_TECHNIQUE[id] ?? 'Electroencephalography',
    keywords: [...(TOPIC_TECHNIQUE[id] ? ['fNIRS', 'intracortical recording'] : ['EEG']), 'brain-computer interface', 'benchmark', id],
    variableMeasured: [...new Set([...rows.map(r => r.metric), ...later.flatMap(l => l.metrics)])],
    isPartOf: { '@type': 'Dataset', name: `${site.name}: aggregate EEG decoding results`, url: abs('/') },
    distribution: files,
  };
}

/**
 * One core-matrix protocol as a Dataset: its results CSV and protocol JSON are
 * the distribution, and it is part of the home page's core-matrix Dataset.
 * Name, description and every field come from the released track.
 */
export function protocolResultAdditions(id: string) {
  return [
    'core-matrix-20261122.json',
    `core-matrix-20261122-${id}.csv`,
    ...(id === 'beta-8ch' ? ['beta-curves-20261122.json'] : []),
  ];
}

export function protocolDataset(t: typeof data.tracks[number], description: string, requestedCitation?: string) {
  const path = `/protocols/${t.id}/`;
  // Every file of the 2026-11-06 release whose figures print on this page (cite-files-1106.ts), by payload placement.
  const added = citeFilesFor(path);
  const laterFiles = protocolResultAdditions(t.id);
  const onPage = (f: string) => added.includes(f);
  const dayOf = (f: string) => {
    const id = f === 'experiments.json' ? undefined : /^core-matrix-/.test(f) ? coreMatrix.release_id
      : f === 'logpower-ridge-update.json' ? logpowerRidge.release_id
      : f === 'foundation-checkpoints-update.json' ? foundationCheckpoints.release_id
      : f === 'signal-jepa-eegsimpleconv-update.json' && sjescPayload ? (sjescPayload.release_id as string) : undefined;
    const m = id?.match(/(\d{4})(\d{2})(\d{2})$/);
    return m ? `${m[1]}-${m[2]}-${m[3]}` : undefined;
  };
  const laterDates = releases.filter(release => release.files.some(file => laterFiles.includes(file))).map(release => release.date);
  const modified = [eegptRelease.date, ...added.map(dayOf).filter((d): d is string => !!d), ...laterDates].sort().at(-1)!;
  const rowNames = matrixTracks.find(x => x.id === t.id)!.rows.map(r => r.name);
  return {
    '@context': 'https://schema.org',
    '@type': 'Dataset',
    name: `${site.name}: ${t.title} on ${t.dataset} — protocol and results`,
    description,
    url: abs(path),
    license: LICENSE,
    creator,
    isAccessibleForFree: true,
    version: data.releaseId,
    // Date of the most recent data in the distribution. The erratum is a separate record.
    dateModified: modified,
    ...(betaSplitErratum.protocols.includes(t.id) ? {
      correction: {
        '@type': 'CorrectionComment',
        datePublished: betaSplitErratum.date,
        text: betaSplitErratum.what.en,
        url: abs(`/data/${betaSplitErratum.download}`),
      },
    } : {}),
    measurementTechnique: 'Electroencephalography',
    keywords: [...new Set(['EEG', 'brain-computer interface', 'benchmark', t.title, t.dataset, ...rowNames,
               ...fmMatrixModels.map(m => m.name), eegptModel.name,
               ...(onPage('logpower-ridge-update.json') ? ['log band-power ridge (5 bands, visible channels)'] : []),
               ...(onPage('signal-jepa-eegsimpleconv-update.json') ? ['Signal-JEPA', 'EEGSimpleConv'] : []),
               ...(onPage('foundation-checkpoints-update.json') ? (foundationCheckpoints.models as { name: string }[]).map(m => m.name) : [])])],
    variableMeasured: [t.yLabel, t.xLabel],
    isBasedOn: t.source,
    // A citation the source asks for that the released credit line lacks (releases.ts).
    citation: requestedCitation ? [t.attribution, requestedCitation] : t.attribution,
    isPartOf: { '@type': 'Dataset', name: `${site.name}: aggregate EEG decoding results`, url: abs('/') },
    distribution: [
      download(`/data/${t.id}-results.csv`, 'text/csv'),
      download(`/data/${t.id}-protocol.json`, 'application/json'),
      // The v9 foundation-model rows the page prints beside the core table (2026-10-04), and EEGPT's (2026-10-13).
      download(`/data/${fmFileOf(t.id)}`, 'text/csv'),
      download(`/data/${EEGPT_JSON}`, 'application/json'),
      // 2026-11-06: the day's files this page prints, the union of every area's, and experiments.json where the page prints
      // its leaves beside the day's contrasts (the C3 ridge values on p300-target and semantic-target).
      ...added.map(f => download(`/data/${f}`, formatOf(f))),
      ...laterFiles.map(f => download(`/data/${f}`, formatOf(f))),
    ],
  };
}

/** The protocols index: a catalogue of the protocol Datasets. */
export function protocolCatalog(name: string, description: string) {
  return {
    '@context': 'https://schema.org',
    '@type': 'DataCatalog',
    name,
    description,
    url: abs('/protocols/'),
    creator,
    dataset: data.tracks.map(t => ({
      '@type': 'Dataset',
      name: `${site.name}: ${t.title} on ${t.dataset} — protocol and results`,
      url: abs(`/protocols/${t.id}/`),
    })),
  };
}

/** A register row as the catalog markup names it: its name, its address, and a description (Google requires one on a Dataset). */
export interface CatalogRow { name: string; url?: string; description?: string }
/**
 * A register page as a schema.org DataCatalog (owner decision D1): /datasets/register/ lists datasets, each a
 * `dataset` entry by name, its host's address and its description; /methods/register/ lists models and papers, which
 * are not datasets, so they are `hasPart` CreativeWorks. Never a Dataset with `isBasedOn`: the rows are other people's records, and the
 * Zenodo metadata writer would turn each into an `isDerivedFrom` of this project's archive. The register's own files
 * reach the home Dataset's `distribution` through releases.ts, like every other download.
 */
export function registerCatalog(ladder: 'dataset' | 'model', name: string, description: string,
                                rows: CatalogRow[] = []) {
  const path = ladder === 'dataset' ? '/datasets/register/' : '/methods/register/';
  const entry = (type: string) => (r: CatalogRow) => ({
    '@type': type, name: r.name, ...(r.url ? { url: r.url } : {}), ...(r.description ? { description: r.description } : {}),
  });
  return {
    '@context': 'https://schema.org',
    '@type': 'DataCatalog',
    name,
    description,
    url: abs(path),
    creator,
    ...(ladder === 'dataset' ? { dataset: rows.map(entry('Dataset')) } : { hasPart: rows.map(entry('CreativeWork')) }),
  };
}

/**
 * The page's question and its short answer, as the page prints them. One
 * question per page; the text is the same string the page renders, with the
 * figure markers removed, so the markup cannot say more than the page does.
 */
export function topicFaq(question: string, answer: string, path: string) {
  return {
    '@type': 'FAQPage',
    url: abs(path),
    mainEntity: [{
      '@type': 'Question',
      name: question,
      acceptedAnswer: { '@type': 'Answer', text: plainAnswer(answer), url: `${abs(path)}#short-answer-heading` },
    }],
  };
}

/**
 * A page's breadcrumb as schema.org BreadcrumbList: the crumbs the page prints,
 * in order, each with its English canonical address (the markup lives on the
 * English canonical only, as every other node here does). The last crumb is the
 * page itself.
 */
export function breadcrumbList(crumbs: { name: string; path: string }[]) {
  return {
    '@context': 'https://schema.org',
    '@type': 'BreadcrumbList',
    itemListElement: crumbs.map((c, i) => ({ '@type': 'ListItem', position: i + 1, name: c.name, item: abs(c.path) })),
  };
}

export function websiteEntity() {
  return {
    '@context': 'https://schema.org',
    '@type': 'WebSite',
    name: site.name,
    url: site.origin,
    description: site.description,
    inLanguage: 'en',
    sameAs: [site.repository, site.mirror],
    creator,
  };
}
