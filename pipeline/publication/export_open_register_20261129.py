"""Deterministic exporter for open-register-20261129.json and open-register-20261129.csv.

Builds directly on the frozen open-register-20261122.json (keeping 20261122 files byte-unchanged),
adds the 2026-11-29 evaluated CC0/CC-BY datasets (Zenodo AAD 3-Cohort n=82, OpenNeuro ds009136,
OpenNeuro ds007554 CMx7-MM, Brain Treebank 5-patient sEEG) and newly tracked 2025-2026 open models
(DIVER-1 MIT update, FEMBA), recomputes every open-register.ts invariant cleanly, and writes
SHA-pinned manifest + audit under research/publication_review_20261129/register/.
"""
from __future__ import annotations

import copy
import csv
import io
import json
import re
import sys
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT / "pipeline/publication"))
import export_open_register_20261122 as prev_exp  # noqa: E402

PREV_JSON = PROJECT / "site/public/data/open-register-20261122.json"
PREV_CSV = PROJECT / "site/public/data/open-register-20261122.csv"
REVIEW_DIR = PROJECT / "research/publication_review_20261129/register"
OUT_JSON_NAME = "open-register-20261129.json"
OUT_CSV_NAME = "open-register-20261129.csv"
OUT_JSON_PATHS = [PROJECT / "site/src/data" / OUT_JSON_NAME, PROJECT / "site/public/data" / OUT_JSON_NAME]
OUT_CSV_PATH = PROJECT / "site/public/data" / OUT_CSV_NAME

RELEASE_DATE = "2026-11-29"
RELEASE_ID = "open-register-update-20261129"
prev_exp.RELEASE_DATE = RELEASE_DATE


