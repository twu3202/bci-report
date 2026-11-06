"""The eldBETA cohort release: what must follow from the pinned records, what the exporter refuses (above all, any
export without a passing ceiling recount), and what must stay out of the served file, its manifest and its export audit."""
import copy
import hashlib
import json
import re
import stat
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import audit_eldbeta_cohort_export as au
import export_eldbeta_cohort_update as ex
import site_rounding as sr
from export_snapshot import validate_public
from ssvep_followups.blocks_cca import REFUSED_TEXT

MANIFEST_BYTES = ex.MANIFEST.read_bytes()
MANIFEST = json.loads(MANIFEST_BYTES)
HOST_REGEX = REFUSED_TEXT        # host tokens, private roots and the release's refused names, never spelled here
LOCAL_ROOTS = ex.LOCAL_ROOTS
PATHLIKE = re.compile(r'[\w.-]+(?:/[\w .()-]+)+')   # a repo-relative path
DQ_SHA = 'fbfb8fb59dc80397d0c4331a3067cf640b27522af6687dd5b3132c8f4e928bda'
DC_SHA = '80c504fed02f4aadad33ee5c3151a54a16ac3f4b09ddae3f1805c9073184104d'
CEILING = 'The 11 participants counted as equal are at 63 of 63 under both decoders.'
ATTRIBUTION = (
    'Bingchuan Liu, Yijun Wang, Xiaorong Gao and Xiaogang Chen · eldBETA: A Large Eldercare-oriented Benchmark Database '
    'of SSVEP-BCI for the Aging Population, figshare, doi:10.6084/m9.figshare.18032669.v3, CC BY 4.0. Data descriptor: '
    'Scientific Data, doi:10.1038/s41597-022-01372-9. Funding: National Natural Science Foundation of China (No. '
    '62171473). Modifications: decoding of the original recording format with the header calibration; fixed channel and '
    'window selection; window-local filter-bank filtering for FBCCA; cohort-level accuracies published, no '
    'participant-level values. Derived analysis by BCI Report; not endorsed by the authors.')
PRIVACY = (
    'The protocol followed the Declaration of Helsinki and was approved by the institutional review board of Tsinghua '
    'University, approval number 20210032. The participants were familiarised with the protocol and gave full written '
    'consent before the experiment. Published here: file-check counts for all 100 participants’ recordings and cohort '
    'means with their intervals; no identifier, per-participant or per-trial value, or signal.')


def digest(data):
    return hashlib.sha256(data).hexdigest()


def json_strings(v):
    if isinstance(v, dict):
        for k, x in v.items():
            yield str(k)
            yield from json_strings(x)
    elif isinstance(v, list):
        for x in v:
            yield from json_strings(x)
    elif isinstance(v, str):
        yield v


def all_keys(v):
    if isinstance(v, dict):
        for k, x in v.items():
            yield k
            yield from all_keys(x)
    elif isinstance(v, list):
        for x in v:
            yield from all_keys(x)


