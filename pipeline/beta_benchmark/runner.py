"""Paired, full-cohort scoring for the BETA posterior eight-channel track."""

import argparse
import csv
from datetime import datetime, timezone
import hashlib
import importlib
import inspect
import io
import json
import os
from pathlib import Path
import platform
import sys
from tempfile import NamedTemporaryFile
import time

import numpy as np
import scipy

from . import reference, source

HERE = Path(__file__).parent
PROTOCOL_SHA256 = "827f024af96259764d388367edf9fdfafdaf6d81346330ee3743558e3309dea8"
PRIVATE_SCHEMA = "bci-report-beta-private-predictions-v1"
SCHEMA = "bci-report-beta-paired-result-v1"
CCA_CITATION = "BCI Report, Standard CCA (3 harmonics), https://bci.report/protocols/beta-8ch/"
BASELINE_CITATION = "Chen et al. (2015), doi:10.1088/1741-2560/12/4/046008."
DATA_CITATION = "Liu et al. (2020), doi:10.3389/fnins.2020.00627. BETA Figshare 12264401 v3, doi:10.6084/m9.figshare.12264401.v3."
ROW = "https://bci.report/data/core-matrix-20261106-beta-8ch.csv"
PAGE = "https://bci.report/protocols/beta-8ch/"


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def protocol():
    path = HERE / "protocol.json"
    if sha(path) != PROTOCOL_SHA256:
        raise ValueError("Protocol digest mismatch. Use the frozen protocol.json from the package.")
    spec = json.loads(path.read_text())
    if (tuple(spec["channels"]) != tuple(source.CHANNELS)
            or spec["source_revision"] != source.REVISION
            or not np.allclose(spec["classes_hz"], source.FREQUENCIES, atol=1e-10, rtol=0)):
        raise ValueError("Dataset loader does not match the frozen protocol")
    return spec


def binding(spec):
    return {
        "benchmark_version": spec["benchmark_version"],
        "protocol_id": spec["protocol_id"],
        "protocol_sha256": PROTOCOL_SHA256,
        "source_manifest_sha256": source.SOURCE_MANIFEST_SHA256,
    }


def check_classes(predicted, count):
    values = np.asarray(predicted)
    if values.shape != (count,) or values.dtype.kind not in "iu" or np.any((values < 0) | (values >= 40)):
        raise ValueError("Predict must return one integer class index (0..39) per window")
    return values.astype(np.int64, copy=False)


def json_unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate JSON key {key!r}")
        result[key] = value
    return result


def read_predictions(path, spec):
    content = path.read_bytes()
    input_sha256 = hashlib.sha256(content).hexdigest()
    data = json.loads(content.decode("utf-8"), object_pairs_hook=json_unique)
    if data.get("schema") != PRIVATE_SCHEMA or any(data.get(k) != v for k, v in binding(spec).items()):
        raise ValueError("Prediction file schema, benchmark version, protocol or source digest mismatch")
    table = data["predictions"]
    if not isinstance(table, dict) or len(table) != spec["test_trials"]:
        raise ValueError("Prediction file must contain exactly 11200 distinct trial IDs")
    expected_ids = {key for subject in range(1, 71) for key in subject_ids(subject)}
    baseline = data.get("baseline_predictions")
    for entries in ([table] if baseline is None else [table, baseline]):
        if not isinstance(entries, dict) or entries.keys() != expected_ids:
            raise ValueError("Missing or mismatched trial ID in prediction file")
        if any(type(value) is not int or not 0 <= value < 40 for value in entries.values()):
            raise ValueError("Private predictions must be integer class indices (0..39)")
    info = data["method"]
    for key in ("name", "version", "citation", "implementation_sha256"):
        if not isinstance(info.get(key), str) or not info[key].strip():
            raise ValueError(f"Missing prediction method identity field {key}")
    digest = info["implementation_sha256"]
    if len(digest) != 64 or any(c not in "0123456789abcdef" for c in digest):
        raise ValueError("Invalid implementation SHA-256")
    metadata = {key: info[key] for key in ("name", "version", "citation", "implementation_sha256")}
    metadata.update({key: info.get(key) for key in ("training_disclosure", "weights_sha256")})
    if metadata["training_disclosure"] is not None and not isinstance(metadata["training_disclosure"], str):
        raise ValueError("Invalid method training disclosure")
    check_weights(metadata["weights_sha256"])
    origin = data.get("prediction_origin", {})
    if not isinstance(origin, dict):
        raise ValueError("Invalid prediction origin")
    origin = {key: origin.get(key) for key in ("generator", "entry_point")}
    if any(value is not None and not isinstance(value, str) for value in origin.values()):
        raise ValueError("Prediction origin fields must be text or null")
    return metadata, table, baseline, origin, input_sha256


