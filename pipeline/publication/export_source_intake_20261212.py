"""Rebuild or --check the two public copies of the December 12 source intake."""

import argparse
import hashlib
import json
from pathlib import Path

if __package__:
    from .cohort_guard import assert_valid_cohorts
    from .export_snapshot import validate_public
else:
    from cohort_guard import assert_valid_cohorts
    from export_snapshot import validate_public


ROOT = Path(__file__).resolve().parents[2]
RECEIPTS = ROOT / "research/extension_intake_20261201"
PINS = {
    "scanlon-event-preflight.json": "97540a958cfcc88f12d0d9d29c93688880c0fda3d2a095e16e8efce2a0fadce3",
    "wang-data-ready.json": "3202c5ec27fe66e3a064e1dcb82b51e15f3aa0dcc7d5d69d4b0a4edf0f5ad1df",
}
RELEASE = "source-intake-20261212"
FILENAME = f"{RELEASE}.json"
OUTPUTS = tuple(ROOT / folder / FILENAME for folder in ("site/src/data", "site/public/data"))


def read_pinned(name):
    raw = (RECEIPTS / name).read_bytes()
    if hashlib.sha256(raw).hexdigest() != PINS[name]:
        raise ValueError(f"Intake receipt checksum mismatch: {name}")
    return json.loads(raw)


def scanlon_summary(r):
    conditions = ("standing", "walking_alone", "walking_together")
    kinds = ("standard", "deviant")
    blocks = r["oddball_blocks_per_condition"]
    totals = r["tone_counts"]
    configs = r["configurations"]
    pilot = r["pilot_archive"]
    if not (
        r["evidence_level"] == "full_event_metadata_preflight"
        and set(configs) == {"active", "passive"}
        and set(blocks) == set(conditions)
        and set(totals) == set(kinds)
        and all(set(c["tone_counts"]) == set(conditions) for c in configs.values())
        and all(set(row) == set(kinds) for c in configs.values() for row in c["tone_counts"].values())
        and all(totals[k] == sum(c["tone_counts"][cond][k] for c in configs.values()
                                 for cond in conditions) for k in kinds)
        and sum(totals.values()) == r["tone_rows"] < r["event_rows"]
        and r["event_tables"] == len(configs) * r["participants"]
        and all(n == 2 * r["event_tables"] for n in blocks.values())
        and sum(blocks.values()) == r["oddball_blocks"]
        and blocks["walking_alone"] + blocks["walking_together"] == r["walking_blocks_with_matching_explicit_markers"]
        and r["trial_type"] == "n/a for every row" and r["effective_label_column"] == "value"
        and pilot["events_sidecar_levels_located_in"] == "trial_type"
        and pilot["verified_archive_head_count"] == 2 * pilot["recordings"] == 4 * pilot["participants"]
        and pilot["archive_get_body_bytes"] == 0
    ):
        raise ValueError("Scanlon event labels, count reconciliation, or archive scope changed")
    return {
        "source": {
            "name": "Scanlon et al. · OpenNeuro ds004033",
            "version": r["release"],
            "licence": r["license"],
            "record_url": "https://doi.org/" + r["doi"].removeprefix("doi:"),
            "readme_url": f"https://github.com/OpenNeuroDatasets/ds004033/blob/{r['revision']}/README",
            "study_url": "https://doi.org/10.1016/j.dib.2022.108847",
        },
        "checked": {
            "participants": r["participants"],
            "event_tables": r["event_tables"],
            "event_rows": r["event_rows"],
            "event_code_column": r["effective_label_column"],
            "trial_type": r["trial_type"],
            "pilot_event_dictionary_field": pilot["events_sidecar_levels_located_in"] + ".Levels",
            "tone_rows": r["tone_rows"],
            "standard_tones": totals["standard"],
            "deviant_tones": totals["deviant"],
            "oddball_blocks": r["oddball_blocks"],
            "blocks_per_condition": {key: blocks[key] for key in conditions},
            "walking_blocks_with_matching_markers": r["walking_blocks_with_matching_explicit_markers"],
            "pilot_participants": pilot["participants"],
            "pilot_recordings": pilot["recordings"],
            "archive_headers_matched": pilot["verified_archive_head_count"],
            "waveform_bytes_fetched": pilot["archive_get_body_bytes"],
        },
        "reported": {
            "pilot_sidecar_eeg_channels": pilot["eeg_channels"],
            "pilot_sidecar_sampling_hz": pilot["sampling_hz"],
            "active_and_passive_electrodes_used_on_separate_visits": True,
        },
        "untested": ["waveform_event_alignment", "decoding_performance"],
        "waveform_score_computed": False,
    }


