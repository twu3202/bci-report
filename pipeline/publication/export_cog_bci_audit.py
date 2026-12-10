"""Export the aggregate COG-BCI v4 N-back intake audit."""

import hashlib
import json
from pathlib import Path

from export_snapshot import validate_public


PROJECT = Path(__file__).resolve().parents[2]
REVIEW = PROJECT / 'research/deep_research_20261201/cog_bci'
FILENAME = 'cog-bci-audit-20261201.json'
RECEIPTS = ('cohort_summary.json', 'duplicate_archive_summary.json',
            'coverage_summary.json', 'supplemental_metadata_summary.json')


def serialized_export():
    raw = [(REVIEW / name).read_bytes() for name in RECEIPTS]
    first, linked, coverage, supplemental = (json.loads(value) for value in raw)
    rows = (first, linked, coverage, supplemental)
    doi = '10.5281/zenodo.7413650'
    manifests = {receipt['manifest_sha256'] for receipt in rows}
    records = coverage['nback_total_fdt_sha256_hashed']
    unique = coverage['nback_unique_full_fdt_sha256']
    repeats = coverage['nback_exact_repeated_signal_groups']
    quarantine = coverage['nback_duplicate_nominal_units_quarantined']
    archived = supplemental['published_v4_nback_pair_group_count']
    participants = first['nominal_subject_archives_expected']
    visits = coverage['notebook_and_reconstruction_visit_counts']
    candidates = coverage['nominal_units_eligible_for_condition_file_scoped_review']
    with_timing = coverage['nominal_units_eligible_for_reconstructed_visit_review']
    conflicts = supplemental['duplicate_group_metadata_conflicts']['notebook_order_differs']
    if not (
        {receipt['source_doi'] for receipt in rows} == {doi}
        and manifests == {hashlib.sha256((REVIEW / 'zenodo_v4_manifest.json').read_bytes()).hexdigest()}
        and all(receipt['additional_waveform_network_bytes'] == 0 for receipt in rows)
        and records == first['nback_records_expected'] == first['nback_records_sha256_hashed']
            + coverage['additional_nback_fdt_sha256_hashed'] == 9 * participants
        and records == coverage['all_nback_metadata_records_validated']
        and visits['notebook_order_valid_visits'] == 3 * participants
        and not coverage['unresolved_record_gate_issues']
        and not linked['archive_failure_counts']
        and linked['archives_targeted'] == linked['archives_full_md5_verified'] == quarantine
        and records - unique == repeats == first['nback_exact_repeated_signal_groups']
        and coverage['nback_exact_repeated_groups_with_set_header_differences'] == conflicts == repeats
        and coverage['nback_exact_repeated_groups_with_event_timing_differences'] == 0
        and coverage['nback_exact_repeated_groups_with_channel_schema_differences'] == 0
        and supplemental['other_pair_is_disjoint'] and 0 < archived < repeats
        and 0 < with_timing <= candidates <= participants - quarantine
        and candidates == supplemental['file_scoped_review_units_checked']
        and supplemental['distinct_orders_of_common_saved_eeg_channels'] == 1
        and supplemental['independently_verified_calendar_gaps'] == 0
    ):
        raise ValueError('COG-BCI intake receipts disagree on coverage, duplicates, or chronology')

    document = {
        'schema_version': 'bci-report-cog-bci-audit-v1',
        'release_id': 'cog-bci-audit-20261201',
        'status': 'intake_audited',
        'source': {
            'title': 'COG-BCI database',
            'version': 4,
            'doi': doi,
            'licence': 'CC BY 4.0',
            'archive_url': 'https://zenodo.org/records/7413650',
            'descriptor_url': 'https://doi.org/10.1038/s41597-022-01898-y',
            'prior_audit_url': 'https://www.mdpi.com/2306-5354/13/11/1338#sec2dot1dot2-bioengineering-13-01338',
        },
        'nback': {
            'nominal_archives': participants,
            'full_waveform_digests': records,
            'unique_waveform_digests': unique,
            'exact_repeat_groups': repeats,
            'groups_seen_in_prior_audit': archived,
            'groups_with_notebook_order_conflict': conflicts,
            'nominal_units_quarantined_for_repeats': quarantine,
            'archives_with_full_md5': linked['archives_full_md5_verified'] + coverage['completeness_only_zip_md5_verified'],
            'visits_with_decodable_task_order': visits['notebook_order_valid_visits'],
            'interrupted_visits': visits['notebook_interrupted_visits'],
            'visits_with_inferred_condition_order': visits['boundary_order_and_spans_valid_visits'],
            'nominal_units_for_file_scoped_review': candidates,
            'nominal_units_with_inferred_visit_order': with_timing,
            'common_eeg_channels_for_review': supplemental['common_saved_eeg_channels'],
            'calendar_gaps_independently_verified': False,
            'decoding_score_computed': False,
        },
        'manifest_sha256': next(iter(manifests)),
        'receipt_sha256': {
            name: hashlib.sha256(data).hexdigest() for name, data in zip(RECEIPTS, raw)
        },
    }
    validate_public(document)
    return (json.dumps(document, ensure_ascii=False, indent=2, allow_nan=False) + '\n').encode()


if __name__ == '__main__':
    payload = serialized_export()
    for directory in ('site/src/data', 'site/public/data'):
        (PROJECT / directory / FILENAME).write_bytes(payload)
