"""Deterministic exporter for beta-curves-20261122.json (E2 calibrated companion + E6 window curves + E7 electrode curves).

Pins a read-only copy of e2-e6-e7-aggregate.json under research/publication_review_20261122/inputs/beta-curves/,
applies site_rounding.store() to every printed leaf figure, strips any private paths/hostnames, writes
byte-identical copies to site/src/data/ and site/public/data/, and emits the SHA-pinned release manifest.
"""
from __future__ import annotations

import hashlib
import json
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import site_rounding as sr

PROJECT = Path(__file__).resolve().parents[2]
RAW_IN = PROJECT / "research/site_round_20261122/raw/e2-e6-e7-aggregate.json"
REVIEW = PROJECT / "research/publication_review_20261122"
PINNED = REVIEW / "inputs/beta-curves/e2-e6-e7-aggregate.json"
MANIFEST = REVIEW / "beta-curves-release-manifest.json"
OUT_NAME = "beta-curves-20261122.json"
OUT_PATHS = [PROJECT / "site/src/data" / OUT_NAME, PROJECT / "site/public/data" / OUT_NAME]


def sha256(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def r_pct1(v: float) -> float:
    return float(sr.store(v, "pct1raw")[0])


def r_pp1(v: float) -> float:
    return float(sr.store(v, "ppr1")[0])


def r_num1(v: float) -> float:
    return float(sr.store(v, "num1")[0])


def r_f1(v: float) -> float:
    return float(sr.store(v, "auc3")[0])


def clean_method_block(m: dict) -> dict:
    out = {
        "balanced_accuracy_pct": r_pct1(m["ba_pct"]),
        "interval_95_pct": [r_pct1(m["ci95_lo_pct"]), r_pct1(m["ci95_hi_pct"])],
    }
    if "macro_f1" in m:
        out["macro_f1"] = r_f1(m["macro_f1"])
    if "derived_itr_bpm" in m:
        out["derived_itr_bpm"] = r_num1(m["derived_itr_bpm"])
    elif "derived_itr_bpm_gaze05s" in m:
        out["derived_itr_bpm"] = r_num1(m["derived_itr_bpm_gaze05s"])
    return out


def clean_contrast(c: dict) -> dict:
    return {
        "mean_pp": r_pp1(c["mean_pp"]),
        "interval_95_pp": [r_pp1(c["ci95_lo_pp"]), r_pp1(c["ci95_hi_pp"])],
        "bonferroni_m": int(c["bonf_m"]),
        "bonferroni_interval_pp": [r_pp1(c["bonf_lo_pp"]), r_pp1(c["bonf_hi_pp"])],
        "participants": int(c["n"]),
    }


def main() -> None:
    PINNED.parent.mkdir(parents=True, exist_ok=True)
    if RAW_IN.exists():
        shutil.copy2(RAW_IN, PINNED)
    assert PINNED.is_file(), f"Missing pinned input: {PINNED}"
    raw = json.loads(PINNED.read_text())

    # E2: Group vs Calibrated (2.0 s) on beta-8ch & beta-4ch
    e2_summary = {}
    for pk in ("beta-8ch", "beta-4ch"):
        grp = raw["e2_core_group"][pk]
        cal = raw["e2_calibrated_within_person"][pk]
        e2_summary[pk] = {
            "participants": 70,
            "chance_pct": 2.5,
            "window_s": 2.0,
            "group_cross_subject": {k: clean_method_block(v) for k, v in grp["methods"].items()},
            "calibrated_within_person_4fold_lobo": {k: clean_method_block(v) for k, v in cal.items()},
            "contrasts": {k: clean_contrast(v) for k, v in grp["contrasts"].items()},
        }

    # E6: Window-length curves (0.50 -> 2.00 s) on beta-8ch & beta-4ch
    e6_curves = {}
    for pk in ("beta-8ch", "beta-4ch"):
        e6_curves[pk] = [
            {
                "window_s": float(pt["window_seconds"]),
                "samples_250hz": int(round(float(pt["window_seconds"]) * 250)),
                "methods": {k: clean_method_block(v) for k, v in pt["methods"].items()},
            }
            for pt in raw["e6_window_curves"][pk]
        ]

    # E7: Nested electrode-count curves (8 -> 1 ch at 2.0 s)
    e7_curve = [
        {
            "channels": int(pt["n_channels"]),
            "channel_names": list(pt["channels"]),
            "methods": {k: clean_method_block(v) for k, v in pt["methods"].items()},
        }
        for pt in raw["e7_electrode_curves"]
    ]

    payload = {
        "schema_version": "bci-report-beta-curves-v1",
        "release_id": "beta-curves-update-20261122",
        "release_date": "2026-11-22",
        "dataset": {
            "name": "BETA SSVEP (Liu et al. 2020)",
            "participants": 70,
            "classes": 40,
            "chance_pct": 2.5,
            "sampling_rate_hz": 250,
            "gaze_shift_s_for_itr": 0.5,
        },
        "backend_label": raw["backend_label"],
        "itr_note": raw["itr_note"],
        "regime_note": (
            "Group eTRCA and Group TDCA are evaluated under the exact core-matrix 5-fold cross-subject protocol "
            "(56 training subjects, 14 held-out test subjects per fold, zero personal calibration). "
            "Calibrated eTRCA and Calibrated TDCA are evaluated within-person via 4-fold leave-one-block-out CV "
            "(3 blocks train, 1 block test per participant) and are shown strictly in their own calibrated companion regime."
        ),
        "e2_group_vs_calibrated": e2_summary,
        "e6_window_curves": e6_curves,
        "e7_electrode_curves": e7_curve,
        "placement": {
            "pages": ["/protocols/beta-8ch/", "/topics/fewer-electrodes/"],
            "anchor": "beta-curves-20261122",
        },
    }

    text = json.dumps(payload, indent=2, allow_nan=False, ensure_ascii=False) + "\n"
    for p in OUT_PATHS:
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)

    manifest = {
        "schema_version": "bci-report-release-manifest-v1",
        "release_id": payload["release_id"],
        "release_date": payload["release_date"],
        "payload": {
            "file": OUT_NAME,
            "sha256": sha256(OUT_PATHS[0]),
            "served": [str(p.relative_to(PROJECT)) for p in OUT_PATHS],
            "exporter": "pipeline/publication/export_beta_curves_20261122.py",
        },
        "inputs": {
            "e2_e6_e7_aggregate": {
                "path": str(PINNED.relative_to(PROJECT)),
                "sha256": sha256(PINNED),
            }
        },
    }
    MANIFEST.parent.mkdir(parents=True, exist_ok=True)
    MANIFEST.write_text(json.dumps(manifest, indent=2, allow_nan=False) + "\n")
    print(f"Exported {OUT_NAME} (sha256={manifest['payload']['sha256'][:16]}...)")


if __name__ == "__main__":
    main()
