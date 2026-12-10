"""Trial identity, sample availability, and state handling for offline replay."""

from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass
from hashlib import sha256
import json
import math
import operator
import random
import re


SCHEMA = "bci-report.protocol/v1"
SCHEDULE_SCHEMA = "bci-report.replay-schedule/v1"
TOOL_VERSION = "1.1.0"
BASES = {"label_derived", "timestamp", "metadata", "stored", "random", "unknown"}
CLOCKS = {"source", "waveform_verified", "derived", "unknown"}
RESET_SCOPES = {"participant", "recording", "unknown"}
UPDATE_ORDERS = {"predict_then_update", "update_then_predict", "frozen", "unknown"}
REPLAY_ORDERS = ("stored", "onset", "full_shuffle", "within_block_shuffle")
OPERATIONS = {"predict_then_update": ["predict", "update"], "update_then_predict": ["update", "predict"],
              "frozen": ["predict"]}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def identifier(value):
    return isinstance(value, str) and bool(value.strip())


def class_label(value):
    return type(value) is int or identifier(value)


@dataclass(frozen=True)
class Window:
    id: str
    participant: str
    recording: str
    start_sample: int
    stop_sample: int
    decision_sample: int
    read_stop_sample: int | None = None
    label: int | str | None = None

    def decoder_input(self):
        return DecoderWindow(self.id, self.participant, self.recording, self.start_sample,
                             self.stop_sample, self.decision_sample, self.read_stop_sample)


@dataclass(frozen=True)
class DecoderWindow:
    id: str
    participant: str
    recording: str
    start_sample: int
    stop_sample: int
    decision_sample: int
    read_stop_sample: int | None


@dataclass(frozen=True)
class Protocol:
    dataset: str
    profile: str
    clock: str
    reset_at: str
    update_order: str
    windows: tuple[Window, ...]
    sampling_hz: int | float | None = None
    source_url: str | None = None
    source_sha256: tuple[tuple[str, str], ...] = ()
    protocol_version: str | None = None
    order_basis: str = "unknown"
    inclusion_basis: str = "unknown"
    reset_basis: str = "unknown"


@dataclass(frozen=True)
class Schedule:
    steps: tuple[tuple[str, bool], ...]
    basis: str
    reset_basis: str
    version: str | None


def basis_field(document, field, default="unknown"):
    value = document.get(field, default)
    require(isinstance(value, str) and value in BASES, f"Unsupported {field}")
    return value


def version_field(document, field):
    value = document.get(field)
    require(value is None or identifier(value), f"{field} must be a nonempty string or null")
    return value


def load_protocol(document):
    require(isinstance(document, dict) and document.get("schema") == SCHEMA, f"Expected {SCHEMA}")
    for field in ("dataset", "profile"):
        require(identifier(document.get(field)), f"{field} must be a nonempty string")
    clock = document.get("clock")
    reset = document.get("reset_at")
    update = document.get("update_order")
    for field, value, supported in (("clock", clock, CLOCKS), ("reset_at", reset, RESET_SCOPES),
                                    ("update_order", update, UPDATE_ORDERS)):
        require(isinstance(value, str) and value in supported, f"Unsupported {field}")
    rows = document.get("windows")
    require(isinstance(rows, list) and rows, "windows must be a nonempty array")
    rate = document.get("sampling_hz")
    require(rate is None or (type(rate) in (int, float) and math.isfinite(rate) and rate > 0),
            "sampling_hz must be positive or null")
    source_url = document.get("source_url")
    require(source_url is None or identifier(source_url), "source_url must be a nonempty string or null")
    artifacts = document.get("source_sha256", {})
    require(isinstance(artifacts, dict) and all(
        identifier(name) and isinstance(value, str) and re.fullmatch(r"[0-9a-f]{64}", value)
        for name, value in artifacts.items()
    ), "source_sha256 must map artifact names to lowercase SHA-256 strings")
    windows = []
    ids = set()
    for i, row in enumerate(rows):
        require(isinstance(row, dict), f"windows[{i}] must be an object")
        for field in ("id", "participant", "recording"):
            require(identifier(row.get(field)), f"windows[{i}].{field} must be a nonempty string")
        for field in ("start_sample", "stop_sample", "decision_sample"):
            require(type(row.get(field)) is int, f"windows[{i}].{field} must be an integer")
        start, stop, decision = (row[name] for name in ("start_sample", "stop_sample", "decision_sample"))
        require(start < stop and start <= decision, f"windows[{i}] has invalid sample bounds")
        read_stop = row.get("read_stop_sample")
        require(read_stop is None or type(read_stop) is int, f"windows[{i}].read_stop_sample must be integer or null")
        label = row.get("label")
        require(label is None or class_label(label), f"windows[{i}].label must be a class string, integer or null")
        require(row["id"] not in ids, f"Duplicate window id {row['id']!r}")
        ids.add(row["id"])
        windows.append(Window(row["id"], row["participant"], row["recording"], start, stop, decision, read_stop, label))
    return Protocol(document["dataset"], document["profile"], clock, reset, update, tuple(windows),
                    rate, source_url, tuple(artifacts.items()), version_field(document, "protocol_version"),
                    basis_field(document, "order_basis"), basis_field(document, "inclusion_basis"),
                    basis_field(document, "reset_basis"))


