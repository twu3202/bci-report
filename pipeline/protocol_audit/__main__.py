"""Run offline protocol audits and paired comparisons from JSON manifests."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

from .compare import compare
from .protocol import (
    REPLAY_ORDERS, audit, check_frozen_invariance, check_predictions, check_trace, load_protocol,
    load_schedule, provenance, replay_order, require, schedule_manifest,
)


TRACE_FAILURES = (
    "missing_steps", "extra_steps", "order_mismatches", "reset_mismatches", "update_order_mismatches",
    "duplicate_ids", "unexpected_ids", "missing_ids", "missing_trace_predictions", "prediction_mismatches",
)


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, f"Duplicate JSON key {key!r}")
        result[key] = value
    return result


def read(path):
    raw = path.read_bytes()
    return json.loads(raw, object_pairs_hook=unique_object), sha256(raw).hexdigest()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    visibility = commands.add_parser("audit", help="Summarize declared visibility and recording order")
    visibility.add_argument("protocol", type=Path)
    visibility.add_argument("--fail-on-lookahead", action="store_true")
    visibility.add_argument("--trace", type=Path, help="Compare an observed replay trace to its declared protocol")
    visibility.add_argument("--predictions", type=Path, help="Cross-check window-ID predictions with --trace")
    trace_order = visibility.add_mutually_exclusive_group()
    trace_order.add_argument("--trace-order", choices=REPLAY_ORDERS, default="onset")
    trace_order.add_argument("--schedule", type=Path, help="Use explicit window IDs and resets from a schedule JSON")
    visibility.add_argument("--seed", type=int, default=20261130)
    sequence = commands.add_parser("schedule", help="Emit window IDs and reset events for an offline replay")
    sequence.add_argument("protocol", type=Path)
    sched_order = sequence.add_mutually_exclusive_group()
    sched_order.add_argument("--order", choices=REPLAY_ORDERS, default="onset")
    sched_order.add_argument("--schedule", type=Path, help="Validate and emit an external schedule JSON")
    sequence.add_argument("--seed", type=int, default=20261130)
    paired = commands.add_parser("compare", help="Compute participant-paired contrasts on identical windows")
    paired.add_argument("protocol", type=Path)
    paired.add_argument("plan", type=Path)
    paired.add_argument("--draws", type=int, default=20000)
    paired.add_argument("--seed", type=int, default=20261130)
    paired.add_argument("--score-labeled-only", action="store_true",
                        help="Score labeled windows while requiring predictions for every window")
    frozen = commands.add_parser("frozen-check", help="Check frozen predictions across replay orders by window ID")
    frozen.add_argument("protocol", type=Path)
    frozen.add_argument("first", type=Path)
    frozen.add_argument("second", type=Path)
    args = parser.parse_args(argv)
    try:
        document, protocol_hash = read(args.protocol)
        protocol = load_protocol(document)
        hashes = {"protocol": protocol_hash}
        status = 0
        schedule = None
        if getattr(args, "schedule", None):
            schedule_doc, hashes["replay_schedule"] = read(args.schedule)
            schedule = load_schedule(protocol, schedule_doc, protocol_sha256=protocol_hash)
        if args.command == "audit":
            require(args.predictions is None or args.trace is not None, "--predictions requires --trace")
            result = audit(protocol)
            if args.trace or schedule is not None:
                order_name = "external" if schedule is not None else args.trace_order
                declared = schedule_manifest(protocol, order_name, seed=args.seed, schedule=schedule)
                result["schedule"] = {key: value for key, value in declared.items() if key != "steps"}
                resets = [step["reset_before"] for step in declared["steps"]]
                result["schedule"].update(windows=len(resets), expected_resets=None if None in resets else sum(resets))
            samples = result["sample_visibility"]
            if args.fail_on_lookahead and (
                samples["declared_read_after_decision"] or samples["declared_window_after_decision"]
            ):
                status = 2
            if args.trace:
                trace, hashes["replay_trace"] = read(args.trace)
                order = None if schedule is not None else replay_order(protocol, order_name, seed=args.seed)
                checked = check_trace(protocol, order, trace, schedule=schedule)
                if args.predictions:
                    predictions, hashes["predictions"] = read(args.predictions)
                    checked.update(check_predictions(protocol, trace, predictions))
                result["trace"] = {**checked, "order": order_name, "seed": declared["seed"]}
                if any(checked.get(key) for key in TRACE_FAILURES):
                    status = 2
        elif args.command == "schedule":
            order_name = "external" if schedule is not None else args.order
            result = schedule_manifest(protocol, order_name, seed=args.seed, schedule=schedule)
        elif args.command == "frozen-check":
            first, hashes["first_predictions"] = read(args.first)
            second, hashes["second_predictions"] = read(args.second)
            result = {"schema": "bci-report.frozen-check/v1", **provenance(protocol),
                      **check_frozen_invariance(protocol, first, second)}
            if result["prediction_mismatches"]:
                status = 2
        else:
            plan, hashes["comparison_plan"] = read(args.plan)
            require(isinstance(plan, dict), "Comparison plan must be an object")
            result = compare(protocol, plan.get("arms"), plan.get("contrasts"), draws=args.draws, seed=args.seed,
                             score_labeled_only=args.score_labeled_only)
        print(json.dumps({**result, "input_sha256": hashes}, indent=2, allow_nan=False))
        return status
    except (OSError, ValueError, OverflowError) as exc:
        print(f"protocol audit: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
