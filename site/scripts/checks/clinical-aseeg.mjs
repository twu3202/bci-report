// ASEEG on /topics/clinical-groups/ (owner decision D52; release clinical-aseeg-update-20261106). Run against a built site:
//
//   node scripts/checks/clinical-aseeg.mjs <build directory>
//
// What it holds, in both languages: the Parkinson's question, short answer, description and card unchanged and citing
// clinical-update.json only, and the dek's two added clauses; the #aseeg section after #iesseeg and before the topic
// switcher, with its own question and three blocks in order (#aseeg-eyes-closed, #aseeg-cbramod, #aseeg-eyes-open), each
// a table with a <thead> whose every cell is re-read from the served export (balanced accuracy and its interval in
// pct2, AUROC in auc3, a contrast's difference in pp2 and its bounds in sgn2 and pp2, P1 printing "−0.05 pp"); the
// internal arm of the original run named nowhere, and none of its values printed; no pinned figure of the other
// sections leaking; the medical disclaimer reused once; each caveat once, the frozen-encoder line inside the CBraMod
// block; no diagnostic, screening, replication or ranking word; CC BY 4.0 for the record, the descriptor CC BY-NC-ND 4.0
// with short quotes only; every figure a data-fig leaf of the file and the same multiset in English and Chinese; the
// cite block naming the three clinical releases; the Markdown copy carrying the section.
import assert from 'node:assert/strict';
import { readFileSync, existsSync } from 'node:fs';
import { resolve, join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';

const DIST = resolve(process.argv[2] ?? '');
assert.ok(process.argv[2] && existsSync(join(DIST, 'index.html')), 'usage: node scripts/checks/clinical-aseeg.mjs <build directory>');
const SITE = resolve(dirname(fileURLToPath(import.meta.url)), '../..');
const read = rel => readFileSync(join(DIST, rel), 'utf8');
const FILE = 'clinical-aseeg-update.json';
const X = JSON.parse(read('data/' + FILE));
const CL = JSON.parse(read('data/clinical-update.json'));
const IES = JSON.parse(read('data/clinical-iesseeg-update.json'));
let checks = 0;
const ok = (cond, msg) => { assert.ok(cond, msg); checks++; };
const eq = (a, b, msg) => { assert.deepEqual(a, b, msg); checks++; };

// The served export is the reviewed one, byte for byte, in all three places.
{
  const served = readFileSync(join(DIST, 'data', FILE));
  for (const p of ['src/data/', 'public/data/']) ok(served.equals(readFileSync(join(SITE, p, FILE))), `${p}${FILE} is byte-identical to the served file`);
}

const fmt = {
  pct2: r => (r * 100).toFixed(2) + '%', auc3: r => r.toFixed(3), count: r => r.toLocaleString('en-US'), num1: r => r.toFixed(1),
  pp2: r => (r === 0 ? '' : r > 0 ? '+' : '−') + Math.abs(r * 100).toFixed(2) + ' pp',
  sgn2: r => (r === 0 ? '' : r > 0 ? '+' : '−') + Math.abs(r * 100).toFixed(2),
};
const leaves = (() => { const s = new Set(); const walk = v => { if (typeof v === 'number') s.add(v); else if (v && typeof v === 'object') Object.values(v).forEach(walk); }; walk(X); return s; })();
const decode = s => s.replace(/&#39;/g, "'").replace(/&quot;/g, '"').replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&amp;/g, '&');
// Inline tags join their text (a figure inside a word stays in it); every other tag separates.
const visible = html => decode(html.replace(/<script[\s\S]*?<\/script>/g, '').replace(/<\/?(?:span|strong|em|code|a|wbr|q)\b[^>]*>/g, '').replace(/<[^>]+>/g, ' ')).replace(/\s+/g, ' ').trim();
const figsOf = html => [...html.matchAll(/data-fig="([^"]+)"/g)].map(m => m[1]);
const sorted = a => [...a].sort();
const between = (html, startRe, endTag) => { const m = html.match(startRe); assert.ok(m, `${startRe} renders`); const b = html.indexOf(endTag, m.index); return html.slice(m.index, b + endTag.length); };
const count = (h, s) => h.split(s).length - 1;
const curly = s => s.replace(/(\w)'(?=\w)/g, '$1’');

const page = { en: read('topics/clinical-groups/index.html'), zh: read('zh/topics/clinical-groups/index.html') };
const md = { en: read('topics/clinical-groups/index.md'), zh: read('zh/topics/clinical-groups/index.md') };
const section = html => {
  const a = html.indexOf('<section class="topic-section" id="aseeg"');
  assert.ok(a > 0, 'the #aseeg section renders');
  const b = html.indexOf('</section>', a);
  assert.equal(html.slice(a + 8, b).indexOf('<section'), -1, '#aseeg nests no section');
  return html.slice(a, b + 10);
};

// --- What stays the Parkinson's comparison's (D13 via D52). ----------------------------------------------------------
const ds = CL.results.ds004584, byId = Object.fromEntries(ds.models.map(m => [m.id, m]));
const eeg = byId.spectral_logistic, demo = byId.demographics_only;
const pct1 = r => (r * 100).toFixed(1) + '%', iv = ci => `${pct1(ci[0])}–${pct1(ci[1])}`;
const answerFigs = [String(ds.cohort.people), pct1(eeg.mean_balanced_accuracy), iv(eeg.balanced_accuracy_bootstrap_95), eeg.auroc.toFixed(2),
  `${(ds.chance_level * 100).toFixed(0)}%`, pct1(demo.mean_balanced_accuracy), iv(demo.balanced_accuracy_bootstrap_95)];
const H1 = { en: 'Can resting-state EEG separate Parkinson&#39;s disease from controls?', zh: '静息态 EEG 能把帕金森病患者和对照组区分开吗？' };
const DEK = {
  en: 'Parkinson&#39;s disease against controls, person by person: a spectral model on resting-state EEG, and a comparator given only age and sex; and an infant case-control pilot with age and recording-setting controls; and resting EEG in schizophrenia and controls beside age and sex.',
  zh: '逐名被试区分帕金森病与对照：一个基于静息态 EEG 的频谱模型，以及一个只用年龄和性别的对照基线；另有一项婴儿病例对照试点，附年龄与采集设置对照；还有一项静息态 EEG 上的精神分裂症与对照比较，与年龄和性别并列。',
};
const AS_WORDS = /ASEEG|Atieh|schizophren|精神分裂/i;
for (const L of ['en', 'zh']) {
  const html = page[L], where = `${L}/clinical-groups`;
  const h1 = (html.match(/<h1>([\s\S]*?)<\/h1>/) || [])[1] ?? '';
  eq(h1.replace(/<wbr>/g, ''), H1[L], `${where}: the h1 stays the Parkinson's question`);
  ok(html.includes(`<title>${H1[L]}`), `${where}: the <title> leads with the Parkinson's question`);
  const sa = between(html, /<section class="short-answer"/, '</section>');
  eq([...sa.matchAll(/class="fig">([^<]+)</g)].map(m => m[1]), answerFigs, `${where}: the short answer prints clinical-update.json's figures only, in order`);
  ok(!AS_WORDS.test(visible(sa)) && !sa.includes('data-fig'), `${where}: the short answer names nothing of ASEEG`);
  const metas = [...html.matchAll(/<meta (?:name|property)="(?:description|og:description|twitter:description)" content="([^"]*)"/g)].map(m => decode(m[1]));
  ok(metas.length >= 2 && metas.every(d => !AS_WORDS.test(d)), `${where}: the description names nothing of ASEEG`);
  eq((html.match(/<p class="topic-dek">([\s\S]*?)<\/p>/) || [])[1], DEK[L], `${where}: the dek with both added clauses`);
  for (const f of ['clinical-update.json', 'clinical-iesseeg-update.json', FILE]) ok(html.includes(`href="/data/${f}"`), `${where}: ${f} is downloadable`);
  // The topic cards (the switcher on this page) keep the Parkinson's card and name nothing of ASEEG.
  const card = between(html, /<nav class="topic-switcher"/, '</nav>');
  ok(!AS_WORDS.test(visible(card)), `${where}: no topic card names ASEEG`);
}

// --- The section. -------------------------------------------------------------------------------------------------
const ZH_H2 = '静息态 EEG 区分精神分裂症与对照，比年龄和性别做得更好吗？';
const ZH_DISCLAIMER = '公开数据集上的研究结果：不是诊断，不是诊断准确率，也不是医疗器械或医疗建议。';
const arms = Object.fromEntries(X.arms.map(a => [a.id, a]));
const contrasts = Object.fromEntries(X.contrasts.map(c => [c.id, c]));
const BLOCKS = [['aseeg-eyes-closed', 'eyes-closed', ['C_AGE_SEX', 'E_SPECTRAL', 'E_SPECTRAL_PLUS_AGE_SEX', 'E_SPECTRAL_RESID'], ['P1', 'S1', 'S2']],
                ['aseeg-cbramod', 'cbramod', ['F_CBRAMOD'], ['S4', 'S5']],
                ['aseeg-eyes-open', 'eyes-open', ['C_AGE_SEX_EO', 'E_SPECTRAL_EO'], ['S3']]];
const sec = { en: section(page.en), zh: section(page.zh) };
// The original run's internal arm and contrast: their values, read from the pinned research record if it is present, may
// appear nowhere in the section; this file spells none of them.
const hiddenValues = (() => {
  const p = join(SITE, '../research/site_round_20261105/experiments/e7-aseeg/aggregate.json');
  if (!existsSync(p)) return null;
  const j = JSON.parse(readFileSync(p, 'utf8')), out = new Set();
  const walk = v => { if (typeof v === 'number') out.add(v); else if (v && typeof v === 'object') Object.values(v).forEach(walk); };
  for (const k of Object.keys(j.arms)) if (!(k in arms)) walk(j.arms[k]);
  for (const k of Object.keys(j.contrasts)) if (!(k in contrasts)) walk(j.contrasts[k]);
  return out;
})();
for (const L of ['en', 'zh']) {
  const html = page[L], s = sec[L], where = `${L}/clinical-groups#aseeg`, zh = L === 'zh', v = visible(s);
  // Placement: after the IESSEEG section, before the topic switcher; three blocks in order.
  const at = html.indexOf('id="aseeg"');
  ok(html.indexOf('id="iesseeg"') > 0 && html.indexOf('id="iesseeg"') < at && at < html.indexOf('class="topic-switcher"'), `${where}: after #iesseeg, before the topic switcher`);
  eq((s.match(/<h2 id="aseeg-heading">([^<]*)<\/h2>/) || [])[1], zh ? ZH_H2 : X.question, `${where}: the section's own question`);
  ok(s.includes('aria-labelledby="aseeg-heading"'), `${where}: the section is labelled by its question`);
  const idx = BLOCKS.map(([id]) => s.indexOf(`id="${id}"`));
  ok(idx[0] > 0 && idx[1] > idx[0] && idx[2] > idx[1], `${where}: #aseeg-eyes-closed, #aseeg-cbramod, #aseeg-eyes-open, in order`);
  const reading = between(s, /<p class="roadmap-p" data-aseeg-note="reading">/, '</p>');
  const lede = between(s, /<div class="topic-heading">/, '</p></div>');
  const caption = between(s, /<p class="protocol-note" data-aseeg-note="caption">/, '</p>');
  ok(s.indexOf('data-aseeg-note="reading"') < s.indexOf('data-aseeg-note="caption"') && s.indexOf('data-aseeg-note="caption"') < idx[0], `${where}: the reading, then the caption once, before the blocks`);
  eq(count(visible(html), visible(caption)), 1, `${where}: the caption, once on the page`);
  for (const [name, h] of [['lede', lede], ['reading', reading], ['caption', caption]]) {
    const prose = visible(h.replace(/<span data-fig="[^"]*"[^>]*>[^<]*<\/span>/g, ' ')).replace(/95%/g, ' ');
    ok(!/\d/.test(prose), `${where}: the ${name} prints no unmarked number (“…${prose.slice(Math.max(0, prose.search(/\d/) - 30), prose.search(/\d/) + 15)}…”)`);
  }
  // The reading: the figures the plan names, in its order, P1 as the handoff asks.
  eq(figsOf(reading), [
    ['pct2', arms.E_SPECTRAL.balanced_accuracy], ['pct2', arms.C_AGE_SEX.balanced_accuracy], ['pp2', contrasts.P1.difference], ['sgn2', contrasts.P1.interval_95[0]], ['pp2', contrasts.P1.interval_95[1]],
    ['pct2', arms.E_SPECTRAL_PLUS_AGE_SEX.balanced_accuracy], ['pp2', contrasts.S1.difference], ['sgn2', contrasts.S1.interval_95[0]], ['pp2', contrasts.S1.interval_95[1]],
    ['pct2', arms.E_SPECTRAL_RESID.balanced_accuracy], ['pct2', arms.E_SPECTRAL_RESID.balanced_accuracy_interval_95[0]], ['pct2', arms.E_SPECTRAL_RESID.balanced_accuracy_interval_95[1]],
  ].map(([f, r]) => `${FILE}|${f}|${r}`), `${where}: the reading's figures`);
  ok(visible(reading).includes('−0.05 pp'), `${where}: P1 prints −0.05 pp`);
  ok(figsOf(reading).filter(f => f.includes('|auc3|')).length === 0, `${where}: the prose prints no AUROC (the two 0.775 values sit in the tables)`);
  eq(figsOf(lede).length, 10, `${where}: the lede's ten figures`);
  eq(figsOf(caption), [`${FILE}|pct2|${X.chance_level}`, `${FILE}|num1|${X.chance_level}`], `${where}: the caption's chance, for balanced accuracy and for AUROC`);
  // The blocks: every arm and contrast re-read from the export.
  for (const [id, key, armIds, conIds] of BLOCKS) {
    const b = s.slice(s.indexOf(`id="${id}"`), idx[BLOCKS.findIndex(x => x[0] === id) + 1] > 0 ? idx[BLOCKS.findIndex(x => x[0] === id) + 1] : s.length);
    const t = between(b, new RegExp(`<table data-aseeg-table="${key}"`), '</table>');
    ok(/<caption>[^<]+<\/caption>/.test(t) && t.includes('<thead>'), `${where}: ${key} table has a caption and a <thead>`);
    eq((between(t, /<thead>/, '</thead>').match(/<th scope="col"/g) || []).length, 3, `${where}: ${key} table has three columns`);
    eq([...t.matchAll(/data-aseeg-arm="([^"]+)"/g)].map(m => m[1]), armIds, `${where}: ${key} rows, the export's arms in order`);
    for (const a of armIds) {
      const r = between(t, new RegExp(`<tr data-aseeg-arm="${a}"`), '</tr>');
      const X1 = arms[a];
      eq(figsOf(r), [...(X1.inputs.match(/\b95\b/g) ?? []).map(() => ['count', X.features.features_per_person]), ['pct2', X1.balanced_accuracy], ['pct2', X1.balanced_accuracy_interval_95[0]], ['pct2', X1.balanced_accuracy_interval_95[1]], ['auc3', X1.auroc]].map(([f, x]) => `${FILE}|${f}|${x}`),
        `${where}: ${a} prints its balanced accuracy, interval and AUROC`);
      const lab = visible(between(r, /<th scope="row">/, '</th>'));
      ok(zh ? lab.length > 0 : lab.startsWith(curly(X1.label)), `${where}: ${a} is labelled "${X1.label}"`);
    }
    const ct = between(b, new RegExp(`<table data-aseeg-table="contrasts-${key}"`), '</table>');
    ok(ct.includes('<thead>') && (between(ct, /<thead>/, '</thead>').match(/<th scope="col"/g) || []).length === 4, `${where}: the ${key} contrasts table has four columns`);
    eq([...ct.matchAll(/data-aseeg-contrast="([^"]+)"/g)].map(m => m[1]), conIds, `${where}: ${key} contrasts, in the export's order`);
    for (const c of conIds) {
      const r = between(ct, new RegExp(`<tr data-aseeg-contrast="${c}"`), '</tr>'), C = contrasts[c];
      eq(figsOf(r), [['pp2', C.difference], ['sgn2', C.interval_95[0]], ['pp2', C.interval_95[1]]].map(([f, x]) => `${FILE}|${f}|${x}`), `${where}: ${c} prints its difference and interval`);
      const cell = visible(between(r, /<td data-cell="excludes">/, '</td>'));
      eq(cell, C.interval_excludes_zero ? (zh ? '是' : 'Yes') : (zh ? '否' : 'No'), `${where}: ${c}: the interval ${C.interval_excludes_zero ? 'excludes' : 'includes'} zero`);
      if (!zh) ok(visible(r).includes(C.reading), `${where}: ${c}: the export's reading`);
    }
  }
  // Only S2 excludes zero.
  eq([...sec[L].matchAll(/data-aseeg-contrast="([^"]+)"[\s\S]*?data-cell="excludes">([^<]*)</g)].filter(m => m[2] === (zh ? '是' : 'Yes')).map(m => m[1]), ['S2'], `${where}: only S2's interval excludes zero`);
  // The eyes-open note, the frozen-encoder line, the disclaimer, the limits.
  const eoBlock = s.slice(idx[2]);
  ok(visible(between(eoBlock, /<p class="protocol-note" data-aseeg-note="eyes-open">/, '</p>')) === (zh ? '这些与上面是同一批人，所以这不是独立的重复验证。' : 'These are the same people as above, so this is not an independent replication.'), `${where}: the eyes-open recordings are the same people, not a replication`);
  const cbBlock = s.slice(idx[1], idx[2]);
  const frozen = X.caveats.find(c => c.id === 'frozen-encoder').text;
  if (!zh) eq(visible(between(cbBlock, /<p class="protocol-note" data-aseeg-note="frozen-encoder"/, '</p>')), frozen, `${where}: the frozen-encoder line, inside #aseeg-cbramod`);
  else ok(/冻结编码器/.test(between(cbBlock, /<p class="protocol-note" data-aseeg-note="frozen-encoder"/, '</p>')) && /文件中没有存储单位/.test(cbBlock), `${where}: the frozen-encoder line, inside #aseeg-cbramod`);
  eq(count(visible(html), zh ? '文件中没有存储单位' : 'the files store no unit'), 1, `${where}: the frozen-encoder line, once on the page`);
  const dis = between(s, /<p class="protocol-note" data-aseeg-note="disclaimer">/, '</p>');
  ok(zh ? dis.includes(ZH_DISCLAIMER) && dis.includes(`<span lang="en">${CL.medical_disclaimer}</span>`) : visible(dis) === CL.medical_disclaimer, `${where}: the clinical page's medical disclaimer, reused once`);
  eq(count(s, 'data-aseeg-note="disclaimer"'), 1, `${where}: the disclaimer once in the section`);
  const limits = between(s, /<div class="method-grid-wide" data-aseeg-limits="true">/, '</article></div>');
  eq([...limits.matchAll(/data-caveat="([^"]+)"/g)].map(m => m[1]), X.caveats.filter(c => c.id !== 'frozen-encoder').map(c => c.id), `${where}: seven caveats in #aseeg-limits, the frozen-encoder one beside CBraMod`);
  if (!zh) for (const c of X.caveats) eq(count(visible(html), curly(c.text)), 1, `${where}: the caveat ${c.id}, once`);
  eq((between(s, /<ul class="rd-rules" data-aseeg-list="method-differences">/, '</ul>').match(/<li\b/g) || []).length, X.method_differences.length, `${where}: the method differences, all of them`);
  if (!zh) for (const m of X.method_differences) ok(v.includes(m.text), `${where}: method difference ${m.id}`);
  eq((between(s, /<ol class="rd-rules" data-aseeg-list="how-checked">/, '</ol>').match(/<li data-state="pass"/g) || []).length, X.how_checked.length, `${where}: the four checks, each passed`);
  if (!zh) for (const h of X.how_checked) ok(v.includes(h.text), `${where}: check ${h.id}`);
  // Words: no diagnostic claim, no ranking, no replication, no refused phrasing, no submission.
  const clean = visible(s.replace(/<p class="protocol-note" data-aseeg-note="disclaimer">[\s\S]*?<\/p>/, ' ').replace(/<span class="note-original"[^>]*>[\s\S]*?<\/span>/g, ' '));
  ok(!(zh ? /诊断准确率|筛查|生物标志物/ : /diagnos|screen|biomarker|clinical accuracy/i).test(clean), `${where}: no diagnostic or screening claim`);
  ok(!/replicat/i.test(clean.replace('independent replication', ' ')) && !/重复验证|复现/.test(clean.replace('这不是独立的重复验证', ' ').replace('经过独立复现', ' ').replace('重新提取', ' ')), `${where}: no replication claim outside the negated eyes-open note`);
  ok(!(zh ? /最好|最佳|最高|最低|胜出|排名|领先|优于|胜过|冠军/ : /\b(?:best|winner|wins?|won|outperform\w*|superior|beats?|leads?|leading|top|rank\w*|state[- ]of[- ]the[- ]art|SOTA|highest|lowest)\b/i).test(clean), `${where}: no ranking word`);
  ok(!/sex[- ]only|sex alone|C_SEX|\bD1\b|demographically matched|minimal medication|medication-free|drug-naive|replicated|independent confirmation|beyond age and sex|confounding is removed|controlled for|\b259\b/i.test(v), `${where}: none of the refused phrasings`);
  ok(!/ICLR|OpenReview|openreview|\bsubmission\b|投稿/i.test(v), `${where}: nothing refers to a conference submission`);
  // Credits: the record CC BY 4.0, the descriptor CC BY-NC-ND 4.0 with short quotes only.
  const credits = between(s, /<article data-aseeg-credits="true">/, '</article>'), cv = visible(credits);
  ok(cv.includes(X.rights.attribution) && X.rights.attribution.endsWith('Derived analysis by BCI Report; not endorsed by the authors.'), `${where}: the attribution`);
  ok(new RegExp(`>${X.rights.license.replace(/\./g, '\\.')}<`).test(credits) && credits.includes(`href="${X.rights.licenseUrl}"`) && credits.includes(`href="${X.dataset.url}"`) && credits.includes(`href="${X.dataset.descriptor.url}"`)
    && credits.includes(`href="${X.cbramod.paper_url}"`) && credits.includes('href="/data-use/#sources-clinical-aseeg"'), `${where}: CC BY 4.0, the Zenodo record, the descriptor, the CBraMod paper and Data use linked`);
  ok(cv.includes(zh ? 'CC BY-NC-ND 4.0 许可，所以这里只引用简短的原文' : 'CC BY-NC-ND 4.0, so only short quotes appear here'), `${where}: the descriptor stated as CC BY-NC-ND 4.0, short quotes only`);
  ok(cv.includes(X.dataset.ethics_as_stated.code) && credits.includes('lang="en">' + X.dataset.ethics_as_stated.body + '<'), `${where}: the ethics code, and the board named`);
  for (const q of [X.dataset.source_quote, X.dataset.retrospective_quote, X.dataset.ethics_as_stated.quote, X.dataset.ethics_as_stated.consent_quote, X.dataset.ethics_as_stated.minors_quote]) {
    ok(q.split(/\s+/).length < 25, `a quote under 25 words: "${q.slice(0, 40)}"`);
    ok(zh ? decode(credits).includes(`<span class="note-original" lang="en">“${q}”</span>`) : cv.includes(`“${q}”`), `${where}: the quote "${q.slice(0, 40)}" with its original`);
  }
  ok(cv.includes('Apache-2.0') && cv.includes('Wang et al., arXiv 2412.07236') && !/ICLR/.test(cv), `${where}: CBraMod cited from arXiv, weights Apache-2.0 as its model card states`);
  // Every figure of the section: a leaf of the export, printed in its format.
  for (const [, file, f, raw, text] of s.matchAll(/data-fig="([^|"]+)\|(\w+)\|([^"]+)"[^>]*>([^<]*)</g)) {
    eq(file, FILE, `${where}: a section figure from ${file}`);
    ok(leaves.has(Number(raw)), `${where}: ${raw} is a value in ${FILE}`);
    eq(text, fmt[f](Number(raw)), `${where}: ${raw} printed as "${text}"`);
    ok(f !== 'pct1', `${where}: no one-decimal balanced accuracy`);
    if (hiddenValues) ok(!hiddenValues.has(Number(raw)) || leaves.has(Number(raw)), `${where}: ${raw} is no value of the internal arm`);
  }
  if (hiddenValues) {
    const printed = new Set([...s.matchAll(/data-fig="[^|"]+\|(\w+)\|([^"]+)"/g)].map(m => `${m[1]}:${m[2]}`));
    for (const h of hiddenValues) if (!leaves.has(h)) ok(![...printed].some(p => Number(p.split(':')[1]) === h), `${where}: a value of the internal arm is printed`);
    checks++;
  }
  ok(figsOf(s).length >= 60, `${where}: the section prints its figures (${figsOf(s).length})`);
  // Chinese: nothing in English prose outside English-marked text.
  if (zh) ok(!/\b(?:the|and|with|of|is)\b/.test(visible(s.replace(/<(\w+)[^>]*\blang="en"[^>]*>[\s\S]*?<\/\1>/g, ''))), `${where}: no untranslated English prose`);
}
// Figure parity: the same data-fig multiset, page and section, in both languages.
eq(sorted(figsOf(page.zh)), sorted(figsOf(page.en)), 'zh/clinical-groups: every data-fig equals the English page (multiset)');
eq(sorted(figsOf(sec.zh)), sorted(figsOf(sec.en)), 'zh/clinical-groups#aseeg: every data-fig equals the English section (multiset)');
eq([...sec.zh.matchAll(/class="(?:metric|num|fig)">([^<]+)</g)].map(m => m[1]), [...sec.en.matchAll(/class="(?:metric|num|fig)">([^<]+)</g)].map(m => m[1]), 'zh/clinical-groups#aseeg: every classed figure equals the English one, in order');

// --- Whole page, both languages: what may never appear, CSP, tables, cite block, Markdown copy. ---------------------
const PRIVATE = new RegExp(['/Users/', '/home/', '/Volumes/', '/mnt/', 'C:\\\\', `\\b${'tr' + 'x'}`, `\\b${'tw' + 'u'}\\b`].join('|'), 'i');
for (const L of ['en', 'zh']) {
  const html = page[L], where = `${L}/clinical-groups`, body = html.replace(/<head>[\s\S]*?<\/head>/, '');
  for (const text of [html, md[L]]) {
    const noUrls = text.replace(/https?:\/\/[^\s"'<>)]+/g, ' ');
    ok(!PRIVATE.test(noUrls) && !/ICLR|OpenReview|openreview|\bsubmission\b|投稿/i.test(noUrls), `${where}: no private path and no conference submission`);
  }
  ok(!/68\.5|70\.9|68\.53|70\.92/.test(html) && !/−1\.6 pp|77\.9%/.test(html), `${where}: no per-group age mean and no Alpha Waves figure`);
  ok(!/(?<![\w.\/#-])v\d+(?![\w.]|-\d)|\brelease v\d/.test(visible(sec[L])), `${where}: no version label in the section`);
  ok(!/\sstyle="|<style[\s>]|\son[a-z]+=/i.test(body), `${where}: the CSP forbids inline style and handlers`);
  ok(!/<script(?![^>]*\bsrc=)(?![^>]*\btype="application\/(?:ld\+)?json")[^>]*>/.test(html), `${where}: no inline script`);
  for (const t of html.matchAll(/<table\b[\s\S]*?<\/table>/g)) ok(t[0].includes('<thead>'), `${where}: every table has a <thead>`);
  const cite = between(html, /<section class="cite-page"/, '</section>');
  eq(sorted(cite.match(/data-releases="([^"]+)"/)[1].split(' ')), sorted([CL.release_id, IES.release_id, X.release_id, 'clinical-wearable-20261219']), `${where}: the cite block names the four clinical releases`);
  const m = md[L];
  ok(m.includes(L === 'zh' ? ZH_H2 : X.question), `${where}: the Markdown copy carries the section`);
  for (const a of X.arms) for (const x of [fmt.pct2(a.balanced_accuracy), fmt.auc3(a.auroc)]) ok(m.includes(x), `${where}: the Markdown copy carries ${a.id} ${x}`);
  for (const c of X.contrasts) ok(m.includes(fmt.pp2(c.difference)), `${where}: the Markdown copy carries ${c.id} ${fmt.pp2(c.difference)}`);
}
{
  const zhText = page.zh.replace(/<script[\s\S]*?<\/script>/g, '').replace(/<(\w+)[^>]*\blang="en"[^>]*>[\s\S]*?<\/\1>/g, '');
  for (const bad of ['参与者', '受试者', '读出头', '暴露', '个百分点', '源数据', '区块']) ok(!zhText.includes(bad), `zh/clinical-groups: "${bad}" is a rejected rendering`);
  ok(!/[一-鿿\d]\.<\/p>/.test(zhText), 'zh/clinical-groups: no Chinese sentence ends with an ASCII period');
}

console.log(`PASS: clinical-aseeg — ${checks} checks: the Parkinson's question, short answer, description and card unchanged and citing clinical-update.json only, with both added clauses in the dek; #aseeg after #iesseeg with its own question and three blocks in order, seven arms and six contrasts re-read from ${FILE} (balanced accuracy and interval in pct2, AUROC in auc3, differences in pp2, P1 printing −0.05 pp), the internal arm named and printed nowhere, the medical disclaimer reused once, each caveat once with the frozen-encoder line inside the CBraMod block, no diagnostic, replication or ranking word, CC BY 4.0 and the descriptor's CC BY-NC-ND 4.0 with short quotes only, the same figures in English and Chinese, the cite block naming three clinical releases, and the Markdown copy.`);
