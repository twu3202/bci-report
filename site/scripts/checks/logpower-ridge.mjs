// The log band-power ridge (5 bands, visible channels) beside the Spectral ridge row (release logpower-ridge-update-20261106,
// owner decisions D38, D41 and D51; areas/beside.md 7.2; plan M5, M13, M41), checked in a built site.
//
//   node scripts/checks/logpower-ridge.mjs <build dir>        (or import { checkLogpowerRidge } and pass the dir)
//
// What it holds, in both languages:
//  1. one section#logpower-ridge on each of the seven protocol pages the export places it on, after #results and the core
//     sections and before #foundation-v9; none on idle or anywhere else;
//  2. every figure of logpower-ridge-update.json is a leaf of it, printed in its format, inside #logpower-ridge on the
//     seven pages or #log-band-power-ridge on /methods/ (16 HTML files) and nowhere else; no E8 section prints a figure of
//     foundation-models-update.json (M41);
//  3. by field: the comparator's level, interval, macro-F1, channels and people; the Spectral ridge row repeated from the
//     results CSV at two decimals; P1 and S1 with their bounds and the reading recomputed from them; S1's row named as
//     the export names it, linked on the page, with its candidate count on the five non-BETA protocols only; the chance
//     flags by the core rule on both rows;
//  4. the caveats the export places, each once per page and only there; the reading rule and the P1 recipe sentence once;
//     the recording-order caveat landing on #recording-order; the reproduction line exactly while the NSP component study
//     is served, linking its third block's anchor, which the build must hold;
//  5. words: the heading is the exact D41 label; "band power" only as "band powers" or the hyphenated "band-power rows"
//     (频带功率 only as 对数频带功率 or 频带功率各行); nothing of the NSP study outside the reproduction line (M13); no claim
//     word (outside "highest" / 最高 in the non-BETA S1 sentence), no chance wording, no version label or update word, no
//     private root or host, nothing blocks_cca.REFUSED_TEXT refuses; no inline script, style or handler; every table
//     has a <thead>;
//  6. English and Chinese print the same figures per section and type the same numbers outside them;
//  7. the Markdown copy carries the heading and every figure in order, on the seven pages and /methods/;
//  8. /methods/#log-band-power-ridge: after #other-evaluated and before #unmeasured; the difference table (thead, three
//     columns, nine rows); the BETA paragraph; caveat 12 with the S2 line (English verbatim, Chinese from
//     logpower-ridge-zh.ts); D1 with exactly its three figures; caveat 10 once; seven links to #logpower-ridge; no entry
//     for the comparator in the other-evaluated list;
//  9. does-pretraining-help: one figure-free pointer in #methods-and-limits linking the methods section, none in
//     #v9-encoders;
// 10. /data-use/#sources-logpower-ridge: the release link, the rights sentence and the not-published list;
// 11. the served export: the exact label, no register row, no refused key, nothing of the NSP study.
import { readFileSync, readdirSync, existsSync, statSync } from 'node:fs';
import { resolve, join, relative } from 'node:path';
import { strict as assert } from 'node:assert';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { stripTypeScriptTypes } from 'node:module';
import vm from 'node:vm';
import { siteString } from '../lib/half-away.mjs';