@unittest.skipUnless(ex.inputs_available(), 'pinned research records are local-only; see inputs_available()')
class EldbetaCohortRelease(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.payload = ex.build(MANIFEST_BYTES)
        cls.docs = ex.load(MANIFEST)
        cls.served = json.loads(ex.OUTPUTS[0].read_bytes())

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    def rebuild(self, edit, manifest=None):
        docs = copy.deepcopy(self.docs)
        edit(docs)
        return ex.assemble(copy.deepcopy(manifest or MANIFEST), docs, MANIFEST_BYTES)

    def served_as(self, edit):
        payload = copy.deepcopy(self.served)
        edit(payload)
        data = (json.dumps(payload, indent=2, ensure_ascii=False) + '\n').encode()
        paths = []
        for i in range(2):
            p = Path(self.tmp.name) / f'served-{i}.json'
            p.write_bytes(data)
            paths.append(p)
        return mock.patch.object(au, 'SERVED', tuple(paths))

    # ------------------------------------------------------------------ the build itself
    def test_the_published_file_is_the_audited_build(self):
        data = ex.serialized_export()
        for out in ex.OUTPUTS:
            self.assertEqual(out.read_bytes(), data)
        audit = json.loads(ex.EXPORT_AUDIT.read_text())
        self.assertEqual(audit['status'], 'pass')
        self.assertEqual(audit['export_sha256'], digest(data))
        self.assertEqual(audit['manifest_sha256'], digest(MANIFEST_BYTES))
        self.assertEqual(audit, au.audit(), 'the recorded audit is the one the auditor writes for these bytes')
        self.assertEqual(audit['figures_compared'], audit['copied_from_records'] + audit['recomputed'])
        self.assertEqual(self.served['provenance']['manifest_sha256'], digest(MANIFEST_BYTES))
        self.assertEqual(self.served, self.payload)

    def test_the_build_is_deterministic(self):
        self.assertEqual(ex.serialized_export(), ex.serialized_export())

    def test_contract_fields(self):
        p = self.payload
        for k in ('schema_version', 'release_id', 'generated_at', 'status', 'release_record', 'not_published',
                  'provenance', 'placement', 'rights', 'rounding'):
            self.assertIn(k, p)
        self.assertEqual((p['schema_version'], p['release_id'], p['generated_at']),
                         ('bci-report-eldbeta-cohort-update-v1', 'eldbeta-cohort-update-20261106', '2026-11-06'))
        self.assertEqual((p['id'], p['kind'], p['section'], p['status'], p['name']),
                         ('eldbeta', 'worked_case', 'eldbeta', 'released', 'eldBETA'))
        self.assertEqual(p['release_record'], {'date': '2026-11-06', 'decision': 'D38, D53'})
        self.assertEqual(set(p['rounding']), {'rule', 'helper_sha256', 'ties'})
        self.assertEqual(p['rounding']['helper_sha256'], sr.helper_sha256())
        # The fields other packages read.
        self.assertEqual(p['cohort']['participants_scored'], 100)
        self.assertEqual(p['result']['chance_pct'], 11.11111111111111)
        self.assertEqual(p['result']['chance_basis'], 'one in nine balanced targets')
        self.assertEqual(p['placement']['section'], 'eldbeta')
        self.assertIn('people_at_or_above_threshold', p['secondary'])
        self.assertIn('people_fbcca_vs_cca', p['secondary'])
        validate_public(p)
        self.assertIsNone(re.search(r'[㐀-鿿]', json.dumps(p, ensure_ascii=False)))

    def test_status_is_read_from_the_interpretation_check_never_the_aggregate_stage(self):
        def stage(d):
            d['aggregate']['stage'] = 'interpretation pending'
        self.assertEqual(self.rebuild(stage)['status'], 'released')

        def fail(d):
            d['interpretationCheck']['pass'] = False
        with self.assertRaises(ValueError):
            self.rebuild(fail)

    # ------------------------------------------------------------------ what the release prints
    def test_every_value_equals_the_audit_recomputation(self):
        R = self.docs['audit']['recomputed_cohort_values']
        r = self.payload['result']
        self.assertEqual(r['cca_pct'], R['cca_mean_accuracy_percent']['mean'])
        self.assertEqual(r['cca_interval_95_pct'], R['cca_mean_accuracy_percent']['ci95'])
        self.assertEqual(r['fbcca_pct'], R['fbcca_mean_accuracy_percent']['mean'])
        self.assertEqual(r['fbcca_interval_95_pct'], R['fbcca_mean_accuracy_percent']['ci95'])
        self.assertEqual(r['fbcca_minus_cca_pp'], R['fbcca_minus_cca_pp']['mean'])
        self.assertEqual(r['fbcca_minus_cca_interval_95_pp'], R['fbcca_minus_cca_pp']['ci95'])
        self.assertEqual(r['chance_pct'], R['chance_percent'])
        self.assertTrue(r['interval_excludes_zero'])
        s = self.payload['secondary']
        self.assertEqual(s['threshold']['correct'], R['binomial_threshold_correct_of_63'])
        self.assertEqual({k: s['people_at_or_above_threshold'][k] for k in ('cca', 'fbcca')}, R['people_at_or_above_threshold'])
        self.assertEqual({k: s['people_fbcca_vs_cca'][k] for k in ('higher', 'equal', 'lower')}, R['people_fbcca_vs_cca'])
        c = self.payload['cohort']
        self.assertEqual((c['participants_run'], c['participants_scored'], c['participants_excluded']),
                         (R['participants_run'], R['participants_scored'], R['participants_excluded']))

    def test_cohort_and_file_checks(self):
        c, i = self.payload['cohort'], self.payload['intake']
        self.assertEqual((c['participants_published'], c['participants_run'], c['participants_scored'],
                          c['participants_excluded']), (100, 100, 100, 0))
        self.assertEqual((c['blocks'], c['trials'], c['targets'], c['trials_each'], c['blocks_each']), (700, 6300, 9, 63, 7))
        self.assertEqual((i['trials_64ch']['passing'], i['trials_64ch']['checked']), (6300, 6300))
        self.assertEqual((i['trials_9ch']['passing'], i['trials_9ch']['checked']), (6300, 6300))
        nf = i['non_finite']
        self.assertEqual((nf['blocks_with_a_run'], nf['blocks'], nf['runs'], nf['in_analysed_windows'], nf['values']),
                         (665, 700, 665, 0, 21675520))
        self.assertEqual(nf['run_length_samples'], [40, 960])
        self.assertTrue(nf['all_64_channels'] and nf['after_last_window'] and nf['ends_at_recording_end_in_final_record'])
        self.assertEqual(i['trials_dropped'], 0)
        self.assertEqual(self.payload['method']['trials_dropped'], 0)

    def test_both_counts_and_the_ceiling_caveat_print(self):
        s = self.payload['secondary']
        self.assertEqual(s['people_at_or_above_threshold'], {'cca': 98, 'fbcca': 100, 'of': 100})
        self.assertEqual(s['people_fbcca_vs_cca'], {'higher': 84, 'equal': 11, 'lower': 5, 'of': 100,
                                                    'equal_all_at_63_of_63_both': True})
        self.assertEqual((s['approved_by'], s['audited'], s['descriptive']), ('D53', True, True))
        self.assertEqual((s['threshold']['correct'], s['threshold']['of'], s['threshold']['one_sided_alpha_pct']), (12, 63, 5))
        self.assertFalse(s['threshold']['corrected_across_people'])
        caveats = {c['id']: c['text'] for c in self.payload['caveats']}
        self.assertEqual(caveats['ceiling'], CEILING)
        self.assertEqual(caveats['threshold'],
                         'The 12-of-63 threshold is a per-person one-sided 5% binomial with no correction across the 100 people.')
        self.assertEqual(len(self.payload['caveats']), 9)
        self.assertEqual(sum(c['text'] == CEILING for c in self.payload['caveats']), 1)
        add = self.docs['ceilingAddendum']
        self.assertEqual((add['pass'], add['people_equal'], add['equal_group_all_at_ceiling']), (True, 11, True))

    def test_the_exporter_refuses_without_a_passing_addendum(self):
        edits = {
            'absent': lambda d: d.__setitem__('ceilingAddendum', None),
            'failed': lambda d: d['ceilingAddendum'].__setitem__('pass', False),
            'not at ceiling': lambda d: d['ceilingAddendum'].__setitem__('equal_group_all_at_ceiling', False),
            'another equal count': lambda d: d['ceilingAddendum'].__setitem__('people_equal', 10),
            'fewer at 63 of 63': lambda d: d['ceilingAddendum'].__setitem__('people_equal_at_63_of_63_both', 10),
            'another aggregate': lambda d: d['ceilingAddendum']['inputs_sha256'].__setitem__('aggregate', '0' * 64),
            'a failed check': lambda d: d['ceilingAddendum']['checks'][-1].__setitem__('result', 'FAIL'),
        }
        for why, edit in edits.items():
            with self.assertRaises(ValueError, msg=why):
                self.rebuild(edit)
        # A manifest without the addendum pins another set of records: nothing loads.
        m = copy.deepcopy(MANIFEST)
        del m['records']['ceilingAddendum']
        with self.assertRaises(ValueError):
            ex.load(m)
        # An addendum that is on no disk: nothing loads and nothing is copied.
        m = copy.deepcopy(MANIFEST)
        m['records']['ceilingAddendum'] = dict(m['records']['ceilingAddendum'],
                                               path='research/site_round_20261105/experiments/e6-eldbeta-full/no-addendum.json',
                                               copy='research/publication_review_20261106/inputs/eldbeta-cohort/no-addendum.json')
        with self.assertRaises(ValueError):
            ex.load(m)
        self.assertFalse((ex.PROJECT / m['records']['ceilingAddendum']['copy']).exists())

    def test_the_printed_strings(self):
        r = self.payload['result']
        cases = [(r['cca_pct'], 'pct2raw', '74.38%'), (r['cca_interval_95_pct'][0], 'pct2raw', '70.10%'),
                 (r['cca_interval_95_pct'][1], 'pct2raw', '78.63%'), (r['fbcca_pct'], 'pct2raw', '87.10%'),
                 (r['fbcca_interval_95_pct'][0], 'pct2raw', '83.81%'), (r['fbcca_interval_95_pct'][1], 'pct2raw', '90.14%'),
                 (r['chance_pct'], 'pct2raw', '11.11%'), (r['fbcca_minus_cca_pp'], 'ppr2', '+12.71 pp'),
                 (r['fbcca_minus_cca_interval_95_pp'][0], 'sgr2', '+10.41'),
                 (r['fbcca_minus_cca_interval_95_pp'][1], 'ppr2', '+15.05 pp'),
                 (r['fbcca_minus_cca_interval_95_pp'][1], 'sgr2', '+15.05')]
        for value, fmt, want in cases:
            self.assertEqual(sr.site(value, fmt), want, (value, fmt))
            self.assertEqual(sr.rule(value, fmt), want, (value, fmt))
            self.assertEqual(au.site_string(value, fmt), want, (value, fmt))
        self.assertEqual(sr.site(self.payload['intake']['non_finite']['values'], 'count'), '21,675,520')
        self.assertEqual(sr.site(self.payload['cohort']['trials'], 'count'), '6,300')
        self.assertEqual(sr.site(self.payload['interval']['resamples'], 'count'), '10,000')

    def test_known_ties_of_this_payload(self):
        # The plan's table (§12.1) lists no tie for this payload, and none is found: every leaf keeps its recorded double.
        self.assertEqual(sr.known_ties(payload=ex.FILE), [])
        self.assertEqual(sr.known_ties(source='E6'), [])
        self.assertEqual(self.payload['rounding']['ties'], [])
        self.assertEqual(MANIFEST['rounding']['known_ties'], [])
        r = self.payload['result']
        for v in [r['cca_pct'], *r['cca_interval_95_pct'], r['fbcca_pct'], *r['fbcca_interval_95_pct'], r['chance_pct']]:
            for fmt in ('pct1raw', 'pct2raw'):
                self.assertEqual(sr.site(v, fmt), sr.rule(v, fmt))
                self.assertIsNone(sr.store(v, fmt)[1])
                self.assertEqual(sr.store(v, fmt)[0], v)
        for v in [r['fbcca_minus_cca_pp'], *r['fbcca_minus_cca_interval_95_pp']]:
            for fmt in ('ppr1', 'ppr2', 'sgr1', 'sgr2'):
                self.assertEqual(sr.site(v, fmt), sr.rule(v, fmt))
                self.assertIsNone(sr.store(v, fmt)[1])
        agg = self.docs['aggregate']['primary']
        self.assertEqual(r['fbcca_minus_cca_pp'], agg['fbcca_minus_cca_pp']['mean'])   # the record's double, unsnapped

    def test_the_filter_bank_recipe_is_named_and_set_beside_no_other(self):
        f = self.payload['method']['fbcca']
        self.assertEqual((f['recipe'], f['realised_at_hz'], f['label']),
                         ('FBCCA-M3-N7-H5', 1000, 'FBCCA-M3-N7-H5, realised at the native 1,000 Hz'))
        self.assertEqual((f['sub_bands'], f['harmonics'], f['band_low_hz'], f['band_high_hz']),
                         (7, 5, [6, 14, 22, 30, 38, 46, 54], 90))
        text = json.dumps(self.payload, ensure_ascii=False)
        self.assertIsNone(re.search(r'\bE1\b', text))
        self.assertNotIn('250 Hz', text)
        self.assertNotIn('79.08928571428571', text)       # the 8-electrode BETA filter-bank CCA mean (E1)
        payload = copy.deepcopy(self.payload)
        payload['caveats'].append({'id': 'x', 'text': 'Filter-bank CCA gave 79.1% on BETA.'})
        with self.assertRaises(ValueError):
            ex.refuse(payload)
        payload = copy.deepcopy(self.payload)
        payload['caveats'].append({'id': 'x', 'text': 'E1 used the same recipe at 250 Hz.'})
        with self.assertRaises(ValueError):
            ex.refuse(payload)

    def test_released_files_keep_their_bytes(self):
        dq, dc = (ex.PROJECT / 'site/src/data/data-quality-update.json', ex.PROJECT / 'site/src/data/dataset-checks-update.json')
        self.assertEqual(digest(dq.read_bytes()), DQ_SHA)
        self.assertEqual(digest(dc.read_bytes()), DC_SHA)
        self.assertEqual(dq.read_bytes(), (ex.PROJECT / 'site/public/data/data-quality-update.json').read_bytes())
        self.assertEqual(dc.read_bytes(), (ex.PROJECT / 'site/public/data/dataset-checks-update.json').read_bytes())
        self.assertEqual(MANIFEST['published']['dataQuality']['sha256'], DQ_SHA)
        self.assertEqual(MANIFEST['published']['datasetChecks']['sha256'], DC_SHA)
        self.assertEqual(self.payload['provenance']['released_files_unchanged'],
                         {'data-quality-update.json': DQ_SHA, 'dataset-checks-update.json': DC_SHA})

    def test_holds_kept_supersedes_and_the_one_person_cases(self):
        dq, dc = self.docs['dataQuality'], self.docs['datasetChecks']
        E = dq['eldbeta']
        self.assertEqual(self.payload['holds_kept'], E['holds'][:2])     # eldbeta.holds, not the top-level holds[]
        self.assertTrue(self.payload['holds_kept'][0].startswith('The derived MATLAB epochs were not used'))
        self.assertTrue(self.payload['holds_kept'][1].startswith('The raw recordings were read with the header calibration'))
        self.assertNotEqual(self.payload['holds_kept'][0], dq['holds'][0])
        sup = self.payload['supersedes']
        self.assertEqual(sup['hold_closed'], 'eldbeta-one-participant-score')
        self.assertEqual(sup['hold_closed'], dq['holds'][0]['id'])
        self.assertEqual(sup['one_person']['cases_now'], [c for c in dc['one_person']['cases'] if c != 'eldbeta'])
        self.assertEqual(sup['one_person']['cases_now'], ['damm', 'nebula'])
        self.assertEqual(self.payload['placement']['one_person_cases'], ['damm', 'nebula'])
        self.assertEqual(self.payload['placement']['one_person_lead_before'], 'damm')
        self.assertEqual(self.payload['placement']['page_order'], dc['placement']['page_order'])
        self.assertEqual(self.payload['consent_and_ethics'], E['consent_and_ethics'])
        self.assertEqual(self.payload['related'], {'file': 'data-quality-update.json', 'field': 'eldbeta.related'})

    def test_rights(self):
        r, r0 = self.payload['rights'], self.docs['dataQuality']['eldbeta']['rights']
        self.assertEqual(r['attribution'], ATTRIBUTION)
        self.assertTrue(r['attribution'].endswith('Derived analysis by BCI Report; not endorsed by the authors.'))
        self.assertEqual(r['privacyReview'], PRIVACY)
        for k in ('name', 'task', 'version', 'source', 'license', 'licenseUrl', 'terms'):
            self.assertEqual(r[k], r0[k], k)
        self.assertEqual(r['reviewedAt'], '2026-11-05')
        self.assertEqual(r['terms']['data_licence']['capture_sha256'], MANIFEST['records']['figshareCapture']['sha256'])
        self.assertFalse(r['method_credits']['code_distributed'])

    # ------------------------------------------------------------------ what stays out
    def test_refused_keys_are_absent(self):
        keys = set(all_keys(self.served))
        for k in ('per_participant', 'participant_id', 'participant_ids', 'ids', 'age', 'gender', 'bciq', 'snr',
                  'predictions', 'per_target_accuracy'):
            self.assertNotIn(k, keys)
        self.assertFalse(any(re.search(r'per_(?:participant|person|trial|seed)', k) for k in keys))
        self.assertEqual([k for k in keys if 'per_target' in k], ['trials_per_target_each'])

    def test_refusals_by_key_and_text(self):
        cases = [
            ({'per_participant_accuracy_pct': [1.0]}, 'per-participant key'),
            ({'participant_id': 'x'}, 'id key'),
            ({'per_target_accuracy': [1.0]}, 'per-target key'),
            ({'age': 70}, 'age key'),
            ({'gender_counts': {'f': 50}}, 'gender key'),
            ({'snr_db': 1.0}, 'snr key'),
            ({'note': 'the pilot scored 26/63'}, 'pilot figure'),
            ({'note': 'chance comparator 7/63'}, 'pilot figure'),
            ({'note': 'the pilot reached 41.27%'}, 'pilot figure'),
            ({'value': 41.26984126984127}, 'pilot score as a number'),
            ({'note': 'an age effect'}, 'claim'),
            ({'note': 'useful for aging users'}, 'claim'),
            ({'note': 'for elder care'}, 'claim'),
            ({'note': 'a clinical result'}, 'claim'),
            ({'note': 'usability is high'}, 'claim'),
            ({'note': 'the ITR is 30 bits'}, 'claim'),
            ({'note': 'filter-bank CCA outperforms CCA'}, 'claim'),
            ({'note': 'the best decoder'}, 'ranking'),
            ({'note': 'state of the art'}, 'ranking'),
            ({'note': 'significantly above chance'}, 'claim'),
            ({'note': 'the units verified'}, 'claim'),
            ({'note': 'the non-finite values are explained'}, 'claim'),
            ({'note': 'archive S78 was checked'}, 'archive number'),
            ({'note': 'kept on /Users/someone/x'}, 'private path'),
            ({'note': 'cited at ICLR'}, 'conference'),
            ({'note': 'the v10 numbers'}, 'version'),
            ({'note': 'updated this week'}, 'update'),
            ({'note': 'a workstation run'}, 'workstation'),
        ]
        for extra, why in cases:
            payload = copy.deepcopy(self.payload)
            payload['caveats'].append(extra)
            with self.assertRaises(ValueError, msg=why):
                ex.refuse(payload)
        ex.refuse(copy.deepcopy(self.payload))   # the dataset's own title (Aging, Eldercare) passes

    def test_manifest_and_export_audit_hold_no_private_token(self):
        for path in (ex.MANIFEST, ex.EXPORT_AUDIT):
            text = path.read_text()
            doc = json.loads(text)
            self.assertIsNone(HOST_REGEX.search(text), path.name)
            self.assertIsNone(LOCAL_ROOTS.search(text), path.name)
            self.assertIsNone(re.search(r'workstation|ICLR|OpenReview|NeurIPS|submission|anonymous|superseded|pending'
                                        r'|\bMac\b|Apple|machine', text, re.I), path.name)
            self.assertIsNone(re.search(r'\bsub-(?!bands?\b)[A-Za-z]*\d[A-Za-z0-9]*\b', text), path.name)
            for s in json_strings(doc):
                if PATHLIKE.fullmatch(s):
                    continue     # a repo-relative path keeps its folder names
                self.assertIsNone(re.search(r'\breview', s, re.I), (path.name, s[:60]))

    def test_records_are_read_only_pinned_copies(self):
        self.assertEqual(set(MANIFEST['records']), set(ex.RECORDS))
        self.assertIn('ceilingAddendum', MANIFEST['records'])
        for k, ref in MANIFEST['records'].items():
            copy_path = ex.PROJECT / ref['copy']
            self.assertTrue(ref['copy'].startswith('research/publication_review_20261106/inputs/eldbeta-cohort/'))
            self.assertTrue(ref['path'].startswith('research/site_round_20261105/experiments/e6-eldbeta-full/'))
            self.assertEqual(len(ref['sha256']), 64)
            self.assertEqual(digest(copy_path.read_bytes()), ref['sha256'], k)
            self.assertFalse(copy_path.stat().st_mode & (stat.S_IWUSR | stat.S_IWGRP | stat.S_IWOTH), k)
            original = ex.PROJECT / ref['path']
            if original.exists():
                self.assertEqual(digest(original.read_bytes()), ref['sha256'], k)
        self.assertIn('research/publication_review_*/inputs/', (ex.PROJECT / '.gitignore').read_text().splitlines())
        od = MANIFEST['owner_decisions']
        self.assertEqual(od['path'], 'research/publication_review_20261106/owner-decisions.json')
        self.assertEqual(set(od['quoted']), {'D38', 'D45', 'D53'})
        self.assertEqual(set(od['local_file']), {'file', 'sha256_when_quoted', 'kept_local', 'informational'})
        self.assertTrue(od['local_file']['kept_local'] and od['local_file']['informational'])

    # ------------------------------------------------------------------ changed inputs are refused
    def test_changed_records_are_refused(self):
        def move_mean(d):
            d['aggregate']['primary']['cca_mean_accuracy_percent']['mean'] += 1e-9

        def move_recount(d):
            d['audit']['recomputed_cohort_values']['people_fbcca_vs_cca']['equal'] = 10

        def change_decision(d):
            d['ownerDecisions']['decisions']['D53'] = 'Only the threshold count prints.'

        def change_hold(d):
            d['dataQuality']['eldbeta']['holds'][0] = 'Another hold.'

        def change_one_person(d):
            d['datasetChecks']['one_person']['cases'] = ['damm', 'eldbeta', 'nebula']

        def change_licence(d):
            d['figshareCapture']['license']['name'] = 'CC BY-NC 4.0'

        def change_blocks(d):
            d['qcAggregate']['blocks_read'] = 699

        def labels_read(d):
            d['predict']['labels_read'] = True

        def late_freeze(d):
            d['freeze']['frozen_at_utc'] = '2026-11-05T14:11:00+00:00'

        def audit_failed(d):
            d['audit']['pass'] = False

        def a_threshold(d):
            d['aggregate']['secondary_descriptive']['binomial_threshold_correct_of_63'] = 11

        def an_exclusion(d):
            d['aggregate']['cohort']['participants_excluded'] = 1

        for edit in (move_mean, move_recount, change_decision, change_hold, change_one_person, change_licence,
                     change_blocks, labels_read, late_freeze, audit_failed, a_threshold, an_exclusion):
            with self.assertRaises(ValueError, msg=edit.__name__):
                self.rebuild(edit)

    def test_the_audit_refuses_a_changed_served_file(self):
        def count(p):
            p['secondary']['people_fbcca_vs_cca']['equal'] = 12

        def drop_ceiling(p):
            p['caveats'] = [c for c in p['caveats'] if c['id'] != 'ceiling']

        def extra_key(p):
            p['secondary']['per_participant_correct'] = [63]

        def attribution(p):
            p['rights']['attribution'] = p['rights']['attribution'].replace('cohort-level accuracies published, ', '')

        def a_tie(p):
            p['rounding']['ties'].append({'leaf': 'x', 'value': 0.25, 'fmt': 'ppr1', 'prints': '+0.3 pp'})

        def nudge(p):
            p['result']['chance_pct'] = 11.111111111111112

        def other_recipe(p):
            p['caveats'][1]['text'] += ' E1 ran it at 250 Hz.'

        def hold_line(p):
            p['holds_kept'].append('The non-finite values in the continuous recordings are neither located nor explained.')

        for edit in (count, drop_ceiling, extra_key, attribution, a_tie, nudge, other_recipe, hold_line):
            with self.served_as(edit), self.assertRaises(au.AuditFailure, msg=edit.__name__):
                au.audit()


if __name__ == '__main__':
    unittest.main()
