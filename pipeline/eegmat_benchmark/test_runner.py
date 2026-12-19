"""Offline contract checks. No participant recordings are needed."""

from copy import deepcopy
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import numpy as np

from . import reference, runner, source


def cohort():
    return np.repeat([f"Subject{n:02d}" for n in range(36)], 60)


class ProtocolTests(unittest.TestCase):
    def test_split(self):
        people = cohort()
        spec = runner.protocol()
        folds = source.split(people, spec)
        self.assertEqual(np.bincount(folds).tolist(), [480, 420, 420, 420, 420])
        for n in range(36):
            self.assertTrue(np.all(folds[60*n:60*(n+1)] == n % 5))
        people[0] = people[60]
        with self.assertRaises(ValueError):
            source.split(people, spec)

    def test_five_fresh_fits_see_only_training_people(self):
        spec = runner.protocol()
        folds = source.split(cohort(), spec)
        rows = np.arange(2160)[:, None]
        labels = np.tile(np.repeat([0, 1], 30), 36)
        seen, trained = [], []

        def fit(x, y, *, sample_rate, channels, seed):
            which = len(trained)
            self.assertEqual((sample_rate, seed, channels), (250, 20260919, source.CHANNELS))
            self.assertFalse(x.flags.writeable or y.flags.writeable)
            self.assertFalse(np.shares_memory(rows, x) or np.shares_memory(labels, y))
            np.testing.assert_array_equal(x, rows[folds != which])
            np.testing.assert_array_equal(y, labels[folds != which])
            trained.append(which)

            def predict(batch):
                self.assertFalse(batch.flags.writeable)
                self.assertFalse(np.shares_memory(batch, rows))
                self.assertTrue(np.all(folds[batch[:, 0]] == which))
                seen.extend(batch[:, 0])
                return batch[:, 0] % 2
            return predict

        pred = runner.candidate(rows, labels, folds, fit, 47, np.random.default_rng(1))
        self.assertEqual(trained, list(range(5)))
        self.assertEqual(sorted(seen), list(range(2160)))
        self.assertNotEqual(seen[:480], np.flatnonzero(folds == 0).tolist())
        np.testing.assert_array_equal(pred, rows[:, 0] % 2)

    def test_window_local_spectral_transform(self):
        x = np.random.default_rng(0).normal(size=(2, 19, 500)).astype("float32")
        features = reference.features(x)
        self.assertEqual(features.shape, (2, 1710))
        np.testing.assert_array_equal(features[:1], reference.features(2 * x[:1]))

    def test_predictions_are_binary_integers(self):
        for bad in ([[0], [1]], [1], [1.0, 0], [True, False], [-1, 0], [0, 2], [0, np.nan]):
            with self.assertRaises(ValueError):
                runner.check_classes(bad, 2)

    def test_metrics_and_paired_interval(self):
        self.assertEqual(runner.metric_vector(np.repeat([0, 1], 30)), (60, 1.0))
        self.assertEqual(runner.metric_vector([0]*60), (30, 1/3))
        lower, upper = runner.participant_ci(np.full(36, 7.5), 10000, 20261105)
        self.assertEqual((lower, upper), (7.5, 7.5))

    def test_private_replay_input_validation(self):
        spec = runner.protocol()
        ids = list(source.trial_ids())
        self.assertEqual(len(set(ids)), spec["test_trials"])
        original = {"schema": runner.PRIVATE_SCHEMA, **runner.binding(spec),
                    "method": {"name": "example", "version": "1", "citation": "test",
                               "implementation_sha256": "a"*64, "training_disclosure": "training folds"},
                    "predictions": dict.fromkeys(ids, 0)}
        with TemporaryDirectory() as folder:
            path = Path(folder) / "private.json"
            path.write_text(json.dumps(original))
            self.assertEqual(len(runner.read_predictions(path, spec)[1]), 2160)
            for change in [
                lambda d: d.update(split_sha256="bad"),
                lambda d: d.update(epochs250_npy_sha256="bad"),
                lambda d: d["method"].pop("training_disclosure"),
                lambda d: d["predictions"].pop(ids[0]),
                lambda d: d["predictions"].update({ids[1]: True}),
                lambda d: d.update(baseline_predictions={"bad": 1}),
            ]:
                bad = deepcopy(original)
                change(bad)
                path.write_text(json.dumps(bad))
                with self.assertRaises(ValueError):
                    runner.read_predictions(path, spec)
            path.write_text('{"schema":"a","schema":"b"}')
            with self.assertRaisesRegex(ValueError, "Duplicate"):
                runner.read_predictions(path, spec)

    def test_bad_download_never_replaces_local_file(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            with patch.object(source, "urlopen", return_value=BytesIO(b"corrupted")):
                with self.assertRaises(ValueError):
                    source.checked(root, "record.edf", sha256(b"valid").hexdigest(), True)
            self.assertEqual(list(root.iterdir()), [])
            (root / source.MANIFEST).write_text("corrupt")
            with self.assertRaisesRegex(ValueError, "checksum"):
                list(source.recordings(root))


if __name__ == "__main__":
    unittest.main()
