// The components of Neural State Prediction, tested locally (release nsp-components-update-20261106, owner decisions D36,
// D41 and D63; areas/nsp.md 7.1; plan M7, M13, M31, M34, M43), checked in a built site.
//
//   node scripts/checks/nsp-components.mjs <build dir>        (or import { checkNspComponents } and pass the dir)
//
// What it holds, in both languages and the Markdown copies:
//  1. placement: section#nsp-components after #eegmat-ten-second and before #related, data-panel="nsp-components",
//     data-counted="false" and its release; no nested section; three div[data-nsp-block] in the order c, supplement, a, with
//     their ids;
//  2. every figure in the panel is a leaf of nsp-components-update.json printed in its format, none of that file outside the
//     panel; each table's figures pinned to their cells by field; English and Chinese print the same figures; the Markdown
//     copy carries every figure in order;
//  3. each limitation once on the page, inside its block; EEGMAT's shared line once, linking the NeuroLM panel; the first-
//     audit sentence once, in block 1; "Not run" names the paper's own encoder;
//  4. nothing forbidden in the panel, the pointers, the data-use section, the release entry, the served file or the panel's
//     Markdown: the NSP scope of nsp-guard.mjs (its digests and the NSP plain-word list, never spelled here), "outside the
//     pilot count" and "every leaderboard", the training-framework words, the sign count, the commenter's figure, version
//     labels and update words, claim words outside a negation (the paper's own title excepted), the authors when the
//     pinned arXiv record is on disk, private roots and hosts, and blocks_cca.REFUSED_TEXT;
//  5. credits: the arXiv v1 link and the CC BY-NC-ND link; "MIT-licensed reference code" once, with no link in its line;
//     no URL with "anonymous" or "openreview" in the panel; eeg-fm-masking's two pins equal the export's checkpoints as
//     run; the EEGMAT and ds003810 credits point to #neurolm-credits and #neurorvq-credits with their licence links and
//     dataset pages; the released EEGPT link outside the panel present once and unchanged;
//  6. the comparator line links the log band-power ridge's row on Arithmetic & rest while that export is served, and the
//     panel prints no figure of it;
//  7. the three pointers, one each, figure- and digit-free, in place, each target built, none of their pages citing the
//     NSP release, each Markdown copy keeping its link;
//  8. /data-use/#sources-nsp-components: its release, the rights sentence, every not-published item, a <thead> on every
//     table, the two dataset rows and four part rows, the reference-code row unlinked;
//  9. held (publication "held" or no served file): none of the above exists, and "Neural State Prediction" is on no page;
// 10. no inline style, handler or script in the panel; every table with a <thead>.
import { readFileSync, readdirSync, existsSync, statSync } from 'node:fs';
import { resolve, join, relative } from 'node:path';
import { strict as assert } from 'node:assert';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { siteString } from '../lib/half-away.mjs';
import { EEGPT_LINK, mdStretch, scanJsonNsp, stringFindings } from './nsp-guard.mjs';

