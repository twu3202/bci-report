// LaBraM at Scale, REVE Small and the Quark-G step as frozen probes (release foundation-checkpoints-update-20261106;
// areas/fm.md §12.2; Release Layout Plan M25–M27, M32, §11; D58), checked in a built site:
//
//   node scripts/checks/foundation-checkpoints.mjs <build dir>      (or import { checkFoundationCheckpoints } and pass the dir)
//
// Every count, list and template is read from the served payload. In both languages:
//  1. every figure of foundation-checkpoints-update.json is a leaf of it, printed by the rounding rule, and sits only in
//     #more-checkpoints (topic and eight protocol pages), #labram-at-scale and #reve-small (and /releases/ pages);
//  2. English and Chinese print the same figures, section by section;
//  3. the topic ladder: C1-avg and C2-avg in one sentence, before the per-protocol table; C1, C2 and C3 × 7 and the
//     seven C4 rows exactly as recorded, in protocol order, the C4 rows under T-C4CAP; the reading sentence T-READ
//     (scoped to Quark-B, L and H) iff ladder.reading.holds; p#fc-quark-g-step holds T-C4AVG immediately followed by
//     T-W, once; T-DEV once; every paragraph or row group holding a C4 figure carries the width clause; no paragraph
//     holds a C4 figure beside C1-avg or C2-avg; no printed value equals a sum of steps, a G − B or a G − L; the
//     Chinese writes 六个数据集; no CUDA Quark-H value anywhere;
//  4. the flag on exactly the flagged cells shown, and REVE Small present iff the payload carries it, under its label,
//     with no eeg-fm-masking text or link beside it;
//  5. idle: the cohort size n = 4 as a protocol fact with trial counts, never a count of people meeting a criterion;
//  6. placement: topic section after #v9-encoders and before #methods-and-limits; protocol sections after #eegpt and
//     before #methods-and-limits on all eight protocol pages, each with Quark-G's cell; method sections after
//     #pretraining-exposure, outside #checkpoints, naming Quark-B, Quark-L, Quark-H and Quark-G and linking the step
//     with no C4 figure;
//  7. counts in the answer, dek, description and card equal the payloads' (furtherModels, furtherCheckpoints);
//  8. terms (MIT, both arXiv links; REVE Small's licence, version and paper when present); no endorsement sentence added;
//  9. markup and words: every table has a header row; no inline script, style attribute or handler; no private path; no
//     ranking, trend, scaling or version word, 'later', 'pending', 'will', 'kill' or the machine word in the sections;
// 10. the Markdown copies carry each section's figures in order; cite blocks and /api/ name the release and file;
//     /data-use/#sources-foundation-checkpoints holds the terms and p#random-init-further.
import { readFileSync, existsSync } from 'node:fs';
import { resolve, join } from 'node:path';
import { strict as assert } from 'node:assert';
import { pathToFileURL } from 'node:url';
import { ruleString } from '../lib/half-away.mjs';

const FILE = 'foundation-checkpoints-update.json';
const TOPIC = 'topics/does-pretraining-help/';
const ANCHOR = 'more-checkpoints';
const WIDTH = { en: '800 to 1600', zh: '从 800 增至 1600' };
const CUDA_QUARK_H_BETA4 = 0.26232142857142865;   // the GPU re-run of Quark-H on beta-4ch: never a cell (X9)
const EN_WORDS = ['zero', 'one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine', 'ten', 'eleven', 'twelve', 'thirteen',
  'fourteen', 'fifteen', 'sixteen', 'seventeen', 'eighteen', 'nineteen', 'twenty', 'twenty-one', 'twenty-two', 'twenty-three', 'twenty-four'];
const FLAG_ZH = '其预训练语料包含本协议的数据集';
const LABEL_ZH = '早期检查点（共 200 轮中的第 15 轮）';

