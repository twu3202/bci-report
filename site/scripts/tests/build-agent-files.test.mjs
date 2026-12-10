import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { test } from 'node:test';
import { fileURLToPath } from 'node:url';

test('agent copies align merged table cells and retain evidence links', t => {
  const dist = mkdtempSync(join(tmpdir(), 'bci-agent-files-'));
  t.after(() => rmSync(dist, { force: true, recursive: true }));
  const origin = 'https://bci.report';
  const script = fileURLToPath(new URL('../build-agent-files.mjs', import.meta.url));
  function page(path, body = '', head = '', lang = 'en') {
    const dir = join(dist, path);
    mkdirSync(dir, { recursive: true });
    writeFileSync(join(dir, 'index.html'), `<html lang="${lang}"><head><title>Fixture</title>
      <link rel="canonical" href="${origin}${path}">${head}</head>
      <body><main><h1>Fixture</h1>${body}</main></body></html>`);
  }
  page('/', '', `<script type="application/ld+json">${JSON.stringify({
    '@type': 'Dataset',
    version: 'fixture', dateModified: '2026-01-01', identifier: '10.0000/fixture',
    sameAs: ['https://github.com/owner/project', 'https://huggingface.co/datasets/owner/project'],
  })}</script>`);
  page('/api/', `<pre>@misc{fixture,</pre>
    <a href="https://raw.githubusercontent.com/owner/project/main/CITATION.cff">Citation</a>
    <a href="https://huggingface.co/spaces/owner/project">Explorer</a>`);
  for (const path of ['/datasets/', '/methods/', '/protocols/', '/releases/', '/releases/archive/', '/topics/', '/jev-style/', '/data-use/']) page(path);

  page('/protocols/fixture/', `
    <table>
      <caption>Protocol values</caption>
      <thead><tr><th>Method</th><th>Balanced accuracy</th><th>Macro F1</th><th>Channels</th><th>People</th><th>Source</th></tr></thead>
      <tbody>
        <tr><th colspan="6" scope="rowgroup">Frozen encoders <a href="#limits">limits</a></th></tr>
        <tr><th><button>BrainOmni Base ↗</button></th><td colspan="2"><strong>Not run</strong></td><td>19</td><td>—</td><td><a href="/data/source.json">source</a></td></tr>
        <tr><th><a href="#benchmarks" data-jump="other">Other model ↗</a></th><td>51.2%</td><td>0.49</td><td>64</td><td>12</td><td>A | B</td></tr>
      </tbody>
    </table>
    <table>
      <thead><tr><th>Method</th><th>Detected</th><th>False activation</th><th>Window BA</th><th>Channels</th><th>People</th></tr></thead>
      <tbody>
        <tr><th>BrainOmni Base</th><td colspan="3">Not run</td><td>19</td><td>—</td></tr>
        <tr><th rowspan="2">Another method</th><td>80%</td><td>50%</td><td>90%</td><td>64</td><td>10</td></tr>
        <tr><td>81%</td><td>51%</td><td>91%</td><td>63</td><td>11</td></tr>
        <tr><th rowspan="0">A third method</th><td colspan="2">No data</td><td>—</td><td>64</td><td>12</td></tr>
        <tr><td colspan="3">No data</td><td>63</td><td>12</td></tr>
      </tbody>
      <tbody><tr><th>Separate group</th><td>82%</td><td>52%</td><td>92%</td><td>62</td><td>12</td></tr></tbody>
    </table>
    <div class="topic-actions"><a class="button" href="#limits">Methods &amp; limits ↓</a></div>
    <nav><a href="#limits">Jump to limits</a></nav>
    <p>Read <a href="#limits">the limitation ↓</a> and <a href="#missing">the source</a>.</p>
    <section id="limits"><h2>Limitations</h2></section>
    <section id="benchmarks"><h2>Benchmarks</h2></section>`);
  page('/zh/protocols/fixture/', '<p>请见<a href="#limits">局限</a>。</p><section id="limits"><h2>局限</h2></section>', '', 'zh-Hans');

  execFileSync(process.execPath, [script, dist]);
  const md = readFileSync(join(dist, 'protocols/fixture/index.md'), 'utf8');
  const rows = md.split('\n');
  for (const expected of [
    'Protocol values',
    '| Frozen encoders [limits](https://bci.report/protocols/fixture/#limits) |  |  |  |  |  |',
    '| BrainOmni Base | **Not run** |  | 19 | — | [source](https://bci.report/data/source.json) |',
    '| Other model | 51.2% | 0.49 | 64 | 12 | A \\| B |',
    '| BrainOmni Base | Not run |  |  | 19 | — |',
    '| Another method | 80% | 50% | 90% | 64 | 10 |',
    '|  | 81% | 51% | 91% | 63 | 11 |',
    '| A third method | No data |  | — | 64 | 12 |',
    '|  | No data |  |  | 63 | 12 |',
    '| Separate group | 82% | 52% | 92% | 62 | 12 |',
    'Read [the limitation](https://bci.report/protocols/fixture/#limits) and the source.',
  ]) assert.ok(rows.includes(expected), expected);
  assert.equal(rows.filter(row => row.includes('Frozen encoders')).length, 1);
  assert.doesNotMatch(md, /Methods & limits|\[Jump to limits\]|#missing|\]\([^)]*#benchmarks\)/);
  const zh = readFileSync(join(dist, 'zh/protocols/fixture/index.md'), 'utf8');
  assert.ok(zh.includes('[局限](https://bci.report/zh/protocols/fixture/#limits)'));
});