def check_weights(digest):
    if digest is not None and (not isinstance(digest, str) or len(digest) != 64
                               or any(c not in "0123456789abcdef" for c in digest)):
        raise ValueError("Weights SHA-256 must be a lowercase 64-digit hex digest")


def has_method_overrides(args):
    values = (args.method_name, args.method_version, args.method_citation,
              args.training_disclosure, args.weights_sha256)
    return any(value is not None for value in values)


def load_plugin(args):
    builtin = importlib.import_module(".example_cca", __package__)
    function = builtin.predict
    if args.method not in (None, "example-cca"):
        name, sep, attr = args.method.partition(":")
        if not sep or not name or not attr:
            raise ValueError("Use --method module:function or --method example-cca")
        function = getattr(importlib.import_module(name), attr)
        if not callable(function):
            raise ValueError("Method entry point must be callable")
    path = inspect.getsourcefile(function)
    if path is None:
        raise ValueError("Provide a Python adapter for the decoder so its source can be hashed")
    if Path(path).resolve() == Path(builtin.__file__).resolve():
        if function.__name__ != "predict":
            raise ValueError("Use the example-cca entry point for the built-in decoder")
        if has_method_overrides(args):
            raise ValueError("Built-in CCA has a fixed identity. Supply an external --method module:function "
                             "to declare a different method or training history.")
        identity = {"name": "Standard CCA (H3)", "version": "beta-8ch-example-v1", "citation": CCA_CITATION,
                    "training_disclosure": "Analytic standard CCA. No training data or weights.",
                    "weights_sha256": None}
    else:
        if not all(v and v.strip() for v in (args.method_name, args.method_version, args.method_citation)):
            raise ValueError("An external method needs --method-name, --method-version and --method-citation")
        check_weights(args.weights_sha256)
        identity = {"name": args.method_name, "version": args.method_version, "citation": args.method_citation,
                    "training_disclosure": args.training_disclosure, "weights_sha256": args.weights_sha256}
    return function, {**identity, "implementation_sha256": sha(path)}


def subject_ids(subject):
    return [source.trial_id(subject, block, target) for block in range(1, 5) for target in range(40)]


def score_subject(raw, batch_size, plugin, rng):
    windows = np.asarray(raw)
    if windows.shape != (4, 40, 8, 500) or windows.dtype != np.float64 or not np.isfinite(windows).all():
        raise ValueError("Expected finite, author-preprocessed float64 EEG with shape (4, 40, 8, 500)")
    windows = windows.reshape(160, 8, 500)
    baseline = np.empty(160, dtype=np.int64)
    proposal = np.empty_like(baseline) if plugin is not None else None
    # Permute within each participant with fresh private randomness. The
    # protocol permits only independent per-window inference, so a conforming
    # decoder gives the same predictions for any order and any batch size.
    for chunk in np.array_split(rng.permutation(160), np.arange(batch_size, 160, batch_size)):
        batch = windows[chunk].copy()
        baseline[chunk] = reference.scores(batch).argmax(axis=1)
        if plugin is not None:
            batch.flags.writeable = False
            predicted = plugin(batch, frequencies=tuple(source.FREQUENCIES), sample_rate=250)
            proposal[chunk] = check_classes(predicted, len(chunk))
    return baseline, proposal


def metric_vector(predicted):
    target = np.tile(np.arange(40), 4)
    confusion = np.bincount(40 * target + check_classes(predicted, 160), minlength=1600).reshape(40, 40)
    matched = confusion.diagonal()
    # Four true examples per class, so no class has a zero denominator.
    macro_f1 = (2 * matched / (4 + confusion.sum(axis=0))).mean()
    return int(matched.sum()), float(macro_f1)


def participant_ci(values, draws, seed):
    rng = np.random.default_rng(seed)
    indices = rng.integers(0, len(values), size=(draws, len(values)))
    return np.quantile(values[indices].mean(axis=1), [.025, .975]).tolist()


def summarize(metrics, identity, spec):
    if len(metrics) != spec["participants"]:
        raise ValueError("Missing participants")
    correct, f1 = np.asarray(metrics).T
    by_person = correct / 160
    interval = participant_ci(by_person, spec["draws"], spec["row_seed"])
    return {
        **identity, "correct": int(correct.sum()), "accuracy": float(by_person.mean()),
        "ci95": interval, "balanced_accuracy_pct": float(100 * by_person.mean()),
        "ci95_pct": [100 * v for v in interval], "mean_macro_f1": float(f1.mean()),
    }, by_person


def atomic_write(path, contents):
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile("w", encoding="utf-8", newline="", dir=path.parent, delete=False) as temp:
        name = Path(temp.name)
        try:
            temp.write(contents)
            temp.flush()
            os.fsync(temp.fileno())
        except BaseException:
            name.unlink(missing_ok=True)
            raise
    try:
        os.replace(name, path)
    finally:
        name.unlink(missing_ok=True)


