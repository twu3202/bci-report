// Two site notes beside the core matrix (areas/beside.md 7.4; owner decision D48; plan M20), checked in a built site:
//
//   node scripts/checks/beside-notes.mjs <build dir>        (or import { checkBesideNotes } and pass the dir)
//
// S10, the recording-order limit of Arithmetic & rest: one p#recording-order[data-recording-order="true"] on
// /protocols/arithmetic-rest/ and its Chinese page, and on no other protocol page; after the released limitation (and the
// limitation pointer when there is one) and before #steps; linking the PhysioNet record; naming the files ending _1 and
// _2; carried to the Markdown copy.
// S5, /methods/#scored-beside: after #log-band-power-ridge and before #unmeasured; one li with an id per model, its name in
// English, linking the section that holds its scores (NeuroLM-B the NeuroLM panel and the clinical-groups case, NeuroRVQ
// its panel, EEG-Captioner and AXON the ten-second panel, LaBraM at Scale the further checkpoints, Signal-JEPA and
// EEGSimpleConv their protocol sections while their export is served); every pilot-studies and clinical-groups anchor it
// links is built; no figure and no digit.
import { readFileSync, existsSync } from 'node:fs';
import { resolve, join } from 'node:path';
import { strict as assert } from 'node:assert';
import { pathToFileURL } from 'node:url';

const PHYSIONET = 'https://physionet.org/content/eegmat/1.0.0/';
const ENTRIES = {
  'neurolm-b': { name: 'NeuroLM-B', hrefs: ['/topics/pilot-studies/#neurolm-eegmat', '/topics/clinical-groups/#iesseeg'] },
  'neurorvq': { name: 'NeuroRVQ', hrefs: ['/topics/pilot-studies/#neurorvq'] },
  'eeg-captioner': { name: 'EEG-Captioner', hrefs: ['/topics/pilot-studies/#eegmat-ten-second'] },
  'axon': { name: 'AXON', hrefs: ['/topics/pilot-studies/#eegmat-ten-second'] },
  'labram-at-scale': { name: 'LaBraM at Scale', hrefs: ['/topics/does-pretraining-help/#more-checkpoints'] },
};
const SJESC = {
  'signal-jepa': { name: 'Signal-JEPA', hrefs: ['/protocols/mi-rest/#signal-jepa-eegsimpleconv', '/protocols/arithmetic-rest/#signal-jepa-eegsimpleconv'] },
  'eegsimpleconv': { name: 'EEGSimpleConv', hrefs: ['/protocols/mi-rest/#signal-jepa-eegsimpleconv'] },
};

