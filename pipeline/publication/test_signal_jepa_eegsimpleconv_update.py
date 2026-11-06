"""Unit tests for the Signal-JEPA / EEGSimpleConv export (release signal-jepa-eegsimpleconv-update-20261106).

Run after the export and its audit:

    cd pipeline/publication && python3 export_signal_jepa_eegsimpleconv_update.py \
        && python3 audit_signal_jepa_eegsimpleconv_export.py && python3 -m unittest test_signal_jepa_eegsimpleconv_update -v

What they hold: the gate; byte equality of the two served copies and of a fresh build; the audit's pass for exactly
these bytes and this manifest; the allowlist; the EEGNet anchors against mvp.json; the D57 label on Signal-JEPA only;
seed means only for EEGSimpleConv, with no per-seed key or value and no seed number in any string; the correction
fragments; this payload's KNOWN_TIES and every printed leaf's string; the records as read-only copies equal to their
pins; the owner decisions quoted from the neutral copy only; no host, machine, user or path token, venue or review word
and no 'workstation' in the manifest and the export audit; the refusals of both programs on altered payloads; and,
once the site's ZH map exists, a key for every English sentence. The commenter rule is read through
blocks_cca.REFUSED_TEXT (no literal of the name here).
"""
from __future__ import annotations

import copy
import hashlib
import json
import os
import re
import tempfile
import unittest
from pathlib import Path

import audit_signal_jepa_eegsimpleconv_export as AUD
import export_signal_jepa_eegsimpleconv_update as X
import nsp_guard
import site_rounding as R
from ssvep_followups import blocks_cca

PROJECT = X.PROJECT
HOST = re.compile(r'threadripper|ryzen|\bamd\b|epyc|xeon|\bintel\b|ubuntu|darwin|macos|\btrx\w*|gal4|bigdata|bci_arena'
                  r'|\btwu\b|\basus\b|win5060|tailscale|tailnet|\.local\b|(?<![\d.])(?:192\.168|100\.\d{1,3})\.\d{1,3}\.\d{1,3}\b'
                  r'|\bhost(?:name)?s?\b|\bmac\b|\bmps\b|apple|\bcuda\b|\bgpu\b', re.IGNORECASE)
LOCAL_ROOTS = re.compile(r'/(?:Volumes|Users|home|mnt|media|private|tmp|srv|root|opt|var)/|(?:^|[\s(])~/', re.IGNORECASE)
VENUE = re.compile(r'iclr|openreview|\bsubmission|\banonymous\b|\bvenue\b|\bconference\b|\bworkshop\b', re.IGNORECASE)
PATH_KEYS = {'path', 'copy', 'file'}
EXPECTED_TOP = ['schema_version', 'release_id', 'generated_at', 'status', 'title', 'placement', 'models', 'protocols',
                'comparison_rule', 'notes', 'rights', 'correction', 'directory_status', 'release_record', 'audits',
                'not_published', 'printed_formats', 'rounding', 'provenance']
SEED_IDS = (20260919, 20260920, 20260921)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def strings_with_keys(obj, key=None):
    if isinstance(obj, dict):
        for k, v in obj.items():
            yield None, str(k)
            yield from strings_with_keys(v, k)
    elif isinstance(obj, list):
        for v in obj:
            yield from strings_with_keys(v, key)
    elif isinstance(obj, str):
        yield key, obj


