"""Unit tests for random-init-controls-update.json (release random-init-controls-update-20261106).

The E3 interpretation record's export conditions, asserted on the served file: C1 an explicit reading per row in the
protocol phrases (fixed readout 10 above / 1 below / 4 including zero; train-selected 9 / 1 / 5; EEGMamba on mental
arithmetic under the train-selected readout reads "no difference shown"), pinned here row by row and never recomputed
from a rounded bound; C2 the role rule without the clause about encoders that already carry random-initialization
evidence; C5 the sample re-extraction receipt pinned and matched; C6 no conference wording, the five display names of
the published rows, SingLEM's downstream-excluded checkpoint in a methods line. Also G4 (pretrained cells equal the
served foundation-models-update.json leaves), D45 and D46, the rounding block and this payload's ties, the read-only
record copies, and scans of the payload, the release manifest and the export audit.

    cd pipeline/publication && python3 -m unittest test_random_init_controls_update -v
"""
from __future__ import annotations

import csv
import hashlib
import json
import re
import stat
import unittest
from pathlib import Path

import export_random_init_controls_update as ex
import nsp_guard
import site_rounding as sr
from ssvep_followups import blocks_cca

PROJECT = Path(__file__).resolve().parents[2]
ORDER = [(e, p) for p in ('mi-rest', 'arithmetic-rest', 'sleep-scalp')
         for e in ('reve-large', 'steegformer-base', 'steegformer-large', 'singlem', 'eegmamba')]
# C1: the thirty readings, in the fixed protocol and family order, as the interpretation record states them.
FIXED = ['overlap', 'overlap', 'above', 'above', 'above',
         'above', 'above', 'overlap', 'overlap', 'above',
         'above', 'above', 'above', 'below', 'above']
SELECTED = ['overlap', 'overlap', 'overlap', 'above', 'above',
            'above', 'above', 'above', 'overlap', 'overlap',
            'above', 'above', 'above', 'below', 'above']
