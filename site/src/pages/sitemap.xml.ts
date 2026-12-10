import type { APIRoute } from 'astro';
import data from '../data/mvp.json';
import deployment from '../data/deployment-topics.json';
import evidence from '../data/evidence-update.json';
import clinical from '../data/clinical-update.json';
import { site } from '../data/site';
import { latestRelease, siteUpdates } from '../data/releases';
import { alternates, locales, localizePath, translatedPaths } from '../data/i18n';
import { entityPaths } from '../data/entities';
import { protocolPagesDate, protocolPaths } from '../data/protocols';
import { modelRegisterPageBuilt, registerPageBuilt, releaseArchiveBuilt } from '../data/files';

/**
 * `lastmod` only, taken from the release each page actually renders.
 *
 * Google states it ignores `changefreq` and `priority` outright, and uses
 * `lastmod` when a site reports it honestly. The dates come from the release
 * payloads rather than the build clock, so a rebuild that changes nothing does
 * not tell crawlers the content moved — the fastest way to have `lastmod`
 * ignored is to let it drift.
 *
 * Translated pages list every language version, each carrying the full set of
 * `xhtml:link` alternates including itself. That is the sitemap form of
 * hreflang, and Google requires it to be reciprocal: a Chinese page that points
 * at English is ignored unless English points back.
 */
const RELEASE = data.generatedAt.slice(0, 10);
const TOPICS = deployment.generated_at.slice(0, 10);
const EVIDENCE = evidence.generated_at.slice(0, 10);
const CLINICAL = clinical.generated_at.slice(0, 10);
// Pages whose content the 2026-09-22 batch changed: the new topic, the two
// topics that gained a section, the homepage (fifth card) and /data-use/
// (new sources, and the EESM19 amendment). Everything else keeps its date.
const EVIDENCE_PAGES = new Set(['/topics/fewer-electrodes/', '/topics/on-the-move/',
                                '/topics/calibration-budget/']);
const CLINICAL_PAGES = new Set(['/', '/topics/clinical-groups/', '/data-use/']);
// The newest site update that changed the page, if any (releases.ts keeps the history).
// An update marked `entityPages` changed every dataset and method page (2026-10-02:
// each gained a cite block), so it dates all of them without listing each one; one
// marked `datasetPages` changed every dataset page (2026-10-20: each gained its line
// to the open register).
const ENTITY = /^\/(?:datasets|methods)\//;
const DATASET = /^\/datasets\//;
const updatedOn = (path: string) => siteUpdates.find(u =>
  (u.paths as readonly string[]).includes(path) || ('entityPages' in u && u.entityPages && ENTITY.test(path))
  || ('datasetPages' in u && u.datasetPages && DATASET.test(path)))?.date;
// The register pages are built only while the register file is served and their routes exist (files.ts); the
// sitemap lists a register page only when it is built. The release archive (2026-10-28, translatedPaths) likewise,
// once its route exists.
const unbuilt = new Set([...(registerPageBuilt ? [] : ['/datasets/register/']), ...(modelRegisterPageBuilt ? [] : ['/methods/register/']),
                         ...(releaseArchiveBuilt ? [] : ['/releases/archive/'])]);
// Dataset and method pages that no update names keep the date they were first published.
const ENTITY_FIRST_PUBLISHED = siteUpdates[siteUpdates.length - 1].date;
const lastmodOf = (path: string) =>
  // The archive renders every release record, including standalone errata.
  path === '/releases/archive/' ? latestRelease.date
  : updatedOn(path) ?? (path.startsWith('/protocols/') ? protocolPagesDate
  : ENTITY.test(path) ? ENTITY_FIRST_PUBLISHED
  : CLINICAL_PAGES.has(path) ? CLINICAL
  : EVIDENCE_PAGES.has(path) ? EVIDENCE
  : path.startsWith('/topics/') ? TOPICS : RELEASE);

export const GET: APIRoute = ({ site: origin }) => {
  const base = String(origin ?? new URL(site.origin));
  const abs = (p: string) => new URL(p, base).href;
  const entries: string[] = [];
  // Dataset, method and API pages: generated from the payloads, first published
  // in the 2026-09-27 site update; each carries the newest update that changed it.
  // Protocol pages (src/data/protocols.ts): one per core-matrix protocol, plus
  // their index, first published in the 2026-10-02 site update (protocolPagesDate).
  // Each path once: the register pages (2026-10-20) are listed in translatedPaths, and a path both lists carry
  // would otherwise appear twice.
  for (const path of new Set([...translatedPaths, ...entityPaths, ...protocolPaths])) {
    if (unbuilt.has(path)) continue;
    const links = alternates(path, base)
      .map((l) => `<xhtml:link rel="alternate" hreflang="${l.hreflang}" href="${l.href}"/>`).join('');
    for (const code of locales)
      entries.push(`  <url><loc>${abs(localizePath(path, code))}</loc><lastmod>${lastmodOf(path)}</lastmod>${links}</url>`);
  }
  // English-only: no alternates to declare.
  entries.push(`  <url><loc>${abs('/data-use/')}</loc><lastmod>${lastmodOf('/data-use/')}</lastmod></url>`);
  return new Response(
    `<?xml version="1.0" encoding="UTF-8"?>\n` +
    `<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">\n` +
    `${entries.join('\n')}\n</urlset>\n`,
    { headers: { 'Content-Type': 'application/xml; charset=utf-8' } },
  );
};
