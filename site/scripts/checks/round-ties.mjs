// One rounding rule on the built pages (Release Layout Plan M1, §12.1, round summary G1). Run against a built site:
//
//   node scripts/checks/round-ties.mjs <build directory>      (or import { checkRoundTies } and pass the directory)
//
// For every served payload that carries rounding.ties (this round's payloads; each tie {value, fmt, prints} as
// pipeline/publication/site_rounding.store writes it, 'unsnapped' where the record's double was not the half):
//  (a) the tie itself: formatFig prints `prints` for `value` and the exact value rounded half away from zero is the
//      same string (scripts/lib/half-away.mjs siteString and ruleString);
//  (b) every data-fig in the build, English and Chinese, whose src is that payload or one of its CSVs
//      (<stem>.csv, <stem>-<part>.csv) and whose raw equals a tie's value prints the tie's string (or, under another
//      format, that format's rule string); no data-fig prints a tie's unsnapped double;
//  (c) every data-fig on those files prints its raw value's rule string: no stored double sits just short of a half.
// A payload or page this build does not have yet passes with a note.
import { readFileSync, readdirSync, existsSync, statSync } from 'node:fs';
import { resolve, join, relative } from 'node:path';
import { pathToFileURL } from 'node:url';
import { FORMATS, ruleString, siteString } from '../lib/half-away.mjs';

export const ROUND_PAYLOADS = ['core-matrix-20261106.json', 'logpower-ridge-update.json', 'signal-jepa-eegsimpleconv-update.json',
  'foundation-checkpoints-update.json', 'random-init-controls-update.json', 'nsp-components-update.json',
  'electrode-shift-update.json', 'eldbeta-cohort-update.json', 'clinical-aseeg-update.json'];

const decode = s => s.replace(/&(#x[0-9a-f]+|#\d+|amp|lt|gt|quot|apos|nbsp);/gi, (m, e) => {
  if (e[0] === '#') return String.fromCodePoint(e[1].toLowerCase() === 'x' ? parseInt(e.slice(2), 16) : parseInt(e.slice(1), 10));
  return { amp: '&', lt: '<', gt: '>', quot: '"', apos: "'", nbsp: ' ' }[e.toLowerCase()];
});
function walk(dir) {
  const out = [];
  for (const name of readdirSync(dir)) {
    const p = join(dir, name);
    if (statSync(p).isDirectory()) out.push(...walk(p)); else out.push(p);
  }
  return out;
}
/** Every data-fig element of a page: {src, fmt, raw, text}. Fig.astro prints the formatted string as the only child. */
export function figsOf(page) {
  return [...page.matchAll(/<([A-Za-z][A-Za-z0-9-]*)\b[^>]*?\bdata-fig="([^"]*)"[^>]*>([\s\S]*?)<\/\1>/g)].map(m => {
    const parts = decode(m[2]).split('|');
    return { src: parts[0], fmt: parts[1], raw: parts.slice(2).join('|'), text: decode(m[3].replace(/<[^>]+>/g, '')).trim() };
  });
}
const familyOf = file => {
  const stem = file.replace(/\.json$/, '');
  return src => src === file || src === `${stem}.csv` || (src.startsWith(`${stem}-`) && src.endsWith('.csv'));
};

