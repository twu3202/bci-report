// The NSP token guard on a built site (owner decisions D36 and D63; Release Layout Plan M34, M43). Twin of
// pipeline/publication/nsp_guard.py: the same SHA-256 digests of lower-case tokens, the same token rule, the same
// two NSP-scope patterns. Run against a built site:
//
//   node scripts/checks/nsp-guard.mjs <build directory>      (or import { checkNspGuard } and pass the directory)
//
// What it holds:
//  (a) SITEWIDE digests absent from every built file (the NSP paper's forum id on its review site, the author-withheld
//      code mirror's host, the copyright handle in the reference code's LICENSE);
//  (b) NSP_SCOPE digests, CHECKPOINT_CLAIM and the NSP plain-word list absent from exactly the M34 surfaces, each
//      string on its own: section#nsp-components of /topics/pilot-studies/ (EN and ZH) and its stretch of the
//      Markdown copies; every [data-nsp-pointer] element; every [data-lp-caveat="reproduction"] line;
//      section#sources-nsp-components of /data-use/ and its Markdown stretch; the entry text of the two NSP release
//      ids (on /releases/archive/ the p.release-summary and each Notes paragraph after its label, never the labels the
//      archive prints in every entry; on /releases/ the li#<id> line; in releases.xml the title, summary and the
//      summary and notes paragraphs of the content); the r-model-nsp row of /methods/register/ (HTML and Markdown,
//      EN and ZH); data/nsp-components-update.json; the r-model-nsp object of the newest register file; the llms*.txt
//      paragraphs that name NSP. Never a whole page, a whole llms file or a whole register file;
//  (c) the released EEGPT link present unchanged, once, on /topics/pilot-studies/ (EN and ZH HTML and Markdown).
// A surface this build does not have (NSP held, a placeholder register) passes with a note.
// Findings name digest prefixes and rule ids, never a matched token.
import { readFileSync, readdirSync, existsSync, statSync } from 'node:fs';
import { resolve, join, relative } from 'node:path';
import { createHash } from 'node:crypto';
import { pathToFileURL } from 'node:url';

export const SITEWIDE = new Set([
  '32aac70199032f104f313ce9e01523294e840900b8f3cf635b30c86de7792401', // forum id of the NSP paper (10 characters)
  '02c0c9f90093e9e52ebf0c56709b7b4c81a32a20d8e87c7b112eb2cf3ec7effc', // host of the author-withheld code mirror
  'e939243d637de11be619f508a174f3f5df6d137ec6d2aa795e5bd00ca870df41', // copyright handle in the code's LICENSE
]);
export const NSP_SCOPE = new Set([...SITEWIDE,
  '0811138fc65a7023081b236f43e84f0b848be57d64d83041bf449263b0cf1d80', // venue acronym
  'fae434f1e0feed2aa0383dfe47e7d32ad62b3b9a6780e086d997c8038d4e85b3', // review site's name
  '61dbec1d67afe651537e012d2327f6b469780e41565e50e39498f8336fd38cc8', // the paper's number at the venue
  '293f1d2ee206a7cbebe633764a26ea455bd39f494a774a7289f8663da31916a2', // status word: entered for consideration
  '2f183a4e64493af3f377f745eda502363cd3e7ef6e4d266d444758de0a85fcc8', // status word: authors withheld
]);
const PREFIX = 12;
export const CHECKPOINT_CLAIM = /no released checkpoint|never released|没有发布的检查点|从未发布/i;
export const NSP_PLAIN_WORDS = /\breview(?:s|ed|er|ers)?\b|评审|审稿/i;
export const LLMS_NSP_NAMES = /Neural State Prediction|nsp-components|2609\.31167/;
export const NSP_RELEASE_IDS = ['open-register-update-20261106', 'nsp-components-update-20261106'];
export const NSP_REGISTER_ROW = 'r-model-nsp';
export const NSP_PAYLOAD = 'nsp-components-update.json';
export const EEGPT_LINK = 'https://openreview.net/forum?id=XNiFuoqTuD';
const NOTES_LABELS = ['Notes', '说明'];
const JOIN = 6;

const sha = s => createHash('sha256').update(s, 'utf8').digest('hex');
const digestCache = new Map();
const digest = t => { let d = digestCache.get(t); if (!d) { d = sha(t); digestCache.set(t, d); } return d; };

/** Lower-case runs of [a-z0-9.]+, the run without edge dots, its dot-split parts and joins of up to six parts; a
 * decimal number (digits, one dot, digits) stays one token. As nsp_guard.tokens. */