const decode = s => s.replace(/&(#x[0-9a-f]+|#\d+|amp|lt|gt|quot|apos|nbsp);/gi, (m, e) => {
  if (e[0] === '#') return String.fromCodePoint(e[1].toLowerCase() === 'x' ? parseInt(e.slice(2), 16) : parseInt(e.slice(1), 10));
  return { amp: '&', lt: '<', gt: '>', quot: '"', apos: "'", nbsp: ' ' }[e.toLowerCase()];
});
const vis = s => decode(s.replace(/<script[\s\S]*?<\/script>/g, ' ').replace(/<[^>]+>/g, '')).replace(/\s+/g, ' ').trim();
const figsOf = s => [...s.matchAll(/<span data-fig="([^"]*)"[^>]*>([^<]*)<\/span>/g)].map(m => {
  const [src, fmt, ...raw] = decode(m[1]).split('|');
  return { src, fmt, raw: Number(raw.join('|')), rawText: raw.join('|'), text: decode(m[2]) };
});
const count = (hay, needle) => needle ? hay.split(needle).length - 1 : 0;
const sectionOf = (h, id) => {
  const a = h.search(new RegExp(`<section\\b[^>]*\\sid="${id}"`));
  return a < 0 ? '' : h.slice(a, h.indexOf('</section>', a) + 10);
};
const at = (h, id) => h.search(new RegExp(`<section\\b[^>]*\\sid="${id}"`));
const leaves = (x, path = '', out = new Map()) => {
  if (typeof x === 'number') { if (!out.has(x)) out.set(x, []); out.get(x).push(path); }
  else if (Array.isArray(x)) x.forEach((v, i) => leaves(v, `${path}.${i}`, out));
  else if (x && typeof x === 'object') Object.entries(x).forEach(([k, v]) => leaves(v, path ? `${path}.${k}` : k, out));
  return out;
};
const paragraphs = s => [...s.matchAll(/<p\b[^>]*>([\s\S]*?)<\/p>/g)].map(m => m[0]);

