// The core-matrix rows of core-matrix-update-20261106 (owner decisions D45, D46, D51, D57, D58, D61, D64; areas/core.md
// 7.2 with Release Layout Plan M1, M2, M3, M21, M22, M23, M25, M29, M32, M40 over it), checked in a built site against
// the served payload, independently of src/data/core-matrix.ts.
//
//   node scripts/checks/core-matrix.mjs <build dir>        (or import { checkCoreMatrix } and pass the dir)
//
// What it holds, in English and Chinese:
//  1. cells: the 69 filled cells on the home matrix (title text, bar, at-or-below mark), no lead mark, the 26 `cell na`
//     (each title naming its reason) and 17 `cell none`, temporal ridge, xDAWN+LDA and XDAWNCov+TS+LR not run on both
//     BETA protocols (D64), the stat rail's 69 comparisons and 14 methods, the legend keys and the file link; every row of
//     the file on its protocol table (data-release, its figures from its CSV, the backend label exactly as the payload
//     gives it, scoring time a dash), on its dataset-page group and on its method-page group; all 18 E2 cells;
//  2. the blank lines of each protocol page: `.not-applicable` names each method with its reason, `.not-run` the rest;
//  3. contrasts: exactly the payload's shown contrasts on their pages and nowhere else; each mean and its intervals in
//     the payload's order (the governing level first), the reading in the payload's words; P3 with S19 and P4 with S21 in
//     one table; on a protocol page one table per experiment and payload table (E1 on the BETA pages: vs CCA without the
//     D57 label, vs EEGNet with it); every table holding a contrast against an EEGNet cell carries the D57 label once,
//     no other table carries it; S1-S8 under #vs-eegnet on the method pages; the ridge values beside P3/P4/S19/S21 on
//     the protocol pages are experiments.json leaves;
//  4. caveats: each printed once on each page the payload names and nowhere else among the protocol and method pages;
//     C5 absent while #recording-order renders; E2's caveats as caveats[] gives them (c4 printing nothing, one "Ten
//     people" sentence on mi-rest); C9 at MDM's row note and C10, the D58 wording, at the empty abstain count; no
//     caveat or row note holding an owner-decision id, "once for", "(cell note" or "already flagged"; no seed number in
//     an E1 or E2 caveat; the card-11 link only on the two BETA protocol pages;
//  5. idle: the added rows print the cohort size 4 and no abstain count; the count-difference table equals the payload,
//     the EEGNet label and the CSP+LDA label once each;
//  6. the record <dl> per experiment (protocol and audit SHA-256, backend, interval recipe; E1's on the BETA pages, M40)
//     and the downloads;
//  7. withheld values (M29): no data-fig on core-matrix-20261106.json outside the payload's numeric leaves, none on a
//     timing or AUROC key, and the payload carries neither (no whole-site one-decimal search);
//  8. G3 (M40): no core section prints a figure of another FBCCA recipe's file; the /methods/fbcca/ groups name their
//     recipe; no card-11 link on /methods/fbcca/ or /datasets/beta/;
//  9. words and markup in the new sections and the release entry: no ranking, update or version word, no host or
//     private root, no "workstation"; no inline script, style or handler; every table has a <thead>; EN and ZH print the
//     same figures per section; the tie strings of this payload where they print;
// 10. /data-use/#sources-core-matrix: release link, rights sentence, every not-published item, the pyRiemann wheel,
//     MOABB cited not executed, the FBCCA credit, both braindecode versions, the cohort size 4 and C10, the D57 label once,
//     the EESM19 row.
import { readFileSync, readdirSync, existsSync, statSync } from 'node:fs';
import { resolve, join } from 'node:path';
import { strict as assert } from 'node:assert';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { stripTypeScriptTypes } from 'node:module';
import vm from 'node:vm';
import { siteString } from '../lib/half-away.mjs';

const CORE = 'core-matrix-20261106.json', REL = 'core-matrix-update-20261106';
const csvOf = id => `core-matrix-20261106-${id}.csv`;
const LABEL_ZH = '对照为矩阵中单种子的 EEGNet 单元格；未包含训练方差';
const C10_EN = 'Left empty: counts of people meeting a criterion print only for cohorts of 10 or more.';
const READ = { en: { higher: 'higher', lower: 'lower', unresolved: 'unresolved' }, zh: { higher: '更高', lower: '更低', unresolved: '无法判定' } };
const CARD11 = '/topics/new-ssvep-frequencies/#practical-settings';
// Hosts and roots spelled in parts, so this file carries none of the tokens it refuses.
const HOSTS = new RegExp(['\\bt' + 'rx', 'gal' + '4', 'bci' + '_arena', '\\bt' + 'wu\\b', 'work' + 'station'].join('|'), 'i');
const ROOTS = new RegExp('/(?:' + ['Us' + 'ers', 'ho' + 'me', 'Vol' + 'umes', 'm' + 'nt', 'ro' + 'ot', 'pri' + 'vate'].join('|') + ')/');
const RANK = { en: /\b(?:best|top|leading|leads|strongest|weakest|winner|wins|beats?|outperform\w*|state of the art|significant\w*|highest|lowest)\b/i,
  zh: /最好|最佳|最高|最低|最强|最弱|领先|优于|胜过|击败|显著/ };
