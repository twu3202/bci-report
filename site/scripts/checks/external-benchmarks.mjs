import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { parse, TEXT_NODE } from 'ultrahtml';
import { querySelector, querySelectorAll } from 'ultrahtml/selector';

const read = (...parts) => readFileSync(join(process.argv[2], ...parts), 'utf8');
const id = 'external-benchmarks-20261212';
const file = id + '.json';
const payload = JSON.parse(read('data', file));
assert.equal(payload.release_id, id);
assert.equal(payload.release_date, '2026-12-12');
assert.equal(payload.schema_version, 'bci-report-external-benchmarks-v1');

const zhCopy = JSON.parse(readFileSync(new URL('../../src/data/external-benchmarks-zh-20261212.json', import.meta.url), 'utf8'));
const visible = node => node.type === TEXT_NODE ? node.value : (node.children ?? []).map(visible).join('');
const printed = (value, unit) => {
  const sign = value > 0 ? '+' : value < 0 ? '−' : '';
  if (unit === 'pp') return sign + Math.abs(value).toFixed(2) + ' pp';
  if (unit === 'AUROC' || unit === 'tail fraction') return value.toFixed(3);
  if (unit === 'delta AUROC') return (value >= 0 ? '+' : '−') + Math.abs(value).toFixed(3);
  assert.equal(unit, '%');
  return value.toFixed(2) + '%';
};
assert.ok(Array.isArray(payload.studies) && payload.studies.length);
assert.equal(new Set(payload.studies.map(s => s.id)).size, payload.studies.length);
for (const study of payload.studies) {
  assert.ok(Number.isInteger(study.n_participants) && study.n_participants > 1);
  assert.ok(Number.isInteger(study.n_test_windows) && study.n_test_windows >= study.n_participants);
  assert.equal(new Set(study.rows.map(row => row.label)).size, study.rows.length);
  for (const row of study.rows) {
    assert.equal(row.n_participants, study.n_participants);
    assert.ok(Number.isFinite(row.estimate));
    if (row.interval_95 !== null) {
      assert.equal(row.interval_95.length, 2);
      assert.ok(row.interval_95.every(Number.isFinite) && row.interval_95[0] <= row.interval_95[1]);
    }
  }
}

for (const prefix of ['', 'zh/']) {
  const local = english => prefix ? zhCopy[english] : english;
  const page = 'methods/protocol-audit/';
  const section = '#external-benchmarks';
  const target = '/' + prefix + page + section;
  const methods = parse(read(prefix, page, 'index.html'));
  const markdown = read(prefix, page, 'index.md');
  const regions = querySelectorAll(methods, section);
  assert.equal(regions.length, 1, target);
  const panel = regions[0];
  assert.ok(querySelector(panel, 'h2'), target + ' result heading');
  const download = '/data/' + file;
  assert.ok(querySelector(panel, 'a[href="' + download + '"]') && markdown.includes(download), target + ' aggregate download');
  assert.equal(querySelectorAll(panel, 'article').length, payload.studies.length);
  for (const study of payload.studies) {
    const article = querySelector(panel, 'article#' + study.id);
    assert.equal(visible(querySelector(article, 'h3')), local(study.title));
    for (const copy of [study.design, study.reading]) {
      assert.ok(local(copy) && visible(article).includes(local(copy)) && markdown.includes(local(copy)), target + ' study text');
    }
    const rows = querySelectorAll(article, 'tbody tr');
    assert.ok(rows.length > 0 && rows.length === study.rows.length, target + ' ' + study.id);
    study.rows.forEach((row, i) => {
      const cells = querySelectorAll(rows[i], 'td');
      const estimate = printed(row.estimate, row.unit);
      assert.equal(visible(querySelector(rows[i], 'th')), local(row.label));
      assert.equal(visible(cells[0]), estimate);
      const bounds = row.interval_95?.map(v => printed(v, row.unit));
      assert.equal(visible(cells[1]).trim(), bounds ? bounds.join(prefix ? ' 至 ' : ' to ') : prefix ? '未估计' : 'Not estimated');
      assert.ok(markdown.includes(estimate) && markdown.includes(local(row.label)), target + ' Markdown row ' + local(row.label));
    });
    for (const ref of study.references) {
      assert.ok(querySelector(article, 'a[href="' + ref.url + '"]') && markdown.includes(ref.url), target + ' ' + ref.url);
    }
  }
  for (const check of payload.intake_checks) {
    assert.equal(check.n_participants, 2);
    assert.ok(local(check.finding) && visible(panel).includes(local(check.finding)) && markdown.includes(local(check.finding)));
  }
  const citation = querySelector(methods, 'section.cite-page');
  assert.ok(citation.attributes['data-releases'].split(' ').includes(id), target + ' release citation');

  for (const path of ['topics/data-quality/', 'topics/eeg-ecg-fusion/', 'releases/', 'releases/archive/']) {
    const html = parse(read(prefix, path, 'index.html'));
    assert.ok(querySelector(html, 'a[href="' + target + '"]'), prefix + path + ' result link');
    assert.ok(read(prefix, path, 'index.md').includes(target), prefix + path + ' Markdown result link');
  }
}

console.log('PASS: external benchmark download, citations and result links in both languages.');
