// Signal-JEPA and EEGSimpleConv beside the core matrix (release signal-jepa-eegsimpleconv-update-20261106, owner decisions
// D38, D46, D51 and D57; areas/beside.md 7.3), checked in a built site, in both branches of its presence switch.
//
//   node scripts/checks/signal-jepa-eegsimpleconv.mjs <build dir>   (or import { checkSjesc } and pass the dir)
//
// Not served (no data/signal-jepa-eegsimpleconv-update.json): no section and no figure of it anywhere, no correction row
// naming Signal-JEPA, no #scored-beside entry for either model, both still in #unmeasured with their anchors.
// Served, in both languages:
//  1. section#signal-jepa-eegsimpleconv on motor imagery & rest and arithmetic & rest alone, after #eegpt and any further
//     section, the last before #methods-and-limits; a six-column <thead>; one row per model (data-sjesc-row);
//  2. the figures by field: Signal-JEPA's parameters, level, interval, macro-F1, difference and bounds; this page's
//     EEGNet cell from <id>-results.csv; EEGSimpleConv's parameters, three-seed mean, macro-F1 and difference with no
//     interval; EEGNet's three-seed mean from <id>-protocol.json in the comparator note; every figure of the export a leaf
//     of it, printed in its format, inside the two sections alone;
//  3. the D57 label once, beside Signal-JEPA's difference, and nowhere in EEGSimpleConv's row; no seed number; the chance
//     flag on arithmetic's Signal-JEPA cell alone; no above/below words; the four notes, the rule and the two terms once;
//     no rejected Chinese term; no version label, private root, host or COMMENTER text; no inline script, style or
//     handler; every table with a <thead>;
//  4. English and Chinese print the same figures and type the same numbers; the Markdown copy carries the heading and
//     every figure in order;
//  5. /methods/: both cards show the new status, the released one beside it, the override note and a link to the section;
//     #unmeasured lists neither; #scored-beside has li#signal-jepa linking both sections and li#eegsimpleconv linking its
//     section on motor imagery & rest (its line says "the same two protocols");
//  6. /releases/#corrections: the row, with experiments.json and the landing link;
//  7. /data-use/#sources-signal-jepa-eegsimpleconv: the rights sentence, the correction, not published, the release;
//  8. the served export: none of the refused keys or values.
import { readFileSync, readdirSync, existsSync, statSync } from 'node:fs';
import { resolve, join, relative } from 'node:path';
import { strict as assert } from 'node:assert';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { stripTypeScriptTypes } from 'node:module';
import vm from 'node:vm';
import { siteString } from '../lib/half-away.mjs';

