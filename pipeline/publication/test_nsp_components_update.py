"""The NSP component release: what must follow from the pinned record copies, and what must stay out.

Venue, forum, paper-number, withheld-code host and handle tokens are never written here: they are read at run time from the
pinned handoff copy through the digests of nsp_guard, as the authors are read from the pinned arXiv copy.
"""
import copy
import hashlib
import json
import os
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import audit_nsp_components_export as au
import export_nsp_components_update as ex
import nsp_guard
import site_rounding
from ssvep_followups.blocks_cca import REFUSED_TEXT

MANIFEST = json.loads(ex.MANIFEST.read_bytes())
FILE = 'nsp-components-update.json'
CELLS = ['ResID0_Random', 'ResID1_Random', 'ResID0_Topology', 'ResID1_Topology']
# This payload's ties (plan M1, §12.1): every printed leaf within 1e-9 of a dyadic half, stored as the half.
NSP_TIES = [
    {'leaf': '$.a.cells[17].balanced_accuracy_pct', 'value': 67.375, 'fmt': 'pct2raw', 'prints': '67.38%',
     'unsnapped': 67.37499999999999},
    {'leaf': '$.a.contrasts[22].interval_95_pp[0]', 'value': -2.125, 'fmt': 'sgr2', 'prints': '−2.13',
     'unsnapped': -2.125000000000002},
    {'leaf': '$.a.contrasts[28].interval_95_pp[1]', 'value': 0.625, 'fmt': 'sgr2', 'prints': '+0.63',
     'unsnapped': 0.6249999999999936},
]
# Approved figures that equal a withheld value by coincidence (plan §1.4 lists the first two).
COINCIDENCES = {2.4999999999999996, 54.166666666666664, 0.4166666666666661}
LABELS = ['nsp.protocol', 'nsp.aggregateA', 'nsp.auditA', 'nsp.interpretationA', 'nsp.gateA', 'nsp.aggregateC',
          'nsp.auditC1', 'nsp.auditorCorrection', 'nsp.auditC', 'nsp.interpretationC', 'nsp.finalCheck',
          'nsp.supplementProtocol', 'nsp.supplementAggregate', 'nsp.supplementAudit', 'nsp.supplementCrosscheck',
          'nsp.supplementInterpretation', 'nsp.supplementFinal', 'nsp.replay', 'nsp.replayCheck', 'nsp.replayCodeCheck',
          'nsp.studyState', 'nsp.delivery', 'nsp.supplementDelivery', 'nsp.handoff', 'nsp.addendum',
          'nsp.codeInventory', 'nsp.codeReceipt', 'nsp.arxiv', 'nsp.prepMetadata', 'nsp.comparatorCode']
RESEARCH_RELEASE = ('The study’s records mark it complete, independently audited and checked for interpretation; they '
                    'do not themselves authorise publication. Publication on the site rests on the site owner’s '
                    'decision of 2026-11-05.')
AUDIT_SENTENCE = ('A corrected auditor, checked independently, then passed all 60 jobs in double precision with the '
                  'same tolerances; the producer and the aggregate are unchanged.')


def digest(data):
    return hashlib.sha256(data).hexdigest()


def build(manifest, inputs=ex.INPUTS):
    return ex.build(json.dumps(manifest).encode(), inputs)


def site(v, f):
    return site_rounding.site(v, f)


def strings_and_keys(value):
    for trail, s in ex.strings(value):
        yield trail, s


def leaf(payload, **match):
    found = [x for x in payload if all(x.get(k) == v for k, v in match.items())]
    assert len(found) == 1, match
    return found[0]


