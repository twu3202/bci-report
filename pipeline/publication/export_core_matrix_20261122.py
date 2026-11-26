"""Deterministic exporter for core-matrix-20261122.json and its 8 per-protocol CSVs.

Integrates:
  - E1: All 17 previously not_run cells in the 14 x 8 core matrix (not_run: 17 -> 0)
  - E2: Group (cross-subject) eTRCA and TDCA on beta-8ch & beta-4ch
  - E8: 3-seed means + D46 pooled between-seed SD for EEGNet, ShallowFBCSPNet, Deep4Net (7 accuracy protocols)
  - E9: 6 modern supervised architectures from braindecode==2.0.0 (3-seed means + D46 pooled between-seed SD)
"""
from __future__ import annotations

import csv
import hashlib
import io
import json
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import site_rounding as sr

PROJECT = Path(__file__).resolve().parents[2]
RAW = PROJECT / "research/site_round_20261122/raw"
REVIEW = PROJECT / "research/publication_review_20261122"
IN_DIR = REVIEW / "inputs/core-matrix"
MANIFEST = REVIEW / "core-matrix-release-manifest.json"
OUT_NAME = "core-matrix-20261122.json"
OUT_PATHS = [PROJECT / "site/src/data" / OUT_NAME, PROJECT / "site/public/data" / OUT_NAME]

TRACKS_META = {
    "mi-rest": {"subjects": 10, "channels": 15, "chance_pct": 50.0},
    "arithmetic-rest": {"subjects": 36, "channels": 19, "chance_pct": 50.0},
    "p300-target": {"subjects": 21, "channels": 19, "chance_pct": 50.0},
    "semantic-target": {"subjects": 30, "channels": 26, "chance_pct": 50.0},
    "sleep-scalp": {"subjects": 19, "channels": 17, "chance_pct": 20.0},
    "beta-8ch": {"subjects": 70, "channels": 8, "chance_pct": 2.5},
    "beta-4ch": {"subjects": 70, "channels": 4, "chance_pct": 2.5},
    "idle": {"subjects": 4, "channels": 17, "chance_pct": None},
}

METHOD_META = {
    "spectral-ridge": ("Spectral ridge", "classical", "BSD-3 / scikit-learn"),
    "temporal-ridge": ("Temporal ridge", "classical", "BSD-3 / scikit-learn"),
    "ts-lr": ("TS+LR", "classical", "BSD-3 / pyRiemann + scikit-learn"),
    "mdm": ("MDM", "classical", "BSD-3 / pyRiemann"),
    "xdawn-lda": ("xDAWN+LDA", "classical", "BSD-3 / pyRiemann + scikit-learn"),
    "xdawncov-ts-lr": ("XDAWNCov+TS+LR", "classical", "BSD-3 / pyRiemann + scikit-learn"),
    "etrca": ("Group eTRCA", "classical", "Reference implementation (Nakanishi et al. 2018)"),
    "tdca": ("Group TDCA", "classical", "Reference implementation (Liu et al. 2021)"),
    "eegnet": ("EEGNet (3-seed)", "small", "BSD-3 / braindecode"),
    "shallowfbcspnet": ("ShallowFBCSPNet (3-seed)", "small", "BSD-3 / braindecode"),
    "deep4net": ("Deep4Net (3-seed)", "small", "BSD-3 / braindecode"),
    "eegnex": ("EEGNeX", "small", "BSD-3 / braindecode 2.0.0"),
    "atcnet": ("ATCNet", "small", "BSD-3 / braindecode 2.0.0"),
    "eegconformer": ("EEGConformer", "small", "BSD-3 / braindecode 2.0.0"),
    "eeginceptionerp": ("EEGInceptionERP", "small", "BSD-3 / braindecode 2.0.0"),
    "eegtcnet": ("EEGTCNet", "small", "BSD-3 / braindecode 2.0.0"),
    "ifnet": ("IFNet", "small", "BSD-3 / braindecode 2.0.0"),
}


