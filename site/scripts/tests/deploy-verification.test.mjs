import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { copyFileSync, mkdirSync, mkdtempSync, rmSync, unlinkSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { dirname, join } from 'node:path';
import { test } from 'node:test';

const origin = 'https://bci-fixture.invalid';
const key = '0'.repeat(32);

test('production verification checks release surfaces and fails closed on incomplete builds', t => {
  const root = mkdtempSync(join(tmpdir(), 'bci-deploy-verify-'));
  t.after(() => rmSync(root, { recursive: true, force: true }));
  function write(path, contents) {
    const file = join(root, path);
    mkdirSync(dirname(file), { recursive: true });
    writeFileSync(file, contents);
  }
  write('public/' + key + '.txt', key);
  write('dist/' + key + '.txt', key);
  write('dist/index.html', 'new English HTML');
  write('dist/zh/index.html', 'new Chinese HTML');
  write('dist/index.md', 'new English Markdown');
  write('dist/zh/index.md', '新版中文 Markdown\n');
  write('dist/sitemap.xml', '<urlset><url><loc>' + origin + '/</loc></url><url><loc>' + origin + '/zh/</loc></url></urlset>');
  write('dist/releases.xml', '<feed/>');
  write('dist/llms.txt', '# index');
  write('dist/llms-full.txt', '# full');
  write('dist/llms-summary.txt', '# digest');
  write('dist/zh/llms.txt', '# 中文');
  write('dist/CITATION.cff', 'cff-version: 1.2.0');
  write('dist/robots.txt', 'User-agent: *');
  write('dist/search-index-en.js', 'export default [];');
  write('dist/search-index-zh.js', 'export default [];');
  const files = [
    ['real-world-multimodal-20261201.json', 'application/json', '{}'],
    ['fresh-result.json', 'application/json', '{"v":2}'],
    ['fresh-table.csv', 'text/csv', 'id,score\n1,2\n'],
  ].map(([file, format, body]) => {
    write('public/data/' + file, body);
    write('dist/data/' + file, body);
    return { file, url: origin + '/data/' + file, format, bytes: Buffer.byteLength(body),
      sha256: createHash('sha256').update(body).digest('hex') };
  });
  const writeCatalog = rows => write('dist/catalog.json', JSON.stringify({ files: rows, count: rows.length }));
  writeCatalog(files);
  const bundle = 'reproduce/bci-report-protocol-audit-20261201.zip';
  write('public/' + bundle, 'bundle bytes');
  write('dist/' + bundle, 'bundle bytes');
  write('public/reproduce/next-release.zip', 'new bundle bytes');
  write('dist/reproduce/next-release.zip', 'new bundle bytes');
  mkdirSync(join(root, 'scripts'));
  const deploy = join(root, 'scripts/deploy.mjs');
  copyFileSync(new URL('../deploy.mjs', import.meta.url), deploy);

  write('fake-fetch.mjs', `
    import cp from 'node:child_process';
    import { readFileSync } from 'node:fs';
    import { syncBuiltinESMExports } from 'node:module';
    import { join } from 'node:path';
    const mode = process.env.BCI_DEPLOY_TEST_MODE;
    cp.execFile = (program, args, options, callback) => {
      const path = new URL(args.at(-1)).pathname;
      if (program !== 'curl' || mode !== 'curl-fallback' || path !== '/zh/index.md') {
        callback(new Error('unexpected child request'));
        return;
      }
      const body = readFileSync(join(process.env.BCI_DEPLOY_TEST_ROOT, 'dist', path));
      callback(null, Buffer.concat([body, Buffer.from('\\n200\\ttext/markdown; charset=utf-8')]));
    };
    syncBuiltinESMExports();
    const originalTimeout = globalThis.setTimeout;
    globalThis.setTimeout = (fn, ms, ...args) => originalTimeout(fn, Math.min(ms, 1), ...args);
    globalThis.fetch = async (input, options) => {
      const url = new URL(input);
      if (url.origin !== 'https://bci-fixture.invalid' || options.method)
        throw new Error('unexpected network or submission request');
      if (mode === 'curl-fallback' && url.pathname === '/zh/index.md') throw new Error('simulated transport failure');
      if (url.pathname === '/data/real-world-multimodal-20261129.json')
        return new Response('', { status: mode === 'still-live' ? 200 : 410 });
      let path = url.pathname;
      if (path.endsWith('/')) path += 'index.html';
      let type = 'text/plain; charset=utf-8';
      if (path.endsWith('.md')) type = 'text/markdown; charset=utf-8';
      if (path.endsWith('.html')) type = 'text/html';
      if (path === '/sitemap.xml') type = 'application/xml';
      if (path === '/releases.xml') type = 'application/atom+xml; charset=utf-8';
      if (path.endsWith('.json')) type = 'application/json';
      if (path === '/catalog.json') type += '; charset=utf-8';
      if (path.endsWith('.csv')) type = 'text/csv';
      if (path.endsWith('.js')) type = 'text/javascript; charset=utf-8';
      if (path.endsWith('.zip')) type = 'application/zip';
      if (mode === 'wrong-mime' && path === '/llms.txt') type = 'text/html';
      if (mode === 'wrong-html-mime' && path === '/zh/index.html') type = 'text/plain';
      if (mode === 'wrong-release-types' && ['/llms-summary.txt', '/zh/llms.txt', '/catalog.json'].includes(path))
        type = type.split(';')[0];
      if (mode === 'wrong-release-types' && path === '/data/fresh-table.csv') type = 'application/json';
      const stale = (mode === 'stale-md' && path === '/zh/index.md') ||
        (mode === 'stale-release' && ['/data/fresh-result.json', '/CITATION.cff', '/search-index-en.js',
           '/search-index-zh.js', '/reproduce/next-release.zip', '/robots.txt'].includes(path));
      const body = stale ? 'stale' : readFileSync(join(process.env.BCI_DEPLOY_TEST_ROOT, 'dist', path));
      return new Response(body, { headers: { 'Content-Type': type } });
    };
  `);
  const run = (mode, ...extra) => spawnSync(process.execPath, ['--import', join(root, 'fake-fetch.mjs'), deploy, '--no-deploy', '--no-ping', ...extra], {
    encoding: 'utf8',
    env: { ...process.env, BCI_DEPLOY_TEST_MODE: mode, BCI_DEPLOY_TEST_ROOT: root },
  });
  const valid = run('valid');
  assert.equal(valid.status, 0, valid.stderr);
  assert.match(valid.stdout, /including 2 Markdown copies/);
  const fallback = run('curl-fallback');
  assert.equal(fallback.status, 0, fallback.stderr);
  const unrecognised = run('valid', '--dryrun');
  assert.equal(unrecognised.status, 1, unrecognised.stderr);
  assert.match(unrecognised.stderr, /unknown option: --dryrun/);
  for (const [mode, ...expectedUrls] of [
    ['stale-md', '/zh/index.md'],
    ['wrong-mime', '/llms.txt'],
    ['wrong-html-mime', '/zh/'],
    ['still-live', '/data/real-world-multimodal-20261129.json'],
    ['wrong-release-types', '/llms-summary.txt', '/zh/llms.txt', '/catalog.json', '/data/fresh-table.csv'],
    ['stale-release', '/data/fresh-result.json', '/CITATION.cff', '/reproduce/next-release.zip',
      '/search-index-en.js', '/search-index-zh.js', '/robots.txt'],
  ]) {
    const result = run(mode);
    assert.equal(result.status, 1, result.stderr);
    for (const path of expectedUrls) assert.ok(result.stderr.includes(origin + path), result.stderr);
    assert.match(result.stderr, /Nothing was submitted to IndexNow/);
  }
  writeCatalog(files.slice(1));
  const missingRow = run('valid', '--dry-run');
  assert.equal(missingRow.status, 1, missingRow.stderr);
  assert.match(missingRow.stderr, /missing from catalog.json: real-world-multimodal/);
  writeCatalog([{ ...files[0], sha256: '0'.repeat(64) }, ...files.slice(1)]);
  const badHash = run('valid', '--dry-run');
  assert.equal(badHash.status, 1, badHash.stderr);
  assert.match(badHash.stderr, /SHA-256 differs from dist/);
  writeCatalog(files);
  unlinkSync(join(root, 'dist', bundle));
  const missingBundle = run('valid');
  assert.equal(missingBundle.status, 1, missingBundle.stderr);
  assert.match(missingBundle.stderr, /planned verification file is missing from dist/);
  assert.ok(missingBundle.stderr.includes(origin + '/' + bundle), missingBundle.stderr);
});
