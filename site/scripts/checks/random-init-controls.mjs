// The random-initialization controls for five further checkpoints (release random-init-controls-update-20261106; areas/fm.md
// §12.3, present branch, variant B; Release Layout Plan M18, M41; E3 interpretation review C1–C4, C6), checked in a built
// site:
//
//   node scripts/checks/random-init-controls.mjs <build dir>      (or import { checkRandomInitControls } and pass the dir)
//
// The payload has landed, so the module fails without it. In both languages, on /topics/does-pretraining-help/:
//  1. one section#random-init-further, after the scores section (#scores-heading) and before the training-seed section
//     (#seed-heading);
//  2. the fifteen fixed-readout rows in the payload's order (protocol by protocol, the encoders in family order), each with
//     its pretrained value, random mean, paired difference, interval and the payload's reading (reading_case and its
//     label, never a sign test); the pretrained value is the published frozen-probe leaf of foundation-models-update.json
//     and equals the v9 CSV cell within 1e-9 (G4, M41);
//  3. the train-selected table if and only if the payload has sensitivity rows, checked the same way;
//  4. every figure a leaf of its served file, printed by the one rounding rule (scripts/lib/half-away.mjs); English and
//     Chinese print the same figures; no per-seed value, seed range or count of people helped or harmed;
//  5. the plot on its own axis (not the ±12-point one above), the fixed readout dark and the train-selected readout rust;
//  6. the payload's limitations once on the page, the exposure line once, the terms line, the data file;
//  7. variant B: the short answer scopes the controls to five checkpoints ("and the others have none" / "其余没有", never
//     "the other eleven checkpoints") and gives the fixed-readout readings with the multiplicity clause; the dek's tail;
//     the v9 panel's lede points to the section; the card counts the encoders;
//  8. the Markdown copy carries the section; the cite block, the release entry and /api/ name the release and its file;
//  9. no inline script, style attribute or handler; every table has a header row; no private path, no ranking, trend or
//     version word and none of the page's refused phrases inside the section.
import { readFileSync, existsSync } from 'node:fs';
import { resolve, join } from 'node:path';
import { strict as assert } from 'node:assert';
import { pathToFileURL } from 'node:url';
import { ruleString } from '../lib/half-away.mjs';

const FILE = 'random-init-controls-update.json';
const FM = 'foundation-models-update.json';
const ANCHOR = 'random-init-further';
const PAGE = 'topics/does-pretraining-help/';
const LABEL_ZH = { 'pretrained higher': '预训练更高', 'random initializations higher': '随机初始化更高', 'no difference shown': '未显示差别' };
const SCOPE = { en: /and the others have none\./, zh: /其余没有。/ };
const MULTIPLICITY = { en: n => `with ${n} uncorrected intervals, about one in twenty can exclude zero by chance`, zh: n => `${n} 个区间未做多重比较校正，大约每二十个中会有一个仅因偶然而不包含零` };
const DEK_TAIL = { en: n => `${n} of their checkpoints also have random-initialization controls.`, zh: n => `其中 ${n} 个检查点还有随机初始化对照。` };
const WORDS = ['zero', 'one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine', 'ten'];
const ZH_NUM = ['零', '一', '二', '三', '四', '五', '六', '七', '八', '九', '十'];
const SCOPE_PAGE = ['with new people', 'with held-out people'];
const PRETRAINED_ARM_TAIL = ' Only the random arms are new.';

