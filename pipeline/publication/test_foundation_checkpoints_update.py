"""Tests for the foundation-checkpoints export (release foundation-checkpoints-update-20261106).

Fixtures are the real E4 and Quark-G follow-up records, read from their read-only copies; the variants change one fact
in a deep copy. Covers: the full branch (E4 + Quark-G with REVE Small) and the branch without REVE Small, each built,
refused where it must be and recomputed by the independent export audit; X1 (the Quark-G rows are the recorded rows),
X3 and X6 (the width clause and 'dataset-weighted'), X4 (Quark-G idle: the cohort size, no criterion count), X9 (no
re-run Quark-H value); the reading sentence; no chained or G−B / G−L value; the flag and label strings; the payload's
rounding ties against KNOWN_TIES; the manifest and the export audit free of private and venue tokens.

    cd pipeline/publication && python3 -m unittest test_foundation_checkpoints_update -v
"""
from __future__ import annotations

import copy
import json
import re
import unittest
from fractions import Fraction
from unittest import mock

import audit_foundation_checkpoints_export as A
import export_foundation_checkpoints_update as X
import site_rounding
from ssvep_followups import blocks_cca

LOCAL_ROOTS = re.compile(r'/(?:Volumes|Users|home|mnt|media|private|tmp|srv|root)/|(?:^|[\s(])~/', re.IGNORECASE)
HOST = re.compile(r'trx|gal4|bci_arena|\btwu\b|hy-trx50|workstation|\.local\b|192\.168\.|\b100\.\d+\.\d+\.\d+\b',
                  re.IGNORECASE)
VENUE = re.compile(r'\biclr\b|openreview|neurips|\bsubmission|\banonymous\b|under review', re.IGNORECASE)
REVIEW_WORD = re.compile(r'\breview(?:s|ed|er|ers)?\b', re.IGNORECASE)
FC = 'foundation-checkpoints-update.json'
# Leaves of this payload that sit on an exact half and are not yet in site_rounding.KNOWN_TIES (reported for x-guards):
# Atom-L semantic-target interval lower (record 0.5125000000000001) and REVE Small mi-rest interval lower (0.5824999999999999).
EXTRA_TIES = {(51.25, 'pct1raw', '51.3%'), (58.25, 'pct1raw', '58.3%')}
REVE_EXTRA = (58.25, 'pct1raw', '58.3%')


def strings(value, path=''):
    for p, v in X.walk(value, path):
        if isinstance(v, str):
            yield p, v


def serial(manifest):
    return (json.dumps(manifest, indent=1, ensure_ascii=False) + '\n').encode()


