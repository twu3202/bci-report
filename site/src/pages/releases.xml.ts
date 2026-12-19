import type { APIRoute } from 'astro';
import { site } from '../data/site';
import { releases } from '../data/releases';
import { fileFacts, pageTitle } from '../data/release-record';

/**
 * /releases.xml — an Atom feed of the release log, one entry per reviewed
 * release, newest first, generated from src/data/releases.ts like /releases/
 * itself. It lets a researcher or an aggregator subscribe to the change log
 * instead of re-reading the page.
 *
 * English only, like the downloads it describes. Each entry links to its record
 * in the release archive (/releases/archive/, owner decision D17, 2026-10-28; its
 * <id> keeps the /releases/#<id> it has always had, which still lands on the
 * release's line on /releases/), to the pages it added, and to every file it
 * ships with that file's size and the SHA-256 of the served bytes — computed at
 * build time from public/data, as the archive does (release-record.ts), so the
 * feed cannot list a hash for a file the site does not serve. A withdrawn entry
 * keeps its publication date and takes the correction release's update date.
 */
const esc = (s: string) => s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
const stamp = (date: string) => `${date}T00:00:00Z`;
const typeOf = (file: string) => (file.endsWith('.csv') ? 'text/csv' : 'application/json');
// Pages are titled as the release log titles them.
const pageName = (p: string) => pageTitle(p, 'en');

export const GET: APIRoute = ({ site: origin }) => {
  const base = String(origin ?? new URL(site.origin));
  const abs = (p: string) => new URL(p, base).href;
  const entries = releases.map(r => {
    const files = r.files.map(fileFacts);
    const updated = r.withdrawn ? releases.find(next => next.id === r.withdrawn?.successor)?.date : r.clarification?.date ?? r.date;
    if (!updated || updated < r.date) throw new Error('Invalid successor date for ' + r.id);
    const content =
      `<p>${esc(r.summary.en)}</p>` +
      r.notes.map(n => `<p>${esc(n.en)}</p>`).join('') +
      (r.clarification ? `<p><a href="${abs(r.clarification.href ?? '/releases/#corrections')}">Correction · ${r.clarification.date}</a>. ${esc(r.clarification.what.en)}</p>` : '') +
      (r.withdrawn ? `<p>${esc(r.withdrawn.file)} was withdrawn from the site. <a href="${abs(`/releases/archive/#${r.withdrawn.successor}`)}">Corrected release</a>.</p>` : '') +
      `<p>Pages: ${r.pages.map(p => `<a href="${abs(p)}">${esc(pageName(p))}</a>`).join(' · ')}</p>` +
      `<ul>${files.map(f => `<li><a href="${abs(`/data/${f.file}`)}">${f.file}</a> — ${f.bytes} bytes, SHA-256 of the file as served <code>${f.sha}</code></li>`).join('')}</ul>`;
    return [
      '  <entry>',
      `    <title>${esc(`${r.id} (${r.date})`)}</title>`,
      `    <id>${abs(`/releases/#${r.id}`)}</id>`,
      `    <link rel="alternate" type="text/html" href="${abs(`/releases/archive/#${r.id}`)}"/>`,
      ...r.pages.map(p => `    <link rel="related" type="text/html" href="${abs(p)}"/>`),
      ...files.map(f => `    <link rel="enclosure" type="${typeOf(f.file)}" length="${f.bytes}" href="${abs(`/data/${f.file}`)}"/>`),
      `    <published>${stamp(r.date)}</published>`,
      `    <updated>${stamp(updated)}</updated>`,
      `    <summary>${esc(r.clarification ? r.clarification.what.en : r.summary.en)}</summary>`,
      `    <content type="html">${esc(content)}</content>`,
      '  </entry>',
    ].join('\n');
  });
  const xml = [
    '<?xml version="1.0" encoding="utf-8"?>',
    '<feed xmlns="http://www.w3.org/2005/Atom" xml:lang="en">',
    `  <title>${esc(site.name)} releases</title>`,
    `  <subtitle>Every reviewed ${esc(site.name)} release: what it added, what it held back, and the SHA-256 of every file it ships, as served.</subtitle>`,
    `  <id>${abs('/releases/')}</id>`,
    `  <link rel="self" type="application/atom+xml" href="${abs('/releases.xml')}"/>`,
    `  <link rel="alternate" type="text/html" hreflang="en" href="${abs('/releases/')}"/>`,
    `  <link rel="alternate" type="text/html" hreflang="zh-Hans" href="${abs('/zh/releases/')}"/>`,
    `  <updated>${stamp(releases[0].date)}</updated>`,
    `  <author><name>${esc(site.name)}</name><uri>${abs('/')}</uri></author>`,
    `  <icon>${abs('/favicon.svg')}</icon>`,
    `  <logo>${abs('/logo.png')}</logo>`,
    '  <rights>Aggregate results CC BY 4.0; the underlying recordings keep their own terms.</rights>',
    ...entries,
    '</feed>',
    '',
  ].join('\n');
  return new Response(xml, { headers: { 'Content-Type': 'application/atom+xml; charset=utf-8' } });
};
