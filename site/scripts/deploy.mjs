// Deploy dist/ to Cloudflare, confirm production serves the new bytes, then
// tell IndexNow which pages changed.
//
//   npm run deploy                 deploy, verify, ping
//   npm run deploy -- --no-ping    deploy and verify only
//   npm run deploy -- --dry-run    show what would be pinged; deploy nothing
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
const origin = new URL(pageUrls[0]).origin;
// The release feed is not a page, so the sitemap does not list it, but it
// changes exactly when a release does and should be recrawled then.
const urls = [...pageUrls, ...(existsSync(join(dist, 'releases.xml')) ? [`${origin}/releases.xml`] : [])];
const fileOf = url => {
  const path = decodeURIComponent(new URL(url).pathname);
  return join(dist, path.endsWith('/') ? `${path}index.html` : path);
};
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
  for (const u of toSubmit) console.log(`  would submit ${u}`);
  process.exit(0);
}

// --- Deploy --------------------------------------------------------------------
const logPath = join(root, '.deploy.log');
if (!noDeploy) {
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
const get = u => fetch(u, { headers: { 'cache-control': 'no-cache', 'accept-encoding': 'gzip, br' }, signal: AbortSignal.timeout(30_000) });
const sleep = ms => new Promise(r => setTimeout(r, ms));
// When Node's own request fails (seen on 2026-10-08: connect and body timeouts on
// a link where curl was fine), the same URL is fetched once more with curl. The
// bytes must still equal dist/ exactly; only the transport differs.
const viaCurl = u => new Promise(resolve => execFile('curl', ['-sf', '--compressed', '--max-time', '40', '-H', 'cache-control: no-cache', u],
  { encoding: 'buffer', maxBuffer: 64 << 20 }, (err, out) => resolve(err ? null : out)));
const bodyOf = async u => {
  try { const res = await get(u); if (res.ok) return Buffer.from(await res.arrayBuffer()); } catch { /* fall through to curl */ }
  return viaCurl(u);
};
const mismatched = [];
const queue = [...(changed.length ? changed : urls.slice(0, 3))];
await Promise.all(Array.from({ length: 6 }, async () => {
  for (let u; (u = queue.shift()) !== undefined;) {
    const want = readFileSync(fileOf(u));
    let ok = false;
    for (let attempt = 0; attempt < 6 && !ok; attempt++) {
      if (attempt) await sleep(3000);
      ok = !!(await bodyOf(u))?.equals(want);
    }
    if (!ok) mismatched.push(u);
  }
}));
// The key file goes through the same curl fallback: on 2026-10-12 one transient
// failure here stopped a verified deploy before IndexNow.
const keyBody = await bodyOf(`${origin}/${keyFile}`);
const keyLive = !!keyBody && keyBody.toString('utf8').trim() === key;
if (mismatched.length) die(`production does not match dist/ for:\n  ${mismatched.join('\n  ')}\nNothing was submitted to IndexNow.`);
console.log(`deploy: production matches dist/ for ${changed.length || 3} checked page(s).`);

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
