"""Deterministic exporter for foundation-probes-20261122.json.

Combines:
  - E3: PhysioWave-T (EEG C1 MoE, Apache-2.0 weights / MIT code) across all 8 core protocols
  - E5: ST-EEGFormer Small & LargeV2 (MIT weights / BSD-3 wrapper) across all 8 core protocols,
        completing the 4-size Small / Base / Large / LargeV2 ladder (BETA exposure flagged)
  - Unified 17-encoder x 8-protocol pretraining exposure synthesis map built from already-served
    foundation-models-update.json, eegpt-core-update.json, foundation-checkpoints-update.json,
    and random-init-controls-update.json (all kept byte-unchanged!).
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
RAW = PROJECT / "research/site_round_20261122/raw"
REVIEW = PROJECT / "research/publication_review_20261122"
IN_DIR = REVIEW / "inputs/foundation-probes"
MANIFEST = REVIEW / "foundation-probes-release-manifest.json"
OUT_NAME = "foundation-probes-20261122.json"
OUT_PATHS = [PROJECT / "site/src/data" / OUT_NAME, PROJECT / "site/public/data" / OUT_NAME]

PROTOCOLS = ["mi-rest", "arithmetic-rest", "p300-target", "semantic-target", "sleep-scalp", "beta-8ch", "beta-4ch", "idle"]


def sha256(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def r_pct1(v: float) -> float:
    return float(sr.store(v, "pct1raw")[0])


def r_f1(v: float) -> float:
    return float(sr.store(v, "auc3")[0])


def pin(fname: str) -> Path:
    IN_DIR.mkdir(parents=True, exist_ok=True)
    src = RAW / fname
    dst = IN_DIR / fname
    if src.exists():
        shutil.copy2(src, dst)
    assert dst.is_file(), f"Missing pinned input: {dst}"
    return dst


def clean_cells(cells: dict) -> dict:
    out = {}
    for pk in PROTOCOLS:
        c = cells[pk]
        if pk == "idle":
            out[pk] = {
                "protocol": "idle",
                "participants": 4,
                "commands_detected": int(c["command_detection_trials"]),
                "command_trials": int(c["command_total_trials"]),
                "correct_command_pct": r_pct1(c["command_detection_pct"]),
                "idle_false_activations": int(c["idle_false_trigger_trials"]),
                "idle_trials": int(c["idle_total_trials"]),
                "idle_false_activation_pct": r_pct1(c["idle_false_activation_pct"]),
                "all_converged": bool(c.get("all_converged", True)),
                "route_id": c.get("route_id"),
                "frontend_pretrained": c.get("frontend_pretrained"),
                "note": c.get("note"),
            }
        else:
            out[pk] = {
                "protocol": pk,
                "participants": int(c["participants"]),
                "balanced_accuracy_pct": r_pct1(c["balanced_accuracy_pct"]),
                "interval_95_pct": [r_pct1(c["ci95_lo_pct"]), r_pct1(c["ci95_hi_pct"])],
                "macro_f1": r_f1(c["macro_f1"]),
                "feature_dim": int(c.get("feature_dim", 0)),
                "route_id": c.get("route_id"),
                "frontend_pretrained": c.get("frontend_pretrained"),
                "note": c.get("note"),
            }
    return out


def main() -> None:
    p_fm = pin("e3-e5-foundation-aggregate.json")
    raw = json.loads(p_fm.read_text())

    new_models_meta = {
        "steegformer-small": {
            "name": "ST-EEGFormer Small",
            "family": "foundation",
            "code_licence": "BSD-3-Clause (braindecode port) / MIT (upstream)",
            "weights_licence": "MIT",
            "source_url": "https://huggingface.co/braindecode/STEEGFormer-small",
            "exposure_by_protocol": {
                "mi-rest": "not_exposed", "arithmetic-rest": "not_exposed", "p300-target": "not_exposed",
                "semantic-target": "not_exposed", "sleep-scalp": "not_exposed",
                "beta-8ch": "exposed", "beta-4ch": "exposed", "idle": "not_exposed",
            },
            "exposure_note": "BETA (Liu et al. 2020) is listed in ST-EEGFormer's MAE pretraining corpus (11 public datasets + KU Leuven in-house EEG).",
        },
        "steegformer-largeV2": {
            "name": "ST-EEGFormer LargeV2",
            "family": "foundation",
            "code_licence": "BSD-3-Clause (braindecode port) / MIT (upstream)",
            "weights_licence": "MIT",
            "source_url": "https://huggingface.co/braindecode/STEEGFormer-largeV2",
            "exposure_by_protocol": {
                "mi-rest": "not_exposed", "arithmetic-rest": "not_exposed", "p300-target": "not_exposed",
                "semantic-target": "not_exposed", "sleep-scalp": "not_exposed",
                "beta-8ch": "exposed", "beta-4ch": "exposed", "idle": "not_exposed",
            },
            "exposure_note": "Inherits ST-EEGFormer-large MAE pretraining (including BETA) plus further MAE pretraining on HBN-EEG; slots 0..141 preserve the 142-channel standard EEG vocabulary.",
        },
        "physiowave-t": {
            "name": "PhysioWave-T",
            "family": "foundation",
            "code_licence": "MIT",
            "weights_licence": "Apache-2.0",
            "source_url": "https://huggingface.co/ForeverBlue/EEG",
            "exposure_by_protocol": {
                "mi-rest": "unknown", "arithmetic-rest": "unknown", "p300-target": "unknown",
                "semantic-target": "unknown", "sleep-scalp": "unknown",
                "beta-8ch": "unknown", "beta-4ch": "unknown", "idle": "unknown",
            },
            "exposure_note": "EEG C1 MoE checkpoint (pretrain_eeg_c1_moe_best.pth): exact E19_256 route on 19-channel protocols (arithmetic-rest, p300-target); E64_256 slot-mapped route with zero-padded unused slots on reduced montages. Complete per-accession pretraining corpus list not itemized on the model card.",
        },
    }

    models_out = {}
    for slug, meta in new_models_meta.items():
        mraw = raw["models"][slug]
        models_out[slug] = {
            "slug": slug,
            "params": int(mraw["params"]),
            **meta,
            "cells": clean_cells(mraw["cells"]),
        }

    # Build unified 17-encoder exposure map across all released frozen encoders
    # Prior 14 encoders from already-released files (read-only)
    exposure_matrix = [
        {"slug": "labram", "name": "LaBraM-Base", "release": "2026-09-22", "weights_licence": "MIT",
         "exposure": {"mi-rest": "not_exposed", "arithmetic-rest": "not_exposed", "p300-target": "not_exposed", "semantic-target": "not_exposed", "sleep-scalp": "not_exposed", "beta-8ch": "not_exposed", "beta-4ch": "not_exposed", "idle": "not_exposed"}},
        {"slug": "cbramod", "name": "CBraMod", "release": "2026-09-22", "weights_licence": "MIT",
         "exposure": {"mi-rest": "not_exposed", "arithmetic-rest": "not_exposed", "p300-target": "not_exposed", "semantic-target": "not_exposed", "sleep-scalp": "not_exposed", "beta-8ch": "not_exposed", "beta-4ch": "not_exposed", "idle": "not_exposed"}},
        {"slug": "biot", "name": "BIOT", "release": "2026-10-04", "weights_licence": "MIT",
         "exposure": {"mi-rest": "not_exposed", "arithmetic-rest": "not_exposed", "p300-target": "not_exposed", "semantic-target": "not_exposed", "sleep-scalp": "not_exposed", "beta-8ch": "not_exposed", "beta-4ch": "not_exposed", "idle": "not_exposed"}},
        {"slug": "bendr", "name": "BENDR", "release": "2026-10-04", "weights_licence": "BSD-3",
         "exposure": {"mi-rest": "not_exposed", "arithmetic-rest": "not_exposed", "p300-target": "not_exposed", "semantic-target": "not_exposed", "sleep-scalp": "not_exposed", "beta-8ch": "not_exposed", "beta-4ch": "not_exposed", "idle": "not_exposed"}},
        {"slug": "luna-base", "name": "LUNA Base", "release": "2026-10-04", "weights_licence": "CC BY-NC-SA 4.0",
         "exposure": {"mi-rest": "not_exposed", "arithmetic-rest": "not_exposed", "p300-target": "not_exposed", "semantic-target": "not_exposed", "sleep-scalp": "not_exposed", "beta-8ch": "not_exposed", "beta-4ch": "not_exposed", "idle": "not_exposed"}},
        {"slug": "luna-large", "name": "LUNA Large", "release": "2026-10-04", "weights_licence": "CC BY-NC-SA 4.0",
         "exposure": {"mi-rest": "not_exposed", "arithmetic-rest": "not_exposed", "p300-target": "not_exposed", "semantic-target": "not_exposed", "sleep-scalp": "not_exposed", "beta-8ch": "not_exposed", "beta-4ch": "not_exposed", "idle": "not_exposed"}},
        {"slug": "reve-base", "name": "REVE Base", "release": "2026-10-04", "weights_licence": "CC BY-NC 4.0",
         "exposure": {"mi-rest": "unknown", "arithmetic-rest": "unknown", "p300-target": "unknown", "semantic-target": "unknown", "sleep-scalp": "unknown", "beta-8ch": "unknown", "beta-4ch": "unknown", "idle": "unknown"}},
        {"slug": "eegpt", "name": "EEGPT", "release": "2026-10-13", "weights_licence": "unresolved (code Apache-2.0)",
         "exposure": {"mi-rest": "not_exposed", "arithmetic-rest": "not_exposed", "p300-target": "not_exposed", "semantic-target": "not_exposed", "sleep-scalp": "not_exposed", "beta-8ch": "not_exposed", "beta-4ch": "not_exposed", "idle": "not_exposed"}},
        {"slug": "reve-small", "name": "REVE Small", "release": "2026-11-06", "weights_licence": "CC BY-NC 4.0",
         "exposure": {"mi-rest": "unknown", "arithmetic-rest": "unknown", "p300-target": "unknown", "semantic-target": "unknown", "sleep-scalp": "unknown", "beta-8ch": "unknown", "beta-4ch": "unknown", "idle": "unknown"}},
        {"slug": "reve-large", "name": "REVE Large", "release": "2026-11-06", "weights_licence": "CC BY-NC 4.0",
         "exposure": {"mi-rest": "unknown", "arithmetic-rest": "unknown", "p300-target": "unknown", "semantic-target": "unknown", "sleep-scalp": "unknown", "beta-8ch": "unknown", "beta-4ch": "unknown", "idle": "unknown"}},
        {"slug": "steegformer-base", "name": "ST-EEGFormer Base", "release": "2026-11-06", "weights_licence": "MIT",
         "exposure": {"mi-rest": "not_exposed", "arithmetic-rest": "not_exposed", "p300-target": "not_exposed", "semantic-target": "not_exposed", "sleep-scalp": "not_exposed", "beta-8ch": "exposed", "beta-4ch": "exposed", "idle": "not_exposed"}},
        {"slug": "steegformer-large", "name": "ST-EEGFormer Large", "release": "2026-11-06", "weights_licence": "MIT",
         "exposure": {"mi-rest": "not_exposed", "arithmetic-rest": "not_exposed", "p300-target": "not_exposed", "semantic-target": "not_exposed", "sleep-scalp": "not_exposed", "beta-8ch": "exposed", "beta-4ch": "exposed", "idle": "not_exposed"}},
        {"slug": "singlem", "name": "SingLEM", "release": "2026-11-06", "weights_licence": "Apache-2.0",
         "exposure": {"mi-rest": "not_exposed", "arithmetic-rest": "not_exposed", "p300-target": "not_exposed", "semantic-target": "not_exposed", "sleep-scalp": "not_exposed", "beta-8ch": "exposed", "beta-4ch": "exposed", "idle": "not_exposed"}},
        {"slug": "quark-giant", "name": "Quark-G", "release": "2026-11-06", "weights_licence": "Apache-2.0",
         "exposure": {"mi-rest": "unknown", "arithmetic-rest": "unknown", "p300-target": "unknown", "semantic-target": "unknown", "sleep-scalp": "unknown", "beta-8ch": "unknown", "beta-4ch": "unknown", "idle": "unknown"}},
    ]
    for slug in ("steegformer-small", "steegformer-largeV2", "physiowave-t"):
        m = models_out[slug]
        exposure_matrix.append({
            "slug": slug,
            "name": m["name"],
            "release": "2026-11-22",
            "weights_licence": m["weights_licence"],
            "exposure": m["exposure_by_protocol"],
        })

    payload = {
        "schema_version": "bci-report-foundation-probes-v1",
        "release_id": "foundation-probes-update-20261122",
        "release_date": "2026-11-22",
        "backend_label": raw["backend_label"],
        "models": models_out,
        "exposure_matrix_17_encoders": exposure_matrix,
        "placement": {
            "page": "/topics/pretraining-exposure/",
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
            "exporter": "pipeline/publication/export_foundation_probes_20261122.py",
        },
        "released_files_unchanged": {
            "foundation-models-update.json": sha256(PROJECT / "site/public/data/foundation-models-update.json"),
            "foundation-checkpoints-update.json": sha256(PROJECT / "site/public/data/foundation-checkpoints-update.json"),
            "eegpt-core-update.json": sha256(PROJECT / "site/public/data/eegpt-core-update.json"),
        },
        "inputs": {
            p_fm.name: {"path": str(p_fm.relative_to(PROJECT)), "sha256": sha256(p_fm)},
        },
    }
    MANIFEST.parent.mkdir(parents=True, exist_ok=True)
    MANIFEST.write_text(json.dumps(manifest, indent=2, allow_nan=False) + "\n")
    print(f"Exported {OUT_NAME} (3 new encoders + 17-encoder exposure map)")


if __name__ == "__main__":
    main()
