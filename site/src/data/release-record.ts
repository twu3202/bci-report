/**
 * What the release log (/releases/), its archive (/releases/archive/) and the feed print about each release, computed
 * at build time (owner decision D17, 2026-10-28; moved here from releases.astro unchanged).
 *
 * Hashes are computed from the bytes the site serves, so no page can state a hash for a file it does not ship;
 * check-workbench.mjs recomputes each one from dist/data and compares. Each release's id and review manifest are read
 * from its payload, and every release in releases.ts must name its payload's id. A register release is read from the
 * dated register file it ships, so each later register version needs no change here.
 */
import { createHash } from 'node:crypto';
import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import data from './mvp.json';
import deployment from './deployment-topics.json';
import evidence from './evidence-update.json';
import clinical from './clinical-update.json';
import context from './context-update.json';
import adaptation from './adaptation-update.json';
import extension from './extension-update.json';
import large from './large-source-update.json';
import reliable from './reliable-decisions-update.json';
import foundation from './foundation-models-update.json';
import shared from './shared-representation-update.json';
import later from './later-sessions-update.json';
import language from './questions-in-language-update.json';
import beyond from './beyond-scalp-update.json';
import pilot from './pilot-studies-update.json';
import eegpt from './eegpt-core-update.json';
import ssvep from './new-ssvep-frequencies-update.json';
import dataQuality from './data-quality-update.json';
import clinicalIesseeg from './clinical-iesseeg-update.json';
import neurolmEegmat from './neurolm-eegmat-update.json';
import ssvepCards from './ssvep-followups-update.json';
import neurorvq from './neurorvq-update.json';
import eegmatTen from './eegmat-ten-second-update.json';
import datasetChecks from './dataset-checks-update.json';
import coreMatrix from './core-matrix-20261106.json';
import logpowerRidge from './logpower-ridge-update.json';
import foundationCheckpoints from './foundation-checkpoints-update.json';
import electrodeShift from './electrode-shift-update.json';
import eldbetaCohort from './eldbeta-cohort-update.json';
import clinicalAseeg from './clinical-aseeg-update.json';
import coreMatrix22 from './core-matrix-20261122.json';
import foundationProbes22 from './foundation-probes-20261122.json';
import errata from './errata-20261130.json';
import betaCurves22 from './beta-curves-20261122.json';
import onlineStreaming22 from './online-streaming-20261122.json';
import cvepThielen22 from './cvep-thielen2021-20261122.json';
import deploymentChecks22 from './deployment-checks-20261122.json';
import modelScaling29 from './model-scaling-20261129.json';
import auditoryAttention29 from './auditory-attention-20261129.json';
import neuralOrArtifact29 from './neural-or-artifact-20261129.json';
import onlineAdaptation29 from './online-adaptation-20261129.json';
import whoDoesNotRespond29 from './who-does-not-respond-20261129.json';
import multimodalCorrection from './real-world-multimodal-20261201.json';
import protocolAudit from './protocol-audit-20261201.json';
import cogBciAudit from './cog-bci-audit-20261201.json';
import foundationProbes1210 from './foundation-probes-20261210.json';
import foundationIncrement1210 from './foundation-increment-20261210.json';
import identityShortcut1210 from './identity-shortcut-20261210.json';
import onlineAdaptation1210 from './online-adaptation-20261210.json';
import eegEcgFusion1210 from './eeg-ecg-fusion-20261210.json';
import pediatricSsvep1210 from './pediatric-ssvep-20261210.json';
import sourceIntake from './source-intake-20261212.json';
import externalBenchmarks from './external-benchmarks-20261212.json';
import threeStudies from './pursue-ke-wang-20261212.json';
import causalDeid1219 from './causal-deid-20261219.json';
import foundationProbes1219 from './foundation-probes-20261219.json';
import crossDataset1219 from './cross-dataset-transfer-20261219.json';
import electrodeFailure1219 from './electrode-failure-20261219.json';
import readoutFinetune1219 from './readout-finetune-20261219.json';
import clinicalWearable1219 from './clinical-wearable-20261219.json';
import hmcSleepOrder1219 from './hmc-sleep-order-20261219.json';
import eegDecoderTests1219 from './eeg-decoder-tests-20261219.json';
import errata1219 from './errata-20261219.json';
import { NSP_PAYLOAD, nspReleased, riPayload, sjescPayload } from './release-switches';
import { LATEST_DAYS, highlights, releaseDays, releases, type Change, type Release } from './releases';
import { registerCopy, topicCards, translatedPaths, type Locale } from './i18n';
import { modelRegisterPageBuilt, registerPageBuilt, releaseArchiveBuilt } from './files';
import { entityPaths } from './entities';
import { protocolPaths } from './protocols';