export function tokens(text) {
  const out = new Set();
  for (const [run] of text.toLowerCase().matchAll(/[a-z0-9.]+/g)) {
    out.add(run);
    const core = run.replace(/^\.+|\.+$/g, '');
    if (!core) continue;
    out.add(core);
    if (/^\d+\.\d+$/.test(core)) continue;
    const parts = core.split('.');
    for (let i = 0; i < parts.length; i++) {
      for (let j = i + 1; j <= Math.min(parts.length, i + JOIN); j++) {
        const w = parts.slice(i, j);
        if (w.every(Boolean)) out.add(w.join('.'));
      }
    }
  }
  return out;
}

/** Digest prefixes of the refused tokens in `text`, never the tokens. */
export function refused(text, scope = 'site') {
  const want = scope === 'site' ? SITEWIDE : scope === 'nsp' ? NSP_SCOPE : null;
  if (!want) throw new Error(`scope is 'site' or 'nsp', not ${scope}`);
  const out = new Set();
  for (const t of tokens(text)) { const d = digest(t); if (want.has(d)) out.add(d.slice(0, PREFIX)); }
  return out;
}

export function stringFindings(s, scope = 'nsp') {
  const found = [...refused(s, scope)].sort().map(p => `token:${p}`);
  if (scope === 'nsp') {
    if (CHECKPOINT_CLAIM.test(s)) found.push('checkpoint-claim');
    if (NSP_PLAIN_WORDS.test(s)) found.push('plain-word');
  }
  return found;
}

// ------------------------------------------------------------------------------------------------------ HTML
const ENT = { amp: '&', lt: '<', gt: '>', quot: '"', apos: "'", nbsp: ' ' };
export const decode = s => s.replace(/&(#x[0-9a-f]+|#\d+|[a-z]+);/gi, (m, e) => {
  if (e[0] === '#') { const n = e[1].toLowerCase() === 'x' ? parseInt(e.slice(2), 16) : parseInt(e.slice(1), 10); return Number.isFinite(n) ? String.fromCodePoint(n) : m; }
  return ENT[e.toLowerCase()] ?? m;
});
const INLINE = /<\/?(?:span|strong|em|b|i|code|a|wbr|q|abbr|sup|sub|small|cite|time|mark|data)\b[^>]*>/gi;
const ATTR_TEXT = /\s(?:title|aria-label|alt|content|placeholder)="([^"]*)"/gi;
export const visible = fragment => decode(fragment.replace(/<(script|style)\b[\s\S]*?<\/\1>/gi, ' ').replace(INLINE, '').replace(/<[^>]+>/g, ' ')).replace(/\s+/g, ' ').trim();
const VOID = new Set(['br', 'hr', 'img', 'input', 'meta', 'link', 'wbr', 'source']);

/** The element whose start tag begins at `start`, through its matching end tag (same-name nesting counted). */
export function elementAt(page, start) {
  const open = /<([A-Za-z][A-Za-z0-9-]*)\b[^>]*>/y;
  open.lastIndex = start;
  const m = open.exec(page);
  if (!m) throw new Error(`no start tag at ${start}`);
  const tag = m[1].toLowerCase();
  if (m[0].endsWith('/>') || VOID.has(tag)) return m[0];
  const pat = new RegExp(`<(/?)${tag}\\b[^>]*>`, 'gi');
  pat.lastIndex = start + m[0].length;
  let depth = 1, x;
  while ((x = pat.exec(page))) {
    depth += x[1] ? -1 : x[0].endsWith('/>') ? 0 : 1;
    if (depth === 0) return page.slice(start, pat.lastIndex);
  }
  throw new Error(`<${tag}> at ${start} is not closed`);
}
export const elements = (page, startTag) => [...page.matchAll(new RegExp(startTag, 'g'))].map(m => elementAt(page, m.index));

/** The fragment's text with every tag a space, so a word that starts a text node keeps its boundary. */
export const splitText = fragment => decode(fragment.replace(/<(script|style)\b[\s\S]*?<\/\1>/gi, ' ').replace(/<[^>]+>/g, ' ')).replace(/\s+/g, ' ').trim();

function scopedHtml(label, fragment) {
  const found = new Set([...refused(fragment, 'nsp'), ...refused(decode(fragment), 'nsp')]);
  const out = [...found].sort().map(p => `${label}: token:${p}`);
  const seen = new Set();
  for (const s of [visible(fragment), splitText(fragment), ...[...fragment.matchAll(ATTR_TEXT)].map(a => decode(a[1]))]) {
    for (const f of stringFindings(s, 'nsp')) if (!f.startsWith('token:') && !seen.has(f)) { seen.add(f); out.push(`${label}: ${f}`); }
  }
  return out;
}