export function checkFoundationCheckpoints(dirArg) {
  const DIST = resolve(dirArg ?? '');
  if (!dirArg || !existsSync(join(DIST, 'index.html'))) throw new Error('usage: node scripts/checks/foundation-checkpoints.mjs <build directory>');
  const read = p => readFileSync(join(DIST, p), 'utf8');
  assert.ok(existsSync(join(DIST, 'data', FILE)), `data/${FILE}: served`);
  const P = JSON.parse(read(`data/${FILE}`));
  const FM = JSON.parse(read('data/foundation-models-update.json')).results['foundation-models-v9'];
  const G = P.quark_giant;
  assert.ok(G && G.cells.length === 8 && G.per_protocol.length === 7 && G.step, 'Quark-G: eight cells, seven C4 rows and the step');
  const REVE_SMALL = P.models.some(m => m.id === 'reve-small');
  const LEAVES = leaves(P);
  const c4Raws = new Set([...G.per_protocol.flatMap(r => [r.difference, ...r.interval_95]), G.step.difference, ...G.step.interval_95,
    G.device_note.beta4ch_step, G.device_note.beta4ch_against_displayed]);
  const [C1, C2] = P.ladder.primary;
  const avgRaws = new Set([C1.difference, ...C1.interval_95, C2.difference, ...C2.interval_95]);
  const scored = P.protocols.filter(p => p.type === 'accuracy').map(p => p.id);
  // Sums and cross-size differences no page may print (proportions and percent).
  const cellPct = (model, protocol) => [...P.cells, ...G.cells].find(c => c.model === model && c.protocol === protocol)?.percent?.balanced_accuracy;
  const banned = [C1.difference + C2.difference, ...[C1, C2].map(x => x.difference + G.step.difference), C1.difference + C2.difference + G.step.difference,
    ...scored.flatMap(p => ['quark-base', 'quark-large'].flatMap(m => { const d = cellPct('quark-giant', p) - cellPct(m, p); return [d, d / 100]; })),
    CUDA_QUARK_H_BETA4, CUDA_QUARK_H_BETA4 * 100];
  const flagged = new Set(P.exposure.flagged.map(x => `${x.model}|${x.protocol}`));
  const furtherModels = FM.directory_status.filter(d => /^Evaluated/.test(d.suggested_status)).length + 1;
  const furtherCheckpoints = FM.models.length + P.models.length + 1;
  const T = G.templates;
  const figSets = {};
  const checkSection = (sec, where, lang) => {
    assert.ok(sec, `${where}: the section`);
    const zh = lang === 'zh', text = vis(sec);
    assert.doesNotMatch(sec, /<script|\sstyle="|\son[a-z]+="/i, `${where}: no inline script, style attribute or handler`);
    assert.equal(count(sec, '<table'), count(sec, '<thead>'), `${where}: every table has a header row`);
    assert.doesNotMatch(sec, /\/Users\/|\/home\/|\/Volumes\/|\/mnt\/|\/root\/|\/private\/|\btrx(?:50)?\b|Gal4|BCI_Arena|\btwu\b/i, `${where}: no private path or host`);
    assert.doesNotMatch(text, new RegExp('work' + 'station', 'i'), `${where}: no machine word`);
    assert.doesNotMatch(text, /\b(best|top|winner|beats?|leads?|strongest|weakest|v9|updated|new|added|later|pending|will|soon|kill(?:ed)?|guard|GPU_BUSY|MPS daemon)\b|unresolved|not certified|unseen during pretraining|as the encoders grow|scale hurts|\bscaling\b|ICLR|OpenReview|\b55 ?%/i, `${where}: no ranking, trend or version word`);
    assert.doesNotMatch(text, /最佳|最好|最强|最弱|领先|更新|新增|即将|待定|稍后|待/, `${where}: no ranking or version word in Chinese`);
    assert.doesNotMatch(text, /eeg-fm-masking/i, `${where}: no eeg-fm-masking text`);
    assert.ok(!sec.includes('/methods/eeg-fm-masking/'), `${where}: no eeg-fm-masking link`);
    assert.doesNotMatch(text, /endorse|认可/i, `${where}: no endorsement sentence here`);
    assert.doesNotMatch(text, /abstain|people (?:met|meeting)|满足[^。]*的人数/i, `${where}: no count of people meeting a criterion`);
    for (const f of figsOf(sec).filter(f => f.src === FILE)) {
      assert.ok(LEAVES.has(f.raw), `${where}: ${f.rawText} is a leaf of ${FILE}`);
      assert.equal(f.text, ruleString(f.raw, f.fmt), `${where}: ${f.rawText} prints by the rounding rule`);
      // A figure is a leaf of the audited payload, which holds no sum of steps and no G − B or G − L; a leaf may equal
      // one of those by coincidence, so the computed values are refused where they could be typed, below.
    }
    const typed = vis(sec.replace(/<span data-fig="[^"]*"[^>]*>[^<]*<\/span>/g, ' '));
    for (const b of banned) for (const f of ['pp2', 'sgn2', 'pct1raw'])
      if (Math.abs(b) > 1e-9) assert.ok(!typed.includes(ruleString(b, f)), `${where}: ${ruleString(b, f)} typed — a sum of steps, a Quark-G minus Quark-B or Quark-L, or the CUDA Quark-H value`);
    for (const p of paragraphs(sec)) {
      const raws = figsOf(p).filter(f => f.src === FILE).map(f => f.raw);
      if (raws.some(r => c4Raws.has(r))) {
        assert.ok(vis(p).includes(WIDTH[lang]), `${where}: a paragraph with a C4 figure carries the width clause: "${vis(p).slice(0, 80)}…"`);
        assert.ok(!raws.some(r => avgRaws.has(r)), `${where}: a C4 figure never shares a paragraph with C1-avg or C2-avg`);
      }
    }
    if (zh) assert.doesNotMatch(text, /6 ?个数据集/, `${where}: 六个数据集, never 6 个数据集`);
    // The flag on exactly the flagged cells shown.
    const cells = [...sec.matchAll(/data-fc-cell="([^"]+)" data-flagged="(true|false)"/g)];
    for (const [, key, f] of cells) assert.equal(f === 'true', flagged.has(key), `${where}: ${key} flagged iff the payload flags it`);
    const shown = cells.filter(m => m[2] === 'true').length;
    assert.equal(count(sec, 'class="flag fc-flag"'), shown, `${where}: one flag per flagged cell shown, and none elsewhere`);
    const flagText = zh ? FLAG_ZH : P.exposure.flag_text;
    for (const m of sec.matchAll(/<small class="flag fc-flag">([^<]*)<\/small>|<span class="flag fc-flag">([^<]*)<\/span>/g)) assert.equal(decode(m[1] ?? m[2]), flagText, `${where}: the flag's words`);
    // REVE Small.
    if (!REVE_SMALL) assert.doesNotMatch(text, /REVE Small/, `${where}: no REVE Small while the payload has none`);
    for (const m of sec.matchAll(/<tr data-fc-row="reve-small"[\s\S]*?<\/tr>/g)) {
      const body = sec.slice(sec.lastIndexOf('<tbody', m.index), m.index + m[0].length);
      assert.ok(vis(body).includes(zh ? LABEL_ZH : P.models.find(x => x.id === 'reve-small').label), `${where}: REVE Small's values sit under its label`);
    }
    for (const s of text.split(/(?<=[.。;；])\s*/)) {
      if (/REVE Small/.test(s) && /REVE (?:Base|Large)/.test(s) && /\b(above|below|higher|lower|than)\b|高于|低于/.test(s))
        assert.ok(/reads its input as|输入处理与/.test(s), `${where}: REVE Small is not compared with REVE Base or Large: "${s}"`);
    }
    return figsOf(sec).filter(f => f.src === FILE).map(f => `${f.fmt}|${f.rawText}=${f.text}`);
  };

  for (const [lang, pfx] of [['en', ''], ['zh', 'zh/']]) {
    const zh = lang === 'zh';
    // --- topic ---
    const where = `${pfx}${TOPIC}`, h = read(`${where}index.html`), sec = sectionOf(h, ANCHOR);
    assert.equal(count(h, `id="${ANCHOR}"`), 1, `${where}: one #${ANCHOR}`);
    assert.ok(at(h, ANCHOR) > at(h, 'v9-encoders') && at(h, 'v9-encoders') > 0 && at(h, ANCHOR) < at(h, 'methods-and-limits'), `${where}: after #v9-encoders, before #methods-and-limits`);
    figSets[`${lang}|topic`] = checkSection(sec, where, lang);
    const lead = sec.slice(sec.indexOf('class="fc-ladder-lead"'), sec.indexOf('</p>', sec.indexOf('class="fc-ladder-lead"')));
    assert.deepEqual(figsOf(lead).map(f => f.raw), [C1.difference, ...C1.interval_95, C2.difference, ...C2.interval_95], `${where}: C1-avg and C2-avg in the ladder's lead, nothing else`);
    assert.ok(sec.indexOf('class="fc-ladder-lead"') < sec.indexOf('data-fc-table="steps"'), `${where}: the averages before the per-protocol table`);
    const read_ = sec.match(/<p class="fc-reading">([\s\S]*?)<\/p>/);
    assert.equal(!!read_, P.ladder.reading.holds === true, `${where}: the reading sentence iff ladder.reading.holds`);
    if (read_) assert.ok(vis(read_[1]).includes(zh ? '在 Quark-B、Quark-L 与 Quark-H 之间' : 'among Quark-B, Quark-L and Quark-H'), `${where}: the reading is scoped to Quark-B, L and H`);
    if (!zh) assert.equal(vis(read_?.[1] ?? ''), P.ladder.reading.holds ? T['T-READ'] : '', `${where}: T-READ`);
    const step = sec.match(/<p class="fc-note" id="fc-quark-g-step">([\s\S]*?)<\/p>/);
    assert.ok(step, `${where}: p#fc-quark-g-step`);
    assert.equal(count(h, 'id="fc-quark-g-step"'), 1, `${where}: the step paragraph once`);
    assert.deepEqual(figsOf(step[1]).map(f => f.raw), [G.step.difference, ...G.step.interval_95], `${where}: C4-avg and its interval in the step paragraph`);
    if (!zh) {
      const fill = (id, figs) => T[id].replace(/\{(c4|lo|hi)\}/g, (m, k) => ({ c4: ruleString(G.step.difference, 'pp2'), lo: ruleString(G.step.interval_95[0], 'sgn2'), hi: ruleString(G.step.interval_95[1], 'sgn2') })[k]);
      assert.equal(vis(step[1]), `${fill('T-C4AVG')} ${T['T-W']}`, `${where}: T-C4AVG immediately followed by T-W`);
      assert.equal(count(vis(h), T['T-W']), 1, `${where}: T-W once on the page`);
      for (const id of ['T-REL', 'T-AVG']) assert.equal(count(vis(sec), T[id]), 1, `${where}: ${id} once`);
    } else assert.ok(vis(step[1]).includes('六个数据集') && vis(step[1]).includes(WIDTH.zh), `${where}: the Chinese step paragraph`);
    // The per-protocol table: C1, C2, C3 × 7, then the seven C4 rows as recorded, under T-C4CAP.
    const steps = sec.slice(sec.indexOf('data-fc-table="steps"'), sec.indexOf('</table>', sec.indexOf('data-fc-table="steps"')));
    assert.ok(sec.lastIndexOf('<details', sec.indexOf('data-fc-table="steps"')) > 0, `${where}: the per-protocol table inside <details>`);
    const rows = [...steps.matchAll(/<tr data-fc-step="([^"]+)" data-excludes-zero="(true|false)">([\s\S]*?)<\/tr>/g)];
    const want = [...P.ladder.per_protocol, ...G.per_protocol];
    assert.deepEqual(rows.map(m => m[1]), want.map(r => `${r.id}|${r.protocol}`), `${where}: C1, C2, C3 and C4 rows in protocol order`);
    rows.forEach((m, i) => {
      const r = want[i];
      assert.deepEqual(figsOf(m[3]).map(f => f.raw), [r.people ?? r.cohort_size, r.difference, ...r.interval_95], `${where}: ${m[1]} as recorded`);
      assert.equal(m[2], String(r.excludes_zero), `${where}: ${m[1]} excludes_zero`);
    });
    const c4Group = steps.slice(steps.indexOf('data-fc-group="C4"'));
    assert.ok(vis(c4Group.slice(0, c4Group.indexOf('</tr>'))).includes(WIDTH[lang]) && c4Group.includes('href="#fc-dev"'), `${where}: the C4 rows under T-C4CAP, with the device mark`);
    assert.doesNotMatch(steps, /C3-avg/, `${where}: no C3 average`);
    const c4pp = sec.match(/<p class="fc-note fc-c4pp">([\s\S]*?)<\/p>/);
    assert.ok(c4pp && vis(c4pp[1]).includes(WIDTH[lang]), `${where}: T-C4PP with the width clause`);
    const k = G.per_protocol.filter(r => !r.excludes_zero).length;
    assert.ok(vis(c4pp[1]).includes(zh ? `其余 ${k} 个区间` : `the other ${k} intervals`), `${where}: T-C4PP counts the intervals that include zero`);
    assert.deepEqual(figsOf(c4pp[1]).map(f => f.raw), zh ? [G.multiplicity.intervals, G.multiplicity.expected_excluding_zero_by_chance] : [G.multiplicity.expected_excluding_zero_by_chance, G.multiplicity.intervals], `${where}: T-C4PP's chance count`);
    const dev = sec.match(/<p class="fc-note" id="fc-dev">([\s\S]*?)<\/p>/);
    assert.equal(count(h, 'id="fc-dev"'), 1, `${where}: T-DEV once`);
    assert.deepEqual(figsOf(dev[1]).map(f => f.raw), [G.device_note.beta4ch_step, G.device_note.beta4ch_against_displayed], `${where}: T-DEV's two beta-4ch figures`);
    // Quark-G's eight cells.
    const gRow = sec.match(/<tr data-fc-row="quark-giant">([\s\S]*?)<\/tr>/);
    assert.ok(gRow && gRow[1].includes('href="#fc-dev"'), `${where}: the Quark-G row with its device mark`);
    assert.deepEqual(figsOf(gRow[1]).map(f => f.raw), scored.flatMap(p => { const c = G.cells.find(x => x.protocol === p); return [c.percent.balanced_accuracy, ...c.percent.interval_95]; }), `${where}: Quark-G's seven scored cells`);
    const quarkTable = sec.slice(sec.indexOf('data-fc-table="quark"'), sec.indexOf('</table>', sec.indexOf('data-fc-table="quark"')));
    assert.deepEqual([...quarkTable.matchAll(/data-fc-row="([^"]+)"/g)].map(m => m[1]), ['quark-base', 'quark-large', 'quark-huge', 'quark-giant'], `${where}: Quark-G after Quark-H`);
    const idleTable = sec.slice(sec.indexOf('data-fc-table="idle"'), sec.indexOf('</table>', sec.indexOf('data-fc-table="idle"')));
    const idleCap = idleTable.match(/<caption>([\s\S]*?)<\/caption>/)[1];
    assert.ok(/n = <span data-fig="[^"]*\|count\|4"/.test(idleCap), `${where}: idle states the cohort size n = 4 (D58)`);
    const gIdle = idleTable.match(/<tr data-fc-row="quark-giant"[^>]*>([\s\S]*?)<\/tr>/);
    const gi = G.cells.find(x => x.protocol === 'idle');
    assert.deepEqual(figsOf(gIdle[1]).map(f => f.raw), [gi.idle_false_trigger_trials, gi.idle_trials, gi.mi_detected_trials, gi.mi_trials, gi.percent.mean_window_balanced_accuracy, gi.mean_window_auroc], `${where}: Quark-G's idle row as trial counts`);
    assert.equal(!!sectionOf(h, ANCHOR).includes('id="fc-reve-small"'), REVE_SMALL, `${where}: REVE Small's part iff the payload has it`);
    // Terms.
    const terms = sec.slice(sec.indexOf('class="citation-note fc-terms"'), sec.indexOf('</p>', sec.indexOf('class="citation-note fc-terms"')));
    assert.ok(/MIT/.test(terms) && terms.includes('href="https://arxiv.org/abs/2611.03165"') && terms.includes('href="https://arxiv.org/abs/2405.18765"') && terms.includes('Pan-Junyu/LaBraM-at-Scale @ a0b0ce27'), `${where}: LaBraM at Scale's terms`);
    if (REVE_SMALL) assert.ok(terms.includes('REVE Responsible Use License v1.0') && terms.includes('reve-small @ 3565bdcb') && terms.includes('href="https://arxiv.org/abs/2510.21585"'), `${where}: REVE Small's terms`);
    // Counts in the answer, dek, description and card.
    const sa = h.indexOf('<section class="short-answer"'), answer = vis(h.slice(sa, h.indexOf('</section>', sa)));
    const desc = decode(h.match(/<meta name="description" content="([^"]*)"/)[1]);
    const cap = s => s[0].toUpperCase() + s.slice(1);
    if (zh) {
      assert.ok(answer.includes(`另外 ${furtherModels} 个基础模型（共 ${furtherCheckpoints} 个编码器检查点`), `${where}: the answer's counts`);
      assert.ok(desc.includes(`另外 ${furtherCheckpoints} 个编码器检查点中`), `${where}: the description's count`);
      assert.ok(vis(h).includes(`另外 ${furtherModels} 个基础模型（其中有 LaBraM at Scale 的 Quark 序列）`), `${where}: the dek's count`);
    } else {
      assert.ok(answer.includes(`${cap(EN_WORDS[furtherModels])} further foundation models — ${EN_WORDS[furtherCheckpoints]} encoder checkpoints`), `${where}: the answer's counts`);
      assert.ok(desc.includes(`Of ${EN_WORDS[furtherCheckpoints]} further encoder checkpoints`), `${where}: the description's count`);
      assert.ok(vis(h).includes(`${cap(EN_WORDS[furtherModels])} further foundation models, LaBraM at Scale’s Quark ladder among them`), `${where}: the dek's count`);
    }
    assert.equal(count(vis(h), zh ? '脑力负荷数据的记录顺序' : 'Mental workload’s recording order'), 1, `${where}: the EEGMAT recording-order limit once`);
    for (const card of [`${pfx}topics/index.html`, `${pfx}index.html`]) {
      const ch = read(card), a = ch.search(/<a class="topic-entry-card" href="(?:\/zh)?\/topics\/does-pretraining-help\/"/);
      if (a < 0) continue;
      assert.ok(vis(ch.slice(a, ch.indexOf('</a>', a))).includes(zh ? `另外 ${furtherCheckpoints} 个检查点` : `${furtherCheckpoints} further checkpoints`), `${card}: the card counts ${furtherCheckpoints} further checkpoints`);
    }
    // Figures of this file only in its sections.
    const outside = figsOf(h.replace(sec, '')).filter(f => f.src === FILE);
    assert.equal(outside.length, 0, `${where}: no figure of ${FILE} outside #${ANCHOR}`);
    // Markdown copy, in order.
    const md = read(`${where}index.md`);
    let pos = md.indexOf(vis(sec.slice(sec.indexOf('<h2'), sec.indexOf('</h2>'))));
    assert.ok(pos >= 0, `${where}index.md: the section's heading`);
    for (const s of [ruleString(C1.difference, 'pp2'), ruleString(G.step.difference, 'pp2'), ruleString(G.device_note.beta4ch_step, 'pp2')]) {
      const p = md.indexOf(s, pos); assert.ok(p >= 0, `${where}index.md: ${s} in order`); pos = p;
    }
    assert.ok(/data-releases="[^"]*\bfoundation-checkpoints-update-20261106\b/.test(h), `${where}: the cite block names the release`);

    // --- protocol pages ---
    for (const p of P.protocols) {
      const w = `${pfx}protocols/${p.id}/`, ph = read(`${w}index.html`), ps = sectionOf(ph, ANCHOR);
      assert.equal(count(ph, `id="${ANCHOR}"`), 1, `${w}: one #${ANCHOR}`);
      assert.ok(at(ph, ANCHOR) > at(ph, 'eegpt') && at(ph, 'eegpt') > 0 && at(ph, ANCHOR) < at(ph, 'methods-and-limits'), `${w}: after #eegpt, before #methods-and-limits`);
      figSets[`${lang}|${p.id}`] = checkSection(ps, w, lang);
      const g = ps.match(/<tr data-fc-row="quark-giant"[^>]*>([\s\S]*?)<\/tr>/);
      assert.ok(g && g[1].includes('Local Ubuntu / CUDA'), `${w}: Quark-G's row with its backend`);
      const gc = G.cells.find(x => x.protocol === p.id);
      if (p.type === 'accuracy') {
        assert.deepEqual(figsOf(g[1]).map(f => f.raw), [gc.percent.balanced_accuracy, ...gc.percent.interval_95, gc.macro_f1], `${w}: Quark-G's cell`);
        const short = ps.match(/<p class="citation-note fc-note" id="fc-dev-short">([\s\S]*?)<\/p>/);
        assert.ok(short && vis(short[1]).includes(WIDTH[lang]) && g[1].includes('href="#fc-dev-short"'), `${w}: T-DEV-SHORT beside Quark-G's row, with the width clause`);
        assert.equal(figsOf(short[1]).length, 0, `${w}: T-DEV-SHORT states no step`);
      } else {
        assert.deepEqual(figsOf(g[1]).map(f => f.raw), [gc.idle_false_trigger_trials, gc.idle_trials, gc.mi_detected_trials, gc.mi_trials, gc.percent.mean_window_balanced_accuracy, gc.mean_window_auroc], `${w}: Quark-G's idle row as trial counts`);
        assert.ok(/n = <span data-fig="[^"]*\|count\|4"/.test(ps), `${w}: the cohort size n = 4 (D58)`);
      }
      for (const r of ps.matchAll(/data-fc-step="C[12]\|/g)) assert.fail(`${w}: per-protocol C1/C2 rows print here, so the C4 row must too (${r[0]})`);
      assert.equal(figsOf(ph.replace(ps, '')).filter(f => f.src === FILE).length, 0, `${w}: no figure of ${FILE} outside #${ANCHOR}`);
      assert.ok(ps.includes(`href="/data/${FILE}" download`) && ps.includes(`releases/#${P.release_id}"`), `${w}: the file and the release`);
      assert.ok(ps.includes(`/topics/does-pretraining-help/#fc-ladder"`), `${w}: the pointer to the ladder`);
      assert.ok(/data-releases="[^"]*\bfoundation-checkpoints-update-20261106\b/.test(ph), `${w}: the cite block names the release`);
      const pmd = read(`${w}index.md`);
      assert.ok(pmd.includes(ruleString(gc.percent?.balanced_accuracy ?? gc.percent.mean_window_balanced_accuracy, 'pct1raw')), `${w}index.md: Quark-G's cell`);
    }

    // --- method pages ---
    for (const [slug, id, present] of [['labram', 'labram-at-scale', true], ['reve', 'reve-small', REVE_SMALL]]) {
      const w = `${pfx}methods/${slug}/`, mh = read(`${w}index.html`), ms = sectionOf(mh, id);
      assert.equal(!!ms, present, `${w}: #${id} iff its model is in the payload`);
      if (!ms) { assert.equal(figsOf(mh).filter(f => f.src === FILE).length, 0, `${w}: no figure of ${FILE}`); continue; }
      assert.ok(at(mh, id) > at(mh, 'pretraining-exposure') && at(mh, 'pretraining-exposure') > 0, `${w}: after #pretraining-exposure`);
      const cp = sectionOf(mh, 'checkpoints');
      assert.ok(!cp.includes(`id="${id}"`) && !cp.includes('data-fc-checkpoint'), `${w}: outside #checkpoints`);
      figSets[`${lang}|${slug}`] = checkSection(ms, w, lang);
      assert.ok(!figsOf(ms).some(f => c4Raws.has(f.raw) || avgRaws.has(f.raw)), `${w}: no ladder or C4 figure`);
      if (slug === 'labram') {
        assert.ok(vis(ms).includes(zh ? 'Quark-B、Quark-L、Quark-H 与 Quark-G' : 'Quark-B, Quark-L, Quark-H and Quark-G'), `${w}: the encoders named from the payload`);
        assert.ok(ms.includes('/topics/does-pretraining-help/#fc-quark-g-step"'), `${w}: the link to the Quark-G step`);
        assert.ok(ms.includes('href="https://arxiv.org/abs/2611.03165"') && ms.includes('href="https://arxiv.org/abs/2405.18765"'), `${w}: both arXiv links`);
      } else assert.ok(ms.includes('reve-small @ 3565bdcb') && ms.includes('href="https://arxiv.org/abs/2510.21585"'), `${w}: REVE Small's terms`);
      assert.ok(/data-releases="[^"]*\bfoundation-checkpoints-update-20261106\b/.test(mh), `${w}: the cite block names the release`);
      assert.equal(figsOf(mh.replace(ms, '')).filter(f => f.src === FILE).length, 0, `${w}: no figure of ${FILE} outside #${id}`);
    }
    assert.ok(read(`${pfx}api/index.html`).includes(FILE), `${pfx}api/: the file`);
  }
  for (const k of Object.keys(figSets).filter(k => k.startsWith('en|'))) assert.deepEqual(figSets['zh' + k.slice(2)].slice().sort(), figSets[k].slice().sort(), `${k.slice(3)}: the same figures in English and Chinese`);
  // /data-use/ (English only).
  const du = read('data-use/index.html'), ds = sectionOf(du, 'sources-foundation-checkpoints');
  assert.ok(ds, 'data-use/: #sources-foundation-checkpoints');
  assert.ok(ds.includes('id="random-init-further"'), 'data-use/: p#random-init-further');
  assert.ok(ds.includes('Pan-Junyu/LaBraM-at-Scale @ a0b0ce27') && /MIT/.test(ds) && vis(ds).includes('Quark-G') && /not distributed|No weights/i.test(vis(ds)), 'data-use/: the Quark-G weights terms beside the others, not distributed');
  assert.equal(/REVE Small/.test(vis(ds)), REVE_SMALL, 'data-use/: REVE Small\'s terms iff present');
  assert.doesNotMatch(vis(ds), new RegExp('work' + 'station', 'i'), 'data-use/: no machine word');
  return { reveSmall: REVE_SMALL, sections: Object.keys(figSets).length };
}

if (process.argv[1] && import.meta.url === pathToFileURL(resolve(process.argv[1])).href) {
  const dir = process.argv[2];
  if (!dir) { console.error('usage: node scripts/checks/foundation-checkpoints.mjs <build dir>'); process.exit(2); }
  const { reveSmall, sections } = checkFoundationCheckpoints(dir);
  console.log(`PASS: foundation checkpoints — #more-checkpoints on /topics/does-pretraining-help/ and all eight protocol pages, #labram-at-scale${reveSmall ? ' and #reve-small' : ' (REVE Small absent, as the payload)'} in both languages (${sections} sections): every figure a leaf of ${FILE} printed by the rounding rule and only in these sections; the same figures in English and Chinese; C1-avg and C2-avg in the lead, T-READ scoped to Quark-B, L and H, p#fc-quark-g-step with T-C4AVG then T-W once, the C1/C2/C3 and seven C4 rows as recorded with the width clause beside every C4 figure, T-C4PP and T-DEV once; Quark-G's eight cells on the topic and protocol pages; the flag on exactly the flagged cells; idle as the cohort of four with trial counts; no step sum, G − B, G − L or CUDA Quark-H value; the counts, terms, Markdown copies, cite blocks, /api/ and /data-use/.`);
}
