"""The log band-power ridge release: what must follow from the pinned records, and what must stay out (beside §2)."""
import copy
import hashlib
import json
import re
import subprocess
import tempfile
import unittest
from fractions import Fraction
from pathlib import Path
from unittest import mock

import audit_logpower_ridge_export as au
import export_logpower_ridge_update as ex
import nsp_guard
import site_rounding
from ssvep_followups import blocks_cca

MANIFEST = json.loads(ex.MANIFEST.read_bytes())
BETA = ('beta-8ch', 'beta-4ch')
CANDIDATES = {'mi-rest': 14, 'arithmetic-rest': 14, 'p300-target': 13, 'semantic-target': 13, 'sleep-scalp': 14}
NAMES = {'mi-rest': 'SingLEM', 'beta-8ch': 'REVE Large', 'beta-4ch': 'REVE Large', 'arithmetic-rest': 'REVE Large',
         'p300-target': 'CBraMod', 'semantic-target': 'REVE Large', 'sleep-scalp': 'ST-EEGFormer Large'}
# The plan's table (beside §2.1), as the site prints it: level [interval], F1, Spectral ridge, P1 (bounds) reading,
# S1 (bounds) reading.
PLAN_TABLE = {
    'mi-rest': ('57.33%', '54.42%', '60.33%', '0.558', '54.92%', '+2.42 pp', '−1.17', '+5.83', 'not separated',
                '−14.67 pp', '−19.33', '−9.75', 'below'),
    'arithmetic-rest': ('64.95%', '60.19%', '69.72%', '0.610', '56.76%', '+8.19 pp', '+3.98', '+12.59', 'above',
                        '−4.07 pp', '−8.70', '+0.74', 'not separated'),
    'p300-target': ('50.44%', '49.33%', '51.59%', '0.469', '50.95%', '−0.52 pp', '−2.42', '+1.43', 'not separated',
                    '−4.52 pp', '−6.23', '−2.78', 'below'),
    'semantic-target': ('56.11%', '54.22%', '58.00%', '0.546', '51.03%', '+5.08 pp', '+3.06', '+7.06', 'above',
                        '−3.56 pp', '−5.61', '−1.53', 'below'),
    'sleep-scalp': ('66.00%', '63.03%', '68.93%', '0.636', '72.23%', '−6.23 pp', '−8.50', '−3.90', 'below',
                    '−13.60 pp', '−15.80', '−11.37', 'below'),
    'beta-8ch': ('5.26%', '4.75%', '5.79%', '0.034', '50.71%', '−45.45 pp', '−50.37', '−40.63', 'below',
                 '−47.48 pp', '−52.40', '−42.60', 'below'),
    'beta-4ch': ('5.30%', '4.78%', '5.84%', '0.034', '48.21%', '−42.91 pp', '−47.74', '−38.10', 'below',
                 '−41.05 pp', '−45.48', '−36.69', 'below'),
}
# The test's own screens (a third implementation beside the exporter's and the audit's).
# Host words: blocks_cca.REFUSED_TEXT (its host, volume and user words), the names the records hold (read at run
# time), and these generic shapes.
HOSTS = re.compile(r'workstation|\.local\b|\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b', re.IGNORECASE)
# The plain words of REFUSED_TEXT (host, volume and user words, the commenter's name), taken from its pattern so that
# this file spells none of them.
REFUSED_WORDS = [w for w in blocks_cca.REFUSED_TEXT.pattern.split('|')
                 if re.fullmatch(r'[a-z0-9_]+', w) and blocks_cca.REFUSED_TEXT.search(f' {w} ')]
LOCAL_ROOTS = re.compile(r'/(?:Volumes|Users|home|mnt|media|private|tmp|srv|root|opt|var)/|(?:^|[\s(])~/', re.IGNORECASE)
VENUE = re.compile(r'iclr|openreview|submission|anonymous|under review', re.IGNORECASE)
NSP_WORDS = re.compile(r'nsp|stage a|zuna|eeg-fm-masking', re.IGNORECASE)
ORDERING = re.compile(r'\b(?:best|highest|top|winners?|leads?|strongest|weakest|ranks?|ranked|ranking|beats?'
                      r'|outperforms?)\b', re.IGNORECASE)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def served():
    return json.loads(ex.OUTPUTS[0].read_bytes())


