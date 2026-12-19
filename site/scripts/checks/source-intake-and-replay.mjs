import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { parse, TEXT_NODE } from 'ultrahtml';
import { querySelector, querySelectorAll } from 'ultrahtml/selector';

const read = (...parts) => readFileSync(join(process.argv[2], ...parts), 'utf8');
const intake = JSON.parse(read('data', 'source-intake-20261212.json'));
const replay = JSON.parse(read('data', 'eeg-ecg-fusion-20261210.json')).eegmat_pulse_and_fusion.unimodal_pulse_replay;
const visible = node => node.type === TEXT_NODE ? node.value : (node.children ?? []).map(visible).join('');

for (const locale of ['en', 'zh']) {
  const prefix = locale === 'zh' ? 'zh' : '';
  const topic = (slug, ext) => read(prefix, 'topics', slug, 'index.' + ext);
  const panel = querySelector(parse(topic('data-quality', 'html')), 'section#source-intake');
  assert.ok(panel, locale + ' intake panel');
  assert.deepEqual(querySelectorAll(panel, 'time').map(el => el.attributes.datetime), [intake.receipt_date, intake.release_date]);
  const markdown = topic('data-quality', 'md');
  const sources = [intake.scanlon.source.record_url, intake.wang.source.manifest_url, '/data/' + intake.release_id + '.json'];
  const links = querySelectorAll(panel, 'a').map(el => el.attributes.href);
  for (const href of sources) {
    assert.ok(links.includes(href) && markdown.includes(href), locale + ' intake source ' + href);
  }
  const evidence = [
    intake.scanlon.checked.event_code_column, 'trial_type', 'n/a',
    intake.scanlon.checked.event_rows.toLocaleString('en-US'), String(intake.wang.checked.indexed_files_matching_sha256_and_size),
    locale === 'zh' ? '未读取 EEG 波形' : 'Neither check read EEG waveforms',
    locale === 'zh' ? '在线光标轨迹回放' : 'replay of online cursor movement',
  ];
  for (const value of evidence) {
    assert.ok(visible(panel).includes(value) && markdown.includes(value), locale + ' intake evidence ' + value);
  }

  const fusion = parse(topic('eeg-ecg-fusion', 'html'));
  assert.ok(querySelector(fusion, 'a[href="#methods-and-limits"]') && querySelector(fusion, 'section#methods-and-limits'));
  const rows = querySelectorAll(querySelector(fusion, '#eegmat-pulse'), 'tr').map(visible);
  const mdRows = topic('eeg-ecg-fusion', 'md').split('\n').filter(line => line.startsWith('|'));
  const fixed = replay.ecg_fixed.balanced_accuracy_pct.toFixed(2) + '%';
  const ordered = replay.ecg_ordered.balanced_accuracy_pct.toFixed(2) + '%';
  const delta = replay.ecg_full_minus_fixed;
  const formatCi = ci => '[' + ci.map(v => v.toFixed(2)).join(', ') + ']';
  for (const table of [rows, mdRows]) {
    const row = table.find(line => line.includes(locale === 'zh' ? '全打乱自适应 − 静态' : 'full-shuffle adaptive minus fixed'));
    assert.ok(row?.includes(fixed) && row.includes(delta.delta_pp.toFixed(2) + ' pp') && row.includes(formatCi(delta.ci95_pp)));
    assert.ok(!row.includes(ordered), locale + ' full-minus-fixed row mixes baselines');
    assert.ok(table.some(line => line.includes(ordered) && line.includes(formatCi(replay.ecg_ordered.ci95_pct))), locale + ' ordered ECG interval');
  }
}
console.log('PASS: bilingual HTML and Markdown preserve intake evidence, dates, sources and EEGMAT comparator intervals.');
