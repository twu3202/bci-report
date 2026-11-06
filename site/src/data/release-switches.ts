/**
 * What the 2026-11-06 release serves, as data: which of the late or optional payloads are present, and the anchors
 * and paths the areas share. Every page, count, cite block and check that depends on one of them reads it here, so a
 * payload that is held or removed changes one switch, not seven files.
 *
 * JSON imports only, and `import.meta.glob` for the one payload that may be absent (Signal-JEPA and EEGSimpleConv).
 * It imports no page, component or area module, so any of them can import it.
 *
 * Present by construction, with no switch: the core matrix's E1, E2 and E5 rows (core-matrix.ts asserts them), the
 * random-initialization controls (E3), and Quark-G with its ladder step. A build that lacks one of them throws; it
 * does not branch.
 */
import nsp from './nsp-components-update.json';
import fc from './foundation-checkpoints-update.json';
import ri from './random-init-controls-update.json';
import core from './core-matrix-20261106.json';
import mvp from './mvp.json';

// --- Neural State Prediction (owner decisions D36, D63) -----------------------------------------------------------
export const NSP_JSON = 'nsp-components-update.json';
export const NSP_ANCHOR = 'nsp-components';
export const NSP_BLOCKS = { c: 'nsp-components-c', supplement: 'nsp-components-supplement', a: 'nsp-components-a' } as const;
export const NSP_PANEL_NAME = { en: 'the panel on the components of Neural State Prediction', zh: 'Neural State Prediction 组件一栏' } as const;
export { nsp as NSP_PAYLOAD };

/**
 * The NSP component study is released (its three blocks) or held (a stub with none), as the export says; the export copies
 * the manifest's `publication`. Anything else is an inconsistent stub and stops the build.
 */
export const nspReleased: boolean = (() => {
  const x = nsp as Record<string, unknown>;
  const on = x.publication === 'released';
  if (!['released', 'held'].includes(String(x.publication)) || on !== ('c' in x && 'supplement' in x && 'a' in x) || 'holds' in x)
    throw new Error('release-switches.ts: the NSP study is released (its three blocks) or held (a stub, no hold), as the export says');
  return on;
})();

/**
 * Stage A's log band-power ridge on all channels, on the two tasks the log-band-power-ridge section reproduces, as proportions;
 * null while the study is held.
 */
export const nspStageAComparator: { 'arithmetic-rest': number; 'mi-rest': number } | null = (() => {
  if (!nspReleased) return null;
  const cells = (nsp as unknown as { a: { cells: { task: string; model: string; condition: string; balanced_accuracy_pct: number }[] } }).a.cells;
  const pick = (task: string) => {
    const c = cells.filter(x => x.task === task && x.model === 'bandpower' && x.condition === 'clean');
    if (c.length !== 1) throw new Error(`release-switches.ts: NSP stage A has ${c.length} clean band-power cells for ${task}`);
    return c[0].balanced_accuracy_pct / 100;
  };
  return { 'arithmetic-rest': pick('eegmat'), 'mi-rest': pick('mi') };
})();

// --- Signal-JEPA and EEGSimpleConv: present only while its export is served ---------------------------------------------
const sjescFound = import.meta.glob('./signal-jepa-eegsimpleconv-update.json', { eager: true, import: 'default' });
export const sjescPayload = (sjescFound['./signal-jepa-eegsimpleconv-update.json'] ?? null) as Record<string, any> | null;
/** True while the export is served: it waits on its independent review (R3), so a page or count that names it branches here. */
export const sjescReleased = sjescPayload !== null;

// --- Foundation checkpoints (E4), REVE Small, Quark-G --------------------------------------------------------------
type FcPayload = { models: { id: string }[]; quark_giant?: { cells?: unknown[]; per_protocol?: unknown[]; step?: unknown } };
const FC = fc as unknown as FcPayload;
/** REVE Small is in the payload only with a re-extraction receipt that matched (M26). */
export const fcReveSmall: boolean = FC.models.some(m => m.id === 'reve-small');
/** Quark-G: eight cells, seven C4 rows and the ladder step, or the build throws. */
export const fcGiant = (() => {
  const q = FC.quark_giant;
  if (!q || q.cells?.length !== 8 || q.per_protocol?.length !== 7 || !q.step)
    throw new Error('release-switches.ts: quark_giant must carry 8 cells, 7 C4 rows and a step');
  return q;
})();

// --- Random-initialization controls (E3): landed, so the payload is imported statically ------------------------------
export const riPayload = ri;

// --- Core matrix ----------------------------------------------------------------------------------------------------
const coreTracks = (core as unknown as { tracks: { id: string; csv: string; rows: unknown[] }[] }).tracks;
/** The payload and the per-protocol CSVs of the tracks that have rows in it. */
export const coreMatrixFiles = ['core-matrix-20261106.json', ...coreTracks.filter(t => t.rows.length).map(t => t.csv)];

// The dataset page of each core dataset, by the name mvp.json gives it (entities.ts MVP_SLUG holds the same map).
const DATASET_PAGE: Record<string, string> = {
  ds003810: 'ds003810', EEGMAT: 'eegmat', 'EESM19 scalp subset': 'eesm19', BETA: 'beta',
  'TMNRED / ds005383': 'tmnred', ds006593: 'ds006593', ds005342: 'ds005342',
};
const trackDatasets = new Map(mvp.tracks.map(t => [t.id, t.dataset]));
const corePages = coreTracks.filter(t => t.rows.length).map(t => t.id);
/** The pages whose text or figures this release changes through the core matrix (core §8). */
export const coreMatrixPaths: string[] = [
  '/', '/protocols/',
  ...corePages.map(id => `/protocols/${id}/`),
  ...[...new Set(corePages.map(id => {
    const slug = DATASET_PAGE[trackDatasets.get(id) ?? ''];
    if (!slug) throw new Error(`release-switches.ts: no dataset page for ${id}`);
    return `/datasets/${slug}/`;
  }))],
  '/methods/', '/methods/fbcca/', '/methods/csp-lda/', '/methods/riemannian/', '/methods/xdawn/',
  '/methods/shallowfbcspnet/', '/methods/deep4net/',
];

// --- Log band-power ridge ---------------------------------------------------------------------------------------------
export const LOGPOWER_ANCHOR = 'logpower-ridge';
export const LOGPOWER_METHODS_ANCHOR = 'log-band-power-ridge';
