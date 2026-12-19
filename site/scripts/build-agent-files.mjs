// After `astro build`: a Markdown copy of every page, /llms.txt and /llms-full.txt.
//
// Why: assistants and coding agents that fetch a page get navigation, SVG and
// table markup they have to wade through, and often a truncated context. The
// llms.txt convention (llmstxt.org, v2) gives them an index with one line per
// page, and a Markdown copy at <page>/index.md. Every page links to both in its
// <head> (src/components/AgentLinks.astro).
//
// The copies are made FROM THE BUILT HTML, not from the data: a copy cannot say
// anything its page does not, and check-workbench.mjs confirms every figure on a
// page survives into its copy. What is left out on purpose: navigation, the
// language switcher, SVG plot strips (their values are printed beside them),
// and anything aria-hidden.
import { parse, walkSync, ELEMENT_NODE, TEXT_NODE } from 'ultrahtml';
import { createHash } from 'node:crypto';
import { readFileSync, writeFileSync, readdirSync, statSync, existsSync, mkdirSync } from 'node:fs';
import { join, relative } from 'node:path';
import { fileURLToPath } from 'node:url';

const dist = process.argv[2] ?? fileURLToPath(new URL('../dist/', import.meta.url));

// --- HTML → Markdown ----------------------------------------------------------------
const decode = s => s
  .replace(/&#x([0-9a-f]+);/gi, (_, h) => String.fromCodePoint(parseInt(h, 16)))
  .replace(/&#(\d+);/g, (_, d) => String.fromCodePoint(Number(d)))
  .replace(/&(amp|lt|gt|quot|apos|nbsp);/g, (_, e) => ({ amp: '&', lt: '<', gt: '>', quot: '"', apos: "'", nbsp: ' ' })[e]);
const cls = n => (n.attributes?.class ?? '').split(/\s+/);
const has = (n, c) => cls(n).includes(c);
const kids = n => (n.children ?? []);
const SKIP = new Set(['script', 'style', 'svg', 'button', 'select', 'option', 'dialog', 'template', 'form', 'input', 'label', 'noscript', 'head']);
const BLOCK = new Set(['p', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'ul', 'ol', 'li', 'table', 'figure', 'figcaption', 'section', 'article',
  'div', 'header', 'footer', 'nav', 'main', 'dl', 'dt', 'dd', 'blockquote', 'pre', 'aside', 'details', 'summary', 'caption']);
// Table controls can supply the row or column name. Keep their labels in the copy.
let inTable = 0;
const skipped = n => n.type === ELEMENT_NODE && ((SKIP.has(n.name) && !(inTable > 0 && n.name === 'button'))
  || n.attributes?.['aria-hidden'] === 'true'
  || has(n, 'breadcrumbs') || has(n, 'skip') || has(n, 'lang') || has(n, 'visually-hidden') || has(n, 'toc-nav') || has(n, 'topic-switcher'));

let origin = 'https://bci.report';
let canonicalPage;
let pageIds;
const absolute = href => href.startsWith('/') ? origin + href : href;

// Body references point to the canonical HTML, where these IDs are defined.
function evidenceFragment(n, href) {
  if (!pageIds.has(decode(href.slice(1))) || href === '#benchmarks' || has(n, 'button')
    || n.attributes['aria-controls'] || 'data-jump' in n.attributes) return '';
  let inEvidence = inTable > 0;
  for (let parent = n.parent; parent && parent.name !== 'main'; parent = parent.parent) {
    if (parent.name === 'nav' || has(parent, 'guide-toc') || has(parent, 'topic-actions')) return '';
    inEvidence ||= parent.name === 'p' || has(parent, 'evidence');
  }
  return inEvidence ? new URL(href, canonicalPage).href : '';
}

function inline(nodes) {
  let out = '', prevElement = false;
  for (const n of nodes) {
    if (n.type === TEXT_NODE) { out += decode(n.value).replace(/\s+/g, ' '); prevElement = false; continue; }
    if (n.type !== ELEMENT_NODE || skipped(n)) continue;
    const href = n.attributes?.href ?? '';
    if (n.name === 'a' && href.startsWith('#')) {
      const target = evidenceFragment(n, href);
      const words = inline(kids(n));
      const label = target ? words.trim().replace(/\s*[↓↑→←↗]$/, '') : words;
      if (!label.trim() || (!target && inTable === 0 && /[↓↑→←]\s*$/.test(label))) continue;
      if (prevElement && out && !/\s$/.test(out)) out += ' ';
      prevElement = true;
      if (target) out += `[${label}](${target})`;
      else out += inTable > 0 ? label.replace(/\s*↗\s*$/, '') : label;
      continue;
    }
    // Two elements side by side (a figure and its label, two links) are two
    // words, even when CSS alone puts the space between them.
    if (prevElement && out && !/\s$/.test(out)) out += ' ';
    prevElement = true;
    const inner = inline(kids(n));
    switch (n.name) {
      case 'button': out += inner.replace(/\s*↗\s*$/, ''); break;
      case 'strong': case 'b': out += inner.trim() ? `**${inner.trim()}**` : ''; break;
      case 'em': case 'i': case 'cite': out += inner.trim() ? `*${inner.trim()}*` : ''; break;
      case 'code': out += `\`${inner.trim()}\``; break;
      case 'a': {
        // A card: a link wrapping a heading and a summary becomes
        // "[heading](url): the rest", not one long link. A heading always marks a card;
        // a bold run only in a long link, where a Chinese character counts as two
        // (the Chinese hold and directory cards came out as one link each).
        const title = find(n, k => /^h[2-4]$/.test(k.name) || k.name === 'strong');
        const weight = s => s.length + (s.match(/[\u3000-\u9fff\uff00-\uffef]/g) ?? []).length;
        if (title && (/^h[2-4]$/.test(title.name) || weight(clean(inner)) > 80)) {
          const label = clean(inline(kids(title)));
          // Its other parts (kicker, summary, detail) as separate phrases, without the
          // card's own "Read the evidence →" call to action: the link is the heading.
          const parts = kids(n).filter(k => k.type === ELEMENT_NODE && k !== title && !skipped(k)
              && !(k.name === 'strong' && /→\s*$/.test(clean(inline(kids(k))))))
            .map(k => clean(inline(kids(k)))).filter(Boolean);
          const rest = parts.length ? parts.join(' · ') : clean(inner).replace(label, '').replace(/^[\s—·:]+/, '');
          out += `[${label}](${absolute(href)}): ${rest}`;
        } else out += !href ? inner : `[${inner.trim()}](${absolute(href)})`;
        break;
      }
      case 'br': out += ' '; break;
      // A list inside a table cell (the transfer-coverage map) stays in its cell,
      // its items separated so they do not run together.
      case 'li': out += inTable > 0 ? `${out.trim() ? '; ' : ''}${inner.trim()}` : ` ${inner} `; break;
      case 'img': out += n.attributes?.alt ?? ''; break;
      case 'small': out += inner.trim() ? ` — ${inner.trim()}` : ''; break;
      case 'span': { const s = inner.trim(); out += !has(n, 'interval') ? inner : /^[(（].*[)）]$/.test(s) ? ` ${s}` : ` (${s})`; break; }
      default: out += BLOCK.has(n.name) ? ` ${inner} ` : inner;
    }
  }
  return out;
}
// Dropped jump links can leave trailing or repeated "·" separators.
const clean = s => s.replace(/\s+/g, ' ').replace(/\s+([,.;:)])/g, '$1').replace(/\(\s+/g, '(')
  .replace(/·(?:\s*·)+/g, '·').replace(/^[\s·]+|[\s·]+$/g, '').trim();
const cell = n => { inTable++; try { return clean(inline(kids(n))).replace(/\|/g, '\\|'); } finally { inTable--; } };

const rowElement = n => n.type === ELEMENT_NODE && n.name === 'tr';
function logicalRows(rows) {
  const grid = rows.map(() => []);
  for (const [row, tr] of rows.entries()) {
    let column = 0;
    for (const n of kids(tr)) {
      if (n.type !== ELEMENT_NODE || (n.name !== 'th' && n.name !== 'td')) continue;
      while (grid[row][column] !== undefined) column++;
      const columns = Math.min(1000, Math.max(1, Number.parseInt(n.attributes.colspan, 10) || 1));
      const rowSpan = Number.parseInt(n.attributes.rowspan, 10);
      const end = rowSpan === 0 ? rows.length : Math.min(rows.length, row + Math.max(1, rowSpan || 1));
      // A pipe table has no merged cells. Write the value once and reserve its other slots.
      grid[row][column] = cell(n);
      for (let r = row; r < end; r++) {
        for (let c = column; c < column + columns; c++) grid[r][c] ??= '';
      }
      column += columns;
    }
  }
  return grid;
}

function table(n) {
  const groups = [];
  let directRows = [], caption = '';
  for (const k of kids(n)) {
    if (k.type !== ELEMENT_NODE) continue;
    if (k.name === 'caption') caption = clean(inline(kids(k)));
    else if (rowElement(k)) directRows.push(k);
    else if (k.name === 'thead' || k.name === 'tbody' || k.name === 'tfoot') {
      groups.push(directRows, kids(k).filter(rowElement));
      directRows = [];
    }
  }
  groups.push(directRows);
  const rows = groups.flatMap(logicalRows);
  if (!rows.length) return '';
  const width = Math.max(...rows.map(r => r.length));
  const pad = r => [...r, ...Array(width - r.length).fill('')];
  const [head, ...body] = rows.map(pad);
  return `${caption ? `${caption}\n\n` : ''}| ${head.join(' | ')} |\n| ${head.map(() => '---').join(' | ')} |\n${body.map(r => `| ${r.join(' | ')} |`).join('\n')}\n\n`;
}

function plot(n) {
  // IntervalPlot: each row is label + printed value; the SVG strip is dropped.
  const lines = [];
  const walk = x => { for (const k of kids(x)) if (k.type === ELEMENT_NODE) {
    if (has(k, 'ip-row') && !has(k, 'ip-axis')) {
      const label = kids(k).find(c => c.type === ELEMENT_NODE && has(c, 'ip-label'));
      const value = kids(k).find(c => c.type === ELEMENT_NODE && has(c, 'ip-value'));
      lines.push(`- ${clean(inline(kids(label)))}: ${clean(inline(kids(value)))}`);
    } else if (k.name === 'figcaption') lines.unshift(`${clean(inline(kids(k)))}\n`);
    else walk(k);
  } };
  walk(n);
  return `${lines.join('\n')}\n\n`;
}

function block(nodes) {
  let out = '', run = [];
  const flush = () => { const t = clean(inline(run)); if (t) out += `${t}\n\n`; run = []; };
  // A hero lists its eyebrow before the h1; the copy leads with the h1.
  const ordered = [...nodes].sort((a, b) => (b.name === 'h1') - (a.name === 'h1'));
  for (const n of ordered) {
    if (n.type === TEXT_NODE || (n.type === ELEMENT_NODE && !BLOCK.has(n.name) && !skipped(n))) { run.push(n); continue; }
    if (n.type !== ELEMENT_NODE || skipped(n)) continue;
    flush();
    const m = n.name.match(/^h([1-6])$/);
    if (m) { const t = clean(inline(kids(n))); if (t) out += `${'#'.repeat(Number(m[1]))} ${t}\n\n`; continue; }
    switch (n.name) {
      case 'p': case 'figcaption': case 'caption': case 'summary': { const t = clean(inline(kids(n))); if (t) out += `${t}\n\n`; break; }
      case 'pre': out += `\`\`\`\n${rawText(n).trim()}\n\`\`\`\n\n`; break;
      case 'ul': case 'ol': {
        const items = kids(n).filter(k => k.type === ELEMENT_NODE && k.name === 'li').map(li => clean(inline(kids(li)))).filter(Boolean).map(t => `- ${t}`);
        if (items.length) out += `${items.join('\n')}\n\n`;
        break;
      }
      case 'dl': {
        const parts = []; let term = '';
        const walk = x => { for (const k of kids(x)) if (k.type === ELEMENT_NODE) {
          if (k.name === 'dt') term = clean(inline(kids(k)));
          else if (k.name === 'dd') parts.push(`- ${term}: ${clean(inline(kids(k)))}`);
          else walk(k);
        } };
        walk(n);
        if (parts.length) out += `${parts.join('\n')}\n\n`;
        break;
      }
      case 'table': out += table(n); break;
      // A grid of card links (topic cards, the directory band, hold cards): one list item per card.
      case 'div':
        if (kids(n).some(k => k.type === ELEMENT_NODE) && kids(n).every(k => k.type !== ELEMENT_NODE ? !rawText(k).trim() : k.name === 'a')) {
          const items = kids(n).filter(k => k.type === ELEMENT_NODE).map(a => clean(inline([a]))).filter(Boolean).map(t => `- ${t}`);
          if (items.length) out += `${items.join('\n')}\n\n`;
        } else out += block(kids(n));
        break;
      case 'figure': out += has(n, 'interval-plot') ? plot(n) : block(kids(n)); break;
      case 'blockquote': out += block(kids(n)).split('\n').map(l => (l ? `> ${l}` : l)).join('\n'); break;
      default: out += block(kids(n));
    }
  }
  flush();
  return out;
}
// Code blocks keep their line breaks.
function rawText(n) {
  let s = '';
  for (const k of kids(n)) s += k.type === TEXT_NODE ? decode(k.value) : k.type === ELEMENT_NODE ? rawText(k) : '';
  return s;
}

function find(node, pred) {
  for (const k of kids(node)) {
    if (k.type !== ELEMENT_NODE) continue;
    if (pred(k)) return k;
    const hit = find(k, pred);
    if (hit) return hit;
  }
  return null;
}
const meta = (html, re) => decode(html.match(re)?.[1] ?? '');

// --- Pages ----------------------------------------------------------------------------
function htmlFiles(dir) {
  return readdirSync(dir).flatMap(f => {
    const p = join(dir, f);
    if (statSync(p).isDirectory()) return f === '_astro' || f === 'data' ? [] : htmlFiles(p);
    return f === 'index.html' ? [p] : [];
  });
}

const pages = [];
for (const file of htmlFiles(dist)) {
  const html = readFileSync(file, 'utf8');
  const canonical = meta(html, /<link rel="canonical" href="([^"]+)"/);
  canonicalPage = new URL(canonical);
  origin = canonicalPage.origin;
  const ast = parse(html);
  const main = find(ast, n => n.name === 'main');
  if (!main) continue;
  pageIds = new Set();
  walkSync(main, n => { if (n.attributes?.id) pageIds.add(decode(n.attributes.id)); });
  const title = meta(html, /<title>([^<]*)<\/title>/);
  const description = meta(html, /<meta name="description" content="([^"]*)"/);
  const lang = meta(html, /<html lang="([^"]+)"/);
  const answer = find(main, n => n.name === 'section' && has(n, 'short-answer'));
  const answerText = answer ? clean(inline(kids(find(answer, n => n.name === 'p')))) : '';
  const h1 = clean(inline(kids(find(main, n => n.name === 'h1') ?? { children: [] })));
  const body = block(kids(main)).replace(/\n{3,}/g, '\n\n').trim();
  const footer = lang === 'zh-Hans'
    ? `---\n本文是 ${canonical} 的 Markdown 版本，由已发布的网页生成。数字均为聚合结果；使用条款见 ${origin}/data-use/（英文）。`
    : `---\nMarkdown copy of ${canonical}, generated from the published page. Figures are aggregate results; terms of use: ${origin}/data-use/`;
  const md = `${body}\n\n${footer}\n`;
  writeFileSync(file.replace(/index\.html$/, 'index.md'), md);
  pages.push({ path: new URL(canonical).pathname, canonical, title, h1, description, answerText, lang, md });
}