const UPDATE_WORDS = /\bv\d+\b|\bupdated\b|\bnew in\b|\bnewly\b|\bsince \d/i;
const NOTE_REFUSED = /\bD\d{2}\b|once for|\(cell note|already flagged/;

const decode = s => s.replace(/&#(\d+);/g, (_, d) => String.fromCodePoint(Number(d))).replace(/&#x([0-9a-f]+);/gi, (_, h) => String.fromCodePoint(parseInt(h, 16)))
  .replace(/&quot;/g, '"').replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&amp;/g, '&');
const vis = h => decode(h.replace(/<[^>]+>/g, ' ')).replace(/\s+/g, ' ').trim();
const txt = h => decode(h.replace(/<[^>]+>/g, '')).replace(/\s+/g, ' ').trim();
const norm = s => s.replace(/\s+/g, ' ').trim();
const spanEnd = (h, at) => {
  const tag = h.slice(at + 1).match(/^\w+/)[0], re = new RegExp(`<${tag}\\b|</${tag}>`, 'g');
  re.lastIndex = at; let d = 0, m;
  while ((m = re.exec(h))) { d += m[0].startsWith('</') ? -1 : 1; if (!d) return m.index + m[0].length; }
  return h.length;
};
const at = (h, re) => { const a = h.search(re); return a < 0 ? '' : h.slice(a, spanEnd(h, a)); };
const all = (h, re) => { const out = []; const g = new RegExp(re.source, 'g'); let m; while ((m = g.exec(h))) out.push(h.slice(m.index, spanEnd(h, m.index))); return out; };
const section = (h, id) => at(h, new RegExp(`<section\\b[^>]*\\sid="${id}"`));
const count = (s, x) => s.split(x).length - 1;
const figsOf = h => [...h.matchAll(/data-fig="([^|"]+)\|(\w+)\|([^"]+)"[^>]*>([^<]*)</g)].map(m => ({ file: m[1], fmt: m[2], raw: Number(m[3]), text: decode(m[4]), attr: `${m[1]}|${m[2]}|${m[3]}` }));
const hasFig = (h, file, fmt, raw) => figsOf(h).some(f => f.file === file && f.fmt === fmt && f.raw === raw && f.text === siteString(raw, fmt));
const htmlFiles = dir => readdirSync(dir).flatMap(f => { const p = join(dir, f); return statSync(p).isDirectory() ? htmlFiles(p) : f.endsWith('.html') ? [p] : []; });
const srcFile = rel => readFileSync(fileURLToPath(new URL(`../../src/data/${rel}`, import.meta.url)), 'utf8');
/** core-matrix-zh.ts, evaluated on its own (it imports nothing): the Chinese of every payload sentence a page prints. */
const zhTable = () => { const c = {}; vm.runInNewContext(stripTypeScriptTypes(srcFile('core-matrix-zh.ts')).replace(/^export /gm, '') + '\nthis.t=coreZhTable;', c); return c.t; };
const attrEsc = s => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');

export function checkCoreMatrix(distDir) {
  const DIST = resolve(distDir);
  const file = p => join(DIST, p);
  const page = p => readFileSync(file(p + 'index.html'), 'utf8');
  const X = JSON.parse(readFileSync(file('data/' + CORE), 'utf8'));
  const mvp = JSON.parse(readFileSync(file('data/experiments.json'), 'utf8'));
  const ZH = zhTable();
  const zhOf = en => { const z = ZH[en]; assert.ok(z !== undefined, `core-matrix-zh.ts has the Chinese of "${en.slice(0, 60)}"`); return z; };
  const say = (en, lang) => (lang === 'en' ? en : zhOf(en));
  const LANGS = [['en', ''], ['zh', 'zh/']];
  const LABEL = { en: X.comparator_labels.one_seed_eegnet, zh: LABEL_ZH };
  const notes = [];

  // --- the payload itself -------------------------------------------------------------------------------------------
  assert.equal(X.release_id, REL, 'payload: release id');
  const C = X.matrix.counts;
  assert.ok(C.filled === 69 && C.not_applicable === 26 && C.not_run === 17 && C.methods === 14 && C.protocols === 8, 'payload: 69 filled, 26 not applicable, 17 not run, 14 methods, 8 protocols (D64)');
  for (const t of ['beta-8ch', 'beta-4ch']) for (const m of ['Temporal ridge', 'xDAWN+LDA', 'XDAWNCov+TS+LR'])
    assert.equal(X.matrix.cells.find(c => c.track === t && c.method === m)?.status, 'not_run', `payload: ${m} not run on ${t} (D64)`);
  const rows = X.tracks.flatMap(t => t.rows.map(r => ({ ...r, track: t.id })));
  assert.equal(rows.filter(r => r.experiment === 'e2').length, 18, 'payload: the 18 E2 cells');
  assert.equal(rows.length, C.in_this_file, 'payload: one row per in_this_file cell');
  const e1 = X.experiments.find(e => e.id === 'e1'), e2 = X.experiments.find(e => e.id === 'e2'), e5 = X.experiments.find(e => e.id === 'e5');
  assert.ok(e1 && e2 && e5, 'payload: E1, E2 and E5 are in the file');
  assert.ok(!e1.caveats.some(c => c.id === 'c3'), 'payload: E1 prints no c3 (M22)');
  for (const e of [e1, e2]) for (const c of e.caveats) assert.doesNotMatch(c.text, /\b20\d{6}\b|seed \d/i, `payload: no seed number in ${e.id} ${c.id}`);
  for (const e of X.experiments) for (const c of e.caveats) assert.doesNotMatch(c.text, NOTE_REFUSED, `payload: ${e.id} ${c.id} holds no decision id or instruction`);
  for (const r of rows) if (r.note) assert.doesNotMatch(r.note, NOTE_REFUSED, `payload: ${r.track}/${r.method} row note`);
  assert.equal(e5.caveats.find(c => c.id === 'C10').text, C10_EN, 'payload: C10 is the D58 wording');
  const e2c4 = (e2.caveats_covered ?? []).find(c => c.id === 'c4');
  assert.ok(e2c4 && e2c4.pages.length === 0 && !e2.caveats.some(c => c.id === 'c4'), 'payload: E2 caveat 4 prints nothing of its own (covered by E5 C4)');
  // M29: no timing or AUROC key with a value; the leaves a page may print from this file.
  const leaves = new Set();
  (function walk(o, k) {
    if (typeof o === 'number') { assert.doesNotMatch(k, /auroc|seconds|time/i, `payload: a withheld value under ${k}`); leaves.add(o); }
    else if (Array.isArray(o)) o.forEach(v => walk(v, k));
    else if (o && typeof o === 'object') for (const [kk, v] of Object.entries(o)) { if (/auroc/i.test(kk)) assert.fail(`payload: key ${kk} (M29)`); if (/seconds/i.test(kk)) assert.equal(v, null, `payload: ${kk} is empty (D61)`); walk(v, kk); }
  })(X, '$');
  for (const r of rows) assert.ok(/^(?:Local Ubuntu|Apple M5) \/ (?:CPU|MPS|CUDA)(?:, training-free)?$/.test(r.backend), `payload: ${r.track}/${r.method} backend label in the released style (M32)`);
  const title = id => mvp.tracks.find(t => t.id === id);

  // --- 1. the home matrix ---------------------------------------------------------------------------------------------
  const zhTitle = {};
  for (const [lang, pfx] of LANGS) {
    const h = page(pfx), where = `${pfx || '/'}`;
    const m = at(h, /<table class="matrix"/);
    assert.ok(m, `${where}: the matrix renders`);
    assert.equal(count(m, 'class="cell na"'), 26, `${where}: 26 not-applicable cells`);
    assert.equal(count(m, 'class="cell none"'), 17, `${where}: 17 not-run cells`);
    assert.equal(count(h, 'data-rank="lead"'), 0, `${where}: no lead mark`);
    const cols = [...at(m, /<thead>/).matchAll(/data-jump="([^"]+)">([^<]*)</g)].map(x => ({ id: x[1], title: decode(x[2]) }));
    assert.deepEqual(cols.map(c => c.id), mvp.tracks.map(t => t.id), `${where}: one column per protocol, in order`);
    if (lang === 'zh') for (const c of cols) zhTitle[c.id] = c.title;
    const body = at(m, /<tbody>/);
    const mrows = all(body, /<tr\b/).map(r => ({ name: txt(at(r, /<(?:a|span) class="mname"/)), cells: r.split(/(?=<td\b)/).slice(1) }));
    assert.equal(mrows.length, 14, `${where}: 14 method rows`);
    let filled = 0;
    for (const c of X.matrix.cells) {
      const row = mrows.find(r => r.name === c.method), i = cols.findIndex(x => x.id === c.track);
      assert.ok(row && i >= 0, `${where}: ${c.method} × ${c.track} has a cell`);
      const td = row.cells[i], ttl = decode(td.match(/title="([^"]*)"/)?.[1] ?? '');
      if (c.status === 'not_applicable') {
        assert.ok(td.startsWith('<td class="cell na">') && ttl.includes(c.method), `${where}: ${c.method} × ${c.track} is a "cell na" naming the method`);
        const why = lang === 'en' ? X.matrix.reasons[c.reason].en : zhOf(X.matrix.reasons[c.reason].en);
        assert.ok(ttl.includes(why) || ttl.includes(why.charAt(0).toLowerCase() + why.slice(1)), `${where}: ${c.method} × ${c.track}: the title names its reason`);
      } else if (c.status === 'not_run') {
        assert.ok(td.startsWith('<td class="cell none">') && ttl.includes(c.method), `${where}: ${c.method} × ${c.track} is a "cell none"`);
      } else {
        filled++;
        const t = title(c.track), r = c.status === 'in_this_file' ? rows.find(x => x.track === c.track && x.name === c.method) : t.rows.find(x => x.name === c.method);
        assert.ok(r, `${where}: ${c.method} × ${c.track} has its row`);
        const y = r.idle ? r.idle.correct_command_pct : r.balanced_accuracy_pct ?? r.y;
        assert.ok(td.startsWith('<td class="cell"'), `${where}: ${c.method} × ${c.track} is a filled cell`);
        if (lang === 'en') assert.equal(ttl, `${c.method} · ${t.title}: ${siteString(y, 'pct1raw')} ${t.yLabel.toLowerCase()}`, `${where}: ${c.method} × ${c.track} title`);
        else assert.ok(ttl.includes(c.method) && ttl.includes(siteString(y, 'pct1raw')), `${where}: ${c.method} × ${c.track} title`);
        assert.ok(td.includes(`<span class="num">${siteString(y, 'pct1raw').slice(0, -1)}</span>`), `${where}: ${c.method} × ${c.track} number`);
        const ch = t.chanceLevel ?? null;
        assert.equal(td.includes('data-rank="sub"'), ch !== null && y <= ch, `${where}: ${c.method} × ${c.track} at-or-below mark`);
      }
    }
    assert.equal(filled, 69, `${where}: 69 filled cells`);
    const stat = at(h, /<dl class="stat-rail"/);
    assert.ok(stat.includes('<dd>69</dd>') && stat.includes('<dd>14</dd>'), `${where}: the stat rail counts 69 comparisons and 14 methods`);
    const note = at(h, /<p class="matrix-note"/);
    assert.ok(note.includes('<i class="na"></i>') && note.includes('<i class="gap"></i>') && note.includes(`href="/data/${CORE}"`), `${where}: the legend keys apart the two blanks and links the file`);
    assert.doesNotMatch(m + note, HOSTS, `${where}: no host or machine word in the matrix`);
  }
  notes.push('home 69 / 26 / 17');

  // --- 1–6. the protocol pages ---------------------------------------------------------------------------------------
  const contrastsOn = p => X.contrasts.filter(c => c.pages.includes(p));
  const caveatsOn = p => X.experiments.flatMap(e => e.caveats.map(c => ({ ...c, e: e.id }))).filter(c => c.pages.includes(p));
  const allCaveats = X.experiments.flatMap(e => e.caveats.map(c => ({ ...c, e: e.id })));
  const sections = {};   // `${path}#${id}` → { en, zh }
  const keep = (path, id, lang, h) => { (sections[`${path}#${id}`] ??= {})[lang] = h; };
  /** A table of contrasts: its rows checked against the payload; returns the contrast ids in it. */
  const tableRows = (tb, lang, where, protocolPage) => {
    const ids = [...tb.matchAll(/<tr data-contrast="([^"]+)"/g)].map(m => m[1]);
    for (const id of ids) {
      const c = X.contrasts.find(x => x.id === id), tr = at(tb, new RegExp(`<tr data-contrast="${id.replace(/\//g, '\\/')}"`));
      assert.ok(c, `${where}: ${id} is a contrast of the payload`);
      const figs = figsOf(tr).filter(f => f.file === CORE);
      const gov = c.intervals.find(i => i.governs), other = c.intervals.filter(i => !i.governs);
      const want = [['ppr1', c.mean_pp], ['bnd1', gov.bounds[0]], ['bnd1', gov.bounds[1]], ...other.flatMap(i => [['bnd1', i.bounds[0]], ['bnd1', i.bounds[1]]])];
      assert.deepEqual(figs.map(f => [f.fmt, f.raw]), want, `${where}: ${id}: the mean and its intervals, the governing level first`);
      for (const f of figs) assert.equal(f.text, siteString(f.raw, f.fmt), `${where}: ${id}: ${f.attr} prints its rule string`);
      assert.equal(txt(at(tr, /<span class="reading"/)), READ[lang][c.reading], `${where}: ${id}: the reading in the payload's words`);
      const ridge = figsOf(tr).filter(f => f.file === 'experiments.json');
      if (c.print_right_value && protocolPage) {
        const r = title(c.protocol).rows.find(x => x.name === c.right.name);
        assert.ok(ridge.length === 1 && ridge[0].fmt === 'pct1raw' && ridge[0].raw === r.y && ridge[0].text === siteString(r.y, 'pct1raw'), `${where}: ${id}: the ${c.right.name} value beside it, from experiments.json`);
      } else assert.equal(ridge.length, 0, `${where}: ${id}: no comparator value`);
      assert.equal(figsOf(tr).length, figs.length + ridge.length, `${where}: ${id}: no figure of another file`);
    }
    const eeg = ids.some(id => X.contrasts.find(x => x.id === id).right.method === 'eegnet');
    assert.equal(count(decode(tb), LABEL[lang]), eeg ? 1 : 0, `${where}: the D57 label ${eeg ? 'once in' : 'not in'} table ${ids.join(',')}`);
    return ids;
  };
  for (const t of mvp.tracks) {
    const path = `/protocols/${t.id}/`, pc = X.tracks.find(x => x.id === t.id), cells = X.matrix.cells.filter(c => c.track === t.id);
    for (const [lang, pfx] of LANGS) {
      const where = `${pfx}protocols/${t.id}/`, h = page(`${pfx}protocols/${t.id}/`), v = vis(h);
      // the rows
      const results = at(h, /<table class="protocol-results"/);
      for (const r of pc.rows) {
        const tr = at(results, new RegExp(`<tr data-row="${r.method}" data-release="${REL}"`));
        assert.ok(tr, `${where}: ${r.method} is a row of the results table with its release`);
        const csv = csvOf(t.id), y = r.idle ? r.idle.correct_command_pct : r.balanced_accuracy_pct, x = r.idle ? r.idle.idle_false_activation_pct : r.macro_f1;
        assert.ok(hasFig(tr, csv, 'pct1raw', y) && hasFig(tr, csv, r.idle ? 'pct1raw' : 'num3', x) && hasFig(tr, csv, 'count', r.channels) && hasFig(tr, csv, 'count', r.subjects), `${where}: ${r.method}: its figures from ${csv}`);
        if (r.interval_95_pct) assert.ok(hasFig(tr, csv, 'pct1raw', r.interval_95_pct[0]) && hasFig(tr, csv, 'pct1raw', r.interval_95_pct[1]), `${where}: ${r.method}: its interval`);
        assert.ok(figsOf(tr).every(f => f.file === csv), `${where}: ${r.method}: every figure of the row is a leaf of ${csv}`);
        assert.ok(decode(at(tr, /<th scope="row">/)).includes(r.backend), `${where}: ${r.method}: the backend label as the payload gives it (M32)`);
        assert.match(tr, /<td>—<\/td>\s*<\/tr>$/, `${where}: ${r.method}: scoring time is a dash (D61)`);
        if (r.idle) {
          assert.equal(r.subjects, 4, `${where}: ${r.method}: the idle cohort size is four (D58)`);
          assert.doesNotMatch(vis(tr), /always abstain|始终拒识/, `${where}: ${r.method}: no abstain count (D58)`);
        }
      }
      // the blank lines
      const line = cls => { const a = h.indexOf(`<p class="protocol-note ${cls}"`); return a < 0 ? '' : h.slice(a, spanEnd(h, a)); };
      const na = line('not-applicable'), nr = line('not-run');
      // The names a line lists: its English spans, split at the list separators (TS+LR is part of XDAWNCov+TS+LR, so no substring test).
      const namesOf = p => all(p, /<span lang="en">/).flatMap(sp => txt(sp).split(/, |、/)).map(s => s.trim()).filter(Boolean);
      const naNames = namesOf(na), nrNames = namesOf(nr);
      for (const c of cells.filter(c => c.status === 'not_applicable')) {
        assert.ok(naNames.includes(c.method) && !nrNames.includes(c.method), `${where}: ${c.method} listed as not applicable, and only there`);
        assert.ok(vis(na).includes(say(X.matrix.reasons[c.reason].en, lang)), `${where}: ${c.method}: its reason`);
      }
      for (const c of cells.filter(c => c.status === 'not_run')) assert.ok(nrNames.includes(c.method) && !naNames.includes(c.method), `${where}: ${c.method} listed as not run, and only there`);
      assert.equal(naNames.length + nrNames.length, cells.filter(c => c.status === 'not_applicable' || c.status === 'not_run').length, `${where}: the two lines name exactly the blank cells`);
      assert.equal(!!na, cells.some(c => c.status === 'not_applicable'), `${where}: a not-applicable line exactly when a method does not apply`);
      assert.equal(!!nr, cells.some(c => c.status === 'not_run'), `${where}: a not-run line exactly when a method was not run`);
      // #core-rows
      const rowsSec = section(h, 'core-rows');
      assert.ok(rowsSec, `${where}: #core-rows renders`); keep(path, 'core-rows', lang, rowsSec);
      assert.ok(rowsSec.includes(`/releases/#${REL}"`), `${where}: #core-rows links the release`);
      // A training-free backend prints its last clause in Chinese on the Chinese page (· 不需要训练).
      for (const r of pc.rows) assert.ok(lang === 'zh' && r.backend.endsWith(', training-free') ? decode(rowsSec).includes(r.backend.replace(/, training-free$/, '')) && decode(rowsSec).includes('不需要训练') : decode(rowsSec).includes(r.backend), `${where}: #core-rows names ${r.method}'s backend`);
      assert.equal(rowsSec.includes(CARD11), ['beta-8ch', 'beta-4ch'].includes(t.id), `${where}: the card-11 link only on the two BETA pages`);
      // #paired-differences
      const pdSec = section(h, 'paired-differences'), shown = contrastsOn(path);
      assert.equal(!!pdSec, shown.length > 0, `${where}: #paired-differences exactly when the payload shows a contrast here`);
      if (pdSec) {
        keep(path, 'paired-differences', lang, pdSec);
        const tables = all(pdSec, /<table class="core-contrasts"/), seen = [];
        for (const tb of tables) {
          const ids = tableRows(tb, lang, where, true);
          const exps = new Set(ids.map(id => X.contrasts.find(c => c.id === id).experiment)), keys = new Set(ids.map(id => X.contrasts.find(c => c.id === id).table));
          assert.ok(exps.size === 1 && keys.size === 1, `${where}: one table per experiment and payload table`);
          seen.push(...ids);
        }
        assert.deepEqual([...seen].sort(), shown.map(c => c.id).sort(), `${where}: exactly the payload's contrasts for this page`);
        if (['beta-8ch', 'beta-4ch'].includes(t.id)) {
          const e1t = tables.filter(tb => tb.includes('data-experiment="e1"'));
          assert.equal(e1t.length, 2, `${where}: E1 prints two tables`);
          assert.ok(e1t.some(tb => /data-table="e1\/vs-cca"/.test(tb) && !decode(tb).includes(LABEL[lang])) && e1t.some(tb => /data-table="e1\/vs-eegnet"/.test(tb) && count(decode(tb), LABEL[lang]) === 1),
            `${where}: E1 vs CCA without the D57 label, vs EEGNet with it once`);
        }
        for (const [a, b] of [['E5/P3', 'E5/S19'], ['E5/P4', 'E5/S21']]) if (shown.some(c => c.id === a))
          assert.ok(tables.some(tb => tb.includes(`data-contrast="${a}"`) && tb.includes(`data-contrast="${b}"`)), `${where}: ${a} and ${b} in one table`);
      }
      // caveats: once on each page the payload names, nowhere else among the protocol pages
      const recOrder = h.includes('id="recording-order"');
      for (const c of allCaveats) {
        const text = norm(say(c.text, lang)), n = count(v, text);
        const want = c.pages.includes(path) && !(c.unless_present === 'p#recording-order' && recOrder) ? 1 : 0;
        assert.equal(n, want, `${where}: ${c.e} ${c.id} prints ${want === 1 ? 'once' : 'nowhere'}`);
        if (want) {
          const home = c.where === 'record' ? section(h, 'record') : c.where === 'paired-differences' ? pdSec : rowsSec;
          assert.ok(vis(home).includes(text), `${where}: ${c.e} ${c.id} sits in its place (${c.where})`);
        }
      }
      if (t.id === 'arithmetic-rest') assert.ok(recOrder, `${where}: #recording-order renders, so C5 does not (M21)`);
      if (t.id === 'mi-rest') assert.equal(count(v, lang === 'en' ? 'Ten people:' : '十名被试：'), 1, `${where}: one "Ten people" sentence (E5 C4 covers E2's caveat 4)`);
      if (t.id === 'idle') {
        const c9 = at(rowsSec, /<li data-caveat="e5\/C9"/), c10 = at(rowsSec, /<li data-caveat="e5\/C10"/);
        assert.ok(c9 && vis(c9).includes('MDM'), `${where}: C9 at MDM's row note`);
        assert.ok(c10 && c10.includes('data-abstain="empty"') && vis(c10).includes(norm(say(C10_EN, lang))), `${where}: C10, the D58 wording, at the empty abstain count`);
        const tb = at(rowsSec, /<table class="idle-differences"/);
        assert.ok(tb && /<thead>/.test(tb), `${where}: the idle count-difference table`);
        const cap = decode(at(tb, /<caption/));
        assert.equal(count(cap, LABEL[lang]), 1, `${where}: the EEGNet label once in the idle table`);
        assert.equal(count(cap, say(X.comparator_labels.csp_lda_idle, lang)), 1, `${where}: the CSP+LDA label once in the idle table`);
        assert.equal(count(decode(tb), LABEL[lang]), 1, `${where}: the EEGNet label nowhere else in the idle table`);
        for (const name of ['TS+LR', 'MDM']) {
          const tr = at(tb, new RegExp(`<tr data-method="${name.replace('+', '\\+')}"`));
          const want = ['EEGNet', 'CSP+LDA'].flatMap(vs => { const d = X.idle_count_differences.find(x => x.name === name && x.versus.name === vs); return [d.idle_false_trigger_trials_difference, d.mi_detected_trials_difference]; });
          assert.deepEqual(figsOf(tr).map(f => [f.file, f.fmt, f.raw]), want.map(v => [CORE, 'int0', v]), `${where}: ${name}: the count differences of the payload, in order`);
          for (const [i, td] of tr.split(/(?=<td\b)/).slice(1).entries()) assert.equal(txt(td), `${want[i] > 0 ? '+' : ''}${siteString(want[i], 'int0')}`, `${where}: ${name}: a signed count`);
        }
      } else assert.ok(!rowsSec.includes('idle-differences'), `${where}: the idle table on the idle page only`);
      // the record and the downloads
      const rec = section(h, 'record');
      for (const e of X.experiments.filter(e => pc.rows.some(r => r.experiment === e.id))) {
        const dl = at(rec, new RegExp(`<dl class="protocol-facts core-record" data-experiment="${e.id}"`));
        assert.ok(dl, `${where}: the record of ${e.id}`);
        const sha = X.provenance.source_sha256[e.id];
        assert.ok(dl.includes(sha.protocol) && dl.includes(sha.audit), `${where}: ${e.id}: protocol and audit SHA-256`);
        for (const b of new Set(pc.rows.filter(r => r.experiment === e.id).map(r => r.backend))) assert.ok(lang === 'zh' && b.endsWith(', training-free') ? decode(dl).includes(b.replace(/, training-free$/, '')) && decode(dl).includes('不需要训练') : decode(dl).includes(b), `${where}: ${e.id}: backend ${b}`);
        if (pc.rows.some(r => r.experiment === e.id && r.interval_95_pct)) assert.equal(txt(at(dl, new RegExp(`<dd data-interval-recipe="${e.id}"`))), say(e.interval_method, lang), `${where}: ${e.id}: its interval recipe named (M40)`);
      }
      const dls = at(h.slice(h.indexOf('id="downloads"')), /<div\b|<p class="citation-note core-downloads"/);
      assert.ok(h.includes(`href="/data/${csvOf(t.id)}" download`) && h.includes(`href="/data/${CORE}" download`), `${where}: the protocol's CSV and the JSON to download`);
      void dls;
      // words and markup
      for (const id of ['core-rows', 'paired-differences']) {
        const s = section(h, id); if (!s) continue;
        const sv = vis(s);
        assert.doesNotMatch(sv.replace(/core-matrix-update-\d{8}/g, ' '), RANK[lang], `${where} #${id}: no ranking word`);
        assert.doesNotMatch(sv.replace(/core-matrix-update-\d{8}/g, ' '), UPDATE_WORDS, `${where} #${id}: no update or version word`);
        assert.doesNotMatch(s, HOSTS, `${where} #${id}: no host or machine word`);
        assert.doesNotMatch(s, ROOTS, `${where} #${id}: no private root`);
        assert.doesNotMatch(sv, NOTE_REFUSED, `${where} #${id}: no decision id or exporter instruction`);
        assert.doesNotMatch(s, /<script\b|\sstyle="|\son[a-z]+="/i, `${where} #${id}: no inline script, style or handler`);
        for (const tb of all(s, /<table\b/)) assert.ok(/<thead>/.test(tb), `${where} #${id}: every table has a <thead>`);
        assert.ok(figsOf(s).every(f => [CORE, csvOf(t.id), 'experiments.json'].includes(f.file)), `${where} #${id}: figures of this file and experiments.json only (G3)`);
      }
    }
  }
  notes.push(`${mvp.tracks.length} protocol pages`);

  // --- dataset and method groups ----------------------------------------------------------------------------------------
  const datasetPages = readdirSync(file('datasets')).filter(d => existsSync(file(`datasets/${d}/index.html`)));
  for (const r of rows) {
    const csv = csvOf(r.track), y = r.idle ? r.idle.correct_command_pct : r.balanced_accuracy_pct;
    const ds = datasetPages.find(d => page(`datasets/${d}/`).includes(`<section class="entity-group" id="g-${r.track}"`));
    assert.ok(ds, `${r.track}: a dataset page carries its group`);
    const mp = X.methods.find(m => m.id === r.method).page;
    for (const [, pfx] of LANGS) {
      const dg = at(page(`${pfx}datasets/${ds}/`), new RegExp(`<section class="entity-group" id="g-${r.track}"`));
      assert.ok(hasFig(dg, csv, 'pct1raw', y), `${pfx}datasets/${ds}/: ${r.name} on ${r.track} from ${csv}`);
      const mh = page(pfx + mp.slice(1)), mg = all(mh, new RegExp(`<section class="entity-group" id="g-[a-z0-9-]*-${r.track}"`)).join('');
      assert.ok(hasFig(mg, csv, 'pct1raw', y), `${pfx}${mp.slice(1)}: ${r.name} on ${r.track} from ${csv}`);
    }
  }
  notes.push(`${rows.length} rows on their dataset and method pages`);

  // --- 3–4. the method pages -------------------------------------------------------------------------------------------
  for (const slug of ['riemannian', 'xdawn']) {
    const path = `/methods/${slug}/`, shown = contrastsOn(path);
    assert.ok(shown.length > 0, `${path}: the payload shows contrasts here`);
    for (const [lang, pfx] of LANGS) {
      const where = `${pfx}methods/${slug}/`, h = page(`${pfx}methods/${slug}/`), v = vis(h);
      const panel = section(h, 'core-matrix-recipe');
      assert.ok(panel, `${where}: #core-matrix-recipe renders`); keep(path, 'core-matrix-recipe', lang, panel);
      assert.ok(!panel.includes('entity-group'), `${where}: the panel holds no entity-group`);
      const seen = [];
      for (const g of new Set(shown.map(c => c.group))) {
        const s = section(panel, g);
        assert.ok(s, `${where}: #${g} renders`);
        const tables = all(s, /<table class="core-contrasts"/);
        for (const tb of tables) seen.push(...tableRows(tb, lang, `${where}#${g}`, false));
      }
      assert.deepEqual([...seen].sort(), shown.map(c => c.id).sort(), `${where}: exactly the payload's contrasts for this page`);
      const vsE = section(panel, 'vs-eegnet');
      const want = slug === 'riemannian' ? ['E5/S1', 'E5/S2', 'E5/S3', 'E5/S4'] : ['E5/S5', 'E5/S6', 'E5/S7', 'E5/S8'];
      assert.deepEqual([...vsE.matchAll(/data-contrast="([^"]+)"/g)].map(m => m[1]), want, `${where}: ${want.join(', ')} under #vs-eegnet`);
      assert.equal(count(decode(vsE), LABEL[lang]), 1, `${where}: the D57 label once beside #vs-eegnet`);
      for (const [a, b] of [['E5/P3', 'E5/S19'], ['E5/P4', 'E5/S21']]) if (shown.some(c => c.id === a))
        assert.ok(all(panel, /<table class="core-contrasts"/).some(tb => tb.includes(`data-contrast="${a}"`) && tb.includes(`data-contrast="${b}"`)), `${where}: ${a} and ${b} in one table`);
      for (const c of allCaveats) {
        const n = count(v, norm(say(c.text, lang)));
        assert.equal(n, c.pages.includes(path) ? 1 : 0, `${where}: ${c.e} ${c.id} ${c.pages.includes(path) ? 'once' : 'absent'}`);
        if (c.pages.includes(path) && !['core-rows', 'paired-differences'].includes(c.where)) assert.ok(vis(section(panel, c.where)).includes(norm(say(c.text, lang))), `${where}: ${c.id} beside #${c.where}`);
      }
      for (const s of X.sensitivity.filter(s => s.pages.includes(path))) {
        const li = at(panel, new RegExp(`<li data-sensitivity="${s.protocol}/${s.method}/${s.arm}"`));
        assert.ok(li && hasFig(li, CORE, 'pct1raw', s.balanced_accuracy_pct) && hasFig(li, CORE, 'pct1raw', s.interval_95_pct[0]) && hasFig(li, CORE, 'pct1raw', s.interval_95_pct[1])
          && hasFig(li, CORE, 'num3', s.macro_f1) && hasFig(li, CORE, 'count', s.subjects), `${where}: the sensitivity line ${s.label}`);
        assert.ok(vis(li).includes(say(s.label, lang)), `${where}: the sensitivity line is labelled`);
      }
      assert.ok(!panel.includes('class="protocol-results"'), `${where}: sensitivity lines never as rows`);
      const sv = vis(panel);
      assert.doesNotMatch(sv.replace(/core-matrix-update-\d{8}/g, ' '), RANK[lang], `${where}: no ranking word in the panel`);
      assert.doesNotMatch(sv.replace(/core-matrix-update-\d{8}/g, ' '), UPDATE_WORDS, `${where}: no update or version word in the panel`);
      assert.doesNotMatch(panel, HOSTS, `${where}: no host or machine word`);
      assert.doesNotMatch(panel, ROOTS, `${where}: no private root`);
      assert.doesNotMatch(panel, /<script\b|\sstyle="|\son[a-z]+="/i, `${where}: no inline script, style or handler`);
      for (const tb of all(panel, /<table\b/)) assert.ok(/<thead>/.test(tb), `${where}: every table has a <thead>`);
      assert.ok(figsOf(panel).every(f => f.file === CORE), `${where}: the panel's figures are leaves of ${CORE}`);
    }
  }
  for (const [, pfx] of LANGS) {
    const h = page(`${pfx}methods/csp-lda/`), p = at(h, /<p class="citation-note core-pointer"/);
    assert.ok(p && p.includes(`href="/${pfx}methods/riemannian/#vs-csp"`) && !p.includes('data-fig'), `${pfx}methods/csp-lda/: one figure-free line to #vs-csp`);
    const fb = page(`${pfx}methods/fbcca/`);
    assert.ok(!fb.includes('#practical-settings') && !page(`${pfx}datasets/beta/`).includes('#practical-settings'), `${pfx}methods/fbcca/ and datasets/beta/: no card-11 link`);
    for (const g of all(fb, /<section class="entity-group"/)) assert.match(vis(g), pfx ? /子带/ : /sub-bands/, `${pfx}methods/fbcca/ ${g.match(/id="([^"]+)"/)[1]}: the group names its recipe (M40)`);
  }
  notes.push('riemannian and xdawn panels');

  // --- 7. withheld values (M29): every figure on this file is a leaf of it ----------------------------------------------
  let coreFigs = 0;
  for (const f of htmlFiles(DIST)) for (const g of figsOf(readFileSync(f, 'utf8')).filter(g => g.file === CORE)) {
    coreFigs++;
    assert.ok(leaves.has(g.raw), `${f.slice(DIST.length)}: ${g.attr} is a leaf of ${CORE}`);
    assert.equal(g.text, siteString(g.raw, g.fmt), `${f.slice(DIST.length)}: ${g.attr} prints its rule string`);
  }
  // The tie strings of this payload where they print (plan 12.1).
  for (const tie of X.rounding.ties) {
    const c = tie.field.match(/^contrasts\[([^\]]+)\]/)?.[1], tr = tie.field.match(/^tracks\[([^\]]+)\]/)?.[1];
    const shownAt = c ? X.contrasts.find(x => x.id === c).pages : tr ? [`/protocols/${tr}/`] : [];
    for (const p of shownAt) for (const [, pfx] of LANGS) {
      const hits = figsOf(page(pfx + p.slice(1))).filter(g => g.raw === tie.value && g.fmt === tie.fmt && (g.file === CORE || g.file === csvOf(tr ?? '')));
      assert.ok(hits.length > 0 && hits.every(g => g.text === tie.prints), `${pfx}${p.slice(1)}: the tie ${tie.field} prints "${tie.prints}"`);
    }
  }
  notes.push(`${coreFigs} figures on ${CORE}`);

  // --- 9. EN and ZH print the same figures per section; the release entry -----------------------------------------------
  for (const [k, s] of Object.entries(sections)) {
    const a = figsOf(s.en ?? '').map(f => f.attr).sort(), b = figsOf(s.zh ?? '').map(f => f.attr).sort();
    assert.deepEqual(b, a, `${k}: the Chinese section prints the English section's figures`);
  }
  for (const [lang, pfx] of LANGS) {
    const arch = page(`${pfx}releases/archive/`), entry = at(arch, new RegExp(`<article class="release-entry" id="${REL}"`));
    assert.ok(entry, `${pfx}releases/archive/: the entry ${REL}`);
    const ev = vis(entry).replace(/[a-z0-9-]+-update-\d{8}|[a-z0-9-]+-\d{8}(?:-[a-z0-9-]+)?\.(?:json|csv)/g, ' ');
    assert.doesNotMatch(ev, RANK[lang], `${pfx}releases/archive/#${REL}: no ranking word`);
    assert.doesNotMatch(ev, UPDATE_WORDS, `${pfx}releases/archive/#${REL}: no update or version word`);
    assert.doesNotMatch(entry, HOSTS, `${pfx}releases/archive/#${REL}: no host or machine word`);
  }

  // --- 10. /data-use/#sources-core-matrix ---------------------------------------------------------------------------------
  const du = section(page('data-use/'), 'sources-core-matrix'), dv = vis(du);
  assert.ok(du, 'data-use: #sources-core-matrix renders');
  const lower = s => (/^[A-Z][a-z]/.test(s) ? s.charAt(0).toLowerCase() + s.slice(1) : s).replace(/\.$/, '');
  assert.ok(du.includes(`href="/releases/#${REL}"`), 'data-use: the release link');
  assert.ok(dv.includes(norm(X.release_record.rights)), 'data-use: the rights sentence');
  for (const n of X.not_published) assert.ok(dv.includes(norm(lower(n))), `data-use: not published, "${n.slice(0, 40)}"`);
  assert.match(dv, /AUROC/, 'data-use: the idle mean test-window AUROC is listed as not published');
  assert.ok(/74a90b2e[0-9a-f]{56}/.test(dv), 'data-use: the pyRiemann wheel');
  assert.ok(dv.includes('read for citation and not executed') && dv.includes('filterbank.m') && /MIT notice/.test(dv), 'data-use: MOABB cited, not executed; the FBCCA credit with its MIT notice');
  assert.ok(dv.includes('1.5.1') && dv.includes('1.2.0'), 'data-use: both braindecode versions');
  assert.ok(hasFig(du, CORE, 'count', 4) && dv.includes(C10_EN), 'data-use: the idle cohort size 4 and C10 (D58)');
  assert.equal(count(dv, X.comparator_labels.one_seed_eegnet), 1, 'data-use: the D57 label once');
  assert.ok(/<tr data-dataset="EESM19/.test(du), 'data-use: the EESM19 row with E2');
  assert.doesNotMatch(du, HOSTS, 'data-use: no host or machine word');
  assert.doesNotMatch(dv, RANK.en, 'data-use: no ranking word');
  for (const tb of all(du, /<table\b/)) assert.ok(/<thead>/.test(tb), 'data-use: every table has a <thead>');
  return { notes, coreFigs, sections: Object.keys(sections).length };
}

if (process.argv[1] && import.meta.url === pathToFileURL(resolve(process.argv[1])).href) {
  const dir = process.argv[2];
  if (!dir) { console.error('usage: node scripts/checks/core-matrix.mjs <build dir>'); process.exit(2); }
  const { notes, coreFigs, sections } = checkCoreMatrix(dir);
  console.log(`PASS: core matrix (${REL}) — home matrix 69 filled, 26 not applicable with their reasons, 17 not run, no lead mark, in EN and ZH; every row of the file on its protocol table, dataset group and method group with its CSV figures, backend labels as the payload gives them, scoring time a dash`);
  console.log(`PASS: core matrix — exactly the payload's paired differences on their pages (one table per experiment and table, P3 with S19 and P4 with S21, readings, the D57 label once per table against an EEGNet cell), caveats once where placed, C5 absent beside #recording-order, C9 and C10 on idle, the idle count differences, records naming the interval recipe`);
  console.log(`PASS: core matrix — ${coreFigs} figures on ${CORE}, each a leaf printed by the rule, no withheld value; ties; ${sections} sections with equal EN and ZH figures; no ranking, update, host or private word; <thead> everywhere; /data-use/#sources-core-matrix (${notes.join('; ')})`);
}
