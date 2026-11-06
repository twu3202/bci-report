"""The ASEEG release: what must follow from the pinned records, and what must stay out of the served file, its manifest
and its export audit.

The internal arm and its contrast (C_SEX, D1) are refused by name everywhere. Their values are outside the publication
boundary, so this tracked file spells none of them: the value checks read them at run time from the pinned original
aggregate (hash-checked, never copied) and assert that no leaf, printed form or number token of the served file equals
any of them."""
import copy
import hashlib
import json
import re
import stat
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import audit_clinical_aseeg_export as au
import export_clinical_aseeg_update as ex
import site_rounding as sr
from export_snapshot import validate_public
from ssvep_followups.blocks_cca import REFUSED_TEXT

MANIFEST_BYTES = ex.MANIFEST.read_bytes()
MANIFEST = json.loads(MANIFEST_BYTES)
HOST_REGEX = REFUSED_TEXT        # host tokens, private roots and the release's refused names, never spelled here
LOCAL_ROOTS = ex.LOCAL_ROOTS
PATHLIKE = re.compile(r'[\w.-]+(?:/[\w .()-]+)+')   # a repo-relative path
ARM_IDS = ['C_AGE_SEX', 'E_SPECTRAL', 'E_SPECTRAL_PLUS_AGE_SEX', 'E_SPECTRAL_RESID', 'F_CBRAMOD', 'C_AGE_SEX_EO',
           'E_SPECTRAL_EO']
CONTRAST_IDS = ['P1', 'S1', 'S2', 'S3', 'S4', 'S5']


def digest(data):
    return hashlib.sha256(data).hexdigest()


def arm(payload, aid):
    return next(a for a in payload['arms'] if a['id'] == aid)


def contrast(payload, cid):
    return next(c for c in payload['contrasts'] if c['id'] == cid)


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


def floats(v):
    if isinstance(v, dict):
        for x in v.values():
            yield from floats(x)
    elif isinstance(v, list):
        for x in v:
            yield from floats(x)
    elif isinstance(v, float):
        yield v


def printed_forms(x):
    """The strings a figure prints as on the page, in every format this payload uses."""
    return {sr.site(x, f) for f in ('pct2', 'auc3', 'pp2', 'sgn2')}


def internal_values():
    """The internal arm's and contrast's values, read at run time from the pinned original aggregate (never copied);
    None when this machine does not have it."""
    ref = MANIFEST['pinned_only']['aggregate']
    path = ex.PROJECT / ref['path']
    if not path.exists():
        return None
    data = path.read_bytes()
    assert digest(data) == ref['sha256'], 'the aggregate is not the pinned record'
    agg = json.loads(data)
    a = agg['arms'][ex.INTERNAL[0]]
    c = next(c for c in agg['contrasts'] if c['id'] == ex.INTERNAL[1])
    return set(floats(a)) | set(floats(c))


