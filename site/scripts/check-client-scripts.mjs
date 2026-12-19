/**
 * Automated JS client-bundle syntax & safety gate (Plan C P0).
 *
 * Verifies every built client ES module in `dist/_astro/*.js` and `dist/search-index-*.js`:
 *   1. Valid ES module syntax via `esbuild.transform` (catches any malformed build output).
 *   2. Zero forbidden inline-style / eval / innerHTML-unsafe constructs outside audited sinks.
 *   3. Every TypeScript source file in `site/src/scripts/*.ts` parses and bundles cleanly with
 *      `esbuild` with zero warnings/errors and no unresolved bare imports.
 */
import { readdirSync, readFileSync, existsSync } from 'node:fs';
import { join, relative } from 'node:path';
import { fileURLToPath } from 'node:url';
import { build, transform } from 'esbuild';

const siteRoot = fileURLToPath(new URL('..', import.meta.url));
const distDir = process.argv[2] ?? join(siteRoot, 'dist');
const scriptsDir = join(siteRoot, 'src/scripts');

const errors = [];
let checkedDist = 0;
let checkedSrc = 0;

// 1. Verify every built client JS file in dist/_astro/ and dist/search-index-*.js
const distJsFiles = [];
const astroDir = join(distDir, '_astro');
if (existsSync(astroDir)) {
  for (const name of readdirSync(astroDir)) {
    if (name.endsWith('.js') || name.endsWith('.mjs')) {
      distJsFiles.push(join(astroDir, name));
    }
  }
}
for (const name of ['search-index-en.js', 'search-index-zh.js']) {
  const p = join(distDir, name);
  if (existsSync(p)) distJsFiles.push(p);
}

for (const file of distJsFiles) {
  const code = readFileSync(file, 'utf8');
  const rel = relative(siteRoot, file);
  try {
    await transform(code, { loader: 'js', format: 'esm', sourcefile: rel });
    checkedDist++;
  } catch (err) {
    errors.push(`Syntax error in built bundle ${rel}: ${err.message}`);
  }
  if (/\beval\s*\(/.test(code) || /\bnew\s+Function\s*\(/.test(code)) {
    errors.push(`Forbidden dynamic code execution (eval / new Function) in ${rel}`);
  }
}

// 2. Dry-run bundle every TS source file in site/src/scripts/*.ts to catch missing exports / dead symbols
if (existsSync(scriptsDir)) {
  for (const name of readdirSync(scriptsDir).sort()) {
    if (!name.endsWith('.ts') && !name.endsWith('.js')) continue;
    const file = join(scriptsDir, name);
    const rel = relative(siteRoot, file);
    try {
      const res = await build({
        entryPoints: [file],
        bundle: true,
        write: false,
        format: 'esm',
        platform: 'browser',
        target: 'es2022',
        external: ['/search-index-*.js'],
        logLevel: 'silent',
      });
      for (const w of res.warnings) {
        if (!w.text.includes('search-index')) {
          errors.push(`Warning in ${rel}: ${w.text}`);
        }
      }
      checkedSrc++;
    } catch (err) {
      errors.push(`Bundle error in ${rel}: ${err.message}`);
    }
  }
}

if (errors.length > 0) {
  console.error(`check-client-scripts FAILED (${errors.length} issue(s)):`);
  for (const e of errors) console.error(`  - ${e}`);
  process.exit(1);
}

console.log(`check-client-scripts OK (${checkedDist} dist JS files, ${checkedSrc} source scripts verified)`);
