"""Unit tests for the core-matrix export (release core-matrix-update-20261106).

    cd pipeline/publication && python3 -m unittest test_core_matrix_update -v

They need the maintainer's checkout: the manifest's read-only record copies (or the records themselves) and the
released site files. Each refusal is tested on a mutated copy of the real inputs.
"""
from __future__ import annotations

import copy
import csv
import io
import json
import unittest

import export_core_matrix_update as X
import site_rounding


def inputs():
    manifest, raw = X.load_manifest()
    docs = X.docs_of(X.stage_copies(manifest))
    mvp, csvs, shas = X.released(manifest)
    return manifest, raw, docs, mvp, csvs, shas


class CoreMatrixExport(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.manifest, cls.raw, cls.docs, cls.mvp, cls.csvs, cls.shas = inputs()
        cls.payload, cls.csv_texts = X.build(cls.raw, cls.docs, cls.mvp, cls.csvs, cls.shas)
        cls.served = json.loads(X.OUTPUTS[0].read_bytes())

    # ---------------------------------------------------------------- helpers
    def rebuild(self, docs=None, manifest=None):
        raw = self.raw if manifest is None else json.dumps(manifest, indent=1, ensure_ascii=False).encode()
        return X.build(raw, docs or self.docs, self.mvp, self.csvs, self.shas)

    def refused(self, docs=None, manifest=None, match=None):
        with self.assertRaises(ValueError) as cm:
            self.rebuild(docs=docs, manifest=manifest)
        if match:
            self.assertIn(match, str(cm.exception))

    def scan(self, payload=None, csvs=None):
        withheld = [c['secondary_mean_test_window_auroc'] for c in self.docs['e5']['aggregate']['idle']['idle']]
        X.scan(payload or self.payload, csvs or self.csv_texts, withheld, X.seeds_of(self.docs), [])

    def rows(self):
        return [r for t in self.payload['tracks'] for r in t['rows']]

    # ---------------------------------------------------------------- the served file
    def test_served_bytes_are_this_build(self):
        data = (json.dumps(self.payload, indent=2, ensure_ascii=False) + '\n').encode()
        self.assertEqual(X.OUTPUTS[0].read_bytes(), data)
        self.assertEqual(X.OUTPUTS[1].read_bytes(), data)
        for name, text in self.csv_texts.items():
            self.assertEqual((X.CSV_DIR / name).read_text(), text)
        self.assertEqual(X.check(), [])

    def test_csv_names(self):
        self.assertEqual(sorted(self.csv_texts), sorted(f'core-matrix-20261106-{t}.csv' for t in X.TRACKS))
        for name in self.csv_texts:
            self.assertFalse(name.endswith('-results.csv') or name.startswith('foundation-models-'))

    def test_contract(self):
        p = self.payload
        self.assertEqual((p['schema_version'], p['release_id'], p['status']),
                         ('bci-report-core-matrix-v1', 'core-matrix-update-20261106', 'released'))
        for k in ('release_record', 'not_published', 'provenance', 'placement', 'rights', 'rounding'):
            self.assertIn(k, p)
        self.assertEqual(p['provenance']['manifest_sha256'], X.sha(self.raw))
        self.assertNotIn('internal', p)
        self.assertNotRegex(json.dumps(p, ensure_ascii=False), r'[一-鿿]')

    # ---------------------------------------------------------------- cells (D64, M2)
    def test_counts(self):
        c = self.payload['matrix']['counts']
        self.assertEqual((c['filled'], c['not_applicable'], c['not_run'], c['methods']), (69, 26, 17, 14))
        self.assertEqual(c['filled'] + c['not_applicable'] + c['not_run'], 112)
        self.assertEqual(len(self.payload['matrix']['cells']), 112)
        self.assertEqual(sum(len(t['rows']) for t in self.payload['tracks']), 30)

    def test_applicability(self):
        self.assertEqual(len(X.APPLICABILITY), 26)
        by = {}
        for v in X.APPLICABILITY.values():
            by[v] = by.get(v, 0) + 1
        self.assertEqual(by, {'freq': 12, 'erp': 12, 'csp40': 2})
        rows = {(r['method'], t['id']) for t in self.payload['tracks'] for r in t['rows']}
        released = {(r['id'], t['id']) for t in self.mvp['tracks'] for r in t['rows']}
        self.assertFalse(set(X.APPLICABILITY) & (rows | released))
        for mid, t in X.D64_NOT_RUN:
            cell = next(c for c in self.payload['matrix']['cells'] if c['method_id'] == mid and c['track'] == t)
            self.assertEqual(cell['status'], 'not_run')

    def test_reasons(self):
        r = self.payload['matrix']['reasons']
        self.assertEqual(r['erp']['en'], 'they model the waveform of a stimulus-locked transient potential, and this '
                                         'protocol\'s classes are not defined by one')
        self.assertEqual(r['csp40']['en'], 'The published CSP+LDA recipe is binary and computes one broadband '
                                           'log-variance per spatial filter over the whole window; the 40 BETA targets '
                                           'lie in one 8–15.8 Hz band, 0.2 Hz apart.')

    # ---------------------------------------------------------------- gates
    def test_refuses_a_running_e1_aggregate(self):
        d = copy.deepcopy(self.docs)
        d['e1']['aggregate']['status'] = 'running'
        self.refused(docs=d, match='E1: the aggregate is not complete')

    def test_e2_is_always_in(self):
        d = copy.deepcopy(self.docs)
        d['e2']['audit']['pass'] = False
        self.refused(docs=d, match='E2')
        d = copy.deepcopy(self.docs)
        d['e2']['interpretation_review']['holds'] = ['a hold']
        self.refused(docs=d, match='E2')
        self.assertTrue(all(any(r['experiment'] == 'e2' for r in t['rows'])
                            for t in self.payload['tracks'] if t['id'] != 'idle'))
        self.assertEqual(sum(r['experiment'] == 'e2' for r in self.rows()), 18)

    def test_refuses_a_failing_e5_audit(self):
        d = copy.deepcopy(self.docs)
        d['e5']['audit']['checks'][0]['result'] = 'FAIL'
        self.refused(docs=d, match='E5')

    # ---------------------------------------------------------------- the E2 caveat map (M3)
    def test_e2_map_has_ten_entries(self):
        m = copy.deepcopy(self.manifest)
        m['e2_review_map']['caveats'].pop()
        self.refused(manifest=m, match='ten review caveats')

    def test_e2_map_texts_equal_the_handoff(self):
        m = copy.deepcopy(self.manifest)
        m['e2_review_map']['caveats'][0]['text'] = m['e2_review_map']['caveats'][0]['text'].replace('AdamW', 'Adam')
        self.refused(manifest=m, match='handoff')
        m = copy.deepcopy(self.manifest)
        m['e2_review_map']['caveats'][0]['text'] += ' Once for the 18 cells.'
        self.refused(manifest=m, match='instruction')

    def test_e2_map_refuses_instructions(self):
        m = copy.deepcopy(self.manifest)
        c = m['e2_review_map']['caveats'][2]
        c.update({'maps_to': 'page_text', 'text': 'EEGNet reference (already flagged on the page).'})
        self.refused(manifest=m)

    def test_e2_typed_figures_equal_their_leaves(self):
        d = copy.deepcopy(self.docs)
        cell = next(c for c in d['e2']['aggregate']['cells'] if c['track'] == 'p300-target' and c['method'] == 'deep4net')
        cell['interval_95_pct'] = [50.06, cell['interval_95_pct'][1]]
        self.refused(docs=d, match='caveat 9')
        d = copy.deepcopy(self.docs)
        b = next(b for b in d['e2']['aggregate']['bridges_audit_record'] if b['track'] == 'semantic-target')
        b['delta_pp'] = 0.31
        self.refused(docs=d, match='drift')

    def test_e2_row_notes_from_the_aggregate(self):
        rows = {(t['id'], r['method']): r for t in self.payload['tracks'] for r in t['rows'] if r['experiment'] == 'e2'}
        cells = {(c['track'], X.E2_METHOD_MAP[c['method']]): c for c in self.docs['e2']['aggregate']['cells']}
        c9 = next(c['text'] for c in self.manifest['e2_review_map']['caveats'] if c['index'] == 9)
        for k, r in rows.items():
            want = cells[k].get('note')
            if k == ('p300-target', 'deep4net'):
                want = f'{want} {c9}'
            self.assertEqual(r['note'], want)
        self.assertEqual(rows[('sleep-scalp', 'csp-lda')]['label'], 'CSP+LDA (one-vs-rest CSP)')
        self.assertEqual(rows[('sleep-scalp', 'csp-lda')]['name'], 'CSP+LDA')
        sig = self.docs['e2']['protocol']['methods']['network_signatures']['values']
        for (t, m), r in rows.items():
            self.assertEqual(r['parameters'], sig[f'{t}/{m}']['parameters'] if m != 'csp-lda' else None)

    def test_e2_payload_caveats(self):
        e2 = next(x for x in self.payload['experiments'] if x['id'] == 'e2')
        self.assertEqual([c['id'] for c in e2['caveats']], ['c1', 'c2', 'c5'])
        for c in e2['caveats']:
            self.assertLessEqual(set(c), {'id', 'text', 'where', 'pages', 'table'})
            self.assertNotRegex(c['text'], r'\bD\d{1,2}\b|once for|\(cell note|already flagged')
            self.assertNotRegex(c['text'], r'2026\d{4}')
        self.assertEqual(e2['caveats_covered'], [{'id': 'c4', 'covered_by': 'E5 C4', 'pages': [],
                                                  'check': {'page': '/protocols/mi-rest/', 'starts': 'Ten people:',
                                                            'count': 1}}])
        sec = [c for c in self.payload['contrasts'] if c['id'].startswith('E2/S/')]
        self.assertEqual(len(sec), 7)
        for c in sec:
            self.assertTrue(c['descriptive'])
            self.assertEqual([i['level'] for i in c['intervals']], [0.95])
            self.assertEqual(c['pages'], [])

    # ---------------------------------------------------------------- rows and contrasts
    def test_rows_and_contrasts_name_their_recipe_and_experiment(self):
        for r in self.rows():
            self.assertIn(r['experiment'], ('e1', 'e5', 'e2'))
            self.assertTrue(r['recipe'])
            self.assertIn(r['backend'], set(X.BACKEND_LABEL.values()))
            self.assertIsNone(r['seconds'])
            self.assertIsNone(r['abstain'])
        for c in self.payload['contrasts']:
            self.assertIn(c['experiment'], ('e1', 'e5', 'e2'))
            self.assertEqual(c['interval_method'], 'paired participant bootstrap, 10,000 draws')
            self.assertIn(c['reading'], ('higher', 'lower', 'unresolved'))
        for x in self.payload['experiments']:
            self.assertEqual(x['interval_method'], 'participant bootstrap, 10,000 draws')

    def test_backend_labels(self):
        rows = {(t['id'], r['method']): r['backend'] for t in self.payload['tracks'] for r in t['rows']}
        self.assertEqual(rows[('beta-8ch', 'fbcca')], 'Local Ubuntu / CPU, training-free')
        self.assertEqual(rows[('mi-rest', 'ts-lr')], 'Local Ubuntu / CPU')
        self.assertEqual(rows[('idle', 'mdm')], 'Apple M5 / CPU')
        self.assertEqual(rows[('mi-rest', 'deep4net')], 'Apple M5 / MPS')
        self.assertEqual(rows[('sleep-scalp', 'deep4net')], 'Local Ubuntu / CUDA')
        self.assertEqual(rows[('arithmetic-rest', 'csp-lda')], 'Apple M5 / CPU')
        for t in ('p300-target', 'semantic-target', 'sleep-scalp'):
            self.assertEqual(rows[(t, 'csp-lda')], 'Local Ubuntu / CPU')
        self.assertNotIn('backend', json.dumps(self.manifest['sources']))

    def test_e1(self):
        e1 = next(x for x in self.payload['experiments'] if x['id'] == 'e1')
        self.assertEqual([c['id'] for c in e1['caveats']], ['c1', 'c2', 'c4', 'c5', 'c6'])
        self.assertIn({'id': 'm8', 'text': ('The protocol\'s contrasts.not_contrasted names \'EEGPT rows\', but the '
                                            'published BETA tracks have no EEGPT row; no computation changes.')},
                      e1['errata'])
        c = {x['id']: x for x in self.payload['contrasts'] if x['experiment'] == 'e1'}
        for k in ('E1/C1', 'E1/C3'):
            self.assertEqual(c[k]['table'], 'vs-cca')
            self.assertNotIn('comparator_label', c[k])
        for k in ('E1/C2', 'E1/C4'):
            self.assertEqual(c[k]['table'], 'vs-eegnet')
            self.assertEqual(c[k]['comparator_label'], self.payload['comparator_labels']['one_seed_eegnet'])
        fb = next(r for r in self.rows() if r['method'] == 'fbcca' and r['channels'] == 8)
        self.assertEqual(fb['balanced_accuracy_pct'], 79.08928571428571)

    def test_d57(self):
        label = 'against the matrix\'s one-seed EEGNet cell; training variance not included'
        self.assertEqual(self.payload['comparator_labels']['one_seed_eegnet'], label)
        on = sorted(c['id'] for c in self.payload['contrasts'] if c.get('comparator_label') == label)
        want = ['E1/C2', 'E1/C4'] + [f'E5/S{i}' for i in range(1, 9)] + [
            f'E2/{c["id"]}' for c in self.docs['e2']['aggregate']['contrasts'] if c['role'] == 'primary']
        self.assertEqual(on, sorted(want))
        s = {c['id']: c for c in self.payload['contrasts'] if c['group'] == 'vs-eegnet'}
        self.assertEqual(sorted(s, key=lambda k: int(k[4:])), [f'E5/S{i}' for i in range(1, 9)])
        for i in range(1, 9):
            c = s[f'E5/S{i}']
            self.assertEqual((c['role'], c['anchor'], c['reading_level']), ('secondary', '#vs-eegnet', 0.95))
            self.assertEqual(c['pages'], ['/methods/riemannian/' if i <= 4 else '/methods/xdawn/'])
        d = self.payload['idle_count_differences']
        self.assertEqual([(x['method'], x['versus']['method'], x['idle_false_trigger_trials_difference'],
                           x['mi_detected_trials_difference']) for x in d],
                         [('ts-lr', 'eegnet', 4, 20), ('ts-lr', 'csp-lda', 4, 7), ('mdm', 'eegnet', 1, 20),
                          ('mdm', 'csp-lda', 1, 7)])
        self.assertEqual({x['comparator_label'] for x in d},
                         {label, 'against the published CSP+LDA idle row (deterministic)'})
        self.assertTrue(all(x['interval'] is None for x in d))
        gate = self.manifest['e5_review_map']['d46_gate']
        self.assertEqual(gate['replaced_by'], 'D57')

    def test_idle_rows(self):
        idle = next(t for t in self.payload['tracks'] if t['id'] == 'idle')['rows']
        pub = {r['note'] for r in next(t for t in self.mvp['tracks'] if t['id'] == 'idle')['rows']}.pop()
        for r in idle:
            self.assertEqual(r['subjects'], 4)
            self.assertIsNone(r['abstain'])
            self.assertEqual(r['note'], f'Summed test trials. {pub}')
            self.assertTrue(pub.endswith('Four-person case study; cohort aggregates only, no subgroup or population '
                                         'claim.'))
        rows = list(csv.DictReader(io.StringIO(self.csv_texts['core-matrix-20261106-idle.csv'])))
        self.assertEqual([r['participants'] for r in rows], ['4', '4'])
        self.assertEqual({r['always_abstain_participants'] for r in rows}, {''})
        c10 = next(c for x in self.payload['experiments'] for c in x['caveats'] if c['id'] == 'C10')
        self.assertEqual(c10['text'], 'Left empty: counts of people meeting a criterion print only for cohorts of 10 '
                                      'or more.')
        self.assertEqual(next(c for c in self.manifest['e5_review_map']['caveats'] if c['id'] == 'C10')['reason'], 'D58')

    def test_e5_pairs_and_groups(self):
        c = {x['id']: x for x in self.payload['contrasts']}
        self.assertEqual(c['E5/P3']['pair_with'], ['E5/S19'])
        self.assertEqual(c['E5/P4']['pair_with'], ['E5/S21'])
        self.assertEqual(c['E5/P3']['table'], c['E5/S19']['table'])
        self.assertTrue(c['E5/S39'].get('within_two_points'))
        self.assertEqual(c['E5/S39']['reading'], 'unresolved')
        self.assertEqual(len(self.payload['sensitivity']), 10)
        self.assertTrue(all(len(s['pages']) == 1 and s['pages'][0].startswith('/methods/')
                            for s in self.payload['sensitivity']))

    # ---------------------------------------------------------------- rounding (M1, §12.1)
    def test_known_ties_pinned(self):
        ties = self.payload['rounding']['ties']
        for k in site_rounding.known_ties(payload=X.PAYLOAD):
            if k.source == 'E1':
                # The released EEGNet beta-4ch cell lives in experiments.json; it prints at one decimal.
                eeg = self.docs['e1']['aggregate']['protocols']['beta-4ch']['eegnet_published']
                self.assertEqual(eeg['mean_balanced_accuracy_pct'], k.value)
                self.assertEqual(site_rounding.site(k.value, k.fmt), k.expected)
                continue
            hits = [t for t in ties if t['fmt'] == k.fmt and t['value'] == k.value and t['prints'] == k.expected]
            self.assertTrue(hits, k)
            if k.unsnapped is not None:
                self.assertIn(k.unsnapped, [t.get('unsnapped') for t in hits])
        self.assertEqual(self.payload['rounding']['helper_sha256'], site_rounding.helper_sha256())
        pinned = {('ppr1', -8.75, '−8.8 pp'), ('pct1raw', 52.75, '52.8%'), ('bnd1', -6.75, '−6.8'),
                  ('ppr1', 0.25, '+0.3 pp'), ('ppr1', 8.75, '+8.8 pp'), ('ppr1', 9.25, '+9.3 pp'),
                  ('bnd1', 3.25, '3.3'), ('ppr1', 6.75, '+6.8 pp'), ('bnd1', 10.75, '10.8'), ('bnd1', 16.75, '16.8'),
                  ('bnd1', 3.75, '3.8'), ('bnd1', 0.25, '0.3'), ('bnd1', 6.25, '6.3'), ('bnd1', -0.75, '−0.8'),
                  ('bnd1', 7.75, '7.8'), ('bnd1', -1.25, '−1.3'), ('bnd1', 5.25, '5.3'), ('pct1raw', 50.75, '50.8%'),
                  ('pct1raw', 62.75, '62.8%')}
        self.assertLessEqual(pinned, {(t['fmt'], t['value'], t['prints']) for t in ties})
        # Every tie's stored double prints the rule's string.
        for t in ties:
            self.assertEqual(site_rounding.site(t['value'], t['fmt']), t['prints'])
            self.assertEqual(site_rounding.rule(t['value'], t['fmt']), t['prints'])

    # ---------------------------------------------------------------- refusals
    def test_engineering_keys_refused(self):
        for k in ('wall_seconds', 'near_tie_trials', 'people_bitwise_equal', 'run_facts', 'environment', 'venv'):
            p = copy.deepcopy(self.payload)
            p['tracks'][2]['rows'][0][k] = 1
            with self.assertRaises(ValueError):
                self.scan(payload=p)
        text = json.dumps(self.payload)
        for k in X.REFUSED_KEYS:
            self.assertNotIn(f'"{k}":', text)

    def test_seconds_must_stay_empty(self):
        p = copy.deepcopy(self.payload)
        p['tracks'][0]['rows'][0]['seconds'] = 1.5
        with self.assertRaises(ValueError):
            self.scan(payload=p)
        name = 'core-matrix-20261106-mi-rest.csv'
        rows = list(csv.reader(io.StringIO(self.csv_texts[name])))
        rows[1][X.RESULTS_COLUMNS.index('scoring_seconds')] = '3.2'
        buf = io.StringIO()
        csv.writer(buf, lineterminator='\n').writerows(rows)
        with self.assertRaises(ValueError):
            self.scan(csvs={**self.csv_texts, name: buf.getvalue()})

    def test_withheld_auroc(self):
        auroc = self.docs['e5']['aggregate']['idle']['idle'][0]['secondary_mean_test_window_auroc']
        p = copy.deepcopy(self.payload)
        p['tracks'][1]['rows'][0]['idle']['extra'] = auroc
        with self.assertRaises(ValueError):
            self.scan(payload=p)
        name = 'core-matrix-20261106-idle.csv'
        text = self.csv_texts[name].replace(',6.666666666666667,', f',{auroc!r},', 1)
        self.assertNotEqual(text, self.csv_texts[name])
        with self.assertRaises(ValueError):
            self.scan(csvs={**self.csv_texts, name: text})

    def test_host_and_path_scans(self):
        # The machine label of the E1 handoff, read from the record copy, never spelled here.
        source_label = X.handoff_items(self.docs['e1']['results_handoff'],
                                       '## Caveats to print beside the numbers')[7]['quotes'][0]
        self.assertTrue(X.HOST.search(source_label))
        for bad in (source_label, 'work' + 'station CPU', '/Us' + 'ers/someone/data', 'ICLR', 'the best row',
                    'an updated row'):
            p = copy.deepcopy(self.payload)
            p['tracks'][2]['rows'][0]['backend'] = bad
            with self.assertRaises(ValueError, msg=bad):
                self.scan(payload=p)

    def test_manifest_and_audit_hold_no_private_token(self):
        for path in (X.MANIFEST, X.EXPORT_AUDIT):
            text = path.read_text()
            for rx in (X.HOST, X.LOCAL_ROOTS, X.STATION, X.VENUE):
                self.assertIsNone(rx.search(text), (path.name, rx.pattern[:30]))
        self.assertEqual(set(self.manifest['approval']['localDecisionRecord']),
                         {'file', 'sha256_when_quoted', 'kept_local', 'informational'})
        self.assertTrue(self.manifest['approval']['localDecisionRecord']['informational'])
        self.assertEqual(self.manifest['approval']['ownerDecisions']['file'],
                         'research/publication_review_20261106/owner-decisions.json')

    def test_no_seed_number(self):
        text = json.dumps(self.payload)
        for s in X.seeds_of(self.docs):
            self.assertNotRegex(text, rf'(?<![0-9a-f]){s}(?![0-9a-f])')

    # ---------------------------------------------------------------- CSV
    def test_csv_round_trip(self):
        for t in self.payload['tracks']:
            rows = list(csv.DictReader(io.StringIO(self.csv_texts[t['csv']])))
            self.assertEqual(list(rows[0].keys()), list(X.RESULTS_COLUMNS + X.ADDED_COLUMNS))
            self.assertEqual(len(rows), len(t['rows']))
            for r, j in zip(rows, t['rows']):
                idle = j.get('idle')
                pairs = {'primary_percent': idle['correct_command_pct'] if idle else j['balanced_accuracy_pct'],
                         'secondary_value': idle['idle_false_activation_pct'] if idle else j['macro_f1']}
                if not idle:
                    pairs['descriptive_interval_low_percent'] = j['interval_95_pct'][0]
                    pairs['descriptive_interval_high_percent'] = j['interval_95_pct'][1]
                for k, v in pairs.items():
                    self.assertEqual(r[k], repr(v))
                    self.assertEqual(float(r[k]), v)
                self.assertEqual(r['scoring_seconds'], '')
                self.assertEqual(r['release_id'], 'core-matrix-update-20261106')
                self.assertEqual((r['model'], r['method_id']), (j['name'], j['method']))

    def test_csv_protocol_line_per_method(self):
        """E2 caveat c1's network sentence never describes a CSP+LDA row."""
        e2 = next(x for x in self.payload['experiments'] if x['id'] == 'e2')
        seen = {}
        for t in self.payload['tracks']:
            rows = list(csv.DictReader(io.StringIO(self.csv_texts[t['csv']])))
            for r, j in zip(rows, t['rows']):
                self.assertTrue(r['protocol_line'])
                if r['experiment'] != 'e2':
                    continue
                seen.setdefault(r['method_id'], []).append(r['protocol_line'])
                if r['method_id'] == 'csp-lda':
                    self.assertNotIn('AdamW', r['protocol_line'])
                    self.assertNotIn('epochs', r['protocol_line'])
                    self.assertNotRegex(r['protocol_line'], r'(?i)seed|training run')
                    self.assertIn('CSP', r['protocol_line'])
                    self.assertTrue(j['note'].startswith(r['protocol_line']))
                else:
                    self.assertEqual(r['protocol_line'], e2['protocol_line'])
                    self.assertIn('AdamW', r['protocol_line'])
        self.assertEqual(sorted(seen), ['csp-lda', 'deep4net', 'shallowfbcspnet'])
        self.assertEqual(len(seen['csp-lda']), 4)
        self.assertEqual(len(set(seen['csp-lda'])), 2)
        self.assertEqual(len(seen['shallowfbcspnet']) + len(seen['deep4net']), 14)

    def test_released_files_unchanged(self):
        files = self.manifest['released']['files']
        for rel, digest in files.items():
            self.assertEqual(X.sha((X.PROJECT / rel).read_bytes()), digest)
        self.assertTrue(files['site/src/data/mvp.json'].startswith('113de335'))
        audit = json.loads(X.EXPORT_AUDIT.read_bytes())
        self.assertEqual(audit['status'], 'pass')
        self.assertTrue(audit['e2_included'])
        self.assertEqual(audit['export_sha256'], X.sha(X.OUTPUTS[0].read_bytes()))


if __name__ == '__main__':
    unittest.main()
