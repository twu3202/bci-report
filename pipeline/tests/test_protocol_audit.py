import contextlib
from hashlib import sha256
import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from pipeline.protocol_audit.__main__ import main
from pipeline.protocol_audit.compare import compare
from pipeline.protocol_audit.protocol import (
    SCHEMA, SCHEDULE_SCHEMA, audit, by_recording, check_frozen_invariance, check_trace, load_protocol,
    load_schedule, probe_prefix, replay_order, replay_steps, run_replay,
)


def example():
    windows = []
    for person in ("A", "B"):
        for recording in ("first", "second"):
            for start, label in ((4, 1), (0, 0)):
                windows.append({
                    "id": f"{person}:{recording}:{start}", "participant": person, "recording": recording,
                    "start_sample": start, "stop_sample": start + 4, "decision_sample": start + 4,
                    "read_stop_sample": start + 4, "label": label,
                })
    return {
        "schema": SCHEMA, "dataset": "synthetic", "profile": "four samples",
        "clock": "source", "reset_at": "recording", "update_order": "predict_then_update",
        "windows": windows,
    }


def external_schedule(data):
    return {
        "schema": SCHEDULE_SCHEMA, "basis": "label_derived", "reset_basis": "metadata",
        "schedule_version": "synthetic.1",
        "steps": [{"id": w["id"], "reset_before": index % 4 in (0, 3)}
                  for index, w in enumerate(reversed(data["windows"]))],
    }