const FILE = 'logpower-ridge-update.json';
const ANCHOR = 'logpower-ridge', METHODS_ANCHOR = 'log-band-power-ridge';
const LABEL = 'log band-power ridge (5 bands, visible channels)';
const H2 = { en: 'Log band-power ridge (5 bands, visible channels)', zh: '对数频带功率岭回归（5 个频带，可见通道）' };
const READING = { en: { above: 'above', below: 'below', 'not separated': 'not separated' }, zh: { above: '高于', below: '低于', 'not separated': '未分开' } };
const FLAG = { en: { 'at-or-below': 'At or below chance level', 'interval-reaches': 'Interval reaches chance level' }, zh: { 'at-or-below': '不高于随机水平', 'interval-reaches': '区间触及随机水平' } };
const RULE = { en: 'Each difference is this row minus the named row on the same people, with a paired participant bootstrap (10,000 draws)', zh: '每个差值都是本行减去所列的行，在同一批被试上用配对被试 bootstrap（10,000 次抽样）计算' };
const RECIPE = { en: 'so the difference measures the whole recipe', zh: '所以这个差值衡量的是整套做法' };
const HIGHEST = { en: /\bhighest\b/i, zh: /最高/ };
const POINTER = {
  en: 'A log band-power ridge (5 bands, visible channels) sits beside the Spectral ridge row on seven core protocols, with its paired difference from one frozen-encoder row on each: how it is built and where it appears →',
  zh: '对数频带功率岭回归（5 个频带，可见通道）列在七个核心协议的 Spectral ridge 一行旁边，并给出它与每个协议上一行冻结编码器的配对差值：它的做法与所在位置 →',
};
const NSP_BLOCK_A = 'nsp-components-a';
// Words refused in every E8 section (areas/beside.md 2.2, 7.2 item 5). Hosts and roots are spelled in parts, so this file
// carries none of the tokens it refuses.
const NSP_WORDS = /\bnsp\b|stage a\b|iclr|openreview|zuna|eeg-fm-masking/i;
const CLAIMS = { en: /\bbest\b|\bbeats?\b|outperform|\bmatch(?:es)?\b|\bequals\b|as good as|no difference|at chance|near chance|delta power|recommended baseline|improved baseline|\bweak\b|mis-specified/i,
  zh: /最好|最佳|优于|胜过|击败|接近随机|推荐的基线|改进的基线|弱于/ };
const UPDATE_WORDS = /\bv\d+\b|\bupdated\b|\bnew in\b|since \d|\bnewly\b/i;
const HOSTS = new RegExp(['t' + 'rx', 'gal' + '4', 'bci' + '_arena', '\\bt' + 'wu\\b', 'work' + 'station'].join('|'), 'i');
const ROOTS = /\/(?:Users|home|Volumes|mnt|root|private)\//;
const BAND_POWER = { en: /band power(?!s)/i, zh: /(?<!对数)频带功率(?!各行)/ };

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
const isFig = (f, file, fmt, raw) => f && f.file === file && f.fmt === fmt && f.raw === raw && f.text === siteString(raw, fmt);
const dropEnglish = h => { let out = h, m; const re = /<(\w+)\b[^>]*\slang="en"[^>]*>/g;
  while ((m = re.exec(out))) { const end = spanEnd(out, m.index); out = out.slice(0, m.index) + ' ' + out.slice(end); re.lastIndex = m.index; }
  return out; };
const stripFigs = h => h.replace(/<span data-fig="[^"]*"[^>]*>[^<]*<\/span>/g, ' ').replace(/<code>[\s\S]*?<\/code>/g, ' ').replace(/\s(?:id|href|data-[\w-]+|aria-label|class)="[^"]*"/g, '');
const typed = h => [...vis(stripFigs(dropEnglish(h))).replace(/SHA-256/g, ' ').replace(/[A-Za-z]+\d+/g, ' ').matchAll(/\d+(?:[.,]\d+)*/g)].map(m => m[0]).sort();
const htmlFiles = dir => readdirSync(dir).flatMap(f => { const p = join(dir, f); return statSync(p).isDirectory() ? htmlFiles(p) : f.endsWith('.html') ? [p] : []; });
const srcFile = rel => readFileSync(fileURLToPath(new URL(`../../src/data/${rel}`, import.meta.url)), 'utf8');
/** blocks_cca.REFUSED_TEXT, read from its source so no literal of what it refuses is repeated here. */
const refusedText = () => {
  const py = readFileSync(fileURLToPath(new URL('../../../pipeline/publication/ssvep_followups/blocks_cca.py', import.meta.url)), 'utf8');
  const at = py.indexOf('REFUSED_TEXT = re.compile('), body = py.slice(at, py.indexOf('re.IGNORECASE)', at));
  const parts = [...body.matchAll(/r'((?:[^'\\]|\\.)*)'/g)].map(m => m[1]);
  assert.ok(parts.length >= 2, 'blocks_cca.REFUSED_TEXT read');
  return new RegExp(parts.join(''), 'i');
};
/** logpower-ridge-zh.ts, evaluated on its own (it imports nothing). */
const zhMap = () => { const c = {}; vm.runInNewContext(stripTypeScriptTypes(srcFile('logpower-ridge-zh.ts')).replace(/^export /gm, '') + '\nthis.logpowerZh=logpowerZh;', c); return c.logpowerZh; };