class Base(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = X.OUTPUTS[0].read_bytes()
        cls.payload = json.loads(cls.data)
        cls.manifest_bytes = X.MANIFEST.read_bytes()
        cls.manifest = json.loads(cls.manifest_bytes)
        cls.audit = json.loads(X.EXPORT_AUDIT.read_text())
        cls.mvp = json.loads((PROJECT / X.MVP).read_text())
        cls.neutral = json.loads((PROJECT / X.OWNER_COPY).read_text())
        cls.copies = {r['path']: PROJECT / r['copy'] for r in cls.manifest['inputs']['records']}

    def copy_json(self, key):
        return json.loads(self.copies[X.REC[key]].read_text())


class GateAndBytes(Base):
    def test_gate_is_open(self):
        self.assertEqual(X.gate_open(), (True, 'the independent interpretation check passes with no holds'))

    def test_gate_closed_variants(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.assertFalse(X.gate_open(root)[0])                       # missing
            gate = root / X.GATE
            gate.parent.mkdir(parents=True)
            for record in ({'pass': False, 'holds': []}, {'pass': True, 'holds': ['x']}, {'pass': True}):
                gate.write_text(json.dumps(record))
                self.assertFalse(X.gate_open(root)[0], record)
            gate.write_text('{not json')
            self.assertFalse(X.gate_open(root)[0])

    def test_served_copies_identical_and_reproducible(self):
        self.assertEqual(X.OUTPUTS[0].read_bytes(), X.OUTPUTS[1].read_bytes())
        self.assertEqual(X.serialized_export(), self.data)
        self.assertTrue(self.data.endswith(b'}\n'))

    def test_audit_passes_for_these_bytes(self):
        self.assertEqual(self.audit['status'], 'pass')
        self.assertEqual(self.audit['release_id'], X.RELEASE_ID)
        self.assertEqual(self.audit['export_sha256'], hashlib.sha256(self.data).hexdigest())
        self.assertEqual(self.audit['manifest_sha256'], sha(X.MANIFEST))
        self.assertEqual(self.payload['provenance']['manifest_sha256'], sha(X.MANIFEST))
        self.assertTrue(self.audit['checks'] and all(self.audit['checks'].values()))

    def test_audit_holds_pass_fail_and_hashes_only(self):
        self.assertEqual(set(self.audit), {'status', 'release_id', 'export_sha256', 'manifest_sha256', 'auditor',
                                           'independence', 'inputs_sha256', 'sealed_files_sha256', 'checks'})
        for group in ('inputs_sha256', 'sealed_files_sha256'):
            for v in self.audit[group].values():
                self.assertRegex(v, r'^[0-9a-f]{64}$')
        self.assertTrue(all(isinstance(v, bool) for v in self.audit['checks'].values()))
        # No figure in a check name: the audit file states results only by pass or fail.
        for name in self.audit['checks']:
            self.assertIsNone(re.search(r'\d', name.replace('D57', '').replace('F1', '')), name)

    def test_audit_imports_nothing_from_the_exporter_or_rounding_helper(self):
        src = Path(AUD.__file__).read_text()
        self.assertIsNone(re.search(r'^(?:from|import) (?:export_signal_jepa_eegsimpleconv_update|site_rounding)\b', src, re.M))


class Fields(Base):
    def test_top_level_allowlist_and_contract(self):
        self.assertEqual(list(self.payload), EXPECTED_TOP)
        p = self.payload
        self.assertEqual((p['schema_version'], p['release_id'], p['generated_at'], p['status']),
                         (X.SCHEMA, X.RELEASE_ID, '2026-11-06', 'reviewed aggregate'))
        self.assertEqual(set(p['rounding']), {'rule', 'helper_sha256', 'ties'})
        self.assertEqual(p['rounding']['helper_sha256'], R.helper_sha256())
        self.assertEqual(p['placement']['pages'], ['/protocols/mi-rest/', '/protocols/arithmetic-rest/'])
        for k in ('core_matrix_row', 'foundation_encoder_table', 'matrix_plot', 'leaderboard'):
            self.assertIs(p['placement'][k], False)
        self.assertEqual([q['id'] for q in p['protocols']], ['mi-rest', 'arithmetic-rest'])

    def test_eegnet_anchors_equal_mvp(self):
        for q in self.payload['protocols']:
            (t,) = [t for t in self.mvp['tracks'] if t['id'] == q['id']]
            (row,) = [r for r in t['rows'] if r['id'] == 'eegnet']
            c = q['signal_jepa']['comparison']
            self.assertEqual(c['comparator_percent'], row['y'])                                   # exactly
            self.assertEqual(c['eegnet_three_seed_mean_percent'], t['seedSensitivity']['meanPercent'])
            e = q['eegsimpleconv']['comparison']
            self.assertEqual(e['comparator_percent'], t['seedSensitivity']['meanPercent'])        # the mvp value
            agg = {r['protocol']: r for r in self.copy_json('aggregate')['rows']}[q['id']]
            self.assertLessEqual(abs(agg['eegsimpleconv']['comparison']['comparator_percent']
                                     - t['seedSensitivity']['meanPercent']), 1e-12)
            self.assertEqual(q['people'], t['subjects'])
            self.assertGreaterEqual(q['people'], 10)

    def test_d57_label_on_signal_jepa_only(self):
        label = re.search(r'"([^"]*)"\.$', self.neutral['decisions']['D57']).group(1)
        self.assertEqual(label, "against the matrix's one-seed EEGNet cell; training variance not included")
        for q in self.payload['protocols']:
            self.assertEqual(q['signal_jepa']['comparison']['comparator_label'], label)
            self.assertNotIn('comparator_label', q['eegsimpleconv']['comparison'])
            self.assertIsNone(q['eegsimpleconv']['comparison']['interval'])
        self.assertEqual(self.data.decode().count(label), 2)

    def test_eegsimpleconv_seed_means_only(self):
        study = self.copy_json('study_aggregate')
        per_seed = []
        for ds in study['datasets']:
            for r in ds['results']:
                per_seed += list((r.get('seed_balanced_accuracy') or {}).values())
                per_seed += [r[k] for k in ('three_seed_balanced_accuracy_sample_std',
                                            'three_seed_balanced_accuracy_range_percentage_points') if k in r]
                for pair in (r.get('seed_matched_paired_delta_bootstrap_95_percentage_points') or {}).values():
                    per_seed += pair
        self.assertGreaterEqual(len(per_seed), 20)
        forms = {f for x in per_seed for f in (x, x * 100, x / 100)}
        held = self.copy_json('aggregate')['available_on_owner_request_not_recommended_now']
        forms |= {x for pair in held['eegsimpleconv_seed_averaged_descriptive_interval_95_percent'].values() for x in pair}
        nums = [x for _, x in X.numbers(self.payload)]
        self.assertFalse([x for x in nums if isinstance(x, float) and x in forms])
        self.assertFalse([x for x in nums if x in SEED_IDS])
        keys = {k for _, k in X.keys(self.payload)}
        self.assertFalse(keys & X.REFUSED_KEYS)
        self.assertFalse([k for k in keys if re.search(r'(?:^|_)per_|sample_std|range_percentage|runtime|seconds_all', k)])

    def test_no_seed_number_in_any_string(self):
        for _, s in X.strings(self.payload):
            self.assertIsNone(X.SEED_TEXT.search(s), s)
        self.assertNotIn('bootstrap_seed', self.data.decode())
        for q in self.payload['protocols']:
            self.assertEqual(q['signal_jepa']['comparison']['bootstrap'], {'draws': 10000, 'unit': 'participant'})

    def test_correction_fragments_and_statuses(self):
        corr = self.payload['correction']
        for name, fragment in corr['released_notes'].items():
            (m,) = [m for m in self.mvp['models'] if m['name'] == name]
            self.assertIn(fragment, m['note'])
            self.assertEqual(m['status'], 'Research candidate')
            self.assertEqual(corr['released_status'][name], 'Research candidate')
        self.assertEqual(corr['files'], ['experiments.json'])
        self.assertEqual(self.payload['directory_status']['released_status'], 'Research candidate')
        self.assertNotRegex(corr['text_en'], r'(?i)\bfalse\b|\bwrong\b|\berror\b|\bmistake')

    def test_notes_and_not_published_from_the_independent_check(self):
        ind = self.copy_json('independent')
        cav = {c['id']: c['en'] for c in ind['caveats_to_print_once_each'] if 'en' in c}
        notes = {n['id']: n['text'] for n in self.payload['notes']}
        self.assertEqual(notes['input'], cav['input-contract'])
        self.assertEqual(notes['esc-seeds'], cav['esc-seeds'])
        self.assertEqual(notes['pretraining-data'], cav['pretraining-data'])
        self.assertIn('{eegnet_three_seed_mean}', notes['sj-comparator'])
        self.assertEqual(self.payload['comparison_rule'], cav['comparison-rule'])
        self.assertEqual(self.payload['not_published'], ind['not_published'])

    def test_input_contract_has_no_version_clause(self):
        t = self.payload['models']['signal_jepa']['input_contract']
        self.assertNotRegex(t, r'(?i)\bv\d+\b|further-encoder')
        self.assertTrue(self.copy_json('aggregate')['rows'][0]['signal_jepa']['input_contract'].startswith(t))

    def test_no_han_and_plain_json(self):
        self.assertIsNone(X.HAN.search(self.data.decode()))
        X.validate_public(self.payload)


class Rounding(Base):
    def test_known_ties_pinned(self):
        ties = self.payload['rounding']['ties']
        kts = R.known_ties(payload=X.NAME)
        self.assertEqual(len(kts), 6)
        self.assertEqual(len(ties), len(kts))
        for kt in kts:
            match = [t for t in ties if t['value'] == kt.value and t['fmt'] == kt.fmt]
            self.assertEqual(len(match), 1, kt)
            t = match[0]
            self.assertEqual(t['prints'], kt.expected)
            self.assertEqual(t.get('unsnapped'), kt.unsnapped)
            self.assertEqual(R.site(t['value'], t['fmt']), kt.expected)
            self.assertEqual(R.rule(t['value'], t['fmt']), kt.expected)
            self.assertEqual(AUD.leaf(self.payload, t['leaf']), kt.value)
        printed = {(t['value'], t['prints']) for t in ties}
        self.assertEqual({p for p in printed if p[1] in ('67.25%', '−3.75 pp', '−11.25')},
                         {(67.25, '67.25%'), (-3.75, '−3.75 pp'), (-11.25, '−11.25')})

    def test_every_printed_leaf_prints_its_exact_value(self):
        for path, fmt in self.payload['printed_formats'].items():
            v = AUD.leaf(self.payload, path)
            self.assertEqual(R.site(v, fmt), R.rule(v, fmt), path)
            sib = X.SIBLING.get(fmt)
            if sib:
                self.assertEqual(R.site(v, sib), R.rule(v, sib), path)

    def test_printed_strings(self):
        p = self.payload['protocols']
        got = [R.site(p[0]['signal_jepa']['percent']['balanced_accuracy'], 'pct2raw'),
               *(R.site(x, 'pct2raw') for x in p[0]['signal_jepa']['percent']['interval_95']),
               R.site(p[0]['signal_jepa']['macro_f1'], 'num3'),
               R.site(p[0]['signal_jepa']['comparison']['difference_pp'], 'ppr2'),
               *(R.site(x, 'sgr2') for x in p[0]['signal_jepa']['comparison']['interval_pp']),
               R.site(p[0]['eegsimpleconv']['percent']['seed_mean_balanced_accuracy'], 'pct2raw'),
               R.site(p[0]['eegsimpleconv']['seed_mean_macro_f1'], 'num3'),
               R.site(p[0]['eegsimpleconv']['comparison']['mean_of_seed_matched_differences_pp'], 'ppr2'),
               R.site(p[1]['signal_jepa']['percent']['balanced_accuracy'], 'pct2raw'),
               *(R.site(x, 'pct2raw') for x in p[1]['signal_jepa']['percent']['interval_95']),
               R.site(p[1]['signal_jepa']['macro_f1'], 'num3'),
               R.site(p[1]['signal_jepa']['comparison']['difference_pp'], 'ppr2'),
               *(R.site(x, 'sgr2') for x in p[1]['signal_jepa']['comparison']['interval_pp']),
               R.site(p[1]['eegsimpleconv']['percent']['seed_mean_balanced_accuracy'], 'pct2raw'),
               R.site(p[1]['eegsimpleconv']['seed_mean_macro_f1'], 'num3'),
               R.site(p[1]['eegsimpleconv']['comparison']['mean_of_seed_matched_differences_pp'], 'ppr2')]
        self.assertEqual(got, ['67.25%', '63.42%', '70.50%', '0.669', '−3.75 pp', '−7.58', '−0.17', '59.33%', '0.530',
                               '−10.14 pp', '51.11%', '48.84%', '53.47%', '0.508', '−16.53 pp', '−21.53', '−11.25',
                               '61.90%', '0.577', '−5.62 pp'])
        self.assertTrue(p[1]['signal_jepa']['interval_includes_chance'])
        self.assertFalse(p[0]['signal_jepa']['interval_includes_chance'])

    def test_leaves_store_dyadic_half(self):
        L = X.Leaves()
        self.assertEqual(L.put(67.25000000000001, 'pct2raw', 'a'), 67.25)
        self.assertEqual(L.put(70.5, 'pct2raw', 'b'), 70.5)
        self.assertEqual(L.put(10, 'count', 'c'), 10)
        self.assertIsInstance(L.put(10, 'count', 'd'), int)
        self.assertEqual([(t['leaf'], t['fmt']) for t in L.ties], [('a', 'pct2raw'), ('a', 'pct1raw')])


class Records(Base):
    def test_copies_read_only_and_equal_to_pins(self):
        self.assertEqual(set(self.copies), set(X.REC.values()))
        for r in self.manifest['inputs']['records']:
            src, dst = PROJECT / r['path'], PROJECT / r['copy']
            self.assertTrue(dst.resolve().is_relative_to(X.COPIES.resolve()))
            self.assertEqual(sha(dst), r['sha256'])
            self.assertEqual(sha(src), r['sha256'])
            self.assertFalse(os.access(dst, os.W_OK), r['copy'])
            self.assertRegex(r['sha256'], r'^[0-9a-f]{64}$')
        self.assertIn(X.GATE, self.copies)

    def test_copies_are_git_ignored(self):
        text = (PROJECT / '.gitignore').read_text()
        self.assertIn('research/publication_review_*/inputs/', text)

    def test_owner_decisions_quoted_from_neutral_copy_only(self):
        od = self.manifest['approval']['ownerDecisions']
        self.assertEqual(od['path'], 'research/publication_review_20261106/owner-decisions.json')
        self.assertEqual(list(od['quoted']), ['D38', 'D45', 'D46', 'D51', 'D57'])
        for k, v in od['quoted'].items():
            self.assertEqual(self.neutral['decisions'][k], v)
        local = od['local_round_file']
        self.assertEqual(set(local), {'file', 'sha256_when_quoted', 'kept_local', 'informational'})
        self.assertIs(local['kept_local'], True)
        self.assertIs(local['informational'], True)
        # The local file's hash is informational: no program compares it.
        for prog in (X.__file__, AUD.__file__):
            self.assertNotIn(local['sha256_when_quoted'], Path(prog).read_text())

    def test_released_files_unchanged(self):
        for s in self.manifest['inputs']['served_files']:
            self.assertEqual(sha(PROJECT / s['path']), s['sha256'])
        self.assertEqual(sha(PROJECT / 'site/src/data/mvp.json'), '113de335c17043bd9f720cf6e46663ff8bb2a11ddedaa49282765ed732807cd0')


class Privacy(Base):
    def scan(self, obj, label, payload=False):
        found = []
        for key, s in strings_with_keys(obj):
            blank = re.sub(r'https?://\S+', ' ', s)
            if LOCAL_ROOTS.search(s):
                found.append(('local root', s))
            if HOST.search(blank):
                found.append(('host or machine', s))
            if blocks_cca.REFUSED_TEXT.search(blank):
                found.append(('refused text', s))
            if nsp_guard.refused(s, 'site'):
                found.append(('refused token', s))
            if VENUE.search(blank) or re.search(r'ICLR\s*2027', s, re.I):
                found.append(('venue', s))
            if re.search(r'(?i)workstation', s):
                found.append(('workstation', s))
            if not payload and key not in PATH_KEYS and nsp_guard.NSP_PLAIN_WORDS.search(s):
                found.append(('review word', s))
        self.assertEqual(found, [], label)
        self.assertEqual(nsp_guard.scan_json(obj), [], label)

    def test_manifest_scan(self):
        self.scan(self.manifest, 'manifest')

    def test_export_audit_scan(self):
        self.scan(self.audit, 'export audit')

    def test_payload_scan(self):
        self.scan(self.payload, 'payload', payload=True)

    def test_review_words_only_in_record_paths(self):
        hits = [s for key, s in strings_with_keys(self.manifest) if nsp_guard.NSP_PLAIN_WORDS.search(s)]
        self.assertTrue(all(s.startswith('research/') and s.endswith('.json') for s in hits), hits)


class Refusals(Base):
    def mutate(self, f):
        p = copy.deepcopy(self.payload)
        f(p)
        return p

    def test_exporter_refuses(self):
        cases = {
            'per-seed key': lambda p: p['protocols'][0]['eegsimpleconv'].__setitem__('seed_balanced_accuracy', {}),
            'owner-request key': lambda p: p.__setitem__('available_on_owner_request_not_recommended_now', {}),
            'seed id value': lambda p: p['protocols'][0]['signal_jepa']['comparison']['bootstrap'].__setitem__('seed', 20260919),
            'seed in text': lambda p: p['notes'][1].__setitem__('text', 'against this page’s EEGNet cell (seed 20260919)'),
            'reading word': lambda p: p.__setitem__('comparison_rule', 'Signal-JEPA is below EEGNet.'),
            'local path': lambda p: p.__setitem__('title', 'from /Users/someone/data'),
            'version label': lambda p: p.__setitem__('title', 'not the v9 contract'),
            'Han': lambda p: p.__setitem__('title', '模型'),
            'venue': lambda p: p.__setitem__('title', 'an ICLR paper'),
            'device': lambda p: p.__setitem__('title', 'run on Apple MPS'),
            'chance phrase': lambda p: p.__setitem__('title', 'close to chance'),
        }
        for name, f in cases.items():
            with self.subTest(name):
                with self.assertRaises(ValueError):
                    X.refusals(self.mutate(f))
        withheld = 56.33263888888889
        p = self.mutate(lambda p: p['protocols'][0]['eegsimpleconv']['percent'].__setitem__('seed_mean_balanced_accuracy', withheld))
        with self.assertRaises(ValueError):
            X.refusals(p, frozenset({withheld}))
        X.refusals(copy.deepcopy(self.payload))          # the served payload passes

    def test_note_above_is_exempt_only_in_its_sentence(self):
        X.refusals(self.mutate(lambda p: None))
        with self.assertRaises(ValueError):
            X.refusals(self.mutate(lambda p: p.__setitem__('title', 'the difference above zero')))

    def run_audit_on(self, payload):
        with tempfile.TemporaryDirectory() as tmp:
            data = X.serialize(payload)
            paths = (Path(tmp) / 'a.json', Path(tmp) / 'b.json')
            for path in paths:
                path.write_bytes(data)
            saved = AUD.SERVED
            AUD.SERVED = paths
            try:
                audit, _ = AUD.run()
            finally:
                AUD.SERVED = saved
            return audit

    def test_audit_passes_unchanged_payload(self):
        self.assertTrue(self.run_audit_on(copy.deepcopy(self.payload)).passed)

    def test_audit_fails_altered_payloads(self):
        cases = {
            'unsnapped tie': lambda p: p['protocols'][0]['signal_jepa']['comparison'].__setitem__('difference_pp', -3.749999999999998),
            'interval moved': lambda p: p['protocols'][0]['signal_jepa']['percent']['interval_95'].__setitem__(0, 63.43),
            'label changed': lambda p: p['protocols'][1]['signal_jepa']['comparison'].__setitem__('comparator_label', 'against EEGNet'),
            'per-seed key': lambda p: p['protocols'][1]['eegsimpleconv'].__setitem__('seed_balanced_accuracy', {}),
            'seed in text': lambda p: p['notes'][2].__setitem__('text', p['notes'][2]['text'] + ' Seeds 20260919-20260921.'),
            'mean anchor': lambda p: p['protocols'][1]['eegsimpleconv']['comparison'].__setitem__('comparator_percent', 67.51543209876544),
            'withheld interval': lambda p: p['protocols'][0]['eegsimpleconv']['comparison'].__setitem__('interval', None) or
                                           p['protocols'][0]['eegsimpleconv'].__setitem__('note', 56.33263888888889),
        }
        for name, f in cases.items():
            with self.subTest(name):
                self.assertFalse(self.run_audit_on(self.mutate(f)).passed)


class ChineseMap(Base):
    ZH = PROJECT / 'site/src/data/signal-jepa-eegsimpleconv-zh.ts'

    def test_zh_map_has_a_key_for_every_english_sentence(self):
        if not self.ZH.is_file():
            self.skipTest('signal-jepa-eegsimpleconv-zh.ts is written by the site package of a later wave')
        text = self.ZH.read_text()
        p = self.payload
        sentences = [*(n['text'] for n in p['notes']), p['comparison_rule'],
                     p['protocols'][0]['signal_jepa']['comparison']['comparator_label'], p['correction']['text_en'],
                     *p['directory_status']['notes'].values(), *p['not_published'], p['release_record']['rights']]
        missing = []
        for s in sentences:
            forms = {s, json.dumps(s, ensure_ascii=False)[1:-1], s.replace("'", "\\'")}
            if not any(f in text for f in forms):
                missing.append(s[:70])
        self.assertEqual(missing, [])


if __name__ == '__main__':
    unittest.main()
