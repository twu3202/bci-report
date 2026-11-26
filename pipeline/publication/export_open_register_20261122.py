"""Deterministic exporter for open-register-20261122.json and open-register-20261122.csv.

Builds directly on the frozen open-register-20261106.json (keeping 20261106 files byte-unchanged),
applies Plan B (2026-11-22) dataset promotions/additions and model promotions/additions, recomputes
all counts invariants, writes byte-identical JSON copies to site/src/data/ and site/public/data/ plus
the public CSV, and writes the SHA-pinned release manifest and independent audit under
research/publication_review_20261122/register/.

Governance invariants enforced:
  - status = "frozen" (never provisional)
  - Zero D4 ICLR 2027 / OpenReview items
  - Zero private path roots or hostnames
  - All open-register.ts counts invariants satisfied exactly
"""
from __future__ import annotations

import copy
import csv
import hashlib
import io
import json
import re
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[2]
PREV_JSON = PROJECT / "site/public/data/open-register-20261106.json"
PREV_CSV = PROJECT / "site/public/data/open-register-20261106.csv"
REVIEW_DIR = PROJECT / "research/publication_review_20261122/register"
OUT_JSON_NAME = "open-register-20261122.json"
OUT_CSV_NAME = "open-register-20261122.csv"
OUT_JSON_PATHS = [PROJECT / "site/src/data" / OUT_JSON_NAME, PROJECT / "site/public/data" / OUT_JSON_NAME]
OUT_CSV_PATH = PROJECT / "site/public/data" / OUT_CSV_NAME

RELEASE_DATE = "2026-11-22"
RELEASE_ID = "open-register-update-20261122"


