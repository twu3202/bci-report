import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { parse, TEXT_NODE } from 'ultrahtml';
import { querySelector, querySelectorAll } from 'ultrahtml/selector';

const contents = (...parts) => readFileSync(join(process.argv[2], ...parts), 'utf8');
const release = 'pursue-ke-wang-20261212';
const file = release + '.json';
const result = JSON.parse(contents('data', file));
const words = JSON.parse(readFileSync(new URL('../../src/data/pursue-ke-wang-zh-20261212.json', import.meta.url)));
const visible = node => node.type === TEXT_NODE ? node.value : (node.children ?? []).map(visible).join('');
const show = (x, unit) => {
  if (unit === '%') return x.toFixed(2) + '%';
  if (unit === 'pp') return (x === 0 ? '' : x > 0 ? '+' : '−') + Math.abs(x).toFixed(2) + ' pp';
  if (unit === 'delta AUROC') return (x >= 0 ? '+' : '−') + Math.abs(x).toFixed(3);
  assert.ok(['AUROC', 'tail fraction', 'dB'].includes(unit), unit);
  return x.toFixed(3).replace(/^-/, '−');
};
assert.equal(result.schema_version, 'bci-report-paired-eeg-studies-v1');
assert.equal(result.release_id, release);
assert.match(result.manifest_sha256, /^[a-f0-9]{64}$/);
assert.deepEqual(result.studies.map(study => study.id), ['pursue', 'ke', 'wang']);

const page = 'methods/pursue-ke-wang/';
for (const prefix of ['', 'zh/']) {
  const local = en => {
    const value = prefix ? words[en] : en;
    assert.ok(value, 'Missing localized string: ' + en);
    return value;
  };
  const doc = parse(contents(prefix, page, 'index.html'));
  const md = contents(prefix, page, 'index.md');
  const home = parse(contents(prefix, 'index.html'));
  const homeMd = contents(prefix, 'index.md');
  assert.equal(querySelectorAll(doc, '#paired-studies').length, 1);
  assert.ok(querySelector(doc, '#paired-studies a[href="/data/' + file + '"][download]'));
  assert.ok(querySelector(doc, 'section.cite-page').attributes['data-releases'].split(' ').includes(release));
  for (const study of result.studies) {
    const studyLink = '/' + prefix + page + '#' + study.id;
    assert.ok(querySelector(home, '[data-three-studies] a[href="' + studyLink + '"]') && homeMd.includes(studyLink));
    const topic = {pursue:'protocols/p300-target/',ke:'topics/new-ssvep-frequencies/',wang:'topics/later-sessions/'}[study.id];
    assert.ok(querySelector(parse(contents(prefix, topic, 'index.html')), 'a[href="' + studyLink + '"]'));
    assert.ok(contents(prefix, topic, 'index.md').includes(studyLink));
    const article = querySelector(doc, '#paired-studies #' + study.id);
    assert.equal(visible(querySelector(article, 'h2')), local(study.title));
    for (const value of [study.finding, study.design, study.limitations]) {
      assert.ok(visible(article).includes(local(value)) && md.includes(local(value)));
    }
    const tables = querySelectorAll(article, 'details.comparison');
    assert.equal(tables.length, study.groups.length);
    study.groups.forEach((group, i) => {
      const region = tables[i];
      assert.equal(Object.hasOwn(region.attributes, 'open'), i === 0);
      assert.ok(querySelector(region, 'summary h3'));
      assert.equal(visible(querySelector(region, 'h3')), local(group.title));
      assert.ok(visible(region).includes(local(group.note)));
      const rows = querySelectorAll(region, 'tbody tr');
      assert.ok(group.rows.length > 0 && rows.length === group.rows.length);
      group.rows.forEach((row, j) => {
        const cells = querySelectorAll(rows[j], 'td');
        assert.equal(visible(querySelector(rows[j], 'th')), local(row.label));
        assert.ok(Number.isInteger(row.n_participants) && row.n_participants >= 2);
        assert.equal(visible(cells[0]), row.n_participants.toLocaleString('en-US'));
        const estimate = show(row.estimate, row.unit);
        assert.equal(visible(cells[1]), estimate);
        const interval = row.interval_95?.map(v => show(v, row.unit));
        assert.equal(visible(cells[2]).trim(), interval ? interval.join(prefix ? ' 至 ' : ' to ') : prefix ? '未估计' : 'Not estimated');
        assert.ok(md.includes(local(row.label)) && md.includes(estimate));
      });
    });
    for (const ref of study.references) {
      assert.ok(querySelector(article, 'a[href="' + ref.url + '"]') && md.includes(ref.url));
    }
  }
  for (const route of ['releases/', 'releases/archive/', 'methods/protocol-audit/']) {
    assert.ok(contents(prefix, route, 'index.md').includes('/' + prefix + page), route);
  }
  for (const route of ['api/', 'releases/archive/', page]) {
    assert.ok(contents(prefix, route, 'index.md').includes('/data/' + file), route);
  }
}
console.log('PASS: three paired EEG studies, source credits, cohort denominators, intervals and navigation in both languages.');