def wang_summary(r):
    stages = r["mat_size_bytes_and_counts_by_stage"]
    trials = r["reported_trials_per_file"]
    runs = r["reported_historical_runs_per_day"]
    phases = ("calibration", "feedback")
    names = {f"s{day}_{phase}.mat" for day in (1, 2) for phase in phases}
    if not (
        r["evidence_level"] == "data_ready_source_manifest"
        and set(stages) == set(trials) == names
        and all(len(sizes) == 1 and list(sizes.values()) == [r["participants"]] for sizes in stages.values())
        and sum(int(size) * count for sizes in stages.values() for size, count in sizes.items()) == r["total_mat_bytes"]
        and r["author_mat_files"] == r["sha256_size_matches_across_all_three_indexes"]
        == r["participants"] * r["days_per_participant"] * len(phases)
        and all(trials[f"s{day}_{phase}.mat"] == runs[phase] * runs["trials_per_run"]
                for day in (1, 2) for phase in phases)
        and r["declared_mat_variables"] == ["EEG_data", "labels"]
        and r["historical_cursor_trajectory_or_original_continuous_clock_in_declared_schema"] is False
        and r["source_waveform_bytes_fetched"] == 0
    ):
        raise ValueError("Wang manifest shape, sizes, trial design, or waveform scope changed")
    return {
        "source": {
            "name": "Wang et al. · MI4",
            "archive_revision": r["archive_revision"],
            "licence": r["license"],
            "record_url": (f"https://huggingface.co/datasets/{r['author_repository']}/blob/"
                           f"{r['author_revision']}/MI4/README.md"),
            "manifest_url": f"https://data.nemar.org/{r['archive_revision']}/manifest.json",
            "study_url": "https://doi.org/" + r["study_doi"],
        },
        "checked": {
            "participants": r["participants"],
            "days_per_participant": r["days_per_participant"],
            "mat_files": r["author_mat_files"],
            "indexed_files_matching_sha256_and_size": r["sha256_size_matches_across_all_three_indexes"],
            "total_indexed_bytes": r["total_mat_bytes"],
            "montage_channels": r["montage_channels_verified"],
            "waveform_bytes_fetched": r["source_waveform_bytes_fetched"],
        },
        "reported": {
            "sampling_hz": r["reported_sampling_hz"],
            "samples_per_epoch": r["reported_epoch_samples"],
            "calibration_trials_per_file": trials["s1_calibration.mat"],
            "feedback_trials_per_file": trials["s1_feedback.mat"],
            "cursor_trajectory_or_continuous_clock_declared":
                r["historical_cursor_trajectory_or_original_continuous_clock_in_declared_schema"],
        },
        "untested": ["mat_contents_and_trial_order", "decoding_performance", "online_cursor_replay"],
        "waveform_score_computed": False,
    }


def serialized_export():
    document = {
        "schema_version": "bci-report-source-intake-v1",
        "release_id": RELEASE,
        "release_date": "2026-12-12",
        "receipt_date": "2026-12-01",
        "receipt_sha256": PINS,
        "scanlon": scanlon_summary(read_pinned("scanlon-event-preflight.json")),
        "wang": wang_summary(read_pinned("wang-data-ready.json")),
    }
    validate_public(document)
    assert_valid_cohorts(document)
    return (json.dumps(document, ensure_ascii=False, indent=2, allow_nan=False) + "\n").encode("utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="verify both existing files without writing")
    args = parser.parse_args()
    payload = serialized_export()
    for path in OUTPUTS:
        if args.check:
            if not path.is_file() or path.read_bytes() != payload:
                parser.exit(1, f"Stale or missing export: {path.relative_to(ROOT)}\n")
        else:
            path.write_bytes(payload)
    print(f"{RELEASE} {hashlib.sha256(payload).hexdigest()}")


if __name__ == "__main__":
    main()