/** The M34 surfaces of one built HTML page, as [label, fragment] pairs. */
export function htmlSurfaces(page) {
  const out = [];
  for (const sid of ['nsp-components', 'sources-nsp-components']) out.push(...elements(page, `<section\\b[^>]*\\bid="${sid}"[^>]*>`).map(e => [`section#${sid}`, e]));
  out.push(...elements(page, '<[A-Za-z][A-Za-z0-9-]*\\b[^>]*\\bdata-nsp-pointer\\b[^>]*>').map(e => ['[data-nsp-pointer]', e]));
  out.push(...elements(page, '<[A-Za-z][A-Za-z0-9-]*\\b[^>]*\\bdata-lp-caveat="reproduction"[^>]*>').map(e => ['[data-lp-caveat="reproduction"]', e]));
  out.push(...elements(page, `<tr\\b[^>]*\\bid="${NSP_REGISTER_ROW}"[^>]*>`).map(e => [`tr#${NSP_REGISTER_ROW}`, e]));
  for (const rid of NSP_RELEASE_IDS) {
    for (const art of elements(page, `<article\\b[^>]*\\bclass="release-entry"[^>]*\\bid="${rid}"[^>]*>`)) {
      out.push(...elements(art, '<p\\b[^>]*\\bclass="release-summary"[^>]*>').map(e => [`#${rid} p.release-summary`, e]));
      for (const p of elements(art, '<p\\b[^>]*\\bclass="release-meta"[^>]*>')) {
        const m = p.match(/^<p\b[^>]*>\s*<strong>([^<]*)<\/strong>/);
        if (m && NOTES_LABELS.includes(m[1].trim())) out.push([`#${rid} Notes`, p.slice(m[0].length)]);
      }
    }
    out.push(...elements(page, `<li\\b[^>]*\\bid="${rid}"[^>]*>`).map(e => [`li#${rid}`, e]));
  }
  return out;
}

export function scanHtml(page) {
  const out = [...new Set([...refused(page), ...refused(decode(page))])].sort().map(p => `page: token:${p}`);
  for (const [label, fragment] of htmlSurfaces(page)) out.push(...scopedHtml(label, fragment));
  return out;
}

