"""Run and cite a paired five-fold evaluation on PhysioNet EEGMAT."""

import argparse
import csv
from datetime import datetime, timezone
import hashlib
import importlib
from importlib.metadata import version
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
import sklearn
from threadpoolctl import threadpool_limits

from . import reference, source

HERE = Path(__file__).parent
PROTOCOL_SHA256 = "8c00dda506f0bfbe96e755359042bc089dc5691527a6ae38f41936ba6776219c"
PRIVATE_SCHEMA = "bci-report-eegmat-private-predictions-v1"
SCHEMA = "bci-report-eegmat-paired-result-v1"
PAGE = "https://bci.report/protocols/arithmetic-rest/"
ROW = "https://bci.report/data/arithmetic-rest-results.csv"
EXAMPLE = "https://bci.report/data/core-matrix-20261106-arithmetic-rest.csv"
DATA_CITATION = ("Zyma I, Seleznov I, Popov A, Chernykh M, Shpenkov O. EEG During Mental Arithmetic Tasks, "
                 "PhysioNet 1.0.0, doi:10.13026/C2JQ1P, Open Data Commons Attribution License 1.0. "
                 "Zyma et al. (2019), doi:10.3390/data4010014. Pollard et al. (2026), "
                 "doi:10.1038/s44360-026-00096-z.")


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def protocol():
    path = HERE / "protocol.json"
    if sha(path) != PROTOCOL_SHA256:
        raise ValueError("Protocol digest mismatch. Restore protocol.json from the package.")
    spec = json.loads(path.read_text())
    if (tuple(spec["channels"]) != source.CHANNELS or spec["source_revision"] != source.REVISION
            or spec["source_manifest_sha256"] != source.SOURCE_MANIFEST_SHA256):
        raise ValueError("Dataset loader does not match the frozen protocol")
    return spec


def binding(spec):
    return {
        "benchmark_version": spec["benchmark_version"],
        "protocol_id": spec["protocol_id"],
        "protocol_sha256": PROTOCOL_SHA256,
        "source_manifest_sha256": source.SOURCE_MANIFEST_SHA256,
        "split_sha256": spec["historical_split_sha256"],
        "epochs250_npy_sha256": spec["historical_epochs250_npy_sha256"],
    }


def check_classes(predicted, count):
    values = np.asarray(predicted)
    if values.shape != (count,) or values.dtype.kind not in "iu" or np.any((values < 0) | (values > 1)):
        raise ValueError("Predict must return one integer (0 or 1) per window")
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
        raise ValueError("Prediction file must contain exactly 2160 distinct trial IDs")
    expected_ids = set(source.trial_ids())
    baseline = data.get("baseline_predictions")
    for entries in ([table] if baseline is None else [table, baseline]):
        if not isinstance(entries, dict) or entries.keys() != expected_ids:
            raise ValueError("Missing or mismatched trial ID in prediction file")
        if any(type(value) is not int or not 0 <= value < 2 for value in entries.values()):
            raise ValueError("Private predictions must be integer class indices (0..1)")
    info = data["method"]
    for key in ("name", "version", "citation", "implementation_sha256", "training_disclosure"):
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
    if args.method in (None, "example-ts-lr"):
        module, attr = __package__ + ".example_ts_lr", "fit"
    else:
        module, sep, attr = args.method.partition(":")
        if not sep or not module or not attr:
            raise ValueError("Use --method module:function or --method example-ts-lr")
    function = getattr(importlib.import_module(module), attr)
    if not callable(function):
        raise ValueError("Method entry point must be callable")
    path = inspect.getsourcefile(function)
    if path is None:
        raise ValueError("Provide a Python adapter for the decoder so its source can be hashed")
    if Path(path).resolve() == (HERE / "example_ts_lr.py").resolve():
        if function.__name__ != "fit" or has_method_overrides(args):
            raise ValueError("Built-in TS+LR has a fixed entry point and identity.")
        identity = {"name": "TS+LR", "version": "eegmat-ts-lr-v1",
                    "citation": f"BCI Report, E5/P2 TS+LR, pyRiemann {version('pyriemann')}, {EXAMPLE}",
                    "training_disclosure": "OAS, 4–40 Hz, tangent space and logistic regression fitted "
                                           "on the training people in each fold. No external weights.",
                    "weights_sha256": None}
    else:
        if not all(v and v.strip() for v in (args.method_name, args.method_version, args.method_citation,
                                              args.training_disclosure)):
            raise ValueError("Supply --method-name, --method-version, --method-citation and --training-disclosure")
        check_weights(args.weights_sha256)
        identity = {"name": args.method_name, "version": args.method_version, "citation": args.method_citation,
                    "training_disclosure": args.training_disclosure, "weights_sha256": args.weights_sha256}
    return function, {**identity, "implementation_sha256": sha(path)}


