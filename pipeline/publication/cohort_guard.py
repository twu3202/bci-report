"""Statistical-unit / cohort-size privacy guard for newly exported aggregate payloads.

Prevents single-participant (n == 1) or unknown-cohort decoding scores from entering
public aggregate exports, including nested sub-analyses inside a multi-participant
parent object (see research/site_release_20261201/privacy/).
"""
from __future__ import annotations

from typing import Any, Iterable

COUNT_KEYS = (
    'n_participants',
    'participants',
    'people',
    'n_people',
    'n_subjects',
    'n_patients',
    'n_unique_patients',
    'n_unique_participants',
    'cohort_size',
    'n_users',
)

COUNT_PREFIXES = (
    'n_participants_',
    'n_subjects_',
    'n_patients_',
)

SCORE_KEY_HINTS = (
    'balanced_accuracy',
    'accuracy',
    'acc_pct',
    'score_pct',
    'mean_pct',
    'auroc',
    'auc',
    'f1',
    'kappa',
    'itr',
    'delta_pp',
    'pearson_r',
    'r_attended',
    'r_distractor',
    'mean_r',
)

# Container keys whose children are metadata/provenance rather than scored analyses.
METADATA_KEYS = {
    'correction',
    'meta',
    'metadata',
    'provenance',
    'credits',
    'rights',
    'citation',
    'citations',
    'license',
    'licence',
    'manifest',
    'inputs',
    'inputs_sha256',
    'parameters',
    'schema',
    'links',
    'sources',
}


def _is_numeric(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _has_score_leaf(node: dict[str, Any]) -> bool:
    for key, val in node.items():
        low = key.lower()
        if any(hint in low for hint in SCORE_KEY_HINTS):
            if _is_numeric(val):
                return True
            if isinstance(val, list) and val and all(_is_numeric(x) for x in val):
                return True
    return False


def _direct_counts(node: dict[str, Any]) -> list[tuple[str, Any]]:
    """Return all (key, value) pairs for explicit cohort-count keys on `node`."""
    out: list[tuple[str, Any]] = []
    for key, val in node.items():
        if key in COUNT_KEYS or any(key.startswith(p) for p in COUNT_PREFIXES):
            out.append((key, val))
    return out


def _is_valid_int_count(value: Any, min_cohort: int) -> bool:
    return type(value) is int and value >= min_cohort


def find_cohort_violations(
    doc: Any,
    *,
    min_cohort: int = 2,
    allowed_single_paths: Iterable[str] = (),
    require_explicit_subanalysis_count: bool = False,
) -> list[dict[str, Any]]:
    """Scan a JSON-like payload for single-participant or unknown-cohort score blocks.

    Rules enforced:
    1. Every object carrying an explicit cohort-count key (n_participants, people, ...)
       must have an exact integer value >= `min_cohort`, unless its JSON path matches
       `allowed_single_paths` (for explicitly disclosed single-case corpora).
    2. Every object carrying numeric score fields must either declare its own valid
       integer cohort count (when `require_explicit_subanalysis_count=True`) or inherit
       a verified integer cohort count >= `min_cohort` from an enclosing scope, and
       may NEVER override it with 1, 0, None, or a non-integer value.
    """
    allowed = tuple(allowed_single_paths)
    violations: list[dict[str, Any]] = []

    def is_allowed(path: str) -> bool:
        return any(path == p or path.startswith(p + '.') or path.startswith(p + '[') for p in allowed)

    def walk(obj: Any, path: str, inherited_count: int | None) -> None:
        if isinstance(obj, list):
            for idx, item in enumerate(obj):
                walk(item, f'{path}[{idx}]', inherited_count)
            return
        if not isinstance(obj, dict):
            return

        counts = _direct_counts(obj)
        found = bool(counts)
        current_count = inherited_count

        if found:
            valid_vals: list[int] = []
            any_bad = False
            for key, raw in counts:
                if _is_valid_int_count(raw, min_cohort):
                    valid_vals.append(raw)
                elif type(raw) is int and raw == 1 and is_allowed(path):
                    valid_vals.append(1)
                elif type(raw) is int and raw < min_cohort:
                    violations.append({
                        'path': f'{path}.{key}',
                        'rule': 'single-or-too-small-cohort',
                        'value': raw,
                        'min_cohort': min_cohort,
                    })
                    any_bad = True
                else:
                    violations.append({
                        'path': f'{path}.{key}',
                        'rule': 'unknown-or-non-integer-cohort',
                        'value': raw,
                        'min_cohort': min_cohort,
                    })
                    any_bad = True
            current_count = min(valid_vals) if (valid_vals and not any_bad) else None

        if _has_score_leaf(obj) and not is_allowed(path):
            if require_explicit_subanalysis_count and not found:
                violations.append({
                    'path': path,
                    'rule': 'missing-explicit-cohort-count',
                    'value': None,
                    'min_cohort': min_cohort,
                })
            elif current_count is None:
                if not found:
                    violations.append({
                        'path': path,
                        'rule': 'unknown-cohort-count',
                        'value': None,
                        'min_cohort': min_cohort,
                    })

        for k, v in obj.items():
            if k in METADATA_KEYS:
                continue
            walk(v, f'{path}.{k}', current_count)

    walk(doc, '$', None)
    return violations


def assert_valid_cohorts(
    doc: Any,
    *,
    label: str = 'payload',
    min_cohort: int = 2,
    allowed_single_paths: Iterable[str] = (),
    require_explicit_subanalysis_count: bool = False,
) -> None:
    """Raise AssertionError if `doc` violates cohort-size privacy rules."""
    violations = find_cohort_violations(
        doc,
        min_cohort=min_cohort,
        allowed_single_paths=allowed_single_paths,
        require_explicit_subanalysis_count=require_explicit_subanalysis_count,
    )
    if violations:
        details = '; '.join(f"{v['path']} ({v['rule']}: {v['value']!r})" for v in violations[:10])
        raise AssertionError(f'{label}: cohort-size privacy guard failed — {details}')