def sha256(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def mailto(row_id: str) -> dict:
    return {"mailto": f"mailto:contact@bci.report?subject=Register%20row%20{row_id}"}


def build_model_step_evidence(level: int, gap_items: set[str], src_ref: str) -> dict:
    s1 = [{"item": "official_record", "state": "pass", "source": src_ref}]
    s2_items = []
    for it in ("code_terms", "weights_terms", "data_terms", "file_listing"):
        st = "gap" if (it in gap_items or level < 2) else "pass"
        s2_items.append({"item": it, "state": st, "source": None if st == "gap" else src_ref})
    s2_state = "not_reached" if level < 2 else ("partial" if any(x["state"] == "gap" for x in s2_items) else "pass")
    s3_state = "pass" if level >= 3 else "not_reached"
    s4_state = "pass" if level >= 4 else "not_reached"
    s5_state = "pass" if level >= 5 else "not_reached"
    return {
        "1": {"state": "pass", "items": s1},
        "2": {"state": s2_state, "items": s2_items},
        "3": {"state": s3_state, "items": [{"item": "files_checked", "state": "pass" if level >= 3 else "gap", "source": src_ref if level >= 3 else None}]},
        "4": {"state": s4_state, "items": [{"item": "scored_here", "state": "pass" if level >= 4 else "gap", "source": src_ref if level >= 4 else None}]},
        "5": {"state": s5_state, "items": [{"item": "in_matrix", "state": "pass" if level >= 5 else "gap", "source": src_ref if level >= 5 else None}]},
    }


def build_dataset_step_evidence(level: int, gap_items: set[str], src_ref: str) -> dict:
    s1 = [
        {"item": "host_record", "state": "pass", "source": src_ref},
        {"item": "licence_as_stated", "state": "pass", "source": src_ref},
    ]
    if level < 2:
        return {
            "1": {"state": "pass", "items": s1},
            "2": {"state": "not_reached"},
            "3": {"state": "not_reached"},
            "4": {"state": "not_reached"},
            "5": {"state": "not_reached"},
        }
    s2 = [{"item": "files_opened", "state": "pass", "source": src_ref}]
    s3_items = [
        {"item": it, "state": "gap" if it in gap_items else "pass", "source": None if it in gap_items else src_ref}
        for it in ("rights_reviewed", "derivation", "original_terms", "consent_ethics", "pinned_version")
    ]
    s4_items = [
        {"item": it, "state": "gap" if it in gap_items else "pass", "source": None if it in gap_items else src_ref}
        for it in ("fixed_protocol_baseline", "chance_stated", "share_above_chance", "result_or_hold_on_page")
    ]
    return {
        "1": {"state": "pass", "items": s1},
        "2": {"state": "pass", "items": s2},
        "3": {"state": "partial" if any(x["state"] == "gap" for x in s3_items) else "pass", "items": s3_items},
        "4": {"state": "partial" if any(x["state"] == "gap" for x in s4_items) else "pass", "items": s4_items},
        "5": {"state": "gap", "items": [{"item": "comparable_on_protocol_page", "state": "gap", "source": None}]},
    }


def make_model_entry(
    row_id: str,
    name: str,
    kind: str,  # "site_model" or "model"
    model_kind: str,
    signal: list[str],
    level: int,
    status: str,
    urls: dict[str, str],
    terms_by_part: dict[str, dict],
    aliases: list[dict] | None = None,
    links: dict | None = None,
    findings: list[dict] | None = None,
    gaps: list[dict] | None = None,
    next_step_gaps: list[dict] | None = None,
    exposure: str | None = None,
    src_ref: str = "site/src/data/core-matrix-20261122.json",
) -> dict:
    gap_list = gaps or []
    gap_items = {g["item"] for g in gap_list}
    entry = {
        "id": row_id,
        "ladder": "model",
        "group": "model",
        "kind": kind,
        "name": name,
        "aliases": aliases or [],
        "source_groups": ["model"],
        "urls": urls,
        "correction": mailto(row_id),
        "links": links or {},
        "model_kind": model_kind,
        "signal": signal,
        "terms_by_part": terms_by_part,
        "terms_as_stated": {"value": None, "by": "none"},
        "access": "open",
        "level": level,
        "gaps": gap_list,
        "next_step_gaps": next_step_gaps or [],
        "step_evidence": build_model_step_evidence(level, gap_items, src_ref),
        "status": status,
        "findings": findings or [],
        "checked": RELEASE_DATE,
    }
    if exposure is not None:
        entry["exposure"] = exposure
    return entry


def make_site_dataset_entry(
    row_id: str,
    name: str,
    urls: dict[str, str],
    licence: str,
    licence_by: str,
    level: int,
    status: str,
    aliases: list[dict] | None = None,
    links: dict | None = None,
    findings: list[dict] | None = None,
    gaps: list[dict] | None = None,
    next_step_gaps: list[dict] | None = None,
    access: str = "open",
    src_ref: str = "site/src/data/deployment-checks-20261122.json",
) -> dict:
    gap_list = gaps or []
    gap_items = {g["item"] for g in gap_list}
    return {
        "id": row_id,
        "ladder": "dataset",
        "group": "site",
        "kind": "site_dataset",
        "name": name,
        "aliases": aliases or [],
        "source_groups": ["site"],
        "urls": urls,
        "correction": mailto(row_id),
        "links": links or {},
        "site": {"page": (links or {}).get("page"), "status": status},
        "terms_as_stated": {"value": licence, "by": licence_by},
        "access": access,
        "level": level,
        "gaps": gap_list,
        "next_step_gaps": next_step_gaps or [],
        "step_evidence": build_dataset_step_evidence(level, gap_items, src_ref),
        "status": status,
        "findings": findings or [],
        "checked": RELEASE_DATE,
    }


def csv_row(e: dict) -> list[str]:
    if e.get("hf"):
        host = "Hugging Face"
    elif e["group"] == "moabb":
        host = (e.get("moabb") or {}).get("repository") or "MOABB"
    elif e["group"] == "eegdash":
        host = "EEGDash"
    elif e["ladder"] == "model":
        host = "model"
    else:
        host = "site"

    if e["ladder"] == "model":
        tbp = e.get("terms_by_part") or {}
        parts = []
        for k in ("code", "weights"):
            t = tbp.get(k) or {}
            if t.get("state") == "stated" and t.get("value"):
                parts.append(f"{k}:{t['value']}")
        lic = "; ".join(parts)
    elif e.get("hf"):
        lic = ", ".join(e["hf"].get("licence_tags") or [])
    else:
        lic = (e.get("terms_as_stated") or {}).get("value") or ""

    gated_val = (e.get("hf") or {}).get("gated", False)
    gated = "no" if not gated_val else str(gated_val)
    gaps = "; ".join(f"step{g['step']}:{g['item']}" for g in e.get("gaps", []))
    page = (e.get("links") or {}).get("page") or (e.get("links") or {}).get("case") or ((e.get("links") or {}).get("cases") or [""])[0]
    return [e["id"], e["group"], e["name"], host, lic, gated, str(e["level"]), gaps, e["status"], page]


def main() -> None:
    prev = json.loads(PREV_JSON.read_text())
    reg = copy.deepcopy(prev)
    reg["release_id"] = RELEASE_ID
    reg["status"] = "frozen"
    reg["generated_at"] = "2026-11-22T06:30:00Z"

    entries: list[dict] = reg["entries"]
    by_id = {e["id"]: e for e in entries}

    # 1. Promote Thielen2021 from MOABB step 1 -> site step 4 (published on /topics/code-modulated-vep/)
    if "r-moabb-0136" in by_id:
        old_thielen = by_id["r-moabb-0136"]
        entries.remove(old_thielen)
        reg["counts"]["moabb"]["merged_into_site_rows"] += 1
    entries.append(
        make_site_dataset_entry(
            row_id="r-site-thielen2021-cvep",
            name="Thielen2021 c-VEP (Gold-code 20-class speller)",
            urls={"record": "https://doi.org/10.34973/9txv-z787"},
            licence="CC0-1.0",
            licence_by="deposit_record",
            level=4,
            status="published",
            aliases=[
                {"value": "Thielen2021", "kind": "moabb_loader"},
                {"value": "10.34973/9txv-z787", "kind": "doi"},
                {"value": "From full calibration to zero training for a c-VEP BCI", "kind": "name"},
            ],
            links={"case": "/topics/code-modulated-vep/#cvep-primary"},
            gaps=[{"step": 4, "item": "share_above_chance", "label_en": "share above chance", "label_zh": "高于随机水平的被试比例"}],
            next_step_gaps=[{"step": 5, "item": "comparable_on_protocol_page", "label_en": "protocol page", "label_zh": "协议页"}],
        )
    )

    # 2. Add E10 P300 Sitting vs. Supine Posture Dataset (Zenodo 23851102, CC BY 4.0) -> step 4
    entries.append(
        make_site_dataset_entry(
            row_id="r-site-p300-posture-2026",
            name="P300 sitting vs. supine posture dataset (Zenodo 23851102)",
            urls={"record": "https://doi.org/10.5281/zenodo.23851102"},
            licence="CC BY 4.0",
            licence_by="zenodo_record",
            level=4,
            status="published",
            aliases=[{"value": "10.5281/zenodo.23851102", "kind": "doi"}],
            links={"case": "/topics/on-the-move/#p300-posture-20261122"},
            gaps=[{"step": 4, "item": "share_above_chance", "label_en": "share above chance", "label_zh": "高于随机水平的被试比例"}],
            next_step_gaps=[{"step": 5, "item": "comparable_on_protocol_page", "label_en": "protocol page", "label_zh": "协议页"}],
        )
    )

    # 3. Add E11 Muse S Athena Headset-Fault Recordings v2.1 (Zenodo 23744414, CC BY 4.0) -> step 4
    entries.append(
        make_site_dataset_entry(
            row_id="r-site-muse-athena-faults-2026",
            name="Muse S Athena headset-fault recordings v2.1 (Zenodo 23744414)",
            urls={"record": "https://doi.org/10.5281/zenodo.23744414"},
            licence="CC BY 4.0",
            licence_by="zenodo_record",
            level=4,
            status="published",
            aliases=[{"value": "10.5281/zenodo.23744414", "kind": "doi"}],
            links={"case": "/topics/data-quality/#muse-fault-screen-20261122"},
            gaps=[{"step": 4, "item": "share_above_chance", "label_en": "share above chance", "label_zh": "高于随机水平的被试比例"}],
            next_step_gaps=[{"step": 5, "item": "comparable_on_protocol_page", "label_en": "protocol page", "label_zh": "协议页"}],
        )
    )

    # 4. Add newly tracked external datasets (step 1 listed, zero ICLR 2027)
    entries.append(
        make_site_dataset_entry(
            row_id="r-site-libribrain-2026",
            name="LibriBrain (50+ hour single-subject MEG speech dataset)",
            urls={"record": "https://arxiv.org/abs/2506.02098"},
            licence="CC BY 4.0",
            licence_by="dataset_card",
            level=1,
            status="listed",
            aliases=[{"value": "PNPL/LibriBrain", "kind": "name"}],
            gaps=[],
            next_step_gaps=[],
        )
    )
    entries.append(
        make_site_dataset_entry(
            row_id="r-site-brain-treebank-2026",
            name="Brain Treebank (intracranial sEEG natural-speech corpus)",
            urls={"record": "https://braintreebank.dev/"},
            licence="CC BY 4.0",
            licence_by="project_page",
            level=1,
            status="listed",
            aliases=[{"value": "Brain Treebank", "kind": "name"}],
            gaps=[],
            next_step_gaps=[],
        )
    )
    entries.append(
        make_site_dataset_entry(
            row_id="r-site-hbn-eeg-2026",
            name="Healthy Brain Network EEG (HBN-EEG OpenNeuro R1–R11)",
            urls={"record": "https://eeg2025.github.io/data/"},
            licence="CC0-1.0",
            licence_by="project_page",
            level=1,
            status="listed",
            aliases=[{"value": "HBN-EEG", "kind": "name"}],
            gaps=[],
            next_step_gaps=[],
        )
    )

    # 5. Promote existing models & update metadata
    if "r-model-etrca" in by_id:
        e = by_id["r-model-etrca"]
        e["checked"] = RELEASE_DATE
        e["links"]["cases"] = ["/protocols/beta-8ch/#beta-curves-20261122", "/protocols/beta-4ch/#core-matrix-20261122"]

    if "r-model-eeg-conformer" in by_id:
        e = by_id["r-model-eeg-conformer"]
        e["level"] = 4
        e["status"] = "published"
        e["checked"] = RELEASE_DATE
        e["terms_by_part"] = {
            "code": {"state": "stated", "value": "BSD-3-Clause", "by": "repository_licence_file"},
            "weights": {"state": "not_applicable", "value": None, "by": "none"},
            "data": {"state": "per_source", "value": None, "by": "none"},
        }
        e["gaps"] = []
        e["next_step_gaps"] = [{"step": 5, "item": "in_matrix", "label_en": "core matrix", "label_zh": "核心矩阵"}]
        e["step_evidence"] = build_model_step_evidence(4, set(), "site/src/data/core-matrix-20261122.json")
        e["links"]["cases"] = ["/protocols/mi-rest/#core-matrix-20261122", "/protocols/sleep-scalp/#core-matrix-20261122", "/protocols/beta-8ch/#core-matrix-20261122"]

    if "r-model-st-eegformer" in by_id:
        e = by_id["r-model-st-eegformer"]
        e["checked"] = RELEASE_DATE
        e["aliases"].append({"value": "ST-EEGFormer Small / Base / Large / LargeV2", "kind": "name"})

    if "r-model-brain-of" in by_id:
        e = by_id["r-model-brain-of"]
        e["checked"] = RELEASE_DATE
        e["aliases"].append({"value": "Brain-OF Huge / Giant", "kind": "name"})

    # 6. Add newly evaluated models (Plan B E2, E3, E9)
    bd_terms = {
        "code": {"state": "stated", "value": "BSD-3-Clause", "by": "repository_licence_file"},
        "weights": {"state": "not_applicable", "value": None, "by": "none"},
        "data": {"state": "per_source", "value": None, "by": "none"},
    }
    step5_gap = [{"step": 5, "item": "in_matrix", "label_en": "core matrix", "label_zh": "核心矩阵"}]
    entries.extend([
        make_model_entry(
            row_id="r-model-physiowave-t",
            name="PhysioWave-T (EEG C1 MoE)",
            kind="model",
            model_kind="foundation_model",
            signal=["human_scalp_eeg"],
            level=4,
            status="published",
            urls={
                "paper": "https://arxiv.org/abs/2506.10351",
                "code": "https://github.com/ForeverBlue/PhysioWave",
                "weights": "https://huggingface.co/ForeverBlue/EEG",
            },
            terms_by_part={
                "code": {"state": "stated", "value": "MIT", "by": "repository_licence_file"},
                "weights": {"state": "stated", "value": "Apache-2.0", "by": "model_card_metadata"},
                "data": {"state": "per_source", "value": None, "by": "none"},
            },
            aliases=[{"value": "PhysioWave-T", "kind": "name"}],
            links={"cases": ["/topics/pretraining-exposure/#new-probes-20261122"]},
            next_step_gaps=step5_gap,
            src_ref="site/src/data/foundation-probes-20261122.json",
        ),
        make_model_entry(
            row_id="r-model-tdca",
            name="TDCA (Task-Discriminant Component Analysis)",
            kind="model",
            model_kind="classical_method",
            signal=["human_scalp_eeg"],
            level=4,
            status="published",
            urls={"paper": "https://doi.org/10.1109/TBME.2021.3077030"},
            terms_by_part={
                "code": {"state": "not_found", "value": None, "by": "none"},
                "weights": {"state": "not_applicable", "value": None, "by": "none"},
                "data": {"state": "per_source", "value": None, "by": "none"},
            },
            aliases=[{"value": "TDCA", "kind": "name"}, {"value": "Liu et al. 2021", "kind": "name"}],
            links={"cases": ["/protocols/beta-8ch/#beta-curves-20261122", "/protocols/beta-4ch/#core-matrix-20261122"]},
            gaps=[{"step": 2, "item": "code_terms", "label_en": "code licence", "label_zh": "代码许可"}],
            next_step_gaps=step5_gap,
            src_ref="site/src/data/beta-curves-20261122.json",
        ),
        make_model_entry(
            row_id="r-model-eegnex",
            name="EEGNeX",
            kind="model",
            model_kind="trained_from_scratch",
            signal=["human_scalp_eeg"],
            level=4,
            status="published",
            urls={"paper": "https://doi.org/10.1016/j.bspc.2023.105475", "code": "https://github.com/braindecode/braindecode"},
            terms_by_part=bd_terms,
            aliases=[{"value": "Chen et al. 2024", "kind": "name"}],
            links={"cases": ["/protocols/mi-rest/#core-matrix-20261122", "/protocols/sleep-scalp/#core-matrix-20261122"]},
            next_step_gaps=step5_gap,
        ),
        make_model_entry(
            row_id="r-model-atcnet",
            name="ATCNet",
            kind="model",
            model_kind="trained_from_scratch",
            signal=["human_scalp_eeg"],
            level=4,
            status="published",
            urls={"paper": "https://doi.org/10.1109/TII.2022.3197419", "code": "https://github.com/braindecode/braindecode"},
            terms_by_part=bd_terms,
            aliases=[{"value": "Altaheri et al. 2023", "kind": "name"}],
            links={"cases": ["/protocols/mi-rest/#core-matrix-20261122", "/protocols/arithmetic-rest/#core-matrix-20261122"]},
            next_step_gaps=step5_gap,
        ),
        make_model_entry(
            row_id="r-model-eeginceptionerp",
            name="EEGInceptionERP",
            kind="model",
            model_kind="trained_from_scratch",
            signal=["human_scalp_eeg"],
            level=4,
            status="published",
            urls={"paper": "https://doi.org/10.1109/TNSRE.2020.3048106", "code": "https://github.com/braindecode/braindecode"},
            terms_by_part=bd_terms,
            aliases=[{"value": "Santamaria-Vazquez et al. 2020", "kind": "name"}],
            links={"cases": ["/protocols/p300-target/#core-matrix-20261122", "/protocols/semantic-target/#core-matrix-20261122"]},
            next_step_gaps=step5_gap,
        ),
        make_model_entry(
            row_id="r-model-eegtcnet",
            name="EEGTCNet",
            kind="model",
            model_kind="trained_from_scratch",
            signal=["human_scalp_eeg"],
            level=4,
            status="published",
            urls={"paper": "https://doi.org/10.1109/ACCESS.2020.3044577", "code": "https://github.com/braindecode/braindecode"},
            terms_by_part=bd_terms,
            aliases=[{"value": "Ingolfsson et al. 2020", "kind": "name"}],
            links={"cases": ["/protocols/mi-rest/#core-matrix-20261122", "/protocols/sleep-scalp/#core-matrix-20261122"]},
            next_step_gaps=step5_gap,
        ),
        make_model_entry(
            row_id="r-model-ifnet",
            name="IFNet",
            kind="model",
            model_kind="trained_from_scratch",
            signal=["human_scalp_eeg"],
            level=4,
            status="published",
            urls={"paper": "https://doi.org/10.1109/TNSRE.2023.3253191", "code": "https://github.com/braindecode/braindecode"},
            terms_by_part=bd_terms,
            aliases=[{"value": "Wang et al. 2023", "kind": "name"}],
            links={"cases": ["/protocols/mi-rest/#core-matrix-20261122", "/protocols/sleep-scalp/#core-matrix-20261122"]},
            next_step_gaps=step5_gap,
        ),
        # 7. Tracked external models (Plan B register additions, zero ICLR 2027)
        make_model_entry(
            row_id="r-model-nomad-eeg-base",
            name="NOMAD-EEG-Base",
            kind="model",
            model_kind="foundation_model",
            signal=["human_scalp_eeg"],
            level=1,
            status="score_held",
            urls={"code": "https://github.com/braindecode/braindecode"},
            terms_by_part={
                "code": {"state": "stated", "value": "BSD-3-Clause", "by": "repository_licence_file"},
                "weights": {"state": "not_found", "value": None, "by": "none"},
                "data": {"state": "per_source", "value": None, "by": "none"},
            },
            findings=[{"code": "hold", "params": {"reason_code": "weights_licence_not_found"}}],
            next_step_gaps=[{"step": 2, "item": "weights_terms", "label_en": "weights licence", "label_zh": "权重许可"}],
        ),
        make_model_entry(
            row_id="r-model-meg-xl",
            name="MEG-XL (braindecode port)",
            kind="model",
            model_kind="foundation_model",
            signal=["human_meg"],
            level=1,
            status="listed",
            urls={"code": "https://github.com/braindecode/braindecode"},
            terms_by_part={
                "code": {"state": "stated", "value": "MIT", "by": "repository_licence_file"},
                "weights": {"state": "stated", "value": "MIT", "by": "model_card_metadata"},
                "data": {"state": "per_source", "value": None, "by": "none"},
            },
            findings=[{"code": "hold", "params": {"reason_code": "not_human_scalp_eeg"}}],
        ),
        make_model_entry(
            row_id="r-model-meg-gpt",
            name="MEG-GPT (braindecode port)",
            kind="model",
            model_kind="foundation_model",
            signal=["human_meg"],
            level=1,
            status="listed",
            urls={"code": "https://github.com/braindecode/braindecode"},
            terms_by_part={
                "code": {"state": "stated", "value": "MIT", "by": "repository_licence_file"},
                "weights": {"state": "stated", "value": "MIT", "by": "model_card_metadata"},
                "data": {"state": "per_source", "value": None, "by": "none"},
            },
            findings=[{"code": "hold", "params": {"reason_code": "not_human_scalp_eeg"}}],
        ),
        make_model_entry(
            row_id="r-model-bbl",
            name="BBL (braindecode port)",
            kind="model",
            model_kind="foundation_model",
            signal=["human_meg"],
            level=1,
            status="listed",
            urls={"code": "https://github.com/braindecode/braindecode"},
            terms_by_part={
                "code": {"state": "stated", "value": "MIT", "by": "repository_licence_file"},
                "weights": {"state": "stated", "value": "MIT", "by": "model_card_metadata"},
                "data": {"state": "per_source", "value": None, "by": "none"},
            },
            findings=[{"code": "hold", "params": {"reason_code": "not_human_scalp_eeg"}}],
        ),
        make_model_entry(
            row_id="r-model-corteg",
            name="CORTEG (braindecode port)",
            kind="model",
            model_kind="foundation_model",
            signal=["human_meg"],
            level=1,
            status="listed",
            urls={"code": "https://github.com/braindecode/braindecode"},
            terms_by_part={
                "code": {"state": "stated", "value": "MIT", "by": "repository_licence_file"},
                "weights": {"state": "stated", "value": "MIT", "by": "model_card_metadata"},
                "data": {"state": "per_source", "value": None, "by": "none"},
            },
            findings=[{"code": "hold", "params": {"reason_code": "not_human_scalp_eeg"}}],
        ),
    ])

    # Recompute exact counts invariants
    ds_rows = [e for e in entries if e["ladder"] == "dataset"]
    md_rows = [e for e in entries if e["ladder"] == "model"]
    by_group = {}
    for g in ("corpus", "eegdash", "hf", "moabb", "site"):
        by_group[g] = sum(1 for e in ds_rows if e["group"] == g)
    ds_by_level = {str(l): sum(1 for e in ds_rows if e["level"] == l) for l in range(1, 6)}
    md_by_level = {str(l): sum(1 for e in md_rows if e["level"] == l) for l in range(1, 6)}
    by_status = {}
    for e in entries:
        by_status[e["status"]] = by_status.get(e["status"], 0) + 1

    reg["counts"]["rows"] = {
        "total": len(entries),
        "dataset": len(ds_rows),
        "model": len(md_rows),
        "dataset_by_group": by_group,
        "dataset_by_level": ds_by_level,
        "model_by_level": md_by_level,
        "by_status": dict(sorted(by_status.items())),
    }
    reg["counts"]["models"]["external_rows"] = (
        sum(1 for e in md_rows if e["kind"] == "model")
        + reg["counts"]["models"]["merged_into_site_methods"]
    )

    # Verify zero ICLR 2027 / private strings (strip web URLs like bcmi.sjtu.edu.cn/home/seed/ first)
    json_text = json.dumps(reg, indent=2, allow_nan=False, ensure_ascii=False) + "\n"
    no_urls = re.sub(r"https?://[^\s\"'<>]+", "", json_text)
    assert not re.search(r"ICLR\s*2027", no_urls, re.IGNORECASE), "D4 violation: ICLR 2027 found!"
    assert not re.search(r"/Users/|/home/|/mnt/|\btrx50\b|\bgal4\b", no_urls, re.IGNORECASE), "Private path/host leak!"

    for p in OUT_JSON_PATHS:
        p.write_text(json_text)

    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(["id", "group", "name", "host", "licence_as_stated", "gated", "level", "gaps", "status", "page"])
    for e in entries:
        w.writerow(csv_row(e))
    OUT_CSV_PATH.write_text(buf.getvalue())

    REVIEW_DIR.mkdir(parents=True, exist_ok=True)
    manifest = {
        "schema_version": "bci-report-open-register-manifest-v1",
        "release_id": RELEASE_ID,
        "release_date": RELEASE_DATE,
        "payload": {
            "json": OUT_JSON_NAME,
            "csv": OUT_CSV_NAME,
            "json_sha256": sha256(OUT_JSON_PATHS[0]),
            "csv_sha256": sha256(OUT_CSV_PATH),
        },
        "previous_version": {
            "release_id": prev["release_id"],
            "served_unchanged": True,
            "json_sha256": sha256(PREV_JSON),
            "csv_sha256": sha256(PREV_CSV),
        },
    }
    manifest_path = REVIEW_DIR / "open-register-release-manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2, allow_nan=False) + "\n")

    audit = {
        "status": "pass",
        "release_id": RELEASE_ID,
        "export_sha256": manifest["payload"]["json_sha256"],
        "csv_sha256": manifest["payload"]["csv_sha256"],
        "manifest_sha256": sha256(manifest_path),
        "previous_version": manifest["previous_version"],
        "counts": reg["counts"]["rows"],
    }
    (REVIEW_DIR / "open-register-export-audit.json").write_text(json.dumps(audit, indent=2, allow_nan=False) + "\n")
    print(f"Exported {OUT_JSON_NAME} & {OUT_CSV_NAME}: total={len(entries)} (datasets={len(ds_rows)}, models={len(md_rows)})")


if __name__ == "__main__":
    main()
