"""Unittest regressions for the scorer, requiring no BETA recordings."""

import argparse
import csv
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import numpy as np

from . import example_cca, fbcca_core, reference, runner, source


def constant_decoder(windows, *, frequencies, sample_rate):
    return np.zeros(len(windows), dtype=int)


class DecoderTests(unittest.TestCase):
    def test_scalar_oracle(self):
        rng = np.random.default_rng(2026)
        normal = rng.normal(size=(8, 500))
        windows = np.stack([normal, np.repeat(normal[:1], 8, axis=0), np.zeros_like(normal)])
        scalar = fbcca_core.fbcca_scores(windows, source.FREQUENCIES, input_stage=fbcca_core.AUTHOR_WINDOW_STAGE)
        batched = reference.scores(windows)
        np.testing.assert_allclose(batched, scalar.scores, atol=1e-12, rtol=0)
        np.testing.assert_array_equal(batched.argmax(axis=1), scalar.scores.argmax(axis=1))
        self.assertEqual(batched[-1].argmax(), 0)

    def test_cca_example_detects_native_frequency_and_ignores_batch_order(self):
        rng = np.random.default_rng(2026)
        t = np.arange(500) / 250
        targets = np.array([39, 17, 0])
        waves = []
        for target in targets:
            phases = rng.uniform(-np.pi, np.pi, size=(8, 1))
            waves.append(np.sin(2 * np.pi * source.FREQUENCIES[target] * t + phases)
                         + 0.04 * rng.normal(size=(8, 500)))
        windows = np.stack(waves)
        for batch, ids in ((windows, targets), (windows[::-1], targets[::-1])):
            np.testing.assert_array_equal(example_cca.predict(batch, frequencies=source.FREQUENCIES,
                                                             sample_rate=250), ids)

    def test_plugin_interface_and_pairing(self):
        raw = np.zeros((4, 40, 8, 500))
        raw[:, :, 0, 0] = np.arange(160).reshape(4, 40)
        seen = []

        def predict(batch, *, frequencies, sample_rate):
            self.assertFalse(batch.flags.writeable)
            self.assertEqual(frequencies, source.FREQUENCIES)
            self.assertEqual(sample_rate, 250)
            tags = batch[:, 0, 0].astype(int)
            seen.extend(tags)
            return tags % 40

        with patch.object(reference, "scores", side_effect=lambda b: np.zeros((len(b), 40))):
            baseline, candidate = runner.score_subject(raw, 33, predict, np.random.default_rng(8731))
        np.testing.assert_array_equal(candidate, np.tile(np.arange(40), 4))
        np.testing.assert_array_equal(baseline, np.zeros(160))
        self.assertEqual(sorted(seen), list(range(160)))
        self.assertNotEqual(seen, list(range(160)))

    def test_bad_predictions_and_input_geometry(self):
        for value in ([1.0], [-1], [40], [True], [[1]], [], [float("nan")], ["1"]):
            with self.subTest(value=value), self.assertRaises(ValueError):
                runner.check_classes(value, 1)
        for shape in ((4, 40, 4, 500), (4, 40, 8, 125), (3, 40, 8, 500)):
            with self.subTest(shape=shape), self.assertRaises(ValueError):
                runner.score_subject(np.zeros(shape), 16, None, np.random.default_rng(1))


class PredictionContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.spec = runner.protocol()
        cls.ids = [k for s in range(1, 71) for k in runner.subject_ids(s)]

    def setUp(self):
        self.scratch = tempfile.TemporaryDirectory()
        self.addCleanup(self.scratch.cleanup)
        self.root = Path(self.scratch.name)
        self.path = self.root / "predictions.json"
        self.metadata = {"name": "test", "version": "1", "implementation_sha256": "a" * 64, "citation": "fixture"}
        self.doc = {"schema": runner.PRIVATE_SCHEMA, **runner.binding(self.spec),
                    "predictions": dict.fromkeys(self.ids, 0), "method": self.metadata}

    def read(self):
        self.path.write_text(json.dumps(self.doc))
        return runner.read_predictions(self.path, self.spec)

    def args(self):
        return argparse.Namespace(output=self.root / "aggregate.json", table=None, private_output=None,
                                  data=self.root / "mat", predictions=self.path, method=None,
                                  method_name=None, method_version=None, method_citation=None,
                                  weights_sha256=None, training_disclosure=None, runner=None, reviewer=None,
                                  batch_size=16)

    def test_builtin_identity_is_fixed_for_default_shorthand_and_import_alias(self):
        expected = {"name": "Standard CCA (H3)", "version": "beta-8ch-example-v1",
                    "citation": runner.CCA_CITATION, "weights_sha256": None,
                    "training_disclosure": "Analytic standard CCA. No training data or weights.",
                    "implementation_sha256": runner.sha(example_cca.__file__)}
        for mode in (None, "example-cca", f"{example_cca.__name__}:predict"):
            args = self.args()
            args.method = mode
            args.predictions = None
            self.assertEqual(runner.load_plugin(args), (example_cca.predict, expected))
            for key, value in (("method_name", "Custom"), ("method_version", "1"), ("method_citation", "My paper"),
                               ("weights_sha256", "b" * 64), ("training_disclosure", "Trained"), ("method_name", "")):
                with (self.subTest(mode=mode, override=key), patch.object(args, key, value),
                      patch.object(source, "iter_subjects", side_effect=AssertionError("must fail before reading EEG")),
                      self.assertRaisesRegex(ValueError, "fixed identity")):
                    runner.run(args)
                self.assertFalse(args.output.exists())

    def test_explicit_external_plugin_owns_its_identity(self):
        args = self.args()
        args.method = f"{__name__}:constant_decoder"
        args.method_name, args.method_version, args.method_citation = "Constant", "v1", "Unit test"
        args.training_disclosure = "Frozen constant output"
        args.weights_sha256 = "b" * 64
        function, metadata = runner.load_plugin(args)
        self.assertIs(function, constant_decoder)
        self.assertEqual(metadata, {"name": "Constant", "version": "v1", "citation": "Unit test",
                                   "implementation_sha256": runner.sha(__file__), "weights_sha256": "b" * 64,
                                   "training_disclosure": "Frozen constant output"})
        with patch.object(args, "method_version", " "), self.assertRaisesRegex(ValueError, "method-version"):
            runner.load_plugin(args)

    def test_old_and_paired_prediction_files(self):
        _, predictions, baseline, origin, digest = self.read()
        self.assertEqual((predictions, baseline), (self.doc["predictions"], None))
        self.assertEqual(origin, {"generator": None, "entry_point": None})
        self.assertEqual(digest, runner.sha(self.path))
        self.doc["baseline_predictions"] = dict.fromkeys(self.ids, 5)
        self.assertEqual(self.read()[2], self.doc["baseline_predictions"])

    def test_import_preserves_generator_and_hashes_original_bytes(self):
        origin = {"generator": "Generator A", "entry_point": "decoder:predict"}
        self.doc["prediction_origin"] = origin
        content = ("\n" + json.dumps(self.doc) + "  \n").encode()
        self.path.write_bytes(content)
        digest = hashlib.sha256(content).hexdigest()
        args = self.args()
        args.runner, args.table, args.private_output = "Scorer B", self.root / "row.csv", self.root / "copy.json"
        # Synthetic all-class-zero predictions exercise the full aggregation and export path.
        spec = {**self.spec, "published_correct": 280, "published_mean_macro_f1": (8 / 164) / 40,
                "published_row_ci95_pct": [2.5, 2.5]}
        with (patch.object(runner, "protocol", return_value=spec),
              patch.object(source, "iter_subjects", return_value=((n, None) for n in range(1, 71))),
              patch.object(runner, "score_subject", return_value=(np.zeros(160, dtype=int), None))):
            runner.run(args)
        recorded = json.loads(args.output.read_text())["provenance"]
        self.assertEqual(recorded["runner"], "Scorer B")
        self.assertEqual(recorded["prediction_origin"], origin)
        self.assertEqual(recorded["input_prediction_file_sha256"], digest)
        self.assertEqual(json.loads(args.private_output.read_text())["prediction_origin"], origin)
        with args.table.open(newline="") as table:
            row = next(csv.DictReader(table))
        self.assertEqual(row["scoring_runner"], "Scorer B")
        self.assertEqual(row["prediction_generator"], "Generator A")
        self.assertEqual(row["input_prediction_file_sha256"], digest)
        self.assertEqual(row["candidate_implementation_sha256"], "a" * 64)
        self.assertEqual(row["scorer_sha256"], runner.sha(runner.__file__))

    def test_bad_contract_fields(self):
        for key in ("schema", "benchmark_version", "source_manifest_sha256", "protocol_sha256", "protocol_id"):
            with self.subTest(key=key), patch.dict(self.doc, {key: "changed"}), self.assertRaises(ValueError):
                self.read()

    def test_missing_extra_replaced_duplicate_and_noninteger(self):
        table = self.doc["predictions"]
        del table[self.ids[-1]]
        with self.assertRaisesRegex(ValueError, "11200"):
            self.read()
        table["wrong-id"] = 0
        with self.assertRaisesRegex(ValueError, "mismatched trial"):
            self.read()
        del table["wrong-id"]
        table[self.ids[-1]] = False
        with self.assertRaisesRegex(ValueError, "integer class"):
            self.read()
        self.path.write_text('{"schema":"a","schema":"b"}')
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            runner.read_predictions(self.path, self.spec)

    def test_invalid_method_identity(self):
        for key, value in (("implementation_sha256", "a"), ("version", ""), ("weights_sha256", "????")):
            with self.subTest(key=key), patch.dict(self.metadata, {key: value}), self.assertRaises(ValueError):
                self.read()

    def test_incomplete_cohort_and_modified_private_reference_leave_no_result(self):
        self.read()
        args = self.args()
        with patch.object(source, "iter_subjects", return_value=iter(())), self.assertRaisesRegex(ValueError, "Incomplete"):
            runner.run(args)
        self.doc["baseline_predictions"] = dict.fromkeys(self.ids, 5)
        self.read()
        with (patch.object(source, "iter_subjects", return_value=iter([(1, None)])),
              patch.object(runner, "score_subject", return_value=(np.zeros(160, dtype=int), None)),
              self.assertRaisesRegex(ValueError, "baseline predictions disagree")):
            runner.run(args)
        self.assertFalse(args.output.exists())

    def test_output_collisions_rejected(self):
        for path in (self.root / "mat" / "S1.mat", self.path, runner.HERE / "protocol.json"):
            args = self.args()
            args.output = path
            with self.subTest(path=path), self.assertRaises(ValueError):
                runner.run(args)


class StatisticsTests(unittest.TestCase):
    def test_metrics_and_paired_resampling(self):
        target = np.tile(np.arange(40), 4)
        self.assertEqual(runner.metric_vector(target), (160, 1.0))
        correct, f1 = runner.metric_vector(np.zeros(160, dtype=int))
        self.assertEqual(correct, 4)
        self.assertAlmostEqual(f1, (8 / 164) / 40)
        levels = np.arange(70) + 1.0
        self.assertEqual(runner.participant_ci(levels - levels, 10000, 20261105), [0, 0])
        self.assertEqual(runner.participant_ci(levels, 10000, 20260912),
                         runner.participant_ci(levels, 10000, 20260912))


if __name__ == "__main__":
    unittest.main()