export function checkRoundTies(dirArg) {
  const DIST = resolve(dirArg ?? '');
  if (!dirArg || !existsSync(join(DIST, 'index.html'))) throw new Error('usage: node scripts/checks/round-ties.mjs <build directory>');
  const failures = [], notes = [], counts = { payloads: 0, ties: 0, printed: 0, figs: 0 };
  const dataDir = join(DIST, 'data');
  const served = existsSync(dataDir) ? readdirSync(dataDir).filter(n => n.endsWith('.json')) : [];
  const withTies = [];
  for (const name of served) {
    let doc;
    try { doc = JSON.parse(readFileSync(join(dataDir, name), 'utf8')); } catch { continue; }
    const ties = doc && typeof doc === 'object' && doc.rounding && Array.isArray(doc.rounding.ties) ? doc.rounding.ties : null;
    if (ties) withTies.push({ name, ties, rule: doc.rounding.rule });
    else if (ROUND_PAYLOADS.includes(name)) failures.push(`data/${name}: no rounding.ties array (M1: every payload of this round carries rounding {rule, helper_sha256, ties})`);
  }
  for (const name of ROUND_PAYLOADS) if (!served.includes(name)) notes.push(`data/${name} is not in this build yet`);

  // The pages' figures, once.
  const pages = walk(DIST).filter(f => f.endsWith('.html')).map(f => ({ rel: relative(DIST, f), figs: figsOf(readFileSync(f, 'utf8')) }));

  for (const { name, ties } of withTies) {
    counts.payloads++;
    const inFamily = familyOf(name);
    const figs = pages.flatMap(p => p.figs.filter(g => inFamily(g.src)).map(g => ({ ...g, page: p.rel })));
    counts.figs += figs.length;
    if (!figs.length) notes.push(`no page of this build prints a figure of data/${name} yet`);

    // (a) and (b): the ties.
    for (const [i, t] of ties.entries()) {
      counts.ties++;
      const value = t.value ?? t.stored, prints = t.prints ?? t.expected, fmt = t.fmt;
      const label = `data/${name} rounding.ties[${i}] (${value}${fmt ? ` ${fmt}` : ''})`;
      if (typeof value !== 'number' || typeof prints !== 'string') { failures.push(`${label}: needs a numeric value and its printed string`); continue; }
      if (fmt !== undefined) {
        if (!FORMATS[fmt]) { failures.push(`${label}: unknown format`); continue; }
        if (siteString(value, fmt) !== prints) failures.push(`${label}: formatFig prints ${JSON.stringify(siteString(value, fmt))}, the tie says ${JSON.stringify(prints)}`);
        if (ruleString(value, fmt) !== prints) failures.push(`${label}: the rule gives ${JSON.stringify(ruleString(value, fmt))}, the tie says ${JSON.stringify(prints)}`);
      }
      const at = figs.filter(g => Number(g.raw) === value);
      for (const g of at) {
        if (!FORMATS[g.fmt]) { failures.push(`${g.page}: data-fig ${g.src}|${g.fmt}|${g.raw} has a format the rule does not know`); continue; }
        const want = g.fmt === fmt ? prints : ruleString(value, g.fmt);
        if (g.text !== want) failures.push(`${g.page}: data-fig ${g.src}|${g.fmt}|${g.raw} prints ${JSON.stringify(g.text)}, not ${JSON.stringify(want)} (${label})`);
      }
      counts.printed += at.length;
      if (!at.length && figs.length) notes.push(`${label} is not printed on any page of this build (payload or CSV only)`);
      if (typeof t.unsnapped === 'number') {
        for (const g of figs.filter(g => Number(g.raw) === t.unsnapped)) failures.push(`${g.page}: data-fig ${g.src}|${g.fmt}|${g.raw} prints the unsnapped double of ${label}`);
      }
    }

    // (c): every figure of the payload prints its exact value rounded half away from zero.
    for (const g of figs) {
      if (!FORMATS[g.fmt]) { failures.push(`${g.page}: data-fig ${g.src}|${g.fmt}|${g.raw} has a format the rule does not know`); continue; }
      const raw = Number(g.raw);
      if (!Number.isFinite(raw)) { failures.push(`${g.page}: data-fig ${g.src}|${g.fmt}|${g.raw} has no numeric raw value`); continue; }
      if (FORMATS[g.fmt].kind !== 'fixed') continue;
      const want = ruleString(raw, g.fmt);
      if (g.text !== want) failures.push(`${g.page}: data-fig ${g.src}|${g.fmt}|${g.raw} prints ${JSON.stringify(g.text)}; its exact value rounded half away from zero is ${JSON.stringify(want)}`);
    }
  }
  return { failures, notes, counts, payloads: withTies.map(w => w.name) };
}

if (process.argv[1] && import.meta.url === pathToFileURL(resolve(process.argv[1])).href) {
  let r;
  try { r = checkRoundTies(process.argv[2]); } catch (e) { console.error(String(e.message ?? e)); process.exit(2); }
  for (const n of r.notes) console.log(`NOTE: round-ties — ${n}; passes.`);
  if (r.failures.length) {
    console.error(`FAIL: round-ties — ${r.failures.length} finding(s):\n  ${r.failures.slice(0, 40).join('\n  ')}${r.failures.length > 40 ? `\n  (+${r.failures.length - 40} more)` : ''}`);
    process.exit(1);
  }
  console.log(`PASS: round-ties — ${r.counts.payloads} payload(s) with rounding.ties in this build${r.payloads.length ? ` (${r.payloads.join(', ')})` : ''}: ${r.counts.ties} ties print their strings by formatFig and by the half-away rule, ${r.counts.printed} printed tie figures match, and all ${r.counts.figs} figures on those files print their exact value rounded half away from zero.`);
}
