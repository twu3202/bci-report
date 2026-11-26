"""Deterministic exporter for deployment-checks-20261122.json (E10 P300 posture shift + E11 Muse S Athena fault screen).

Governance invariants enforced:
  - D45 / D58: E11 has only 2 participants, so ONLY ONE pooled share across all combined recordings is exported
    (inside documented faults vs. outside documented faults) — zero per-person or per-recording counts or rates.
  - E10 reports both pre-registered arms: 7ch_all10 (n=10, Oz dropped across all 10) and 8ch_intact9 (n=9, Oz kept).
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
RAW_IN = PROJECT / "research/site_round_20261122/raw/e10-e11-aggregate.json"
REVIEW = PROJECT / "research/publication_review_20261122"
PINNED = REVIEW / "inputs/deployment-checks/e10-e11-aggregate.json"
MANIFEST = REVIEW / "deployment-checks-release-manifest.json"
OUT_NAME = "deployment-checks-20261122.json"
OUT_PATHS = [PROJECT / "site/src/data" / OUT_NAME, PROJECT / "site/public/data" / OUT_NAME]


def sha256(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def r_pct1(v: float) -> float:
    return float(sr.store(v, "pct1raw")[0])


def r_pp1(v: float) -> float:
    return float(sr.store(v, "ppr1")[0])


def r_auc3(v: float) -> float:
    return float(sr.store(v, "auc3")[0])


def main() -> None:
    PINNED.parent.mkdir(parents=True, exist_ok=True)
    if RAW_IN.exists():
        shutil.copy2(RAW_IN, PINNED)
    assert PINNED.is_file(), f"Missing pinned input: {PINNED}"
    raw = json.loads(PINNED.read_text())

    e10_arms = {}
    arm_meta = {
        "7ch_all10": {
            "participants": 10,
            "channels": ["Fz", "Cz", "P3", "Pz", "P4", "PO7", "PO8"],
            "note": "All 10 participants on the 7 intact channels common to both postures (Oz dropped because one participant lacked Oz in supine).",
        },
        "8ch_intact9": {
            "participants": 9,
            "channels": ["Fz", "Cz", "P3", "Pz", "P4", "PO7", "PO8", "Oz"],
            "note": "The 9 participants with all 8 channels intact across sitting and supine postures (including occipital Oz).",
        },
    }
    for arm_key, meta in arm_meta.items():
        methods_out = {}
        for mname, m in raw["e10_p300_posture"][arm_key].items():
            methods_out[mname] = {
                "sit_to_sit_ba_pct": r_pct1(m["sit_to_sit_ba"]["mean_pct"]),
                "sup_to_sup_ba_pct": r_pct1(m["sup_to_sup_ba"]["mean_pct"]),
                "sit_to_sup_ba_pct": r_pct1(m["sit_to_sup_ba"]["mean_pct"]),
                "sup_to_sit_ba_pct": r_pct1(m["sup_to_sit_ba"]["mean_pct"]),
                "same_posture_ba_pct": r_pct1(m["same_posture_ba"]["mean_pct"]),
                "same_posture_ci95_pct": [r_pct1(m["same_posture_ba"]["ci95_lo_pct"]), r_pct1(m["same_posture_ba"]["ci95_hi_pct"])],
                "cross_posture_ba_pct": r_pct1(m["cross_posture_ba"]["mean_pct"]),
                "cross_posture_ci95_pct": [r_pct1(m["cross_posture_ba"]["ci95_lo_pct"]), r_pct1(m["cross_posture_ba"]["ci95_hi_pct"])],
                "cross_minus_same_pp": r_pp1(m["cross_minus_same_ba_pp"]["delta"]),
                "cross_minus_same_ci95_pp": [r_pp1(m["cross_minus_same_ba_pp"]["ci95_lo"]), r_pp1(m["cross_minus_same_ba_pp"]["ci95_hi"])],
                "same_posture_auroc": r_auc3(m["same_posture_auroc"]["mean"]),
                "cross_posture_auroc": r_auc3(m["cross_posture_auroc"]["mean"]),
            }
        e10_arms[arm_key] = {**meta, "methods": methods_out}

    e11_raw = raw["e11_muse_fault_screen"]
    e11_out = {
        "dataset": {
            "name": "Muse S Athena Headset-Fault Recordings (v2.1)",
            "zenodo_record": "23744414",
            "doi": "10.5281/zenodo.23744414",
            "licence": "CC BY 4.0",
            "participants": 2,
            "channels": 4,
            "window_s": 2.0,
            "step_s": 1.0,
        },
        "d45_d58_note": (
            "Cohort has two participants (n=2). Per site disclosure policy (D45/D58), only one pooled window share "
            "across all combined recordings is reported; no per-person or per-recording counts or intervals are exported."
        ),
        "rule": e11_raw["screen_rules"],
        "cohort_fact": e11_raw["cohort_fact"],
        "pooled": {
            "inside_documented_faults_flagged": int(e11_raw["pooled_inside_documented_faults"]["flagged_windows"]),
            "inside_documented_faults_total": int(e11_raw["pooled_inside_documented_faults"]["total_windows"]),
            "inside_documented_faults_pct": r_pct1(e11_raw["pooled_inside_documented_faults"]["flagged_pct"]),
            "outside_documented_faults_flagged": int(e11_raw["pooled_outside_documented_faults"]["flagged_windows"]),
            "outside_documented_faults_total": int(e11_raw["pooled_outside_documented_faults"]["total_windows"]),
            "outside_documented_faults_pct": r_pct1(e11_raw["pooled_outside_documented_faults"]["flagged_pct"]),
        },
    }

    payload = {
        "schema_version": "bci-report-deployment-checks-v1",
        "release_id": "deployment-checks-update-20261122",
        "release_date": "2026-11-22",
        "backend_label": raw["backend_label"],
        "e10_p300_posture": {
            "dataset": {
                "name": "P300 Sitting vs. Supine Posture Dataset",
                "zenodo_record": "23851102",
                "doi": "10.5281/zenodo.23851102",
                "licence": "CC BY 4.0",
                "participants_total": 10,
                "task": "Oddball visual P300 target vs. non-target (within-person same-posture vs. cross-posture transfer)",
                "chance_pct": 50.0,
            },
            "arms": e10_arms,
        },
        "e11_muse_fault_screen": e11_out,
        "placement": {
            "e10_page": "/topics/on-the-move/",
            "e10_anchor": "p300-posture-20261122",
            "e11_page": "/topics/data-quality/",
            "e11_anchor": "muse-fault-screen-20261122",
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
            "exporter": "pipeline/publication/export_deployment_checks_20261122.py",
        },
        "inputs": {
            "e10_e11_aggregate": {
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
