"""Match predictions on fixed trials and resample participants as paired units."""

from collections import Counter
import math
import random
from statistics import fmean, quantiles

from .protocol import by_participant, identifier, prediction_map, provenance, require


def participant_scores(groups, predictions):
    scores = []
    for rows in groups.values():
        counts = Counter(row.label for row in rows)
        correct = Counter(row.label for row in rows if predictions[row.id] == row.label)
        scores.append(100 * fmean(correct[label] / count for label, count in counts.items()))
    return scores


def compare(protocol, arms, contrasts, *, draws=20000, seed=20261130, score_labeled_only=False):
    require(type(draws) is int and draws >= 40, "Use at least 40 bootstrap draws")
    scored = [w for w in protocol.windows if w.label is not None]
    require(score_labeled_only or len(scored) == len(protocol.windows), "Comparison needs a label for every window")
    require(scored, "Comparison needs at least one labeled window")
    require(isinstance(arms, dict) and len(arms) >= 2, "At least two prediction arms are required")
    require(isinstance(contrasts, dict) and contrasts, "At least one paired contrast is required")
    window_ids = {w.id for w in protocol.windows}
    groups = by_participant(scored)
    values = {}
    for name, predictions in arms.items():
        require(identifier(name), "Arm names must be nonempty strings")
        prediction_map(protocol, predictions, name=name)
        values[name] = participant_scores(groups, predictions)
    effects = {}
    for name, weights in contrasts.items():
        require(identifier(name) and isinstance(weights, dict), "Contrast needs a name and arm weights")
        require(len(weights) >= 2 and weights.keys() <= values.keys(), f"{name}: use at least two known arms")
        require(all(type(v) in (int, float) and math.isfinite(v) and v != 0 for v in weights.values()),
                f"{name}: weights must be finite nonzero numbers")
        require(math.isclose(math.fsum(weights.values()), 0, abs_tol=1e-12), f"{name}: contrast weights must sum to zero")
        effects[name] = [math.fsum(weight * values[arm][i] for arm, weight in weights.items())
                         for i in range(len(groups))]
    sampling = {name: [] for name in effects}
    rng = random.Random(seed)
    count = len(groups)
    # Reuse the same draw across every contrast. Store only aggregate draws.
    for _ in range(draws):
        indices = [rng.randrange(count) for _ in groups]
        for name, effect in effects.items():
            sampling[name].append(fmean(effect[i] for i in indices))
    intervals = {name: quantiles(samples, n=40, method="inclusive") for name, samples in sampling.items()}
    coverage = [len({w.label for w in rows}) for rows in groups.values()]
    return {
        "schema": "bci-report.paired-comparison/v1",
        **provenance(protocol),
        "participants": len({w.participant for w in protocol.windows}),
        "windows": len(window_ids),
        "scored_participants": len(groups),
        "scored_windows": len(scored),
        "score_labeled_only": score_labeled_only,
        "observed_classes_per_participant_range": [min(coverage), max(coverage)],
        "metric": "Mean participant balanced accuracy over each participant's observed classes",
        "arm_accuracy_percent": {name: fmean(scores) for name, scores in values.items()},
        "contrasts_percentage_points": {
            name: {"weights": contrasts[name], "mean": fmean(effect),
                   "interval_95": [intervals[name][0], intervals[name][-1]]}
            for name, effect in effects.items()
        },
        "resampling": {"unit": "participant", "draws": draws, "seed": seed, "interval": "pointwise percentile"},
    }