const FILE = 'signal-jepa-eegsimpleconv-update.json';
const ANCHOR = 'signal-jepa-eegsimpleconv';
const PROTOCOLS = ['mi-rest', 'arithmetic-rest'];
const IDS = { 'Signal-JEPA': 'signal-jepa', EEGSimpleConv: 'eegsimpleconv' };
const H2 = { en: 'Signal-JEPA and EEGSimpleConv', zh: 'Signal-JEPA 与 EEGSimpleConv' };
const LABEL = { en: 'against the matrix\'s one-seed EEGNet cell; training variance not included', zh: '对照为矩阵中单种子的 EEGNet 单元格；未包含训练方差' };
const STATUS = { en: 'Evaluated (two protocols, beside the matrix)', zh: '已评测（两个协议，核心矩阵旁）' };
const FLAG = { en: 'Interval reaches chance level', zh: '区间触及随机水平' };
const READING_WORDS = { en: /\babove\b|\bbelow\b/i, zh: /高于|低于/ };
const REJECTED_ZH = /三种子|个 ?epoch|参与者/;
const SEEDS = /2026092[01]|20260919/;
const UPDATE_WORDS = /\bv\d+\b|\bupdated\b|\bnew in\b|since \d|\bnewly\b/i;
const HOSTS = new RegExp(['t' + 'rx', 'gal' + '4', 'bci' + '_arena', '\\bt' + 'wu\\b', 'work' + 'station'].join('|'), 'i');
const ROOTS = /\/(?:Users|home|Volumes|mnt|root|private)\//;
const REFUSED_KEYS = /^(?:seed_balanced_accuracy|three_seed_balanced_accuracy_sample_std|three_seed_balanced_accuracy_range_percentage_points|seed_matched_paired_delta_bootstrap_95_percentage_points|measured_training_runtime_seconds_all_three_seeds|per_subject|subjects|partial_finetuning_feasibility|available_on_owner_request_not_recommended_now|local_copy|prepared_inputs)$/;
const REFUSED_VALUES = [56.33263888888889, 62.38888888888889, 57.499614197530846, 66.25000000000001];
const REFUSED_TEXT = /\buseful\b|modest seed variation|close to chance/i;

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
const typed = h => [...vis(stripFigs(dropEnglish(h))).replace(/SHA-256/g, ' ').replace(/[A-Za-z]+\d+[A-Za-z\d]*/g, ' ').matchAll(/\d+(?:[.,]\d+)*/g)].map(m => m[0]).sort();
const htmlFiles = dir => readdirSync(dir).flatMap(f => { const p = join(dir, f); return statSync(p).isDirectory() ? htmlFiles(p) : f.endsWith('.html') ? [p] : []; });
const srcFile = rel => readFileSync(fileURLToPath(new URL(`../../src/data/${rel}`, import.meta.url)), 'utf8');
const refusedText = () => {
  const py = readFileSync(fileURLToPath(new URL('../../../pipeline/publication/ssvep_followups/blocks_cca.py', import.meta.url)), 'utf8');
  const at = py.indexOf('REFUSED_TEXT = re.compile('), body = py.slice(at, py.indexOf('re.IGNORECASE)', at));
  const parts = [...body.matchAll(/r'((?:[^'\\]|\\.)*)'/g)].map(m => m[1]);
  assert.ok(parts.length >= 2, 'blocks_cca.REFUSED_TEXT read');
  return new RegExp(parts.join(''), 'i');
};
const zhMap = () => { const c = {}; vm.runInNewContext(stripTypeScriptTypes(srcFile('signal-jepa-eegsimpleconv-zh.ts')).replace(/^export /gm, '') + '\nthis.sjescZh=sjescZh;', c); return c.sjescZh; };
/** The li of one model inside a section of /methods/ (#scored-beside or #unmeasured), or '' when it is not there. */
function liIn(page, sectionHeadId, id) {
  const a = page.indexOf(`id="${sectionHeadId}"`); if (a < 0) return '';
  const start = page.lastIndexOf('<section', a), stretch = page.slice(start, spanEnd(page, start));
  const at = stretch.search(new RegExp(`<li\\b[^>]*\\sid="${id}"`));
  return at < 0 ? '' : stretch.slice(at, spanEnd(stretch, at));
}