const FILE = 'nsp-components-update.json';
const ANCHOR = 'nsp-components';
const BLOCKS = { c: 'nsp-components-c', supplement: 'nsp-components-supplement', a: 'nsp-components-a' };
const RELEASE = 'nsp-components-update-20261106';
const PILOT = 'topics/pilot-studies/';
const CODE_LINE = { en: 'The local model follows the paper’s MIT-licensed reference code.', zh: '本地模型依照论文附带的 MIT 许可参考代码实现。' };
const FIRST_AUDIT = { en: 'The first audit of this block stopped as incomplete', zh: '这一块的第一次审计以“未完成”终止' };
const MONTAGE = { en: 'channels zeroed after preprocessing, not a physical montage', zh: '是在预处理之后把通道置零，不是实际的电极布局' };
const PLACEMENT = { en: 'a panel of its own after the counted pilots', zh: '在计数的试点之后单独成一栏' };
const POINTERS = [
  { which: 'supplement', page: 'topics/does-pretraining-help/', within: 'methods-and-limits', block: BLOCKS.supplement },
  { which: 'masking', page: 'methods/eeg-fm-masking/', within: 'checkpoints', block: BLOCKS.a },
  { which: 'electrodes', page: 'topics/fewer-electrodes/', within: 'methods-and-limits', block: BLOCKS.a },
];
// Refused words, spelled in parts where a scan of the repository would otherwise meet them.
const OUTSIDE = /outside the pilot count|every leaderboard|不计入上面的试点数|任何排行榜/i;
const FRAMEWORK = new RegExp(['\\bD' + 'DP\\b', 'Distributed' + 'DataParallel', '\\bwrap' + 'per\\b', '\\bdis' + 'patch\\b', '\\bgl' + 'oo\\b', '\\.mod' + 'ule\\b'].join('|'), 'i');
const SIGN_COUNT = /\b9\s*(?:positive|of\s*15)|\b5\s*negative|floating[- ]?(?:point\s*)?(?:zero|tie)|9\/5\/1/i;
const STATUS = /\bMedium\b|submission|under review|review status|\baccepted\b|\brejected\b/;
const COMMENTER = /(?<![\d.,])55\s*%|(?<![\d.,])0\.55(?!\d)/;
const BOUNDED = /(?<![0-9A-Za-z.,])1,?076(?![0-9A-Za-z])/;
const VERSION = /(?<![./\w-])v\d+\b/;
const UPDATE_WORDS = /\bupdated\b|\bnew in\b|since \d|\bnewly\b/i;
const MONTHS = /\b(?:January|February|March|April|May|June|July|August|September|October|November|December)\b/;
const CLAIMS = { en: /reproduc|replicat|disprov|falsif|refut|significan|equivalen|de-identif|identity-invariant|shortcut|never released|label cost|acquisition cost|state of the art|\bbest\b|\brank|outperform|\bbeat|superior|\bbetter\b/i,
  zh: /复现|证伪|显著|等效|捷径|最佳|最好|优于|胜过|更好|排名/ };
const NEGATION = { en: /\b(?:not|neither|nor|no|never|nothing|without)\b/i, zh: /不|没有|并非|既不|未/ };
const HOSTS = new RegExp(['t' + 'rx', 'gal' + '4', 'bci' + '_arena', '\\bt' + 'wu\\b', 'work' + 'station'].join('|'), 'i');
const ROOTS = /\/(?:Users|home|Volumes|mnt|root|private)\//;

const decode = s => s.replace(/&#(\d+);/g, (_, d) => String.fromCodePoint(Number(d))).replace(/&#x([0-9a-f]+);/gi, (_, h) => String.fromCodePoint(parseInt(h, 16)))
  .replace(/&quot;/g, '"').replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&amp;/g, '&');
const vis = h => decode(h.replace(/<[^>]+>/g, ' ')).replace(/\s+/g, ' ').trim();
const txt = h => decode(h.replace(/<[^>]+>/g, '')).replace(/\s+/g, ' ').trim();
const spanEnd = (h, at) => {
  const tag = h.slice(at + 1).match(/^\w+/)[0], re = new RegExp(`<${tag}\\b|</${tag}>`, 'g');
  re.lastIndex = at; let d = 0, m;
  while ((m = re.exec(h))) { d += m[0].startsWith('</') ? -1 : 1; if (!d) return m.index + m[0].length; }
  return h.length;
};
const el = (h, sel, where) => { const a = h.search(sel); assert.ok(a >= 0, `${where}: ${sel} renders`); return h.slice(a, spanEnd(h, a)); };
const all = (h, sel) => { const out = []; const re = new RegExp(sel.source, 'g'); let m; while ((m = re.exec(h))) out.push(h.slice(m.index, spanEnd(h, m.index))); return out; };
const count = (h, s) => h.split(s).length - 1;
const figsOf = h => [...h.matchAll(/data-fig="([^|"]+)\|(\w+)\|([^"]+)"[^>]*>([^<]*)</g)].map(m => ({ file: m[1], fmt: m[2], raw: Number(m[3]), text: decode(m[4]), attr: `${m[1]}|${m[2]}|${m[3]}` }));
const htmlFiles = dir => readdirSync(dir).flatMap(f => { const p = join(dir, f); return statSync(p).isDirectory() ? htmlFiles(p) : f.endsWith('.html') ? [p] : []; });
const fromHere = rel => fileURLToPath(new URL(rel, import.meta.url));
const refusedText = () => {
  const py = readFileSync(fromHere('../../../pipeline/publication/ssvep_followups/blocks_cca.py'), 'utf8');
  const at = py.indexOf('REFUSED_TEXT = re.compile('), body = py.slice(at, py.indexOf('re.IGNORECASE)', at));
  const parts = [...body.matchAll(/r'((?:[^'\\]|\\.)*)'/g)].map(m => m[1]);
  assert.ok(parts.length >= 2, 'blocks_cca.REFUSED_TEXT read');
  return new RegExp(parts.join(''), 'i');
};
/** The paper's authors and affiliation, read from the pinned arXiv record when it is on disk (never spelled here). */
function authorWords() {
  const f = fromHere('../../../research/publication_review_20261106/inputs/nsp-components/arxiv-v1.html');
  if (!existsSync(f)) return null;
  const html = readFileSync(f, 'utf8'), block = html.match(/<div class="ltx_authors">([\s\S]*?)<\/div>/);
  if (!block) return null;
  const persons = [...block[1].matchAll(/<span class="ltx_personname">([^<]+)<\/span>/g)].map(m => decode(m[1]).trim());
  return [...new Set(persons.flatMap(p => p.split(/\s+/)).filter(w => w.length >= 2))];
}
/** Each sentence holding a claim word must hold a negation too. */
function claimFree(text, lang) {
  return text.split(lang === 'zh' ? /[。；]/ : /(?<=[.;:])\s+/).every(s => !CLAIMS[lang].test(s) || NEGATION[lang].test(s));
}