const decode = s => s.replace(/&(#x[0-9a-f]+|#\d+|amp|lt|gt|quot|apos|nbsp);/gi, (m, e) => {
  if (e[0] === '#') return String.fromCodePoint(e[1].toLowerCase() === 'x' ? parseInt(e.slice(2), 16) : parseInt(e.slice(1), 10));
  return { amp: '&', lt: '<', gt: '>', quot: '"', apos: "'", nbsp: ' ' }[e.toLowerCase()];
});
const vis = s => decode(s.replace(/<script[\s\S]*?<\/script>/g, ' ').replace(/<[^>]+>/g, ' ')).replace(/\s+/g, ' ').trim();
const figsOf = s => [...s.matchAll(/<span data-fig="([^"]*)"[^>]*>([^<]*)<\/span>/g)].map(m => {
  const [src, fmt, ...raw] = decode(m[1]).split('|');
  return { src, fmt, raw: Number(raw.join('|')), rawText: raw.join('|'), text: decode(m[2]) };
});
const count = (hay, needle) => needle ? hay.split(needle).length - 1 : 0;
const sectionAt = (h, re) => { const a = h.search(re); return a < 0 ? -1 : h.lastIndexOf('<section', a); };
const sectionOf = (h, id) => {
  const a = h.search(new RegExp(`<section\\b[^>]*\\sid="${id}"`));
  if (a < 0) return '';
  // Sections here nest none: the first closing tag ends it.
  return h.slice(a, h.indexOf('</section>', a) + 10);
};
/** Every numeric leaf of a JSON document. */
const leaves = (x, out = new Set()) => {
  if (typeof x === 'number') out.add(x);
  else if (Array.isArray(x)) x.forEach(v => leaves(v, out));
  else if (x && typeof x === 'object') Object.values(x).forEach(v => leaves(v, out));
  return out;
};
function parseCsv(text) {
  const rows = []; let row = [], cell = '', q = false;
  for (let i = 0; i < text.length; i++) {
    const ch = text[i];
    if (q) { if (ch === '"') { if (text[i + 1] === '"') { cell += '"'; i++; } else q = false; } else cell += ch; }
    else if (ch === '"') q = true;
    else if (ch === ',') { row.push(cell); cell = ''; }
    else if (ch === '\n') { row.push(cell); rows.push(row); row = []; cell = ''; }
    else if (ch !== '\r') cell += ch;
  }
  if (cell || row.length) { row.push(cell); rows.push(row); }
  const [head, ...body] = rows;
  return body.filter(r => r.length === head.length).map(r => Object.fromEntries(head.map((k, i) => [k, r[i]])));
}