const decode = s => s.replace(/&#(\d+);/g, (_, d) => String.fromCodePoint(Number(d))).replace(/&quot;/g, '"').replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&amp;/g, '&');
const vis = h => decode(h.replace(/<[^>]+>/g, ' ')).replace(/\s+/g, ' ').trim();
const spanEnd = (h, at) => {
  const tag = h.slice(at + 1).match(/^\w+/)[0], re = new RegExp(`<${tag}\\b|</${tag}>`, 'g');
  re.lastIndex = at; let d = 0, m;
  while ((m = re.exec(h))) { d += m[0].startsWith('</') ? -1 : 1; if (!d) return m.index + m[0].length; }
  return h.length;
};
const el = (h, sel, where) => { const a = h.search(sel); assert.ok(a >= 0, `${where}: ${sel} renders`); return h.slice(a, spanEnd(h, a)); };
const all = (h, sel) => { const out = []; const re = new RegExp(sel.source, 'g'); let m; while ((m = re.exec(h))) out.push(h.slice(m.index, spanEnd(h, m.index))); return out; };

export function checkBesideNotes(distDir) {
  const DIST = resolve(distDir);
  const read = rel => readFileSync(join(DIST, rel), 'utf8');
  const mvp = JSON.parse(read('data/experiments.json'));
  const sjOn = existsSync(join(DIST, 'data/signal-jepa-eegsimpleconv-update.json'));
  let links = 0;
  for (const [lang, pfx] of [['en', ''], ['zh', 'zh/']]) {
    const zh = lang === 'zh', L = zh ? '/zh' : '';
    // S10.
    for (const t of mvp.tracks) {
      const path = `${pfx}protocols/${t.id}/`, h = read(`${path}index.html`);
      const n = (h.match(/id="recording-order"/g) || []).length, flagged = (h.match(/data-recording-order="true"/g) || []).length;
      if (t.id !== 'arithmetic-rest') { assert.equal(n + flagged, 0, `${path}: no recording-order line`); continue; }
      assert.ok(n === 1 && flagged === 1, `${path}: one recording-order line`);
      const p = el(h, /<p\b[^>]*\sid="recording-order"/, path);
      assert.ok(/data-recording-order="true"/.test(p.slice(0, p.indexOf('>'))), `${path}: marked data-recording-order`);
      const at = h.indexOf(p), lim = h.indexOf('class="protocol-limitation"'), ptr = h.indexOf('fm-limitation-pointer'), steps = h.indexOf('id="steps"');
      assert.ok(lim >= 0 && lim < at && (ptr < 0 || ptr < at) && at < steps, `${path}: after the limitation (and its pointer) and before #steps`);
      assert.ok(p.includes(`href="${PHYSIONET}"`), `${path}: links the PhysioNet record`);
      const v = vis(p);
      assert.ok(v.includes('_1') && v.includes('_2'), `${path}: names the files ending _1 and _2`);
      const md = read(`${path}index.md`);
      assert.ok(md.includes(v.split(' ').slice(0, 4).join(' ')) && md.includes(PHYSIONET), `${path}index.md: the recording-order line`);
    }
    // S5.
    const mpath = `${pfx}methods/`, m = read(`${mpath}index.html`);
    const main = m.slice(m.indexOf('<main'), m.indexOf('</main>'));
    const s = el(main, /<section\b[^>]*\sid="scored-beside"/, mpath);
    const at = main.indexOf(s), lp = main.search(/<section\b[^>]*\sid="log-band-power-ridge"/), um = main.indexOf('id="unmeasured"');
    assert.ok(lp >= 0 && lp < at && at < um, `${mpath}#scored-beside: after #log-band-power-ridge and before #unmeasured`);
    assert.ok(!s.includes('data-fig') && !/\d/.test(vis(s)), `${mpath}#scored-beside: no figure and no digit`);
    const want = { ...(sjOn ? SJESC : {}), ...ENTRIES };
    const lis = all(s, /<li\b/);
    assert.deepEqual(lis.map(li => li.match(/^<li\b[^>]*\sid="([^"]+)"/)?.[1]).sort(), Object.keys(want).sort(), `${mpath}#scored-beside: one li with an id per model`);
    for (const li of lis) {
      const id = li.match(/\sid="([^"]+)"/)[1], e = want[id];
      assert.ok(li.includes(`<span lang="en">${e.name}</span>`), `${mpath}#scored-beside li#${id}: the name in English`);
      const hrefs = [...li.matchAll(/href="([^"]+)"/g)].map(x => x[1]);
      assert.deepEqual(hrefs, e.hrefs.map(x => `${L}${x}`), `${mpath}#scored-beside li#${id}: links the sections that hold its scores`);
      for (const x of e.hrefs.filter(x => /^\/topics\/(?:pilot-studies|clinical-groups)\//.test(x))) {
        const [page, anchor] = x.split('#');
        assert.ok(read(`${pfx}${page.slice(1)}index.html`).includes(`id="${anchor}"`), `${mpath}#scored-beside li#${id}: ${x} is built`);
        links++;
      }
    }
    for (const id of Object.keys(SJESC)) if (!sjOn) assert.ok(el(main, /<section\b[^>]*aria-labelledby="unmeasured"/, mpath).includes(`id="${id}"`), `${mpath}#unmeasured: ${id} stays while its export is not served`);
  }
  return { links, sjOn };
}

if (process.argv[1] && import.meta.url === pathToFileURL(resolve(process.argv[1])).href) {
  const dir = process.argv[2];
  if (!dir) { console.error('usage: node scripts/checks/beside-notes.mjs <build dir>'); process.exit(2); }
  const { links, sjOn } = checkBesideNotes(dir);
  console.log(`PASS: beside notes — the recording-order line on /protocols/arithmetic-rest/ alone, in both languages, after the limitation and before #steps, linking the PhysioNet record and naming the _1 and _2 files, in the Markdown copy; /methods/#scored-beside after #log-band-power-ridge and before #unmeasured, one entry per model with its name in English and no figure or digit, ${links} links to built pilot-studies and clinical-groups anchors${sjOn ? ', Signal-JEPA and EEGSimpleConv linking their protocol sections' : ', Signal-JEPA and EEGSimpleConv still in #unmeasured while their export is not served'}.`);
}