const served = (file: string) => readFileSync(resolve('public/data', file));

/** A served file's size and the SHA-256 of its bytes as served. */
export const fileFacts = (file: string) => {
  const bytes = served(file);
  return { file, bytes: bytes.length, sha: createHash('sha256').update(bytes).digest('hex') };
};

// Each payload's release id and the review manifest it was built from, where the payload records one.
type PayloadRecord = { id: string; manifest?: string };
const payloads: Record<string, PayloadRecord> = {
  protocolAudit: { id: protocolAudit.release_id },
  cogBciAudit: { id: cogBciAudit.release_id, manifest: cogBciAudit.manifest_sha256 },
  errata: { id: errata.release_id },
  mvp: { id: data.releaseId }, deployment: { id: deployment.release_id },
  evidence: { id: evidence.release_id, manifest: evidence.provenance.manifest_sha256 },
  clinical: { id: clinical.release_id, manifest: clinical.provenance.manifest_sha256 },
  context: { id: context.release_id, manifest: context.provenance.manifest_sha256 },
  adaptation: { id: adaptation.release_id, manifest: adaptation.provenance.manifest_sha256 },
  extension: { id: extension.release_id, manifest: extension.provenance.manifest_sha256 },
  largeSource: { id: large.release_id, manifest: large.provenance.manifest_sha256 },
  reliableDecisions: { id: reliable.release_id, manifest: reliable.provenance.manifest_sha256 },
  foundationModels: { id: foundation.release_id, manifest: foundation.provenance.manifest_sha256 },
  sharedRepresentation: { id: shared.release_id, manifest: shared.provenance.manifest_sha256 },
  laterSessions: { id: later.release_id, manifest: later.provenance.manifest_sha256 },
  questionsInLanguage: { id: language.release_id, manifest: language.provenance.manifest_sha256 },
  beyondScalp: { id: beyond.release_id, manifest: beyond.provenance.manifest_sha256 },
  pilotStudies: { id: pilot.release_id, manifest: pilot.provenance.manifest_sha256 },
  eegptCore: { id: eegpt.release_id, manifest: eegpt.provenance.manifest_sha256 },
  newSsvepFrequencies: { id: ssvep.release_id, manifest: ssvep.provenance.manifest_sha256 },
  dataQuality: { id: dataQuality.release_id, manifest: dataQuality.provenance.manifest_sha256 },
  clinicalIesseeg: { id: clinicalIesseeg.release_id, manifest: clinicalIesseeg.provenance.manifest_sha256 },
  neurolmEegmat: { id: neurolmEegmat.release_id, manifest: neurolmEegmat.provenance.manifest_sha256 },
  ssvepFollowups: { id: ssvepCards.release_id, manifest: ssvepCards.provenance.manifest_sha256 },
  neurorvq: { id: neurorvq.release_id, manifest: neurorvq.provenance.manifest_sha256 },
  eegmatTenSecond: { id: eegmatTen.release_id, manifest: eegmatTen.provenance.manifest_sha256 },
  datasetChecks: { id: datasetChecks.release_id, manifest: datasetChecks.provenance.manifest_sha256 },
  // 2026-11-06. Signal-JEPA and EEGSimpleConv are present only while their export is served, and the NSP study only
  // while it is released (release-switches.ts); the others are present by construction.
  coreMatrix: { id: coreMatrix.release_id, manifest: coreMatrix.provenance.manifest_sha256 },
  logpowerRidge: { id: logpowerRidge.release_id, manifest: logpowerRidge.provenance.manifest_sha256 },
  ...(sjescPayload ? { signalJepaEegsimpleconv: { id: sjescPayload.release_id as string, manifest: sjescPayload.provenance.manifest_sha256 as string } } : {}),
  foundationCheckpoints: { id: foundationCheckpoints.release_id, manifest: foundationCheckpoints.provenance.manifest_sha256 },
  randomInitControls: { id: riPayload.release_id, manifest: riPayload.provenance.manifest_sha256 },
  ...(nspReleased ? { nspComponents: { id: NSP_PAYLOAD.release_id, manifest: NSP_PAYLOAD.provenance.manifest_sha256 } } : {}),
  electrodeShift: { id: electrodeShift.release_id, manifest: electrodeShift.provenance.manifest_sha256 },
  eldbetaCohort: { id: eldbetaCohort.release_id, manifest: eldbetaCohort.provenance.manifest_sha256 },
  clinicalAseeg: { id: clinicalAseeg.release_id, manifest: clinicalAseeg.provenance.manifest_sha256 },
  // 2026-11-22 Plan B major content release
  coreMatrix20261122: { id: coreMatrix22.release_id },
  foundationProbes20261122: { id: foundationProbes22.release_id },
  betaCurves20261122: { id: betaCurves22.release_id },
  onlineStreaming20261122: { id: onlineStreaming22.release_id },
  cvepThielen2021: { id: cvepThielen22.release_id },
  deploymentChecks20261122: { id: deploymentChecks22.release_id },
  // 2026-11-29 pure-CPU flagship + GEO release
  modelScaling20261129: { id: modelScaling29.release_id },
  auditoryAttention20261129: { id: auditoryAttention29.release_id },
  neuralOrArtifact20261129: { id: neuralOrArtifact29.release_id },
  onlineAdaptation20261129: { id: onlineAdaptation29.release_id },
  whoDoesNotRespond20261129: { id: whoDoesNotRespond29.release_id },
  realWorldMultimodal20261129: { id: multimodalCorrection.correction.supersedes.release_id },
  realWorldMultimodal20261201: { id: multimodalCorrection.release_id },
  // 2026-12-10 Wave 2 flagship research release
  foundationProbes20261210: { id: foundationProbes1210.release_id },
  foundationIncrement20261210: { id: foundationIncrement1210.release_id },
  identityShortcut20261210: { id: identityShortcut1210.release_id },
  onlineAdaptation20261210: { id: onlineAdaptation1210.release_id },
  eegEcgFusion20261210: { id: eegEcgFusion1210.release_id },
  pediatricSsvep20261210: { id: pediatricSsvep1210.release_id },
  sourceIntake20261212: { id: sourceIntake.release_id },
  externalBenchmarks20261212: { id: externalBenchmarks.release_id },
  pursueKeWang20261212: { id: threeStudies.release_id, manifest: threeStudies.manifest_sha256 },
  // 2026-12-19 Plan C / Wave 3 release
  causalDeid20261219: { id: causalDeid1219.release_id },
  foundationProbes20261219: { id: foundationProbes1219.release_id },
  crossDatasetTransfer20261219: { id: crossDataset1219.release_id },
  electrodeFailure20261219: { id: electrodeFailure1219.release_id },
  readoutFinetune20261219: { id: readoutFinetune1219.release_id },
  clinicalWearable20261219: { id: clinicalWearable1219.release_id },
  hmcSleepOrder20261219: { id: hmcSleepOrder1219.release_id },
  eegDecoderTests20261219: { id: eegDecoderTests1219.release_id },
  errata20261219: { id: errata1219.release_id },
};
// The open register's releases: each ships one dated register file, read as served.
const REGISTER_FILE = /^open-register-\d{8}\.json$/;
const recordOf = (r: Release): PayloadRecord => {
  if (payloads[r.payload]) return payloads[r.payload];
  const file = r.files.find(f => REGISTER_FILE.test(f));
  if (!file) throw new Error(`release-record.ts: ${r.id} names the payload ${r.payload}, which no file here records`);
  const register = JSON.parse(served(file).toString('utf8'));
  return { id: register.release_id, manifest: register.provenance?.manifest_sha256 };
};
/** The release id its payload records. */
export const idOf = (r: Release) => recordOf(r).id;
/** The review manifest its payload was built from, where the payload records one. */
export const manifestOf = (r: Release) => recordOf(r).manifest;
for (const r of releases)
  if (idOf(r) !== r.id) throw new Error(`releases.ts: ${r.id} does not match its payload (${idOf(r)})`);

