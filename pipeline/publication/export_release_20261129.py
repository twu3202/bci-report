"""Deterministic exporter for the 2026-11-29 Pure-CPU Flagship & GEO Evidence Release.

Exports 6 clean, strictly aggregate, cohort-only JSON artifacts (byte-identical in
site/src/data/ and site/public/data/) plus SHA-256 release manifests and export
audits under research/publication_review_20261129/:
  1. model-scaling-20261129.json          (synthesized from published frozen-probe ladders; zero hand-copied numbers)
  2. auditory-attention-20261129.json     (Zenodo AAD 3-cohort n=82 + CI RF-artifact lag ablation)
  3. neural-or-artifact-20261129.json     (W1: 7 core protocols peripheral-rim/EMG/confound/leakage audit)
  4. online-adaptation-20261129.json      (W2 + W2b: causal EMA-EA vs shuffled order mirage & tail harm)
  5. who-does-not-respond-20261129.json   (W3: binomial non-responder rates & rescue decomposition)
  6. real-world-multimodal-20261129.json  (W4 ds009136 IMU, W5 ds007554 EEG+fNIRS+ECG, W6 INT8 quant,
                                           Brain Treebank 5-patient sEEG, FALCON H2 17-month drift/leakage)

Governance safeguards enforced:
  - Zero participant IDs (anonymizes Brain Treebank sub_3..sub_10 to cohort-level indices).
  - Zero private path roots, hostnames, or ICLR 2027 strings.
  - Zero modification to any previously released JSON or CSV bytes.
"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[2]
RAW = PROJECT / "research/site_round_20261129/raw"
SRC_DATA = PROJECT / "site/src/data"
PUB_DATA = PROJECT / "site/public/data"
REVIEW = PROJECT / "research/publication_review_20261129"
RELEASE_DATE = "2026-11-29"
RELEASE_ID = "pure-cpu-flagship-20261129"

PROTOS_7 = [
    "mi-rest",
    "beta-8ch",
    "beta-4ch",
    "arithmetic-rest",
    "p300-target",
    "semantic-target",
    "sleep-scalp",
]

PRIVACY_RE = re.compile(r"\b(?:sub|subject)[-_ ]?\d+\b|trx50|/mnt/bigdata|/Users/|iclr\s*2027", re.I)


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def sha256_file(p: Path) -> str:
    return sha256_bytes(p.read_bytes())


def pct(v: float | None, nd: int = 1) -> float | None:
    if v is None:
        return None
    r = round(float(v) * 100.0, nd)
    return 0.0 if r == 0.0 else r


def pct_ci(ci: list[float] | None, nd: int = 1) -> list[float] | None:
    if not ci or ci[0] is None or ci[1] is None:
        return None
    lo, hi = round(float(ci[0]) * 100.0, nd), round(float(ci[1]) * 100.0, nd)
    return [0.0 if lo == 0.0 else lo, 0.0 if hi == 0.0 else hi]


def assert_clean_public(name: str, text: str) -> None:
    m = PRIVACY_RE.search(text)
    if m:
        raise RuntimeError(f"Privacy/hygiene violation in {name}: matched {m.group(0)!r}")


def write_artifact(slug: str, filename: str, payload: dict, source_files: list[Path]) -> dict:
    REVIEW.mkdir(parents=True, exist_ok=True)
    raw_bytes = (json.dumps(payload, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
    assert_clean_public(filename, raw_bytes.decode("utf-8"))

    src_p = SRC_DATA / filename
    pub_p = PUB_DATA / filename
    src_p.write_bytes(raw_bytes)
    pub_p.write_bytes(raw_bytes)
    digest = sha256_bytes(raw_bytes)

    manifest = {
        "schema_version": "1.0.0",
        "release_id": f"{slug}-{RELEASE_DATE.replace('-', '')}",
        "release_date": RELEASE_DATE,
        "artifact": filename,
        "sha256": digest,
        "bytes": len(raw_bytes),
        "inputs": [
            {"file": p.name, "sha256": sha256_file(p), "bytes": p.stat().st_size}
            for p in source_files
        ],
    }
    audit = {
        "schema_version": "1.0.0",
        "release_date": RELEASE_DATE,
        "artifact": filename,
        "status": "pass",
        "source_equals_public": src_p.read_bytes() == pub_p.read_bytes(),
        "sha256": digest,
        "privacy_hygiene_pass": True,
    }
    (REVIEW / f"{slug}-release-manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    (REVIEW / f"{slug}-export-audit.json").write_text(json.dumps(audit, indent=2) + "\n")
    print(f"  EXPORTED {filename} ({len(raw_bytes):,} B, sha256={digest[:12]})")
    return manifest


def build_model_scaling() -> tuple[dict, list[Path]]:
    fc_p = SRC_DATA / "foundation-checkpoints-update.json"
    fm_p = SRC_DATA / "foundation-models-update.json"
    fp_p = SRC_DATA / "foundation-probes-20261122.json"
    fc = json.loads(fc_p.read_text())
    fm = json.loads(fm_p.read_text())["results"]["foundation-models-v9"]
    fp = json.loads(fp_p.read_text())

    # Index foundation-checkpoints cells (keep raw floats for exact 7-protocol means)
    fc_raw: dict[tuple[str, str], float] = {}
    for c in fc["cells"]:
        if c.get("balanced_accuracy") is not None:
            fc_raw[(c["model"], c["protocol"])] = float(c["balanced_accuracy"]) * 100.0
    for c in fc["quark_giant"]["cells"]:
        if c.get("balanced_accuracy") is not None:
            fc_raw[("quark-giant", c["protocol"])] = float(c["balanced_accuracy"]) * 100.0

    # Index foundation-models v9 frozen_probe cells
    fm_raw: dict[tuple[str, str], float] = {}
    for c in fm["frozen_probe"]:
        if c.get("balanced_accuracy") is not None:
            fm_raw[(c["model"], c["protocol"])] = float(c["balanced_accuracy"]) * 100.0

    # Index 2026-11-22 ST-EEGFormer probes
    fp_raw: dict[tuple[str, str], float] = {}
    for mk in ("steegformer-small", "steegformer-largeV2"):
        for proto, cell in fp["models"][mk]["cells"].items():
            if isinstance(cell, dict) and cell.get("balanced_accuracy_pct") is not None:
                fp_raw[(mk, proto)] = float(cell["balanced_accuracy_pct"])

    def row_of(
        label: str,
        params_m: float,
        scores_raw: dict[str, float | None],
        exposure: str,
        source: str,
        exposed_protocols: list[str] | None = None,
    ) -> dict:
        vals = [scores_raw[p] for p in PROTOS_7 if scores_raw.get(p) is not None]
        out = {
            "model": label,
            "params_m": params_m,
            "exposure": exposure,
            "source_file": source,
            "scores_pct": {p: (round(scores_raw[p], 2) if scores_raw.get(p) is not None else None) for p in PROTOS_7},
            "mean_7_protocols_pct": round(sum(vals) / len(vals), 2) if vals else None,
        }
        if exposed_protocols:
            out["exposed_protocols"] = exposed_protocols
        return out

    # Ladder 1: LaBraM at Scale Quark parameter scaling (5.8M -> 1,967.6M = 338x)
    quark_rows = [
        row_of("LaBraM at Scale Quark-B", 5.8, {p: fc_raw.get(("quark-base", p)) for p in PROTOS_7}, "not_exposed", "foundation-checkpoints-update.json"),
        row_of("LaBraM at Scale Quark-L", 46.3, {p: fc_raw.get(("quark-large", p)) for p in PROTOS_7}, "not_exposed", "foundation-checkpoints-update.json"),
        row_of("LaBraM at Scale Quark-H", 369.2, {p: fc_raw.get(("quark-huge", p)) for p in PROTOS_7}, "not_exposed", "foundation-checkpoints-update.json"),
        row_of("LaBraM at Scale Quark-G", 1967.6, {p: fc_raw.get(("quark-giant", p)) for p in PROTOS_7}, "unknown", "foundation-checkpoints-update.json"),
    ]
    quark_contrasts = [
        {
            "id": x["id"],
            "label": x["label"],
            "delta_pp": round(float(x["difference"]) * 100.0, 2),
            "ci95_pp": [round(float(v) * 100.0, 2) for v in x["interval_95"]],
            "resolved": bool(x["excludes_zero"]),
        }
        for x in fc["ladder"]["primary"]
    ]

    # Ladder 2: Fixed-parameter pretraining-corpus scaling (46.3M fixed: Quark-L vs Atom-L vs Molecule-L)
    # Note: Atom-L and Molecule-L list 4 of the 7 core classification datasets in their published pretraining corpora.
    am_exposed = ["mi-rest", "arithmetic-rest", "p300-target", "semantic-target"]
    corpus_rows = [
        row_of("LaBraM at Scale Quark-L (46.3M)", 46.3, {p: fc_raw.get(("quark-large", p)) for p in PROTOS_7}, "not_exposed", "foundation-checkpoints-update.json"),
        row_of("LaBraM at Scale Atom-L (46.3M)", 46.3, {p: fc_raw.get(("atom-large", p)) for p in PROTOS_7}, "exposed_4_of_7_protocols", "foundation-checkpoints-update.json", am_exposed),
        row_of("LaBraM at Scale Molecule-L (46.3M)", 46.3, {p: fc_raw.get(("molecule-large", p)) for p in PROTOS_7}, "exposed_4_of_7_protocols", "foundation-checkpoints-update.json", am_exposed),
    ]

    # Ladder 3: REVE parameter scaling (exact loaded encoder params: 12.7M -> 69.2M -> 390.0M; exposure unknown)
    reve_rows = [
        row_of("REVE Small", 12.7, {p: fc_raw.get(("reve-small", p)) for p in PROTOS_7}, "unknown", "foundation-checkpoints-update.json"),
        row_of("REVE Base", 69.2, {p: fm_raw.get(("reve-base", p)) for p in PROTOS_7}, "unknown", "foundation-models-update.json"),
        row_of("REVE Large", 390.0, {p: fm_raw.get(("reve-large", p)) for p in PROTOS_7}, "unknown", "foundation-models-update.json"),
    ]

    # Ladder 4: ST-EEGFormer parameter scaling (exact loaded encoder params: 25.3M -> 85.2M -> 303.0M / 302.6M; exposed on BETA)
    beta_exposed = ["beta-8ch", "beta-4ch"]
    steeg_rows = [
        row_of("ST-EEGFormer Small", 25.3, {p: fp_raw.get(("steegformer-small", p)) for p in PROTOS_7}, "exposed_beta", "foundation-probes-20261122.json", beta_exposed),
        row_of("ST-EEGFormer Base", 85.2, {p: fm_raw.get(("steegformer-base", p)) for p in PROTOS_7}, "exposed_beta", "foundation-models-update.json", beta_exposed),
        row_of("ST-EEGFormer Large", 303.0, {p: fm_raw.get(("steegformer-large", p)) for p in PROTOS_7}, "exposed_beta", "foundation-models-update.json", beta_exposed),
        row_of("ST-EEGFormer LargeV2", 302.6, {p: fp_raw.get(("steegformer-largeV2", p)) for p in PROTOS_7}, "exposed_beta", "foundation-probes-20261122.json", beta_exposed),
    ]

    # Ladder 5: LUNA parameter scaling (exact loaded encoder params: 6.6M -> 40.4M; not_exposed on all 7 core protocols)
    luna_rows = [
        row_of("LUNA Base", 6.6, {p: fm_raw.get(("luna-base", p)) for p in PROTOS_7}, "not_exposed", "foundation-models-update.json"),
        row_of("LUNA Large", 40.4, {p: fm_raw.get(("luna-large", p)) for p in PROTOS_7}, "not_exposed", "foundation-models-update.json"),
    ]

    payload = {
        "schema_version": "1.0.0",
        "release_id": f"model-scaling-{RELEASE_DATE.replace('-', '')}",
        "release_date": RELEASE_DATE,
        "metric": "balanced_accuracy_pct",
        "protocols": PROTOS_7,
        "scope": "Frozen linear probes on the 7 classification core protocols under fixed participant-disjoint splits; separates within-family parameter scaling, fixed-parameter corpus scaling, and cross-family comparisons. Parameter counts are loaded encoder parameter totals (in millions). Does not extrapolate to full fine-tuning or clinical scaling laws.",
        "ladders": {
            "labram_quark_params": {
                "title": "LaBraM at Scale (Quark): 5.8M to 1,967.6M parameters (338x)",
                "rows": quark_rows,
                "paired_contrasts": quark_contrasts,
            },
            "labram_fixed_param_corpus": {
                "title": "LaBraM at Scale (46.3M fixed): Quark-L vs Atom-L vs Molecule-L",
                "rows": corpus_rows,
            },
            "reve_params": {
                "title": "REVE family: Small (12.7M) vs Base (69.2M) vs Large (390.0M)",
                "rows": reve_rows,
            },
            "steegformer_params": {
                "title": "ST-EEGFormer family: Small (25.3M) to LargeV2 (302.6M)",
                "rows": steeg_rows,
            },
            "luna_params": {
                "title": "LUNA family: Base (6.6M) vs Large (40.4M)",
                "rows": luna_rows,
            },
        },
    }
    return payload, [fc_p, fm_p, fp_p]


def build_auditory_attention() -> tuple[dict, list[Path]]:
    p1 = RAW / "aad_3cohort_cpu_aggregate.json"
    p2 = RAW / "aad_ci_lag_ablation_cpu_aggregate.json"
    p3 = RAW / "w3_who_does_not_respond_aggregate.json"
    d1 = json.loads(p1.read_text())
    d2 = json.loads(p2.read_text())
    d3 = json.loads(p3.read_text()).get("aad_3cohort_non_responders", {})

    cohorts_out = {}
    for cid, meta in d1["cohorts"].items():
        ag = meta["aggregate"]
        nr = d3.get(cid, {})
        cohorts_out[cid] = {
            "zenodo_record_id": meta["zenodo_record_id"],
            "license": meta["license"],
            "n_participants": ag["n_subjects"],
            "active_channels_mean": ag["n_valid_channels_mean"],
            "active_channels_range": [ag["n_valid_channels_min"], ag["n_valid_channels_max"]],
            "offline_loto": {
                "full_trial_acc_pct": pct(ag["offline_loto"]["full_trial_acc"]["mean"]),
                "full_trial_sd_pp": pct(ag["offline_loto"]["full_trial_acc"]["sd"]),
                "windows_acc_pct": {w: pct(v["mean"]) for w, v in ag["offline_loto"]["window_acc"].items()},
                "r_attended": ag["offline_loto"]["r_attended"]["mean"],
                "r_distractor": ag["offline_loto"]["r_distractor"]["mean"],
                "delta_r": ag["offline_loto"]["delta_r"]["mean"],
            },
            "causal_loto": {
                "full_trial_acc_pct": pct(ag["causal_loto"]["full_trial_acc"]["mean"]),
                "windows_acc_pct": {w: pct(v["mean"]) for w, v in ag["causal_loto"]["window_acc"].items()},
                "delta_10s_vs_offline_pp": pct(ag["causal_minus_offline_10s_acc"]["mean"]),
            },
            "ss_to_cs_transfer": {
                "full_trial_acc_pct": pct(ag["ss_to_cs_offline"]["full_trial_acc"]["mean"]),
                "windows_acc_pct": {w: pct(v["mean"]) for w, v in ag["ss_to_cs_offline"]["window_acc"].items()},
                "delta_10s_vs_cs_loto_pp": pct(ag["ss_transfer_minus_cs_loto_10s_acc"]["mean"]),
            },
            "non_responders_10s_p05_pct": nr.get("win10s_pct_non_responders_p05"),
            "non_responders_10s_p05_count": nr.get("win10s_non_responders_p05"),
            "non_responders_10s_p01_pct": nr.get("win10s_pct_non_responders_p01"),
        }

    lag_out = {}
    for cid, cval in d2["cohorts"].items():
        lag_out[cid] = {
            "n_participants": cval["n_subjects"],
            "regimes": {
                rname: {
                    "full_trial_acc_pct": pct(rv["full_trial_acc"]),
                    "acc_60s_pct": pct(rv["acc_60s"]),
                    "acc_10s_pct": pct(rv["acc_10s"]),
                    "r_attended": rv["r_attended"],
                    "r_distractor": rv["r_distractor"],
                    "delta_r": rv["delta_r"],
                }
                for rname, rv in cval["regimes"].items()
            },
        }

    payload = {
        "schema_version": "1.0.0",
        "release_id": f"auditory-attention-{RELEASE_DATE.replace('-', '')}",
        "release_date": RELEASE_DATE,
        "backend": "Local Ubuntu / CPU (pure CPU, zero GPU)",
        "safeguards": [
            "Audio auxiliary rows 31 and 32 strictly dropped per official dataset documentation.",
            "Cochlear-implant magnet-removed channels (taken_out_indices) and flat references excluded per participant.",
            "Nested leave-one-competing-trial-out Ridge TRF (1-8 Hz, 64 Hz, lags 0-250 ms) with alpha selected strictly inside training folds.",
        ],
        "cohorts": cohorts_out,
        "ci_rf_artifact_lag_ablation": lag_out,
    }
    return payload, [p1, p2, p3]


def build_neural_or_artifact() -> tuple[dict, list[Path]]:
    p1 = RAW / "w1_neural_or_artifact_aggregate.json"
    d1 = json.loads(p1.read_text())
    protos = []
    for pr in d1["protocols"]:
        primary_model = "xdawn_lda" if pr["kind"] == "erp" else "ts_lr"
        m = pr["models"][primary_model]
        arms = {}
        for aname, aval in m.items():
            entry = {
                "score_pct": pct(aval["score"]["mean"]),
                "ci95_pct": pct_ci(aval["score"]["ci95"]),
            }
            if "delta_vs_baseline" in aval:
                dv = aval["delta_vs_baseline"]
                entry["delta_pp"] = pct(dv["mean"])
                entry["delta_ci95_pp"] = pct_ci(dv["ci95"])
                entry["resolved"] = dv["resolved"]
            arms[aname] = entry
        protos.append({
            "protocol": pr["protocol"],
            "kind": pr["kind"],
            "n_participants": pr["n_subjects"],
            "n_classes": pr["n_classes"],
            "chance_pct": pct(pr["chance"]),
            "n_channels_total": pr["n_channels_total"],
            "n_channels_rim": pr["n_channels_rim"],
            "primary_model": primary_model,
            "arms": arms,
        })
    payload = {
        "schema_version": "1.0.0",
        "release_id": f"neural-or-artifact-{RELEASE_DATE.replace('-', '')}",
        "release_date": RELEASE_DATE,
        "backend": "Local Ubuntu / CPU (5-fold participant-disjoint CV, 10,000 paired bootstrap draws)",
        "protocols": protos,
    }
    return payload, [p1]


def build_online_adaptation() -> tuple[dict, list[Path]]:
    p1 = RAW / "w2_online_tta_aggregate.json"
    p2 = RAW / "w2b_order_ablation.json"
    d1 = json.loads(p1.read_text())
    d2 = json.loads(p2.read_text())

    protos = []
    for pr in d1["protocols"]:
        regs = {}
        for rname, rv in pr["regimes"].items():
            entry = {
                "score_pct": pct(rv["score"]["mean"]),
                "ci95_pct": pct_ci(rv["score"]["ci95"]),
            }
            if "delta_vs_static" in rv:
                dv = rv["delta_vs_static"]
                entry["delta_pp"] = pct(dv["mean"])
                entry["delta_ci95_pp"] = pct_ci(dv["ci95"])
                entry["resolved"] = dv["resolved"]
                entry["n_harmed_5pp"] = dv["n_harmed_5pp"]
                entry["n_helped_5pp"] = dv["n_helped_5pp"]
            if "median_update_ms" in rv:
                entry["median_update_ms"] = rv["median_update_ms"]
            regs[rname] = entry
        protos.append({
            "protocol": pr["protocol"],
            "stream_note": pr["stream_note"],
            "n_participants": pr["n_subjects"],
            "n_classes": pr["n_classes"],
            "chance_pct": pct(pr["chance"]),
            "regimes": regs,
        })

    order_rows = []
    for pid, vals in d2.items():
        order_rows.append({
            "protocol": pid,
            "static_pct": pct(vals["static"]),
            "ema_ea_chronological_pct": pct(vals["emaEA_chronological"]),
            "ema_ea_shuffled_pct": pct(vals["emaEA_shuffled_interleaved"]),
            "shuffle_inflation_pp": pct(vals["shuffle_minus_chrono"]),
        })

    payload = {
        "schema_version": "1.0.0",
        "release_id": f"online-adaptation-{RELEASE_DATE.replace('-', '')}",
        "release_date": RELEASE_DATE,
        "backend": "Local Ubuntu / CPU (strictly causal trial-by-trial updates, zero target labels, zero backprop)",
        "protocols": protos,
        "chronological_vs_shuffled_control": order_rows,
    }
    return payload, [p1, p2]


def build_who_does_not_respond() -> tuple[dict, list[Path]]:
    p1 = RAW / "w3_who_does_not_respond_aggregate.json"
    d1 = json.loads(p1.read_text())

    rows = []
    for proto, pdata in d1["protocols"].items():
        base_k = pdata["baseline_model"]
        models = pdata["models"]
        best_k = max(models, key=lambda k: models[k]["mean_bal_acc"])
        b = models[base_k]
        t = models[best_k]
        resc = pdata["rescue_vs_baseline"].get(best_k, {})
        rows.append({
            "protocol": proto,
            "n_participants": pdata["n_subjects"],
            "n_classes": pdata["n_classes"],
            "chance_pct": pct(1.0 / pdata["n_classes"]),
            "baseline_model": base_k,
            "baseline_mean_pct": pct(b["mean_bal_acc"]),
            "baseline_nr_p05_count": b["n_non_responders_p05"],
            "baseline_nr_p05_pct": b["pct_non_responders_p05"],
            "top_model": best_k,
            "top_mean_pct": pct(t["mean_bal_acc"]),
            "top_nr_p05_count": t["n_non_responders_p05"],
            "top_nr_p05_pct": t["pct_non_responders_p05"],
            "rescued_above_chance": resc.get("rescued_above_chance_p05", 0),
            "dropped_to_chance": resc.get("dropped_to_chance_p05", 0),
            "delta_among_non_responders_pp": pct(resc.get("mean_delta_among_baseline_non_responders")),
            "delta_among_responders_pp": pct(resc.get("mean_delta_among_baseline_responders")),
        })

    payload = {
        "schema_version": "1.0.0",
        "release_id": f"who-does-not-respond-{RELEASE_DATE.replace('-', '')}",
        "release_date": RELEASE_DATE,
        "method": "Exact one-sided per-participant binomial test against protocol chance (alpha=0.05 and alpha=0.01); strictly aggregate cohort counts only.",
        "core_protocols": rows,
        "aad_3cohort_10s": d1.get("aad_3cohort_non_responders", {}),
    }
    return payload, [p1]


def build_real_world_multimodal() -> tuple[dict, list[Path]]:
    p4 = RAW / "w4_daily_motion_imu_aggregate.json"
    p5 = RAW / "w5_hybrid_eeg_fnirs_aggregate.json"
    p6 = RAW / "w6_on_device_quantization_aggregate.json"
    pbt = RAW / "braintreebank_seeg_cpu_results.json"
    pfh = RAW / "falcon_h2_cpu_diagnostic.json"

    d4 = json.loads(p4.read_text())
    d5 = json.loads(p5.read_text())
    d6 = json.loads(p6.read_text())
    dbt = json.loads(pbt.read_text())
    dfh = json.loads(pfh.read_text())

    # W4: ds009136 Daily Motion + IMU
    w4_conds = []
    for ck, cv in d4["conditions"].items():
        w4_conds.append({
            "condition": ck,
            "raw_auc": cv["raw_eeg_auc"]["mean"],
            "raw_auc_ci95": cv["raw_eeg_auc"]["ci95"],
            "imu_reg_auc": cv["imu_regressed_eeg_auc"]["mean"],
            "imu_reg_delta": cv["imu_regression_delta_vs_raw"]["mean"],
            "imu_reg_resolved": cv["imu_regression_delta_vs_raw"]["resolved"],
            "acc_control_auc": cv["acc_only_negative_control_auc"]["mean"],
            "imu_r2": cv["imu_explained_eeg_variance_r2"],
            "eeg_rms_db_vs_stationary": cv.get("eeg_rms_inflation_db_vs_stationary", {}).get("mean"),
            "drop_vs_stationary": cv.get("motion_drop_vs_stationary", {}).get("mean"),
        })
    w4_abstain = [
        {
            "coverage_pct": int(round(v["coverage"] * 100)),
            "imu_gated_auc": v["imu_gated_raw_eeg_auc"]["mean"],
            "eeg_rms_gated_auc": v["eeg_rms_gated_raw_eeg_auc"]["mean"],
            "delta_imu_vs_full": v["delta_imu_gate_vs_cov100"]["mean"] if v.get("delta_imu_gate_vs_cov100") else 0.0,
        }
        for v in d4["selective_abstention_pooled_motion"].values()
    ]

    # W5: ds007554 Hybrid EEG + fNIRS + ECG
    w5_wins = []
    for wk, wv in d5["windows"].items():
        cs, ws = wv["cross_subject_3class"], wv["within_subject_chrono_3class"]
        w5_wins.append({
            "window_sec": wv["window_sec"],
            "cross_subject": {
                "eeg_pct": pct(cs["eeg_only"]["mean"]),
                "fnirs_pct": pct(cs["fnirs_only"]["mean"]),
                "hybrid_pct": pct(cs["hybrid_blend"]["mean"]),
                "hybrid_delta_pp": pct(cs["delta_hybrid_blend_vs_eeg"]["mean"]),
                "ecg_control_pct": pct(cs["ecg_only_control"]["mean"]),
            },
            "within_subject_chrono": {
                "eeg_pct": pct(ws["eeg_only"]["mean"]),
                "fnirs_pct": pct(ws["fnirs_only"]["mean"]),
                "hybrid_pct": pct(ws["hybrid_blend"]["mean"]),
                "hybrid_delta_pp": pct(ws["delta_hybrid_blend_vs_eeg"]["mean"]),
                "ecg_control_pct": pct(ws["ecg_only_control"]["mean"]),
            },
        })

    # W6: On-device INT8 quantization
    w6_core = []
    for r in d6["core_protocols"]:
        b = r["mcu_budget_eegnet"]
        c, sp = r["clean_test"], r["outlier_pop_stress_test"]
        w6_core.append({
            "protocol": r["protocol"],
            "n_participants": r["n_subjects"],
            "flash_fp32_kb": b["flash_fp32_kb"],
            "flash_int8_kb": b["flash_int8_kb"],
            "peak_sram_int8_kb": b["peak_act_sram_int8_kb"],
            "fits_cortex_m7_512kb": b["fits_cortex_m7_512kb_sram_int8"],
            "dsp_share_pct": b["dsp_share_of_total_pct"],
            "clean_fp32_pct": pct(c["fp32"]["score"]["mean"]),
            "clean_minmax_int8_delta_pp": pct(c["int8_ptq_minmax"]["delta_vs_fp32"]["mean"]),
            "clean_clipped_int8_delta_pp": pct(c["int8_ptq_clipped_p995"]["delta_vs_fp32"]["mean"]),
            "clean_w4a8_delta_pp": pct(c["w4a8_clipped"]["delta_vs_fp32"]["mean"]),
            "pop_fp32_pct": pct(sp["fp32"]["score"]["mean"]),
            "pop_minmax_int8_delta_pp": pct(sp["int8_ptq_minmax"]["delta_vs_fp32"]["mean"]),
            "pop_clipped_int8_delta_pp": pct(sp["int8_ptq_clipped_p995"]["delta_vs_fp32"]["mean"]),
        })
    r9 = d6["real_dry_motion_ds009136"]
    w6_real = {
        "dataset": "OpenNeuro ds009136 (real unclipped dry-EEG test)",
        "n_participants": r9["n_subjects"],
        "stationary_fp32_auc": r9["stationary_real_dry"]["fp32"]["auc"]["mean"],
        "stationary_clipped_int8_delta": r9["stationary_real_dry"]["int8_ptq_clipped_p995"]["delta_vs_fp32"]["mean"],
        "motion_fp32_auc": r9["daily_motion_real_dry"]["fp32"]["auc"]["mean"],
        "motion_clipped_int8_delta": r9["daily_motion_real_dry"]["int8_ptq_clipped_p995"]["delta_vs_fp32"]["mean"],
    }

    # Brain Treebank sEEG (STRICTLY anonymized — zero sub_X IDs!)
    bt_isc_vals = [
        p["oof_speech_trace_isc_r"]
        for mv in dbt["shared_movie_inter_subject_speech_isc"].values()
        for p in mv
    ]
    bt_cm = dbt["within_patient_cross_movie_sub7"]
    bt_clean = {
        "dataset": "Brain Treebank (CC BY 4.0, shared-movie intracranial sEEG subset)",
        "n_unique_patients": dbt["aggregate"]["n_unique_patients"],
        "n_movie_trials": dbt["aggregate"]["n_trials"],
        "total_valid_electrodes": dbt["aggregate"]["total_valid_electrodes"],
        "chrono_roc_auc": dbt["aggregate"]["chrono_roc_auc_mean"],
        "chrono_bal_acc_pct": pct(dbt["aggregate"]["chrono_bal_acc_mean"]),
        "random_roc_auc": dbt["aggregate"]["random_roc_auc_mean"],
        "random_inflation_auc": dbt["aggregate"]["inflation_roc_auc_mean"],
        "trials_inflated_by_random_split": f"{sum(1 for t in dbt['trials'] if t['random_minus_chrono_roc_auc'] > 0)}/{len(dbt['trials'])}",
        "speech_fraction_ridge_r": dbt["aggregate"]["speech_ridge_r_mean"],
        "dual_movie_patient_transfer": {
            "n_shared_electrodes": bt_cm["cars2_to_megamind"]["n_shared_electrodes"],
            "movie_a_to_b_auc": bt_cm["cars2_to_megamind"]["roc_auc"],
            "movie_a_to_b_bal_acc_pct": pct(bt_cm["cars2_to_megamind"]["bal_acc"]),
            "movie_b_to_a_auc": bt_cm["megamind_to_cars2"]["roc_auc"],
            "movie_b_to_a_bal_acc_pct": pct(bt_cm["megamind_to_cars2"]["bal_acc"]),
        },
        "shared_movie_isc_pairs": len(bt_isc_vals),
        "shared_movie_isc_range_r": [round(min(bt_isc_vals) + 1e-12, 3), round(max(bt_isc_vals), 3)],
        "shared_movie_isc_mean_r": round(sum(bt_isc_vals) / len(bt_isc_vals), 3),
    }

    # FALCON H2 17-month drift + exact leakage audit (strictly aggregate)
    fh_leak = dfh["minival_leakage_audit"]
    fh_drift = dfh["population_drift_over_17_months"]
    fh_clean = {
        "dataset": "FALCON H2 (DANDI 000950 v0.241029.1403, CC BY 4.0, 192-ch intracortical handwriting)",
        "n_sessions": fh_drift["sessions_total"],
        "span_days": fh_drift["total_days"],
        "n_session_pairs": sum(v["n_pairs"] for v in fh_drift["by_lag_bucket"].values()),
        "exact_minival_calib_overlap_arrays": f"{fh_leak['exact_spike_array_matches_in_calib']}/{fh_leak['total_minival_trials']}",
        "exact_minival_calib_overlap_sessions": f"{fh_leak['sessions_affected']}/{fh_leak['sessions_total']}",
        "drift_by_gap_days": fh_drift["by_lag_bucket"],
    }

    payload = {
        "schema_version": "1.0.0",
        "release_id": f"real-world-multimodal-{RELEASE_DATE.replace('-', '')}",
        "release_date": RELEASE_DATE,
        "backend": "Local Ubuntu / CPU (pure CPU, zero GPU)",
        "daily_motion_imu_ds009136": {
            "dataset": d4["dataset"],
            "n_participants": d4["n_subjects"],
            "n_stationary_trials": d4["n_stationary_trials_total"],
            "conditions": w4_conds,
            "selective_abstention": w4_abstain,
        },
        "hybrid_eeg_fnirs_ds007554": {
            "dataset": d5["dataset"],
            "tasks_3class": d5["tasks_3class"],
            "chance_pct": 33.3,
            "n_participants_eeg_fnirs": d5["n_subjects_eeg_fnirs"],
            "n_participants_ecg": d5["n_subjects_with_ecg"],
            "windows": w5_wins,
        },
        "on_device_quantization": {
            "core_protocols": w6_core,
            "real_dry_motion": w6_real,
        },
        "brain_treebank_seeg": bt_clean,
        "falcon_h2_intracortical_drift": fh_clean,
    }
    return payload, [p4, p5, p6, pbt, pfh]


def main() -> None:
    print(f"=== Exporting {RELEASE_DATE} Pure-CPU Flagship & GEO Artifacts ===")
    builders = [
        ("model-scaling", "model-scaling-20261129.json", build_model_scaling),
        ("auditory-attention", "auditory-attention-20261129.json", build_auditory_attention),
        ("neural-or-artifact", "neural-or-artifact-20261129.json", build_neural_or_artifact),
        ("online-adaptation", "online-adaptation-20261129.json", build_online_adaptation),
        ("who-does-not-respond", "who-does-not-respond-20261129.json", build_who_does_not_respond),
        ("real-world-multimodal", "real-world-multimodal-20261129.json", build_real_world_multimodal),
    ]
    for slug, fname, fn in builders:
        payload, srcs = fn()
        write_artifact(slug, fname, payload, srcs)
    print("All 6 release artifacts exported cleanly.")


if __name__ == "__main__":
    main()