def as_json(data):
    return json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + "\n"


def paper_table(result):
    method = result["method"]
    ref = result["reference"]
    paired = result["paired_comparison"]
    row = {
        **{k: result[k] for k in ("benchmark_version", "protocol_id", "protocol_sha256", "participant_count", "trial_count")},
        "method": method["name"], "method_version": method["version"], "method_citation": method["citation"],
        "balanced_accuracy_pct": method["balanced_accuracy_pct"],
        "ci95_low_pct": method["ci95_pct"][0], "ci95_high_pct": method["ci95_pct"][1],
        "mean_macro_f1": method["mean_macro_f1"], "reference": ref["name"],
        "reference_accuracy_pct": ref["balanced_accuracy_pct"], "method_minus_reference_pp": paired["delta_pp"],
        "paired_ci95_low_pp": paired["ci95_pp"][0], "paired_ci95_high_pp": paired["ci95_pp"][1],
        "scoring_runner": result["provenance"]["runner"], "reviewer": result["provenance"]["reviewer"],
        "prediction_generator": result["provenance"]["prediction_origin"]["generator"],
        "prediction_entry_point": result["provenance"]["prediction_origin"]["entry_point"],
        "candidate_implementation_sha256": method["implementation_sha256"],
        "scorer_sha256": result["provenance"]["file_sha256"]["runner.py"],
        "input_prediction_file_sha256": result["provenance"]["input_prediction_file_sha256"],
        "citation": result["citation"],
    }
    stream = io.StringIO(newline="")
    writer = csv.DictWriter(stream, fieldnames=list(row), lineterminator="\n")
    writer.writeheader()
    writer.writerow(row)
    return stream.getvalue()


