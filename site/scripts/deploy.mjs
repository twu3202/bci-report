// Deploy dist/ to Cloudflare, confirm production serves the new bytes, then
// tell IndexNow which pages changed.
//
//   npm run deploy                 deploy, verify, ping
//   npm run deploy -- --no-ping    deploy and verify only
//   npm run deploy -- --dry-run    show the verification and IndexNow plan
//   npm run deploy -- --no-deploy  verify production and ping, for a deploy already made
//
// Why each step is here:
//
// Wrangler sometimes prints its success line ("Current Version ID") and then
// never exits (2026-09-27, twice). Piping it through `tail` made a finished
// deploy look hung. This script watches for the success line and ends the
// process itself.
//
// IndexNow (https://www.indexnow.org/documentation) shares one submission with
// Bing, Yandex, Seznam, Naver, Yep and others. Submission alerts search engines
// to updates. The protocol asks for URLs that were added,
// updated or deleted — not the whole site on every deploy — so the script keeps
// a fingerprint of each sitemap page (and of /releases.xml) as it was last submitted
// (.indexnow-state.json, local and git-ignored) and submits only the
// difference. Fingerprints ignore the hashed /_astro/ asset names, so a CSS-only
// change does not resubmit every page. The first run submits everything.
//
// The key is public by design: IndexNow verifies ownership by fetching
// https://<host>/<key>.txt, which public/ ships.
import { createHash } from 'node:crypto';
import { execFile, spawn } from 'node:child_process';
import { existsSync, readFileSync, readdirSync, writeFileSync, createWriteStream } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { join } from 'node:path';

const root = fileURLToPath(new URL('..', import.meta.url));
const dist = join(root, 'dist');
const statePath = join(root, '.indexnow-state.json');
const args = new Set(process.argv.slice(2));
const dryRun = args.has('--dry-run');
const noPing = args.has('--no-ping');
const noDeploy = args.has('--no-deploy');

const die = msg => { console.error(`deploy: ${msg}`); process.exit(1); };
for (const arg of args) {
  if (!['--dry-run', '--no-ping', '--no-deploy'].includes(arg)) die('unknown option: ' + arg);
}
const runCheck = (program, check) => new Promise((resolve, reject) => {
  const child = spawn(program, [check], { cwd: root, stdio: 'inherit' });
  child.on('error', reject);
  child.on('exit', code => code === 0 ? resolve() : reject(new Error(`${check} exited with status ${code}`)));
});

// --- What is about to ship ---------------------------------------------------
if (!existsSync(join(dist, 'sitemap.xml'))) die('dist/ has no sitemap.xml — run `npm run build` first.');
const keyFile = readdirSync(join(root, 'public')).find(f => /^[0-9a-f]{32}\.txt$/.test(f));
if (!keyFile) die('no IndexNow key file (public/<32 hex>.txt).');
const key = keyFile.slice(0, -4);
if (readFileSync(join(root, 'public', keyFile), 'utf8').trim() !== key) die(`${keyFile} must contain exactly its own name.`);
if (!existsSync(join(dist, keyFile))) die(`${keyFile} is missing from dist/ — rebuild.`);