def candidate(windows, labels, folds, plugin, batch_size, rng):
    proposal = np.empty(len(labels), dtype=np.int64)
    for f in range(5):
        # Boolean and integer indexing both make isolated copies. The decoder sees
        # neither a view onto the parent cohort nor the order of held recordings.
        train = folds != f
        x, y = windows[train], labels[train]
        x.flags.writeable = y.flags.writeable = False
        predict = plugin(x, y, channels=source.CHANNELS, sample_rate=250, seed=20260919)
        if not callable(predict):
            raise ValueError("fit must return a callable predict(windows)")
        order = rng.permutation(np.flatnonzero(~train))
        for start in range(0, len(order), batch_size):
            chunk = order[start:start+batch_size]
            batch = windows[chunk]
            batch.flags.writeable = False
            proposal[chunk] = check_classes(predict(batch), len(chunk))
        del predict, x, y
        print(f"Scored held fold {f+1}/5", file=sys.stderr, flush=True)
    return proposal


def metric_vector(predicted):
    target = np.repeat([0, 1], 30)
    confusion = np.bincount(2 * target + check_classes(predicted, 60), minlength=4).reshape(2, 2)
    matched = confusion.diagonal()
    macro_f1 = (2 * matched / (30 + confusion.sum(axis=0))).mean()
    return int(matched.sum()), float(macro_f1)


def participant_ci(values, draws, seed):
    rng = np.random.default_rng(seed)
    indices = rng.integers(0, len(values), size=(draws, len(values)))
    return np.quantile(values[indices].mean(axis=1), [.025, .975]).tolist()