// ------------------------------------------------------------------------------------ Markdown, feed, llms, JSON
export function mdStretch(md, heading) {
  const want = heading.replace(/\s+/g, ' ').trim();
  const lines = md.split('\n');
  for (let i = 0; i < lines.length; i++) {
    const m = lines[i].match(/^(#{1,6})\s+(.*?)\s*#*\s*$/);
    if (m && m[2].replace(/\s+/g, ' ').trim() === want) {
      const level = m[1].length;
      let j = i + 1;
      while (j < lines.length && !new RegExp(`^#{1,${level}}\\s`).test(lines[j])) j++;
      return lines.slice(i, j).join('\n');
    }
  }
  return null;
}
export function sectionHeading(page, sid) {
  const secs = elements(page, `<section\\b[^>]*\\bid="${sid}"[^>]*>`);
  if (!secs.length) return null;
  const m = secs[0].match(/<(h[1-6])\b[^>]*>([\s\S]*?)<\/\1>/);
  return m ? visible(m[2]) : null;
}
export const scanText = (label, text) => stringFindings(text, 'nsp').map(f => `${label}: ${f}`);
export const llmsParagraphs = text => text.split(/\n\s*\n/).filter(p => LLMS_NSP_NAMES.test(p));
// A Markdown table is one paragraph of rows; each row that names NSP is its own string in scope (M34), never the whole
// register table. Mirrors md_table_rows in check_site_artifact.py.
export const mdTableRows = p => { const ls = p.split('\n'); return ls.every(l => !l.trim() || l.trimStart().startsWith('|')) ? ls.filter(l => LLMS_NSP_NAMES.test(l)) : [p]; };
export function feedEntryTexts(xml, rid) {
  const out = [];
  for (const [, e] of xml.matchAll(/<entry>([\s\S]*?)<\/entry>/g)) {
    const t = e.match(/<title>([\s\S]*?)<\/title>/);
    if (!t || !decode(t[1]).startsWith(rid + ' ')) continue;
    out.push(decode(t[1]));
    const s = e.match(/<summary>([\s\S]*?)<\/summary>/);
    if (s) out.push(decode(s[1]));
    const c = e.match(/<content type="html">([\s\S]*?)<\/content>/);
    if (c) out.push(...[...decode(c[1]).matchAll(/<p>([\s\S]*?)<\/p>/g)].map(p => visible(p[1])).filter(p => !p.startsWith('Pages:')));
  }
  return out;
}
function* jsonStrings(v, trail = '$') {
  if (Array.isArray(v)) { for (let i = 0; i < v.length; i++) yield* jsonStrings(v[i], `${trail}[${i}]`); }
  else if (v && typeof v === 'object') { for (const [k, x] of Object.entries(v)) { yield [`${trail}.<key>`, k]; yield* jsonStrings(x, `${trail}.${k}`); } }
  else if (typeof v === 'string') yield [trail, v];
}
/** Every string (keys included) of an object that is wholly in NSP scope, each on its own. */
export const scanJsonNsp = (label, obj) => [...jsonStrings(obj)].flatMap(([t, s]) => stringFindings(s, 'nsp').map(f => `${label} ${t}: ${f}`));

// ------------------------------------------------------------------------------------------------- the build
function walk(dir) {
  const out = [];
  for (const name of readdirSync(dir)) {
    const p = join(dir, name);
    if (statSync(p).isDirectory()) out.push(...walk(p)); else out.push(p);
  }
  return out;
}
const newestRegister = dir => {
  const d = join(dir, 'data');
  if (!existsSync(d)) return null;
  const f = readdirSync(d).filter(n => /^open-register-\d{8}\.json$/.test(n)).sort().pop();
  return f ?? null;
};

export function checkNspGuard(dirArg) {
  const DIST = resolve(dirArg ?? '');
  if (!dirArg || !existsSync(join(DIST, 'index.html'))) throw new Error('usage: node scripts/checks/nsp-guard.mjs <build directory>');
  const failures = [], notes = [], scanned = { files: 0, surfaces: 0 };
  const fail = f => failures.push(f);
  const read = rel => readFileSync(join(DIST, rel), 'utf8');
  const has = rel => existsSync(join(DIST, rel));

  // (a) SITEWIDE in every built file, as text (entities decoded on markup).
  const files = walk(DIST);
  for (const f of files) {
    const text = readFileSync(f, 'utf8');
    const rel = relative(DIST, f);
    const hit = new Set([...refused(text), ...(/\.(html|xml|svg)$/.test(f) ? refused(decode(text)) : [])]);
    for (const p of [...hit].sort()) fail(`${rel}: token:${p} (sitewide)`);
    scanned.files++;
  }

  // (b) The M34 surfaces in the built pages (EN and ZH).
  const counts = {};
  for (const f of files.filter(f => f.endsWith('.html'))) {
    const page = readFileSync(f, 'utf8');
    if (!/nsp-components|data-nsp-pointer|data-lp-caveat="reproduction"|r-model-nsp|-20261106"/.test(page)) continue;
    const rel = relative(DIST, f);
    for (const [label, fragment] of htmlSurfaces(page)) {
      counts[label] = (counts[label] ?? 0) + 1;
      scanned.surfaces++;
      for (const x of scopedHtml(label, fragment)) fail(`${rel} ${x}`);
    }
  }
  const pageSurface = (label, note) => { if (!Object.keys(counts).some(k => k === label || k.endsWith(label))) notes.push(note); };
  pageSurface('section#nsp-components', 'section#nsp-components is not in this build (NSP held)');
  pageSurface('section#sources-nsp-components', 'section#sources-nsp-components is not on /data-use/ in this build');
  pageSurface('[data-nsp-pointer]', 'no [data-nsp-pointer] element in this build');
  pageSurface('[data-lp-caveat="reproduction"]', 'no [data-lp-caveat="reproduction"] line in this build');
  pageSurface(`tr#${NSP_REGISTER_ROW}`, `no ${NSP_REGISTER_ROW} row on /methods/register/ in this build`);
  for (const rid of NSP_RELEASE_IDS) {
    if (!counts[`#${rid} p.release-summary`]) notes.push(`no archive entry ${rid} in this build`);
    if (!counts[`li#${rid}`]) notes.push(`no /releases/ line ${rid} in this build`);
  }

  // The Markdown stretches: each section's heading, as its HTML page prints it, to the next heading of its level.
  const mdPairs = [
    ['topics/pilot-studies/index.html', 'topics/pilot-studies/index.md', 'nsp-components'],
    ['zh/topics/pilot-studies/index.html', 'zh/topics/pilot-studies/index.md', 'nsp-components'],
    ['data-use/index.html', 'data-use/index.md', 'sources-nsp-components'],
  ];
  for (const [h, m, sid] of mdPairs) {
    if (!has(h) || !has(m)) continue;
    const heading = sectionHeading(read(h), sid);
    if (heading === null) continue;
    const stretch = mdStretch(read(m), heading);
    if (stretch === null) { fail(`${m}: no heading for section#${sid} (its HTML heading is not a Markdown heading here)`); continue; }
    scanned.surfaces++;
    for (const x of scanText(`${m} §${sid}`, stretch)) fail(x);
  }
  for (const m of ['methods/register/index.md', 'zh/methods/register/index.md']) {
    if (!has(m)) continue;
    const lines = read(m).split('\n').filter(l => new RegExp(`${NSP_REGISTER_ROW}(?![\\w-])`).test(l));
    for (const l of lines) { scanned.surfaces++; for (const x of scanText(`${m} ${NSP_REGISTER_ROW} line`, l)) fail(x); }
  }

  // The feed: title, summary, and the summary and notes paragraphs of each NSP release entry.
  if (has('releases.xml')) {
    const xml = read('releases.xml');
    for (const rid of NSP_RELEASE_IDS) {
      const texts = feedEntryTexts(xml, rid);
      if (!texts.length) { notes.push(`no releases.xml entry ${rid} in this build`); continue; }
      texts.forEach((t, i) => { scanned.surfaces++; for (const x of scanText(`releases.xml ${rid} [${i}]`, t)) fail(x); });
    }
  }

  // The payload, and the register file's NSP row.
  if (has(`data/${NSP_PAYLOAD}`)) { scanned.surfaces++; for (const x of scanJsonNsp(`data/${NSP_PAYLOAD}`, JSON.parse(read(`data/${NSP_PAYLOAD}`)))) fail(x); }
  else notes.push(`data/${NSP_PAYLOAD} is not in this build (NSP held)`);
  const reg = newestRegister(DIST);
  if (reg) {
    const R = JSON.parse(read(`data/${reg}`));
    const rows = (R.entries ?? []).filter(e => e && e.id === NSP_REGISTER_ROW);
    if (rows.length) for (const r of rows) { scanned.surfaces++; for (const x of scanJsonNsp(`data/${reg} ${NSP_REGISTER_ROW}`, r)) fail(x); }
    else notes.push(`data/${reg} has no ${NSP_REGISTER_ROW} row${R.status === 'provisional' ? ' (placeholder register)' : ''}`);
  }

  // llms*.txt: the paragraphs that name NSP, each on its own.
  for (const f of readdirSync(DIST).filter(n => /^llms.*\.txt$/.test(n))) {
    const paras = llmsParagraphs(read(f));
    paras.forEach((p, i) => mdTableRows(p).forEach((part, j) => { scanned.surfaces++; for (const x of scanText(`${f} NSP paragraph ${i + 1}.${j}`, part)) fail(x); }));
    if (!paras.length) notes.push(`${f} has no paragraph that names NSP`);
  }

  // (c) The released EEGPT link, unchanged, once on each pilot-studies copy.
  const eegpt = [];
  for (const rel of ['topics/pilot-studies/index.html', 'zh/topics/pilot-studies/index.html', 'topics/pilot-studies/index.md', 'zh/topics/pilot-studies/index.md']) {
    if (!has(rel)) { fail(`${rel}: missing`); continue; }
    const n = read(rel).split(EEGPT_LINK).length - 1;
    if (n !== 1) fail(`${rel}: the released EEGPT link appears ${n} times, not once`);
    else eegpt.push(rel);
  }
  return { failures, notes, scanned, eegpt };
}

if (process.argv[1] && import.meta.url === pathToFileURL(resolve(process.argv[1])).href) {
  let r;
  try { r = checkNspGuard(process.argv[2]); } catch (e) { console.error(String(e.message ?? e)); process.exit(2); }
  for (const n of r.notes) console.log(`NOTE: nsp-guard — ${n}; passes.`);
  if (r.failures.length) {
    console.error(`FAIL: nsp-guard — ${r.failures.length} finding(s):\n  ${r.failures.slice(0, 40).join('\n  ')}${r.failures.length > 40 ? `\n  (+${r.failures.length - 40} more)` : ''}`);
    process.exit(1);
  }
  console.log(`PASS: nsp-guard — the released EEGPT link present unchanged, once, in ${r.eegpt.length} pilot-studies copies (${r.eegpt.join(', ')}).`);
  console.log(`PASS: nsp-guard — ${SITEWIDE.size} sitewide digests absent from all ${r.scanned.files} built files; ${NSP_SCOPE.size} NSP-scope digests, the checkpoint claim and the NSP plain-word list absent from the ${r.scanned.surfaces} NSP surfaces this build has, each string on its own.`);
}