class Fixture(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.manifest_raw = X.MANIFEST.read_bytes()
        cls.manifest = json.loads(cls.manifest_raw)
        cls.docs = X.load_docs(cls.manifest)
        cls.recs, cls.shas = A.load(cls.manifest)
        cls.full = X.build(cls.manifest, cls.docs)
        cls.agg4 = cls.docs['e4']['aggregate']
        cls.agg4g = cls.docs['e4g']['aggregate']

    def build(self, mutate=None, manifest=None):
        docs = copy.deepcopy(self.docs)
        if mutate:
            mutate(docs)
        return X.build(manifest or self.manifest, docs)

    def no_reve_manifest(self):
        m = copy.deepcopy(self.manifest)
        m.pop('reve_small_receipt')
        m['reve_small_excluded'] = {'reason': 'the export-stage re-extraction receipt is not pinned'}
        return m

    def no_reve_docs(self, docs):
        docs['receipt'] = None

    def audit(self, payload, manifest):
        data = X.serialized(payload)
        raw = self.manifest_raw if manifest is self.manifest else serial(manifest)
        return A.audit(data, data, raw, self.recs, self.shas)


class FullBranch(Fixture):
    def test_the_served_copies_are_this_build(self):
        data = X.serialized(self.full)
        for out in X.OUTPUTS:
            self.assertEqual(out.read_bytes(), data, out)

    def test_audit_recomputes_the_full_branch(self):
        record = self.audit(self.full, self.manifest)
        self.assertEqual(record['status'], 'pass')
        self.assertTrue(record['reve_small']['included'])
        self.assertEqual(record['quark_giant']['c4pp_lists'],
                         {'lower': ['arithmetic-rest', 'sleep-scalp'], 'higher': ['beta-8ch'], 'include_zero': 4,
                          'largest_two': ['sleep-scalp', 'arithmetic-rest']})

    def test_shape(self):
        p = self.full
        self.assertEqual(p['schema_version'], 'bci-report-foundation-checkpoints-update-v1')
        self.assertEqual(p['release_id'], 'foundation-checkpoints-update-20261106')
        self.assertEqual([m['id'] for m in p['models']],
                         ['quark-base', 'quark-large', 'quark-huge', 'atom-large', 'molecule-large', 'reve-small'])
        self.assertEqual(len(p['cells']), 48)
        g = p['quark_giant']
        self.assertEqual(len(g['cells']), 8)
        self.assertEqual([r['id'] for r in g['per_protocol']], ['C4'] * 7)
        self.assertEqual(g['step']['id'], 'C4-avg')
        self.assertEqual(g['multiplicity'], {'intervals': 7, 'expected_excluding_zero_by_chance': 0.35, 'excluding_zero': 3})
        self.assertEqual(g['publication_decision'], {'ids': ['D54', 'D60']})
        self.assertEqual(g['model']['backend'], 'Local Ubuntu / CUDA')
        self.assertEqual(g['model']['checkpoint']['sha256'],
                         'fe75959108ba07f0b435898dc43ceefca1de6b92b4f77c0486a6bec670ed835e')
        self.assertTrue(all(c['backend'] == 'Local Ubuntu / CPU' for c in p['cells']))
        self.assertTrue(all(c['backend'] == 'Local Ubuntu / CUDA' for c in g['cells']))
        self.assertEqual(p['methods_note']['gpu_check'], g['templates']['T-METH'])
        self.assertEqual(sorted(g['records_sha256']), sorted(X.E4G_RECORDS))
        self.assertNotIn('not_run', p)
        self.assertFalse(any(n['contrast'] == 'C4' for n in p['ladder']['not_computed']))

    def test_flag_and_label_strings(self):
        p = self.full
        flagged = {(c['model'], c['protocol']) for c in p['cells'] if c['exposure']['flag']}
        self.assertEqual(flagged, {(m, q) for m in ('atom-large', 'molecule-large')
                                   for q in ('mi-rest', 'idle', 'arithmetic-rest', 'p300-target', 'semantic-target')})
        self.assertTrue(all(c['exposure']['flag'] == "its pretraining corpus includes this protocol's dataset"
                            for c in p['cells'] if c['exposure']['flag']))
        reve = [r for r in p['models'] + p['cells'] if r.get('id', r.get('model')) == 'reve-small']
        self.assertEqual(len(reve), 9)
        self.assertTrue(all(r['label'] == 'early checkpoint (epoch 15 of 200)' for r in reve))
        self.assertFalse(any('label' in r for r in p['models'] + p['cells'] if r.get('id', r.get('model')) != 'reve-small'))
        text = X.serialized(p).decode()
        self.assertNotIn('eeg-fm-masking', text.lower())
        for word in ('55%', 'ICLR', 'OpenReview', 'v9', 'updated', 'workstation', 'trx'):
            self.assertNotIn(word.lower(), text.lower(), word)
        self.assertIsNone(blocks_cca.REFUSED_TEXT.search(text.replace('-update-', ' ')))


class WithoutReveSmall(Fixture):
    def test_builds_without_any_reve_small_item(self):
        m = self.no_reve_manifest()
        p = self.build(self.no_reve_docs, m)
        self.assertEqual(len(p['cells']), 40)
        self.assertEqual([x['id'] for x in p['models']], ['quark-base', 'quark-large', 'quark-huge', 'atom-large',
                                                         'molecule-large'])
        self.assertNotRegex(X.serialized(p).decode(), re.compile(r'reve[ _-]?small|early checkpoint|3565bdcb', re.IGNORECASE))
        self.assertEqual(p['methods_note']['reextraction'][0]['published_cell'], 'REVE Base, arithmetic and rest')
        self.assertEqual(p['placement']['methods'], [{'page': '/methods/labram/', 'anchor': 'labram-at-scale'}])
        self.assertNotIn('reve_small_check', p['methods_note'])
        self.assertNotIn('reve_small', p['rights'])
        self.assertNotIn('reve_small_receipt_sha256', p['provenance'])
        self.assertEqual(len(p['quark_giant']['cells']), 8)
        record = self.audit(p, m)
        self.assertEqual(record['status'], 'pass')
        self.assertFalse(record['reve_small']['included'])
        ties = {(t['value'], t['fmt'], t['prints']) for t in p['rounding']['ties']}
        self.assertNotIn(REVE_EXTRA, ties)

    def test_an_unmatched_receipt_needs_a_recorded_reason(self):
        def not_run(docs):
            docs['receipt'] = dict(docs['receipt'], result='not_run')
        with self.assertRaises(ValueError):
            self.build(not_run)
        m = copy.deepcopy(self.manifest)
        m['reve_small_excluded'] = {'reason': 'the receipt result is not_run'}
        p = self.build(not_run, m)
        self.assertEqual(len(p['cells']), 40)
        self.assertEqual(self.audit(p, m)['status'], 'pass')

    def test_a_pinned_receipt_and_an_exclusion_are_refused_together(self):
        m = copy.deepcopy(self.manifest)
        m['reve_small_excluded'] = {'reason': 'x'}
        with self.assertRaises(ValueError):
            self.build(manifest=m)


class QuarkGiant(Fixture):
    def test_x1_rows_are_the_recorded_rows(self):
        rows = {r['protocol']: r for r in self.agg4g['contrasts']}
        for r in self.full['quark_giant']['per_protocol']:
            rec = rows[r['protocol']]
            self.assertEqual(r['difference'], rec['mean_difference'])
            self.assertEqual(r['interval_95'], rec['interval95'])
            self.assertEqual(r['excludes_zero'], rec['excludes_zero'])
            self.assertEqual(r['cohort_size'], rec['cohort_size'])
        step, rec = self.full['quark_giant']['step'], self.agg4g['primary_summaries'][0]
        self.assertEqual((step['difference'], step['interval_95'], step['excludes_zero']),
                         (rec['dataset_weighted_mean_difference'], rec['interval95'], rec['excludes_zero']))
        # Never recomputed from the cells shown: on beta-4ch the shown cells give another value.
        g = {c['protocol']: c for c in self.full['quark_giant']['cells']}
        h = {c['protocol']: c for c in self.full['cells'] if c['model'] == 'quark-huge'}
        b4 = next(r for r in self.full['quark_giant']['per_protocol'] if r['protocol'] == 'beta-4ch')
        shown = g['beta-4ch']['balanced_accuracy'] - h['beta-4ch']['balanced_accuracy']
        self.assertNotEqual(b4['difference'], shown)
        self.assertEqual(self.full['quark_giant']['device_note'],
                         {'beta4ch_step': b4['difference'], 'beta4ch_against_displayed': shown})
        self.assertEqual(site_rounding.site(b4['difference'], 'pp2'), '+0.61 pp')
        self.assertEqual(site_rounding.site(shown, 'pp2'), '+0.60 pp')
        self.assertEqual(site_rounding.site(step['difference'], 'pp2'), '−2.33 pp')
        self.assertEqual([site_rounding.site(v, 'sgn2') for v in step['interval_95']], ['−3.30', '−1.32'])

    def test_x3_x6_width_clause_and_dataset_weighted(self):
        t, slots = self.full['quark_giant']['templates'], self.full['quark_giant']['slots']
        self.assertEqual(list(t), ['T-LADDER-H3', 'T-READ', 'T-C4AVG', 'T-W', 'T-REL', 'T-AVG', 'T-C4CAP', 'T-C4PP',
                                   'T-DEV', 'T-DEV-SHORT', 'T-METH', 'T-R4'])
        c4_prefix = ('quark_giant.per_protocol', 'quark_giant.step', 'quark_giant.device_note')
        holders = {tid for tid, s in t.items() if any(slots[n].startswith(c4_prefix) for n in re.findall(r'\{(\w+)\}', s))}
        self.assertEqual(holders, {'T-C4AVG', 'T-C4PP', 'T-DEV', 'T-R4'})
        for tid in ('T-C4AVG', 'T-W', 'T-C4CAP', 'T-C4PP', 'T-DEV', 'T-R4'):
            self.assertIn('800 to 1600', t[tid], tid)
        for tid in ('T-C4AVG', 'T-R4'):
            self.assertIn('dataset-weighted', t[tid])
        for tid in ('T-DEV-SHORT', 'T-METH'):
            self.assertEqual(re.findall(r'\{(\w+)\}', t[tid]), [], tid)
        for name, path in slots.items():
            leaf = A.at(self.full, path)
            self.assertTrue(isinstance(leaf, list) if path == 'quark_giant.per_protocol' else isinstance(leaf, (int, float)),
                            name)
        self.assertEqual(self.full['required_limitations'][0], {'id': 'probe-width', 'text': t['T-W']})

    def test_a_template_with_a_step_figure_and_no_width_clause_is_refused(self):
        bad = dict(X.TEMPLATES, **{'T-C4AVG': X.TEMPLATES['T-C4AVG'].replace('800 to 1600', '800 and 1600')})
        with mock.patch.object(X, 'TEMPLATES', bad):
            with self.assertRaises(ValueError):
                self.build()

    def test_refused_words_in_composed_text(self):
        for word in ('on the workstation GPU', 'the guard passed', 'later', 'a downward trend', 'scaling',
                     'in this release', 'the kill log', 'GPU_BUSY'):
            bad = dict(X.TEMPLATES, **{'T-DEV-SHORT': X.TEMPLATES['T-DEV-SHORT'] + ' ' + word + '.'})
            with mock.patch.object(X, 'TEMPLATES', bad):
                with self.assertRaises(ValueError, msg=word):
                    self.build()

    def test_x4_idle_cohort_size_and_no_criterion_count(self):
        idle = [c for c in self.full['cells'] + self.full['quark_giant']['cells'] if c['protocol'] == 'idle']
        self.assertEqual(len(idle), 7)
        self.assertTrue(all(c['people'] == 4 for c in idle))
        g = next(c for c in self.full['quark_giant']['cells'] if c['protocol'] == 'idle')
        self.assertEqual((g['idle_false_trigger_trials'], g['idle_trials'], g['mi_detected_trials'], g['mi_trials']),
                         (2, 60, 10, 60))
        self.assertEqual(set(g), A.IDLE_CELL)
        keys = {p.rsplit('.', 1)[-1] for p, _ in X.walk(self.full)}
        self.assertFalse({k for k in keys if re.search(r'abstain|meeting|criterion|reached', k)})
        idle_protocol = next(p for p in self.full['protocols'] if p['id'] == 'idle')
        self.assertEqual(idle_protocol['people'], 4)

    def test_x9_no_rerun_quark_h_value(self):
        text = X.serialized(self.full).decode()
        self.assertNotIn('0.26232142857142865', text)
        rerun = {c['protocol']: c for c in self.agg4g['cells'] if c['model'] == 'quark-huge'}
        floats = {v for _, v in X.walk(self.full) if isinstance(v, float)}
        for v in (rerun['beta-4ch']['balanced_accuracy'], rerun['beta-4ch']['macro_f1'], *rerun['beta-4ch']['interval95']):
            self.assertNotIn(v, floats)
        self.assertFalse(any(c['model'] == 'quark-huge' and 'CUDA' in c['backend']
                             for c in self.full['cells'] + self.full['quark_giant']['cells']))

    def test_the_reading_holds_no_step_figure(self):
        lad = self.full['ladder']
        self.assertEqual(lad['reading']['sentence'], self.full['quark_giant']['templates']['T-READ'])
        self.assertIs(lad['reading']['holds'], not any(p['interval_95'][0] > 0 for p in lad['primary']))
        self.assertEqual([p['id'] for p in lad['primary']], ['C1-avg', 'C2-avg'])
        s = lad['reading']['sentence']
        self.assertNotRegex(s, r'\d|\{')
        self.assertNotIn('Quark-G', s)
        for size in 'BLH':
            self.assertIn(f'Quark-{size}', s)

    def test_no_chained_or_giant_minus_base_or_large_value(self):
        floats = {v for _, v in X.walk(self.full) if isinstance(v, float)}
        c1, c2 = (s['dataset_weighted_mean_difference'] for s in self.agg4['primary_summaries'])
        c4 = self.agg4g['primary_summaries'][0]['dataset_weighted_mean_difference']
        bad = {c1 + c2, c1 + c2 + c4, c2 + c4}
        cells = {(c['model'], c['protocol']): c for c in self.agg4['cells'] if c['role'] != 'bridge'}
        g = {c['protocol']: c for c in self.agg4g['cells'] if c['model'] == 'quark-giant'}
        for q in X.SCORED:
            for m in ('quark-base', 'quark-large'):
                bad.add(g[q]['balanced_accuracy'] - cells[(m, q)]['balanced_accuracy'])
        bad.add(sum(r['mean_difference'] for r in self.agg4g['contrasts']) / 7)
        self.assertFalse(bad & floats)
        for v in (c1 + c2, c1 + c2 + c4):
            self.assertFalse(any(abs(v - f) <= 1e-12 for f in floats), v)


class Refusals(Fixture):
    def refused(self, mutate):
        with self.assertRaises(ValueError):
            self.build(mutate)

    def test_another_e4g_schema(self):
        self.refused(lambda d: d['e4g']['aggregate'].update(schema='e4g-quark-giant/aggregate/v2'))

    def test_e4g_audit_not_41_of_41(self):
        def fail_one(d):
            d['e4g']['audit']['checks'][3]['result'] = 'FAIL'
        self.refused(fail_one)
        self.refused(lambda d: d['e4g']['audit'].update(summary='40 of 41 checks pass, 1 fail'))
        self.refused(lambda d: d['e4g']['audit']['checks'].pop())

    def test_e4_audit_not_38_of_38(self):
        self.refused(lambda d: d['e4']['audit']['checks'].pop())

    def test_interpretation_holds_or_fail(self):
        self.refused(lambda d: d['e4g']['interpretation_review'].update(holds=['a hold']))
        self.refused(lambda d: d['e4']['interpretation_review'].update(**{'pass': False}))

    def test_attention_kernel_check(self):
        def low(d):
            d['e4g']['audit']['n1_attention_kernel_check']['per_protocol']['sleep-scalp']['min_cosine'] = 0.998
        self.refused(low)
        self.refused(lambda d: d['e4g']['audit']['n1_attention_kernel_check'].update(result='FAIL on beta-4ch'))

    def test_not_run_or_not_computed(self):
        self.refused(lambda d: d['e4g']['aggregate']['not_run'].append({'model': 'quark-giant', 'protocol': 'idle'}))
        self.refused(lambda d: d['e4g']['aggregate']['contrasts_not_computed'].append({'contrast': 'C4'}))

    def test_missing_cell_or_row(self):
        def drop_cell(d):
            d['e4g']['aggregate']['cells'] = [c for c in d['e4g']['aggregate']['cells']
                                              if not (c['model'] == 'quark-giant' and c['protocol'] == 'p300-target')]
        self.refused(drop_cell)
        self.refused(lambda d: d['e4g']['aggregate']['contrasts'].pop())

    def test_idle_cohort_other_than_four(self):
        self.refused(lambda d: d['e4']['protocol']['data']['per_protocol']['idle'].update(people=5))

    def test_owner_text_not_the_neutral_copy(self):
        m = copy.deepcopy(self.manifest)
        m['owner_decisions']['quoted']['D58'] = 'Another sentence.'
        with self.assertRaises(ValueError):
            self.build(manifest=m)

    def test_a_record_pin_with_another_path(self):
        m = copy.deepcopy(self.manifest)
        m['records']['e4g']['aggregate']['path'] = 'research/elsewhere/aggregate.json'
        with self.assertRaises(ValueError):
            X.manifest_records(m)

    def test_a_released_file_changed(self):
        def changed(d):
            d['released']['site/src/data/mvp.json'] = '0' * 64
        self.refused(changed)


class Rounding(Fixture):
    def test_known_ties_are_pinned(self):
        ties = {(t['value'], t['fmt'], t['prints']) for t in self.full['rounding']['ties']}
        known = {(t.value, t.fmt, t.expected) for t in site_rounding.known_ties(payload=FC)}
        self.assertEqual(known, {(52.75, 'pct1raw', '52.8%'), (51.75, 'pct1raw', '51.8%'), (57.25, 'pct1raw', '57.3%')})
        self.assertEqual(ties, known | EXTRA_TIES)
        for value, fmt, prints in ties:
            self.assertEqual(site_rounding.site(value, fmt), prints)
            self.assertEqual(site_rounding.rule(value, fmt), prints)
        self.assertEqual(self.full['rounding']['helper_sha256'], site_rounding.helper_sha256())
        self.assertEqual(self.full['rounding']['rule'], site_rounding.RULE)

    def test_the_scaled_format_would_miss_the_quark_g_semantic_half(self):
        g = next(c for c in self.full['quark_giant']['cells'] if c['protocol'] == 'semantic-target')
        self.assertEqual(g['balanced_accuracy'], 0.5175)
        self.assertEqual(site_rounding.site(0.5175, 'pct1'), '51.7%')
        self.assertEqual(g['percent']['balanced_accuracy'], 51.75)
        self.assertEqual(site_rounding.site(g['percent']['balanced_accuracy'], 'pct1raw'), '51.8%')
        g0 = next(c for c in self.full['quark_giant']['cells'] if c['protocol'] == 'mi-rest')
        self.assertEqual(site_rounding.site(g0['percent']['interval_95'][0], 'pct1raw'), '57.3%')
        atom = next(c for c in self.full['cells'] if c['model'] == 'atom-large' and c['protocol'] == 'semantic-target')
        self.assertEqual(site_rounding.site(atom['percent']['balanced_accuracy'], 'pct1raw'), '52.8%')

    def test_every_percent_block_is_snapped(self):
        for c in self.full['cells'] + self.full['quark_giant']['cells']:
            if c['protocol'] == 'idle':
                pairs = [(c['percent']['mean_window_balanced_accuracy'], c['mean_window_balanced_accuracy'])]
            else:
                pairs = [(c['percent']['balanced_accuracy'], c['balanced_accuracy']),
                         (c['percent']['interval_95'][0], c['interval_95'][0]),
                         (c['percent']['interval_95'][1], c['interval_95'][1]),
                         (c['percent']['chance_level'], c['chance_level'])]
            for pct, prop in pairs:
                self.assertEqual(pct, round(100 * prop, 12))
                self.assertLessEqual(abs(Fraction(pct) - site_rounding.exact(prop) * 100), Fraction(1, 10 ** 9))


class Records(Fixture):
    def scan(self, doc, name):
        for path, v in strings(doc):
            self.assertIsNone(LOCAL_ROOTS.search(v), f'{name} {path}')
            self.assertIsNone(HOST.search(v), f'{name} {path}: {v[:80]!r}')
            self.assertIsNone(VENUE.search(v), f'{name} {path}')
            self.assertIsNone(blocks_cca.REFUSED_TEXT.search(v), f'{name} {path}')
            if not path.endswith(('.path', '.copy')):
                self.assertIsNone(REVIEW_WORD.search(v), f'{name} {path}: a review word')

    def test_manifest_and_audit_hold_no_private_or_venue_token(self):
        self.scan(self.manifest, 'manifest')
        self.scan(json.loads(X.EXPORT_AUDIT.read_bytes()), 'export audit')

    def test_manifest_pins_originals_and_names_copies(self):
        for study in ('e4', 'e4g'):
            for key, pin in self.manifest['records'][study].items():
                self.assertTrue(pin['path'].startswith('research/site_round_20261105/experiments/'))
                self.assertTrue(pin['copy'].startswith('research/publication_review_20261106/inputs/foundation-checkpoints/'
                                                       f'{study}/'))
                self.assertRegex(pin['sha256'], r'^[0-9a-f]{64}$')
        owner = self.manifest['owner_decisions']
        self.assertEqual(owner['neutral_copy'], 'research/publication_review_20261106/owner-decisions.json')
        self.assertEqual(sorted(owner['quoted']), ['D37', 'D45', 'D46', 'D47', 'D54', 'D58', 'D60'])
        self.assertEqual(set(owner['local_round_file']), {'file', 'sha256_when_quoted', 'kept_local', 'informational'})
        self.assertIs(owner['local_round_file']['informational'], True)
        self.assertEqual(len([r for r in self.manifest['released_files_unchanged'] if r.endswith('.csv')]), 8)

    def test_export_audit_matches_the_served_file(self):
        audit = json.loads(X.EXPORT_AUDIT.read_bytes())
        self.assertEqual(audit['status'], 'pass')
        self.assertEqual(audit['export_sha256'], X.sha(X.OUTPUTS[0].read_bytes()))
        self.assertEqual(audit['manifest_sha256'], X.sha(self.manifest_raw))
        self.assertEqual(audit['release_id'], self.full['release_id'])


if __name__ == '__main__':
    unittest.main()