def summarize(metrics, identity, spec):
    if len(metrics) != spec["participants"]:
        raise ValueError("Missing participants")
    correct, f1 = np.asarray(metrics).T
    by_person = correct / 60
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
        raise ValueError("Write benchmark outputs outside the EEGMAT recording directory")
    for path, suffix in ((args.output, ".json"), (args.private_output, ".json"), (args.table, ".csv")):
        if path and path.resolve().suffix.lower() != suffix:
            raise ValueError(f"Use a {suffix} extension for {path.name}")
    protected = {HERE.resolve() / name for name in ("protocol.json", "example_aggregate.json")}
    if protected.intersection(outputs):
        raise ValueError("The scorer's protocol and source manifest are input files")
    if not 1 <= args.batch_size <= 480:
        raise ValueError("Batch size must be in 1..480")
    if args.predictions:
        if has_method_overrides(args):
            raise ValueError("Imported predictions carry their own method identity")
        identity, supplied, supplied_baseline, origin, input_digest = read_predictions(args.predictions, spec)
        plugin = None
    else:
        plugin, identity = load_plugin(args)
        supplied = supplied_baseline = None
        origin = {"generator": args.runner, "entry_point": args.method or "example-ts-lr"}
        input_digest = None
    start = time.monotonic()
    windows, labels, subjects = source.load(args.data)
    if source.npy_hash(windows) != spec["historical_epochs250_npy_sha256"]:
        raise ValueError("Canonical windows differ from the 250 Hz benchmark. Check the pinned dependencies.")
    folds = source.split(subjects, spec)
    with threadpool_limits(limits=1, user_api="blas"):
        baseline = reference.predict(reference.features(windows), labels, folds)
        ref_metrics = [metric_vector(row) for row in baseline.reshape(36, 60)]
        ref, ref_ba = summarize(ref_metrics, {"name": spec["baseline"], "citation": ROW}, spec)
        if (ref["correct"] != spec["published_correct"]
                or abs(ref["mean_macro_f1"] - spec["published_mean_macro_f1"]) > spec["anchor_atol"]
                or not np.allclose(ref["ci95_pct"], spec["published_row_ci95_pct"], atol=spec["anchor_atol"], rtol=0)):
            raise ValueError("Recomputed Spectral ridge disagrees with the frozen reference row")
        keys = list(source.trial_ids())
        if supplied_baseline is not None and not np.array_equal(baseline, [supplied_baseline[k] for k in keys]):
            raise ValueError("Imported reference predictions disagree with recomputed Spectral ridge")
        if supplied is None:
            predictions = candidate(windows, labels, folds, plugin, args.batch_size, np.random.default_rng())
        else:
            predictions = np.array([supplied[key] for key in keys])
    method_metrics = [metric_vector(row) for row in predictions.reshape(36, 60)]
    method, method_ba = summarize(method_metrics, identity, spec)
    differences = 100 * (method_ba - ref_ba)
    result = {
        "schema": SCHEMA, **binding(spec), "participant_count": 36, "trial_count": 2160,
        "chance_pct": 50.0, "reference": ref, "method": method,
        "evaluation": {
            "contract": spec["evaluation_mode"], "test_fold": spec["test_fold"], "folds": 5,
            "test_participants_per_fold": spec["test_participants_per_fold"], "trials_per_participant": 60,
            "pairing": "Identical verified participant, recording and two-second window.",
            "shared_input": spec["shared_input"], "baseline_recipe": spec["baseline_recipe"],
            "exposure_evidence": "Training history, weight identity and split compliance require method review.",
            "status": "Local run. Attribution and review are self-reported.",
        },
        "paired_comparison": {
            "direction": "method minus Spectral ridge", "metric": "balanced accuracy in percentage points",
            "delta_pp": float(differences.mean()), "ci95_pp": participant_ci(differences, spec["draws"], spec["paired_seed"]),
        },
        "statistics": {k: spec[k] for k in ("metrics", "interval", "draws", "row_seed", "paired_seed")},
        "citation": (f"BCI Report, {spec['benchmark_version']}, {PAGE} (historical rows: "
                     f"{spec['reference_release']}, {ROW}). {DATA_CITATION} Candidate: {identity['citation']}"),
        "provenance": {
            "runner": args.runner, "reviewer": args.reviewer, "source_revision": source.REVISION,
            "prediction_source": "local prediction file" if args.predictions else "in-process plug-in",
            "prediction_origin": origin, "input_prediction_file_sha256": input_digest,
            "completed_utc": datetime.now(timezone.utc).isoformat(), "elapsed_seconds": round(time.monotonic() - start, 3),
            "python": platform.python_version(), "numpy": np.__version__, "scipy": scipy.__version__,
            "scikit_learn": sklearn.__version__,
            "pyriemann": version("pyriemann") if "pyriemann" in sys.modules else None,
            "system": platform.system(), "machine": platform.machine(), "batch_size": args.batch_size if plugin else None,
            "file_sha256": {name: sha(HERE / name) for name in ("runner.py", "reference.py", "source.py", "protocol.json")},
        },
    }
    if args.private_output:
        private = dict(zip(keys, predictions.tolist(), strict=True))
        private_ref = dict(zip(keys, baseline.tolist(), strict=True))
        if len(private) != 2160:
            raise ValueError("Local prediction IDs must be unique")
        atomic_write(args.private_output, as_json({"schema": PRIVATE_SCHEMA, **binding(spec), "method": identity,
                                                  "prediction_origin": origin,
                                                  "predictions": private, "baseline_predictions": private_ref}))
    if args.table:
        atomic_write(args.table, paper_table(result))
    atomic_write(args.output, as_json(result))
    print(f"{method['name']}: {method['balanced_accuracy_pct']:.4f}%, Spectral ridge: {ref['balanced_accuracy_pct']:.4f}%, "
          f"paired difference: {differences.mean():+.4f} pp")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    commands = cli.add_subparsers(dest="command", required=True)
    execute = commands.add_parser("run", help="score a complete paired comparison")
    execute.add_argument("--data", required=True, type=Path, help="directory containing pinned EEGMAT EDF files")
    execute.add_argument("--output", required=True, type=Path, help="aggregate result JSON")
    modes = execute.add_mutually_exclusive_group()
    modes.add_argument("--method", help="module:function or example-ts-lr (default)")
    modes.add_argument("--predictions", type=Path, help="rescore a local prediction file with matching protocol and IDs")
    execute.add_argument("--method-name")
    execute.add_argument("--method-version", help="adapter and model revision or checkpoint identifier")
    execute.add_argument("--method-citation", help="credit line for a paper, repository or model")
    execute.add_argument("--training-disclosure", help="method author's account of training and EEGMAT exposure")
    execute.add_argument("--weights-sha256", help="author-supplied checkpoint SHA-256 (if applicable)")
    execute.add_argument("--runner", help="person or team executing this run")
    execute.add_argument("--reviewer", help="person who independently reviewed this run, if applicable")
    execute.add_argument("--batch-size", type=int, default=120)
    execute.add_argument("--table", type=Path, help="optional single-row aggregate CSV")
    execute.add_argument("--private-output", type=Path, help="local class-index predictions by trial ID; keep private")
    args = cli.parse_args()
    try:
        run(args)
    except (OSError, ValueError, KeyError, TypeError, ImportError, AttributeError) as error:
        cli.exit(2, f"Cannot score EEGMAT: {error}\n")