PHRASE = {
    'above': 'the pretrained encoder scored higher than its random initializations under this frozen readout',
    'below': 'the random initializations scored higher than the pretrained encoder under this frozen readout',
    'overlap': 'no difference shown',
}
# This payload's ties (the plan's KNOWN_TIES table predates E3 and lists none for it): EEGMamba's motor-imagery
# pretrained scores sit on a half at one decimal, under both readouts.
EXPECTED_TIES = [
    {'value': 0.6725, 'fmt': 'pct1', 'prints': '67.3%', 'leaf': 'contrasts[4].pretrained'},
    {'value': 67.25, 'fmt': 'pct1raw', 'prints': '67.3%', 'leaf': 'contrasts[4].percent.pretrained'},
    {'value': 0.6475, 'fmt': 'pct1', 'prints': '64.8%', 'leaf': 'sensitivity[4].pretrained'},
    {'value': 64.75, 'fmt': 'pct1raw', 'prints': '64.8%', 'leaf': 'sensitivity[4].percent.pretrained'},
]
NAMES = ['REVE Large', 'ST-EEGFormer Base', 'ST-EEGFormer Large', 'SingLEM', 'EEGMamba']
G4 = [('singlem', 'mi-rest'), ('reve-large', 'arithmetic-rest'), ('steegformer-large', 'sleep-scalp')]
HOST = re.compile(r'\btrx\w*|TRX50|hy-TRX|\bGal4\b|BCI_Arena|\btwu\b', re.IGNORECASE)
VENUE = re.compile(r'\bICLR\b|openreview|\bsubmission|\banonymous|\bunder review\b', re.IGNORECASE)
REVIEW_WORD = re.compile(r'\breview(?:s|ed|er|ers)?\b', re.IGNORECASE | re.ASCII)


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def strings(obj):
    if isinstance(obj, dict):
        for k, v in obj.items():
            yield str(k)
            yield from strings(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from strings(v)
    elif isinstance(obj, str):
        yield obj


def keys(obj):
    if isinstance(obj, dict):
        for k, v in obj.items():
            yield k
            yield from keys(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from keys(v)


def numbers(obj, trail='$'):
    if isinstance(obj, dict):
        for k, v in obj.items():
            yield from numbers(v, f'{trail}.{k}')
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            yield from numbers(v, f'{trail}[{i}]')
    elif isinstance(obj, (int, float)) and not isinstance(obj, bool):
        yield trail, obj


class RandomInitControlsUpdate(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bytes = [p.read_bytes() for p in ex.OUTPUTS]
        cls.p = json.loads(cls.bytes[0])
        cls.manifest_bytes = ex.MANIFEST.read_bytes()
        cls.m = json.loads(cls.manifest_bytes)
        cls.audit_bytes = ex.EXPORT_AUDIT.read_bytes()
        cls.a = json.loads(cls.audit_bytes)
        fm = json.loads((PROJECT / 'site/public/data/foundation-models-update.json').read_bytes())
        cls.v9 = fm['results']['foundation-models-v9']
        cls.leaf = {(c['model'], c['protocol']): c for c in cls.v9['frozen_probe']}

    # ------------------------------------------------------------------ files and ids
    def test_outputs_identical_and_fresh(self):
        self.assertEqual(self.bytes[0], self.bytes[1])
        self.assertEqual(ex.export_bytes(write_copies=False), self.bytes[0], 'the served file is not a fresh export')

    def test_contract(self):
        p = self.p
        self.assertEqual(p['schema_version'], 'bci-report-random-init-controls-update-v1')
        self.assertEqual(p['release_id'], 'random-init-controls-update-20261106')
        self.assertEqual(p['generated_at'], '2026-11-06')
        for k in ('status', 'release_record', 'not_published', 'provenance', 'placement', 'rights', 'rounding'):
            self.assertIn(k, p)
        self.assertEqual(p['placement']['page'], '/topics/does-pretraining-help/')
        self.assertEqual(p['placement']['anchor'], 'random-init-further')
        self.assertIs(p['placement']['matrix'], False)
        self.assertEqual(p['provenance']['manifest_sha256'], sha(self.manifest_bytes))

    # ------------------------------------------------------------------ C1 readings
    def test_c1_readings_pinned(self):
        p = self.p
        self.assertEqual([(r['encoder'], r['protocol']) for r in p['contrasts']], ORDER)
        self.assertEqual([(r['encoder'], r['protocol']) for r in p['sensitivity']], ORDER)
        self.assertEqual([r['reading_case'] for r in p['contrasts']], FIXED)
        self.assertEqual([r['reading_case'] for r in p['sensitivity']], SELECTED)
        for r in p['contrasts'] + p['sensitivity']:
            self.assertEqual(r['reading'], PHRASE[r['reading_case']])
        count = lambda rows, c: sum(r['reading_case'] == c for r in rows)   # noqa: E731
        self.assertEqual([count(p['contrasts'], c) for c in ('above', 'below', 'overlap')], [10, 1, 4])
        self.assertEqual([count(p['sensitivity'], c) for c in ('above', 'below', 'overlap')], [9, 1, 5])
        self.assertEqual(p['readings']['tally'], {'fixed': {'above': 10, 'below': 1, 'overlap': 4},
                                                  'selected': {'above': 9, 'below': 1, 'overlap': 5}})
        self.assertEqual({c: p['design']['reading_rules'][c]['phrase'] for c in PHRASE}, PHRASE)

    def test_c1_eegmamba_arithmetic_selected(self):
        r = self.p['sensitivity'][ORDER.index(('eegmamba', 'arithmetic-rest'))]
        self.assertEqual(r['reading'], 'no difference shown')
        self.assertEqual(r['interval_95'][0], 0.0)
        self.assertEqual(r['percent']['interval_95'][0], 0.0)
        self.assertIn('exactly zero', r['note'])
        self.assertEqual(sr.site(r['interval_95'][0], 'sgn2'), '0.00')          # never "+0.00"
        fixed = self.p['contrasts'][ORDER.index(('eegmamba', 'arithmetic-rest'))]
        self.assertEqual(fixed['reading_case'], 'above')

    def test_c1_phrases_are_the_protocols(self):
        proto = json.loads((PROJECT / self.m['records'][0]['copy']).read_text())
        for c, phrase in PHRASE.items():
            self.assertIn(f'"{phrase.replace("initialization", "initialisation")}"', proto['reading_rules'][c])

    def test_readout_dependent_cells(self):
        self.assertEqual(self.p['readings']['readout_dependent'], [
            {'encoder': 'steegformer-large', 'protocol': 'mi-rest', 'fixed': 'above', 'selected': 'overlap'},
            {'encoder': 'steegformer-large', 'protocol': 'arithmetic-rest', 'fixed': 'overlap', 'selected': 'above'},
            {'encoder': 'eegmamba', 'protocol': 'arithmetic-rest', 'fixed': 'above', 'selected': 'overlap'}])

    # ------------------------------------------------------------------ C2 roles
    def test_c2_roles(self):
        roles = self.p['design']['roles']
        self.assertNotRegex(json.dumps(self.p), r'already carry random-init')
        self.assertIn('reporting priority only', roles['rule'])
        self.assertEqual((roles['primary'], roles['secondary']), (7, 8))
        self.assertEqual([r['role'] for r in self.p['contrasts']].count('primary'), 7)
        self.assertTrue(all(r['role'] == 'sensitivity' for r in self.p['sensitivity']))

    # ------------------------------------------------------------------ C5 and C6
    def test_c5_receipt(self):
        c5 = self.m['conditions']['C5']
        self.assertEqual((c5['state'], c5['result']), ('run', 'matched'))
        receipt = json.loads((PROJECT / self.m['evidence']['c5_receipt']['copy']).read_text())
        self.assertEqual(receipt['result'], 'matched')
        note = next(n for n in self.p['methods_note'] if n['id'] == 'export-sample')
        self.assertEqual((note['windows'], note['of_windows'], note['result']), (64, 1200, 'matched'))
        self.assertEqual(self.p['provenance']['c5_receipt_sha256'], self.m['evidence']['c5_receipt']['sha256'])

    def test_c6_names_and_checkpoint(self):
        enc = self.p['encoders']
        self.assertEqual([e['name'] for e in enc], NAMES)
        v9_names = {m['id']: m['name'] for m in self.v9['models']}
        self.assertTrue(all(v9_names[e['id']] == e['name'] for e in enc))
        line = next(n['text'] for n in self.p['methods_note'] if n['id'] == 'checkpoints')
        self.assertIn('SingLEM is its downstream-excluded checkpoint (singlem_downstream_excluded.pt)', line)
        text = json.dumps(self.p, ensure_ascii=False)
        self.assertNotRegex(text, re.compile(r'\bICLR\b|submission|anonymous', re.I))
        links = {s for s in strings(self.p) if 'openreview' in s.lower()}
        self.assertEqual(links, {'https://openreview.net/forum?id=5Xwm8e6vbh'})   # the published rows' citation

    # ------------------------------------------------------------------ G4 and the published cells
    def test_g4_pretrained_is_the_served_leaf(self):
        rows = {(r['encoder'], r['protocol']): r for r in self.p['contrasts']}
        for cell in G4:
            self.assertEqual(rows[cell]['pretrained'], self.leaf[cell]['balanced_accuracy'])   # ==, not approx
        for cell, r in rows.items():
            self.assertEqual(r['pretrained'], self.leaf[cell]['balanced_accuracy'])
        self.assertIs(self.p['pretrained_equals_published'], True)
        self.assertEqual(self.p['provenance']['comparator']['sha256'],
                         sha((PROJECT / 'site/public/data/foundation-models-update.json').read_bytes()))

    def test_pretrained_equals_csv_cells(self):
        files = {p['id']: p['file'] for p in self.v9['protocols']}
        for (enc, proto), r in {(r['encoder'], r['protocol']): r for r in self.p['contrasts']}.items():
            rows = csv.DictReader((PROJECT / 'site/public/data' / files[proto]).read_text().splitlines())
            cell = next(x for x in rows if x['model_id'] == enc)
            self.assertLess(abs(100 * r['pretrained'] - float(cell['primary_percent'])), 1e-9)

    # ------------------------------------------------------------------ D45, D46
    def test_d45_cohorts(self):
        people = {r['people'] for r in self.p['contrasts'] + self.p['sensitivity']}
        self.assertEqual(people, {10, 36, 20})
        self.assertEqual({p['id']: p['people'] for p in self.p['protocols']},
                         {'mi-rest': 10, 'arithmetic-rest': 36, 'sleep-scalp': 20})

    def test_d46_seed_means_only(self):
        bad = {k for k in keys(self.p) if re.search(r'seed_|_seed|^seeds$|^sd$|^std|^min|^max|range|(?:^|_)per_', k)}
        self.assertEqual(bad, set())
        seed_like = sorted({v for _, v in numbers(self.p) if isinstance(v, int) and 2 * 10 ** 7 <= v < 3 * 10 ** 7})
        self.assertEqual(seed_like, [20260920])          # the bootstrap seed only
        self.assertIs(self.p['design']['random_init']['only_mean_published'], True)
        self.assertNotRegex(json.dumps(self.p), r'2026091\d|2026092[1-9]')

    def test_not_published(self):
        text = ' '.join(self.p['not_published'])
        for phrase in ('Per-seed values, seed ranges and seed standard deviations', 'Per-person, per-fold and per-window',
                       'helped or harmed', 'train-selected readout chose', 'Timings'):
            self.assertIn(phrase, text)

    # ------------------------------------------------------------------ rounding (M1)
    def test_rounding_block_and_ties(self):
        r = self.p['rounding']
        self.assertEqual(r['rule'], sr.RULE)
        self.assertEqual(r['helper_sha256'], sr.helper_sha256())
        self.assertEqual(r['ties'], EXPECTED_TIES)
        for t in r['ties']:
            self.assertEqual(sr.site(t['value'], t['fmt']), t['prints'])
            self.assertEqual(sr.rule(t['value'], t['fmt']), t['prints'])
        # Whatever the plan's KNOWN_TIES table lists for this payload must be among its ties.
        listed = {(k.value, k.fmt, k.expected) for k in sr.known_ties(payload=ex.PAYLOAD_NAME)}
        self.assertLessEqual(listed, {(t['value'], t['fmt'], t['prints']) for t in r['ties']})

    def test_every_printed_leaf_prints_the_rule(self):
        f = self.p['print_formats']
        self.assertEqual((f['difference'], f['interval_95']), ('pp2', 'sgn2'))   # pp at two decimals
        self.assertEqual((f['percent']['difference'], f['percent']['interval_95']), ('ppr2', 'sgr2'))
        for r in self.p['contrasts'] + self.p['sensitivity']:
            for v, fmt in ((r['pretrained'], f['balanced_accuracy']), (r['random_mean'], f['balanced_accuracy']),
                           (r['difference'], f['difference']), (r['interval_95'][0], f['interval_95']),
                           (r['interval_95'][1], f['interval_95']),
                           (r['percent']['pretrained'], f['percent']['balanced_accuracy']),
                           (r['percent']['random_mean'], f['percent']['balanced_accuracy']),
                           (r['percent']['difference'], f['percent']['difference']),
                           (r['percent']['interval_95'][0], f['percent']['interval_95']),
                           (r['percent']['interval_95'][1], f['percent']['interval_95'])):
                self.assertEqual(sr.site(v, fmt), sr.rule(v, fmt), (v, fmt))

    # ------------------------------------------------------------------ strings
    def test_payload_strings(self):
        for s in strings(self.p):
            bare = re.sub(r'https?://\S+', ' ', s)
            self.assertIsNone(ex.LOCAL_ROOTS.search(s), s)
            self.assertIsNone(HOST.search(s), s)
            self.assertIsNone(blocks_cca.REFUSED_TEXT.search(bare), s)
            self.assertEqual(nsp_guard.refused(s, 'site'), set(), s)
            self.assertNotIn('workstation', s.lower())
            self.assertNotIn('v9', s.lower())
            self.assertIsNone(re.search(r'[㐀-鿿]', s), s)
            self.assertIsNone(ex.UPDATE_MARKER.search(s), s)
            self.assertIsNone(ex.RANKING.search(s), s)
            self.assertNotIn('the other eleven checkpoints', s)
            self.assertNotRegex(s, r'random at or above|\(interval (?:above|below) zero\)|1\.5227')
            self.assertNotRegex(s, r'\bZUNA\b|eeg-fm-masking')
        machine = [s for s in strings(self.p) if re.search(r'ubuntu|cuda', s, re.I)]
        self.assertTrue(machine and all('Local Ubuntu / CUDA' in s or 'CUDA kernel' in s for s in machine), machine)

    def test_the_one_thread_rule_match_is_a_measured_figure(self):
        """The raw JSON text matches the thread rule only at one measured leaf: ST-EEGFormer Large's motor-imagery
        random mean under the fixed readout is 0.55 (printed 55.0%). No string carries it."""
        text = re.sub(r'https?://[^\s"\'<>)]+', ' ', self.bytes[0].decode())
        self.assertEqual({m.group(0).lower() for m in blocks_cca.REFUSED_TEXT.finditer(text)}, {'0.55'})
        at = [t for t, v in numbers(self.p) if v == 0.55]
        self.assertEqual(at, ['$.contrasts[2].random_mean'])
        self.assertEqual(sr.site(0.55, 'pct1'), '55.0%')

    def test_manifest_and_audit_scrub(self):
        record_paths = {r['path'] for r in self.m['records']}
        for name, doc, raw in (('manifest', self.m, self.manifest_bytes), ('audit', self.a, self.audit_bytes)):
            text = raw.decode()
            self.assertIsNone(ex.LOCAL_ROOTS.search(text), name)
            self.assertIsNone(HOST.search(text), name)
            self.assertNotIn('workstation', text.lower(), name)
            self.assertNotRegex(text, re.compile(r'ubuntu|\bRTX\b|\bmac\b', re.I), name)
            for s in strings(doc):
                self.assertIsNone(VENUE.search(s), (name, s))
                if s not in record_paths:
                    self.assertIsNone(REVIEW_WORD.search(s), (name, s))
            self.assertIsNone(re.search(r'[㐀-鿿]', text), name)
        local = self.m['owner_decisions']['local_source']
        self.assertEqual(set(local), {'file', 'sha256_when_quoted', 'kept_local', 'informational'})
        self.assertIs(local['informational'], True)
        self.assertIs(local['kept_local'], True)

    # ------------------------------------------------------------------ records, owner decisions, audit
    def test_record_copies(self):
        for r in self.m['records'] + list(self.m['evidence'].values()):
            self.assertEqual(sha((PROJECT / r['path']).read_bytes()), r['sha256'], r['path'])
            if r['copy']:
                c = PROJECT / r['copy']
                self.assertTrue(r['copy'].startswith('research/publication_review_20261106/inputs/random-init-controls/'))
                self.assertFalse(c.stat().st_mode & (stat.S_IWUSR | stat.S_IWGRP | stat.S_IWOTH), r['copy'])
                self.assertEqual(sha(c.read_bytes()), r['sha256'], r['copy'])
        pins = {r['label']: r['sha256'][:8] for r in self.m['records']}
        self.assertEqual(pins, ex.PINS)

    def test_owner_decisions_quoted(self):
        od = self.m['owner_decisions']
        neutral = json.loads((PROJECT / od['file']).read_text())['decisions']
        self.assertEqual(sorted(od['quoted']), ['D37', 'D45', 'D46'])
        for k, v in od['quoted'].items():
            self.assertEqual(neutral[k], v)

    def test_released_files_unchanged(self):
        for path, h in self.m['released_files_unchanged'].items():
            self.assertEqual(sha((PROJECT / path).read_bytes()), h, path)
        self.assertEqual(self.m['released_files_unchanged']['site/public/data/foundation-models-update.json'],
                         ex.COMPARATOR_SHA256)

    def test_export_audit(self):
        self.assertIs(self.a['pass'], True)
        self.assertEqual(self.a['counts']['failed'], 0)
        self.assertTrue(all(c['result'] == 'pass' for c in self.a['checks']))
        self.assertEqual(self.a['payload']['sha256'], sha(self.bytes[0]), 'the export audit is stale')
        self.assertEqual(self.a['manifest_sha256'], sha(self.manifest_bytes))
        self.assertEqual(self.p['audits']['export']['file'], ex.EXPORT_AUDIT.name)

    def test_audit_is_independent(self):
        src = (Path(__file__).parent / 'audit_random_init_controls_export.py').read_text()
        self.assertIsNone(re.search(r'^\s*(?:from|import)\s+(?:export_random_init_controls_update|site_rounding)\b',
                                    src, re.M))


if __name__ == '__main__':
    unittest.main()