export function checkNspComponents(distDir) {
  const DIST = resolve(distDir);
  const read = rel => readFileSync(join(DIST, rel), 'utf8');
  const served = existsSync(join(DIST, `data/${FILE}`));
  const src = JSON.parse(readFileSync(fromHere(`../../src/data/${FILE}`), 'utf8'));
  const released = src.publication === 'released';
  assert.equal(served, released, `${FILE}: served exactly when the export says released`);

  // (9) Held: nothing of it anywhere.
  if (!released) {
    for (const f of htmlFiles(DIST)) {
      const rel = relative(DIST, f), h = readFileSync(f, 'utf8');
      assert.ok(!h.includes(`id="${ANCHOR}"`) && !h.includes('data-nsp-pointer') && !h.includes('id="sources-nsp-components"') && !h.includes(`data-fig="${FILE}|`), `${rel}: nothing of the NSP study while it is held`);
      assert.ok(!/Neural State Prediction/.test(h), `${rel}: no page names Neural State Prediction while the study is held`);
    }
    return { released: false };
  }

  const X = JSON.parse(read(`data/${FILE}`));
  assert.equal(read(`data/${FILE}`), readFileSync(fromHere(`../../src/data/${FILE}`), 'utf8'), `${FILE}: the served copy is byte-identical to src/data`);
  const REFUSED = refusedText(), AUTHORS = authorWords();
  const leaves = new Set(); const walk = v => { if (typeof v === 'number') leaves.add(v); else if (v && typeof v === 'object') Object.values(v).forEach(walk); }; walk(X);
  const TITLE = X.paper.title;
  /** The refused lists on one surface's visible text; `prose` adds claim words and month names. */
  const forbidden = (label, h, lang, { prose = true } = {}) => {
    const v = vis(h).split(TITLE).join(' ');
    // Figures are leaves checked by field; the number rules read the words around them.
    const words = vis(h.replace(/<span data-fig="[^"]*"[^>]*>[^<]*<\/span>/g, ' ')).split(TITLE).join(' ');
    for (const f of stringFindings(v, 'nsp')) assert.fail(`${label}: ${f}`);
    for (const a of [...h.matchAll(/\s(?:title|aria-label|alt)="([^"]*)"/g)]) for (const f of stringFindings(decode(a[1]), 'nsp')) assert.fail(`${label} attribute: ${f}`);
    for (const [re, what] of [[OUTSIDE, 'placement words of another panel'], [FRAMEWORK, 'training-framework words'], [SIGN_COUNT, 'a sign count'], [STATUS, 'a status word'],
      [COMMENTER, 'the commenter’s figure'], [BOUNDED, 'a refused number'], [VERSION, 'a version label'], [UPDATE_WORDS, 'an update word'], [REFUSED, 'blocks_cca.REFUSED_TEXT']])
      assert.doesNotMatch(words, re, `${label}: ${what}`);
    assert.doesNotMatch(h, HOSTS, `${label}: a host or machine word`);
    assert.doesNotMatch(h, ROOTS, `${label}: a private root`);
    if (AUTHORS) for (const w of AUTHORS) assert.ok(!new RegExp(`\\b${w.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')}\\b`).test(v), `${label}: no author of the paper`);
    if (prose) { assert.ok(claimFree(v, lang), `${label}: a claim word outside a negation`); assert.doesNotMatch(v, MONTHS, `${label}: a month name in prose`); }
  };

  // (4) The served file: the NSP scope per string, and the refused lists over every string but the paper's title.
  for (const f of scanJsonNsp(FILE, X)) assert.fail(f);
  const strings = []; const ws = (v, at) => { if (Array.isArray(v)) v.forEach((x, i) => ws(x, `${at}[${i}]`)); else if (v && typeof v === 'object') Object.entries(v).forEach(([k, x]) => ws(x, `${at}.${k}`)); else if (typeof v === 'string') strings.push([at, v]); }; ws(X, '$');
  for (const [at, s] of strings) {
    if (at === '$.paper.title') continue;
    for (const [re, what] of [[FRAMEWORK, 'training-framework words'], [SIGN_COUNT, 'a sign count'], [COMMENTER, 'the commenter’s figure'], [BOUNDED, 'a refused number'], [OUTSIDE, 'placement words of another panel']])
      assert.doesNotMatch(s, re, `${FILE} ${at}: ${what}`);
    assert.doesNotMatch(s, HOSTS, `${FILE} ${at}: a host or machine word`);
  }

  const panels = {};
  let pinned = 0;
  for (const [lang, pfx] of [['en', ''], ['zh', 'zh/']]) {
    const zh = lang === 'zh', path = `${pfx}${PILOT}`, where = `${path}#${ANCHOR}`, html = read(`${path}index.html`);
    const main = html.slice(html.indexOf('<main'), html.indexOf('<section class="cite-page"'));
    // (1) Placement.
    assert.equal(count(main, `id="${ANCHOR}"`), 1, `${where}: one panel`);
    const s = el(main, new RegExp(`<section\\b[^>]*\\sid="${ANCHOR}"`), where);
    panels[lang] = s;
    const at = main.indexOf(s), ten = main.search(/<section\b[^>]*\sid="eegmat-ten-second"/);
    assert.ok(ten >= 0 && ten + el(main, /<section\b[^>]*\sid="eegmat-ten-second"/, where).length <= at && at < main.indexOf('id="related"'), `${where}: after #eegmat-ten-second and before #related`);
    const head = s.slice(0, s.indexOf('>'));
    assert.ok(/data-panel="nsp-components"/.test(head) && /data-counted="false"/.test(head) && head.includes(`data-release="${RELEASE}"`), `${where}: marked as its own uncounted panel with its release`);
    assert.equal(all(s, /<section\b/).length, 1, `${where}: no nested section`);
    const blocks = all(s, /<div class="nsp-block"/);
    assert.deepEqual(blocks.map(b => [b.match(/data-nsp-block="(\w+)"/)[1], b.match(/\sid="([^"]+)"/)[1]]), Object.entries(BLOCKS), `${where}: three blocks in the order c, supplement, a`);
    const B = Object.fromEntries(blocks.map(b => [b.match(/data-nsp-block="(\w+)"/)[1], b]));
    assert.ok(txt(el(s, /<p class="topic-subtitle"/, where)).endsWith(PLACEMENT[lang]), `${where}: the placement said positively`);
    assert.doesNotMatch(vis(s), /\bstage [abc]\b|阶段 ?[ABC]\b/i, `${where}: blocks are numbered, never lettered`);
    // (10) Markup.
    assert.doesNotMatch(s, /<script\b|\sstyle="|\son[a-z]+="/i, `${where}: no inline script, style or handler`);
    for (const t of all(s, /<table\b/)) assert.ok(/<thead>/.test(t) && /<caption>/.test(t), `${where}: every table with a caption and a <thead>`);
    for (const t of all(s, /<div class="topic-table scroll/)) assert.ok(/tabindex="0"/.test(t) && /role="region"/.test(t) && /aria-label="/.test(t), `${where}: every table in a scroll region`);
    // (2) Figures: of the export, leaves, in their formats; pinned by field.
    const figs = figsOf(s);
    assert.ok(figs.length > 0 && figs.every(f => f.file === FILE), `${where}: every figure cites ${FILE}`);
    for (const f of figs) assert.ok(leaves.has(f.raw) && f.text === siteString(f.raw, f.fmt), `${where}: ${f.attr} is a leaf printed in its format`);
    const rowFigs = (table, id) => figsOf(el(table, new RegExp(`<tr\\b[^>]*data-nsp-row="${id.replace(/[×]/g, '.')}"`), where));
    const pin = (got, exp, what) => { assert.equal(got.length, exp.length, `${where}: ${what} prints ${exp.length} figures`); exp.forEach(([fmt, raw], i) => { assert.ok(got[i].fmt === fmt && got[i].raw === raw, `${where}: ${what}, figure ${i + 1} is ${fmt} ${raw}`); pinned++; }); };
    const diff = d => [['ppr2', d.difference_pp], ['sgr2', d.interval_95_pp[0]], ['sgr2', d.interval_95_pp[1]]];
    const T = id => el(s, new RegExp(`<table\\b[^>]*data-nsp-table="${id}"`), where);
    for (const c of X.c.cells) pin(rowFigs(T('c-cells'), c.id), [['pct2raw', c.balanced_accuracy_pct]], `block 1 ${c.id}`);
    for (const c of X.c.probes.cells) pin(rowFigs(T('c-probes'), c.id), [c.target_channel_pct, c.context_channel_pct, c.target_time_pct, c.context_time_pct].map(v => ['pct1raw', v]), `block 1 probes ${c.id}`);
    for (const c of X.c.content_dependence.cells) pin(rowFigs(T('c-drops'), c.id), [['num3', c.native_minus_zero_signal], ['num3', c.native_minus_different_subject]], `block 1 drops ${c.id}`);
    for (const m of [...new Set(X.supplement.curves.map(c => c.model))]) pin(rowFigs(T('supplement-curves'), m), X.supplement.budgets_pct.map(b => ['pct2raw', X.supplement.curves.find(c => c.model === m && c.budget_pct === b).balanced_accuracy_pct]), `block 2 curve ${m}`);
    for (const m of X.c.cells.map(c => c.id)) pin(rowFigs(T('supplement-trained'), m), X.supplement.budgets_pct.flatMap(b => diff(X.supplement.trained_minus_random_init.find(c => c.model === m && c.budget_pct === b))), `block 2 trained minus never trained ${m}`);
    for (const c of X.c.contrasts) pin(rowFigs(T('supplement-mechanism'), c.id), [...[10, 25].flatMap(b => diff(X.supplement.mechanism.find(x => x.id === c.id && x.budget_pct === b))), ...diff(c)], `block 2 mechanism ${c.id}`);
    for (const task of ['eegmat', 'mi']) for (const model of ['mae', 'jepa', 'bandpower'])
      pin(rowFigs(T('a-cells'), `${task}-${model}`), [['clean', null], ['near', 'fixed'], ['near', 'matched'], ['random', 'fixed'], ['random', 'matched']]
        .map(([cond, hd]) => ['pct2raw', X.a.cells.find(c => c.task === task && c.model === model && c.condition === cond && c.head === hd).balanced_accuracy_pct]), `block 3 ${task} ${model}`);
    pin(figsOf(T('a-others')), X.a.contrasts.filter(c => c.role !== 'primary').flatMap(diff), 'block 3, the other contrasts');
    pin(figsOf(el(B.a, /<div class="finding"/, where)).slice(0, 6), X.a.contrasts.filter(c => c.role === 'primary').flatMap(diff), 'block 3, the two prespecified contrasts');
    pin(figsOf(el(B.c, /<div class="finding-copy"/, where)).slice(0, 9), X.c.contrasts.flatMap(diff), 'block 1, the three contrasts');
    // The comparator's figures belong to its own section: none here, and its Arithmetic & rest level is not printed.
    assert.doesNotMatch(vis(s), /56\.76/, `${where}: the log band-power ridge's Arithmetic & rest row is linked, not printed`);
    // (3) Limitations, each once on the page, in its block; the shared line; the first audit; not run.
    for (const [blk, list] of [['c', X.c.limitations], ['supplement', X.supplement.limitations], ['a', X.a.limitations]]) for (const l of list) {
      assert.equal(count(main, `data-nsp-limit="${l.id}"`), 1, `${where}: the limitation ${l.id} once on the page`);
      assert.ok(el(B[blk], new RegExp(`<li\\b[^>]*data-nsp-limit="${l.id}"`), where), `${where}: ${l.id} in its block`);
      if (!zh) assert.ok(txt(el(B[blk], new RegExp(`<li\\b[^>]*data-nsp-limit="${l.id}"`), where)).startsWith(l.text), `${where}: ${l.id} in the export's words`);
    }
    const shared = el(s, /<li\b[^>]*data-nsp-limit="eegmat-order"/, where);
    assert.ok(count(main, 'data-nsp-limit="eegmat-order"') === 1 && shared.includes(`href="${zh ? '/zh' : ''}/${PILOT}#neurolm-eegmat"`) && !/\d/.test(vis(shared)), `${where}: EEGMAT's shared facts once, linking the NeuroLM panel`);
    if (!zh) assert.equal(txt(shared), X.shared_limitations.find(l => l.id === 'eegmat-order').text, `${where}: the shared line in the export's words`);
    assert.equal(count(txt(main), FIRST_AUDIT[lang]), 1, `${where}: the first-audit sentence once`);
    assert.ok(txt(el(B.c, /<p class="citation-note" data-nsp-audit="c"/, where)).includes(FIRST_AUDIT[lang]), `${where}: the first-audit sentence in block 1`);
    const notRun = el(s, /<ul\b[^>]*data-nsp-note="not-run"/, where);
    assert.ok(notRun.includes('data-nsp-not-run="stage-b"') && (zh || txt(notRun).includes(X.not_run.find(x => x.id === 'stage-b').text)), `${where}: "Not run" names the paper's own encoder`);
    // (4) Words.
    forbidden(where, s, lang);
    // (5) Credits.
    const credits = el(s, /<div class="citation-list" id="nsp-components-credits"/, where);
    const paper = el(credits, /<article data-credit="nsp-paper"/, where);
    assert.ok(paper.includes(`href="${X.paper.url}"`) && paper.includes(`href="${X.paper.licence_url}"`) && txt(paper).includes('arXiv:2609.31167v1'), `${where}: the arXiv v1 record and its CC BY-NC-ND licence linked`);
    assert.equal(count(txt(s), CODE_LINE[lang]), 1, `${where}: the reference-code sentence once`);
    const codeP = el(paper, /<p data-nsp-credit="reference-code"/, where);
    assert.ok(txt(codeP) === CODE_LINE[lang] && !/<a\b/.test(codeP), `${where}: the reference-code sentence, with no link`);
    assert.equal(count(s, 'MIT-licensed reference code'), zh ? 0 : 1, `${where}: "MIT-licensed reference code" once`);
    assert.ok(![...s.matchAll(/href="([^"]+)"/g)].some(m => /anonymous|openreview/i.test(m[1])), `${where}: no URL with anonymous or openreview in the panel`);
    const masking = el(credits, /<article data-credit="nsp-eeg-fm-masking"/, where);
    for (const [, v] of Object.entries(X.provenance.checkpoints_as_run)) assert.ok(masking.includes(`<code>${v.revision}</code>`) && masking.includes(`<code>${v.weights_sha256}</code>`), `${where}: eeg-fm-masking's pins as run`);
    for (const [credit, ref, ds] of [['nsp-eegmat', 'neurolm-credits', 'eegmat'], ['nsp-ds003810', 'neurorvq-credits', 'ds003810']]) {
      const a = el(credits, new RegExp(`<article data-credit="${credit}"`), where), r = X.rights.datasets[ds];
      assert.ok(a.includes(`data-credit-ref="${ref}"`) && a.includes(`#${ref}"`) && main.includes(`id="${ref}"`) && a.includes(`href="${r.licenseUrl}"`) && a.includes(`href="${zh ? '/zh' : ''}/datasets/${ds}/"`),
        `${where}: the ${ds} credit points to #${ref}, with its licence and dataset page`);
      assert.ok(existsSync(join(DIST, `datasets/${ds}/index.html`)), `${where}: the ${ds} dataset page is built`);
    }
    // The released EEGPT link, outside the panel, unchanged and once.
    assert.equal(count(html, EEGPT_LINK), 1, `${path}: the released EEGPT link once`);
    assert.ok(!s.includes(EEGPT_LINK), `${path}: the EEGPT link sits outside the panel`);
    // (6) The comparator line.
    const comp = el(B.a, /<li\b[^>]*data-nsp-limit="comparator-recipe"/, where);
    if (existsSync(join(DIST, 'data/logpower-ridge-update.json'))) {
      assert.ok(comp.includes(`href="${zh ? '/zh' : ''}/protocols/arithmetic-rest/#logpower-ridge"`), `${where}: the comparator line links the log band-power ridge's row`);
      assert.ok(read(`${pfx}protocols/arithmetic-rest/index.html`).includes('id="logpower-ridge"'), `${where}: the row it links is built`);
    }
    assert.ok(!s.includes('data-fig="logpower-ridge-update.json|') && !comp.includes('data-fig'), `${where}: no figure of the comparator's file`);
    // (2) The Markdown copy: every figure in order, and the stretch's words.
    const md = read(`${path}index.md`), h2 = txt(el(s, /<h2\b/, where));
    let k = md.indexOf(h2);
    assert.ok(k >= 0, `${path}index.md: the panel's heading`);
    for (const f of figs) { const j = md.indexOf(f.text, k); assert.ok(j >= 0, `${path}index.md: the figure "${f.text}" after offset ${k}`); k = j + f.text.length; }
    const stretch = mdStretch(md, h2);
    assert.ok(stretch, `${path}index.md: the panel's stretch`);
    for (const f of stringFindings(stretch, 'nsp')) assert.fail(`${path}index.md: ${f}`);
    // (7) The pointers.
    for (const p of POINTERS) {
      const ph = read(`${pfx}${p.page}index.html`), at2 = `${pfx}${p.page}`;
      assert.equal(count(ph, 'data-nsp-pointer='), 1, `${at2}: one NSP pointer`);
      const ptr = el(ph, new RegExp(`<p\\b[^>]*data-nsp-pointer="${p.which}"`), at2);
      assert.ok(el(ph, new RegExp(`<section\\b[^>]*\\sid="${p.within}"`), at2).includes(ptr), `${at2}: the pointer inside #${p.within}`);
      assert.ok(ptr.includes(`href="${zh ? '/zh' : ''}/${PILOT}#${p.block}"`) && main.includes(`id="${p.block}"`), `${at2}: the pointer lands on #${p.block}, which is built`);
      assert.ok(!ptr.includes('data-fig') && !/\d/.test(vis(ptr)), `${at2}: the pointer carries no figure and no digit`);
      if (p.which === 'electrodes') assert.ok(txt(ptr).includes(MONTAGE[lang]), `${at2}: the pointer says the channels are zeroed after preprocessing`);
      const cite = ph.slice(ph.indexOf('<section class="cite-page"'));
      assert.ok(!cite.includes(RELEASE), `${at2}: the cite block does not name the NSP release`);
      assert.ok(read(`${pfx}${p.page}index.md`).includes(`${PILOT}#${p.block}`), `${at2}index.md: the pointer's link`);
      forbidden(`${at2} [data-nsp-pointer]`, ptr, lang);
    }
  }
  // (2) The same figures in both languages; none of the file outside the panel.
  assert.deepEqual(figsOf(panels.zh).map(f => f.attr).sort(), figsOf(panels.en).map(f => f.attr).sort(), `${PILOT}#${ANCHOR}: the Chinese panel prints exactly the English panel's figures`);
  for (const f of htmlFiles(DIST)) {
    const rel = relative(DIST, f), h = readFileSync(f, 'utf8');
    if (!h.includes(`data-fig="${FILE}|`)) continue;
    assert.ok(rel === `${PILOT}index.html` || rel === `zh/${PILOT}index.html`, `${rel}: a figure of the NSP study outside its panel`);
    assert.equal(figsOf(h).filter(x => x.file === FILE).length, figsOf(el(h, new RegExp(`<section\\b[^>]*\\sid="${ANCHOR}"`), rel)).length, `${rel}: every NSP figure inside the panel`);
  }

  // (8) /data-use/#sources-nsp-components.
  const du = read('data-use/index.html'), ds = el(du, /<section\b[^>]*\sid="sources-nsp-components"/, 'data-use');
  const dv = vis(ds);
  assert.ok(ds.includes(`href="/releases/#${RELEASE}"`) && dv.includes(vis(X.rights.summary)), 'data-use #sources-nsp-components: its release and the rights sentence');
  assert.ok(dv.startsWith('NSP components: a separate pilot panel A local test of the components of Neural State Prediction (arXiv:2609.31167v1, cited only), in a panel of its own on the pilot-studies page, after the counted pilots'), 'data-use #sources-nsp-components: it opens with the study and its placement');
  for (const n of X.not_published) assert.ok(dv.toLowerCase().includes(vis(n.replace(/\.$/, '')).toLowerCase()), `data-use #sources-nsp-components: not published, "${n.slice(0, 40)}"`);
  for (const t of all(ds, /<table\b/)) assert.ok(/<thead>/.test(t), 'data-use #sources-nsp-components: every table has a <thead>');
  assert.deepEqual(all(ds, /<tr\b[^>]*data-nsp-row=/).map(r => r.match(/data-nsp-row="([^"]+)"/)[1]), ['eegmat', 'ds003810'], 'data-use #sources-nsp-components: the two dataset rows');
  assert.deepEqual(all(ds, /<tr\b[^>]*data-nsp-part=/).map(r => r.match(/data-nsp-part="([^"]+)"/)[1]), ['eeg-fm-masking-weights', 'eeg-fm-masking-code', 'nsp-paper', 'nsp-reference-code'], 'data-use #sources-nsp-components: the four parts');
  const refRow = el(ds, /<tr\b[^>]*data-nsp-part="nsp-reference-code"/, 'data-use');
  assert.ok(txt(refRow).includes('MIT (reference code, not linked)') && !/<a\b/.test(refRow), 'data-use #sources-nsp-components: the reference code, MIT, not linked');
  assert.doesNotMatch(ds, /<script\b|\sstyle="|\son[a-z]+="/i, 'data-use #sources-nsp-components: no inline script, style or handler');
  assert.ok(!ds.includes('data-fig'), 'data-use #sources-nsp-components: no figure');
  forbidden('data-use #sources-nsp-components', ds, 'en');
  // (4) The release entry: the archive's summary and notes, and the index line.
  const arch = read('releases/archive/index.html');
  if (arch.includes(`id="${RELEASE}"`)) {
    const entry = el(arch, new RegExp(`<article\\b[^>]*class="release-entry"[^>]*\\sid="${RELEASE}"`), 'releases/archive/');
    for (const p of all(entry, /<p\b[^>]*class="release-summary"/)) forbidden(`releases/archive/#${RELEASE} summary`, p, 'en', { prose: false });
    const idx = read('releases/index.html');
    if (idx.includes(`id="${RELEASE}"`)) forbidden(`releases/#${RELEASE}`, el(idx, new RegExp(`<li\\b[^>]*\\sid="${RELEASE}"`), 'releases/'), 'en', { prose: false });
  }
  return { released: true, pinned, figures: figsOf(panels.en).length, authors: AUTHORS !== null };
}

if (process.argv[1] && import.meta.url === pathToFileURL(resolve(process.argv[1])).href) {
  const dir = process.argv[2];
  if (!dir) { console.error('usage: node scripts/checks/nsp-components.mjs <build dir>'); process.exit(2); }
  const r = checkNspComponents(dir);
  if (!r.released) console.log('PASS (held): the NSP component study — no panel, pointer, data-use section or figure, and no page names Neural State Prediction.');
  else {
    console.log(`PASS: the components of Neural State Prediction, tested locally — section #${ANCHOR} on /topics/pilot-studies/ in both languages, after #eegmat-ten-second and before #related, its own uncounted panel in three blocks (c, supplement, a): ${r.figures} figures, every one a leaf of ${FILE} and none outside the panel, ${r.pinned} pinned by field; the same figures in English and Chinese and in the Markdown copy, in order; each limitation once in its block, EEGMAT's shared line once linking the NeuroLM panel, the first audit once in block 1, the paper's own encoder under "Not run"; the credits with the arXiv v1 record, the CC BY-NC-ND licence and the reference code credited once without a link; eeg-fm-masking's pins as run; the comparator line linking the log band-power ridge's row and printing none of it; the three pointers in place, figure-free, their targets built; the data-use section with its release, rights, not-published list, dataset and part rows; nothing of the NSP scope, the refused lists or ${r.authors ? 'the authors' : 'the refused lists (the authors are checked by the exporter: the pinned arXiv record is not on disk)'} on any of these surfaces or in the served file.`);
    console.log(`PASS: the released EEGPT link on /topics/pilot-studies/ is present once in each language, outside the NSP panel, unchanged.`);
  }
}