def run(args):
    spec = protocol()
    outputs = [path.resolve() for path in (args.output, args.table, args.private_output) if path]
    if len(set(outputs)) != len(outputs) or (args.predictions and args.predictions.resolve() in outputs):
        raise ValueError("Use different paths for each input and output")
    if any(path.is_relative_to(args.data.resolve()) for path in outputs):
        raise ValueError("Write benchmark outputs outside the BETA recording directory")
    for path, suffix in ((args.output, ".json"), (args.private_output, ".json"), (args.table, ".csv")):
        if path and path.resolve().suffix.lower() != suffix:
            raise ValueError(f"Use a {suffix} extension for {path.name}")
    protected = {HERE.resolve() / name for name in ("protocol.json", "source_manifest.json")}
    if protected.intersection(outputs):
        raise ValueError("The scorer's protocol and source manifest are input files")
    if not 1 <= args.batch_size <= 160:
        raise ValueError("Batch size must be in 1..160")
    if args.predictions:
        if has_method_overrides(args):
            raise ValueError("Imported predictions carry their own method identity")
        identity, supplied, supplied_baseline, origin, input_digest = read_predictions(args.predictions, spec)
        plugin = None
    else:
        plugin, identity = load_plugin(args)
        supplied = supplied_baseline = None
        origin = {"generator": args.runner, "entry_point": args.method or "example-cca"}
        input_digest = None
    start = time.monotonic()
    rng = np.random.default_rng()
    ref_metrics, method_metrics, private, private_ref = [], [], {}, {}
    for index, (subject, windows) in enumerate(source.iter_subjects(args.data), 1):
        if index > 70 or subject != index:
            raise ValueError("Missing, duplicate or out-of-order subject in source")
        ref, method = score_subject(windows, args.batch_size, plugin, rng)
        keys = subject_ids(subject)
        if supplied is not None:
            try:
                method = np.asarray([supplied.pop(k) for k in keys], dtype=np.int64)
            except KeyError as error:
                raise ValueError("Missing or mismatched trial ID in prediction file") from error
        if supplied_baseline is not None and not np.array_equal(ref, [supplied_baseline[k] for k in keys]):
            raise ValueError("Local baseline predictions disagree with recomputed FBCCA trial decisions")
        if args.private_output:
            private.update(zip(keys, method.tolist(), strict=True))
            private_ref.update(zip(keys, ref.tolist(), strict=True))
        ref_metrics.append(metric_vector(ref))
        method_metrics.append(metric_vector(method))
        if index % 10 == 0 or index == 1:
            print(f"Scored {index}/70 participants", file=sys.stderr, flush=True)
    if len(ref_metrics) != 70 or supplied:
        raise ValueError("Incomplete cohort or unexpected trial IDs")
    ref, ref_ba = summarize(ref_metrics, {"name": spec["baseline"], "citation": BASELINE_CITATION}, spec)
    if (ref["correct"] != spec["published_correct"]
            or abs(ref["mean_macro_f1"] - spec["published_mean_macro_f1"]) > spec["anchor_atol"]
            or not np.allclose(ref["ci95_pct"], spec["published_row_ci95_pct"], atol=spec["anchor_atol"], rtol=0)):
        raise ValueError("Recomputed FBCCA disagrees with the frozen historical reference row")
    method, method_ba = summarize(method_metrics, identity, spec)
    differences = 100 * (method_ba - ref_ba)
    result = {
        "schema": SCHEMA, **binding(spec), "participant_count": 70, "trial_count": 11200,
        "chance_pct": 2.5, "reference": ref, "method": method,
        "evaluation": {
            "contract": spec["evaluation_mode"], "test_fold": spec["test_fold"], "folds": 7,
            "test_participants_per_fold": 10, "trials_per_participant": 160,
            "pairing": "Identical verified participant, block and native condition for every comparison.",
            "exposure_evidence": "Training history and weight identity are supplied by the method author. "
                                 "Scoring does not independently establish pretraining or split compliance.",
            "status": "Local run; attribution and review are self-reported.",
        },
        "paired_comparison": {
            "direction": "method minus FBCCA", "metric": "balanced accuracy in percentage points",
            "delta_pp": float(differences.mean()), "ci95_pp": participant_ci(differences, spec["draws"], spec["paired_seed"]),
        },
        "statistics": {k: spec[k] for k in ("metrics", "interval", "draws", "row_seed", "paired_seed")},
        "citation": (f"BCI Report, {spec['benchmark_version']}, {PAGE} (historical row: {spec['reference_release']}, {ROW}). "
                     f"{DATA_CITATION} FBCCA: {BASELINE_CITATION} Candidate: {identity['citation']}"),
        "provenance": {
            "runner": args.runner, "reviewer": args.reviewer, "source_revision": source.REVISION,
            "prediction_source": "local prediction file" if args.predictions else "in-process plug-in",
            "prediction_origin": origin, "input_prediction_file_sha256": input_digest,
            "completed_utc": datetime.now(timezone.utc).isoformat(), "elapsed_seconds": round(time.monotonic() - start, 3),
            "python": platform.python_version(), "numpy": np.__version__, "scipy": scipy.__version__,
            "system": platform.system(), "machine": platform.machine(), "batch_size": args.batch_size,
            "file_sha256": {name: sha(HERE / name) for name in
                            ("runner.py", "reference.py", "fbcca_core.py", "source.py", "protocol.json")},
        },
    }
    if args.private_output:
        if len(private) != 11200:
            raise ValueError("Local prediction IDs must be unique")
        atomic_write(args.private_output, as_json({"schema": PRIVATE_SCHEMA, **binding(spec), "method": identity,
                                                  "prediction_origin": origin,
                                                  "predictions": private, "baseline_predictions": private_ref}))
    if args.table:
        atomic_write(args.table, paper_table(result))
    atomic_write(args.output, as_json(result))
    print(f"{method['name']}: {method['balanced_accuracy_pct']:.4f}%; FBCCA: {ref['balanced_accuracy_pct']:.4f}%; "
          f"paired difference: {differences.mean():+.4f} pp")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    commands = cli.add_subparsers(dest="command", required=True)
    execute = commands.add_parser("run", help="score a complete paired comparison")
    execute.add_argument("--data", required=True, type=Path, help="directory containing pinned BETA MAT files")
    execute.add_argument("--output", required=True, type=Path, help="aggregate result JSON")
    modes = execute.add_mutually_exclusive_group()
    modes.add_argument("--method", help="module:function or example-cca (default)")
    modes.add_argument("--predictions", type=Path, help="rescore a local prediction file with matching protocol and IDs")
    execute.add_argument("--method-name")
    execute.add_argument("--method-version", help="adapter and model revision or checkpoint identifier")
    execute.add_argument("--method-citation", help="credit line for a paper, repository or model")
    execute.add_argument("--training-disclosure", help="method author's account of training and BETA exposure")
    execute.add_argument("--weights-sha256", help="author-supplied checkpoint SHA-256 (if applicable)")
    execute.add_argument("--runner", help="person or team executing this run")
    execute.add_argument("--reviewer", help="person who independently reviewed this run, if applicable")
    execute.add_argument("--batch-size", type=int, default=16)
    execute.add_argument("--table", type=Path, help="optional single-row aggregate CSV")
    execute.add_argument("--private-output", type=Path, help="local class-index predictions by trial ID; keep private")
    args = cli.parse_args()
    try:
        run(args)
    except (OSError, ValueError, KeyError, TypeError, ImportError, AttributeError) as error:
        cli.exit(2, f"Cannot score BETA: {error}\n")