def proto(p, pid):
    return next(x for x in p['protocols'] if x['id'] == pid)


def strings(value, trail='$'):
    if isinstance(value, dict):
        for k, v in value.items():
            yield from strings(v, f'{trail}.{k}')
    elif isinstance(value, list):
        for i, v in enumerate(value):
            yield from strings(v, f'{trail}[{i}]')
    elif isinstance(value, str):
        yield trail, value


@unittest.skipUnless(ex.inputs_available(), 'the pinned research records are local-only; see inputs_available()')
class LogpowerRidgeRelease(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.payload = ex.build(ex.MANIFEST.read_bytes())
        cls.docs = ex.load(MANIFEST)
        cls.private = ex.private_names(cls.docs)

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    def refused(self, edit, pattern=None):
        """The exporter's boundary refuses the edited payload."""
        p = copy.deepcopy(self.payload)
        edit(p)
        with self.assertRaises(ex.ExportRefused) as cm:
            ex.check_payload(p, self.docs, self.private)
        if pattern:
            self.assertRegex(str(cm.exception), pattern)

    def audit_refuses(self, edit):
        p = copy.deepcopy(self.payload)
        edit(p)
        with self.assertRaises(au.AuditFailure):
            au.refusals(p, self.private)

    def served_as(self, edit):
        payload = served()
        edit(payload)
        data = (json.dumps(payload, indent=2, ensure_ascii=False) + '\n').encode()
        paths = []
        for i in range(2):
            path = Path(self.tmp.name) / f'served-{i}.json'
            path.write_bytes(data)
            paths.append(path)
        return mock.patch.object(au, 'SERVED', tuple(paths))

    # ------------------------------------------------------------------ the build
    def test_the_served_copies_are_the_audited_build(self):
        data = ex.serialized_export()
        for out in ex.OUTPUTS:
            self.assertEqual(out.read_bytes(), data)
        self.assertEqual(ex.OUTPUTS[0].read_bytes(), ex.OUTPUTS[1].read_bytes())
        self.assertEqual(ex.check(), [])
        audit = json.loads(ex.EXPORT_AUDIT.read_text())
        self.assertEqual(audit['status'], 'pass')
        self.assertEqual(audit['export_sha256'], digest(data))
        self.assertEqual(audit['manifest_sha256'], digest(ex.MANIFEST.read_bytes()))
        self.assertEqual(audit, au.audit(), 'the recorded audit is the one the auditor writes for these bytes')
        self.assertEqual(self.payload['provenance']['manifest_sha256'], digest(ex.MANIFEST.read_bytes()))

    def test_the_build_is_deterministic(self):
        self.assertEqual(ex.serialized_export(), ex.serialized_export())

    def test_identity_label_and_placement(self):
        p = self.payload
        self.assertEqual(p['schema_version'], 'bci-report-logpower-ridge-update-v1')
        self.assertEqual(p['release_id'], 'logpower-ridge-update-20261106')
        self.assertEqual(p['generated_at'], '2026-11-06')
        self.assertEqual(p['status'], 'reviewed aggregate')
        self.assertEqual(p['label'], 'log band-power ridge (5 bands, visible channels)')
        self.assertIn('1–4, 4–8, 8–13, 13–30 and 30–45 Hz', p['definition'])
        self.assertNotRegex(p['definition'], r'\d-\d')
        pl = p['placement']
        self.assertEqual([x['id'] for x in p['protocols']],
                         ['mi-rest', 'beta-8ch', 'beta-4ch', 'arithmetic-rest', 'p300-target', 'semantic-target',
                          'sleep-scalp'])
        self.assertEqual(pl['pages'], [f'/protocols/{x["id"]}/' for x in p['protocols']])
        self.assertFalse(any(pl[k] for k in ('core_matrix_row', 'home_matrix', 'leaderboard', 'register_row',
                                             'pointer_carries_figures')))
        self.assertEqual((pl['new_model_count'], pl['new_dataset_count']), (0, 0))
        self.assertEqual([x['protocol'] for x in pl['protocols_outside_scope']], ['idle'])
        self.assertNotIn('idle', [x['id'] for x in p['protocols']])

    def test_the_plan_table_is_what_the_site_prints(self):
        site = site_rounding.site
        for pid, row in PLAN_TABLE.items():
            q = proto(self.payload, pid)
            c, (p1, s1) = q['comparator'], q['contrasts']
            got = (site(c['percent']['balanced_accuracy'], 'pct2raw'), *(site(x, 'pct2raw') for x in c['percent']['interval_95']),
                   site(c['macro_f1'], 'num3'), site(q['spectral_ridge']['balanced_accuracy_percent'], 'pct2raw'),
                   site(p1['difference_pp'], 'ppr2'), *(site(x, 'sgr2') for x in p1['interval_pp']), p1['reading'],
                   site(s1['difference_pp'], 'ppr2'), *(site(x, 'sgr2') for x in s1['interval_pp']), s1['reading'])
            self.assertEqual(got, row, pid)
            self.assertEqual(q['comparison_row']['name'], NAMES[pid])
        self.assertEqual(proto(self.payload, 'p300-target')['comparator']['chance_flag'], 'interval-reaches')
        self.assertEqual({q['comparator']['chance_flag'] for q in self.payload['protocols'] if q['id'] != 'p300-target'},
                         {None})

    # ------------------------------------------------------------------ selection (F2, G5)
    def test_candidates_are_computed_and_beta_has_none(self):
        for q in self.payload['protocols']:
            row = q['comparison_row']
            if q['id'] in BETA:
                self.assertEqual(row['selection'], 'chosen-on-same-folds')
                self.assertNotIn('candidates', row)
                self.assertTrue(q['negative_control'])
                self.assertEqual(q['caveats'], ['beta-control'])
            else:
                self.assertEqual(row['selection'], 'highest-of-specified')
                self.assertIn(row['candidates'], (13, 14))
                self.assertEqual(row['candidates'], CANDIDATES[q['id']])
                self.assertEqual(row['candidates'], len(ex.candidates_of(self.docs, q['id'])))
                self.assertFalse(q['negative_control'])

    def test_no_ordering_word_outside_the_non_beta_selection_value(self):
        for trail, text in strings(self.payload):
            m = re.fullmatch(r'\$\.protocols\[(\d)\]\.comparison_row\.selection', trail)
            if m and self.payload['protocols'][int(m.group(1))]['id'] not in BETA:
                self.assertEqual(text, 'highest-of-specified')
                continue
            self.assertIsNone(ORDERING.search(text), trail)
        for pid in BETA:
            self.assertIsNone(ORDERING.search(json.dumps(proto(self.payload, pid)['comparison_row'])))
        self.refused(lambda p: proto(p, 'beta-8ch')['comparison_row'].update(selection='highest-of-specified'))
        self.refused(lambda p: proto(p, 'beta-4ch')['comparison_row'].update(candidates=14))
        self.refused(lambda p: proto(p, 'mi-rest')['comparison_row'].pop('candidates'))

    def test_g4_the_three_comparators_are_the_served_leaves(self):
        fm = json.loads((ex.PROJECT / 'site/src/data/foundation-models-update.json').read_bytes())
        probe = fm['results']['foundation-models-v9']['frozen_probe']
        for pid, model in (('mi-rest', 'singlem'), ('arithmetic-rest', 'reve-large'), ('sleep-scalp', 'steegformer-large')):
            leaf = next(r for r in probe if r['model'] == model and r['protocol'] == pid)['balanced_accuracy']
            row = proto(self.payload, pid)['comparison_row']
            self.assertEqual(row['model_id'], model)
            self.assertTrue(row['balanced_accuracy'] == leaf, pid)
            self.assertEqual(row['file'], 'foundation-models-update.json')
        mvp = json.loads((ex.PROJECT / 'site/src/data/mvp.json').read_bytes())
        p300 = next(t for t in mvp['tracks'] if t['id'] == 'p300-target')
        cb = next(r for r in p300['rows'] if r['id'] == 'cbramod')
        self.assertEqual(proto(self.payload, 'p300-target')['comparison_row']['balanced_accuracy_percent'], cb['y'])
        for q in self.payload['protocols']:
            track = next(t for t in mvp['tracks'] if t['id'] == q['id'])
            sr = next(r for r in track['rows'] if r['id'] == 'spectral-ridge')
            self.assertEqual(q['spectral_ridge']['balanced_accuracy_percent'], sr['y'])

    # ------------------------------------------------------------------ methods lines
    def test_the_methods_lines(self):
        ml = self.payload['methods_lines']
        approved = {x['contrast']: x['line_en'] for x in
                    self.docs['interpretation']['internal_lines_decision']['approved']}
        self.assertEqual(ml['s2']['text'], approved['S2'])
        d1 = ml['d1']
        figures = [v for v in (d1['difference_pp'], *d1['interval_pp'])]
        self.assertEqual(len([v for v in ex.numbers(d1)]), 3, 'the D1 line carries exactly three numbers')
        self.assertEqual([site_rounding.site(figures[0], 'ppr2'), site_rounding.site(figures[1], 'sgr2'),
                          site_rounding.site(figures[2], 'sgr2')], ['+0.39 pp', '+0.06', '+0.74'])
        self.assertEqual((d1['difference_pp'], d1['interval_pp']), (0.392857142857, [0.0625, 0.741071428571]))
        self.assertEqual(d1['protocol'], 'beta-4ch')
        self.assertFalse(re.search(r'\d\.\d', d1['text_before'] + d1['text_after']), 'no typed figure in the D1 words')

    # ------------------------------------------------------------------ rounding (M1)
    def test_the_rounding_rule_and_known_ties(self):
        ro = self.payload['rounding']
        self.assertEqual(ro['rule'], site_rounding.RULE)
        self.assertEqual(ro['helper_sha256'], site_rounding.helper_sha256())
        ties = {(t['value'], t['fmt'], t['prints']) for t in ro['ties']}
        for kt in site_rounding.known_ties(payload='logpower-ridge-update.json'):
            self.assertIn((kt.value, kt.fmt, kt.expected), ties, kt.path)
        self.assertEqual(ties, {(-40.625, 'sgr2', '−40.63'), (-9.75, 'sgr1', '−9.8'), (4.75, 'pct1raw', '4.8%')})
        # −40.625 prints −40.63 (half away from zero); Python's round() gives the even neighbour.
        upper = proto(self.payload, 'beta-8ch')['contrasts'][0]['interval_pp'][1]
        self.assertEqual(upper, -40.625)
        self.assertEqual(site_rounding.site(upper, 'sgr2'), '−40.63')
        self.assertEqual(au.site_string(upper, 'sgr2'), '−40.63')
        self.assertEqual(au.rule_string(Fraction(upper), 'sgr2'), '−40.63')
        self.assertEqual(f'{round(upper, 2):.2f}', '-40.62')
        self.assertEqual(site_rounding.site(proto(self.payload, 'mi-rest')['contrasts'][1]['interval_pp'][1], 'sgr1'), '−9.8')
        self.assertEqual(site_rounding.site(proto(self.payload, 'beta-8ch')['comparator']['percent']['interval_95'][0],
                                            'pct1raw'), '4.8%')

    def test_percent_and_pp_blocks_are_the_proportions_at_12_decimals(self):
        for q in self.payload['protocols']:
            c = q['comparator']
            self.assertEqual(c['percent']['balanced_accuracy'], round(c['balanced_accuracy'] * 100, 12))
            self.assertEqual(c['percent']['interval_95'], [round(x * 100, 12) for x in c['interval_95']])
            for k in q['contrasts']:
                self.assertEqual(k['difference_pp'], round(k['difference'] * 100, 12))
                self.assertEqual(k['interval_pp'], [round(x * 100, 12) for x in k['interval_95']])
                lo, hi = k['interval_95']
                self.assertEqual(k['reading'], 'above' if lo > 0 else 'below' if hi < 0 else 'not separated')
            for v, fmt in ((c['percent']['balanced_accuracy'], 'pct2raw'), (c['macro_f1'], 'num3')):
                self.assertEqual(site_rounding.site(v, fmt), site_rounding.rule(v, fmt))

    # ------------------------------------------------------------------ refusals (beside §2.2)
    def test_refused_keys(self):
        cases = [
            lambda p: p.update(run_facts={'threads': 4}),
            lambda p: p['provenance'].update(code_sha256='0' * 64),
            lambda p: p.update(bridges={'mi-rest': 'pass'}),
            lambda p: proto(p, 'mi-rest')['comparator'].update(clipped_sample_fraction=0.001),
            lambda p: proto(p, 'mi-rest').update(cells={'B': {'balanced_accuracy': 0.5}}),
            lambda p: proto(p, 'mi-rest')['contrasts'][0].update(internal_only=False),
            lambda p: proto(p, 'mi-rest').update(best_encoder_model='singlem'),
            lambda p: proto(p, 'mi-rest')['contrasts'].append(dict(proto(p, 'mi-rest')['contrasts'][0], id='S2')),
            lambda p: proto(p, 'beta-4ch')['contrasts'].append(dict(proto(p, 'beta-4ch')['contrasts'][0], id='D1')),
            lambda p: p['provenance'].update(pre_execution_review_sha256_at_run='0' * 64),
        ]
        for frag in ('per_person', 'fold_index', 'seed_range', 'predictions_note', 'feature_count', 'subject_note',
                     'host_label', 'record_path', 'machine', 'device', 'wall_seconds', 'peak_rss'):
            cases.append(lambda p, f=frag: p['design'].update({f: 'x'}))
        for edit in cases:
            self.refused(edit)
        for frag in ('per_person', 'fold_index', 'seed_range', 'predictions', 'host', 'path', 'seconds', 'rss',
                     'run_facts', 'best_encoder_model', 'internal_only'):
            p = copy.deepcopy(self.payload)
            p['design'][frag] = 'x'
            with self.assertRaises(ex.ExportRefused):
                ex.key_check(p)
            self.audit_refuses(lambda q, f=frag: q['design'].update({f: 'x'}))
        # The allowlist's own keys pass: 'folds', 'five-fold protocols', 'helper_sha256', audits.bridges.
        ex.key_check(self.payload)
        au.refusals(self.payload, self.private)

    def test_refused_values(self):
        ag = self.docs['aggregate']['protocols']
        b = ag['mi-rest']['cells']['B']['balanced_accuracy']
        s2 = next(c for c in ag['p300-target']['contrasts'] if c['id'] == 'S2')['difference']
        d1 = next(c for c in ag['mi-rest']['contrasts'] if c['id'] == 'D1')['difference']
        gate = ag['p300-target']['validity_gate']['A_B']['clipped_sample_fraction']
        for v in (b, round(b * 100, 12), s2, d1, gate, 0.013082556426525116, 0.00954437255859375):
            self.refused(lambda p, v=v: proto(p, 'mi-rest')['comparator'].update(balanced_accuracy=v),
                         'withheld value')
        # The beta-4ch D1 figures are the approved ones.
        self.assertEqual(self.payload['methods_lines']['d1']['difference_pp'], 0.392857142857)
        published = set(ex.numbers(self.payload))
        for pid, p in ag.items():
            for arm in ('B', 'C'):
                c = p['cells'][arm]
                for v in (c['balanced_accuracy'], c['macro_f1']):
                    self.assertNotIn(v, published)
            for c in p['contrasts']:
                if c['id'] == 'S2' or (c['id'] == 'D1' and pid != 'beta-4ch'):
                    self.assertNotIn(c['difference'], published)

    def test_refused_text(self):
        self.assertGreaterEqual(len(REFUSED_WORDS), 4)
        words = ['nsp', 'NSP stage A', 'Stage A comparator', 'ICLR', 'OpenReview', 'ZUNA', 'eeg-fm-masking', 'nspview',
                 'a workstation', 'at /Users/x/data', 'at /home/x/data', 'in /Volumes/x', 'v9 rows', 'updated rows',
                 'new in this release', 'since 2026', 'newly run', '55 %',
                 *(f'on {w.upper()}' for w in REFUSED_WORDS), *(f'run by {n}' for n in sorted(self.private))]
        claims = ['the best row', 'the highest row', 'it beats the row', 'it outperforms the row', 'it matches the row',
                  'it equals the row', 'as good as the row', 'no difference', 'at chance', 'near chance',
                  'delta power', 'a recommended baseline', 'an improved baseline', 'the row is weak',
                  'a mis-specified row']
        for w in words + claims:
            self.refused(lambda p, w=w: proto(p, 'p300-target')['caveats'].append(w))
            self.audit_refuses(lambda p, w=w: p['caveats'][0].update(text=w))
        # Negation lifts the negatable claim words only.
        ok = copy.deepcopy(self.payload)
        ok['caveats'][0]['text'] = 'It does not outperform the row.'
        ex.text_check(ok, self.private)
        # "band power" only inside the label or "band powers".
        self.refused(lambda p: p['caveats'][1].update(text='The band power row.'), 'band power')
        self.refused(lambda p: p.update(label='band power'))
        ok['caveats'][1]['text'] = 'Five log band powers per channel.'
        ex.text_check(ok, self.private)
        # The commenter's name is refused through blocks_cca.REFUSED_TEXT (never spelled here).
        self.assertTrue(blocks_cca.REFUSED_TEXT.search('pending'))
        self.refused(lambda p: p['caveats'][0].update(text='pending'))

    def test_nothing_nsp_related_and_no_private_name(self):
        text = ex.OUTPUTS[0].read_text()
        self.assertIsNone(NSP_WORDS.search(text))
        self.assertIsNone(VENUE.search(text))
        self.assertIsNone(HOSTS.search(text))
        self.assertIsNone(LOCAL_ROOTS.search(text))
        self.assertEqual(nsp_guard.scan_json(self.payload), [])
        self.assertFalse(nsp_guard.refused(text, 'nsp'))
        for n in self.private:
            self.assertNotIn(n.lower(), text.lower())
        self.assertFalse(re.search(r'[㐀-鿿]', text))

    def test_not_published_is_beside_2_3(self):
        np = self.payload['not_published']
        self.assertEqual(len(np), 7)
        self.assertEqual(np, list(ex.NOT_PUBLISHED))
        self.assertEqual(np, MANIFEST['notPublished'])
        self.assertIsNone(VENUE.search(' '.join(np)))

    # ------------------------------------------------------------------ manifest and records
    def test_manifest_and_audit_hold_no_private_or_venue_token(self):
        records = {r[k] for r in MANIFEST['inputs']['records'].values() for k in ('file', 'copy')}
        for path in (ex.MANIFEST, ex.EXPORT_AUDIT):
            body = path.read_text()
            doc = json.loads(body)
            self.assertIsNone(HOSTS.search(body), path.name)
            for n in self.private:
                self.assertNotIn(n.lower(), body.lower(), path.name)
            self.assertIsNone(LOCAL_ROOTS.search(body), path.name)
            self.assertIsNone(blocks_cca.REFUSED_TEXT.search(body), path.name)
            self.assertIsNone(VENUE.search(body), path.name)
            self.assertEqual(nsp_guard.scan_json(doc), [], path.name)
            for trail, s in strings(doc):
                if s in records or s in ex.NOT_PUBLISHED:
                    continue       # record file names and the not-published list are the only places a review word sits
                self.assertIsNone(nsp_guard.NSP_PLAIN_WORDS.search(s), f'{path.name} {trail}')
                if trail != '$.approval.ownerDecisions.quoted.D41':     # D41 is quoted verbatim and names the panel
                    self.assertIsNone(NSP_WORDS.search(s), f'{path.name} {trail}')

    def test_owner_decisions_are_quoted_from_the_neutral_copy(self):
        od = MANIFEST['approval']['ownerDecisions']
        neutral = json.loads((ex.PROJECT / ex.OWNER_COPY).read_bytes())
        self.assertEqual(od['file'], 'research/publication_review_20261106/owner-decisions.json')
        self.assertEqual(list(od['quoted']), ['D38', 'D41', 'D45', 'D46', 'D48', 'D51'])
        for k, v in od['quoted'].items():
            self.assertEqual(neutral['decisions'][k], v)
        self.assertEqual(set(od['local']), {'file', 'sha256_when_quoted', 'kept_local', 'informational'})
        self.assertTrue(od['local']['kept_local'] and od['local']['informational'])
        m = copy.deepcopy(MANIFEST)
        m['approval']['ownerDecisions']['quoted']['D41'] += ' (edited)'
        with self.assertRaisesRegex(ex.ExportRefused, 'D41'):
            ex.build(json.dumps(m).encode())
        # The local file's hash is informational: a different value is not compared.
        m = copy.deepcopy(MANIFEST)
        m['approval']['ownerDecisions']['local']['sha256_when_quoted'] = '0' * 64
        ex.build(json.dumps(m).encode())

    def test_every_pin_is_checked(self):
        refs = MANIFEST['inputs']
        self.assertEqual(refs['records']['preExecution']['sha256'],
                         '734d5c1ac26a2e425c8b75f7f339ba0e7078479a558e44769a259ece025035e9')
        self.assertEqual(refs['embedded']['preExecutionRound1']['sha256'],
                         '49f2d39b79616f53853bb4fe3c50d1d4e9dafa0233880cb34f404e4f140bd16b')
        self.assertEqual({k: v['sha256'][:8] for k, v in refs['comparison_payloads'].items()},
                         {'mvp': '113de335', 'foundationModels': 'eaaaaccb', 'eegptCore': '8563862b'})
        for group, key in (('records', 'aggregate'), ('records', 'interpretation'), ('comparison_payloads', 'mvp')):
            m = copy.deepcopy(MANIFEST)
            m['inputs'][group][key]['sha256'] = '0' * 64
            with self.assertRaises(ex.ExportRefused):
                ex.build(json.dumps(m).encode())
        m = copy.deepcopy(MANIFEST)
        m['inputs']['embedded']['preExecutionRound1']['sha256'] = '0' * 64
        with self.assertRaisesRegex(ex.ExportRefused, 'round 1'):
            ex.build(json.dumps(m).encode())

    def test_records_are_read_from_read_only_copies(self):
        for ref in MANIFEST['inputs']['records'].values():
            copy_path, original = ex.PROJECT / ref['copy'], ex.PROJECT / ref['file']
            self.assertTrue(ref['copy'].startswith('research/publication_review_20261106/inputs/logpower-ridge/'))
            self.assertFalse(copy_path.stat().st_mode & 0o222, ref['copy'])
            self.assertEqual(digest(copy_path.read_bytes()), ref['sha256'])
            if original.exists():
                self.assertEqual(digest(original.read_bytes()), ref['sha256'])
        ignored = subprocess.run(['git', 'check-ignore', '-q', MANIFEST['inputs']['records']['aggregate']['copy']],
                                 cwd=ex.PROJECT)
        self.assertEqual(ignored.returncode, 0, 'the copies are git-ignored')

    # ------------------------------------------------------------------ the independent audit
    def test_the_audit_catches_a_changed_or_unaudited_figure(self):
        def changed(p):
            proto(p, 'sleep-scalp')['contrasts'][1]['difference_pp'] += 1e-9
        with self.served_as(changed), self.assertRaisesRegex(au.AuditFailure, 'difference_pp'):
            au.audit()

        def extra(p):
            proto(p, 'mi-rest')['comparator']['pooled_accuracy'] = 0.6
        with self.served_as(extra), self.assertRaisesRegex(au.AuditFailure, 'no audit rule'):
            au.audit()

        def missing(p):
            del proto(p, 'mi-rest')['comparison_row']['candidates']
        with self.served_as(missing), self.assertRaisesRegex(au.AuditFailure, 'missing'):
            au.audit()

        def tie(p):
            p['rounding']['ties'] = p['rounding']['ties'][:2]
        with self.served_as(tie), self.assertRaisesRegex(au.AuditFailure, 'ties'):
            au.audit()

        def reading(p):
            proto(p, 'arithmetic-rest')['contrasts'][1]['reading'] = 'below'
        with self.served_as(reading), self.assertRaisesRegex(au.AuditFailure, 'words'):
            au.audit()


if __name__ == '__main__':
    unittest.main()