/** A release date as each language writes it. */
export const date = (iso: string, locale: Locale) => {
  const [y, m, d] = iso.split('-').map(Number);
  return locale === 'zh' ? `${y} 年 ${m} 月 ${d} 日`
    : `${d} ${['January','February','March','April','May','June','July','August','September','October','November','December'][m - 1]} ${y}`;
};
export const kib = (n: number) => n < 1024 ? `${n} B` : `${(n / 1024).toFixed(1)} KiB`;

const hubTitle: Record<string, { en: string; zh: string }> = {
  '/protocols/': { en: 'Protocols', zh: '协议' }, '/methods/': { en: 'Methods', zh: '方法' }, '/datasets/': { en: 'Datasets', zh: '数据集' },
  '/methods/protocol-audit/': { en: 'Offline EEG protocol audit', zh: '离线 EEG 协议审计' },
  '/methods/pursue-ke-wang/': { en: 'PURSUE, Ke and Wang EEG studies', zh: 'PURSUE、Ke 与 Wang 三项 EEG 评测' },
  '/methods/eeg-decoder-tests/': { en: 'Five EEG decoder tests', zh: '五项 EEG 解码器检验' },
  '/methods/protocol-audit/#external-benchmarks': { en: 'External benchmark results', zh: '外部数据集评测结果' },
  '/explore/': { en: 'Explore', zh: '探索' }, '/protocols/beta-8ch/': { en: 'BETA 8-channel SSVEP', zh: 'BETA 8 通道 SSVEP' },
  '/releases/': { en: 'Releases', zh: '发布记录' }, '/start/': { en: 'Start here', zh: '从这里开始' },
};
/** The title of a page a release names: a question, a hub, a register page, or the home page. */
export const pageTitle = (p: string, locale: Locale) => {
  const slug = p.match(/^\/topics\/([^/]+)\//)?.[1];
  if (slug) return topicCards[locale][slug].title;
  // A release can name a hub (the foundation-model rows sit on every protocol page and have method pages).
  if (hubTitle[p]) return hubTitle[p][locale];
  // The open register's two pages: a static segment beside the dataset and method pages.
  if (p === '/datasets/register/') return registerCopy[locale].datasets.title;
  if (p === '/methods/register/') return registerCopy[locale].methods.title;
  if (p !== '/') throw new Error(`release-record.ts: no title for the page ${p}`);
  return locale === 'zh' ? '核心矩阵（首页）' : 'Core matrix (home page)';
};

/** Every release with what the archive prints for it: its files' sizes and hashes, and its review manifest. */
export const records = () => releases.map(r => ({ ...r, facts: r.files.map(fileFacts), manifest: manifestOf(r) }));

// Pages a highlight may link: every page the site builds, the register pages and the archive only while built.
const unbuilt = new Set([...(registerPageBuilt ? [] : ['/datasets/register/']), ...(modelRegisterPageBuilt ? [] : ['/methods/register/']),
                         ...(releaseArchiveBuilt ? [] : ['/releases/archive/'])]);
const built = new Set<string>([...translatedPaths, ...entityPaths, ...protocolPaths].filter(p => !unbuilt.has(p)));

/** A change as text and links, in reading order: each bracketed span becomes its link. */
export const changeParts = (c: Change, locale: Locale) => {
  const parts: { text: string; href?: string }[] = [];
  let i = 0;
  for (const piece of c.text[locale].split(/(\[[^[\]]+\])/)) {
    if (!piece) continue;
    if (piece.startsWith('[')) parts.push({ text: piece.slice(1, -1), href: c.links[i++] });
    else parts.push({ text: piece });
  }
  return parts;
};

/** The newest release days in full, each with its ids, its files and its changes. */
export const latestDays = () => releaseDays().slice(0, LATEST_DAYS).map(d => ({ ...d, changes: highlights[d.date] }));
/** Every release on an earlier day, newest first. */
export const earlierReleases = () => releaseDays().slice(LATEST_DAYS).flatMap(d => d.releases);

for (const { date: day, changes } of latestDays())
  for (const c of changes) for (const link of c.links)
    if (!built.has(link.split('#')[0]))
      throw new Error(`release-record.ts: the ${day} highlight links ${link}, which the site does not build`);