const sitemap = readFileSync(join(dist, 'sitemap.xml'), 'utf8');
const pageUrls = [...sitemap.matchAll(/<loc>([^<]+)<\/loc>/g)].map(m => m[1]);
if (!pageUrls.length) die('sitemap.xml contains no page URLs');
const origin = new URL(pageUrls[0]).origin;
const feedUrl = new URL('releases.xml', origin).href;
// The release feed is not a page, so the sitemap does not list it, but it
// changes exactly when a release does and should be recrawled then.
const urls = [...pageUrls, feedUrl];
const withdrawnDownload = `${origin}/data/real-world-multimodal-20261129.json`;
const fileOf = url => {
  const path = decodeURIComponent(new URL(url).pathname);
  return join(dist, path.endsWith('/') ? `${path}index.html` : path);
};
const markdownUrls = pageUrls.map(u => new URL('index.md', u).href);
const expectedFormats = new Map([
  ...pageUrls.map(u => [u, { mime: 'text/html' }]),
  [feedUrl, { mime: 'application/atom+xml', utf8: true }],
  [new URL('sitemap.xml', origin).href, { mime: 'application/xml' }],
  ...['llms.txt', 'llms-full.txt', 'llms-summary.txt', 'zh/llms.txt', 'CITATION.cff']
    .map(file => [new URL(file, origin).href, { mime: 'text/plain', utf8: true }]),
  [new URL('robots.txt', origin).href, { mime: 'text/plain' }],
  [new URL('catalog.json', origin).href, { mime: 'application/json', utf8: true }],
  ...['search-index-en.js', 'search-index-zh.js']
    .map(file => [new URL(file, origin).href, { mime: 'text/javascript', utf8: true }]),
  ...markdownUrls.map(u => [u, { mime: 'text/markdown', utf8: true }]),
]);
// Cross-check the catalog against the release inputs and the built downloads.
// A missed copy or catalog row must fail locally, before Wrangler or IndexNow.
const filesIn = dir => readdirSync(dir, { withFileTypes: true })
  .filter(entry => entry.isFile()).map(entry => entry.name);