// --- llms.txt -----------------------------------------------------------------------------
const en = pages.filter(p => p.lang === 'en');
const mdUrl = p => `${p.canonical}index.md`;
const by = prefix => en.filter(p => p.path.startsWith(prefix) && p.path !== prefix).sort((a, b) => a.path.localeCompare(b.path));
const line = (p, note) => `- [${p.h1}](${mdUrl(p)}): ${note}`;
const home = en.find(p => p.path === '/');
const topicOrder = [...home.md.matchAll(/\]\(https?:\/\/[^/]+(\/topics\/[^/]+\/)\)/g)].map(m => m[1]);
const topics = by('/topics/').sort((a, b) => topicOrder.indexOf(a.path) - topicOrder.indexOf(b.path));
// Protocols in the order their index lists them, which is the matrix order.
const protocolsIndex = en.find(p => p.path === '/protocols/');
const protocolOrder = [...protocolsIndex.md.matchAll(/\]\(https?:\/\/[^/]+(\/protocols\/[^/]+\/)\)/g)].map(m => m[1]);
const protocolPages = by('/protocols/').sort((a, b) => protocolOrder.indexOf(a.path) - protocolOrder.indexOf(b.path));
const api = en.find(p => p.path === '/api/');
const apiFileRows = [...api.md.matchAll(/^\| \[`([^`]+)`\]\(([^)]+)\) \| ([^|]+) \| \[`([^`]+)`\]\(([^)]+)\) \|/gm)].map(m => ({
  file: m[1],
  url: m[2],
  description: m[3].trim(),
  release: m[4].trim(),
}));
const apiFiles = apiFileRows.map(r => `- [${r.file}](${r.url}): ${r.description}`);
const apiByFile = new Map(apiFileRows.map(r => [r.file, r]));
const one = path => en.find(p => p.path === path);
// The release log is two pages: /releases/, the short index (the newest release days, one line for every earlier
// release, the corrections and the holds), and /releases/archive/, every release's record as released with the SHA-256
// of each file it ships. Both are listed in llms.txt and both copies go into llms-full.txt, the index first.
const releaseLog = ['/releases/', '/releases/archive/'].map(path => {
  const p = one(path);
  if (!p) throw new Error(`build-agent-files: the build has no ${path}`);
  return p;
});

