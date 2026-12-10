"""Unit tests for the cohort-size / statistical-unit privacy guard."""
from __future__ import annotations

import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'pipeline/publication'))

import cohort_guard  # noqa: E402


class CohortGuardTests(unittest.TestCase):
    def test_rejects_single_participant_subanalysis_inside_valid_cohort(self) -> None:
        payload = {
            'study': {
                'n_participants': 5,
                'overall_temporal_split': {'n_participants': 5, 'auc': 0.833},
                'dual_movie_patient_transfer': {
                    'n_participants': 1,
                    'balanced_accuracy_pct': 57.7,
                },
            }
        }
        violations = cohort_guard.find_cohort_violations(payload)
        self.assertEqual(len(violations), 1)
        self.assertEqual(violations[0]['rule'], 'single-or-too-small-cohort')
        self.assertEqual(violations[0]['path'], '$.study.dual_movie_patient_transfer.n_participants')
        with self.assertRaises(AssertionError):
            cohort_guard.assert_valid_cohorts(payload, label='nested-single')

    def test_rejects_unknown_or_missing_participant_count(self) -> None:
        missing_count = {'study': {'balanced_accuracy_pct': 72.4}}
        unknown_count = {'study': {'n_participants': None, 'balanced_accuracy_pct': 72.4}}
        string_count = {'study': {'n_participants': 'unknown', 'balanced_accuracy_pct': 72.4}}
        bool_count = {'study': {'n_participants': True, 'balanced_accuracy_pct': 72.4}}

        for label, doc in (
            ('missing', missing_count),
            ('none', unknown_count),
            ('string', string_count),
            ('bool', bool_count),
        ):
            with self.subTest(label=label):
                violations = cohort_guard.find_cohort_violations(doc)
                self.assertTrue(violations, f'Expected violation for {label}')
                with self.assertRaises(AssertionError):
                    cohort_guard.assert_valid_cohorts(doc, label=label)

    def test_accepts_valid_multi_participant_cohort(self) -> None:
        payload = {
            'study': {
                'n_participants': 36,
                'arms': [
                    {'name': 'baseline', 'balanced_accuracy_pct': 74.1},
                    {'name': 'causal', 'n_participants': 36, 'balanced_accuracy_pct': 72.8, 'delta_pp': -1.3},
                ],
            }
        }
        self.assertEqual(cohort_guard.find_cohort_violations(payload), [])
        cohort_guard.assert_valid_cohorts(payload, label='valid-cohort')

    def test_explicit_subanalysis_mode_requires_local_count(self) -> None:
        payload = {
            'study': {
                'n_participants': 5,
                'sub_comparison': {'balanced_accuracy_pct': 61.2},
            }
        }
        violations = cohort_guard.find_cohort_violations(payload, require_explicit_subanalysis_count=True)
        self.assertEqual(len(violations), 1)
        self.assertEqual(violations[0]['rule'], 'missing-explicit-cohort-count')

    def test_real_december_exports_pass_guard(self) -> None:
        protocol_audit = json.loads((ROOT / 'site/public/data/protocol-audit-20261201.json').read_text())
        cohort_guard.assert_valid_cohorts(protocol_audit, label='protocol-audit-20261201.json')

        multimodal = json.loads((ROOT / 'site/public/data/real-world-multimodal-20261201.json').read_text())
        # FALCON H2 is an explicitly documented single-participant benchmark corpus; Brain Treebank
        # must pass without any single-participant waiver.
        cohort_guard.assert_valid_cohorts(
            multimodal,
            label='real-world-multimodal-20261201.json',
            allowed_single_paths=('$.falcon_h2_intracortical_drift',),
        )


if __name__ == '__main__':
    unittest.main()