@unittest.skipUnless(ex.inputs_available(), 'the record copies are local-only; see inputs_available()')
class NspComponentsRelease(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.payload = ex.build(ex.MANIFEST.read_bytes())
        cls.docs = ex.load(MANIFEST)

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    # ------------------------------------------------------------------ forged inputs, re-pinned
    def inputs_copy(self):
        """A writable copy of every record copy, and a manifest copy pointing nowhere else."""
        root = Path(self.tmp.name) / 'inputs'
        root.mkdir(exist_ok=True)
        for ref in MANIFEST['records']['pins'].values():
            target = root / ref['copy']
            if not target.exists():
                shutil.copyfile(ex.INPUTS / ref['copy'], target)
                os.chmod(target, 0o644)
        return root, copy.deepcopy(MANIFEST)

    def put(self, root, manifest, label, obj, repin=True):
        ref = manifest['records']['pins'][label]
        data = obj.encode() if isinstance(obj, str) else json.dumps(obj).encode()
        (root / ref['copy']).write_bytes(data)
        if repin:
            ref['sha256'] = digest(data)

    def get(self, label):
        return copy.deepcopy(self.docs[label])

    def put_published(self, manifest, key, obj):
        """A forged released file in the temporary folder; the manifest's own word check is lifted for that path."""
        patcher = mock.patch.object(ex, 'manifest_check', lambda m: None)
        patcher.start()
        self.addCleanup(patcher.stop)
        ref = manifest['published'][key]
        path = Path(self.tmp.name) / 'published' / Path(ref['path']).name
        path.parent.mkdir(exist_ok=True)
        data = json.dumps(obj).encode()
        path.write_bytes(data)
        manifest['published'][key] = {'path': str(path), 'sha256': digest(data)}

    def refused(self, edit_payload):
        p = copy.deepcopy(self.payload)
        edit_payload(p)
        with self.assertRaises(ValueError):
            ex.boundary(p, self.docs)

    def served(self, edit):
        payload = json.loads(ex.OUTPUTS[0].read_bytes())
        edit(payload)
        data = (json.dumps(payload, indent=2, ensure_ascii=False) + '\n').encode()
        paths = []
        for i in range(2):
            p = Path(self.tmp.name) / f'served-{i}.json'
            p.write_bytes(data)
            paths.append(p)
        return mock.patch.object(au, 'SERVED', tuple(paths))

    def venue_tokens(self):
        """The NSP-scope tokens the handoff copy spells, read through the digests (never written here)."""
        toks = {t for t in nsp_guard.tokens(self.docs['nsp.handoff'])
                if nsp_guard.digest(t) in nsp_guard.NSP_SCOPE and '.' not in t}
        self.assertGreaterEqual(len(toks), 3)
        return sorted(toks)

    # ------------------------------------------------------------------ the build itself
    def test_the_served_file_is_the_audited_build(self):
        data = ex.serialized_export()
        for out in ex.OUTPUTS:
            self.assertEqual(out.read_bytes(), data)
        audit = json.loads(ex.EXPORT_AUDIT.read_text())
        self.assertEqual(audit['status'], 'pass')
        self.assertEqual(audit['export_sha256'], digest(data))
        self.assertEqual(audit['manifest_sha256'], digest(ex.MANIFEST.read_bytes()))
        self.assertEqual(audit, au.audit(), 'the recorded audit is the one the auditor writes for these bytes')
        self.assertEqual(audit['ties'], 3)
        self.assertEqual(audit['coincidences_with_approved_figures'], 3)
        self.assertGreaterEqual(audit['figures_checked'], 400)
        self.assertGreaterEqual(audit['withheld_values_checked_absent'], 1000)

    def test_the_build_is_deterministic(self):
        self.assertEqual(ex.serialized_export(), ex.serialized_export())

    def test_the_shape_and_key_order(self):
        p = self.payload
        self.assertEqual(list(p), au.TOP_KEYS)
        self.assertEqual((p['schema_version'], p['release_id'], p['generated_at'], p['status'], p['publication']),
                         ('bci-report-nsp-components-update-v1', 'nsp-components-update-20261106', '2026-11-06',
                          'aggregate_preview', 'released'))
        self.assertEqual(list(p['c']), ['model', 'cohort', 'topology_rule', 'cells', 'contrasts', 'practical_margin_pp',
                                        'interval', 'probes', 'content_dependence', 'audit', 'limitations'])
        self.assertEqual(list(p['supplement']), ['posthoc', 'budgets_pct', 'comparisons_after_main_results',
                                                 'random_init', 'curves', 'trained_minus_random_init', 'mechanism',
                                                 'budget_rule', 'replay', 'audit', 'limitations'])
        self.assertEqual(list(p['a']), ['encoders', 'comparator', 'cohorts', 'draws_per_window', 'chance_pct', 'heads',
                                        'cells', 'contrasts', 'clean_equals_published', 'clean_differs_from_published',
                                        'audit', 'limitations'])
        self.assertEqual((len(p['c']['cells']), len(p['c']['contrasts']), len(p['supplement']['curves']),
                          len(p['supplement']['trained_minus_random_init']), len(p['supplement']['mechanism']),
                          len(p['a']['cells']), len(p['a']['contrasts'])), (4, 3, 15, 12, 6, 30, 36))
        pl = p['placement']
        self.assertEqual((pl['page'], pl['anchor'], pl['after_anchor']),
                         ('/topics/pilot-studies/', 'nsp-components', 'eegmat-ten-second'))
        self.assertEqual([b['id'] for b in pl['blocks']], ['c', 'supplement', 'a'])
        self.assertEqual((pl['pointers_carry_figures'], pl['counted_in_pilots'], pl['leaderboard'],
                          pl['core_matrix_row'], pl['new_dataset_count'], pl['new_model_count']),
                         (False, False, False, False, 0, 0))
        pv = p['provenance']
        self.assertEqual(list(pv), ['manifest_sha256', 'source_sha256', 'audit_sha256', 'interpretation_sha256',
                                    'protocol_sha256', 'checkpoints_as_run', 'released_files_unchanged'])
        self.assertEqual(pv['manifest_sha256'], digest(ex.MANIFEST.read_bytes()))
        self.assertEqual(pv['source_sha256']['c'], 'e6f2bdc5e739686eaf172361dc71e295b25b596d46efc321c1510c66471886ea')
        self.assertEqual(pv['audit_sha256']['c_first'],
                         '711b35eed417c2f231f8f93d0bb294dcce18d631b6b0d6d1beb5a0648dd8aebc')
        self.assertFalse(re.search(r'[㐀-鿿]', ex.OUTPUTS[0].read_text()), 'no Han characters')

    # ------------------------------------------------------------------ the plan's figures (§1.4)
    def test_block_1_figures(self):
        c = self.payload['c']
        self.assertEqual([site(x['balanced_accuracy_pct'], 'pct2raw') for x in c['cells']],
                         ['58.72%', '58.44%', '59.12%', '58.78%'])
        self.assertEqual([x['balanced_accuracy_pct'] for x in c['cells']],
                         [58.719135802469125, 58.44135802469135, 59.12037037037037, 58.78086419753087])
        got = [(site(x['difference_pp'], 'ppr2'), site(x['interval_95_pp'][0], 'sgr2'),
                site(x['interval_95_pp'][1], 'sgr2')) for x in c['contrasts']]
        self.assertEqual(got, [('+0.34 pp', '−0.17', '+0.86'), ('−0.34 pp', '−1.23', '+0.60'),
                               ('−0.06 pp', '−0.71', '+0.69')])
        self.assertEqual(c['contrasts'][0]['difference_pp'], 0.339506172839508)
        self.assertEqual(c['contrasts'][0]['interval_95_pp'], [-0.16975308641974923, 0.8641975308641985])
        self.assertTrue(all(x['interval_includes_zero'] and not x['reaches_practical_margin'] for x in c['contrasts']))
        self.assertEqual(c['practical_margin_pp'], 2)
        pr = c['probes']
        cols = {k: [site(x[k], 'pct1raw') for x in pr['cells']] for k in pr['cells'][0] if k != 'id'}
        self.assertEqual(cols, {'target_channel_pct': ['76.7%', '8.4%', '77.1%', '8.4%'],
                                'context_channel_pct': ['65.9%', '62.4%', '66.7%', '62.5%'],
                                'target_time_pct': ['10.6%', '10.3%', '10.5%', '10.3%'],
                                'context_time_pct': ['10.4%', '10.2%', '10.4%', '10.2%']})
        self.assertEqual((site(pr['chance_pct']['channel'], 'pct2raw'), site(pr['chance_pct']['time'], 'pct1raw')),
                         ('5.26%', '10.0%'))
        cd = c['content_dependence']['cells']
        self.assertEqual([site(x['native_minus_zero_signal'], 'num3') for x in cd], ['0.355', '0.572', '0.306', '0.502'])
        self.assertEqual([site(x['native_minus_different_subject'], 'num3') for x in cd],
                         ['0.385', '0.586', '0.317', '0.514'])
        self.assertEqual(c['model'], {'layers': 4, 'width': 128, 'parameters': 1378105, 'steps_per_job': 500,
                                      'cells': 4, 'folds': 5, 'seeds': 3, 'jobs': 60,
                                      'readout': {'head': 'ridge', 'alpha': 100, 'read_at': 'final step'}})
        self.assertEqual(c['cohort'], {'dataset': 'EEGMAT', 'people': 36, 'windows': 2160, 'window_seconds': 2,
                                       'channels': 19, 'native_hz': 500, 'sampling_hz': 200})
        self.assertEqual(c['audit']['corrected_audit'],
                         {'status': 'passed', 'jobs': 60, 'task_heads': 60, 'diagnostic_heads': 300,
                          'predictions_replayed': 25920, 'training_steps': 30000, 'encoder_recomputed': False,
                          'optimizer_recomputed': False, 'tolerance_relaxed': False, 'producer_unchanged': True,
                          'aggregate_unchanged': True})
        self.assertEqual(c['audit']['first_audit']['status'], 'incomplete')
        self.assertIs(c['audit']['first_audit']['kept'], True)

    def test_block_2_figures(self):
        s = self.payload['supplement']
        curves = {}
        for x in s['curves']:
            curves.setdefault(x['model'], []).append(site(x['balanced_accuracy_pct'], 'pct2raw'))
        self.assertEqual(curves, {'ResID0_Random': ['55.25%', '56.20%', '58.72%'],
                                  'ResID1_Random': ['55.11%', '55.62%', '58.44%'],
                                  'ResID0_Topology': ['55.20%', '56.22%', '59.12%'],
                                  'ResID1_Topology': ['55.37%', '55.59%', '58.78%'],
                                  'RandomInit': ['53.78%', '55.17%', '56.62%']})
        t = s['trained_minus_random_init']
        self.assertTrue(all(x['difference_pp'] > 0 for x in t))
        by = {b: [x for x in t if x['budget_pct'] == b] for b in (10, 25, 100)}
        self.assertTrue(all(not x['interval_includes_zero'] for x in by[10]))
        self.assertTrue(all(x['interval_includes_zero'] for x in by[25]))
        self.assertEqual([x['model'] for x in by[100] if x['interval_includes_zero']], ['ResID1_Random'])
        full = sorted(site(x['difference_pp'], 'ppr2') for x in by[100])
        self.assertEqual((full[0], full[-1]), ('+1.82 pp', '+2.50 pp'))
        r1 = leaf(by[100], model='ResID1_Random')
        self.assertEqual((site(r1['interval_95_pp'][0], 'sgr2'), site(r1['interval_95_pp'][1], 'sgr2')),
                         ('−0.08', '+3.67'))
        self.assertTrue(all(x['interval_includes_zero'] for x in s['mechanism']))
        self.assertEqual(s['replay'], {'checkpoints': 4, 'of_checkpoints': 60, 'comparisons': 40,
                                       'maximum_scaled_error': 0, 'optimizer_replayed': False,
                                       'task_labels_read': False})
        self.assertEqual(s['audit'], {'status': 'passed', 'new_heads': 165, 'reused_heads': 60,
                                      'predictions_replayed': 97200})
        self.assertEqual((s['budgets_pct'], s['comparisons_after_main_results'], s['posthoc']), ([10, 25, 100], 18, True))

    def test_block_3_figures(self):
        a = self.payload['a']
        table = {}
        for x in a['cells']:
            table.setdefault((x['task'], x['model']), []).append(site(x['balanced_accuracy_pct'], 'pct2raw')[:-1])
        self.assertEqual(table, {
            ('eegmat', 'mae'): ['63.56', '54.31', '64.31', '55.03', '63.99'],
            ('eegmat', 'jepa'): ['61.53', '54.17', '63.96', '52.72', '64.19'],
            ('eegmat', 'bandpower'): ['64.95', '53.39', '64.21', '52.88', '65.05'],
            ('mi', 'mae'): ['68.08', '56.55', '67.38', '57.54', '65.93'],
            ('mi', 'jepa'): ['63.17', '53.35', '61.00', '53.95', '59.35'],
            ('mi', 'bandpower'): ['57.33', '52.67', '55.68', '51.89', '55.29']})
        prim = [x for x in a['contrasts'] if x['role'] == 'primary']
        self.assertEqual([(x['model'], site(x['difference_pp'], 'ppr2'), site(x['interval_95_pp'][0], 'sgr2'),
                           site(x['interval_95_pp'][1], 'sgr2')) for x in prim],
                         [('mae', '−0.72 pp', '−1.71', '+0.30'), ('jepa', '+1.45 pp', '+0.17', '+2.71')])
        # The comparator's clean cells stay raw: the site compares them with the log band-power export to 1e-9.
        bp = [x['balanced_accuracy_pct'] for x in a['cells'] if x['model'] == 'bandpower' and x['condition'] == 'clean']
        self.assertEqual(bp, [64.9537037037037, 57.33333333333333])
        self.assertEqual([(c['task'], c['people'], c['windows'], c['channels'], c['zeroed']) for c in a['cohorts']],
                         [('eegmat', 36, 2160, 19, 6), ('mi', 10, 1200, 15, 5)])
        self.assertEqual((a['draws_per_window'], a['chance_pct']), (8, 50))
        self.assertEqual(a['audit'], {'status': 'passed', 'heads': 90, 'predictions_replayed': 332640,
                                      'encoder_recomputed': False})
        self.assertEqual(a['comparator']['label'], 'log band-power ridge (5 bands, visible channels)')
        self.assertEqual(a['comparator']['definition'], ex.COMPARATOR_DEFINITION)
        self.assertEqual(self.payload['paper']['setting_as_stated'],
                         {'parameters': 42830000, 'pretraining_corpus': 'TUEG', 'downstream_datasets': 30})
        self.assertEqual(site(42830000, 'm2'), '42.83M')

    def test_c_cells_are_the_supplements_full_label_curves(self):
        curves = self.payload['supplement']['curves']
        for cell in self.payload['c']['cells']:
            full = leaf(curves, model=cell['id'], budget_pct=100)['balanced_accuracy_pct']
            self.assertLessEqual(abs(full - cell['balanced_accuracy_pct']), 1e-10)

    def test_a_clean_cells_against_the_released_frozen_probe_cells(self):
        """MAE's two cells and JEPA's motor-imagery cell equal the released ones; JEPA's EEGMAT cell differs (the plan
        expected four equal cells; the records give three)."""
        fm = self.docs['published']['foundationModels']['results']['foundation-models-v9']['frozen_probe']
        a = self.payload['a']
        for e in a['clean_equals_published']:
            pub = leaf(fm, model=e['checkpoint'], protocol=e['protocol'])['balanced_accuracy']
            mid = e['checkpoint'].split('/')[1].split('-')[0]
            task = 'eegmat' if e['protocol'] == 'arithmetic-rest' else 'mi'
            here = leaf(a['cells'], task=task, model=mid, condition='clean')['balanced_accuracy_pct']
            self.assertLessEqual(abs(here / 100 - pub), 1e-9)
        self.assertEqual(len(a['clean_equals_published']), 3)
        self.assertEqual(a['clean_differs_from_published'], [{'checkpoint': 'eeg-fm-masking/jepa-r9cm-L2',
                                                              'protocol': 'arithmetic-rest',
                                                              'file': 'foundation-models-update.json'}])
        here = leaf(a['cells'], task='eegmat', model='jepa', condition='clean')['balanced_accuracy_pct']
        pub = leaf(fm, model='eeg-fm-masking/jepa-r9cm-L2', protocol='arithmetic-rest')['balanced_accuracy']
        self.assertTrue(0 < abs(here - 100 * pub) < 0.05)
        text = leaf(a['limitations'], id='not-nsp-weights')['text']
        self.assertIn('JEPA’s EEGMAT score differs from its published cell', text)

    def test_drops_and_probes_recompute(self):
        aC, C = self.docs['nsp.auditC'], self.docs['nsp.aggregateC']
        for i, cid in enumerate(CELLS):
            jobs = [d for d in C['diagnostic_aggregates'] if d['condition'] == cid]
            mean = sum(j['position_probes']['targets_channel']['accuracy'] for j in jobs) * 100 / len(jobs)
            self.assertAlmostEqual(mean, self.payload['c']['probes']['cells'][i]['target_channel_pct'], places=9)
            rows = [d for d in aC['equal_person_context_diagnostics'] if d['condition'] == cid]
            num = den = 0.0
            for r in rows:
                t = {x['condition']: x for x in r['context_interventions'] if x['split'] == 'test'}
                n = t['native_guard']['people']
                num += n * (t['native_guard']['equal_person_cosine'] - t['zero_signal']['equal_person_cosine'])
                den += n
            self.assertAlmostEqual(num / den, self.payload['c']['content_dependence']['cells'][i]
                                   ['native_minus_zero_signal'], places=6)

    # ------------------------------------------------------------------ rounding (M1)
    def test_the_rounding_block_and_this_payloads_ties(self):
        rd = self.payload['rounding']
        self.assertEqual(rd['rule'], site_rounding.RULE)
        self.assertEqual(rd['helper_sha256'], site_rounding.helper_sha256())
        self.assertEqual(rd['ties'], NSP_TIES)
        for t in rd['ties']:
            self.assertEqual(site_rounding.site(t['value'], t['fmt']), t['prints'])
            self.assertEqual(site_rounding.rule(t['value'], t['fmt']), t['prints'])
        for t in site_rounding.known_ties(payload=FILE):
            self.assertIn((t.value, t.fmt, t.expected), [(x['value'], x['fmt'], x['prints']) for x in NSP_TIES])
        for trail, v in ex.walk(self.payload):
            if ex.number(v) and not trail.startswith('$.rounding'):
                f = ex.leaf_format(trail, v)
                self.assertEqual(site_rounding.site(v, f), site_rounding.rule(v, f), trail)

    # ------------------------------------------------------------------ the strings the brief fixes (M7, M31, M43)
    def test_fixed_strings(self):
        p = self.payload
        r = p['rights']
        self.assertEqual(r['summary'].count('The local model follows the paper’s MIT-licensed reference code.'), 1)
        self.assertEqual(r['terms']['code'], 'MIT (reference code, not linked)')
        self.assertEqual(r['terms']['record'], 'https://arxiv.org/abs/2609.31167v1')
        self.assertFalse(re.search(r'https?://', r['summary']))
        self.assertEqual(p['release_record']['research_release'], RESEARCH_RELEASE)
        self.assertTrue(p['c']['audit']['text'].endswith(AUDIT_SENTENCE))
        self.assertNotIn('research_release_status', p['release_record'])
        self.assertIn('interpretation_sha256', p['provenance'])
        self.assertNotIn('review_sha256', p['provenance'])
        phrase = 'a panel of its own on the pilot studies page, after the counted pilots'
        self.assertIn(phrase, p['release_record']['decision'])
        self.assertIn(phrase, p['placement']['text'].lower())
        for _, s in strings_and_keys(p):
            self.assertNotRegex(s, re.compile('outside the pilot count|every leaderboard', re.I))
            if '2609.31167' in s and s not in ('2609.31167', 'https://arxiv.org/abs/2609.31167v1'):
                self.assertEqual(s.count('2609.31167'), s.count('arXiv:2609.31167v1'), s)
        self.assertEqual(p['paper']['reference_code'], {'licence': 'MIT', 'linked': False})
        self.assertEqual(p['not_published'][3],
                         'Checkpoints and weights: none is distributed; each SHA-256 identifies the file used and grants '
                         'nothing.')
        self.assertEqual([x['id'] for x in p['not_run']], ['stage-b', 'controls'])
        self.assertTrue(p['not_run'][0]['text'].startswith('The paper’s own encoder'))
        self.assertEqual(p['rights']['datasets']['eegmat']['license'], 'Open Data Commons Attribution License 1.0')
        self.assertEqual(p['rights']['datasets']['ds003810']['license'], 'CC0-1.0')
        jepa = p['provenance']['checkpoints_as_run']['eeg-fm-masking/jepa-r9cm-L2']
        self.assertEqual(jepa['revision'], '88877d4cf2304cd3419181a7b1b416ce1f5d508f')
        fm = [m for m in self.docs['published']['foundationModels']['results']['foundation-models-v9']['models']
              if m['id'] == 'eeg-fm-masking/jepa-r9cm-L2'][0]
        self.assertEqual((fm['revision'], fm['checkpoint_sha256']), (None, None))

    def test_manifest_and_audit_words(self):
        audit = json.loads(ex.EXPORT_AUDIT.read_text())
        for name, doc in (('manifest', MANIFEST), ('payload', self.payload), ('audit', audit)):
            for trail, s in strings_and_keys(doc):
                self.assertFalse(nsp_guard.refused(s, 'nsp'), f'{name} {trail}')
                self.assertFalse(nsp_guard.NSP_PLAIN_WORDS.search(s), f'{name} {trail}')
                self.assertFalse(nsp_guard.CHECKPOINT_CLAIM.search(s), f'{name} {trail}')
                self.assertFalse(REFUSED_TEXT.search(s), f'{name} {trail}')
                self.assertFalse(re.search(r'/(?:Users|home|mnt|Volumes|private|root)/|\bworkstation\b', s),
                                 f'{name} {trail}')
        self.assertIn('checked_at', MANIFEST)
        self.assertIn('checked_by', MANIFEST)
        self.assertIn('decisionsOfThisRelease', MANIFEST['approval'])
        for k in ('reviewed_at', 'reviewer'):
            self.assertNotIn(k, MANIFEST)
        self.assertNotIn('decisionsOfThisReview', MANIFEST['approval'])
        self.assertEqual(list(MANIFEST['records']['pins']), LABELS)
        for label in ('nsp.interpretationA', 'nsp.auditorCorrection', 'nsp.interpretationC', 'nsp.finalCheck',
                      'nsp.supplementInterpretation', 'nsp.supplementFinal', 'nsp.replayCheck', 'nsp.replayCodeCheck'):
            self.assertIn(label, MANIFEST['records']['pins'])
        self.assertEqual(MANIFEST['researchStatus'],
                         [{'label': l, 'sha256': MANIFEST['records']['pins'][l]['sha256'], 'decision_ok': True}
                          for l in ('nsp.interpretationA', 'nsp.interpretationC', 'nsp.supplementInterpretation')])
        self.assertNotRegex(json.dumps(MANIFEST), r'PASS_|nsp_mechanism|\\u[34-9]')
        self.assertTrue(any('the NSP plain-word list' in c for c in audit['checks']))
        od = MANIFEST['approval']['ownerDecisions']
        self.assertEqual(list(od['quoted']), ['D36', 'D41', 'D45', 'D46', 'D63'])
        self.assertEqual(od['path'], 'research/publication_review_20261106/owner-decisions.json')
        self.assertEqual(od['local'], {'file': 'research/site_round_20261105/owner-decisions.json',
                                       'sha256_when_quoted': od['local']['sha256_when_quoted'],
                                       'kept_local': True, 'informational': True})
        self.assertEqual(MANIFEST['approval']['basis'], od['quoted']['D36'])
        self.assertEqual(MANIFEST['publication'], 'released')

    def test_records_are_read_only_copies_under_neutral_names(self):
        for ref in MANIFEST['records']['pins'].values():
            path = ex.INPUTS / ref['copy']
            self.assertFalse(os.stat(path).st_mode & 0o222, ref['copy'])
            self.assertEqual(digest(path.read_bytes()), ref['sha256'])
            self.assertFalse(nsp_guard.NSP_PLAIN_WORDS.search(ref['copy']))
        ex.stage_records(MANIFEST)          # idempotent: nothing to copy, every pin holds
        if shutil.which('git'):
            out = subprocess.run(['git', 'check-ignore', '-q', str(ex.LABEL_MAP)], cwd=ex.PROJECT)
            self.assertEqual(out.returncode, 0, 'the label map is ignored by git with its folder')

    # ------------------------------------------------------------------ held mode
    def test_held_mode_writes_a_stub_and_removes_the_public_copy(self):
        m = copy.deepcopy(MANIFEST)
        m['publication'] = 'held'
        mpath = Path(self.tmp.name) / 'manifest.json'
        mpath.write_text(json.dumps(m))
        src, public = Path(self.tmp.name) / 'src' / FILE, Path(self.tmp.name) / 'public' / FILE
        public.parent.mkdir()
        public.write_text('{}')
        result = ex.export(manifest_path=mpath, outputs=(src, public))
        self.assertEqual(result['publication'], 'held')
        stub = json.loads(src.read_text())
        self.assertEqual(stub, {'schema_version': 'bci-report-nsp-components-update-v1',
                                'release_id': 'nsp-components-update-20261106', 'generated_at': '2026-11-06',
                                'publication': 'held'})
        self.assertFalse(public.exists())
        self.assertNotIn('hold', json.dumps(stub).replace('held', ''))
        self.assertEqual(m['holds'], [])

    # ------------------------------------------------------------------ refused inputs
    def test_a_changed_input_byte_is_refused(self):
        root, m = self.inputs_copy()
        doc = self.get('nsp.aggregateC')
        doc['all_cell_summaries'][0]['equal_person_bac_pct'] += 1e-6
        self.put(root, m, 'nsp.aggregateC', doc, repin=False)
        with self.assertRaises(ValueError):
            build(m, root)

    def test_a_changed_owner_text_is_refused(self):
        m = copy.deepcopy(MANIFEST)
        m['approval']['ownerDecisions']['quoted']['D36'] += ' Edited.'
        with self.assertRaises(ValueError):
            build(m)

    def test_a_resolved_jepa_revision_in_the_released_file_is_refused(self):
        m = copy.deepcopy(MANIFEST)
        fm = copy.deepcopy(self.docs['published']['foundationModels'])
        for x in fm['results']['foundation-models-v9']['models']:
            if x['id'] == 'eeg-fm-masking/jepa-r9cm-L2':
                x['revision'] = 'PierreGtch/eeg-fm-masking_jepa_r9cm_L2 @ 88877d4c'
                x['checkpoint_sha256'] = 'e9fb1589ddc701017b7bb84035142552b9ee7d512f1dc3267fe24bc1978313b4'
        self.put_published(m, 'foundationModels', fm)
        with self.assertRaisesRegex(ValueError, 'JEPA revision is resolved'):
            build(m)

    def test_a_jepa_pin_that_no_longer_matches_is_refused(self):
        root, m = self.inputs_copy()
        pm = self.get('nsp.prepMetadata')
        pm['masking_contract']['checkpoints']['jepa-r9cm-L2']['weights_sha256'] = 'e9fb'
        self.put(root, m, 'nsp.prepMetadata', pm, repin=False)
        with self.assertRaises(ValueError):
            build(m, root)
        self.put(root, m, 'nsp.prepMetadata', pm, repin=True)
        with self.assertRaisesRegex(ValueError, 'not a revision and SHA-256'):
            build(m, root)

    def test_the_first_c_audit_must_stay_incomplete(self):
        root, m = self.inputs_copy()
        doc = self.get('nsp.auditC1')
        doc['status'] = 'PASS'
        self.put(root, m, 'nsp.auditC1', doc)
        with self.assertRaises(ValueError):
            build(m, root)

    def test_a_record_claiming_publication_authority_is_refused(self):
        root, m = self.inputs_copy()
        doc = self.get('nsp.gateA')
        doc['publication']['website_edit'] = True
        self.put(root, m, 'nsp.gateA', doc)
        with self.assertRaises(ValueError):
            build(m, root)

    def test_a_forbidden_token_in_an_input_is_refused(self):
        root, m = self.inputs_copy()
        html = self.docs['nsp.arxiv']
        venue = self.venue_tokens()[0]
        edited = re.sub(r'<title>', f'<title>{venue} ', html, count=1)
        self.put(root, m, 'nsp.arxiv', edited)
        with self.assertRaisesRegex(ValueError, 'nsp_guard'):
            build(m, root)

    def test_a_private_path_in_a_released_record_is_refused(self):
        m = copy.deepcopy(MANIFEST)
        lm = copy.deepcopy(self.docs['published']['neurolmEegmat'])
        lm['rights']['dataset']['attribution'] += ' Copied from /' + 'home/someone/data.'
        self.put_published(m, 'neurolmEegmat', lm)
        with self.assertRaises(ValueError):
            build(m)

    # ------------------------------------------------------------------ refused keys and strings (the boundary)
    def test_every_refused_key_is_refused(self):
        for key in ('fold', 'seed', 'fold_mean_difference_pp', 'all_seed_fold_cell_summaries', 'min_pct', 'max_job',
                    'positive_jobs', 'seed_fold_direction_summary', 'tokens', 'cosine_sum', 'mse',
                    'target_only_reference', 'local_signal_predictor', 'seal_sha256', 'path', 'host', 'remote_root',
                    'owner_thread_id', 'resource_gate', 'wall_seconds', 'cpu_seconds', 'rss_bytes', 'started_unix',
                    'research_release_status', 'review_sha256', 'mean_cosine', 'predictions'):
            self.refused(lambda p, k=key: p['c'].__setitem__(k, 1))

    def test_every_refused_string_is_refused(self):
        def say(text):
            return lambda p: p['c']['limitations'][0].__setitem__('text', text)
        venue = self.venue_tokens()
        cases = [f'The paper was found through {t}.' for t in venue]
        digits = [t for t in venue if t.isdigit()]
        cases += [f'Paper {t[0]},{t[1:]} is cited.' for t in digits]
        people = sorted(ex.people_names(self.docs['nsp.arxiv']))
        cases += [f'Written by {people[0]} and colleagues.', f'Written by {people[-1]}.']
        private = sorted(ex.private_names(self.docs))
        cases += [f'Run on {private[0]} overnight.']
        cases += ['The primary contrast was 9 positive, 5 negative across seeds and folds.',
                  'The DDP training wrapper was patched.', 'Recorded as 9/5/1 by direction.',
                  'See the Medium article.', 'The paper was submitted and is under review.', 'The paper was reviewed by peers.',
                  'Review of the paper.', 'A thread reported 55% here.', 'A thread reported 0.55 here.',
                  'This is the v9 table.', 'Added in November.', 'Updated since 2026.', 'No released checkpoint.',
                  'The model was never released.', 'This replicates NSP.', 'NSP is significantly better.',
                  'The panel sits outside the pilot count.', 'Rules of D41 apply.', 'Stored at /' + 'Users/x/y.',
                  '中文', 'ResID removes subject identity']
        for text in cases:
            with self.subTest(text=text[:24]):
                self.refused(say(text))
        self.refused(lambda p: p['c']['cells'][0].__setitem__('balanced_accuracy_pct', 0.55))
        self.refused(lambda p: p['c']['cells'][0].__setitem__('people', 4))
        self.refused(lambda p: p['rights']['terms'].__setitem__('code', 'MIT'))
        self.refused(lambda p: p['rights'].__setitem__('summary', p['rights']['summary'].replace(
            'reference code.', 'reference code (https://github.com/example/nsp).')))
        self.refused(lambda p: p['paper'].__setitem__('url', 'https://arxiv.org/abs/2609.31167'))

    def test_withheld_values_are_absent(self):
        secret, seeds = ex.withheld_values(self.docs)
        published = set(ex.numbers(self.payload))
        self.assertEqual(secret & published, COINCIDENCES)
        self.assertFalse(seeds & published)
        self.assertEqual(ex.coincidences(self.docs), COINCIDENCES)
        seedfold = self.docs['nsp.aggregateC']['all_seed_fold_contrasts'][0]['primary_pp']
        self.refused(lambda p: p['c']['contrasts'][0].__setitem__('difference_pp', seedfold))
        cosine = self.docs['nsp.interpretationC']['mechanism_summary_by_cell'][0][
            'test_context_equal_person_weighted_cosine']['native_guard']
        self.refused(lambda p: p['c']['content_dependence']['cells'][0].__setitem__('native_minus_zero_signal', cosine))

    # ------------------------------------------------------------------ the audit catches
    def test_the_audit_catches_a_changed_figure(self):
        with self.served(lambda p: p['c']['cells'][0].__setitem__('balanced_accuracy_pct', 58.72)):
            with self.assertRaises(au.AuditFailure):
                au.audit()

    def test_the_audit_catches_a_missing_or_extra_leaf(self):
        with self.served(lambda p: p['supplement']['curves'].pop()):
            with self.assertRaises(au.AuditFailure):
                au.audit()
        with self.served(lambda p: p['a']['audit'].__setitem__('jobs', 6)):
            with self.assertRaises(au.AuditFailure):
                au.audit()

    def test_the_audit_catches_a_flipped_flag(self):
        with self.served(lambda p: p['c']['contrasts'][0].__setitem__('interval_includes_zero', False)):
            with self.assertRaises(au.AuditFailure):
                au.audit()
        with self.served(lambda p: p['paper']['reference_code'].__setitem__('linked', True)):
            with self.assertRaises(au.AuditFailure):
                au.audit()

    def test_the_audit_catches_a_changed_label_or_licence(self):
        with self.served(lambda p: p['c']['contrasts'][0].__setitem__('label', 'Topology minus random')):
            with self.assertRaises(au.AuditFailure):
                au.audit()
        with self.served(lambda p: p['rights']['terms'].__setitem__('paper', 'CC BY 4.0')):
            with self.assertRaises(au.AuditFailure):
                au.audit()
        with self.served(lambda p: p['rights']['datasets']['eegmat'].__setitem__('license', 'CC0-1.0')):
            with self.assertRaises(au.AuditFailure):
                au.audit()

    def test_the_audit_catches_an_unsnapped_tie(self):
        with self.served(lambda p: p['a']['cells'][17].__setitem__('balanced_accuracy_pct', 67.37499999999999)):
            with self.assertRaises(au.AuditFailure):
                au.audit()

    def test_the_audit_catches_a_figure_in_a_sentence(self):
        def edit(p):
            p['a']['limitations'][3]['text'] = p['a']['limitations'][3]['text'].replace('57.33%', '57.34%')
        with self.served(edit):
            with self.assertRaises(au.AuditFailure):
                au.audit()


if __name__ == '__main__':
    unittest.main()
