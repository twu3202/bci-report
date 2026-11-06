// The simulated cap shift on /topics/fewer-electrodes/ (package p-capshift; owner decision D38; release
// electrode-shift-update-20261106). Run against a built site:
//
//   node scripts/checks/electrode-shift.mjs <build directory>
//
// What it holds, in both languages: the served export is byte-identical in src/data, public/data and dist/data;
// #cap-shift sits after #v9-montage and before #methods-and-limits, nests no section, and has the question as its h2;
// the reading's fourteen figures in order; Table 1 (twelve rows: mean, both bounds, reading word, count of people);
// Table 2 (six deployed rows by four, four recalibrated rows by three); the maps; every secondary table inside <details>
// with at least four columns; every figure a data-fig leaf of the export, printed by the one rounding rule (half away
// from zero), with the six exact halves printed as the plan says; no arm interval (so no interval for the original
// filter-bank CCA arm), no per-seed, per-person or flagged-person value, no ranking word, no refused phrase; the only
// Apache-2.0 in the section is the CBraMod line and EEGPT is absent; each caveat once; the same data-fig multiset in
// English and Chinese; the cite block, the Markdown copy and the transfer-map entry (sensor:cap-shift, n = 70, linking
// #cap-shift, no tag) on /, /zh/, /topics/ and /zh/topics/; the original filter-bank CCA equals the core-matrix cell.
import assert from 'node:assert/strict';
import { readFileSync, existsSync, readdirSync } from 'node:fs';
import { resolve, join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';
import { ruleString } from '../lib/half-away.mjs';

const DIST = resolve(process.argv[2] ?? '');
assert.ok(process.argv[2] && existsSync(join(DIST, 'index.html')), 'usage: node scripts/checks/electrode-shift.mjs <build directory>');
const SITE = resolve(dirname(fileURLToPath(import.meta.url)), '../..');
const read = rel => readFileSync(join(DIST, rel), 'utf8');
const FILE = 'electrode-shift-update.json';
const X = JSON.parse(read('data/' + FILE));
let checks = 0;
const ok = (cond, msg) => { assert.ok(cond, msg); checks++; };
const eq = (a, b, msg) => { assert.deepEqual(a, b, msg); checks++; };

// The served export is the reviewed one, byte for byte, in all three places.
{
  const served = readFileSync(join(DIST, 'data', FILE));
  for (const p of ['src/data/', 'public/data/']) ok(served.equals(readFileSync(join(SITE, p, FILE))), `${p}${FILE} is byte-identical to the served file`);
}

const leaves = (() => { const s = new Set(); const walk = v => { if (typeof v === 'number') s.add(v); else if (v && typeof v === 'object') Object.values(v).forEach(walk); }; walk(X); return s; })();
const decode = s => s.replace(/&#39;/g, "'").replace(/&quot;/g, '"').replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&amp;/g, '&');
// Inline tags join their text (a figure inside a word stays in it); every other tag separates.
const visible = html => decode(html.replace(/<script[\s\S]*?<\/script>/g, '').replace(/<\/?(?:span|strong|em|code|a|wbr|q|small)\b[^>]*>/g, '').replace(/<[^>]+>/g, ' ')).replace(/\s+/g, ' ').trim();
const figsOf = html => [...html.matchAll(/data-fig="([^"]+)"/g)].map(m => m[1]);
const figList = html => [...html.matchAll(/data-fig="([^|"]+)\|(\w+)\|([^"]+)"[^>]*>([^<]*)</g)].map(m => ({ file: m[1], fmt: m[2], raw: Number(m[3]), text: m[4] }));
const sorted = a => [...a].sort();
const between = (html, startRe, endTag) => { const m = html.match(startRe); assert.ok(m, `${startRe} renders`); const b = html.indexOf(endTag, m.index); return html.slice(m.index, b + endTag.length); };

// The formatter a bound or a change takes (entities.ts pprFmt, and the second decimal for a bound that would print ±0.0).
const changeFmt = r => Math.abs(r) < 0.05 ? 'ppr2' : 'ppr1';
const boundFmt = (r, last) => Math.abs(r) < 0.05 ? (last ? 'ppr2' : 'sgr2') : (last ? 'ppr1' : 'sgr1');
const printed = (raw, fmt) => ruleString(raw, fmt);

const page = { en: read('topics/fewer-electrodes/index.html'), zh: read('zh/topics/fewer-electrodes/index.html') };
const md = { en: read('topics/fewer-electrodes/index.md'), zh: read('zh/topics/fewer-electrodes/index.md') };
const section = html => {
  const a = html.indexOf('<section class="topic-section" id="cap-shift"');
  assert.ok(a > 0, 'the #cap-shift section renders');
  const b = html.indexOf('</section>', a);
  assert.equal(html.slice(a + 8, b).indexOf('<section'), -1, '#cap-shift nests no section');
  return html.slice(a, b + 10);
};
const sec = { en: section(page.en), zh: section(page.zh) };
const ZH_H2 = '电极帽偏了一个电极位置会怎样？';

const CON = Object.fromEntries(X.contrasts.map(c => [c.id, c]));
const ARM = (m, v, c, w = 2) => X.arms.find(a => a.method === m && a.variant === v && a.condition === c && a.window_s === w);
const NB = ['NB-FORWARD-1', 'NB-LEFT-1', 'NB-RIGHT-1'];
const DEC = ['cca', 'fbcca', 'etrca', 'ridge', 'eegnet', 'cbramod'], RECAL = ['etrca', 'ridge', 'eegnet', 'cbramod'];
const NAMES = { en: { cca: 'CCA', fbcca: 'Filter-bank CCA', etrca: 'eTRCA', ridge: 'Spectral ridge', eegnet: 'EEGNet', cbramod: 'CBraMod' }, zh: { cca: 'CCA', fbcca: '滤波器组 CCA', etrca: 'eTRCA', ridge: 'Spectral ridge', eegnet: 'EEGNet', cbramod: 'CBraMod' } };

for (const L of ['en', 'zh']) {
  const html = page[L], s = sec[L], zh = L === 'zh', where = `${L}/fewer-electrodes#cap-shift`;
  const v = visible(s.replace(/<article data-cap-shift-credits="true">[\s\S]*?<\/article>/, ' ').replace(/<p class="citation-note">[\s\S]*?<\/p>/g, ' '));
  const vAll = visible(s);

  // Placement and the question.
  const ids = ['v9-montage', 'cap-shift', 'methods-and-limits'].map(id => html.indexOf(`id="${id}"`));
  ok(ids.every(i => i > 0) && ids[0] < ids[1] && ids[1] < ids[2], `${where}: after #v9-montage and before #methods-and-limits`);
  eq(visible(between(s, /<h2 id="cap-shift-heading">/, '</h2>')), zh ? ZH_H2 : X.question, `${where}: the h2 is the question`);

  // Every figure: a leaf of the export, printed by the one rule.
  const figs = figList(s);
  for (const f of figs) {
    eq(f.file, FILE, `${where}: a section figure from ${f.file}`);
    ok(leaves.has(f.raw), `${where}: ${f.raw} is a value in ${FILE}`);
    eq(f.text, printed(f.raw, f.fmt), `${where}: ${f.raw} (${f.fmt}) printed as "${f.text}"`);
  }
  ok(figs.length >= 300, `${where}: the section prints its figures (${figs.length})`);

  // The reading: its fourteen figures, in order.
  const reading = figList(between(s, /<p class="roadmap-p" data-cap-shift-note="reading">/, '</p>')).map(f => f.raw);
  const P = id => CON[id].mean_pp;
  const acc = (m, v2, c) => ARM(m, v2, c).accuracy_pct;
  const mm = (m, v2) => { const xs = NB.map(b => acc(m, v2, b)); return [Math.min(...xs), Math.max(...xs)]; };
  eq(reading, [P('P/cca/NB-FORWARD-1'), P('P/fbcca/NB-FORWARD-1'), P('P/cca/NB-LEFT-1'), P('P/fbcca/NB-LEFT-1'), P('P/cca/NB-RIGHT-1'), P('P/fbcca/NB-RIGHT-1'),
    acc('etrca', 'deployed', 'ORIG'), ...mm('etrca', 'deployed'), acc('eegnet', 'deployed', 'ORIG'), ...mm('eegnet', 'deployed'), ...mm('etrca', 'recalibrated')], `${where}: the reading's figures, in order`);
  const prespecified = visible(between(s, /<p class="protocol-note" data-cap-shift-note="prespecified">/, '</p>'));
  ok(/prespecified|预先设定/.test(prespecified), `${where}: the prespecified line`);
  ok(!/pre-registered|预注册/.test(v), `${where}: "prespecified", not "pre-registered"`);

  // Table 1: twelve rows.
  const t1 = between(s, /<table data-cap-shift-table="primary">/, '</table>');
  const rows1 = [...t1.matchAll(/<tr data-cap-shift-row="([^"]+)" data-direction="([^"]+)">([\s\S]*?)<\/tr>/g)];
  eq(rows1.length, 12, `${where}: Table 1 has twelve rows`);
  const WORD = { en: { lower: 'Lower', unresolved: 'Unresolved', higher: 'Higher' }, zh: { lower: '更低', unresolved: '无法判定', higher: '更高' } }[L];
  for (const [, id, direction, body] of rows1) {
    const c = CON[id];
    ok(c && c.role === 'primary', `${where}: ${id} is a primary contrast`);
    eq(direction, c.direction, `${where}: ${id} direction`);
    const cells = [...body.matchAll(/<td data-cell="([^"]+)">([\s\S]*?)<\/td>/g)].map(m => [m[1], m[2]]);
    const cell = k => cells.find(x => x[0] === k)[1];
    const [mean, lo, hi] = figList(cell('change'));
    eq([mean.raw, mean.fmt, lo.raw, lo.fmt, hi.raw, hi.fmt], [c.mean_pp, changeFmt(c.mean_pp), c.interval_pp[0], boundFmt(c.interval_pp[0], false), c.interval_pp[1], boundFmt(c.interval_pp[1], true)], `${where}: ${id} change and bounds`);
    eq(visible(cell('reading')), WORD[c.direction], `${where}: ${id} reading word`);
    eq(figList(cell('losing')).map(f => f.raw), [X.people_counts.primary[id].losing_10pp_or_more_exact], `${where}: ${id} people losing 10 points or more`);
    eq(figList(cell('original')).map(f => f.raw), [ARM(c.decoder, 'deployed', 'ORIG').accuracy_pct], `${where}: ${id} original accuracy`);
    eq(figList(cell('shifted')).map(f => f.raw), [ARM(c.decoder, 'deployed', c.condition).accuracy_pct], `${where}: ${id} shifted accuracy`);
    ok(new RegExp(`<th scope="row">(?:<a [^>]*>)?${NAMES[L][c.decoder]}`).test(body), `${where}: ${id} decoder name`);
  }
  eq(rows1.filter(r => r[3] && CON[r[1]].direction === 'unresolved').map(r => r[1]), ['P/cca/NB-RIGHT-1', 'P/fbcca/NB-RIGHT-1'], `${where}: CCA and filter-bank CCA to the right are unresolved`);
  ok((t1.match(/class="subhead"/g) || []).length === 3, `${where}: Table 1 has three shift subheads`);
  eq(figList(between(t1, /<thead>/, '</thead>')).map(f => f.raw), [X.statistics.primary.interval_level, X.people_counts.threshold_pp, X.people_counts.of], `${where}: Table 1 header figures`);

  // Table 2: accuracies.
  const t2 = between(s, /<table data-cap-shift-table="accuracy">/, '</table>');
  const rows2 = [...t2.matchAll(/<tr data-cap-shift-row="([^"]+)" data-variant="([^"]+)">([\s\S]*?)<\/tr>/g)];
  eq(rows2.map(r => `${r[2]}/${r[1]}`), [...DEC.map(d => `deployed/${d}`), ...RECAL.map(d => `recalibrated/${d}`)], `${where}: Table 2 rows`);
  for (const [, d, variant, body] of rows2) {
    const raws = figList(body).map(f => f.raw);
    const want = variant === 'deployed' ? [acc(d, 'deployed', 'ORIG'), ...NB.map(b => acc(d, 'deployed', b))] : NB.map(b => acc(d, 'recalibrated', b));
    eq(raws, want, `${where}: Table 2 ${variant} ${d}`);
    if (variant === 'recalibrated') ok(/data-cell="original">—<\/td>/.test(body), `${where}: Table 2 recalibrated ${d} has no original cell`);
    for (const f of figList(body)) eq(f.fmt, 'pct1raw', `${where}: Table 2 prints pct1raw`);
  }

  // Maps.
  const maps = [...between(s, /<table data-cap-shift-table="maps">/, '</table>').matchAll(/<tr data-cap-shift-map="([^"]+)">([\s\S]*?)<\/tr>/g)];
  eq(maps.map(m => m[1]), X.neighbour_maps.map(m => m.id), `${where}: three maps`);
  maps.forEach(([, id, body], i) => {
    const m = X.neighbour_maps[i];
    eq(figList(body).map(f => [f.raw, f.fmt]), [[m.sites_kept, 'count'], [m.read_site_displacement_cm.mean, 'cm2']], `${where}: ${id} kept and displacement`);
    ok(visible(body).includes(m.reads.join(' ')), `${where}: ${id} reads ${m.reads.join(' ')}`);
  });

  // Sensitivity and bridges.
  const sens = figList(between(s, /<p class="protocol-note" data-cap-shift-note="sensitivity">/, '</p>'));
  eq(sens.map(f => [f.raw, f.fmt]), [[X.sensitivity.people, 'count'], [X.sensitivity.max_abs_shift_of_primary_means_pp, 'num1']], `${where}: the sensitivity line`);
  eq(sens[1].text, '1.1', `${where}: the largest shift prints as 1.1`);
  const bridges = between(s, /<p class="protocol-note" data-cap-shift-note="bridges">/, '</p>');
  eq(figList(bridges).map(f => f.raw), [X.bridges.cca.original_pct, X.bridges.ridge.original_pct, X.bridges.cbramod.original_pct, X.bridges.fbcca_original_pct, X.bridges.eegnet.three_seed_mean_pct, X.bridges.eegnet.published_one_seed_pct], `${where}: the bridges`);
  ok(bridges.includes(`href="${zh ? '/zh' : ''}/protocols/beta-8ch/#core-rows"`), `${where}: the filter-bank CCA clause links the core rows`);
  ok(/filter-bank CCA \(79\.1%\) equals its|滤波器组 CCA（79\.1%）与其/.test(visible(bridges)), `${where}: filter-bank CCA (79.1%) equals its core-matrix cell`);

  // Secondary results: inside <details>, every table of at least four columns, every figure a leaf, a nominal 95% interval.
  const det = between(s, /<details data-cap-shift="secondary">/, '</details>');
  const secTables = [...det.matchAll(/<table\b[\s\S]*?<\/table>/g)];
  ok(secTables.length === 6, `${where}: six secondary tables (${secTables.length})`);
  for (const t of secTables) ok((between(t[0], /<thead>/, '</thead>').match(/<th\b/g) || []).length >= 4, `${where}: a secondary table has at least four columns`);
  const secRows = [...det.matchAll(/<tr data-cap-shift-row="([^"]+)">([\s\S]*?)<\/tr>/g)];
  for (const [, id, body] of secRows) {
    const fs = figList(body);
    eq(fs.length % 3, 0, `${where}: ${id} prints mean and bounds per cell`);
    for (let i = 0; i < fs.length; i += 3) {
      const cid = id.startsWith('S4-spline') ? `${id}-${[1, 2, 3][i / 3]}cm` : id.startsWith('S1-drop') || id.startsWith('S2-') || id.startsWith('S3-') || id.startsWith('S6-') || id.startsWith('S7-') ? `${id}/${NB[i / 3]}` : id;
      const cc = CON[cid];
      ok(cc && cc.role === 'secondary', `${where}: ${cid} is a secondary contrast`);
      eq([fs[i].raw, fs[i + 1].raw, fs[i + 2].raw], [cc.mean_pp, cc.interval_pp[0], cc.interval_pp[1]], `${where}: ${cid}`);
    }
  }
  eq(secRows.length, 2 + 4 + 4 + 18 + 3 + 2, `${where}: secondary rows`);
  ok(det.includes(`data-fig="${FILE}|pct1|0.95"`), `${where}: the nominal 95% interval`);
  eq(figList(between(det, /<p class="protocol-note" data-cap-shift-note="leave-one-out">/, '</p>')).map(f => f.raw),
    ['cca', 'fbcca', 'etrca', 'ridge', 'eegnet', 'cbramod'].map(d => CON[`S5-loo/${d}`].mean_pp).concat([CON['S5-step-vs-nb/etrca/RIGHT'].mean_pp, CON['S5-step-vs-nb/etrca/LEFT'].mean_pp]), `${where}: the leave-one-out sentence and the step-versus-map figures`);

  // The halves the plan lists, and the rule on every figure of the section.
  for (const h of ['−5.8 pp', '−0.3 pp', '55.3%', '79.3%']) ok(v.includes(h), `${where}: the exact half prints ${h}`);

  // What must not appear.
  const armIntervals = X.arms.flatMap(a => a.interval95_pct);
  const rawsHere = new Set(figs.map(f => f.raw));
  for (const x of armIntervals) ok(!rawsHere.has(x), `${where}: the arm interval value ${x} is not printed`);
  ok(!/\b(?:eegnet_per_seed|people_down_10pp|sensitivity_without_flagged|interval95)/.test(s), `${where}: no refused field name`);
  ok(!/flag[^.。]{0,60}\b(?:25|56|63)\b|\b(?:25|56|63)\b[^.。]{0,60}flag|标出[^。]{0,40}\b(?:25|56|63)\b/.test(v), `${where}: no count near the flagged people`);
  ok(!/pre-registered|keeps its direction|in every direction|no loss|robust|预注册|稳健/i.test(v), `${where}: none of the refused phrases`);
  ok(!(zh ? /最好|最佳|最高|最低|胜出|排名|名列|领先|优于|胜过|冠军/ : /\b(?:best|winner|wins?|won|outperform\w*|superior|beats?|leads?|leading|top|rank\w*|state[- ]of[- ]the[- ]art|SOTA|highest|lowest|strongest|weakest)\b/i).test(v), `${where}: no ranking word`);
  ok(!/\b(?:more|less) (?:robust|sensitive|fragile) than\b|不排名|not ranked|对位置更敏感|方向.{0,6}(?:最|更)(?:好|差)/.test(v), `${where}: no direction ranked against another`);
  ok(!/(?:updated|added|since)\s+\d|\bv\d+\b|版本|更新于/i.test(v), `${where}: no update date or version label`);
  ok(!/ICLR|OpenReview|openreview|submission|投稿/i.test(s), `${where}: nothing about a submission`);

  // Licence: the only Apache-2.0 is the CBraMod line; no EEGPT.
  eq((s.match(/Apache-2\.0/g) || []).length, 1, `${where}: exactly one Apache-2.0`);
  const terms = visible(between(s, /<p data-cap-shift-note="cbramod-terms">/, '</p>'));
  ok(terms.includes('Apache-2.0') && /CBraMod/.test(terms) && (zh ? /官方模型卡/.test(terms) && /不分发/.test(terms) : /as its official model card states; not distributed/.test(terms)), `${where}: the Apache-2.0 sits in the CBraMod line`);
  ok(!/EEGPT/i.test(s), `${where}: no EEGPT in the section`);

  // Copy: each caveat once; the limits grid holds the five; nothing unmarked.
  const limits = between(s, /<div class="method-grid-wide" data-cap-shift-limits="true">/, '</div>');
  eq([...limits.matchAll(/data-caveat="([^"]+)"/g)].map(m => m[1]), ['rigid-shift', 'template-positions', 'conditional-intervals', 'one-dataset', 'baselines'], `${where}: the five limits, each once`);
  for (const id of ['interpolation', 'recalibration-known-shift']) {
    const text = X.caveats.find(c => c.id === id).text;
    if (!zh) eq(s.split(text).length - 1, 1, `${where}: the ${id} caveat, once, as released`);
    else ok(new RegExp(`data-cap-shift-note="${id === 'interpolation' ? 'interpolation' : 'recalibration-known-shift'}"`).test(s), `${where}: the ${id} caveat note`);
  }
  if (!zh) for (const id of ['rigid-shift', 'conditional-intervals', 'baselines']) ok(v.includes(X.caveats.find(c => c.id === id).text), `${where}: the ${id} caveat as released`);
  const prose = visible(s.replace(/<span data-fig="[^"]*"[^>]*>[^<]*<\/span>/g, ' ').replace(/<code>[^<]*<\/code>/g, ' ')
    .replace(/<article data-cap-shift-credits="true">[\s\S]*?<\/article>/, ' ').replace(/<p class="citation-note">(?:Data source:|数据来源：)[\s\S]*?<\/p>/g, ' ').replace(/<span class="channel-list">[^<]*<\/span>/g, ' '))
    .replace(/\b\d+-(?=[a-z])/g, ' ').replace(/\b[A-Za-z]+\d+[A-Za-z]*\b/g, ' ');
  const stray = prose.match(/\d+(?:\.\d+)?/g) ?? [];
  if (!zh) ok(stray.length === 0, `${where}: an unmarked number in the section: “…${prose.slice(Math.max(0, prose.search(/\d/) - 40), prose.search(/\d/) + 20)}…”`);
  else ok(stray.every(x => ['12', '8', '2', '3', '40'].includes(x)), `${where}: an unmarked number in the Chinese: ${stray.join(' ')}`);
  ok(/>CC BY 4\.0 ↗</.test(s) && s.includes(`https://huggingface.co/datasets/${X.rights.dataset.repository}`), `${where}: the BETA rights record`);
  ok(s.includes(X.rights.dataset.attribution), `${where}: the BETA attribution`);
  for (const m of X.rights.methods) ok(s.includes(m), `${where}: credit ${m}`);
  ok(s.includes(`href="/data/${FILE}" download`), `${where}: the data source link`);
}

// Figure parity: the same data-fig multiset, page and section, in both languages.
eq(sorted(figsOf(page.zh)), sorted(figsOf(page.en)), 'zh/fewer-electrodes: every data-fig equals the English page (multiset)');
eq(sorted(figsOf(sec.zh)), sorted(figsOf(sec.en)), 'zh/fewer-electrodes#cap-shift: every data-fig equals the English section (multiset)');

// --- Whole page, both languages: what may never appear, CSP, tables, cite block, Markdown copy, transfer map. -----
const PRIVATE = new RegExp(['/Users/', '/home/', '/Volumes/', '/mnt/', '/root/', '/private/', `\\b${'tr' + 'x'}`, `\\b${'Gal' + '4'}`, `BCI_${'Arena'}`, `\\b${'tw' + 'u'}\\b`].join('|'), 'i');
for (const L of ['en', 'zh']) {
  const html = page[L], where = `${L}/fewer-electrodes`, zh = L === 'zh';
  const body = html.replace(/<head>[\s\S]*?<\/head>/, '');
  for (const text of [html, md[L]]) {
    const noUrls = text.replace(/https?:\/\/[^\s"'<>)]+/g, ' ');
    ok(!/ICLR|OpenReview|openreview|\bsubmission\b|投稿/i.test(noUrls), `${where}: nothing refers to a conference submission`);
    ok(!PRIVATE.test(noUrls), `${where}: no private path or host`);
  }
  ok(!/\sstyle="|<style[\s>]|\son[a-z]+=/i.test(body), `${where}: the CSP forbids inline style and handlers`);
  ok(!/<script(?![^>]*\bsrc=)(?![^>]*\btype="application\/(?:ld\+)?json")[^>]*>/.test(html), `${where}: no inline script`);
  for (const t of html.matchAll(/<table\b[\s\S]*?<\/table>/g)) ok(t[0].includes('<thead>'), `${where}: every table has a <thead>`);
  for (const d of html.matchAll(/<details\b[\s\S]*?<\/details>/g)) for (const t of d[0].matchAll(/<table\b[\s\S]*?<\/table>/g))
    ok((between(t[0], /<thead>/, '</thead>').match(/<th\b/g) || []).length >= 4, `${where}: a table inside <details> has at least four columns`);
  const cite = between(html, /<section class="cite-page"/, '</section>');
  const rel = cite.match(/data-releases="([^"]+)"/)[1].split(' ');
  for (const id of ['evidence-update-20260922', 'foundation-models-update-20261004', 'eegpt-core-update-20261013', X.release_id]) ok(rel.includes(id), `${where}: the cite block names ${id}`);
  // Markdown copy: the h2, the reading and every Table 1 figure.
  const m = md[L];
  ok(m.includes(zh ? ZH_H2 : X.question), `${where}: the Markdown copy carries the question`);
  const readText = visible(between(sec[L], /<p class="roadmap-p" data-cap-shift-note="reading">/, '</p>'));
  ok(m.includes(readText.slice(0, 60)), `${where}: the Markdown copy carries the reading`);
  for (const c of X.contrasts.filter(c => c.role === 'primary'))
    for (const x of [printed(c.mean_pp, changeFmt(c.mean_pp)), printed(ARM(c.decoder, 'deployed', c.condition).accuracy_pct, 'pct1raw')]) ok(m.includes(x), `${where}: the Markdown copy carries ${c.id} ${x}`);
  // Chinese: rejected renderings, the full-stop rule.
  if (zh) {
    const zhText = html.replace(/<script[\s\S]*?<\/script>/g, '').replace(/<(\w+)[^>]*\blang="en"[^>]*>[\s\S]*?<\/\1>/g, '');
    for (const bad of ['参与者', '受试者', '读出头', '暴露', '个百分点', '源数据', '冻结的编码器', '区块']) ok(!sec.zh.replace(/<(\w+)[^>]*\blang="en"[^>]*>[\s\S]*?<\/\1>/g, '').includes(bad), `zh/fewer-electrodes#cap-shift: "${bad}" is a rejected rendering`);
    ok(!/[一-鿿\d]\.<\/p>/.test(sec.zh), 'zh/fewer-electrodes#cap-shift: no Chinese sentence ends with an ASCII period');
    void zhText;
  }
}

// --- The transfer map: sensor:cap-shift with n = 70 on /, /zh/, /topics/ and /zh/topics/. ------------------------
for (const [rel, prefix] of [['index.html', ''], ['zh/index.html', '/zh'], ['topics/index.html', ''], ['zh/topics/index.html', '/zh']]) {
  const html = read(rel);
  const li = html.match(/<li data-map="sensor:cap-shift">([\s\S]*?)<\/li>/);
  ok(li, `${rel}: the transfer map has sensor:cap-shift`);
  ok(li[1].includes(`href="${prefix}/topics/fewer-electrodes/#cap-shift"`), `${rel}: sensor:cap-shift links #cap-shift`);
  eq(figList(li[1]).map(f => [f.file, f.fmt, f.raw]), [[FILE, 'count', 70]], `${rel}: sensor:cap-shift n = 70`);
  ok(!/tmap-tag/.test(li[1]), `${rel}: sensor:cap-shift carries no comparison or with tag`);
  ok(!/data-map="dataset:cross-dataset"/.test(html), `${rel}: the absent cross-dataset entry is gone`);
}

// --- E1 consistency: a served core-matrix release file with beta-8ch filter-bank CCA equals the bridge. -----------
{
  let seen = 0;
  for (const f of readdirSync(join(DIST, 'data')).filter(f => /^core-matrix-.*\.json$/.test(f))) {
    const core = JSON.parse(readFileSync(join(DIST, 'data', f), 'utf8'));
    const row = (core.tracks ?? []).find(t => t.id === 'beta-8ch')?.rows?.find(r => r.method === 'fbcca');
    if (!row) continue;
    seen++;
    eq(row.balanced_accuracy_pct, X.bridges.fbcca_original_pct, `${f}: beta-8ch filter-bank CCA equals the bridge's original-position value`);
  }
  ok(seen >= 1, 'a served core-matrix file carries beta-8ch filter-bank CCA');
}

console.log(`PASS: electrode-shift — ${checks} checks: #cap-shift after #v9-montage with the question as its h2; the reading, twelve primary rows, the accuracy table, the maps and six secondary tables re-read from the export; the exact halves; no arm interval or refused wording; one Apache-2.0 line; each caveat once; matching figures in both languages; cite block, Markdown copy and the transfer-map entry (n = 70); filter-bank CCA equal to its core-matrix cell.`);