def provenance(protocol):
    return {
        "dataset": protocol.dataset, "profile": protocol.profile,
        "source_url": protocol.source_url, "declared_source_sha256": dict(protocol.source_sha256),
        "tool_version": TOOL_VERSION, "protocol_version": protocol.protocol_version,
        "order_basis": protocol.order_basis, "inclusion_basis": protocol.inclusion_basis,
        "reset_basis": protocol.reset_basis,
    }


def load_schedule(protocol, document, *, protocol_sha256=None):
    require(isinstance(document, dict) and document.get("schema") == SCHEDULE_SCHEMA, f"Expected {SCHEDULE_SCHEMA}")
    hashes = document.get("input_sha256", {})
    require(isinstance(hashes, dict), "Schedule input_sha256 must be an object")
    if "protocol" in hashes:
        claimed = hashes["protocol"]
        require(isinstance(claimed, str) and re.fullmatch(r"[0-9a-f]{64}", claimed), "Invalid protocol SHA-256")
        require(protocol_sha256 == claimed, "Schedule protocol SHA-256 does not match the loaded manifest")
    if "schedule_sha256" in document:
        payload = {key: value for key, value in document.items() if key not in ("schedule_sha256", "input_sha256")}
        require(document["schedule_sha256"] == manifest_digest(payload), "Schedule SHA-256 does not match its contents")
    rows = document.get("steps")
    require(isinstance(rows, list), "Schedule steps must be an array")
    steps = []
    for i, row in enumerate(rows):
        require(isinstance(row, dict) and identifier(row.get("id")), f"Invalid schedule ID at step {i}")
        require(type(row.get("reset_before")) is bool, f"Schedule step {i} needs a boolean reset_before")
        steps.append((row["id"], row["reset_before"]))
    schedule = Schedule(tuple(steps), basis_field(document, "basis"), basis_field(document, "reset_basis"),
                        version_field(document, "schedule_version"))
    external_steps(protocol, schedule)
    return schedule


def external_steps(protocol, schedule):
    windows = {w.id: w for w in protocol.windows}
    require(Counter(windows.keys()) == Counter(window_id for window_id, _ in schedule.steps),
            "External schedule must contain the same window IDs exactly once")
    seen = set()
    result = []
    for window_id, reset in schedule.steps:
        window = windows[window_id]
        require(type(reset) is bool, "External schedule resets must be booleans")
        require(reset or window.participant in seen, f"First step for {window.participant!r} must reset")
        seen.add(window.participant)
        result.append((window, reset))
    return result


def by_participant(windows):
    groups = defaultdict(list)
    for window in windows:
        groups[window.participant].append(window)
    return groups


def by_recording(windows):
    groups = defaultdict(list)
    for window in windows:
        groups[window.participant, window.recording].append(window)
    return groups


def onset_order(windows):
    """Sort inside each recording, retaining first-appearance recording order."""
    return tuple(w for rows in by_recording(windows).values() for w in sorted(rows, key=lambda w: w.start_sample))


def keep_blocks(reference, shuffled):
    """Pair with a full shuffle while preserving its relative order within each block."""
    reference = tuple(reference)
    shuffled = tuple(shuffled)
    require(Counter(reference) == Counter(shuffled), "Replay must contain the same windows exactly once")
    require(len({w.id for w in reference}) == len(reference), "Replay reference contains duplicate windows")
    require(len({w.participant for w in reference}) == 1, "Shuffle one participant at a time")
    groups = by_recording(shuffled)
    return tuple(w for key in by_recording(reference) for w in groups[key])