const catalogFile = join(dist, 'catalog.json');
if (!existsSync(catalogFile)) die('catalog.json is missing from dist/ — rebuild.');
const catalog = JSON.parse(readFileSync(catalogFile, 'utf8'));
if (!Array.isArray(catalog.files) || !catalog.files.length || catalog.count !== catalog.files.length) {
  die('catalog.json has an invalid file count.');
}
const catalogFiles = new Set();
for (const { file, url, format, bytes, sha256 } of catalog.files) {
  const mime = file?.endsWith('.csv') ? 'text/csv' : 'application/json';
  if (!/^[\w.-]+\.(json|csv)$/.test(file) || format !== mime ||
      url !== `${origin}/data/${file}` || catalogFiles.has(file)) {
    die('catalog.json has an invalid or duplicate download: ' + file);
  }
  catalogFiles.add(file);
  const path = join(dist, 'data', file);
  if (!existsSync(path)) die('the planned verification file is missing from dist/: ' + url);
  const body = readFileSync(path);
  if (body.length !== bytes || createHash('sha256').update(body).digest('hex') !== sha256) {
    die('catalog.json byte length or SHA-256 differs from dist/: ' + url);
  }
  expectedFormats.set(url, { mime });
}
for (const base of [join(root, 'public'), dist]) {
  for (const file of filesIn(join(base, 'data'))) {
    if (!catalogFiles.has(file)) die('download is missing from catalog.json: ' + file);
  }
  for (const file of filesIn(join(base, 'reproduce')).filter(name => name.endsWith('.zip'))) {
    expectedFormats.set(new URL('reproduce/' + file, origin).href, { mime: 'application/zip' });
  }
}
if (expectedFormats.has(withdrawnDownload)) die('dist/ includes a withdrawn download: ' + withdrawnDownload);
for (const u of expectedFormats.keys()) {
  if (!existsSync(fileOf(u))) die('the planned verification file is missing from dist/: ' + u);
}
const normalise = html => html.replace(/\/_astro\/[^"')\s]+/g, '/_astro/*');
const fingerprint = bytes => createHash('sha256').update(normalise(bytes.toString('utf8'))).digest('hex');
const current = Object.fromEntries(urls.map(u => [u, fingerprint(readFileSync(fileOf(u)))]));

let previous = {};
try { previous = JSON.parse(readFileSync(statePath, 'utf8')).pages ?? {}; } catch { /* first run */ }
const changed = urls.filter(u => previous[u] !== current[u]);
const removed = Object.keys(previous).filter(u => !(u in current));
const toSubmit = [...changed, ...removed];

console.log(`deploy: ${pageUrls.length} pages in the sitemap and ${urls.length - pageUrls.length} feed; ${changed.length} new or changed, ${removed.length} removed since the last submission.`);
if (dryRun) {
  console.log(`deploy: would verify ${expectedFormats.size} responses, including ${markdownUrls.length} Markdown copies and ${catalog.count} catalog downloads.`);
  console.log('deploy: would verify 404 or 410 for ' + withdrawnDownload);
  for (const u of toSubmit) console.log(`  would submit ${u}`);
  process.exit(0);
}

// --- Deploy --------------------------------------------------------------------
const logPath = join(root, '.deploy.log');
if (!noDeploy || !noPing) {
  const venvPython = join(root, '../.venv/bin/python');
  const python = process.env.BCI_REPORT_PYTHON || (existsSync(venvPython) ? venvPython : 'python3');
  await runCheck(process.execPath, 'scripts/check-workbench.mjs').catch(e => die(e.message));
  await runCheck(python, '../pipeline/publication/check_site_artifact.py').catch(e => die(e.message));
}
if (!noDeploy) await new Promise((resolve, reject) => {
  const log = createWriteStream(logPath);
  const child = spawn('npx', ['wrangler', 'deploy'], {
    cwd: root, env: { ...process.env, WRANGLER_SEND_METRICS: 'false' }, stdio: ['ignore', 'pipe', 'pipe'],
  });
  let done = false, output = '';
  const onData = chunk => {
    const text = chunk.toString();
    output += text; log.write(text); process.stdout.write(text);
    if (!done && /Current Version ID/.test(output)) {
      done = true;
      // Give wrangler a moment to exit on its own, then end it.
      setTimeout(() => { if (child.exitCode === null) child.kill('SIGTERM'); resolve(); }, 5000);
    }
  };
  child.stdout.on('data', onData);
  child.stderr.on('data', onData);
  child.on('exit', code => {
    log.end();
    if (done) resolve();
    else reject(new Error(`wrangler exited with ${code} before reporting a version (log: ${logPath})`));
  });
}).catch(e => die(e.message));

// --- Verify production serves these bytes ------------------------------------------
// The edge can briefly serve the previous copy, so retry before calling it a mismatch.
// Ask for gzip or brotli: the edge otherwise answers zstd, which Node's fetch
// hands back still compressed, and every page would look different.
// On a slow or flaky link (2026-10-08) one response body stalled until undici's
// 300-second stream timeout and the uncaught error ended the run before IndexNow:
// each request now gives up after 30 s and counts as a failed attempt, and six
// pages are checked at a time.
const get = u => fetch(u, {
  headers: { 'cache-control': 'no-cache', 'accept-encoding': 'gzip, br' },
  redirect: 'manual',
  signal: AbortSignal.timeout(30_000),
});
const sleep = ms => new Promise(r => setTimeout(r, ms));
// When Node's own request fails (seen on 2026-10-08: connect and body timeouts on
// a link where curl was fine), the same URL is fetched once more with curl. The
// bytes must still equal dist/ exactly; only the transport differs.
const viaCurl = u => new Promise(resolve => execFile('curl', ['-sf', '--compressed', '--max-time', '40',
  '-H', 'cache-control: no-cache', '--write-out', '\n%{http_code}\t%{content_type}', u],
  { encoding: 'buffer', maxBuffer: 64 << 20 }, (err, out) => {
    if (err) { resolve(null); return; }
    const separator = out.lastIndexOf(0x0a);
    const [status, contentType] = out.subarray(separator + 1).toString().split('\t');
    resolve(separator >= 0 && status === '200' ? { body: out.subarray(0, separator), contentType } : null);
  }));
const responseOf = async u => {
  try {
    const res = await get(u);
    if (res.status === 200) {
      return { body: Buffer.from(await res.arrayBuffer()), contentType: res.headers.get('content-type') };
    }
    await res.body?.cancel();
  } catch { /* fall through to curl */ }
  return viaCurl(u);
};
const correctType = (actual, expected) => {
  const [mime, ...params] = (actual ?? '').toLowerCase().split(';').map(part => part.trim());
  return mime === expected.mime && (!expected.utf8 || params.some(part => /^charset\s*=\s*(?:utf-8|"utf-8")$/.test(part)));
};
const statusOf = async u => {
  try {
    const res = await fetch(u, {
      headers: { 'cache-control': 'no-cache' },
      redirect: 'manual',
      signal: AbortSignal.timeout(30_000),
    });
    await res.body?.cancel();
    return res.status;
  } catch {
    return new Promise(resolve => execFile('curl', ['-sS', '-o', '/dev/null', '-w', '%{http_code}',
      '--max-time', '40', '-H', 'cache-control: no-cache', u],
    (err, out) => resolve(err ? null : Number(out))));
  }
};
const mismatched = [];
const queue = [...expectedFormats];
await Promise.all(Array.from({ length: 6 }, async () => {
  for (let target; (target = queue.shift()) !== undefined;) {
    const [u, format] = target;
    const want = readFileSync(fileOf(u));
    let ok = false;
    for (let attempt = 0; attempt < 6 && !ok; attempt++) {
      if (attempt) await sleep(3000);
      const response = await responseOf(u);
      ok = !!response && response.body.equals(want) && correctType(response.contentType, format);
    }
    if (!ok) mismatched.push(u);
  }
}));
let withdrawn = false;
for (let attempt = 0; attempt < 6 && !withdrawn; attempt++) {
  if (attempt) await sleep(3000);
  withdrawn = [404, 410].includes(await statusOf(withdrawnDownload));
}
if (!withdrawn) mismatched.push(withdrawnDownload);
// The key file goes through the same curl fallback: on 2026-10-12 one transient
// failure here stopped a verified deploy before IndexNow.
const keyResponse = await responseOf(`${origin}/${keyFile}`);
const keyLive = keyResponse?.body.toString('utf8').trim() === key;
if (mismatched.length) die(`production does not match dist/ for:\n  ${mismatched.join('\n  ')}\nNothing was submitted to IndexNow.`);
console.log(`deploy: production matches dist/ for ${expectedFormats.size} checked responses, including ${markdownUrls.length} Markdown copies and ${catalog.count} catalog downloads.`);
console.log('deploy: the withdrawn multimodal download is unavailable.');

// --- IndexNow ----------------------------------------------------------------------
if (noPing) { console.log('deploy: --no-ping, IndexNow skipped.'); process.exit(0); }
if (!keyLive) die(`${origin}/${keyFile} is not serving the key; IndexNow would reject the submission.`);
if (!toSubmit.length) { console.log('deploy: no page changed; nothing to submit to IndexNow.'); process.exit(0); }

const body = { host: new URL(origin).host, key, keyLocation: `${origin}/${keyFile}`, urlList: toSubmit };
// On 2026-10-16 Node's POST of all 164 URLs was reset (ECONNRESET) three times while a
// short one went through, and curl sent the same body at once: curl is the fallback here too.
const postViaCurl = json => new Promise(resolve => {
  const child = execFile('curl', ['-s', '-o', '/dev/null', '-w', '%{http_code}', '--max-time', '60', '-X', 'POST',
    '-H', 'content-type: application/json; charset=utf-8', '--data-binary', '@-', 'https://api.indexnow.org/indexnow'],
    (err, out) => resolve(err ? null : { status: Number(out), headers: { get: () => null } }));
  child.stdin.end(json);
});
const json = JSON.stringify(body);
const res = await fetch('https://api.indexnow.org/indexnow', {
  method: 'POST', headers: { 'content-type': 'application/json; charset=utf-8' }, body: json,
}).catch(async e => (await postViaCurl(json)) ?? die(`IndexNow request failed: ${e.message}, and again through curl`));
const meaning = {
  200: 'accepted', 202: 'received; key validation pending', 400: 'invalid format',
  403: 'key not valid', 422: 'URLs do not belong to the host, or the key does not match',
  429: 'too many requests',
}[res.status] ?? 'unexpected response';
console.log(`deploy: IndexNow ${res.status} (${meaning}) for ${toSubmit.length} URL(s).`);
if (res.status === 200 || res.status === 202) {
  writeFileSync(statePath, JSON.stringify({ submittedAt: new Date().toISOString(), pages: current }, null, 2) + '\n');
} else {
  die(`IndexNow did not accept the submission; state left unchanged so the next deploy retries.${res.headers.get('retry-after') ? ` Retry-After: ${res.headers.get('retry-after')}` : ''}`);
}