export function checkSjesc(distDir) {
  const DIST = resolve(distDir);
  const read = rel => readFileSync(join(DIST, rel), 'utf8');
  const served = existsSync(join(DIST, `data/${FILE}`));
  const srcServed = existsSync(fileURLToPath(new URL(`../../src/data/${FILE}`, import.meta.url)));
  assert.equal(served, srcServed, `${FILE}: served exactly when src/data carries it`);

  if (!served) {
    for (const f of htmlFiles(DIST)) {
      const rel = relative(DIST, f), h = readFileSync(f, 'utf8');
      assert.ok(!h.includes(`id="${ANCHOR}"`), `${rel}: no Signal-JEPA and EEGSimpleConv section while the export is not served`);
      assert.ok(!h.includes(`data-fig="${FILE}|`), `${rel}: no figure of the export while it is not served`);
    }
    for (const pfx of ['', 'zh/']) {
      const rel = read(`${pfx}releases/index.html`), corr = el(rel, /<section\b[^>]*\sid="corrections"/, `${pfx}releases/`);
      assert.ok(!/Signal-JEPA/.test(corr), `${pfx}releases/#corrections: no correction naming Signal-JEPA`);
      const m = read(`${pfx}methods/index.html`);
      for (const id of Object.values(IDS)) {
        assert.equal(liIn(m, 'scored-beside', id), '', `${pfx}methods/#scored-beside: no entry for ${id}`);
        assert.ok(liIn(m, 'unmeasured', id), `${pfx}methods/#unmeasured: ${id} stays with its anchor`);
      }
    }
    assert.ok(!read('data-use/index.html').includes('id="sources-signal-jepa-eegsimpleconv"'), 'data-use: no section while the export is not served');
    return { served: false };
  }

  const X = JSON.parse(read(`data/${FILE}`));
  assert.equal(read(`data/${FILE}`), srcFile(FILE), `${FILE}: the served copy is byte-identical to src/data`);
  const MVP = JSON.parse(srcFile('mvp.json'));
  const ZH = zhMap(), REFUSED = refusedText();
  const say = (en, lang) => { if (lang === 'en') return en; assert.ok(ZH[en] !== undefined, `signal-jepa-eegsimpleconv-zh.ts: the Chinese of "${en.slice(0, 60)}"`); return ZH[en]; };
  const leaves = new Set(); const walk = v => { if (typeof v === 'number') leaves.add(v); else if (v && typeof v === 'object') Object.values(v).forEach(walk); }; walk(X);

  // (8) The export.
  const keys = []; const kw = (v, at) => { if (Array.isArray(v)) v.forEach((x, i) => kw(x, `${at}[${i}]`)); else if (v && typeof v === 'object') for (const [k, x] of Object.entries(v)) { keys.push([k, `${at}.${k}`]); kw(x, `${at}.${k}`); } }; kw(X, '$');
  for (const [k, at] of keys) assert.doesNotMatch(k, REFUSED_KEYS, `${FILE}: refused key ${at}`);
  for (const v of REFUSED_VALUES) assert.ok(!leaves.has(v), `${FILE}: refused value ${v}`);
  const json = JSON.stringify(X);
  assert.doesNotMatch(json, SEEDS, `${FILE}: no seed number`);
  assert.doesNotMatch(json, REFUSED_TEXT, `${FILE}: refused wording`);
  assert.doesNotMatch(json, HOSTS, `${FILE}: no host or machine word`);
  assert.doesNotMatch(json, ROOTS, `${FILE}: no private root`);
  assert.deepEqual(X.placement.pages, PROTOCOLS.map(id => `/protocols/${id}/`), 'the two protocol pages');
  const label = X.protocols[0].signal_jepa.comparison.comparator_label;
  assert.equal(label, LABEL.en, 'the export carries the D57 label');

  const sections = {};
  let pinned = 0;
  for (const [lang, pfx] of [['en', ''], ['zh', 'zh/']]) {
    const zh = lang === 'zh';
    // (1) Where the section is, and is not.
    for (const f of htmlFiles(join(DIST, pfx || '.'))) {
      const rel = relative(DIST, f);
      if (!zh && rel.startsWith('zh/')) continue;
      const h = readFileSync(f, 'utf8');
      if (h.includes(`id="${ANCHOR}"`)) assert.ok(PROTOCOLS.some(id => rel === `${pfx}protocols/${id}/index.html`), `${rel}: the section on the two protocol pages alone`);
      if (h.includes(`data-fig="${FILE}|`)) assert.ok(PROTOCOLS.some(id => rel === `${pfx}protocols/${id}/index.html`), `${rel}: a figure of the export outside its section`);
    }
    for (const p of X.protocols) {
      const path = `${pfx}protocols/${p.id}/`, where = `${path}#${ANCHOR}`, html = read(`${path}index.html`);
      const main = html.slice(html.indexOf('<main'), html.indexOf('</main>'));
      assert.equal(count(main, `id="${ANCHOR}"`), 1, `${where}: one section`);
      const s = el(main, new RegExp(`<section\\b[^>]*\\sid="${ANCHOR}"`), where);
      (sections[p.id] ??= {})[lang] = s;
      const at = main.indexOf(s), end = at + s.length;
      assert.ok(main.indexOf('id="eegpt"') < at && (main.indexOf('id="more-checkpoints"') < 0 || main.indexOf('id="more-checkpoints"') < at), `${where}: after #eegpt and the further sections`);
      assert.ok(/^\s*<section\b[^>]*\sid="(?:core-matrix-20261122|beta-curves-20261122|methods-and-limits)"/.test(main.slice(end)), `${where}: before the 2026-11-22 panel or #methods-and-limits`);
      assert.equal(txt(el(s, /<h2\b/, where)), H2[lang], `${where}: the heading`);
      const table = el(s, /<table\b/, where);
      assert.ok(/^<table class="fm-results sjesc-results">/.test(table) && !/\sdata-row=/.test(table), `${where}: its own table, rows outside data-row`);
      assert.equal(all(el(table, /<thead>/, where), /<th\b/).length, 6, `${where}: a six-column header`);
      const rows = all(table, /<tr\b[^>]*data-sjesc-row=/);
      assert.deepEqual(rows.map(r => r.match(/data-sjesc-row="([^"]+)"/)[1]), ['signal-jepa', 'eegsimpleconv'], `${where}: one row per model`);
      // (2) The figures by field.
      const t = MVP.tracks.find(x => x.id === p.id), eegnet = t.rows.find(r => r.id === 'eegnet'), ss = t.seedSensitivity;
      const results = `${p.id}-results.csv`, protocol = `${p.id}-protocol.json`, S = p.signal_jepa, E = p.eegsimpleconv;
      assert.ok(S.comparison.comparator_percent === eegnet.y && S.comparison.eegnet_three_seed_mean_percent === ss.meanPercent && E.comparison.comparator_percent === ss.meanPercent, `${p.id}: EEGNet's anchors are the released ones`);
      const expectSj = [[FILE, 'count', X.models.signal_jepa.parameters], [FILE, 'pct2raw', S.percent.balanced_accuracy], [FILE, 'pct2raw', S.percent.interval_95[0]], [FILE, 'pct2raw', S.percent.interval_95[1]],
        [FILE, 'num3', S.macro_f1], [FILE, 'ppr2', S.comparison.difference_pp], [FILE, 'sgr2', S.comparison.interval_pp[0]], [FILE, 'sgr2', S.comparison.interval_pp[1]], [results, 'pct1raw', eegnet.y]];
      const expectEsc = [[FILE, 'count', E.parameters], [FILE, 'pct2raw', E.percent.seed_mean_balanced_accuracy], [FILE, 'num3', E.seed_mean_macro_f1], [FILE, 'ppr2', E.comparison.mean_of_seed_matched_differences_pp]];
      for (const [row, exp, name] of [[rows[0], expectSj, 'Signal-JEPA'], [rows[1], expectEsc, 'EEGSimpleConv']]) {
        const got = figsOf(row);
        assert.equal(got.length, exp.length, `${where}: ${name}'s row prints ${exp.length} figures`);
        exp.forEach((e, i) => { assert.ok(isFig(got[i], ...e), `${where}: ${name}, figure ${i + 1} is ${e.join('|')}`); pinned++; });
      }
      assert.ok(!/class="interval"/.test(rows[1]), `${where}: no interval in EEGSimpleConv's row`);
      // (3) The D57 label once, beside Signal-JEPA's difference; the chance flag; the words.
      assert.equal(count(txt(s), LABEL[lang]), 1, `${where}: the D57 label once`);
      const lastTd = all(rows[0], /<td\b/).at(-1);
      assert.ok(txt(lastTd).includes(LABEL[lang]), `${where}: the D57 label beside Signal-JEPA's difference`);
      assert.ok(!txt(rows[1]).includes(LABEL[lang]), `${where}: no D57 label on EEGSimpleConv's difference`);
      assert.doesNotMatch(s, SEEDS, `${where}: no seed number`);
      const flags = all(s, /<span class="flag">/).map(txt);
      assert.deepEqual(flags, S.interval_includes_chance ? [FLAG[lang]] : [], `${where}: the chance flag on arithmetic's Signal-JEPA cell alone`);
      assert.equal(S.interval_includes_chance, p.id === 'arithmetic-rest', `${p.id}: the export's chance flag`);
      assert.ok(all(rows[0], /<span class="flag">/).length === flags.length, `${where}: the flag sits in Signal-JEPA's row`);
      const v = vis(zh ? dropEnglish(s) : s);
      assert.doesNotMatch(v, READING_WORDS[lang], `${where}: no above or below words`);
      if (zh) assert.doesNotMatch(vis(s), REJECTED_ZH, `${where}: no rejected Chinese term`);
      assert.doesNotMatch(vis(s), UPDATE_WORDS, `${where}: no version label or update word`);
      assert.doesNotMatch(s, HOSTS, `${where}: no host or machine word`);
      assert.doesNotMatch(s, ROOTS, `${where}: no private root`);
      assert.doesNotMatch(vis(s), REFUSED, `${where}: nothing blocks_cca.REFUSED_TEXT refuses`);
      assert.doesNotMatch(vis(s), REFUSED_TEXT, `${where}: refused wording`);
      assert.doesNotMatch(s, /<script\b|\sstyle="|\son[a-z]+="/i, `${where}: no inline script, style or handler`);
      for (const tb of all(s, /<table\b/)) assert.ok(/<thead>/.test(tb), `${where}: every table has a <thead>`);
      // The notes, the rule and the terms, once each.
      const notes = all(s, /<p\b[^>]*data-sjesc-note=/);
      assert.deepEqual(notes.map(n => n.match(/data-sjesc-note="([^"]+)"/)[1]), X.notes.map(n => n.id), `${where}: the four notes`);
      X.notes.forEach((n, i) => {
        const words = say(n.text, lang), [before, after] = n.slots ? words.split('{eegnet_three_seed_mean}') : [words, ''];
        const line = txt(notes[i]);
        assert.ok(line.startsWith(before.trim()) && line.endsWith(after.trim()), `${where}: the note ${n.id} in the export's words`);
        assert.equal(count(txt(main), txt(before)), 1, `${where}: the note ${n.id} once on the page`);
        if (n.slots) { const f = figsOf(notes[i]); assert.ok(f.length === 1 && isFig(f[0], protocol, 'pct2raw', ss.meanPercent), `${where}: EEGNet's three-seed mean from ${protocol}`); pinned++; }
        else assert.ok(!notes[i].includes('data-fig'), `${where}: the note ${n.id} prints no figure`);
      });
      assert.equal(count(txt(main), say(X.comparison_rule, lang)), 1, `${where}: the rule once`);
      const terms = all(s, /<li\b[^>]*data-sjesc-terms=/);
      assert.equal(terms.length, 2, `${where}: the two models' terms`);
      assert.ok(/MIT/.test(txt(terms[0])) && /BSD-3-Clause/.test(txt(terms[0])) && /BSD-3-Clause/.test(txt(terms[1])), `${where}: the licences by part`);
      assert.ok(terms[0].includes(`href="${X.models.signal_jepa.paper}"`) && terms[0].includes(`href="${X.models.signal_jepa.model_card}"`) && terms[1].includes(`href="${X.models.eegsimpleconv.paper}"`), `${where}: the papers and the model card linked`);
      assert.ok(s.includes(`href="/data/${FILE}"`) && s.includes(`/releases/#${X.release_id}"`), `${where}: the download and the release`);
      // (4) The Markdown copy.
      const md = read(`${path}index.md`);
      let k = md.indexOf(H2[lang]);
      assert.ok(k >= 0, `${path}index.md: the section's heading`);
      for (const f of figsOf(s)) { const j = md.indexOf(f.text, k); assert.ok(j >= 0, `${path}index.md: the figure "${f.text}" after offset ${k}`); k = j + f.text.length; }
      // Every figure of the export on the page sits in the section.
      assert.equal(figsOf(main).filter(f => f.file === FILE).length, figsOf(s).filter(f => f.file === FILE).length, `${path}: every figure of the export is inside the section`);
      for (const f of figsOf(s).filter(f => f.file === FILE)) assert.ok(leaves.has(f.raw) && f.text === siteString(f.raw, f.fmt), `${where}: ${f.attr} is a leaf printed in its format`);
    }

    // (5) /methods/: the cards, #unmeasured and #scored-beside.
    const mpath = `${pfx}methods/`, m = read(`${mpath}index.html`);
    for (const [name, id] of Object.entries(IDS)) {
      const card = el(m, new RegExp(`<article class="model-card" data-model="${name}"`), `${mpath} ${name}`);
      assert.equal(txt(el(card, /<span class="status\b/, mpath)), STATUS[lang], `${mpath} ${name}: the new status`);
      const ov = el(card, /<p class="status-override"/, mpath);
      assert.ok(txt(ov).includes(zh ? '发布时的状态：研究候选' : 'Released status: Research candidate') && txt(ov).includes(say(X.directory_status.notes[name], lang)), `${mpath} ${name}: the released status beside the override note`);
      assert.ok(ov.includes(`href="${zh ? '/zh' : ''}/protocols/mi-rest/#${ANCHOR}" data-override-page="true"`), `${mpath} ${name}: the card links the section`);
      assert.equal(liIn(m, 'unmeasured', id), '', `${mpath}#unmeasured: ${name} is no longer listed`);
      const li = liIn(m, 'scored-beside', id);
      assert.ok(li, `${mpath}#scored-beside: li#${id}`);
      // Signal-JEPA's line names both protocols and links each; EEGSimpleConv's says "the same two protocols" with one link
      // (areas/beside.md 6.5), to motor imagery & rest's section, which the directory cards link too.
      for (const pid of name === 'Signal-JEPA' ? PROTOCOLS : PROTOCOLS.slice(0, 1)) assert.ok(li.includes(`href="${zh ? '/zh' : ''}/protocols/${pid}/#${ANCHOR}"`), `${mpath}#scored-beside li#${id}: links ${pid}`);
      assert.ok([...li.matchAll(/href="([^"]+)"/g)].every(m => PROTOCOLS.some(pid => m[1] === `${zh ? '/zh' : ''}/protocols/${pid}/#${ANCHOR}`)), `${mpath}#scored-beside li#${id}: links only its sections`);
      assert.ok(!/\d/.test(vis(dropEnglish(li))) && !li.includes('data-fig'), `${mpath}#scored-beside li#${id}: no figure`);
    }
    // (6) /releases/#corrections.
    const rel = read(`${pfx}releases/index.html`), corr = el(rel, /<section\b[^>]*\sid="corrections"/, `${pfx}releases/`);
    const row = all(corr, /<tr\b/).find(r => /Signal-JEPA/.test(r));
    assert.ok(row && /experiments\.json/.test(row) && row.includes(`/protocols/mi-rest/#${ANCHOR}"`), `${pfx}releases/#corrections: the Signal-JEPA row, with experiments.json and the landing link`);
  }

  // (4) The same figures and typed numbers in both languages.
  for (const [id, s] of Object.entries(sections)) {
    assert.deepEqual(figsOf(s.zh).map(f => f.attr).sort(), figsOf(s.en).map(f => f.attr).sort(), `${id}: the Chinese section prints exactly the English section's figures`);
    assert.deepEqual(typed(s.zh), typed(s.en), `${id}: the Chinese section types the same numbers as the English outside its figures`);
  }
  // (7) /data-use/.
  const du = read('data-use/index.html'), ds = el(du, /<section\b[^>]*\sid="sources-signal-jepa-eegsimpleconv"/, 'data-use'), dv = vis(ds);
  assert.ok(dv.includes(vis(X.release_record.rights)) && dv.includes(vis(X.correction.text_en)) && ds.includes(`href="/releases/#${X.release_id}"`), 'data-use #sources-signal-jepa-eegsimpleconv: the rights, the correction and the release');
  assert.ok(/not checked/.test(dv) && /Lee2019/.test(dv), 'data-use #sources-signal-jepa-eegsimpleconv: Lee2019’s terms not checked');
  for (const n of X.not_published) assert.ok(dv.toLowerCase().includes(vis(n.replace(/\.$/, '')).toLowerCase()), `data-use #sources-signal-jepa-eegsimpleconv: not published, "${n.slice(0, 40)}"`);
  assert.ok(!ds.includes('data-fig') && !/<script\b|\sstyle="|\son[a-z]+="/i.test(ds) && all(ds, /<table\b/).every(t => /<thead>/.test(t)), 'data-use #sources-signal-jepa-eegsimpleconv: no figure, no inline script or style, tables with headers');
  return { served: true, pinned, figures: figsOf(sections['mi-rest'].en).length + figsOf(sections['arithmetic-rest'].en).length };
}

if (process.argv[1] && import.meta.url === pathToFileURL(resolve(process.argv[1])).href) {
  const dir = process.argv[2];
  if (!dir) { console.error('usage: node scripts/checks/signal-jepa-eegsimpleconv.mjs <build dir>'); process.exit(2); }
  const r = checkSjesc(dir);
  if (!r.served) console.log('PASS (not released): Signal-JEPA and EEGSimpleConv — the export is not served, so no section, figure, correction or #scored-beside entry prints, and both models stay in /methods/#unmeasured with their anchors.');
  else console.log(`PASS: Signal-JEPA and EEGSimpleConv beside the core matrix — section #${ANCHOR} on motor imagery & rest and arithmetic & rest alone, in both languages, the last before #methods-and-limits, with a six-column header and one row per model: ${r.figures} figures on the English pages, ${r.pinned} pinned by field (EEGNet's one-seed cell from the results CSV, its three-seed mean from the protocol JSON); the D57 label once beside Signal-JEPA's difference and no seed number; EEGSimpleConv as the mean of three seeds with no interval; the chance flag on arithmetic's Signal-JEPA cell alone; no above or below words; the four notes, the rule and the terms once; the same figures and typed numbers in English and Chinese; the Markdown copies; the directory cards with their new status, #scored-beside linking both sections and #unmeasured without them; the correction row; the data-use section; the export free of per-seed values.`);
}