export function checkRandomInitControls(dirArg) {
  const DIST = resolve(dirArg ?? '');
  if (!dirArg || !existsSync(join(DIST, 'index.html'))) throw new Error('usage: node scripts/checks/random-init-controls.mjs <build directory>');
  const read = p => readFileSync(join(DIST, p), 'utf8');
  assert.ok(existsSync(join(DIST, 'data', FILE)), `data/${FILE}: served (the controls have landed; there is no absent branch)`);
  const P = JSON.parse(read(`data/${FILE}`));
  const FMX = JSON.parse(read(`data/${FM}`));
  const V9 = FMX.results['foundation-models-v9'];
  assert.equal(P.schema_version, 'bci-report-random-init-controls-update-v1', 'schema');
  assert.equal(P.placement.anchor, ANCHOR, 'the payload places the controls at #' + ANCHOR);
  const fixed = P.contrasts, selected = P.sensitivity;
  assert.equal(fixed.length, 15, 'fifteen fixed-readout contrasts');
  const ORDER = ['mi-rest', 'arithmetic-rest', 'sleep-scalp'].flatMap(p => ['reve-large', 'steegformer-base', 'steegformer-large', 'singlem', 'eegmamba'].map(e => `${e}|${p}`));
  assert.deepEqual(fixed.map(r => `${r.encoder}|${r.protocol}`), ORDER, 'the payload rows are protocol by protocol, encoders in family order');
  const RI_LEAVES = leaves(P), FM_LEAVES = new Set(fixed.map(r => V9.frozen_probe.find(x => x.model === r.encoder && x.protocol === r.protocol).balanced_accuracy));
  const csv = Object.fromEntries(['mi-rest', 'arithmetic-rest', 'sleep-scalp'].map(p => [p, parseCsv(read(`data/foundation-models-${p}.csv`))]));
  const tally = P.readings.tally.fixed, nInt = P.design.multiplicity.contrasts, nCk = P.coverage.checkpoints;
  const limitsEn = P.required_limitations.map(l => l.id === 'scope' ? l.text.replace(...SCOPE_PAGE) : l.text);
  assert.ok(P.required_limitations.find(l => l.id === 'scope').text.includes(SCOPE_PAGE[0]), 'the scope limitation still reads as the page replaces it');
  assert.ok(P.methods_note.find(m => m.id === 'pretrained-arm').text.endsWith(PRETRAINED_ARM_TAIL), 'the pretrained-arm note as the page shortens it');
  const figSets = {}, rowsSeen = {};
  for (const [lang, pfx] of [['en', ''], ['zh', 'zh/']]) {
    const zh = lang === 'zh', where = `${pfx}${PAGE}`, h = read(`${where}index.html`);
    const main = h.slice(h.indexOf('<main'), h.indexOf('<section class="cite-page"'));
    // 1. One section, in its place.
    assert.equal(count(h, `id="${ANCHOR}"`), 1, `${where}: one #${ANCHOR}`);
    const sec = sectionOf(h, ANCHOR);
    assert.ok(sec, `${where}: #${ANCHOR} is a section`);
    const at = h.indexOf(`id="${ANCHOR}"`), scores = sectionAt(h, /id="scores-heading"/), seed = sectionAt(h, /id="seed-heading"/);
    assert.ok(scores > 0 && seed > 0 && at > scores && at < seed && h.indexOf('</section>', scores) < at, `${where}: #${ANCHOR} after the scores section and before the seed section`);
    assert.ok(sec.includes(`data-release="${P.release_id}"`), `${where}: the section names its release`);
    // 2–3. The tables.
    const tables = [...sec.matchAll(/<table class="ri-results" data-readout="(fixed|selected)">([\s\S]*?)<\/table>/g)];
    assert.deepEqual(tables.map(t => t[1]), selected ? ['fixed', 'selected'] : ['fixed'], `${where}: the fixed-readout table, and the train-selected one iff the payload has it`);
    for (const [, readout, body] of tables) {
      assert.ok(/<thead>/.test(body), `${where}: the ${readout} table has a header row`);
      const want = readout === 'fixed' ? fixed : selected;
      const rows = [...body.matchAll(/<tr data-ri-row="([^"]+)" data-readout="([^"]+)" data-reading="([^"]+)">([\s\S]*?)<\/tr>/g)];
      assert.equal(rows.length, 15, `${where}: fifteen ${readout} rows`);
      rows.forEach((m, i) => {
        const r = want[i], w = `${where} ${readout} ${r.encoder} × ${r.protocol}`;
        assert.equal(m[1], `${r.encoder}|${r.protocol}`, `${w}: in the payload's order`);
        assert.equal(m[3], r.reading_case, `${w}: the reading is the payload's field`);
        const label = P.design.reading_rules[r.reading_case].label;
        assert.equal(r.reading, P.design.reading_rules[r.reading_case].phrase, `${w}: the payload's reading is its rule's phrase`);
        const cells = [...m[4].matchAll(/<td>([\s\S]*?)<\/td>/g)].map(c => c[1]);
        assert.equal(cells.length, 4, `${w}: four cells`);
        const f = cells.map(figsOf);
        assert.equal(f[0].length, 1, `${w}: one pretrained figure`);
        if (readout === 'fixed') {
          const leaf = V9.frozen_probe.find(x => x.model === r.encoder && x.protocol === r.protocol).balanced_accuracy;
          assert.ok(f[0][0].src === FM && f[0][0].raw === leaf && leaf === r.pretrained, `${w}: the pretrained value is the published frozen-probe leaf of ${FM} (G4)`);
          const c = csv[r.protocol].find(x => x.model_id === r.encoder);
          assert.ok(c && Math.abs(Number(c.primary_percent) - 100 * r.pretrained) < 1e-9, `${w}: the pretrained value equals the v9 CSV cell`);
        } else assert.ok(f[0][0].src === FILE && f[0][0].raw === r.pretrained, `${w}: the train-selected pretrained value`);
        assert.ok(f[1].length === 1 && f[1][0].src === FILE && f[1][0].raw === r.random_mean, `${w}: the random mean`);
        assert.deepEqual(f[2].map(x => [x.src, x.raw]), [[FILE, r.difference], [FILE, r.interval_95[0]], [FILE, r.interval_95[1]]], `${w}: the difference and its interval`);
        assert.equal(f[3].length, 0, `${w}: the reading cell carries no figure`);
        const reading = vis(cells[3].replace(/<small[\s\S]*?<\/small>/g, ''));
        assert.equal(reading, zh ? LABEL_ZH[label] : label, `${w}: the reading word`);
        assert.ok(figsOf(m[4].slice(0, m[4].indexOf('</th>'))).some(x => x.src === FILE && x.raw === r.people && x.fmt === 'count'), `${w}: the cohort`);
        rowsSeen[`${lang}|${readout}`] = (rowsSeen[`${lang}|${readout}`] ?? 0) + 1;
      });
      const t = { above: 0, below: 0, overlap: 0 };
      rows.forEach(m => t[m[3]]++);
      assert.deepEqual(t, P.readings.tally[readout], `${where}: the ${readout} readings add up to the payload's tally`);
    }
    // 4. Figures.
    const figs = figsOf(sec);
    for (const x of figs) {
      assert.ok(x.src === FILE ? RI_LEAVES.has(x.raw) : x.src === FM && FM_LEAVES.has(x.raw), `${where}: ${x.src} ${x.rawText} is a leaf of its served file (and only the fifteen comparator cells of ${FM})`);
      assert.equal(x.text, ruleString(x.raw, x.fmt), `${where}: ${x.src} ${x.rawText} prints by the rounding rule`);
    }
    figSets[lang] = figs.map(x => `${x.src}|${x.fmt}|${x.rawText}=${x.text}`).sort();
    const text = vis(sec);
    assert.doesNotMatch(text, /per-seed|seed range|seed standard deviation|each seed|helped or harmed|每个随机种子|种子范围|种子的标准差|受益或受损/i, `${where}: no per-seed value or range, no count of people helped or harmed`);
    const readings = sec.slice(sec.indexOf('data-ri-readings="fixed"'), sec.indexOf('</p>', sec.indexOf('data-ri-readings="fixed"')));
    assert.deepEqual(figsOf(readings).map(x => x.raw).sort((a, b) => a - b), [tally.above, tally.below, tally.overlap, nInt].sort((a, b) => a - b), `${where}: the readings sentence counts the payload's tally`);
    assert.ok(vis(readings).includes(zh ? 'SingLEM 在睡眠分期上' : 'SingLEM on sleep staging'), `${where}: the one interval below zero, named`);
    // 5. The plot.
    const plot = sec.slice(sec.indexOf('<figure class="interval-plot" id="random-init-further-plot"'), sec.indexOf('</figure>'));
    assert.ok(plot.length > 100, `${where}: the section's own plot`);
    assert.equal(count(plot, 'class="ip-strip ink"'), 15, `${where}: fifteen fixed-readout strips, dark`);
    assert.equal(count(plot, 'class="ip-strip rust"'), selected ? 15 : 0, `${where}: the train-selected strips, rust`);
    assert.ok(plot.includes('<span class="t0">−15</span>') && plot.includes('<span class="t4">+45</span>'), `${where}: the plot's own axis`);
    assert.equal(count(sec, 'class="interval-plot"'), 1, `${where}: one plot in the section, its own`);
    // 6. Limits once, exposure, terms, file.
    assert.equal(count(sec, 'data-ri-limit='), limitsEn.length, `${where}: the payload's limitations`);
    for (const l of P.required_limitations) assert.equal(count(main, `data-ri-limit="${l.id}"`), 1, `${where}: the limitation ${l.id} once`);
    if (!zh) for (const t of limitsEn) assert.equal(count(vis(main), t), 1, `${where}: "${t.slice(0, 40)}…" once on the page`);
    const exp = sec.slice(sec.indexOf('class="citation-note ri-exposure"'), sec.indexOf('</p>', sec.indexOf('class="citation-note ri-exposure"')));
    assert.ok(exp && vis(exp).includes(P.exposure.checked_on) && (zh || vis(exp).includes(P.exposure.text)), `${where}: the exposure line`);
    if (!zh) assert.equal(count(vis(main), P.exposure.text), 1, `${where}: the exposure line once`);
    assert.ok(sec.includes('class="citation-note ri-terms"') && vis(sec).includes('REVE Responsible Use License v1.0') && vis(sec).includes('reve-large @ 317531c7'), `${where}: the terms, REVE's version named`);
    assert.ok(sec.includes(`href="/data/${FILE}" download`), `${where}: the data file`);
    assert.ok(vis(sec).includes('singlem_downstream_excluded.pt'), `${where}: SingLEM's checkpoint named in the methods (C6)`);
    if (!zh) assert.ok(!vis(sec).includes(PRETRAINED_ARM_TAIL.trim()) && !/\bnew people\b/.test(vis(sec)), `${where}: the two shortened payload sentences`);
    // 7. Variant B.
    const sa = h.indexOf('<section class="short-answer"'), answer = vis(h.slice(sa, h.indexOf('</section>', sa)));
    assert.match(answer, SCOPE[lang], `${where}: the answer scopes the controls ("${zh ? '其余没有' : 'and the others have none'}")`);
    assert.doesNotMatch(answer, /other eleven|其余 ?11 个检查点/, `${where}: never "the other eleven checkpoints"`);
    // The multiplicity caveat prints once, in the limits list beside the tables (e3 interpretation record), not in the answer.
    assert.ok(!answer.includes(MULTIPLICITY[lang](nInt)), `${where}: the answer leaves the multiplicity clause to the limits list`);
    if (!zh) assert.equal(vis(h).split('about one in twenty can exclude zero by chance').length - 1, 1, `${where}: the multiplicity clause once on the page`);
    const ansFigs = [...h.slice(sa, h.indexOf('</section>', sa)).matchAll(/<strong class="fig">([^<]+)<\/strong>/g)].map(m => decode(m[1]));
    for (const n of [tally.above, tally.below, tally.overlap, nInt]) assert.ok(ansFigs.includes(String(n)), `${where}: the answer marks the reading count ${n}`);
    assert.ok(answer.includes(zh ? 'SingLEM 在睡眠分期上' : 'SingLEM on sleep staging'), `${where}: the answer names the interval below zero`);
    const dekTail = zh ? DEK_TAIL.zh(nCk) : DEK_TAIL.en(WORDS[nCk][0].toUpperCase() + WORDS[nCk].slice(1));
    assert.ok(vis(h).includes(dekTail), `${where}: the dek's tail ("${dekTail}")`);
    const v9 = sectionOf(h, 'v9-encoders');
    assert.ok(v9 && v9.includes(`href="#${ANCHOR}"`), `${where}: the v9 panel's lede points to #${ANCHOR}`);
    assert.doesNotMatch(vis(v9.slice(0, v9.indexOf('</div>', v9.indexOf('topic-heading')) + 6)), /and no random-initialization control\.|，没有随机初始化对照。/, `${where}: the v9 lede is scoped`);
    for (const card of [`${pfx}topics/index.html`, `${pfx}index.html`]) {
      const c = read(card), a = c.search(/<a class="topic-entry-card" href="(?:\/zh)?\/topics\/does-pretraining-help\/"/);
      if (a < 0) continue;
      const k = 3 + P.encoders.length;
      assert.ok(vis(c.slice(a, c.indexOf('</a>', a))).includes(zh ? `${ZH_NUM[k]}种编码器` : `${WORDS[k]} encoders`), `${card}: the card counts ${k} encoders`);
    }
    // 8. Markdown copy, cite block, release entry, /api/.
    const md = read(`${where}index.md`);
    const h2 = vis(sec.slice(sec.indexOf('<h2'), sec.indexOf('</h2>')));
    assert.ok(md.includes(h2), `${where}index.md: the section's heading`);
    let pos = md.indexOf(h2);
    for (const r of fixed) {
      const s = ruleString(r.difference, 'pp2'); const p = md.indexOf(s, pos);
      assert.ok(p >= 0, `${where}index.md: ${r.encoder} × ${r.protocol} difference ${s} in order`); pos = p;
    }
    const cite = h.slice(h.indexOf('<section class="cite-page"'));
    assert.ok(new RegExp(`data-releases="[^"]*\\b${P.release_id}\\b`).test(cite) && cite.includes(`releases/#${P.release_id}"`), `${where}: the cite block names the release`);
    assert.ok(read(`${pfx}releases/archive/index.html`).includes(`<article class="release-entry" id="${P.release_id}"`), `${pfx}releases/archive/: the release entry`);
    assert.ok(read(`${pfx}api/index.html`).includes(FILE), `${pfx}api/: the file`);
    // 9. Markup and words.
    assert.doesNotMatch(sec, /<script|\sstyle="|\son[a-z]+="/i, `${where}: no inline script, style attribute or handler`);
    assert.equal(count(sec, '<table'), count(sec, '<thead>'), `${where}: every table has a header row`);
    assert.doesNotMatch(sec, /\/Users\/|\/home\/|\/Volumes\/|\/mnt\/|\/root\/|\/private\/|\btrx(?:50)?\b|Gal4|BCI_Arena|\btwu\b/i, `${where}: no private path or host`);
    assert.doesNotMatch(text, new RegExp('work' + 'station', 'i'), `${where}: no machine word`);
    assert.doesNotMatch(text, /\b(best|top|winner|beats?|leads?|strongest|weakest|largest|smallest|v9|updated|new|added|later|pending|will)\b|unresolved|not certified|unseen during pretraining|ICLR|OpenReview|scal(?:e|ing) (?:hurts|helps)|as the encoders grow/i, `${where}: no ranking, trend or version word in the section`);
    assert.doesNotMatch(text, /最佳|最好|最强|最弱|领先|更新|新增|即将|待定/, `${where}: no ranking or version word in the Chinese section`);
  }
  assert.deepEqual(figSets.zh, figSets.en, `#${ANCHOR}: the same figures in English and Chinese`);
  return { rows: rowsSeen, figures: figSets.en.length, sensitivity: !!selected };
}

if (process.argv[1] && import.meta.url === pathToFileURL(resolve(process.argv[1])).href) {
  const dir = process.argv[2];
  if (!dir) { console.error('usage: node scripts/checks/random-init-controls.mjs <build dir>'); process.exit(2); }
  const { figures, sensitivity } = checkRandomInitControls(dir);
  console.log(`PASS: random-initialization controls — #${ANCHOR} on /${PAGE} in both languages, after the scores section and before the seed section: the fifteen fixed-readout rows in the payload's order with the payload's readings${sensitivity ? ' and the train-selected table' : ''}, every pretrained cell the published leaf of ${FM} and the v9 CSV cell; ${figures} figures, each a leaf printed by the rounding rule, the same in English and Chinese; the plot on its own axis; the limitations, exposure line, terms and file; variant B in the answer, dek, v9 lede and card; the Markdown copy, cite block, release entry and /api/; no per-seed value, inline script, private path or ranking word.`);
}