/** The checks every E8 surface shares (item 5). `exempt` is HTML cut out before the NSP-name refusal (M13). */
function words(h, lang, where, REFUSED, { exempt = [], highestIn = '' } = {}) {
  let rest = h; for (const x of exempt) rest = rest.split(x).join(' ');
  assert.doesNotMatch(rest, NSP_WORDS, `${where}: nothing of the NSP study outside the reproduction line`);
  const v = vis(h), vr = vis(rest);
  assert.doesNotMatch(v, CLAIMS[lang], `${where}: no claim word`);
  assert.doesNotMatch(lang === 'en' ? v : vis(dropEnglish(h)), lang === 'en' ? /at chance|near chance/i : /接近随机|处于随机水平/, `${where}: no chance wording`);
  const highest = (v.match(new RegExp(HIGHEST[lang].source, 'gi')) || []).length;
  assert.equal(highest, highestIn ? (vis(highestIn).match(new RegExp(HIGHEST[lang].source, 'gi')) || []).length : 0, `${where}: "highest" only in the non-BETA S1 sentence`);
  if (highestIn) assert.equal((vis(highestIn).match(new RegExp(HIGHEST[lang].source, 'gi')) || []).length, 1, `${where}: the S1 sentence says how its row was chosen, once`);
  assert.doesNotMatch(v, UPDATE_WORDS, `${where}: no version label or update word`);
  assert.doesNotMatch(h, HOSTS, `${where}: no host or machine word`);
  assert.doesNotMatch(h, ROOTS, `${where}: no private root`);
  assert.doesNotMatch(vr, REFUSED, `${where}: nothing blocks_cca.REFUSED_TEXT refuses`);
  assert.doesNotMatch(v, BAND_POWER[lang], `${where}: band power named only as log band-power ridge or band powers`);
  assert.doesNotMatch(h, /<script\b|\sstyle="|\son[a-z]+="/i, `${where}: no inline script, style or handler`);
  for (const t of all(h, /<table\b/)) assert.ok(/<thead>/.test(t), `${where}: every table has a <thead>`);
}

