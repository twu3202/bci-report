/**
 * The files of this release whose figures print on a page, for its "Cite this page" block and its data-fig file
 * union: citeFilesFor('/protocols/mi-rest/'). A path is locale-free. The list is computed from each payload's placement
 * and from the switches in release-switches.ts, never typed per page, so a payload that is held or removed leaves
 * every list at once.
 *
 * foundation-models-update.json is on no list here: arithmetic-rest keeps its released citation of it, because the E8
 * panel prints no comparator figure (M41).
 */
import core from './core-matrix-20261106.json';
import logpower from './logpower-ridge-update.json';
import fc from './foundation-checkpoints-update.json';
import { coreMatrixFiles, fcReveSmall, sjescPayload, sjescReleased } from './release-switches';

const CORE_JSON = 'core-matrix-20261106.json';
const LOGPOWER_JSON = 'logpower-ridge-update.json';
const FC_JSON = 'foundation-checkpoints-update.json';
const SJESC_JSON = 'signal-jepa-eegsimpleconv-update.json';

const pagesOf = (p: unknown) => (p as { placement: { pages: string[] } }).placement.pages;
const corePages = new Set(pagesOf(core));
const logpowerPages = new Set(pagesOf(logpower));
const fcP = fc as unknown as { placement: { protocol_pages: string[]; methods: { page: string }[] } };
const fcProtocolPages = new Set(fcP.placement.protocol_pages);
const fcMethodPages = new Set(fcP.placement.methods.map(m => m.page).filter(p => p !== '/methods/reve/' || fcReveSmall));
const sjescPages = new Set(sjescReleased ? pagesOf(sjescPayload) : []);

/** The C3 ridge values beside P3 and P4 are leaves of experiments.json. */
const WITH_RELEASED_RIDGE = new Set(['/protocols/p300-target/', '/protocols/semantic-target/']);

export function citeFilesFor(pagePath: string): string[] {
  const out: string[] = [];
  if (corePages.has(pagePath)) {
    const id = pagePath.match(/^\/protocols\/([^/]+)\/$/)?.[1];
    if (id) out.push(CORE_JSON, ...coreMatrixFiles.filter(f => f === `core-matrix-20261106-${id}.csv`));
    else if (/^\/methods\/[^/]+\/$/.test(pagePath)) out.push(CORE_JSON);
    if (WITH_RELEASED_RIDGE.has(pagePath)) out.push('experiments.json');
  }
  if (logpowerPages.has(pagePath)) out.push(LOGPOWER_JSON);
  if (fcProtocolPages.has(pagePath) || fcMethodPages.has(pagePath)) out.push(FC_JSON);
  if (sjescPages.has(pagePath)) out.push(SJESC_JSON);
  return out;
}
