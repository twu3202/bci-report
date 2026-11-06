"""The electrode-shift release: what must follow from the pinned records, and what must stay out of the served file,
its manifest and its export audit."""
import copy
import hashlib
import json
import re
import stat
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import audit_electrode_shift_export as au
import export_electrode_shift_update as ex
import site_rounding as sr
from export_snapshot import validate_public
from ssvep_followups.blocks_cca import REFUSED_TEXT

MANIFEST_BYTES = ex.MANIFEST.read_bytes()
MANIFEST = json.loads(MANIFEST_BYTES)
HOST_REGEX = REFUSED_TEXT        # host tokens, private roots and the release's refused names, never spelled here
LOCAL_ROOTS = ex.LOCAL_ROOTS
PATHLIKE = re.compile(r'[\w.-]+(?:/[\w .()-]+)+')   # a repo-relative path


def digest(data):
    return hashlib.sha256(data).hexdigest()


def contrast(payload, cid):
    return next(c for c in payload['contrasts'] if c['id'] == cid)


def arm(payload, method, variant, condition, window_s=2):
    return next(a for a in payload['arms'] if (a['method'], a['variant'], a['condition'], a['window_s'])
                == (method, variant, condition, window_s))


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
class ElectrodeShiftRelease(unittest.TestCase):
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
        self.assertEqual(audit['figures_compared'], audit['copied_from_records'] + audit['recomputed'])
        self.assertEqual(self.served['provenance']['manifest_sha256'], digest(MANIFEST_BYTES))

    def test_the_build_is_deterministic(self):
        self.assertEqual(ex.serialized_export(), ex.serialized_export())

    def test_contract_fields(self):
        p = self.payload
        for k in ('schema_version', 'release_id', 'generated_at', 'status', 'release_record', 'not_published',
                  'provenance', 'placement', 'rights', 'rounding'):
            self.assertIn(k, p)
        self.assertEqual((p['schema_version'], p['release_id'], p['generated_at']),
                         ('bci-report-electrode-shift-update-v1', 'electrode-shift-update-20261106', '2026-11-06'))
        self.assertEqual(p['placement']['section'], 'cap-shift')
        self.assertEqual(p['placement']['transfer_map'], {'row': 'sensor', 'state': 'measured', 'key': 'sensor:cap-shift',
                                                          'comparison': False, 'with': None})
        self.assertEqual(p['cohort']['people'], 70)
        self.assertEqual(set(p['rounding']), {'rule', 'helper_sha256', 'ties'})
        self.assertEqual(p['rounding']['helper_sha256'], sr.helper_sha256())
        validate_public(p)
        self.assertIsNone(re.search(r'[㐀-鿿]', json.dumps(p, ensure_ascii=False)))

    # ------------------------------------------------------------------ what the release prints
    def test_twelve_primary_contrasts_and_their_readings(self):
        primary = [c for c in self.payload['contrasts'] if c['role'] == 'primary']
        self.assertEqual(len(primary), 12)
        self.assertEqual(len(self.payload['contrasts']), 144)
        self.assertEqual(sorted(c['direction'] for c in primary).count('lower'), 10)
        self.assertEqual({c['id'] for c in primary if c['direction'] == 'unresolved'},
                         {'P/cca/NB-RIGHT-1', 'P/fbcca/NB-RIGHT-1'})
        self.assertFalse(any(c['within_practical_band'] for c in primary))
        self.assertTrue(all(c['interval_level'] == 0.9958333333333333 for c in primary))
        self.assertTrue(all(c['interval_level'] == 0.95 for c in self.payload['contrasts'] if c['role'] == 'secondary'))

    def test_primary_counts_equal_the_person_count_audit(self):
        losing = {'cca': (49, 19, 4), 'fbcca': (38, 12, 2), 'etrca': (54, 58, 64), 'eegnet': (36, 50, 49)}
        gaining = {'cca': (0, 0, 2), 'fbcca': (1, 0, 0), 'etrca': (0, 0, 0), 'eegnet': (5, 3, 4)}
        audit = self.docs['personCountAudit']['results']['primary_people_down_10pp_or_more_of_70']
        pc = self.payload['people_counts']
        self.assertEqual(pc['of'], self.payload['cohort']['people'])
        for dec in losing:
            for i, (cond, word) in enumerate((('NB-FORWARD-1', 'forward'), ('NB-LEFT-1', 'left'), ('NB-RIGHT-1', 'right'))):
                row = pc['primary'][f'P/{dec}/{cond}']
                self.assertEqual(row['losing_10pp_or_more_exact'], losing[dec][i])
                self.assertEqual(row['losing_10pp_or_more_exact'], audit[dec][word])
                self.assertEqual(row['gaining_10pp_or_more_exact'], gaining[dec][i])
        self.assertEqual(len(pc['secondary_descriptive']), 24)
        for row in list(pc['primary'].values()) + list(pc['secondary_descriptive'].values()):
            for v in row.values():
                self.assertIs(type(v), int)

    def test_bridges_equal_the_published_cells(self):
        track = next(t for t in self.docs['mvp']['tracks'] if t['id'] == 'beta-8ch')
        y = {r['id']: r['y'] for r in track['rows']}
        b = self.payload['bridges']
        self.assertEqual(b['cca']['published_pct'], y['cca'])
        self.assertEqual(b['cca']['original_pct'], y['cca'])
        self.assertEqual(b['ridge']['original_pct'], y['spectral-ridge'])
        self.assertEqual(b['cbramod']['original_pct'], y['cbramod'])
        self.assertLess(abs(b['eegnet']['three_seed_mean_pct'] - y['eegnet']), 0.23)
        self.assertEqual(b['eegnet']['published_one_seed_pct'], y['eegnet'])

    def test_fbcca_original_is_the_core_protocol_value(self):
        b = self.payload['bridges']
        e1 = self.docs['e1Aggregate']['protocols']['beta-8ch']['fbcca']['mean_balanced_accuracy_pct']
        self.assertEqual(b['fbcca_original_pct'], 79.08928571428571)
        self.assertEqual(b['fbcca_original_pct'], e1)
        self.assertEqual(arm(self.payload, 'fbcca', 'deployed', 'ORIG')['accuracy_pct'], e1)
        self.assertNotIn('interval', json.dumps(b))
        self.assertEqual(self.payload['interval_method'], 'participant bootstrap, 100,000 draws')
        self.assertEqual(json.dumps(self.payload).count('participant bootstrap, 100,000 draws'), 1)

    def test_arms(self):
        arms = self.payload['arms']
        self.assertEqual(len(arms), 39)
        self.assertEqual(sum(a['window_s'] == 2 and a['variant'] == 'deployed' for a in arms), 24)
        self.assertEqual(sum(a['variant'] == 'recalibrated' for a in arms), 12)
        self.assertEqual({(a['method'], a['condition']) for a in arms if a['window_s'] == 1},
                         {('cca', 'ORIG'), ('fbcca', 'ORIG'), ('etrca', 'ORIG')})
        self.assertFalse(any(a['condition'].startswith('SPL') for a in arms))

    def test_maps_and_sensitivity(self):
        self.assertEqual([m['sites_kept'] for m in self.payload['neighbour_maps']], [3, 6, 6])
        self.assertEqual(self.payload['neighbour_maps'][0]['kept'], ['PO3', 'POZ', 'PO4'])
        s = self.payload['sensitivity']
        self.assertEqual((s['people_flagged'], s['people'], s['primary_means_keep_sign']), (3, 67, True))
        self.assertEqual(s['max_abs_shift_of_primary_means_pp'], 1.122601279317692)
        self.assertEqual(sr.site(s['max_abs_shift_of_primary_means_pp'], 'num1'), '1.1')
        self.assertEqual(au.site_string(s['max_abs_shift_of_primary_means_pp'], 'num1'), '1.1')

    # ------------------------------------------------------------------ rounding (M1)
    def test_the_exact_halves_print_half_away_from_zero(self):
        p = self.payload
        cases = [
            (contrast(p, 'S3-refit-loss/etrca/NB-FORWARD-1')['mean_pp'], 'ppr1', '−5.8 pp'),
            (contrast(p, 'S4-spline/etrca/LEFT-1cm')['mean_pp'], 'ppr1', '−5.8 pp'),
            (contrast(p, 'S6-1s-drop/cca/NB-RIGHT-1')['mean_pp'], 'ppr1', '−0.3 pp'),
            (arm(p, 'etrca', 'deployed', 'NB-FORWARD-1')['accuracy_pct'], 'pct1raw', '55.3%'),
            (arm(p, 'etrca', 'recalibrated', 'NB-LEFT-1')['accuracy_pct'], 'pct1raw', '79.3%'),
            (contrast(p, 'P/cca/NB-FORWARD-1')['mean_pp'], 'sgr2', '−17.63'),
            (contrast(p, 'P/cca/NB-FORWARD-1')['mean_pp'], 'ppr1', '−17.6 pp'),
            (arm(p, 'cbramod', 'deployed', 'NB-FORWARD-1')['interval95_pct'][1], 'pct1raw', '27.8%'),
        ]
        for value, fmt, want in cases:
            self.assertEqual(sr.site(value, fmt), want, (value, fmt))
            self.assertEqual(sr.rule(value, fmt), want, (value, fmt))
            self.assertEqual(au.site_string(value, fmt), want, (value, fmt))
        # the stored doubles are the exact halves, never the record's neighbours
        self.assertEqual(contrast(p, 'S3-refit-loss/etrca/NB-FORWARD-1')['mean_pp'], -5.75)
        self.assertEqual(contrast(p, 'S6-1s-drop/cca/NB-RIGHT-1')['mean_pp'], -0.25)
        self.assertEqual(arm(p, 'etrca', 'deployed', 'NB-FORWARD-1')['accuracy_pct'], 55.25)

    def test_known_ties_of_this_payload(self):
        ties = self.payload['rounding']['ties']
        outside = {(o['value'], o['fmt'], o['prints']) for o in MANIFEST['rounding']['known_ties_outside_payload']}
        known = sr.known_ties(payload=ex.FILE)
        # The plan's table for this payload (§12.1), pinned: value in the stored unit, format, printed string.
        self.assertEqual(sorted((kt.value, kt.fmt, kt.expected) for kt in known), sorted([
            (-5.75, 'ppr1', '−5.8 pp'), (-5.75, 'ppr1', '−5.8 pp'), (-0.25, 'ppr1', '−0.3 pp'),
            (55.25, 'pct1raw', '55.3%'), (79.25, 'pct1raw', '79.3%'), (-17.625, 'sgr2', '−17.63'),
            (61.75, 'pct1raw', '61.8%'), (74.75, 'pct1raw', '74.8%'), (27.75, 'pct1raw', '27.8%')]))
        agg_arms = self.docs['aggregate']['arms']
        for kt in known:
            hit = [t for t in ties if (t['value'], t['fmt'], t['prints'], t.get('unsnapped'))
                   == (kt.value, kt.fmt, kt.expected, kt.unsnapped)]
            if hit:
                continue
            self.assertIn((kt.value, kt.fmt, kt.expected), outside, kt.path)
            method, variant, cond = re.match(r'arm (\w+) (\w+) (\S+) accuracy_pct', kt.path).groups()
            rec = [a for a in agg_arms if (a['method'], a['variant'], a['condition'], a['window']) == (method, variant, cond, 500)]
            self.assertEqual(rec[0]['accuracy_pct'], kt.unsnapped)
            self.assertEqual(sr.store(rec[0]['accuracy_pct'], kt.fmt)[1]['prints'], kt.expected)
            self.assertFalse(any((a['method'], a['variant'], a['condition']) == (method, variant, cond)
                                 for a in self.payload['arms']))
        self.assertEqual(len(outside), 2)

    def test_every_tie_and_every_printed_leaf_follow_the_rule(self):
        for t in self.payload['rounding']['ties']:
            self.assertEqual(sr.site(t['value'], t['fmt']), t['prints'], t['leaf'])
            self.assertEqual(sr.rule(t['value'], t['fmt']), t['prints'], t['leaf'])
            self.assertTrue(sr.dyadic(sr.exact(t['value'])), t['leaf'])
            if 'unsnapped' in t:
                self.assertLessEqual(abs(t['unsnapped'] - t['value']), 1e-9)
        for a in self.payload['arms']:
            for v in [a['accuracy_pct'], *a['interval95_pct']]:
                for fmt in ('pct1raw', 'pct2raw'):
                    self.assertEqual(sr.site(v, fmt), sr.rule(v, fmt))
        for c in self.payload['contrasts']:
            for v, fmts in ((c['mean_pp'], ('ppr1', 'ppr2', 'sgr2')), (c['interval_pp'][0], ('sgr1', 'sgr2')),
                            (c['interval_pp'][1], ('ppr1', 'ppr2', 'sgr2'))):
                for fmt in fmts:
                    self.assertEqual(sr.site(v, fmt), sr.rule(v, fmt), (c['id'], v, fmt))

    def test_leaves_without_a_half_keep_their_recorded_double(self):
        agg = {c['id']: c for c in self.docs['aggregate']['contrasts']}
        snapped = {t['leaf'] for t in self.payload['rounding']['ties'] if 'unsnapped' in t}
        for c in self.payload['contrasts']:
            if f'{c["id"]} mean_pp' not in snapped:
                self.assertEqual(c['mean_pp'], agg[c['id']]['mean_pp'])
        self.assertEqual(contrast(self.payload, 'P/fbcca/NB-FORWARD-1')['interval_pp'][1], -8.68152901785717)

    def test_how_it_was_checked_names_each_check_once(self):
        hc = self.payload['how_checked']
        self.assertEqual([h['id'] for h in hc], ['prespecified', 'freeze', 'audit', 'interpretation'])
        pca = self.docs['personCountAudit']
        audit_item = hc[2]
        self.assertEqual(audit_item['max_abs_interval_difference_pp'],
                         pca['results']['primary_intervals']['max_abs_diff_pp'])
        self.assertEqual((audit_item['checks_passed'], audit_item['checks']), (263, 263))
        self.assertEqual(audit_item['text'],
                         'A read-only independent audit recomputed from the sealed predictions every person’s accuracy, '
                         'the twelve primary intervals and the counts of people losing or gaining 10 points or more '
                         '(in whole trials), and repeated the channel check.')
        self.assertEqual(hc[3]['text'], 'An independent reader who had no part in the study checked the interpretation '
                                        'of the results against the records before publication.')
        self.assertFalse(any(re.search(r'\bsecond\b|every claim', h['text'], re.I) for h in hc))

    def test_arm_levels_outside_the_payload_are_named_as_they_enter(self):
        item = [s for s in self.payload['not_published'] if s.startswith('Accuracies of the interpolated')]
        self.assertEqual(item, ['Accuracies of the interpolated (spline) arms and of the shifted 1-s arms as levels; '
                                'they enter only through contrasts: minus the original cap, minus the neighbour map at '
                                'the same angle (the spline steps), or deployed minus recalibrated (1-s eTRCA).'])
        wanted = [(a['method'], a['variant'], a['condition'], 500 if a['window_s'] == 2 else 250)
                  for a in self.payload['arms']]
        agg = self.docs['aggregate']
        pairs = ex.check_contrast_definitions(agg)
        self.assertEqual(ex.trace_arms_outside(agg, wanted, pairs), len(agg['arms']) - 39)
        step = ('etrca', 'deployed', 'SPL-RIGHT-STEP', 500)
        recal_1s = ('etrca', 'recalibrated', 'NB-LEFT-1', 250)
        for extra in ([('S4-spline', step, ('etrca', 'deployed', 'ORIG', 500))],      # a step against the original cap
                      [('S6-1s-drop', recal_1s, ('etrca', 'deployed', 'ORIG', 250))]):  # a recalibrated 1-s arm as a level
            with self.assertRaises(ValueError):
                ex.trace_arms_outside(agg, wanted, pairs + extra)
        with self.assertRaises(ValueError):     # the 1-s original cap outside the payload is neither spline nor shifted
            ex.trace_arms_outside(agg, wanted[:-1], pairs)

    # ------------------------------------------------------------------ what stays out
    def test_refused_keys_are_absent(self):
        keys = set(all_keys(self.served))
        for k in ('eegnet_per_seed_mean_pp', 'people_down_10pp_or_more', 'people_up_10pp_or_more',
                  'sensitivity_without_flagged', 'prediction_files_sha256', 'down5', 'up5', 'median',
                  'sensitivity_exclude_participants'):
            self.assertNotIn(k, keys)
        self.assertFalse(any('per_seed' in k or 'median' in k for k in keys))

    def test_refusals_by_key_and_text(self):
        host = next(k for k in self.docs['personCountAudit'] if k.startswith('files_read_on_'))[len('files_read_on_'):-len('_sha256')]
        cases = [
            ({'eegnet_per_seed_mean_pp': [1.0, 2.0]}, 'refused key'),
            ({'people_down_10pp_or_more': 48}, 'refused key'),
            ({'median': 1.0}, 'refused key'),
            ({'note': 'pre-registered analysis'}, 'refused'),
            ({'note': 'every mean keeps its direction'}, 'refused'),
            ({'note': 'below FBCCA in every direction'}, 'refused'),
            ({'note': 'no loss to the right'}, 'refused'),
            ({'note': 'robust at 1 cm'}, 'refused'),
            ({'note': 'within two points'}, 'refused'),
            ({'note': 'the best decoder'}, 'ranking'),
            ({'note': 'kept on /Users/someone/x'}, 'private path'),
            ({'note': f'kept on {host} only'}, 'host'),
            ({'note': 'cited at ICLR'}, 'conference'),
            ({'note': 'the v10 numbers'}, 'version'),
            ({'note': 'updated this week'}, 'update'),
            ({'note': 'flagged people 4, 9 and 11'}, 'flag'),
            ({'flagged': [1, 2, 3]}, 'flag'),
            ({'note': 'a workstation run'}, 'workstation'),
        ]
        for extra, why in cases:
            payload = copy.deepcopy(self.payload)
            payload['caveats'].append(extra)
            with self.assertRaises(ValueError, msg=why):
                ex.refuse(payload)
        ex.refuse(copy.deepcopy(self.payload))   # the anchor 'v9-montage' and the Figshare record version pass

    def test_manifest_and_export_audit_hold_no_private_token(self):
        for path in (ex.MANIFEST, ex.EXPORT_AUDIT):
            text = path.read_text()
            doc = json.loads(text)
            self.assertIsNone(HOST_REGEX.search(text), path.name)
            self.assertIsNone(LOCAL_ROOTS.search(text), path.name)
            self.assertIsNone(re.search(r'workstation|ICLR|OpenReview|NeurIPS|submission|anonymous|superseded|pending',
                                        text, re.I), path.name)
            self.assertIsNone(re.search(r'\bsub-(?!bands?\b)[A-Za-z]*\d[A-Za-z0-9]*\b', text), path.name)
            for s in json_strings(doc):
                if PATHLIKE.fullmatch(s):
                    continue     # a repo-relative path keeps its folder names
                self.assertIsNone(re.search(r'\breview', s, re.I), (path.name, s[:60]))

    def test_records_are_read_only_pinned_copies(self):
        self.assertEqual(set(MANIFEST['records']), set(ex.RECORDS))
        for k, ref in MANIFEST['records'].items():
            copy_path = ex.PROJECT / ref['copy']
            self.assertTrue(ref['copy'].startswith('research/publication_review_20261106/inputs/electrode-shift/'))
            self.assertEqual(digest(copy_path.read_bytes()), ref['sha256'], k)
            self.assertFalse(copy_path.stat().st_mode & (stat.S_IWUSR | stat.S_IWGRP | stat.S_IWOTH), k)
            original = ex.PROJECT / ref['path']
            if original.exists():
                self.assertEqual(digest(original.read_bytes()), ref['sha256'], k)
        text = ex.MANIFEST.read_text()
        self.assertNotIn('inputs/protocol.json', text)
        self.assertNotIn('redact', text.lower())
        self.assertEqual(MANIFEST['protocol_identity']['sha256'], self.docs['aggregate']['protocol_sha256'])
        self.assertEqual(set(MANIFEST['owner_decisions']['quoted']), {'D38', 'D45', 'D46'})
        self.assertEqual(MANIFEST['owner_decisions']['local_file']['kept_local'], True)
        self.assertEqual(MANIFEST['owner_decisions']['local_file']['informational'], True)

    # ------------------------------------------------------------------ changed inputs are refused
    def test_changed_records_are_refused(self):
        def flip_direction(d):
            d['aggregate']['contrasts'][8]['direction'] = 'lower'

        def move_bridge(d):
            t = next(t for t in d['mvp']['tracks'] if t['id'] == 'beta-8ch')
            next(r for r in t['rows'] if r['id'] == 'cca')['y'] += 1e-9

        def move_e1(d):
            d['e1Aggregate']['protocols']['beta-8ch']['fbcca']['mean_balanced_accuracy_pct'] = 79.09

        def move_count(d):
            d['personCountAudit']['contrasts']['P/cca/NB-FORWARD-1']['aggregate_float_field_down_up'] = [49, 0]

        def change_decision(d):
            d['ownerDecisions']['decisions']['D46'] = 'Per-seed values may print.'

        def drop_sentence(d):
            d['protocolProse'] = d['protocolProse'].replace('NB-FORWARD-1 keeps 3 of the 8 original sites', 'NB-FORWARD-1 keeps')

        for edit in (flip_direction, move_bridge, move_e1, move_count, change_decision, drop_sentence):
            with self.assertRaises(ValueError, msg=edit.__name__):
                self.rebuild(edit)

    def test_the_audit_refuses_a_changed_served_file(self):
        def count(p):
            p['people_counts']['primary']['P/cca/NB-FORWARD-1']['losing_10pp_or_more_exact'] = 48

        def unsnap(p):
            next(a for a in p['arms'] if (a['method'], a['variant'], a['condition']) ==
                 ('etrca', 'deployed', 'NB-FORWARD-1'))['accuracy_pct'] = 55.25000000000001

        def tie_dropped(p):
            p['rounding']['ties'].pop()

        def extra_key(p):
            p['sensitivity']['median'] = 1.0

        def bridge_interval(p):
            p['bridges']['fbcca_interval95_pct'] = [75.0, 83.0]

        def flag_ids(p):
            p['sensitivity']['flagged_numbers'] = [1, 2, 3]

        def two_audits(p):
            p['how_checked'][2]['text'] = p['how_checked'][2]['text'].replace('A read-only', 'A second read-only')

        def claims_everything(p):
            p['how_checked'][3]['text'] = ('An independent reader who had no part in the study checked every claim '
                                           'printed here against the records before publication.')

        def levels_as_contrast_with_original(p):
            i = next(i for i, s in enumerate(p['not_published']) if s.startswith('Accuracies of the interpolated'))
            p['not_published'][i] = ('Accuracies of the interpolated (spline) arms and of the shifted 1-s arms as '
                                     'levels; each is published as its contrast with the original cap.')

        for edit in (count, unsnap, tie_dropped, extra_key, bridge_interval, flag_ids, two_audits, claims_everything,
                     levels_as_contrast_with_original):
            with self.served_as(edit), self.assertRaises(au.AuditFailure, msg=edit.__name__):
                au.audit()


if __name__ == '__main__':
    unittest.main()