def replay_order(protocol, order, *, seed=20261130):
    require(order in REPLAY_ORDERS, f"Unsupported replay order {order!r}")
    if order == "stored":
        return protocol.windows
    if order == "onset":
        return onset_order(protocol.windows)
    rng = random.Random(seed)
    result = []
    for rows in by_participant(protocol.windows).values():
        shuffled = list(rows)
        rng.shuffle(shuffled)
        result.extend(keep_blocks(rows, shuffled) if order == "within_block_shuffle" else shuffled)
    return tuple(result)


def replay_steps(protocol, order=None, *, schedule=None):
    """Yield windows and declared reset decisions. A participant may have a separate state."""
    if schedule is not None:
        require(order is None, "Supply either an order or an external schedule")
        yield from external_steps(protocol, schedule)
        return
    order = tuple(order)
    require(Counter(protocol.windows) == Counter(order), "Replay must contain the same windows exactly once")
    last_recording = {}
    for window in order:
        previous = last_recording.get(window.participant)
        last_recording[window.participant] = window.recording
        if protocol.reset_at == "unknown":
            yield window, None
        else:
            yield window, previous is None or (
                protocol.reset_at == "recording" and previous != window.recording
            )


def check_trace(protocol, order, trace, *, schedule=None):
    """Compare instrumented calls to the expected schedule and state contract."""
    require(isinstance(trace, list), "Trace must be a list of observed steps")
    for i, step in enumerate(trace):
        require(isinstance(step, dict) and identifier(step.get("id")), f"Invalid trace identifier at step {i}")
        require(type(step.get("reset_before")) is bool, f"Trace step {i} must include the observed reset flag")
        calls = step.get("operations")
        require(isinstance(calls, list) and all(call in ("predict", "update") for call in calls),
                f"Invalid operation list in trace step {i}")
        if "prediction" in step:
            require(class_label(step["prediction"]), f"Invalid prediction at trace step {i}")
    expected = list(replay_steps(protocol, order, schedule=schedule))
    expected_ids = {window.id for window, _ in expected}
    counts = Counter(step["id"] for step in trace)
    operations = OPERATIONS.get(protocol.update_order)
    return {
        "expected_steps": len(expected), "observed_steps": len(trace),
        "missing_steps": max(0, len(expected) - len(trace)), "extra_steps": max(0, len(trace) - len(expected)),
        "order_mismatches": sum(w.id != step["id"] for (w, _), step in zip(expected, trace)),
        "duplicate_ids": sum(count - 1 for count in counts.values()),
        "unexpected_ids": len(counts.keys() - expected_ids),
        "missing_ids": len(expected_ids - counts.keys()),
        "steps_with_predictions": sum("prediction" in step for step in trace),
        "reset_mismatches": (None if schedule is None and protocol.reset_at == "unknown" else
                             sum(reset != step["reset_before"] for (_, reset), step in zip(expected, trace))),
        "update_order_mismatches": (None if operations is None else
                                    sum(operations != step["operations"] for step in trace)),
    }


def schedule_manifest(protocol, order_name, *, seed=20261130, schedule=None):
    if schedule is not None:
        require(order_name == "external", "External schedule must have order name 'external'")
        order = None
        basis, reset_basis, version = schedule.basis, schedule.reset_basis, schedule.version
        seed = None
    else:
        order = replay_order(protocol, order_name, seed=seed)
        basis = {"stored": protocol.order_basis, "onset": "timestamp",
                 "full_shuffle": "random", "within_block_shuffle": "random"}[order_name]
        reset_basis, version = protocol.reset_basis, None
    result = {
        "schema": SCHEDULE_SCHEMA, **provenance(protocol),
        "order": order_name, "seed": seed, "clock": protocol.clock,
        "reset_at": "explicit" if schedule is not None else protocol.reset_at,
        "basis": basis, "reset_basis": reset_basis, "schedule_version": version,
        "update_order": protocol.update_order,
        "steps": [{"id": window.id, "reset_before": reset}
                  for window, reset in replay_steps(protocol, order, schedule=schedule)],
    }
    return {**result, "schedule_sha256": manifest_digest(result)}


def manifest_digest(document):
    return sha256(json.dumps(document, allow_nan=False, sort_keys=True,
                             separators=(",", ":")).encode("utf-8")).hexdigest()


def prediction_map(protocol, predictions, *, name="Predictions"):
    require(isinstance(predictions, dict), f"{name}: expected a window-ID-to-label mapping")
    window_ids = {w.id for w in protocol.windows}
    actual = set(predictions)
    require(actual == window_ids,
            f"{name}: different trial coverage ({len(window_ids - actual)} missing, {len(actual - window_ids)} extra)")
    require(all(class_label(pred) for pred in predictions.values()), f"{name}: invalid prediction label")
    return predictions