def main() -> None:
    prev = json.loads(PREV_JSON.read_text())
    reg = copy.deepcopy(prev)
    reg["release_id"] = RELEASE_ID
    reg["status"] = "frozen"
    reg["generated_at"] = f"{RELEASE_DATE}T00:00:00Z"

    entries: list[dict] = reg["entries"]
    by_id = {e["id"]: e for e in entries}
    step5_ds_gap = [{"step": 5, "item": "comparable_on_protocol_page", "label_en": "protocol page", "label_zh": "协议页"}]

    # 1. Update existing DIVER-1 and promote existing Brain Treebank in place (avoid duplicate rows!)
    for e in entries:
        if e["id"] == "r-model-diver-1":
            e["urls"]["code"] = "https://github.com/DIVER-Project/DIVER-1"
            e["urls"]["weights"] = "https://huggingface.co/braindecode/DIVER-1-1s-small"
            e["terms_by_part"]["code"] = {"state": "stated", "value": "MIT", "by": "repository_licence_file"}
            e["terms_by_part"]["weights"] = {"state": "stated", "value": "MIT", "by": "model_card_metadata"}
            e["access"] = "open"
            e["level"] = 2
            e["findings"] = [
                f for f in e.get("findings", [])
                if not (f.get("code") == "hold" and f.get("params", {}).get("reason_code") == "weights_licence_not_found")
            ]
            e["gaps"] = [
                {"step": 2, "item": "data_terms", "label_en": "data terms", "label_zh": "数据条款"},
                {"step": 2, "item": "file_listing", "label_en": "file listing", "label_zh": "文件列表"},
            ]
            e["next_step_gaps"] = [
                {"step": 3, "item": "files_checked", "label_en": "files checked", "label_zh": "文件核验"},
            ]
            for it in e.get("step_evidence", {}).get("2", {}).get("items", []):
                if it.get("item") == "weights_terms":
                    it["state"] = "pass"
                    it["source"] = "https://huggingface.co/braindecode/DIVER-1-1s-small"
            e["checked"] = RELEASE_DATE
        elif e["id"] == "r-site-brain-treebank-2026":
            e["level"] = 4
            e["status"] = "published"
            e["site"] = {"page": None, "status": "published"}
            e["links"] = {"case": "/topics/beyond-scalp-eeg/#brain-treebank-seeg-20261129"}
            e["gaps"] = []
            e["next_step_gaps"] = step5_ds_gap
            e["step_evidence"] = {
                "1": {"state": "pass", "items": [
                    {"item": "host_record", "state": "pass", "source": "site/src/data/real-world-multimodal-20261129.json"},
                    {"item": "licence_as_stated", "state": "pass", "source": "site/src/data/real-world-multimodal-20261129.json"},
                ]},
                "2": {"state": "pass", "items": [{"item": "files_opened", "state": "pass", "source": "site/src/data/real-world-multimodal-20261129.json"}]},
                "3": {"state": "pass", "items": [{"item": "derivation_and_terms", "state": "pass", "source": "site/src/data/real-world-multimodal-20261129.json"}]},
                "4": {"state": "pass", "items": [{"item": "fixed_protocol_baseline", "state": "pass", "source": "site/src/data/real-world-multimodal-20261129.json"}]},
                "5": {"state": "not_reached"},
            }
            e["checked"] = RELEASE_DATE

    # 2. Add newly scored 2026-11-29 datasets (Level 4, site_dataset)
    new_datasets = [
        prev_exp.make_site_dataset_entry(
            row_id="r-site-zenodo-aad-3cohort",
            name="CI-Attention / Zenodo AAD 3-Cohort (NH / HA / CI, n=82)",
            urls={"record": "https://zenodo.org/records/23232136"},
            licence="CC-BY-4.0",
            licence_by="deposit_record",
            level=4,
            status="published",
            aliases=[
                {"value": "10.5281/zenodo.23232136", "kind": "doi"},
                {"value": "10.5281/zenodo.24079981", "kind": "doi"},
                {"value": "10.5281/zenodo.24079894", "kind": "doi"},
            ],
            links={"case": "/topics/auditory-attention/#aad-3cohort"},
            next_step_gaps=step5_ds_gap,
            src_ref="site/src/data/auditory-attention-20261129.json",
        ),
        prev_exp.make_site_dataset_entry(
            row_id="r-site-ds009136-motion-imu",
            name="Real-World Multiactivity Dry-EEG + 6-Axis IMU (ds009136)",
            urls={"record": "https://openneuro.org/datasets/ds009136"},
            licence="CC0-1.0",
            licence_by="deposit_record",
            level=4,
            status="published",
            aliases=[{"value": "ds009136", "kind": "name"}],
            links={"case": "/topics/on-the-move/#daily-motion-imu-20261129"},
            next_step_gaps=step5_ds_gap,
            src_ref="site/src/data/real-world-multimodal-20261129.json",
        ),
        prev_exp.make_site_dataset_entry(
            row_id="r-site-ds007554-cmx7mm",
            name="CMx7-MM Simultaneous 32-ch EEG + fNIRS + ECG (ds007554)",
            urls={"record": "https://openneuro.org/datasets/ds007554"},
            licence="CC0-1.0",
            licence_by="deposit_record",
            level=4,
            status="published",
            aliases=[{"value": "ds007554", "kind": "name"}, {"value": "CMx7-MM", "kind": "name"}],
            links={"case": "/topics/beyond-scalp-eeg/#hybrid-eeg-fnirs-20261129"},
            next_step_gaps=step5_ds_gap,
            src_ref="site/src/data/real-world-multimodal-20261129.json",
        ),
    ]
    for ds in new_datasets:
        if ds["id"] not in by_id:
            entries.append(ds)
            by_id[ds["id"]] = ds

    # 3. Add newly surveyed 2025-2026 external models (Level 1)
    new_models = [
        prev_exp.make_model_entry(
            row_id="r-model-femba-edge",
            name="FEMBA (Bidirectional Mamba EEG)",
            kind="model",
            model_kind="foundation_model",
            signal=["human_scalp_eeg"],
            level=1,
            status="listed",
            urls={"paper": "https://arxiv.org/abs/2603.26716", "code": "https://github.com/pulp-bio/BioFoundation"},
            terms_by_part={
                "code": {"state": "stated", "value": "Apache-2.0", "by": "repository_licence_file"},
                "weights": {"state": "stated", "value": "CC-BY-ND-4.0", "by": "model_card_metadata"},
                "data": {"state": "per_source", "value": None, "by": "none"},
            },
            aliases=[{"value": "PulpBio/FEMBA", "kind": "name"}],
            src_ref="https://arxiv.org/abs/2603.26716",
        ),
    ]
    for m in new_models:
        if m["id"] not in by_id:
            entries.append(m)
            by_id[m["id"]] = m

    # Recompute exact open-register.ts counts invariants
    ds_rows = [e for e in entries if e["ladder"] == "dataset"]
    md_rows = [e for e in entries if e["ladder"] == "model"]
    by_group = {g: sum(1 for e in ds_rows if e["group"] == g) for g in ("corpus", "eegdash", "hf", "moabb", "site")}
    ds_by_level = {str(l): sum(1 for e in ds_rows if e["level"] == l) for l in range(1, 6)}
    md_by_level = {str(l): sum(1 for e in md_rows if e["level"] == l) for l in range(1, 6)}
    by_status: dict[str, int] = {}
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

    json_text = json.dumps(reg, indent=2, allow_nan=False, ensure_ascii=False) + "\n"
    no_urls = re.sub(r"https?://[^\s\"'<>]+", "", json_text)
    assert not re.search(r"ICLR\s*2027", no_urls, re.IGNORECASE), "D4 violation"
    assert not re.search(r"/Users/|/home/|/mnt/|\btrx50\b|\bgal4\b", no_urls, re.IGNORECASE), "Private path leak"

    for p in OUT_JSON_PATHS:
        p.write_text(json_text)

    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(["id", "group", "name", "host", "licence_as_stated", "gated", "level", "gaps", "status", "page"])
    for e in entries:
        w.writerow(prev_exp.csv_row(e))
    OUT_CSV_PATH.write_text(buf.getvalue())

    REVIEW_DIR.mkdir(parents=True, exist_ok=True)
    manifest = {
        "schema_version": "bci-report-open-register-manifest-v1",
        "release_id": RELEASE_ID,
        "release_date": RELEASE_DATE,
        "payload": {
            "json": OUT_JSON_NAME,
            "csv": OUT_CSV_NAME,
            "json_sha256": prev_exp.sha256(OUT_JSON_PATHS[0]),
            "csv_sha256": prev_exp.sha256(OUT_CSV_PATH),
        },
        "previous_version": {
            "release_id": prev["release_id"],
            "served_unchanged": True,
            "json_sha256": prev_exp.sha256(PREV_JSON),
            "csv_sha256": prev_exp.sha256(PREV_CSV),
        },
    }
    manifest_path = REVIEW_DIR / "open-register-release-manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2, allow_nan=False) + "\n")
    audit = {
        "status": "pass",
        "release_id": RELEASE_ID,
        "export_sha256": manifest["payload"]["json_sha256"],
        "csv_sha256": manifest["payload"]["csv_sha256"],
        "manifest_sha256": prev_exp.sha256(manifest_path),
        "previous_version": manifest["previous_version"],
        "counts": reg["counts"]["rows"],
    }
    (REVIEW_DIR / "open-register-export-audit.json").write_text(json.dumps(audit, indent=2, allow_nan=False) + "\n")
    print(f"Exported {OUT_JSON_NAME} & {OUT_CSV_NAME}: total={len(entries)} (datasets={len(ds_rows)}, models={len(md_rows)})")


if __name__ == "__main__":
    main()