// Citation and mirrors, read from what the pages publish: the release and the
// other homes from the home page's Dataset markup (release log, site.ts), the
// citation file and the Explorer link from /api/. So llms.txt cannot cite a
// release the site does not, or link something /api/ does not.
const homeLd = [...readFileSync(join(dist, 'index.html'), 'utf8').matchAll(/<script type="application\/ld\+json">([\s\S]*?)<\/script>/g)]
  .map(m => JSON.parse(m[1]));
const umbrella = homeLd.find(x => x['@type'] === 'Dataset');
const sameAs = host => umbrella?.sameAs?.find(u => new URL(u).hostname === host);
const repository = sameAs('github.com'), mirror = sameAs('huggingface.co');
const bibKey = api.md.match(/```\n@misc\{([^,]+),/)?.[1];
const citationFile = api.md.match(/\]\((https:\/\/raw\.githubusercontent\.com\/[^)]+\/CITATION\.cff)\)/)?.[1];
const explorer = api.md.match(/\]\((https:\/\/huggingface\.co\/spaces\/[^)]+)\)/)?.[1];
if (!umbrella?.version || !umbrella?.dateModified || !umbrella?.identifier || !repository || !mirror || !bibKey || !citationFile || !explorer)
  throw new Error('build-agent-files: the home Dataset markup or /api/ no longer carries the release, mirrors, citation or explorer link');

const llms = `# BCI Report

> Public EEG decoding results, plus first fNIRS and intracortical-spiking baselines, each reported with the protocol that produced it: cohort, electrode count, evaluation split, chance level, interval and known limits. A personal, noncommercial research project; aggregate results only, never raw recordings or per-person scores.

There is no overall ranking: a figure is comparable only with others under the same protocol. Every page states its cohort size and caveats next to the number, and every number is copied from a reviewed download listed below. Each link here is a Markdown copy; drop \`index.md\` for the HTML page. Chinese versions of every page except /data-use/ live under ${origin}/zh/.

## Questions

${line(one('/topics/'), one('/topics/').description)}
${topics.map(p => line(p, p.answerText || p.description)).join('\n')}
${line(one('/jev-style/'), one('/jev-style/').description)}

## Datasets

${[one('/datasets/'), ...by('/datasets/')].map(p => line(p, p.description)).join('\n')}

## Methods

${[one('/methods/'), ...by('/methods/')].map(p => line(p, p.description)).join('\n')}

## Protocols

${[protocolsIndex, ...protocolPages].map(p => line(p, p.description)).join('\n')}

## Data

- [Machine-readable catalog](${origin}/catalog.json): JSON manifest of every served file under \`/data/\` with byte length, SHA-256 checksum, media type, and release id.
${line(api, api.description)}
${apiFiles.join('\n')}

## Cite

- [How to cite](${mdUrl(api)}): cite BCI Report, the release you used and the upstream dataset. The site version is \`${umbrella.version}\` (${umbrella.dateModified}). The Zenodo concept DOI (${umbrella.identifier}) points to the most recent deposit. Use the site's release records and checksums to identify the exact result files. BibTeX key \`${bibKey}\`.
- [CITATION.cff](${citationFile}): the same citation, machine-readable (GitHub's "Cite this repository"), also mirrored at ${origin}/CITATION.cff. Aggregate results CC BY 4.0; the recordings keep their own licences.

## Mirrors

- [Code on GitHub](${repository}): the site, the publication boundary and the review evidence. Code MIT.
- [Dataset mirror on Hugging Face](${mirror}): selected release snapshots in loadable configurations.
- [Release feed](${origin}/releases.xml): Atom, one entry per reviewed release, with every file's SHA-256.
- [BCI Report Explorer](${explorer}): a Hugging Face Space that reads one pinned release of the mirror, shows its results and serves them as MCP tools; every answer names the release.

## Optional

- [Ultra-compact core digest](${origin}/llms-core.txt): under-8-KB index of site scope, core protocol descriptions, and question titles.
- [Compact summary](${origin}/llms-summary.txt): single-fetch digest of all ${topics.length} topic short answers, protocols, citations, and mirrors.
- [Chinese index](${origin}/zh/llms.txt): Chinese-language index of all \`/zh/**/index.md\` pages with Chinese short answers.
- [Chinese compact summary](${origin}/zh/llms-summary.txt): Chinese single-fetch digest of all ${topics.length} topic short answers.
- [Full text](${origin}/llms-full.txt): every English page listed here, as Markdown in one file.
${line(home, home.description)}
${['/benchmark/', '/publications/', '/explore/', '/start/', '/glossary/'].map(one).filter(Boolean).map(p => line(p, p.description)).join('\n')}
${releaseLog.map(p => line(p, p.description)).join('\n')}
${line(one('/data-use/'), one('/data-use/').description)}
`;
writeFileSync(join(dist, 'llms.txt'), llms);

// --- llms-summary.txt: compact single-fetch digest (~20-35 KB) ------------------------------
const summary = `# BCI Report — Compact Evidence Digest

> Public EEG decoding results, plus first fNIRS and intracortical-spiking baselines, each reported with the protocol that produced it: cohort, electrode count, evaluation split, chance level, interval and known limits. No overall ranking: figures are comparable only within the same protocol.

Version: \`${umbrella.version}\` (${umbrella.dateModified}) · Zenodo concept DOI: ${umbrella.identifier}
Full English index: ${origin}/llms.txt · Chinese index: ${origin}/zh/llms.txt · Data catalog: ${origin}/catalog.json

## Topic Short Answers (${topics.length} questions)

${topics.map(p => `### ${p.h1}\nURL: ${p.canonical} (Markdown: ${mdUrl(p)})\n${p.answerText || p.description}`).join('\n\n')}

## Core Protocols (${protocolPages.length})

${protocolPages.map(p => `- [${p.h1}](${mdUrl(p)}): ${p.description}`).join('\n')}

## Key Entry Points

${[
  ['Home & Core Matrix', home],
  ['Run a benchmark', one('/benchmark/')],
  ['Publications & citations', one('/publications/')],
  ['Interactive Explorer', one('/explore/')],
  ['Methods & Frozen Encoders', one('/methods/')],
  ['Datasets & Open Register', one('/datasets/')],
  ['Data API & Downloads', api],
  ['Releases', one('/releases/')],
  ['Data Use & Privacy', one('/data-use/')],
].filter(([, p]) => Boolean(p)).map(([label, p]) => `- [${label}](${mdUrl(p)}): ${p.description}`).join('\n')}
`;
writeFileSync(join(dist, 'llms-summary.txt'), summary);

const trimSnippet = (raw, max = 220) => {
  const s = (raw || '').replace(/\*\*/g, '').replace(/\s+/g, ' ').trim();
  if (s.length <= max) return s;
  const cut = s.slice(0, max - 1);
  const sp = cut.lastIndexOf(' ');
  const trimmed = sp > max * 0.6 ? cut.slice(0, sp) : cut;
  return trimmed.replace(/[\s,.;:，。；：]+$/, '') + '…';
};

// --- llms-core.txt: ultra-compact < 8 KB digest for tight context windows --------------------
const coreDigest = `# BCI Report — Core Digest

> Public EEG decoding results (plus fNIRS & intracortical baselines), each tied to its protocol, cohort size, chance level, descriptive interval, and limits. No overall ranking.

Version: \`${umbrella.version}\` (${umbrella.dateModified}) · DOI: ${umbrella.identifier}
Full index: ${origin}/llms.txt · Summary: ${origin}/llms-summary.txt · Chinese: ${origin}/zh/llms.txt (${origin}/zh/llms-summary.txt) · Catalog: ${origin}/catalog.json

## Core Protocols (${protocolPages.length})
${protocolPages.map(p => `- [${p.h1}](${p.canonical}): ${trimSnippet(p.description, 140)}`).join('\n')}

## Questions (${topics.length})
${topics.map(p => `- [${p.h1}](${p.canonical})`).join('\n')}
`;
writeFileSync(join(dist, 'llms-core.txt'), coreDigest);

// --- /zh/llms.txt: Chinese agent index ------------------------------------------------------
const zhPages = pages.filter(p => p.lang === 'zh-Hans');
const zhBy = prefix => zhPages.filter(p => p.path.startsWith(prefix) && p.path !== prefix).sort((a, b) => a.path.localeCompare(b.path));
const zhOne = path => zhPages.find(p => p.path === path);
const zhHome = zhOne('/zh/');
const zhTopicOrder = topicOrder.map(p => `/zh${p}`);
const zhTopics = zhBy('/zh/topics/').sort((a, b) => zhTopicOrder.indexOf(a.path) - zhTopicOrder.indexOf(b.path));
const zhProtocolOrder = protocolOrder.map(p => `/zh${p}`);
const zhProtocols = zhBy('/zh/protocols/').sort((a, b) => zhProtocolOrder.indexOf(a.path) - zhProtocolOrder.indexOf(b.path));
const zhApi = zhOne('/zh/api/');
const zhLlms = `# BCI Report（中文索引）

> 公开 EEG 解码评测结果（附 fNIRS 与皮层内脉冲基线），每个数字均附其协议：队列人数、通道数、评估划分、随机水平、描述性区间与已知局限。个人非商业研究项目；仅发布聚合结果，不含原始记录、个体分数或总排名。

每个链接均为对应中文页面的 Markdown 副本；去掉 \`index.md\` 即为网页地址。中文精简摘要见 ${origin}/zh/llms-summary.txt，英文总索引见 ${origin}/llms.txt，机读数据目录见 ${origin}/catalog.json。

## 问题与专题

${zhOne('/zh/topics/') ? line(zhOne('/zh/topics/'), zhOne('/zh/topics/').description) : ''}
${zhTopics.map(p => line(p, p.answerText || p.description)).join('\n')}
${zhOne('/zh/jev-style/') ? line(zhOne('/zh/jev-style/'), zhOne('/zh/jev-style/').description) : ''}

## 协议

${[zhOne('/zh/protocols/'), ...zhProtocols].filter(Boolean).map(p => line(p, p.description)).join('\n')}

## 方法

${[zhOne('/zh/methods/'), ...zhBy('/zh/methods/')].filter(Boolean).map(p => line(p, p.description)).join('\n')}

## 数据集

${[zhOne('/zh/datasets/'), ...zhBy('/zh/datasets/')].filter(Boolean).map(p => line(p, p.description)).join('\n')}

## 数据与归档

${zhApi ? line(zhApi, zhApi.description) : ''}
- [机读数据目录](${origin}/catalog.json): 列出 \`/data/\` 下全部可下载文件的体积、SHA-256 校验和、媒体类型与发布编号。
- [CITATION.cff](${origin}/CITATION.cff): 机器可读引用文件（当前版本 \`${umbrella.version}\`，${umbrella.dateModified}，Zenodo 概念 DOI：${umbrella.identifier}）。
${['/zh/', '/zh/benchmark/', '/zh/publications/', '/zh/explore/', '/zh/start/', '/zh/glossary/', '/zh/releases/', '/zh/releases/archive/'].map(zhOne).filter(Boolean).map(p => line(p, p.description)).join('\n')}
`;
mkdirSync(join(dist, 'zh'), { recursive: true });
writeFileSync(join(dist, 'zh', 'llms.txt'), zhLlms);

// --- /zh/llms-summary.txt: Chinese compact single-fetch digest ------------------------------
const zhSummary = `# BCI Report — 中文精简证据摘要

> 公开 EEG 解码评测结果（附 fNIRS 与皮层内脉冲基线），每个数字均附其协议、队列人数、随机水平、描述性区间与已知局限。不设全局总排名，仅在同一协议内横向比较。

版本：\`${umbrella.version}\`（${umbrella.dateModified}） · Zenodo 概念 DOI：${umbrella.identifier}
中文索引：${origin}/zh/llms.txt · 英文索引：${origin}/llms.txt · 机读目录：${origin}/catalog.json

## 专题简答（共 ${zhTopics.length} 个问题）

${zhTopics.map(p => `### ${p.h1}\n网址：${p.canonical}（Markdown：${mdUrl(p)}）\n${p.answerText || p.description}`).join('\n\n')}

## 核心协议（${zhProtocols.length}）

${zhProtocols.map(p => `- [${p.h1}](${mdUrl(p)}): ${p.description}`).join('\n')}
`;
writeFileSync(join(dist, 'zh', 'llms-summary.txt'), zhSummary);

// --- /data/catalog.json & /CITATION.cff -----------------------------------------------------
const dataDir = join(dist, 'data');
if (existsSync(dataDir)) {
  // Reverse index: which built English pages link to each served /data/<file>
  const refsByFile = new Map();
  for (const p of en) {
    for (const m of p.md.matchAll(/\/data\/([A-Za-z0-9._-]+\.(?:json|csv))/g)) {
      const f = m[1];
      if (!refsByFile.has(f)) refsByFile.set(f, new Set());
      refsByFile.get(f).add(p.path);
    }
  }
  const entries = readdirSync(dataDir)
    .filter(name => name !== 'catalog.json' && statSync(join(dataDir, name)).isFile())
    .sort()
    .map(name => {
      const buf = readFileSync(join(dataDir, name));
      const info = apiByFile.get(name);
      return {
        file: name,
        url: `${origin}/data/${name}`,
        format: name.endsWith('.csv') ? 'text/csv' : 'application/json',
        bytes: buf.length,
        sha256: createHash('sha256').update(buf).digest('hex'),
        release: info?.release ?? null,
        description: info?.description ?? null,
        referenced_by: [...(refsByFile.get(name) ?? [])].sort(),
      };
    });
  const catalog = {
    schema_version: 'bci-report-catalog-v1',
    version: umbrella.version,
    date_modified: umbrella.dateModified,
    concept_doi: umbrella.identifier,
    license: 'https://creativecommons.org/licenses/by/4.0/',
    counts: {
      files: entries.length,
      topics: topics.length,
      protocols: protocolPages.length,
      methods: by('/methods/').length,
      datasets: by('/datasets/').length,
    },
    count: entries.length,
    files: entries,
  };
  writeFileSync(join(dist, 'catalog.json'), JSON.stringify(catalog, null, 2) + '\n');
}
const rootCff = fileURLToPath(new URL('../../CITATION.cff', import.meta.url));
if (existsSync(rootCff)) {
  writeFileSync(join(dist, 'CITATION.cff'), readFileSync(rootCff));
}

// --- Static search ES modules (lazy-loaded on Cmd+K / Search click; strict script-src 'self' CSP) ---
const kindOf = p => {
  const cleanPath = p.replace(/^\/zh(?=\/)/, '');
  if (cleanPath.startsWith('/topics/') && cleanPath !== '/topics/') return 'topic';
  if (cleanPath.startsWith('/protocols/') && cleanPath !== '/protocols/') return 'protocol';
  if (cleanPath.startsWith('/methods/') && cleanPath !== '/methods/') return 'method';
  if (cleanPath.startsWith('/datasets/') && cleanPath !== '/datasets/') return 'dataset';
  return 'page';
};
const extractKeywords = md => {
  const seen = new Set();
  const terms = [];
  for (const m of md.matchAll(/^#{2,3}\s+(.+)$/gm)) {
    const t = m[1].replace(/\[([^\]]+)\]\([^)]+\)/g, '$1').replace(/[*`]/g, '').trim();
    const low = t.toLowerCase();
    if (t.length >= 2 && !seen.has(low)) { seen.add(low); terms.push(t); }
  }
  for (const m of md.matchAll(/^\|\s*(?:\[([^\]]+)\]\([^)]+\)|([^|]+?))\s*\|/gm)) {
    const raw = (m[1] || m[2] || '').replace(/[*`]/g, '').trim();
    if (!raw || raw === '---' || raw.length > 60) continue;
    const low = raw.toLowerCase();
    if (!seen.has(low)) { seen.add(low); terms.push(raw); }
    if (terms.length >= 90) break;
  }
  return terms.join(' · ').slice(0, 900);
};
for (const [langCode, list, fname] of [
  ['en', en, 'search-index-en.js'],
  ['zh', zhPages, 'search-index-zh.js'],
]) {
  const items = list.map(p => {
    const kw = extractKeywords(p.md);
    return {
      u: p.path,
      t: p.h1 || p.title,
      k: kindOf(p.path),
      d: trimSnippet(p.answerText || p.description || '', 220),
      ...(kw ? { q: kw } : {}),
    };
  });
  writeFileSync(join(dist, fname), `export default ${JSON.stringify(items)};\n`);
}

// --- llms-full.txt: every English page in one file ------------------------------------------
const full = [home, ...['/benchmark/', '/publications/', '/explore/', '/start/', '/glossary/'].map(one).filter(Boolean), one('/topics/'), ...topics, one('/jev-style/'), one('/datasets/'), ...by('/datasets/'), one('/methods/'), ...by('/methods/'), protocolsIndex, ...protocolPages, api, ...releaseLog, one('/data-use/')]
  .map(p => p.md.trim()).join('\n\n');
writeFileSync(join(dist, 'llms-full.txt'), `# BCI Report — full text\n\n> Every English page of ${origin} as Markdown, in the order of ${origin}/llms.txt.\n\n${full}\n`);

console.log(`agent files: ${pages.length} Markdown copies, llms.txt (${llms.length} bytes), llms-summary.txt (${summary.length} bytes), zh/llms.txt (${zhLlms.length} bytes), llms-full.txt (${full.length} bytes), catalog.json, CITATION.cff; in ${relative(process.cwd(), dist) || '.'}`);