def run_replay(protocol, make_decoder, order=None, *, schedule=None):
    """Execute the declared calls with a label-free window and a state per participant.

    The factory takes a DecoderWindow at each reset and returns a decoder with
    predict(window) and, for adaptive runs, update(window). Callers supply any
    signals, source-fitted parameters, and access instrumentation via the decoder.
    """
    operations = OPERATIONS.get(protocol.update_order)
    require(operations is not None, "Replay needs a known update order")
    states = {}
    trace = []
    predictions = {}
    for window, reset in replay_steps(protocol, order, schedule=schedule):
        require(type(reset) is bool, "Replay needs known reset decisions")
        decoder_window = window.decoder_input()
        if reset:
            states[window.participant] = make_decoder(decoder_window)
        decoder = states[window.participant]
        calls = []
        for operation in operations:
            if operation == "predict":
                prediction = decoder.predict(decoder_window)
                require(class_label(prediction), f"Invalid decoder prediction for {window.id!r}")
                predictions[window.id] = prediction
            else:
                decoder.update(decoder_window)
            calls.append(operation)
        trace.append({"id": window.id, "reset_before": reset, "operations": calls, "prediction": prediction})
    return predictions, trace


def check_predictions(protocol, trace, predictions):
    """Cross-check a prediction artifact against an independently recorded trace."""
    prediction_map(protocol, predictions)
    return {
        "missing_trace_predictions": sum("prediction" not in step for step in trace),
        "prediction_mismatches": sum(
            step["id"] in predictions and "prediction" in step and step["prediction"] != predictions[step["id"]]
            for step in trace
        ),
    }


def check_frozen_invariance(protocol, first, second):
    """Compare complete frozen predictions across schedules by window ID."""
    prediction_map(protocol, first, name="First frozen arm")
    prediction_map(protocol, second, name="Second frozen arm")
    mismatches = [w.id for w in protocol.windows if first[w.id] != second[w.id]]
    return {"windows": len(first), "prediction_mismatches": len(mismatches), "mismatched_ids": mismatches}


def audit(protocol):
    windows = protocol.windows
    recordings = by_recording(windows)
    regressions = tie_recordings = reordered_recordings = 0
    for rows in recordings.values():
        onsets = [w.start_sample for w in rows]
        count = sum(first > second for first, second in zip(onsets, onsets[1:]))
        regressions += count
        reordered_recordings += bool(count)
        tie_recordings += len(set(onsets)) < len(onsets)
    known = [w for w in windows if w.read_stop_sample is not None]
    lookahead = [w.read_stop_sample - w.decision_sample for w in known if w.read_stop_sample > w.decision_sample]
    max_lookahead = max(lookahead, default=0)
    return {
        "schema": "bci-report.protocol-audit/v1",
        **provenance(protocol),
        "sampling_hz": protocol.sampling_hz,
        "participants": len(by_participant(windows)),
        "recordings": len(recordings),
        "windows": len(windows),
        "sample_visibility": {
            "declared_read_stops": len(known),
            "unknown_read_stops": len(windows) - len(known),
            "declared_window_after_decision": sum(w.stop_sample > w.decision_sample for w in windows),
            "declared_read_after_decision": len(lookahead),
            "max_declared_lookahead_samples": max_lookahead,
            "max_declared_lookahead_seconds": (
                None if protocol.sampling_hz is None else max_lookahead / protocol.sampling_hz
            ),
        },
        "replay": {
            "clock": protocol.clock,
            "recordings_with_decreasing_onsets": reordered_recordings,
            "decreasing_onset_steps": regressions,
            "recordings_with_tied_onsets": tie_recordings,
            "reset_at": protocol.reset_at,
            "update_order": protocol.update_order,
            "expected_resets_in_storage_order": (
                None if protocol.reset_at == "unknown" else sum(reset for _, reset in replay_steps(protocol, windows))
            ),
        },
    }


def probe_prefix(run, original, alternate, cutoff, *, equal=operator.eq):
    """Check one fixed-horizon output against an explicit post-cutoff perturbation.

    The callable receives a full input and the cutoff. It must start from the same
    model and state on both calls. The sample axis must be first.
    """
    require(type(cutoff) is int and 0 < cutoff < len(original) == len(alternate),
            "Supply equal-length inputs with both a prefix and a suffix")
    require(equal(original[:cutoff], alternate[:cutoff]), "Probe changed samples available at decision time")
    require(not equal(original[cutoff:], alternate[cutoff:]), "Probe suffixes are identical")
    return bool(equal(run(original, cutoff), run(alternate, cutoff)))