class ProtocolAuditTests(unittest.TestCase):
    def test_declarations_separate_missing_reads_from_lookahead(self):
        data = example()
        data["windows"][0]["read_stop_sample"] = 12
        data["windows"][1]["read_stop_sample"] = None
        result = audit(load_protocol(data))
        self.assertEqual(result["sample_visibility"]["declared_read_after_decision"], 1)
        self.assertEqual(result["sample_visibility"]["unknown_read_stops"], 1)
        self.assertEqual(result["sample_visibility"]["max_declared_lookahead_samples"], 4)
        self.assertEqual(result["replay"]["recordings_with_decreasing_onsets"], 4)
        self.assertEqual(result["replay"]["expected_resets_in_storage_order"], 4)

    def test_schedule_keeps_participants_separate_and_pairs_local_order(self):
        protocol = load_protocol(example())
        full = replay_order(protocol, "full_shuffle", seed=5)
        within = replay_order(protocol, "within_block_shuffle", seed=5)
        self.assertEqual(by_recording(full), by_recording(within))
        self.assertEqual(len(set(full)), len(protocol.windows))
        self.assertEqual([w.start_sample for w in replay_order(protocol, "onset")], [0, 4] * 4)
        self.assertEqual(sum(reset for _, reset in replay_steps(protocol, within)), 4)

    def test_trace_checks_operations_order_and_state(self):
        protocol = load_protocol(example())
        order = replay_order(protocol, "onset")
        trace = [{"id": w.id, "reset_before": reset, "operations": ["predict", "update"]}
                 for w, reset in replay_steps(protocol, order)]
        self.assertEqual(check_trace(protocol, order, trace)["reset_mismatches"], 0)
        trace[0]["reset_before"] = False
        trace[1]["operations"].reverse()
        trace[2]["id"] = trace[3]["id"]
        del trace[-1]
        checked = check_trace(protocol, order, trace)
        for key in ("reset_mismatches", "update_order_mismatches", "order_mismatches", "missing_steps"):
            self.assertEqual(checked[key], 1)

    def test_probe_requires_a_fixed_prefix_and_detects_future_dependence(self):
        original, alternate = [2, 3, 4, 7], [2, 3, 9, 7]
        self.assertTrue(probe_prefix(lambda x, stop: sum(x[:stop]), original, alternate, 2))
        self.assertFalse(probe_prefix(lambda x, stop: sum(x), original, alternate, 2))
        with self.assertRaisesRegex(ValueError, "available at decision"):
            probe_prefix(lambda x, stop: sum(x), original, [0, 3, 4, 7], 2)

    def test_comparison_is_balanced_and_exactly_paired(self):
        data = example()
        data["windows"][0]["label"] = 0
        protocol = load_protocol(data)
        perfect = {w.id: w.label for w in protocol.windows}
        always_zero = dict.fromkeys(perfect, 0)
        arms = {"perfect": perfect, "constant": always_zero}
        result = compare(protocol, arms, {"gain": {"perfect": 1, "constant": -1}}, draws=100)
        self.assertEqual(result["arm_accuracy_percent"], {"perfect": 100.0, "constant": 50.0})
        self.assertEqual(result["contrasts_percentage_points"]["gain"]["interval_95"], [50.0, 50.0])
        extra = {**perfect, "unknown": 0}
        with self.assertRaisesRegex(ValueError, "coverage"):
            compare(protocol, {"a": extra, "b": perfect}, {"gain": {"a": 1, "b": -1}}, draws=100)

    def test_comparison_can_score_labeled_windows_while_requiring_all_predictions(self):
        data = example()
        for window in data["windows"][3:]:
            window["label"] = None
        protocol = load_protocol(data)
        perfect = {w.id: w.label if w.label is not None else 0 for w in protocol.windows}
        constant = dict.fromkeys(perfect, 0)
        contrasts = {"gain": {"perfect": 1, "constant": -1}}
        with self.assertRaisesRegex(ValueError, "label for every window"):
            compare(protocol, {"perfect": perfect, "constant": constant}, contrasts, draws=100)
        result = compare(protocol, {"perfect": perfect, "constant": constant}, contrasts, draws=100,
                         score_labeled_only=True)
        self.assertEqual((result["windows"], result["scored_windows"]), (8, 3))
        self.assertEqual((result["participants"], result["scored_participants"]), (2, 1))
        self.assertEqual(result["arm_accuracy_percent"], {"perfect": 100.0, "constant": 50.0})
        del perfect[data["windows"][-1]["id"]]
        with self.assertRaisesRegex(ValueError, "coverage"):
            compare(protocol, {"perfect": perfect, "constant": constant}, contrasts, draws=100,
                    score_labeled_only=True)

    def test_cli_reports_lookahead_and_input_digest(self):
        with TemporaryDirectory() as folder:
            protocol = Path(folder) / "protocol.json"
            data = example()
            data["windows"][0]["read_stop_sample"] = 20
            protocol.write_text(json.dumps(data))
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                self.assertEqual(main(["audit", str(protocol), "--fail-on-lookahead"]), 2)
            result = json.loads(output.getvalue())
            self.assertEqual(len(result["input_sha256"]["protocol"]), 64)
            self.assertEqual(result["sample_visibility"]["max_declared_lookahead_samples"], 12)

    def test_external_order_and_resets_are_explicit_and_require_exact_coverage(self):
        data = example()
        protocol = load_protocol(data)
        document = external_schedule(data)
        steps = list(replay_steps(protocol, schedule=load_schedule(protocol, document)))
        self.assertEqual([(w.id, reset) for w, reset in steps],
                         [(step["id"], step["reset_before"]) for step in document["steps"]])
        self.assertNotEqual(steps, list(replay_steps(protocol, replay_order(protocol, "onset"))))
        for bad, message in ((document["steps"][:-1], "exactly once"),
                             (document["steps"][:-1] + document["steps"][:1], "exactly once"),
                             ([{**document["steps"][0], "id": "stranger"}, *document["steps"][1:]], "exactly once"),
                             ([{**document["steps"][0], "reset_before": 1}, *document["steps"][1:]], "boolean"),
                             ([{**document["steps"][0], "reset_before": False}, *document["steps"][1:]], "must reset")):
            with self.subTest(bad=bad), self.assertRaisesRegex(ValueError, message):
                load_schedule(protocol, {**document, "steps": bad})

    def test_replay_uses_label_free_windows_and_checks_frozen_invariance(self):
        data = example()

        class Decoder:
            def __init__(self, window):
                self.waiting_update = False
                self.validate_window(window)

            def validate_window(self, window):
                if hasattr(window, "label"):
                    raise AssertionError("Labels reached the decoder")

            def predict(self, window):
                self.validate_window(window)
                if self.waiting_update:
                    raise AssertionError("Expected prior update")
                self.waiting_update = adapt
                return window.start_sample // 4

            def update(self, window):
                self.validate_window(window)
                if not self.waiting_update:
                    raise AssertionError("Expected a prediction before update")
                self.waiting_update = False

        for adapt in (False, True):
            data["update_order"] = "predict_then_update" if adapt else "frozen"
            protocol = load_protocol(data)
            schedule = load_schedule(protocol, external_schedule(data))
            first, trace = run_replay(protocol, Decoder, schedule=schedule)
            for row in data["windows"]:
                row["label"] = 1 - row["label"]
            relabeled = load_protocol(data)
            second, relabeled_trace = run_replay(relabeled, Decoder, schedule=schedule)
            self.assertEqual((first, trace), (second, relabeled_trace))
            self.assertEqual(check_trace(protocol, None, trace, schedule=schedule)["reset_mismatches"], 0)
            if not adapt:
                onset, _ = run_replay(protocol, Decoder, replay_order(protocol, "onset"))
                self.assertEqual(check_frozen_invariance(protocol, onset, first)["prediction_mismatches"], 0)
                first_id = next(iter(first))
                onset[first_id] = 2
                self.assertEqual(check_frozen_invariance(protocol, onset, first)["mismatched_ids"], [first_id])

    def test_external_cli_cross_checks_trace_and_links_manifests(self):
        data = {**example(), "protocol_version": "fixture.1", "reset_at": "unknown",
                "inclusion_basis": "timestamp", "order_basis": "metadata"}
        schedule = external_schedule(data)
        trace = [{**step, "operations": ["predict", "update"], "prediction": 1} for step in schedule["steps"]]
        predictions = {step["id"]: step["prediction"] for step in trace}

        with TemporaryDirectory() as folder:
            directory = Path(folder)
            protocol_path, schedule_path, trace_path, predictions_path = [
                str(directory / name) for name in ("protocol.json", "schedule.json", "trace.json", "predictions.json")
            ]
            Path(protocol_path).write_text(json.dumps(data))
            protocol_hash = sha256(Path(protocol_path).read_bytes()).hexdigest()
            schedule["input_sha256"] = {"protocol": protocol_hash}
            Path(schedule_path).write_text(json.dumps(schedule))
            Path(trace_path).write_text(json.dumps(trace))
            Path(predictions_path).write_text(json.dumps(predictions))

            def invoke(args, expected_status):
                output = io.StringIO()
                with contextlib.redirect_stdout(output):
                    self.assertEqual(main(args), expected_status)
                return json.loads(output.getvalue())

            command = ["audit", protocol_path, "--schedule", schedule_path, "--trace", trace_path,
                       "--predictions", predictions_path]
            result = invoke(command, 0)
            self.assertEqual(result["protocol_version"], "fixture.1")
            self.assertEqual(result["schedule"]["basis"], "label_derived")
            self.assertEqual(result["schedule"]["reset_basis"], "metadata")
            self.assertEqual(result["schedule"]["inclusion_basis"], "timestamp")
            exported = invoke(["schedule", protocol_path, "--schedule", schedule_path], 0)
            self.assertEqual(result["schedule"]["schedule_sha256"], exported["schedule_sha256"])
            self.assertEqual(result["input_sha256"]["replay_schedule"],
                             sha256(Path(schedule_path).read_bytes()).hexdigest())
            Path(schedule_path).write_text(json.dumps(exported))
            self.assertEqual(invoke(command, 0)["schedule"]["schedule_sha256"], exported["schedule_sha256"])
            exported["steps"][1]["reset_before"] = not exported["steps"][1]["reset_before"]
            with self.assertRaisesRegex(ValueError, "does not match its contents"):
                load_schedule(load_protocol(data), exported, protocol_sha256=protocol_hash)
            Path(schedule_path).write_text(json.dumps(schedule))
            trace[0]["reset_before"] = False
            trace[-1]["prediction"] = 2
            Path(trace_path).write_text(json.dumps(trace))
            result = invoke(command, 2)
            self.assertEqual(result["trace"]["reset_mismatches"], 1)
            self.assertEqual(result["trace"]["prediction_mismatches"], 1)
            schedule["input_sha256"]["protocol"] = "0" * 64
            Path(schedule_path).write_text(json.dumps(schedule))
            error = io.StringIO()
            with contextlib.redirect_stderr(error):
                self.assertEqual(main(command), 1)
            self.assertIn("does not match", error.getvalue())


if __name__ == "__main__":
    unittest.main()
