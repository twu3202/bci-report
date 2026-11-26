"""Deterministic exporter for online-streaming-20261122.json.

Combines:
  - Causal (sosfilt) vs. offline zero-phase (sosfiltfilt) paired deltas across 6 core protocols
    (mi-rest, arithmetic-rest, p300-target, semantic-target, beta-8ch, beta-4ch)
  - Matched-order 2nd-order sosfiltfilt ERP control separating filter order (eff 4th vs eff 8th) from phase causality
  - Single-machine Local Ubuntu / CPU warm 1-thread inference latency across classical baselines,
    compact neural architectures (E9), and frozen foundation encoders (E3/E5).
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
IN_DIR = REVIEW / "inputs/online-streaming"
MANIFEST = REVIEW / "online-streaming-release-manifest.json"
OUT_NAME = "online-streaming-20261122.json"
OUT_PATHS = [PROJECT / "site/src/data" / OUT_NAME, PROJECT / "site/public/data" / OUT_NAME]


def sha256(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def r_pct1(v: float) -> float:
    return float(sr.store(v, "pct1raw")[0])


def r_pp1(v: float) -> float:
    return float(sr.store(v, "ppr1")[0])


def r_num1(v: float) -> float:
    return float(sr.store(v, "num1")[0])


def r_ms(v: float) -> float:
    return float(round(float(v), 2))


def pin(fname: str) -> Path:
    IN_DIR.mkdir(parents=True, exist_ok=True)
    src = RAW / fname
    dst = IN_DIR / fname
    if src.exists():
        shutil.copy2(src, dst)
    assert dst.is_file(), f"Missing pinned input: {dst}"
    return dst


def main() -> None:
    p_cls = pin("causal-streaming-classical.json")
    p_e9 = pin("e9-modern-archs-aggregate.json")
    p_fm = pin("e3-e5-foundation-aggregate.json")

    cls_d = json.loads(p_cls.read_text())
    e9_d = json.loads(p_e9.read_text())
    fm_d = json.loads(p_fm.read_text())

    causal_rows = []
    for r in cls_d["causal_vs_offline"]:
        causal_rows.append({
            "protocol": r["protocol"],
            "method": r["method"],
            "participants": int(r["participants"]),
            "band_hz": r.get("band_hz"),
            "offline_ba_pct": r_pct1(r["offline_zero_phase"]["ba_pct"]),
            "offline_ci95_pct": [r_pct1(r["offline_zero_phase"]["ci95_lo_pct"]), r_pct1(r["offline_zero_phase"]["ci95_hi_pct"])],
            "causal_ba_pct": r_pct1(r["causal_iir"]["ba_pct"]),
            "causal_ci95_pct": [r_pct1(r["causal_iir"]["ci95_lo_pct"]), r_pct1(r["causal_iir"]["ci95_hi_pct"])],
            "delta_pp": r_pp1(r["causal_minus_offline"]["delta_pp"]),
            "delta_ci95_pp": [r_pp1(r["causal_minus_offline"]["ci95_lo_pp"]), r_pp1(r["causal_minus_offline"]["ci95_hi_pp"])],
            "note": r.get("note"),
        })

    matched_erp = []
    for r in cls_d.get("erp_matched_order_control", []):
        matched_erp.append({
            "protocol": r["protocol"],
            "method": r["method"],
            "participants": int(r["participants"]),
            "offline_eff8_ba_pct": r_pct1(r["offline_zero_phase_ord4_eff8"]["ba_pct"]),
            "offline_eff4_ba_pct": r_pct1(r["offline_zero_phase_ord2_eff4"]["ba_pct"]),
            "causal_eff4_ba_pct": r_pct1(r["causal_iir_ord4_eff4"]["ba_pct"]),
            "phase_only_pp": r_pp1(r["phase_only_causal_minus_matched_offline"]["delta_pp"]),
            "phase_only_ci95_pp": [
                r_pp1(r["phase_only_causal_minus_matched_offline"]["ci95_lo_pp"]),
                r_pp1(r["phase_only_causal_minus_matched_offline"]["ci95_hi_pp"]),
            ],
            "order_only_pp": r_pp1(r["order_only_eff4_minus_eff8_offline"]["delta_pp"]),
        })

    latency = []
    # 1. Classical (1-thread warm)
    for r in cls_d.get("cpu_latency_classical", []):
        if int(r.get("threads", 1)) != 1:
            continue
        latency.append({
            "method": r["method"],
            "family": "classical",
            "params": None,
            "protocol_shape": r.get("protocol_shape", "15ch x 2s @ 250 Hz"),
            "threads": 1,
            "median_ms": r_ms(r["median_ms"]),
            "p95_ms": r_ms(r["p95_ms"]),
        })
    # 2. Compact neural (1-thread warm)
    for r in e9_d.get("cpu_latency_neural", []):
        latency.append({
            "method": r["method"],
            "family": "small",
            "params": int(r["params"]),
            "protocol_shape": r.get("protocol_shape", "15ch x 2s @ 250 Hz"),
            "threads": int(r.get("threads", 1)),
            "median_ms": r_ms(r["median_ms"]),
            "p95_ms": r_ms(r["p95_ms"]),
        })
    # 3. Frozen foundation encoders (1-thread warm)
    for r in fm_d.get("cpu_latency_foundation", []):
        latency.append({
            "method": r["method"],
            "family": "foundation",
            "params": int(r["params"]),
            "protocol_shape": r.get("protocol_shape", "15ch x 2s"),
            "threads": int(r.get("threads", 1)),
            "median_ms": r_ms(r["median_ms"]),
            "p95_ms": r_ms(r["p95_ms"]),
        })

    payload = {
        "schema_version": "bci-report-online-streaming-v1",
        "release_id": "online-streaming-update-20261122",
        "release_date": "2026-11-22",
        "backend_label": "Local Ubuntu / CPU",
        "latency_note": (
            "All latencies are measured on the same machine in single-threaded warm CPU inference "
            "(1 window per call, no batching, no GPU acceleration). Different backends are never plotted on one axis."
        ),
        "erp_dc_note": (
            "Each epoch is DC-centered before filtering; without per-epoch DC removal or high-pass warm-up, "
            "a 4th-order causal 1 Hz IIR step transient rings across a 1-second ERP window and lowers balanced accuracy by ~2.7 pp."
        ),
        "causal_vs_offline": causal_rows,
        "erp_matched_order_control": matched_erp,
        "cpu_latency_single_thread": latency,
        "placement": {
            "page": "/topics/online-streaming/",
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
            "exporter": "pipeline/publication/export_online_streaming_20261122.py",
        },
        "inputs": {
            p.name: {"path": str(p.relative_to(PROJECT)), "sha256": sha256(p)}
            for p in (p_cls, p_e9, p_fm)
        },
    }
    MANIFEST.parent.mkdir(parents=True, exist_ok=True)
    MANIFEST.write_text(json.dumps(manifest, indent=2, allow_nan=False) + "\n")
    print(f"Exported {OUT_NAME} ({len(causal_rows)} causal pairs, {len(latency)} CPU latency rows)")


if __name__ == "__main__":
    main()
