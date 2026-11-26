"""Deterministic exporter for cvep-thielen2021-20261122.json (Thielen2021 c-VEP, n=30, CC0-1.0)."""
from __future__ import annotations

import hashlib
import json
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import site_rounding as sr

PROJECT = Path(__file__).resolve().parents[2]
RAW = PROJECT / "research/site_round_20261122/raw"
REVIEW = PROJECT / "research/publication_review_20261122"
IN_DIR = REVIEW / "inputs/cvep-thielen2021"
MANIFEST = REVIEW / "cvep-thielen2021-release-manifest.json"
OUT_NAME = "cvep-thielen2021-20261122.json"
OUT_PATHS = [PROJECT / "site/src/data" / OUT_NAME, PROJECT / "site/public/data" / OUT_NAME]


def sha256(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def r_pct1(v: float) -> float:
    return float(sr.store(v, "pct1raw")[0])


def r_num1(v: float) -> float:
    return float(sr.store(v, "num1")[0])


def r_f1(v: float) -> float:
    return float(sr.store(v, "auc3")[0])


def clean_m(m: dict) -> dict:
    out = {
        "balanced_accuracy_pct": r_pct1(m["ba_pct"]),
        "interval_95_pct": [r_pct1(m["ci95_lo_pct"]), r_pct1(m["ci95_hi_pct"])],
        "macro_f1": r_f1(m["macro_f1"]),
        "participants": int(m["participants"]),
    }
    if "derived_itr_bpm" in m:
        out["derived_itr_bpm"] = r_num1(m["derived_itr_bpm"])
    if "regime" in m:
        out["regime"] = m["regime"]
    return out


def main() -> None:
    IN_DIR.mkdir(parents=True, exist_ok=True)
    src = RAW / "cvep-thielen2021-aggregate.json"
    pinned = IN_DIR / "cvep-thielen2021-aggregate.json"
    if src.exists():
        shutil.copy2(src, pinned)
    assert pinned.is_file(), f"Missing pinned input: {pinned}"
    raw = json.loads(pinned.read_text())

    primary = {}
    for k, blk in raw["primary"].items():
        primary[k] = {
            "window_s": float(blk["window_s"]),
            "samples_120hz": int(blk["samples_120hz"]),
            "methods": {m: clean_m(v) for m, v in blk["methods"].items()},
        }

    window_curve = [
        {
            "window_s": float(pt["window_s"]),
            "samples_120hz": int(pt["samples_120hz"]),
            "methods": {m: clean_m(v) for m, v in pt["methods"].items()},
        }
        for pt in raw["window_curve"]
    ]

    cal_curve = [
        {
            "train_blocks": int(pt["train_blocks"]),
            "train_trials_per_person": int(pt["train_trials_per_person"]),
            "train_flash_seconds": float(pt["train_flash_seconds"]),
            "methods": {m: clean_m(v) for m, v in pt["methods"].items()},
        }
        for pt in raw["calibration_curve"]
    ]

    payload = {
        "schema_version": "bci-report-cvep-thielen2021-v1",
        "release_id": "cvep-thielen2021-update-20261122",
        "release_date": "2026-11-22",
        "backend_label": "Local Ubuntu / CPU",
        "dataset": raw["dataset"],
        "itr_note": (
            "Derived Wolpaw ITR (bits/min) is computed from cohort-mean balanced accuracy with 20 classes "
            "and a 0.5 s gaze-shift time; it is not the mean of per-person ITRs."
        ),
        "primary": primary,
        "window_curve": window_curve,
        "calibration_curve": cal_curve,
        "placement": {
            "page": "/topics/code-modulated-vep/",
        },
    }

    text = json.dumps(payload, indent=2, allow_nan=False, ensure_ascii=False) + "\n"
    for p in OUT_PATHS:
        p.write_text(text)

    manifest = {
        "schema_version": "bci-report-release-manifest-v1",
        "release_id": payload["release_id"],
        "release_date": payload["release_date"],
        "payload": {
            "file": OUT_NAME,
            "sha256": sha256(OUT_PATHS[0]),
            "served": [str(p.relative_to(PROJECT)) for p in OUT_PATHS],
            "exporter": "pipeline/publication/export_cvep_thielen2021_20261122.py",
        },
        "inputs": {
            pinned.name: {"path": str(pinned.relative_to(PROJECT)), "sha256": sha256(pinned)},
        },
    }
    MANIFEST.parent.mkdir(parents=True, exist_ok=True)
    MANIFEST.write_text(json.dumps(manifest, indent=2, allow_nan=False) + "\n")
    print(f"Exported {OUT_NAME} (sha256={manifest['payload']['sha256'][:16]}...)")


if __name__ == "__main__":
    main()