def sha256(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def r_pct1(v: float) -> float:
    return float(sr.store(v, "pct1raw")[0])


def r_f1(v: float) -> float:
    return float(sr.store(v, "auc3")[0])


def r_sd(v: float) -> float:
    return float(sr.store(v, "num1")[0])


def pin(fname: str) -> Path:
    IN_DIR.mkdir(parents=True, exist_ok=True)
    src = RAW / fname
    dst = IN_DIR / fname
    if src.exists():
        shutil.copy2(src, dst)
    assert dst.is_file(), f"Missing pinned input: {dst}"
    return dst


def make_acc_row(track: str, method: str, experiment: str, ba: float, ci_lo: float, ci_hi: float, f1: float,
                 backend: str, mode: str, n_seeds: int | None = None, params: int | None = None, note: str | None = None) -> dict:
    name, fam, rights = METHOD_META[method]
    tm = TRACKS_META[track]
    return {
        "method": method,
        "name": name,
        "experiment": experiment,
        "family": fam,
        "mode": mode,
        "channels": tm["channels"],
        "subjects": tm["subjects"],
        "balanced_accuracy_pct": r_pct1(ba),
        "interval_95_pct": [r_pct1(ci_lo), r_pct1(ci_hi)],
        "macro_f1": r_f1(f1),
        "n_seeds": n_seeds,
        "parameters": params,
        "backend": backend,
        "model_rights": rights,
        "note": note,
        "seconds": None,
        "abstain": None,
        "csv": f"core-matrix-20261122-{track}.csv",
    }


def main() -> None:
    p_e1a = pin("e1-part1-aggregate.json")
    p_e1b = pin("e1-beta-riemann-aggregate.json")
    p_e2 = pin("e2-e6-e7-aggregate.json")
    p_e8 = pin("e8-three-seeds-aggregate.json")
    p_e9 = pin("e9-modern-archs-aggregate.json")

    e1a = json.loads(p_e1a.read_text())
    e1b = json.loads(p_e1b.read_text())
    e2 = json.loads(p_e2.read_text())
    e8 = json.loads(p_e8.read_text())
    e9 = json.loads(p_e9.read_text())

    by_track: dict[str, list[dict]] = {k: [] for k in TRACKS_META}

    # --- E1: Idle x Spectral ridge ---
    idl = e1a["idle"]
    by_track["idle"].append({
        "method": "spectral-ridge",
        "name": "Spectral ridge",
        "experiment": "e1_core_fill",
        "family": "classical",
        "mode": "within-person calibration threshold (0 FA on cal)",
        "channels": 17,
        "subjects": 4,
        "balanced_accuracy_pct": None,
        "interval_95_pct": None,
        "macro_f1": None,
        "n_seeds": None,
        "parameters": None,
        "backend": "Local Ubuntu / CPU",
        "model_rights": "BSD-3 / scikit-learn",
        "note": "Fills the final idle blank cell in the core matrix (D58: cohort n=4 fact only; abstain count omitted).",
        "seconds": None,
        "abstain": None,
        "csv": "core-matrix-20261122-idle.csv",
        "idle": {
            "commands_detected": int(idl["command_detection_trials"]),
            "command_trials": int(idl["command_total_trials"]),
            "idle_false_activations": int(idl["idle_false_trigger_trials"]),
            "idle_trials": int(idl["idle_total_trials"]),
            "correct_command_pct": r_pct1(idl["command_detection_pct"]),
            "idle_false_activation_pct": r_pct1(idl["idle_false_activation_pct"]),
        },
    })

    # --- E1: Parallel suite Riemannian blank cells ---
    for r in e1a["parallel_riemann"]:
        if r.get("role") != "primary":
            continue
        by_track[r["protocol"]].append(
            make_acc_row(
                r["protocol"], r["method"], "e1_core_fill",
                r["balanced_accuracy_pct"], r["ci95_lo_pct"], r["ci95_hi_pct"], r["macro_f1"],
                "Local Ubuntu / CPU", f"5-fold cross-subject CV ({r['arm']})",
                note="Fills previously not_run cell in the 14 x 8 core matrix.",
            )
        )

    # --- E1: BETA Temporal ridge ---
    for r in e1a["beta_temporal_ridge"]:
        by_track[r["protocol"]].append(
            make_acc_row(
                r["protocol"], "temporal-ridge", "e1_core_fill",
                r["balanced_accuracy_pct"], r["ci95_lo_pct"], r["ci95_hi_pct"], r["macro_f1"],
                "Local Ubuntu / CPU", "5-fold cross-subject CV (2.0 s @ 50 Hz)",
                note="Fills previously not_run cell in the 14 x 8 core matrix.",
            )
        )

    # --- E1: BETA Riemannian & xDAWN blank cells ---
    beta_fb7_companion = []
    for r in e1b["results"]:
        if r["arm"] == "fb7-oas":
            beta_fb7_companion.append({
                "protocol": r["protocol"],
                "method": r["method"],
                "arm": r["arm"],
                "balanced_accuracy_pct": r_pct1(r["balanced_accuracy_pct"]),
                "interval_95_pct": [r_pct1(r["ci95_lo_pct"]), r_pct1(r["ci95_hi_pct"])],
                "macro_f1": r_f1(r["macro_f1"]),
            })
            continue
        by_track[r["protocol"]].append(
            make_acc_row(
                r["protocol"], r["method"], "e1_core_fill",
                r["balanced_accuracy_pct"], r["ci95_lo_pct"], r["ci95_hi_pct"], r["macro_f1"],
                "Local Ubuntu / CPU", f"5-fold cross-subject CV ({r['arm']})",
                note=e1b["caveat"],
            )
        )

    # --- E2: Group eTRCA & TDCA on BETA ---
    for pk in ("beta-8ch", "beta-4ch"):
        for m in ("etrca", "tdca"):
            d = e2["e2_core_group"][pk]["methods"][m]
            by_track[pk].append(
                make_acc_row(
                    pk, m, "e2_beta_group_template",
                    d["ba_pct"], d["ci95_lo_pct"], d["ci95_hi_pct"], d["macro_f1"],
                    "Local Ubuntu / CPU", "5-fold cross-subject CV (zero personal calibration)",
                    note="Group cross-subject template decoder; within-person calibrated companion sits in beta-curves-20261122.json.",
                )
            )

    # --- E8: 3-seed core networks ---
    e8_three_seed_rows = {}
    for pk, mdict in e8["cells"].items():
        e8_three_seed_rows[pk] = {}
        for m, d in mdict.items():
            e8_three_seed_rows[pk][m] = make_acc_row(
                pk, m, "e8_three_seed_core",
                d["balanced_accuracy_pct"], d["ci95_lo_pct"], d["ci95_hi_pct"], d["macro_f1"],
                e8["backend_label"], "5-fold cross-subject CV (3-seed mean)",
                n_seeds=3,
                note="3-seed mean (D46: pooled between-seed SD reported per method only; prior 1-seed rows remain unchanged in mvp.json / core-matrix-20261106.json).",
            )

    # --- E9: 6 Modern supervised architectures from braindecode 2.0.0 ---
    for pk, mdict in e9["cells"].items():
        for m, d in mdict.items():
            by_track[pk].append(
                make_acc_row(
                    pk, m, "e9_modern_architectures",
                    d["balanced_accuracy_pct"], d["ci95_lo_pct"], d["ci95_hi_pct"], d["macro_f1"],
                    e9["backend_label"], "5-fold cross-subject CV (3-seed mean)",
                    n_seeds=int(d.get("n_seeds", 3)),
                    params=int(d["params"]) if d.get("params") is not None else None,
                    note="Modern supervised architecture from braindecode 2.0.0 (3-seed mean; D46 pooled between-seed SD reported per method).",
                )
            )

    csv_sha = {}
    csv_cols = [
        "track", "method", "name", "experiment", "family", "channels", "subjects",
        "balanced_accuracy_pct", "ci95_lo_pct", "ci95_hi_pct", "macro_f1",
        "n_seeds", "parameters", "backend", "idle_command_pct", "idle_false_activation_pct",
    ]
    for pk, rows in by_track.items():
        buf = io.StringIO()
        w = csv.writer(buf, lineterminator="\n")
        w.writerow(csv_cols)
        for r in rows:
            ci = r["interval_95_pct"] or ["", ""]
            idl = r.get("idle") or {}
            w.writerow([
                pk, r["method"], r["name"], r["experiment"], r["family"], r["channels"], r["subjects"],
                "" if r["balanced_accuracy_pct"] is None else r["balanced_accuracy_pct"],
                ci[0], ci[1],
                "" if r["macro_f1"] is None else r["macro_f1"],
                "" if r["n_seeds"] is None else r["n_seeds"],
                "" if r["parameters"] is None else r["parameters"],
                r["backend"],
                idl.get("correct_command_pct", ""),
                idl.get("idle_false_activation_pct", ""),
            ])
        csv_name = f"core-matrix-20261122-{pk}.csv"
        csv_path = PROJECT / "site/public/data" / csv_name
        csv_path.write_text(buf.getvalue())
        csv_sha[csv_name] = sha256(csv_path)

    payload = {
        "schema_version": "bci-report-core-matrix-v2",
        "release_id": "core-matrix-update-20261122",
        "release_date": "2026-11-22",
        "supersedes_matrix_gaps_of": "core-matrix-update-20261106",
        "matrix_status_after_e1": {
            "original_14_method_grid_cells": 112,
            "filled": 86,
            "not_applicable": 26,
            "not_run": 0,
            "newly_filled_in_20261122": 17,
        },
        "d46_pooled_between_seed_sd_pp": {
            **{k: r_sd(v) for k, v in e8["pooled_between_seed_sd_pp"].items()},
            **{k: r_sd(v) for k, v in e9["pooled_between_seed_sd_pp"].items()},
        },
        "d46_note": "Per D46, 3-seed means are paired with exactly one pooled between-seed SD per method across evaluated protocols; per-seed values and per-cell SDs remain private.",
        "beta_fb7_riemann_companion": beta_fb7_companion,
        "e8_three_seed_core_networks": e8_three_seed_rows,
        "tracks": [
            {
                "id": pk,
                "subjects": TRACKS_META[pk]["subjects"],
                "channels": TRACKS_META[pk]["channels"],
                "chance_pct": TRACKS_META[pk]["chance_pct"],
                "csv": f"core-matrix-20261122-{pk}.csv",
                "rows": by_track[pk],
            }
            for pk in TRACKS_META
        ],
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
            "csv_sha256": csv_sha,
            "served": [str(p.relative_to(PROJECT)) for p in OUT_PATHS],
            "exporter": "pipeline/publication/export_core_matrix_20261122.py",
        },
        "released_files_unchanged": {
            "experiments.json": sha256(PROJECT / "site/public/data/experiments.json"),
            "core-matrix-20261106.json": sha256(PROJECT / "site/public/data/core-matrix-20261106.json"),
        },
        "inputs": {
            p.name: {"path": str(p.relative_to(PROJECT)), "sha256": sha256(p)}
            for p in (p_e1a, p_e1b, p_e2, p_e8, p_e9)
        },
    }
    MANIFEST.parent.mkdir(parents=True, exist_ok=True)
    MANIFEST.write_text(json.dumps(manifest, indent=2, allow_nan=False) + "\n")
    total_rows = sum(len(v) for v in by_track.values())
    print(f"Exported {OUT_NAME} ({total_rows} new matrix rows + 21 E8 3-seed rows + 8 CSVs, sha256={manifest['payload']['sha256'][:16]}...)")


if __name__ == "__main__":
    main()