export function checkLogpowerRidge(distDir) {
  const DIST = resolve(distDir);
  const read = rel => readFileSync(join(DIST, rel), 'utf8');
  const X = JSON.parse(read(`data/${FILE}`));
  assert.equal(read(`data/${FILE}`), srcFile(FILE), `${FILE}: the served copy is byte-identical to src/data`);
  const MVP = JSON.parse(srcFile('mvp.json'));
  const ZH = zhMap();
  const REFUSED = refusedText();
  const zhOf = en => { assert.ok(ZH[en] !== undefined, `logpower-ridge-zh.ts: the Chinese of "${en.slice(0, 60)}"`); return ZH[en]; };
  const say = (en, lang) => lang === 'en' ? en : zhOf(en);
  const leaves = new Set(); const walk = v => { if (typeof v === 'number') leaves.add(v); else if (v && typeof v === 'object') Object.values(v).forEach(walk); }; walk(X);
  const caveat = Object.fromEntries(X.caveats.map(c => [c.id, c]));
  const nspFile = join(DIST, 'data/nsp-components-update.json');
  const NSP_ON = existsSync(nspFile) && JSON.parse(readFileSync(nspFile, 'utf8')).publication === 'released';
  const PROTOCOLS = X.protocols.map(p => p.id);

  // (11) The served export.
  assert.equal(X.label, LABEL, 'the export carries the exact D41 label');
  assert.ok(X.placement.register_row === false && X.placement.core_matrix_row === false && X.placement.leaderboard === false, 'no register, matrix or leaderboard row');
  assert.deepEqual(X.placement.pages, PROTOCOLS.map(id => `/protocols/${id}/`), 'one section per protocol the export places');
  assert.ok(!PROTOCOLS.includes('idle') && PROTOCOLS.length === 7, 'seven protocols, idle outside');
  const keyPaths = []; const keys = (v, at) => { if (Array.isArray(v)) v.forEach((x, i) => keys(x, `${at}[${i}]`)); else if (v && typeof v === 'object') for (const [k, x] of Object.entries(v)) { keyPaths.push([k, `${at}.${k}`]); keys(x, `${at}.${k}`); } }; keys(X, '$');
  for (const [k, at] of keyPaths) {
    assert.ok(!/^(?:run_facts|code_sha256|internal_only|best_encoder_model|pre_execution_review_sha256_at_run)$/.test(k), `${FILE}: refused key ${at}`);
    assert.ok(k !== 'bridges' || at === '$.audits.bridges', `${FILE}: bridge receipts are refused (${at})`);
    assert.ok(!/(?:^|_)per_|seed_|prediction|feature|subject|host|path|machine|device|seconds|rss/i.test(k), `${FILE}: refused key ${at}`);
    assert.ok(!/fold/i.test(k) || k === 'folds' || k === 'five-fold protocols', `${FILE}: refused key ${at}`);
  }
  assert.doesNotMatch(JSON.stringify(X), NSP_WORDS, `${FILE}: nothing of the NSP study`);
  assert.doesNotMatch(JSON.stringify(X), HOSTS, `${FILE}: no host or machine word`);

  const sections = {}, methodsSections = {};
  let pinned = 0;
  for (const [lang, pfx] of [['en', ''], ['zh', 'zh/']]) {
    const zh = lang === 'zh', stop = zh ? '。' : '.';
    for (const p of X.protocols) {
      const path = `${pfx}protocols/${p.id}/`, where = `${path}#${ANCHOR}`, html = read(`${path}index.html`);
      const main = html.slice(html.indexOf('<main'), html.indexOf('</main>'));
      // (1) One section, in place.
      assert.equal(count(main, `id="${ANCHOR}"`), 1, `${where}: one section`);
      const s = el(main, new RegExp(`<section\\b[^>]*\\sid="${ANCHOR}"`), where);
      (sections[p.id] ??= {})[lang] = s;
      const at = main.indexOf(s), last = Math.max(main.indexOf('id="results"'), main.indexOf('id="core-rows"'), main.indexOf('id="paired-differences"'));
      assert.ok(main.indexOf('id="results"') >= 0 && last < at && at < main.indexOf('id="foundation-v9"'), `${where}: after #results and the core sections, before #foundation-v9`);
      assert.equal(all(s, /<section\b/).length, 1, `${where}: no nested section`);
      assert.ok(/data-release="logpower-ridge-update-20261106"/.test(s.slice(0, s.indexOf('>'))), `${where}: marked with its release`);
      // (5) The heading and the words.
      assert.equal(txt(el(s, /<h2\b/, where)), H2[lang], `${where}: the heading is the D41 label`);
      const s1html = el(s, /<p\b[^>]*data-lp-contrast="S1"/, where);
      const repro = all(s, /<p\b[^>]*data-lp-caveat="reproduction"/);
      words(s, lang, where, REFUSED, { exempt: repro, highestIn: p.comparison_row.candidates ? s1html : '' });
      // (3) The table: the Spectral ridge row, then the comparator.
      const table = el(s, /<table\b/, where);
      assert.ok(/^<table class="fm-results logpower-results">/.test(table) && !/\sdata-row=/.test(table), `${where}: its own table, rows outside data-row`);
      const rows = all(table, /<tr\b[^>]*data-logpower-row=/);
      assert.deepEqual(rows.map(r => r.match(/data-logpower-row="([^"]+)"/)[1]), ['spectral-ridge', 'logpower-ridge'], `${where}: the Spectral ridge row, then the comparator`);
      assert.equal(all(el(table, /<thead>/, where), /<th\b/).length, 6, `${where}: six columns`);
      const t = MVP.tracks.find(x => x.id === p.id), r = t.rows.find(x => x.id === 'spectral-ridge'), chance = t.chanceLevel;
      const flagOf = (y, lo) => y <= chance ? 'at-or-below' : lo <= chance ? 'interval-reaches' : null;
      const results = `${p.id}-results.csv`, c = p.comparator;
      const [ref, lp] = rows.map(figsOf);
      const expectRef = [[results, 'pct2raw', r.y], [results, 'pct2raw', r.interval[0]], [results, 'pct2raw', r.interval[1]], [results, 'num3', r.x], [results, 'count', r.channels], [results, 'count', r.subjects]];
      const expectLp = [[FILE, 'pct2raw', c.percent.balanced_accuracy], [FILE, 'pct2raw', c.percent.interval_95[0]], [FILE, 'pct2raw', c.percent.interval_95[1]], [FILE, 'num3', c.macro_f1], [FILE, 'count', p.channels], [FILE, 'count', p.people]];
      for (const [got, exp, name] of [[ref, expectRef, 'the Spectral ridge row'], [lp, expectLp, 'the comparator']]) {
        assert.equal(got.length, exp.length, `${where}: ${name} prints ${exp.length} figures`);
        exp.forEach((e, i) => { assert.ok(isFig(got[i], ...e), `${where}: ${name}, figure ${i + 1} is ${e.join('|')}`); pinned++; });
      }
      assert.ok(rows[0].includes('<span lang="en">Spectral ridge</span>') && txt(el(rows[1], /<th\b/, where)).startsWith(H2[lang]), `${where}: the rows' names`);
      for (const [row, flag] of [[rows[0], flagOf(r.y, r.interval[0])], [rows[1], flagOf(c.percent.balanced_accuracy, c.percent.interval_95[0])]]) {
        const shown = all(row, /<span class="flag">/).map(txt);
        assert.deepEqual(shown, flag ? [FLAG[lang][flag]] : [], `${where}: the chance flag by the core rule`);
      }
      assert.equal(c.chance_flag, flagOf(c.percent.balanced_accuracy, c.percent.interval_95[0]), `${p.id}: the export's chance flag is the core rule's`);
      // P1 and S1: each difference with its interval and the reading its bounds give.
      const [p1, s1] = p.contrasts;
      const reading = d => d.interval_pp[0] > 0 ? 'above' : d.interval_pp[1] < 0 ? 'below' : 'not separated';
      for (const [d, html1] of [[p1, el(s, /<p\b[^>]*data-lp-contrast="P1"/, where)], [s1, s1html]]) {
        assert.equal(d.reading, reading(d), `${p.id} ${d.id}: the export's reading follows its interval`);
        const f = figsOf(html1);
        const exp = [...(d.id === 'S1' && p.comparison_row.candidates ? [[FILE, 'count', p.comparison_row.candidates]] : []),
          [FILE, 'ppr2', d.difference_pp], [FILE, 'sgr2', d.interval_pp[0]], [FILE, 'sgr2', d.interval_pp[1]]];
        assert.equal(f.length, exp.length, `${where}: ${d.id} prints ${exp.length} figures`);
        exp.forEach((e, i) => { assert.ok(isFig(f[i], ...e), `${where}: ${d.id}, figure ${i + 1} is ${e.join('|')}`); pinned++; });
        assert.equal(txt(el(html1, /<span class="reading">/, where)), READING[lang][d.reading], `${where}: ${d.id} reads ${d.reading}`);
      }
      // S1 names its row as the export does and links it on the page, with no figure of it (M41).
      const link = el(s1html, /<a\b/, where);
      const href = p.comparison_row.file === 'foundation-models-update.json' ? '#foundation-v9' : '#results';
      assert.ok(link.startsWith(`<a href="${href}"`) && txt(link) === p.comparison_row.name, `${where}: S1 names ${p.comparison_row.name} and links ${href}`);
      assert.ok(main.includes(`id="${href.slice(1)}"`), `${where}: S1's link lands on this page`);
      assert.equal(p.comparison_row.candidates === undefined, p.id.startsWith('beta-'), `${p.id}: a candidate count on the non-BETA protocols only`);
      assert.ok(!s.includes('data-fig="foundation-models-update.json|'), `${where}: no figure of the comparison row (M41)`);
      // (4) Caveats, the rule and the recipe sentence, each once on the page and only where they belong.
      assert.equal(count(main, RULE[lang]), 1, `${where}: the reading rule once on the page`);
      assert.equal(count(main, RECIPE[lang]), 1, `${where}: the P1 recipe sentence once on the page`);
      const printed = all(s, /<p\b[^>]*data-lp-caveat=/).map(x => x.match(/data-lp-caveat="([^"]+)"/)[1]);
      const expected = [...p.caveats, ...(NSP_ON && ['mi-rest', 'arithmetic-rest'].includes(p.id) ? ['reproduction'] : [])];
      assert.deepEqual(printed, expected, `${where}: the caveats the export places here${NSP_ON ? ', and the reproduction line' : ''}`);
      for (const id of p.caveats) {
        const words1 = say(caveat[id].text, lang), line = txt(el(s, new RegExp(`<p\\b[^>]*data-lp-caveat="${id}"`), where));
        assert.ok(line.startsWith(words1) || (id === 'recording-order' && line === words1), `${where}: the caveat ${id} in the export's words`);
        assert.equal(count(txt(main), txt(words1)), 1, `${where}: the caveat ${id} once on the page`);
        assert.ok(caveat[id].where.includes(`/protocols/${p.id}/#${ANCHOR}`), `${where}: the export places ${id} here`);
      }
      if (p.caveats.includes('beta-control')) {
        const f = figsOf(el(s, /<p\b[^>]*data-lp-caveat="beta-control"/, where));
        assert.ok(f.length === 1 && isFig(f[0], `${p.id}-protocol.json`, 'pct1raw', chance), `${where}: the BETA control states its chance level from the protocol JSON`);
        pinned++;
      }
      if (p.caveats.includes('recording-order')) {
        assert.ok(el(s, /<p\b[^>]*data-lp-caveat="recording-order"/, where).includes('href="#recording-order"') && main.includes('id="recording-order"'), `${where}: the recording-order caveat lands on #recording-order`);
      }
      for (const line of repro) {
        assert.ok(line.includes(`href="${zh ? '/zh' : ''}/topics/pilot-studies/#${NSP_BLOCK_A}"`) && !line.includes('data-fig') && !/\d/.test(vis(line)), `${where}: the reproduction line links the third block, figure-free`);
        assert.ok(txt(line).startsWith(zh ? '在这些窗口与折上' : 'On these windows and folds this is the same comparator as the third block of'), `${where}: the reproduction line's words`);
      }
      // (7) The Markdown copy: the heading and every figure, in order.
      const md = read(`${path}index.md`);
      let k = md.indexOf(H2[lang]);
      assert.ok(k >= 0, `${path}index.md: the section's heading`);
      for (const f of figsOf(s)) { const j = md.indexOf(f.text, k); assert.ok(j >= 0, `${path}index.md: the figure "${f.text}" after offset ${k}`); k = j + f.text.length; }
    }
    // The NSP study's third block is built while the line links it.
    if (NSP_ON) assert.ok(read(`${pfx}topics/pilot-studies/index.html`).includes(`id="${NSP_BLOCK_A}"`), `${pfx}topics/pilot-studies/: the third block's anchor the reproduction line links`);

    // (8) /methods/#log-band-power-ridge.
    const mpath = `${pfx}methods/`, mwhere = `${mpath}#${METHODS_ANCHOR}`, mh = read(`${mpath}index.html`);
    const mmain = mh.slice(mh.indexOf('<main'), mh.indexOf('</main>'));
    assert.equal(count(mmain, `id="${METHODS_ANCHOR}"`), 1, `${mwhere}: one section`);
    const ms = el(mmain, new RegExp(`<section\\b[^>]*\\sid="${METHODS_ANCHOR}"`), mwhere);
    methodsSections[lang] = ms;
    const mat = mmain.indexOf(ms);
    assert.ok(mmain.indexOf('id="other-evaluated"') >= 0 && mmain.indexOf('id="other-evaluated"') < mat && mat < mmain.indexOf('id="unmeasured"'), `${mwhere}: after #other-evaluated and before #unmeasured`);
    assert.equal(txt(el(ms, /<h2\b/, mwhere)), H2[lang], `${mwhere}: the heading is the D41 label`);
    words(ms, lang, mwhere, REFUSED);
    const dt = el(ms, /<table\b[^>]*class="logpower-differences"/, mwhere);
    assert.equal(all(el(dt, /<thead>/, mwhere), /<th\b/).length, 3, `${mwhere}: the difference table has three columns`);
    assert.equal(all(el(dt, /<tbody>/, mwhere), /<tr\b/).length, X.differences_from_spectral_ridge.core_protocols.length, `${mwhere}: one row per aspect`);
    if (!zh) X.differences_from_spectral_ridge.core_protocols.forEach(a => assert.ok(vis(dt).includes(vis(a.spectral_ridge)) && vis(dt).includes(vis(a.comparator)), `${mwhere}: the aspect ${a.aspect}`));
    const beta = txt(el(ms, /<p\b[^>]*data-lp-methods="beta"/, mwhere));
    assert.ok(zh ? /BETA/.test(beta) && /120/.test(beta) : beta.includes(X.differences_from_spectral_ridge.beta.spectral_ridge) && beta.includes(X.differences_from_spectral_ridge.beta.comparator), `${mwhere}: the BETA paragraph`);
    const alpha = txt(el(ms, /<li\b[^>]*data-lp-methods="alpha"/, mwhere));
    assert.ok(alpha.includes(say(caveat['fixed-alpha'].text, lang)) && alpha.includes(say(X.methods_lines.s2.text, lang)), `${mwhere}: caveat 12 and the S2 line`);
    assert.equal(count(txt(ms), txt(say(X.methods_lines.s2.text, lang))), 1, `${mwhere}: the S2 line once`);
    for (const id of ['fixed-alpha', 'sleep-periodogram']) {
      assert.equal(count(txt(mmain), txt(say(caveat[id].text, lang))), 1, `${mwhere}: the caveat ${id} once`);
      assert.deepEqual(caveat[id].where, [`/methods/#${METHODS_ANCHOR}`], `${id}: a methods caveat`);
    }
    const d1 = el(ms, /<li\b[^>]*data-lp-methods="d1"/, mwhere), d1f = figsOf(d1), D1 = X.methods_lines.d1;
    assert.equal(d1f.length, 3, `${mwhere}: D1 with exactly its three figures`);
    [[FILE, 'ppr2', D1.difference_pp], [FILE, 'sgr2', D1.interval_pp[0]], [FILE, 'sgr2', D1.interval_pp[1]]].forEach((e, i) => { assert.ok(isFig(d1f[i], ...e), `${mwhere}: D1 figure ${i + 1}`); pinned++; });
    assert.ok(txt(d1).startsWith(say(D1.text_before, lang)) && txt(d1).endsWith(say(D1.text_after, lang)), `${mwhere}: D1 in the approved words`);
    assert.equal(figsOf(ms).length, 3, `${mwhere}: D1's figures are the section's only figures`);
    const whereLinks = [...ms.matchAll(/href="((?:\/zh)?\/protocols\/([a-z0-9-]+)\/#logpower-ridge)"/g)].map(m => m[2]);
    assert.deepEqual(whereLinks, PROTOCOLS, `${mwhere}: seven links landing on #logpower-ridge`);
    const other = mmain.slice(mmain.indexOf('id="other-evaluated"'), mat);
    for (const li of all(other, /<li\b/)) assert.doesNotMatch(vis(li), zh ? /对数频带功率/ : /band-power ridge/i, `${mpath}#other-evaluated: no entry for the comparator`);
    {
      const md = read(`${mpath}index.md`); let k = md.indexOf(H2[lang]);
      assert.ok(k >= 0, `${mpath}index.md: the section's heading`);
      for (const f of d1f) { const j = md.indexOf(f.text, k); assert.ok(j >= 0, `${mpath}index.md: the figure "${f.text}"`); k = j + f.text.length; }
    }

    // (9) The does-pretraining-help pointer.
    const tpath = `${pfx}topics/does-pretraining-help/`, th = read(`${tpath}index.html`);
    assert.equal(count(th, 'data-logpower-pointer="true"'), 1, `${tpath}: one pointer`);
    const pointer = el(th, /<p\b[^>]*data-logpower-pointer="true"/, tpath);
    const limits = el(th, /<section\b[^>]*\sid="methods-and-limits"/, tpath);
    assert.ok(limits.includes(pointer), `${tpath}: the pointer is in #methods-and-limits`);
    const v9 = th.search(/<section\b[^>]*\sid="v9-encoders"/);
    assert.ok(v9 < 0 || !el(th, /<section\b[^>]*\sid="v9-encoders"/, tpath).includes('data-logpower-pointer'), `${tpath}: none inside #v9-encoders`);
    assert.ok(!pointer.includes('data-fig') && txt(pointer) === POINTER[lang] && pointer.includes(`href="${zh ? '/zh' : ''}/methods/#${METHODS_ANCHOR}"`), `${tpath}: the pointer's words and link, no figure`);
    words(pointer, lang, tpath, REFUSED);
  }

  // (6) The same figures in both languages, and the same typed numbers outside them.
  const ms = h => figsOf(h).map(f => f.attr).sort();
  for (const [id, s] of [...Object.entries(sections), ['methods', methodsSections]]) {
    assert.deepEqual(ms(s.zh), ms(s.en), `${id}: the Chinese section prints exactly the English section's figures`);
    assert.deepEqual(typed(s.zh), typed(s.en), `${id}: the Chinese section types the same numbers as the English outside its figures`);
  }

  // (2) Every figure of the file is a leaf, printed in its format, inside the sections above and nowhere else.
  let files = 0;
  for (const f of htmlFiles(DIST)) {
    const rel = relative(DIST, f), h = readFileSync(f, 'utf8');
    if (new RegExp(`\\sid="${ANCHOR}"`).test(h)) assert.ok(/^(?:zh\/)?protocols\/[a-z0-9-]+\/index\.html$/.test(rel) && PROTOCOLS.includes(rel.split('/').at(-2)), `${rel}: a #logpower-ridge section outside the seven protocol pages`);
    if (!h.includes(`data-fig="${FILE}|`)) continue;
    files++;
    const m = rel.match(/^(?:zh\/)?(?:protocols\/([a-z0-9-]+)|(methods))\/index\.html$/);
    assert.ok(m && (m[2] || PROTOCOLS.includes(m[1])), `${rel}: a log band-power ridge figure outside its sections`);
    const own = m[2] ? el(h, new RegExp(`<section\\b[^>]*\\sid="${METHODS_ANCHOR}"`), rel) : el(h, new RegExp(`<section\\b[^>]*\\sid="${ANCHOR}"`), rel);
    const mine = figsOf(h).filter(x => x.file === FILE), inside = figsOf(own).filter(x => x.file === FILE);
    assert.equal(mine.length, inside.length, `${rel}: every log band-power ridge figure is inside its section`);
    for (const x of mine) assert.ok(leaves.has(x.raw) && x.text === siteString(x.raw, x.fmt), `${rel}: ${x.attr} is a leaf printed in its format`);
  }
  assert.equal(files, 16, 'log band-power ridge figures in 16 HTML files: seven protocol pages and /methods/, in both languages');

  // (10) /data-use/#sources-logpower-ridge.
  const du = read('data-use/index.html'), ds = el(du, /<section\b[^>]*\sid="sources-logpower-ridge"/, 'data-use');
  const dv = vis(ds);
  assert.ok(ds.includes(`href="/releases/#${X.release_id}"`), 'data-use #sources-logpower-ridge: the release link');
  assert.ok(dv.includes(vis(X.release_record.rights)), 'data-use #sources-logpower-ridge: the rights sentence');
  for (const n of X.not_published) assert.ok(dv.includes(vis(n.charAt(0).toLowerCase() + n.slice(1).replace(/\.$/, ''))), `data-use #sources-logpower-ridge: not published, "${n.slice(0, 40)}"`);
  assert.ok(!ds.includes('data-fig'), 'data-use #sources-logpower-ridge: no figure');
  words(ds, 'en', 'data-use #sources-logpower-ridge', REFUSED);
  return { pinned, figures: Object.values(sections).reduce((n, s) => n + figsOf(s.en).length, 0), nsp: NSP_ON };
}

if (process.argv[1] && import.meta.url === pathToFileURL(resolve(process.argv[1])).href) {
  const dir = process.argv[2];
  if (!dir) { console.error('usage: node scripts/checks/logpower-ridge.mjs <build dir>'); process.exit(2); }
  const { pinned, figures, nsp } = checkLogpowerRidge(dir);
  console.log(`PASS: log band-power ridge (5 bands, visible channels) beside the Spectral ridge row — section #logpower-ridge once on each of the seven protocol pages in both languages, after the core sections and before #foundation-v9, none on idle: ${figures} figures on the English protocol pages, ${pinned} pinned by field (the comparator, the Spectral ridge row repeated at two decimals, P1 and S1 with their readings recomputed, the BETA chance level), every one a leaf of ${FILE} or of the protocol's own files, none of foundation-models-update.json; the caveats placed by the export once each, the recording-order caveat landing on #recording-order${nsp ? ', the reproduction line on motor imagery and arithmetic linking the NSP panel’s third block' : ', no reproduction line while the NSP study is held'}; the same figures and typed numbers in English and Chinese; the Markdown copies in order; /methods/#log-band-power-ridge with its nine aspects, the BETA paragraph, caveats 10 and 12, the S2 line and D1's three figures; the figure-free pointer on does-pretraining-help; the data-use section with its release, rights and not-published list; the export's label, placement and keys.`);
}