@unittest.skipUnless(ex.inputs_available(), 'pinned research records are local-only; see inputs_available()')
class ClinicalAseegRelease(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.payload = ex.build(MANIFEST_BYTES)
        cls.docs = ex.load(MANIFEST)
        cls.served = json.loads(ex.OUTPUTS[0].read_bytes())

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    def rebuild(self, edit):
        docs = copy.deepcopy(self.docs)
        edit(docs)
        return ex.assemble(copy.deepcopy(MANIFEST), docs, MANIFEST_BYTES)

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
        self.assertEqual(audit['figures_compared'],
                         audit['copied_from_records'] + audit['recomputed'] + audit['set_by_decision'])
        self.assertEqual(self.served['provenance']['manifest_sha256'], digest(MANIFEST_BYTES))
        self.assertEqual(self.served, self.payload)

    def test_the_build_is_deterministic(self):
        self.assertEqual(ex.serialized_export(), ex.serialized_export())

    def test_contract_fields(self):
        p = self.payload
        for k in ('schema_version', 'release_id', 'generated_at', 'status', 'release_record', 'not_published',
                  'provenance', 'placement', 'rights', 'rounding', 'chance_level', 'medical_disclaimer_wording'):
            self.assertIn(k, p)
        self.assertEqual((p['schema_version'], p['release_id'], p['generated_at'], p['status']),
                         ('bci-report-clinical-aseeg-update-v1', 'clinical-aseeg-update-20261106', '2026-11-06',
                          'aggregate_preview'))
        self.assertEqual(p['placement'], {'page': '/topics/clinical-groups/', 'section': 'aseeg', 'after': 'iesseeg',
                                          'subsections': ['aseeg-eyes-closed', 'aseeg-cbramod', 'aseeg-eyes-open'],
                                          'leaderboard': False, 'dataset_page': False})
        self.assertEqual(p['counts'], {'new_canonical_datasets': 0, 'new_dataset_pages': 0, 'new_model_identity': False})
        self.assertIs(p['medical_disclaimer'], True)
        self.assertEqual(p['medical_disclaimer_wording'], {'file': 'clinical-update.json', 'field': 'medical_disclaimer'})
        self.assertEqual(p['chance_level'], 0.5)      # the register's chance_stated reads it
        self.assertEqual(p['release_record'], {'date': '2026-11-06', 'decision': 'D52'})
        self.assertEqual(set(p['rounding']), {'rule', 'helper_sha256', 'ties'})
        self.assertEqual(p['rounding']['helper_sha256'], sr.helper_sha256())
        self.assertEqual(p['rights']['license'], 'CC BY 4.0')
        self.assertEqual(p['rights']['source'], 'https://doi.org/10.5281/zenodo.18029536')
        validate_public(p)
        self.assertIsNone(re.search(r'[㐀-鿿]', json.dumps(p, ensure_ascii=False)))

    def test_status_comes_from_the_audit_and_the_interpretation_check(self):
        text = json.dumps(self.served)
        self.assertNotIn('pending', text)
        self.assertNotIn('scored_', text)

        def fail_audit(d):
            d['audit']['verdict'] = 'FAIL'

        def fail_check(d):
            d['interpretationCheck']['pass'] = False

        def hold(d):
            d['interpretationCheck']['holds_publication']['on_results'] = 'a hold'

        for edit in (fail_audit, fail_check, hold):
            with self.assertRaises(ValueError, msg=edit.__name__):
                self.rebuild(edit)

    # ------------------------------------------------------------------ arms, contrasts and cohorts
    def test_arms_and_contrasts(self):
        p = self.payload
        self.assertEqual([a['id'] for a in p['arms']], ARM_IDS)
        self.assertEqual([c['id'] for c in p['contrasts']], CONTRAST_IDS)
        p1 = contrast(p, 'P1')
        self.assertEqual(p1['role'], 'primary')
        self.assertIs(p1['interval_excludes_zero'], False)
        self.assertEqual({c['id']: c['interval_excludes_zero'] for c in p['contrasts']},
                         {'P1': False, 'S1': False, 'S2': True, 'S3': False, 'S4': False, 'S5': False})
        self.assertEqual(contrast(p, 'S2')['b'], 'chance')
        for aid in ('C_AGE_SEX', 'C_AGE_SEX_EO'):
            self.assertIs(arm(p, aid)['excluded_from_model_comparisons'], True)
            self.assertIs(arm(p, aid)['eeg_input'], False)
        for aid in ARM_IDS:
            a = arm(p, aid)
            lo, hi = a['balanced_accuracy_interval_95']
            self.assertTrue(lo <= a['balanced_accuracy'] <= hi and lo > p['chance_level'], aid)
            lo, hi = a['auroc_interval_95']
            self.assertTrue(lo <= a['auroc'] <= hi, aid)
        self.assertEqual([a['block'] for a in p['arms']], ['eyes_closed'] * 4 + ['cbramod'] + ['eyes_open'] * 2)

    def test_cohorts_and_counts_of_people(self):
        p = self.payload
        self.assertEqual({k: p['cohorts']['eyes_closed'][k] for k in ('people', 'cases', 'controls')},
                         {'people': 101, 'cases': 51, 'controls': 50})
        self.assertEqual({k: p['cohorts']['eyes_open'][k] for k in ('people', 'cases', 'controls')},
                         {'people': 97, 'cases': 47, 'controls': 50})
        self.assertIs(p['cohorts']['eyes_open']['same_people_as_eyes_closed'], True)
        for path, v in ((t, v) for t, v in ex.leaves(p) if t.rsplit('.', 1)[-1] in ex.COUNT_KEYS):
            self.assertIsInstance(v, int, path)
            self.assertGreaterEqual(v, 10, path)
        for aid in ARM_IDS[:5]:
            self.assertEqual(arm(p, aid)['people'], 101)
        for aid in ARM_IDS[5:]:
            self.assertEqual(arm(p, aid)['people'], 97)

    def test_the_audit_bound(self):
        d = self.payload['audit']['max_metric_difference']
        self.assertTrue(0 < d < 3.4e-16)
        self.assertEqual(f'{d:.1e}', '3.3e-16')
        self.assertEqual(self.payload['audit']['status'], 'pass')

    # ------------------------------------------------------------------ rounding
    def test_known_ties_of_this_payload(self):
        known = sr.known_ties(payload=ex.FILE)
        self.assertEqual(len(known), 1)
        kt = known[0]
        p1 = contrast(self.payload, 'P1')['difference']
        self.assertEqual((kt.value, kt.fmt, kt.expected, kt.unsnapped), (p1, 'pp2', '−0.05 pp', None))
        self.assertEqual(sr.site(p1, 'pp2'), '−0.05 pp')
        self.assertEqual(sr.rule(p1, 'pp2'), '−0.05 pp')
        self.assertEqual(sr.store(p1, 'pp2'), (p1, None), 'P1 is not a half')
        self.assertEqual(self.payload['rounding']['ties'], [])
        self.assertEqual(MANIFEST['rounding']['known_ties'][0]['prints'], '−0.05 pp')

    def test_printed_strings_the_plan_pins(self):
        p = self.payload
        pins = [
            (arm(p, 'E_SPECTRAL')['balanced_accuracy'], 'pct2', '71.19%'),
            (arm(p, 'C_AGE_SEX')['balanced_accuracy'], 'pct2', '71.24%'),
            (contrast(p, 'P1')['interval_95'][0], 'sgn2', '−11.51'),
            (contrast(p, 'P1')['interval_95'][1], 'pp2', '+11.86 pp'),
            (arm(p, 'E_SPECTRAL_PLUS_AGE_SEX')['balanced_accuracy'], 'pct2', '75.94%'),
            (contrast(p, 'S1')['difference'], 'pp2', '+4.71 pp'),
            (contrast(p, 'S1')['interval_95'][0], 'sgn2', '−4.40'),
            (contrast(p, 'S1')['interval_95'][1], 'pp2', '+13.86 pp'),
            (arm(p, 'E_SPECTRAL_RESID')['balanced_accuracy'], 'pct2', '69.81%'),
            (arm(p, 'E_SPECTRAL_RESID')['balanced_accuracy_interval_95'][0], 'pct2', '62.27%'),
            (arm(p, 'E_SPECTRAL_RESID')['balanced_accuracy_interval_95'][1], 'pct2', '77.11%'),
            (arm(p, 'E_SPECTRAL_EO')['balanced_accuracy_interval_95'][1], 'pct2', '77.93%'),   # never 77.9%
            (arm(p, 'E_SPECTRAL')['auroc'], 'auc3', '0.775'),
            (p['chance_level'], 'pct2', '50.00%'),
        ]
        for x, fmt, want in pins:
            self.assertEqual(sr.site(x, fmt), want)
            self.assertEqual(sr.rule(x, fmt), want)
        for kind, fmts in p['display']['formats'].items():
            self.assertEqual(fmts, list(ex.PRINTED[kind]))

    # ------------------------------------------------------------------ what stays out
    def test_the_internal_arms_are_absent_by_name(self):
        text = ex.OUTPUTS[0].read_text()
        self.assertNotRegex(text, re.compile(r'C_SEX|\bD1\b', re.I))
        self.assertNotRegex(text, re.compile(r'sex[\s_-]*(?:only|alone)', re.I))
        for k in ex.keys(self.served):
            self.assertNotRegex(k[1], re.compile(r'C_SEX|\bD1\b|sex_only', re.I))
        self.assertEqual(MANIFEST['internal_arms']['dropped_by_name'], list(ex.INTERNAL))

    def test_no_value_of_the_internal_arms(self):
        internal = internal_values()
        if internal is None:
            self.skipTest('the pinned aggregate is local-only')
        served = list(floats(self.served))
        self.assertFalse(set(served) & internal, 'an internal-arm value reached the served file')
        forms = set().union(*(printed_forms(x) for x in internal))
        self.assertFalse(set().union(*(printed_forms(x) for x in served)) & forms,
                         'a served figure prints as an internal-arm value does')
        tokens = set(re.findall(r'-?\d+\.\d+(?:e-?\d+)?', ex.OUTPUTS[0].read_text()))
        self.assertFalse(tokens & {repr(x) for x in internal}, 'an internal-arm number token in the served file')

    def test_not_published_and_quotes(self):
        p = self.payload
        np_ = ' '.join(p['not_published'])
        for item in ('Participant rows', 'Per-fold and per-split-seed values', 'Per-group demographics',
                     'Confusion counts', 'Recording lengths', 'smoke-test', 'model weights', 'hosts'):
            self.assertIn(item, np_)
        self.assertNotRegex(np_, re.compile(r'C_SEX|\bD1\b|sex[\s_-]*(?:only|alone)|internal', re.I))
        ds = p['dataset']
        es = ds['ethics_as_stated']
        quotes = [ds[k] for k in ('source_quote', 'retrospective_quote', 'controls_quote', 'sex_imbalance_quote')]
        quotes += [es[k] for k in ('quote', 'consent_quote', 'minors_quote', 'body_quote')]
        capture = self.docs['descriptorCapture']
        for q in quotes:
            self.assertLess(len(q.split()), 25, q)
            self.assertIn(q, capture)
        self.assertEqual(es['code'], 'IR.SBMU.MSP.REC.1404.441')
        self.assertIn(es['code'], es['quote'])
        self.assertIs(es['body_named'], True)       # P3: a sentence of the capture under 25 words names the body
        self.assertIn(es['body'], es['body_quote'])
        self.assertIn(es['body'], p['rights']['privacyReview'])
        for k in ('source_quote', 'retrospective_quote', 'controls_quote', 'sex_imbalance_quote'):
            self.assertIn(f'$.dataset.{k}', ex.QUOTED)
        for k in ('quote', 'consent_quote', 'minors_quote', 'body_quote'):
            self.assertIn(f'$.dataset.ethics_as_stated.{k}', ex.QUOTED)
        self.assertIs(ds['redistributed'], False)
        self.assertEqual(ds['descriptor']['licence'], 'CC BY-NC-ND 4.0')

    def test_cbramod_is_cited_by_its_arxiv_record_only(self):
        cb = self.payload['cbramod']
        self.assertEqual(cb['paper'], 'Wang et al., arXiv 2412.07236')
        self.assertEqual(cb['paper_url'], 'https://arxiv.org/abs/2412.07236')
        self.assertEqual((cb['code_licence'], cb['weights_licence']), ('MIT', 'Apache-2.0 (official model card)'))
        self.assertIs(cb['redistributed'], False)
        self.assertEqual(len(cb['contract_line']['items']), 5)
        self.assertNotRegex(json.dumps(self.served), re.compile(r'ICLR|OpenReview|NeurIPS', re.I))
        self.assertNotIn('EEGPT', json.dumps(self.served))

    def test_refusals_by_key_and_text(self):
        host = self.docs['inputs']['machine_copies'][0]['source'].split(':', 1)[0]
        withheld = sorted(ex.withheld_demographics(self.docs['descriptorCapture']))
        eb = {'body_named': True, 'body': self.payload['dataset']['ethics_as_stated']['body']}
        cases = [
            ({'C_SEX': 1.0}, 'internal arm key'),
            ({'note': 'the D1 difference'}, 'internal contrast'),
            ({'note': 'sex alone gives most of it'}, 'sex alone'),
            ({'note': 'a sex-only arm'}, 'sex-only'),
            ({'note': 'Age and sex only'}, 'sex only'),
            ({'note': 'CBraMod (ICLR 2025)'}, 'conference'),
            ({'note': 'the shortest is 259 s'}, '259'),
            ({'note': 'demographically matched controls'}, 'descriptor phrase'),
            ({'note': 'minimal medication effects'}, 'descriptor phrase'),
            ({'note': 'medication-free patients'}, 'medication-free'),
            ({'note': 'drug-naive patients'}, 'drug-naive'),
            ({'note': 'replicated in eyes open'}, 'replicated'),
            ({'note': 'an independent confirmation'}, 'confirmation'),
            ({'note': 'separation beyond age and sex'}, 'beyond age and sex'),
            ({'note': 'confounding is removed'}, 'confounding'),
            ({'note': 'controlled for age'}, 'controlled for'),
            ({'note': 'four people had no eyes-open recording'}, 'count under 10'),
            ({'note': '4 cases lack it'}, 'count under 10'),
            ({'people': 4}, 'count key under 10'),
            ({'note': 'kept on /Users/someone/x'}, 'private path'),
            ({'note': f'copied from {host}'}, 'host'),
            ({'note': 'the v10 numbers'}, 'version'),
            ({'note': 'updated this week'}, 'update'),
            ({'note': 'the best arm'}, 'ranking'),
            ({'note': 'a clinical biomarker'}, 'claim'),
            ({'note': 'the EEG detects schizophrenia'}, 'claim'),
            ({'note': 'X, not Y'}, 'hedge'),
            ({'note': 'a workstation run'}, 'workstation'),
            ({'sex_counts': [1, 2]}, 'demographic key'),
            ({'per_seed': [0.7]}, 'per-seed key'),
            ({'note': f'mean age {withheld[0]}'}, 'descriptor demographic figure'),
        ]
        for extra, why in cases:
            payload = copy.deepcopy(self.payload)
            payload['caveats'].append(extra)
            with self.assertRaises(ValueError, msg=why):
                ex.refuse(payload, set(withheld), eb)
        ex.refuse(copy.deepcopy(self.payload), set(withheld), eb)

    def test_manifest_and_export_audit_hold_no_private_token(self):
        host = self.docs['inputs']['machine_copies'][0]['source'].split(':', 1)[0]
        for path in (ex.MANIFEST, ex.EXPORT_AUDIT):
            text = path.read_text()
            doc = json.loads(text)
            self.assertIsNone(HOST_REGEX.search(text), path.name)
            self.assertIsNone(LOCAL_ROOTS.search(text), path.name)
            self.assertNotIn(host.lower(), text.lower(), path.name)
            self.assertIsNone(re.search(r'workstation|ICLR|OpenReview|NeurIPS|submission|anonymous|superseded|pending',
                                        text, re.I), path.name)
            self.assertIsNone(re.search(r'\bsub-(?!bands?\b)[A-Za-z]*\d[A-Za-z0-9]*\b', text), path.name)
            for s in json_strings(doc):
                if PATHLIKE.fullmatch(s):
                    continue     # a repo-relative path keeps its folder names
                self.assertIsNone(re.search(r'\breview', s, re.I), (path.name, s[:60]))

    def test_records_are_read_only_pinned_copies(self):
        self.assertEqual(set(MANIFEST['records']), set(ex.RECORDS))
        folder = 'research/publication_review_20261106/inputs/clinical-aseeg/'
        for k, ref in MANIFEST['records'].items():
            copy_path = ex.PROJECT / ref['copy']
            self.assertTrue(ref['copy'].startswith(folder))
            self.assertEqual(digest(copy_path.read_bytes()), ref['sha256'], k)
            self.assertFalse(copy_path.stat().st_mode & (stat.S_IWUSR | stat.S_IWGRP | stat.S_IWOTH), k)
            original = ex.PROJECT / ref['path']
            if original.exists():
                self.assertEqual(digest(original.read_bytes()), ref['sha256'], k)
        agg = MANIFEST['pinned_only']['aggregate']
        self.assertNotIn('copy', agg)
        for f in (ex.PROJECT / folder).iterdir():
            self.assertNotIn('aggregate', f.name)
            self.assertNotEqual(digest(f.read_bytes()), agg['sha256'], 'the aggregate was copied')
        self.assertEqual(set(MANIFEST['owner_decisions']['quoted']), {'D38', 'D45', 'D46', 'D52'})
        self.assertEqual(MANIFEST['owner_decisions']['path'], 'research/publication_review_20261106/owner-decisions.json')
        self.assertEqual(MANIFEST['owner_decisions']['local_file']['kept_local'], True)
        self.assertEqual(MANIFEST['owner_decisions']['local_file']['informational'], True)

    # ------------------------------------------------------------------ changed inputs are refused
    def test_changed_records_are_refused(self):
        def move_arm(d):
            d['audit']['recomputed_cohort_values']['arms']['E_SPECTRAL']['balanced_accuracy'] += 1e-9

        def move_count(d):
            next(c for c in d['audit']['checks'] if c['id'] == 'C1-cohorts')['counts']['EO']['people'] = 96

        def add_internal_arm(d):
            d['audit']['recomputed_cohort_values']['arms'][ex.INTERNAL[0]] = {}

        def change_decision(d):
            d['ownerDecisions']['decisions']['D52'] = 'ASEEG gets a dataset page.'

        def change_quote(d):
            next(q for q in d['evidence']['quotes'] if q['id'] == 'site')['quote'] += ' And more.'

        def unconfirm(d):
            d['interpretationCheck']['readings']['S2']['confirmed'] = False

        def unapprove_line(d):
            d['interpretationCheck']['frozen_encoder_line']['decision'] = 'held'

        def change_register_terms(d):
            row = next(e for e in d['openRegister20261028']['entries'] if e['id'] == 'r-model-cbramod')
            row['terms_by_part']['weights']['value'] = 'unknown'

        def drop_sentence(d):
            d['protocol']['deviations_from_neighbouring_rows']['items'][5]['e7'] = 'five bands'

        for edit in (move_arm, move_count, add_internal_arm, change_decision, change_quote, unconfirm, unapprove_line,
                     change_register_terms, drop_sentence):
            with self.assertRaises(ValueError, msg=edit.__name__):
                self.rebuild(edit)

    def test_the_audit_refuses_a_changed_served_file(self):
        def internal_key(p):
            p['arms'][0][ex.INTERNAL[0]] = 0.5

        def move_value(p):
            p['arms'][1]['balanced_accuracy'] += 1e-12

        def drop_contrast(p):
            p['contrasts'].pop()

        def add_tie(p):
            p['rounding']['ties'].append({'value': 0.5, 'fmt': 'pct2', 'prints': '50.00%'})

        def small_count(p):
            p['cohorts']['eyes_open']['people'] = 9

        def flip_flag(p):
            p['contrasts'][2]['interval_excludes_zero'] = False

        def change_attribution(p):
            p['rights']['attribution'] = p['rights']['attribution'].replace('Shalbaf A', 'Shalbaf')

        def change_quote(p):
            p['dataset']['controls_quote'] = 'HCs were matched.'

        def wording(p):
            p['caveats'][0]['text'] += ' Replicated in eyes open.'

        for edit in (internal_key, move_value, drop_contrast, add_tie, small_count, flip_flag, change_attribution,
                     change_quote, wording):
            with self.served_as(edit), self.assertRaises(au.AuditFailure, msg=edit.__name__):
                au.audit()


if __name__ == '__main__':
    unittest.main()
