"""Release Signal-JEPA and EEGSimpleConv beside the core matrix on two protocol pages, aggregate-only.

Signal-JEPA runs as a frozen encoder with a ridge head fitted on the training people, on windows band-passed 0.5–40 Hz
and resampled to 128 Hz (its pretraining format); EEGSimpleConv is trained from scratch for 20 epochs and printed as
the mean of three seeds. Both use the matrix's own windows, people and five participant-disjoint folds on motor
imagery & rest (ds003810) and arithmetic & rest (EEGMAT). Signal-JEPA's difference is paired against the page's EEGNet
cell, a single training run, and carries the D57 comparator label; EEGSimpleConv's difference is against EEGNet's mean
over the same three seeds and prints without an interval. The rows sit in their own section, beside the matrix (D38,
D51): mvp.json, experiments.json, foundation-models-update.json and eegpt-core-update.json keep their bytes.

Gate: the export runs only if the independent interpretation check exists, passes and holds nothing. Otherwise it
writes nothing and reports "not exported"; the site then shows nothing of these two models (presence switch).

Its own publication boundary (Release Layout Plan M1, M17, M22, M33; areas/beside.md §1.2, §3, §9):
- every record it reads is first copied read-only into research/publication_review_20261106/inputs/
  signal-jepa-eegsimpleconv/ (git-ignored), its SHA-256 checked against the original and the release manifest's pin,
  and only the copy is read (D59); no record is edited or deleted (D62);
- values from the round's aggregate, checked against its audit flags; EEGNet anchors equal mvp.json exactly (the
  cell) and to 1e-12 (the three-seed mean, whose mvp.json value the payload carries);
- the owner decisions are quoted from the neutral copy only, by key and text;
- every printed leaf passes site_rounding.store at its printed format, and each two-decimal leaf also at its
  one-decimal sibling, so a leaf at a dyadic half is stored as that half and listed in rounding.ties.

What it refuses: the per-seed and owner-request keys and values of the study record and the aggregate; the audit's
other-device values; any seed number in a string; private paths, host, volume and user names; NSP, venue and
submission words; version labels and update markers; above/below and ranking readings; Han characters.

    cd pipeline/publication && python3 export_signal_jepa_eegsimpleconv_update.py
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import re
import stat
import sys
from pathlib import Path

import nsp_guard
import site_rounding
from export_snapshot import validate_public
from ssvep_followups import blocks_cca

PROJECT = Path(__file__).resolve().parents[2]
REVIEW = PROJECT / 'research/publication_review_20261106'
MANIFEST = REVIEW / 'signal-jepa-eegsimpleconv-release-manifest.json'
EXPORT_AUDIT = REVIEW / 'signal-jepa-eegsimpleconv-export-audit.json'
COPIES = REVIEW / 'inputs/signal-jepa-eegsimpleconv'
NAME = 'signal-jepa-eegsimpleconv-update.json'
OUTPUTS = (PROJECT / 'site/src/data' / NAME, PROJECT / 'site/public/data' / NAME)
RELEASE_ID = 'signal-jepa-eegsimpleconv-update-20261106'
SCHEMA = 'bci-report-signal-jepa-eegsimpleconv-update-v1'
DAY = '2026-11-06'

EXP = 'research/site_round_20261105/experiments/signaljepa-eegsimpleconv/'
STUDY = 'research/model_expansion_v3_20260920/'
GATE = EXP + 'review/independent-interpretation-review.json'
OWNER_COPY = 'research/publication_review_20261106/owner-decisions.json'
OWNER_KEYS = ('D38', 'D45', 'D46', 'D51', 'D57')
MVP = 'site/src/data/mvp.json'
UNCHANGED = {'mvp.json': 'site/src/data/mvp.json', 'experiments.json': 'site/public/data/experiments.json',
             'foundation-models-update.json': 'site/src/data/foundation-models-update.json',
             'eegpt-core-update.json': 'site/src/data/eegpt-core-update.json'}
REC = {k: EXP + v for k, v in {
    'aggregate': 'aggregate.json', 'audit': 'audit.json', 'protocol': 'protocol.json', 'amendments': 'amendments.json',
    'seal': 'seal.json', 'inputs': 'inputs.json', 'interpretation': 'review/interpretation-review.json',
    'independent': 'review/independent-interpretation-review.json',
    'handoff': 'Signal-JEPA and EEGSimpleConv Results Handoff.md'}.items()}
REC['study_aggregate'] = STUDY + 'aggregate-handoff.json'
REC['study_replay'] = STUDY + 'orchestrator-independent-replay.json'
PROTOCOLS = ('mi-rest', 'arithmetic-rest')
TOL = 1e-12

# The plan's fixed values (areas/beside.md §3.1), each also read from a record and required equal.
CHECKPOINT = {'repository': 'braindecode/signal-jepa', 'revision': '51232ee0795a60e4378c17befe1e2ea5e94450c4',
              'file': 'model.safetensors', 'sha256': '7d30b0dd781f08de72bfbd59ac93100da6615b36f2d9d522dd4a3220078c34c2'}
ESC_CONFIGURATION = {'feature_maps': 64, 'n_convs': 2, 'resampling_freq_hz': 80, 'kernel_size': 8, 'training_epochs': 20,
                     'optimizer': 'AdamW', 'lr': 0.001, 'weight_decay': 0.01, 'batch': 64}
SJ_PARAMETERS = 3456852
ESC_PARAMETERS = {'mi-rest': 185022, 'arithmetic-rest': 187070}
SJ_MODE = 'Frozen encoder + ridge head'
ESC_MODE = 'Trained from scratch, 20 epochs'
SJ_INPUT_SHORT = '0.5–40 Hz band-pass, 128 Hz'
ESC_INPUT_SHORT = 'the matrix’s 250 Hz windows'
V9_CLAUSE = ' This is Signal-JEPA\'s own adapter, not the v9 frozen-probe contract of the further-encoder panel.'
D57_SOURCE = re.compile(r'"([^"]*)"\.$')
MEAN_BRACES = re.compile(r'\{(\d+\.\d\d) % \| (\d+\.\d\d) %\}')
MEAN_SLOT = '{eegnet_three_seed_mean}'
NOTE_IDS = (('input', 'input-contract'), ('sj-comparator', 'sj-comparator'), ('esc-seeds', 'esc-seeds'),
            ('pretraining-data', 'pretraining-data'))
RELEASED_NOTES = {'Signal-JEPA': 'not downloaded or executed for this release',
                  'EEGSimpleConv': 'not executed for this release'}
RELEASED_STATUS = 'Research candidate'
SUGGESTED_STATUS = 'Evaluated (two protocols, beside the matrix)'
SECTION_HREF = '/protocols/mi-rest/#signal-jepa-eegsimpleconv'
CORRECTION_EN = ('The model directory’s notes say Signal-JEPA was not downloaded or executed, and EEGSimpleConv not '
                 'executed, for that release. Both were run the same day in a separate study on motor imagery & rest and '
                 'arithmetic & rest; their results are on those two protocol pages.')
DIRECTORY_NOTES = {
    'Signal-JEPA': ('Scored as a frozen encoder with a ridge head on motor imagery & rest and arithmetic & rest, beside '
                    'the core matrix, with its own input adapter (0.5–40 Hz, 128 Hz). Aggregate results only; the '
                    'weights are not redistributed. The note above is the released one.'),
    'EEGSimpleConv': ('Trained from scratch for 20 epochs on motor imagery & rest and arithmetic & rest, three seeds, '
                      'beside the core matrix; the pages print the mean of the three seeds. The note above is the '
                      'released one.'),
}
PLACEMENT_TEXT = ('A section of its own on the motor imagery & rest and arithmetic & rest protocol pages, beside the core '
                  'matrix, with one row per model grouped by family; the core matrix, its plot and the further-encoder '
                  'panel keep their rows.')
DECISION = ('Publish Signal-JEPA as a frozen encoder with a ridge head and EEGSimpleConv trained from scratch as their '
            'audited aggregates, beside the core matrix on the motor imagery & rest and arithmetic & rest protocol pages, '
            'each compared with EEGNet on the same people, with a correction entry for the released directory notes.')
RIGHTS = ('ds003810 (CC0-1.0) and EEGMAT (Open Data Commons Attribution License 1.0) keep their released records; '
          'aggregate results only. Signal-JEPA’s weights are MIT as its model card at revision 51232ee0 states; its code '
          'is BSD-3-Clause (braindecode 1.5.1); the weights are not redistributed. EEGSimpleConv’s code is BSD-3-Clause '
          '(braindecode 1.5.1) and the separate author repository’s licence is unclear; it was trained from scratch, '
          'and no trained weights are shared.')
RESEARCH_RELEASE = ('The study’s records mark it complete and audited: an audit from outside the original study '
                    're-derived Signal-JEPA to every printed digit on the device type of the original run and retrained '
                    'every EEGSimpleConv seed exactly, and an independent interpretation check passed with required '
                    'wording. These records do not themselves authorise publication; publication on the site rests on '
                    'the site owner’s decisions of 2026-11-05 and 2026-11-06.')
REPLICATION = ('Signal-JEPA re-derived to every printed digit on the device type of the original run; every '
               'EEGSimpleConv seed retrained exactly')
INTERVAL_AUDIT = 'Signal-JEPA’s descriptive interval recomputed by the export audit from the sealed predictions'

# Refusals (areas/beside.md §3.2; independent interpretation check F1-F12).
REFUSED_KEYS = frozenset({
    'seed_balanced_accuracy', 'three_seed_balanced_accuracy_sample_std',
    'three_seed_balanced_accuracy_range_percentage_points', 'seed_matched_paired_delta_bootstrap_95_percentage_points',
    'measured_training_runtime_seconds_all_three_seeds', 'per_subject', 'subjects', 'partial_finetuning_feasibility',
    'available_on_owner_request_not_recommended_now', 'local_copy', 'prepared_inputs', 'seed', 'seeds_used',
    'sealed_root', 'stored_at', 'features', 'epochs'})
REFUSED_KEY_FRAGMENTS = ('per_subject', 'per_person', 'per_participant', 'per_fold', 'per_window', 'per_seed',
                         'subject', 'prediction', 'runtime', 'seconds', 'host', 'path', 'device', 'machine',
                         'private', 'local_copy', 'prepared', 'owner_request', 'sample_std', 'confusion', 'cpu')
KEY_EXEMPT = frozenset({'window_seconds'})        # the window length, a protocol fact
SEED_IDS = (20260919, 20260920, 20260921)
SEED_TEXT = re.compile(r'(?<!\d)2026(?:0919|0920|0921)(?!\d)')
PRIVATE_TEXT = re.compile(r'\bnsp\b|stage a|iclr|openreview|anonymous\.4open|\bzuna\b|eeg-fm-masking|nspview|trx|gal4'
                          r'|bci_arena|\btwu\b|hy-trx50|workstation|\bsubmission|\banonymous\b|\bvenue\b', re.IGNORECASE)
LOCAL_ROOTS = re.compile(r'/(?:Volumes|Users|home|mnt|media|private|tmp|srv|root|opt|var)/|(?:^|[\s(])~/', re.IGNORECASE)
HOST_TEXT = re.compile(r'threadripper|ryzen|\bamd\b|epyc|xeon|\bintel\b|ubuntu|darwin|macos|\bmac\b|apple|\bmps\b'
                       r'|\bcuda\b|bigdata', re.IGNORECASE)
VERSION_LABEL = re.compile(r'(?<![./\w-])v\d+\b', re.IGNORECASE)
UPDATE_MARKER = re.compile(r'(?<![\w-])(?:updated?|added|newly)(?![\w.-])|\bnew in\b|\bsince \d|\brun on \d', re.IGNORECASE)
COMMENTER = re.compile(r'(?<![\d.,])55(?:\.0+)?\s*(?:%|per ?cent|percent)|\b0\.55\b', re.IGNORECASE)
READING = re.compile(r'\babove\b|\bbelow\b|\bhigher\b|\blower\b|\bbetter\b|\bworse\b|outperform|\bbeats?\b|\btrails?\b'
                     r'|\bexceeds?\b|falls? short|significan|\bclearly\b|\bbarely\b|close to zero|close to chance'
                     r'|near chance|at chance|\buseful|modest seed variation|\bbest\b|highest|lowest|\bmatches\b'
                     r'|\bequals\b|as good as|no difference|leaderboard|\branks?\b|\branked\b|\branking\b|\bwinner'
                     r'|superior|state[- ]of[- ]the[- ]art', re.IGNORECASE)
READING_EXEMPT = 'The note above is the released one.'
HAN = re.compile(r'[㐀-鿿豈-﫿]')
# Prose strings whose typed figures must each be a numeric leaf of the payload (no figure typed outside the export).
FIGURE = re.compile(r'\d[\d,]*(?:\.\d+)?')


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def close(a, b, tol=TOL):
    return isinstance(a, (int, float)) and isinstance(b, (int, float)) and abs(a - b) <= tol


# ----------------------------------------------------------------------------------------------------- the gate
def gate_open(project: Path = PROJECT) -> tuple[bool, str]:
    """The independent interpretation check exists, passes and holds nothing (read from the original only to decide
    whether to start; every later read is of the hash-checked copy)."""
    path = project / GATE
    if not path.is_file():
        return False, 'the independent interpretation check is missing'
    try:
        record = json.loads(path.read_text())
    except ValueError:
        return False, 'the independent interpretation check is not valid JSON'
    if record.get('pass') is not True:
        return False, 'the independent interpretation check did not pass'
    if record.get('holds') != []:
        return False, 'the independent interpretation check holds something'
    return True, 'the independent interpretation check passes with no holds'


# ------------------------------------------------------------------------------------------------ read-only copies
def copy_records(manifest: dict) -> dict[str, Path]:
    """D59 / M33: copy each pinned record read-only into the inputs folder, check the copy against the original and the
    pin, and hand back the copies. An existing copy is never replaced or deleted (D62): a stale one stops the export."""
    out = {}
    pins = {r['path']: r for r in manifest['inputs']['records']}
    require(set(pins) == set(REC.values()), 'the manifest pins a different set of records')
    for path, r in pins.items():
        src, dst = PROJECT / path, PROJECT / r['copy']
        require(dst.resolve().is_relative_to(COPIES.resolve()), f'{path}: its copy is outside the inputs folder')
        require(src.is_file(), f'{path}: the original is missing')
        require(sha(src) == r['sha256'], f'{path}: the original does not match its pin')
        if dst.exists():
            require(sha(dst) == r['sha256'], f'{r["copy"]}: an existing copy does not match its pin; it is left as it is')
        else:
            dst.parent.mkdir(parents=True, exist_ok=True)
            part = dst.with_name(dst.name + '.part')
            part.write_bytes(src.read_bytes())
            os.replace(part, dst)
        os.chmod(dst, stat.S_IRUSR | stat.S_IRGRP | stat.S_IROTH)
        require(not os.access(dst, os.W_OK), f'{r["copy"]}: the copy is still writable')
        require(sha(dst) == r['sha256'] == sha(src), f'{path}: copy, original and pin differ')
        out[path] = dst
    return out


def load(copies, key):
    return json.loads(copies[REC[key]].read_text())


# --------------------------------------------------------------------------------------------------------- checks
def check_owner_decisions(manifest):
    neutral = json.loads((PROJECT / OWNER_COPY).read_text())
    od = manifest['approval']['ownerDecisions']
    require(od['path'] == OWNER_COPY, 'owner decisions must be quoted from the neutral copy')
    require(tuple(od['quoted']) == OWNER_KEYS, 'the manifest quotes D38, D45, D46, D51 and D57')
    for key, text in od['quoted'].items():
        require(neutral['decisions'].get(key) == text, f'{key}: the quoted text is no longer the current value')
    local = od['local_round_file']
    require(local == neutral['source'] and set(local) == {'file', 'sha256_when_quoted', 'kept_local', 'informational'}
            and local['kept_local'] is True and local['informational'] is True,
            'the local round file is listed only as {file, sha256_when_quoted, kept_local, informational}')
    label = D57_SOURCE.search(neutral['decisions']['D57'])
    require(label, 'D57 carries its label in double quotes')
    return label.group(1)


def check_gate_record(ind, manifest, d57_label):
    require(ind.get('pass') is True and ind.get('holds') == [], 'the independent check must pass with no holds')
    require(ind.get('independent_of_audit') is True, 'the interpretation check must be independent of the audit')
    require(str(ind.get('verdict', '')).startswith('PASS'), 'the independent check verdict')
    pins = {r['path']: r['sha256'] for r in manifest['inputs']['records']}
    served = {s['path']: s['sha256'] for s in manifest['inputs']['served_files']}
    names = {'aggregate.json': REC['aggregate'], 'audit.json': REC['audit'], 'protocol.json': REC['protocol'],
             'amendments.json': REC['amendments'], 'Signal-JEPA and EEGSimpleConv Results Handoff.md': REC['handoff'],
             'interpretation-review.json': REC['interpretation'], 'mvp.json': MVP}
    seen = set()
    for label, digest in ind['inputs_sha256'].items():
        for prefix, path in names.items():
            if label.startswith(prefix):
                require(digest == (pins.get(path) or served.get(path)), f'{label}: the independent check read other bytes')
                seen.add(prefix)
    require(seen == set(names), 'the independent check names every record this export reads')
    neutral = json.loads((PROJECT / OWNER_COPY).read_text())
    (owner_digest,) = [d for k, d in ind['inputs_sha256'].items() if k.startswith('owner-decisions.json')]
    require(owner_digest == neutral['source']['sha256_when_quoted'], 'the independent check read the quoted owner file')
    caveats = {c['id']: c for c in ind['caveats_to_print_once_each']}
    require(caveats['d57-comparator-label']['en'] == d57_label, 'the comparator label is D57 verbatim')
    require(SJ_INPUT_SHORT in caveats['input-contract']['where'], 'the Signal-JEPA input short form')
    return caveats


def check_audit(audit, amendments, seal, manifest):
    require(audit['verdict'] == 'PASS', 'the round audit did not pass')
    protocol_sha = next(r['sha256'] for r in manifest['inputs']['records'] if r['path'] == REC['protocol'])
    require(audit['protocol_sha256'] == amendments['protocol_sha256'] == seal['protocol_sha256'] == protocol_sha,
            'audit, amendments and seal name the pinned protocol')
    ch = audit['checks']
    for name in ('A_record_integrity', 'B_aggregate_arithmetic', 'C_inputs'):
        require(ch[name]['pass'] is True, f'audit check {name}')
    mps = ch['D_signal_jepa_rederivation']['mps_arm_original_device']
    require(mps['verdict'] == 'exact', 'audit check D on the original device must be exact')
    for pid in PROTOCOLS:
        flags = {k: v for k, v in mps['per_protocol'][pid].items() if isinstance(v, bool)}
        require(flags and all(flags.values()), f'audit check D {pid}')
        require(all(v is True for v in ch['B_aggregate_arithmetic']['per_protocol'][pid].values()), f'audit check B {pid}')
        esc = ch['E_eegsimpleconv_replication']['per_protocol'][pid]
        require(esc['every_seed_exact'] is True and esc['seeds_exact'] == 3, f'audit check E {pid}')
    require(ch['E_eegsimpleconv_replication']['verdict'] == 'exact', 'audit check E must be exact')
    notes = ch['G_site_state']['released_notes']
    for name in RELEASED_NOTES:
        require(notes[name]['status'] == RELEASED_STATUS and notes[name]['note_says_not_executed'] is True,
                f'audit check G {name}')
    require(ch['G_site_state']['no_released_payload_carries_either_model'] is True, 'audit check G payloads')
    (a1,) = amendments['amendments']
    require(a1['id'] == 'A1' and a1['effect_on_what_may_print'].startswith('None'), 'amendment A1 changes nothing that prints')


def mvp_track(mvp, pid):
    (t,) = [t for t in mvp['tracks'] if t['id'] == pid]
    (row,) = [r for r in t['rows'] if r['id'] == 'eegnet']
    return t, row


def check_mvp(mvp):
    for name, fragment in RELEASED_NOTES.items():
        (m,) = [m for m in mvp['models'] if m['name'] == name]
        require(fragment in m['note'], f'{name}: the quoted fragment is not a verbatim substring of the released note')
        require(m['status'] == RELEASED_STATUS, f'{name}: released status')


def rows_by_protocol(agg):
    rows = {r['protocol']: r for r in agg['rows']}
    require(tuple(rows) == PROTOCOLS, 'the aggregate covers mi-rest and arithmetic-rest in that order')
    return rows


def check_aggregate_row(row, mvp):
    pid = row['protocol']
    track, eegnet = mvp_track(mvp, pid)
    sj, esc = row['signal_jepa'], row['eegsimpleconv']
    require(row['participants'] == track['subjects'] == eegnet['subjects'] >= 10, f'{pid}: cohort size (D45)')
    require(row['windows'] == int(re.match(r'([\d,]+) epochs', track['observations']).group(1).replace(',', '')),
            f'{pid}: window count')
    require(row['channels'] == eegnet['channels'], f'{pid}: channels')
    require(row['window_seconds'] == 2, f'{pid}: window length')
    require(row['folds'].startswith("the matrix's own five participant-disjoint folds"), f'{pid}: folds')
    require(track['chanceLevel'] == 50.0, f'{pid}: chance level')
    c = sj['comparison']
    require(c['comparator_balanced_accuracy_percent'] == eegnet['y'], f'{pid}: Signal-JEPA anchor is the EEGNet cell')
    require(close(sj['balanced_accuracy'] * 100, sj['balanced_accuracy_percent'], 1e-9), f'{pid}: percent')
    require(close(sj['balanced_accuracy_percent'] - eegnet['y'], c['paired_delta_percentage_points'], 1e-9),
            f'{pid}: Signal-JEPA difference is its level minus the EEGNet cell')
    lo, hi = c['paired_participant_bootstrap_95_percentage_points']
    require(lo <= c['paired_delta_percentage_points'] <= hi, f'{pid}: the paired interval holds the difference')
    require(c['interval_excludes_zero'] is (hi < 0 or lo > 0), f'{pid}: excludes-zero flag')
    require(c['bootstrap'].startswith('10,000 participant draws') and 'no multiplicity correction' in c['bootstrap'],
            f'{pid}: bootstrap')
    blo, bhi = sj['descriptive_participant_interval_95_percent']
    require(blo <= sj['balanced_accuracy_percent'] <= bhi, f'{pid}: the descriptive interval holds the level')
    require(sj['interval_includes_chance_50'] is (blo <= 50 <= bhi), f'{pid}: chance flag')
    require(sj['parameters'] == SJ_PARAMETERS, f'{pid}: Signal-JEPA parameters')
    require(sj['input_contract'].endswith(V9_CLAUSE), f'{pid}: the input contract text')
    e = esc['comparison']
    require(close(e['comparator_percent'], track['seedSensitivity']['meanPercent']), f'{pid}: three-seed mean to 1e-12')
    require(close(esc['seed_mean_balanced_accuracy'] * 100, esc['seed_mean_balanced_accuracy_percent'], 1e-9), f'{pid}: %')
    require(close(esc['seed_mean_balanced_accuracy_percent'] - e['comparator_percent'],
                  e['mean_of_seed_matched_deltas_percentage_points'], 1e-9), f'{pid}: EEGSimpleConv difference')
    require(e['interval'] is None, f'{pid}: EEGSimpleConv carries no interval (D46)')
    require(esc['parameters'] == ESC_PARAMETERS[pid], f'{pid}: EEGSimpleConv parameters')
    return track, eegnet


def read_configuration(agg):
    """EEGSimpleConv's configuration and both input facts, parsed from the aggregate's text and required equal to the
    plan's values (the mode strings themselves carry seed ids and are never copied)."""
    sj, esc = agg['rows'][0]['signal_jepa'], agg['rows'][0]['eegsimpleconv']
    m = esc['mode']
    found = {'feature_maps': int(re.search(r'feature_maps (\d+)', m).group(1)),
             'n_convs': int(re.search(r'n_convs (\d+)', m).group(1)),
             'resampling_freq_hz': int(re.search(r'resampling_freq (\d+)', m).group(1)),
             'kernel_size': int(re.search(r'kernel_size (\d+)', m).group(1)),
             'training_epochs': int(re.search(r'(\d+) epochs', m).group(1)),
             'optimizer': re.search(r'(AdamW)', m).group(1),
             'lr': float(re.search(r'lr ([\d.e-]+)', m).group(1)),
             'weight_decay': float(re.search(r'weight decay ([\d.]+)', m).group(1)),
             'batch': int(re.search(r'batch (\d+)', m).group(1))}
    require(found == ESC_CONFIGURATION, 'EEGSimpleConv configuration')
    require('internally to 80 Hz' in esc['input_contract'] and esc['input_contract'].startswith("the matrix's published 250 Hz"),
            'EEGSimpleConv input')
    require(re.search(r'ridge \(alpha 100, cholesky, class-balanced\) fitted on training-fold people only', sj['mode'])
            and sj['mode'].startswith('frozen checkpoint (all 3,456,852 parameters) + standardised ridge'),
            'Signal-JEPA head')
    t = sj['input_contract']
    band = re.search(r'band-passed ([\d.]+)-(\d+) Hz', t)
    rate = re.search(r'resampled to (\d+) Hz \((\d+) samples\)', t)
    require(band and rate, 'Signal-JEPA input contract')
    adapter = {'band_pass_hz': [float(band.group(1)), int(band.group(2))], 'sampling_rate_hz': int(rate.group(1)),
               'window_samples': int(rate.group(2))}
    require(adapter == {'band_pass_hz': [0.5, 40], 'sampling_rate_hz': 128, 'window_samples': 256}, 'Signal-JEPA adapter')
    for row in agg['rows']:
        require(row['signal_jepa']['input_contract'] == t and row['eegsimpleconv']['mode'] == m
                and row['eegsimpleconv']['input_contract'] == esc['input_contract'], 'one configuration per model')
    return found, adapter, t[:-len(V9_CLAUSE)], esc['input_contract']


def check_inputs_record(inputs):
    w = inputs['models']['Signal-JEPA weights']
    require(w['url'] == 'https://huggingface.co/' + CHECKPOINT['repository'] and w['revision'] == CHECKPOINT['revision']
            and w['file'] == CHECKPOINT['file'] and w['sha256'] == CHECKPOINT['sha256'], 'Signal-JEPA checkpoint')
    require(w['licence'].startswith('MIT (pinned model-card metadata') and w['gated'] is False, 'Signal-JEPA weights licence')
    require(w['pretraining_data'].startswith('Lee2019 (OpenBMI), as named on the model card'), 'pretraining data')
    require(w['paper'] == 'https://arxiv.org/abs/2403.11772', 'Signal-JEPA paper')
    code = inputs['models']['Signal-JEPA and EEGSimpleConv code']
    require(code['package'].startswith('braindecode 1.5.1') and code['licence'].startswith('BSD-3-Clause'), 'code licence')
    e = inputs['models']['EEGSimpleConv weights']
    require(e['paper'] == 'https://arxiv.org/abs/2309.07159' and e['author_repository_licence'].startswith('unclear'),
            'EEGSimpleConv paper and author repository licence')
    require(inputs['data']['mi-rest']['licence'] == 'CC0-1.0', 'ds003810 licence')
    require(inputs['data']['arithmetic-rest']['licence'] == 'Open Data Commons Attribution License 1.0', 'EEGMAT licence')


# ---------------------------------------------------------------------------------------------------- refusals
def numbers(obj, trail='$'):
    if isinstance(obj, bool):
        return
    if isinstance(obj, (int, float)):
        yield trail, obj
    elif isinstance(obj, dict):
        for k, v in obj.items():
            yield from numbers(v, f'{trail}.{k}')
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            yield from numbers(v, f'{trail}[{i}]')


def strings(obj, trail='$'):
    if isinstance(obj, dict):
        for k, v in obj.items():
            yield f'{trail}.<key>', str(k)
            yield from strings(v, f'{trail}.{k}')
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            yield from strings(v, f'{trail}[{i}]')
    elif isinstance(obj, str):
        yield trail, obj


def keys(obj, trail='$'):
    if isinstance(obj, dict):
        for k, v in obj.items():
            yield f'{trail}.{k}', k
            yield from keys(v, f'{trail}.{k}')
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            yield from keys(v, f'{trail}[{i}]')


def refused_values(agg, audit, study):
    """Numbers that must never appear in the payload: the owner-request EEGSimpleConv interval, the study record's
    per-seed values, spreads, ranges, per-seed intervals and run times, and the audit's other-device values."""
    out = []
    held = agg['available_on_owner_request_not_recommended_now']['eegsimpleconv_seed_averaged_descriptive_interval_95_percent']
    for pair in held.values():
        out += pair
    for ds in study['datasets']:
        for r in ds['results']:
            for k in ('seed_balanced_accuracy', 'seed_macro_f1'):
                out += list((r.get(k) or {}).values())
            for k in ('three_seed_balanced_accuracy_sample_std', 'three_seed_balanced_accuracy_range_percentage_points',
                      'measured_training_runtime_seconds_all_three_seeds'):
                if r.get(k) is not None:
                    out.append(r[k])
            for pair in (r.get('seed_matched_paired_delta_bootstrap_95_percentage_points') or {}).values():
                out += pair
    for v in audit['checks']['D_signal_jepa_rederivation']['cpu_arm']['cpu_values_for_reference'].values():
        out += [v['balanced_accuracy'], v['paired_delta_percentage_points'], *v['paired_bootstrap_95_percentage_points']]
    out = [float(x) for x in out if isinstance(x, (int, float)) and not isinstance(x, bool)]
    require(len(out) >= 30, 'the refused values were not all found in the records')
    forms = set()
    for x in out:
        forms |= {x, x * 100, x / 100}
    return forms


def text_findings(trail, s):
    found = []
    blank = re.sub(r'https?://\S+', ' ', s)
    if PRIVATE_TEXT.search(blank):
        found.append('private or venue word')
    if blocks_cca.REFUSED_TEXT.search(blank):
        found.append('refused text')
    if nsp_guard.refused(s, 'site'):
        found.append('refused token')
    if LOCAL_ROOTS.search(s):
        found.append('local path')
    if HOST_TEXT.search(blank):
        found.append('host or device word')
    if VERSION_LABEL.search(blank):
        found.append('version label')
    if UPDATE_MARKER.search(s):
        found.append('update marker')
    if COMMENTER.search(s):
        found.append('the thread figure')
    if READING.search(s.replace(READING_EXEMPT, ' ')):
        found.append('reading or ranking word')
    if SEED_TEXT.search(s):
        found.append('seed number')
    if HAN.search(s):
        found.append('Han character')
    if re.search(r'ICLR\s*2027', s, re.IGNORECASE):
        found.append('ICLR 2027')
    return [f'{trail}: {f}' for f in found]


def refusals(payload, forbidden_values=frozenset()):
    """Raise on any refused key, value or text in the payload (each rule has its own message)."""
    problems = []
    for trail, k in keys(payload):
        if k in REFUSED_KEYS or (k not in KEY_EXEMPT and any(f in k.lower() for f in REFUSED_KEY_FRAGMENTS)):
            problems.append(f'{trail}: refused key')
    for trail, x in numbers(payload):
        if x in SEED_IDS:
            problems.append(f'{trail}: a seed id')
        if isinstance(x, float) and x in forbidden_values:
            problems.append(f'{trail}: a withheld value')
    for trail, s in strings(payload):
        if trail.endswith('.<key>'):
            continue
        problems += text_findings(trail, s)
    try:
        validate_public(payload)
    except ValueError as e:
        problems.append(str(e))
    require(not problems, 'refused: ' + '; '.join(problems[:12]))


# ------------------------------------------------------------------------------------------------------ rounding
SIBLING = {'pct2raw': 'pct1raw', 'ppr2': 'ppr1', 'sgr2': 'sgr1'}


class Leaves:
    """Every printed leaf goes through site_rounding.store at its printed format; a two-decimal leaf is also stored at
    its one-decimal sibling, and when that snaps it to a half that is exact in binary the half is what is stored."""

    def __init__(self):
        self.ties, self.formats = [], {}

    def put(self, raw, fmt, path):
        require(path not in self.formats or self.formats[path] == fmt, f'{path}: two formats')
        self.formats[path] = fmt
        if isinstance(raw, int) and not isinstance(raw, bool):
            stored, tie = site_rounding.store(raw, fmt)
            require(tie is None and stored == raw, f'{path}: a count is a count')
            return raw
        stored, tie = site_rounding.store(raw, fmt)
        require(tie is None, f'{path}: a half at its printed precision')
        sib = SIBLING.get(fmt)
        if sib:
            s1, t1 = site_rounding.store(raw, sib)
            if t1 is not None:
                if s1 != stored:
                    stored2, tie2 = site_rounding.store(s1, fmt)
                    require(tie2 is None and site_rounding.site(stored2, fmt) == site_rounding.site(stored, fmt),
                            f'{path}: the half prints differently at its own format')
                    stored = stored2
                rec = {'leaf': path, 'value': stored, 'fmt': fmt, 'prints': site_rounding.site(stored, fmt)}
                if stored != raw:
                    rec['unsnapped'] = raw
                self.ties.append(rec)
                self.ties.append({'leaf': path, **t1})
        require(site_rounding.site(stored, fmt) == site_rounding.rule(raw, fmt), f'{path}: prints its exact value')
        return stored


# -------------------------------------------------------------------------------------------------------- build
def build(manifest_bytes: bytes, copies: dict[str, Path]) -> dict:
    manifest = json.loads(manifest_bytes)
    require(manifest['release_id'] == RELEASE_ID and manifest['schema_version'] == SCHEMA, 'manifest identity')
    require(manifest['holds'] == [], 'the manifest holds something')
    d57_label = check_owner_decisions(manifest)
    served = {s['path']: s['sha256'] for s in manifest['inputs']['served_files']}
    require(set(served) == set(UNCHANGED.values()), 'the manifest pins the released files')
    for path, digest in served.items():
        require(sha(PROJECT / path) == digest, f'{path}: a released file changed')
    require(sha(PROJECT / UNCHANGED['mvp.json']) == sha(PROJECT / UNCHANGED['experiments.json']), 'mvp.json copies differ')
    mvp = json.loads((PROJECT / MVP).read_text())
    agg, audit = load(copies, 'aggregate'), load(copies, 'audit')
    amendments, seal, inputs = load(copies, 'amendments'), load(copies, 'seal'), load(copies, 'inputs')
    ind, study = load(copies, 'independent'), load(copies, 'study_aggregate')
    require(agg['source']['sha256'] == next(r['sha256'] for r in manifest['inputs']['records']
                                            if r['path'] == REC['study_aggregate']), 'the aggregate names the study record')
    caveats = check_gate_record(ind, manifest, d57_label)
    check_audit(audit, amendments, seal, manifest)
    check_mvp(mvp)
    check_inputs_record(inputs)
    configuration, adapter, sj_contract, esc_contract = read_configuration(agg)
    forbidden = refused_values(agg, audit, study)
    rows = rows_by_protocol(agg)

    L = Leaves()
    protocols = []
    for i, pid in enumerate(PROTOCOLS):
        row = rows[pid]
        track, eegnet = check_aggregate_row(row, mvp)
        sj, esc = row['signal_jepa'], row['eegsimpleconv']
        c, e = sj['comparison'], esc['comparison']
        at = f'protocols[{i}]'
        pct_iv = sj['descriptive_participant_interval_95_percent']
        protocols.append({
            'id': pid,
            'title': track['title'],
            'dataset': track['dataset'],
            'people': L.put(row['participants'], 'count', f'{at}.people'),
            'windows': L.put(row['windows'], 'count', f'{at}.windows'),
            'channels': L.put(row['channels'], 'count', f'{at}.channels'),
            'window_seconds': row['window_seconds'],
            'folds': L.put(5, 'count', f'{at}.folds'),
            'chance_level': 0.5,
            'signal_jepa': {
                'balanced_accuracy': sj['balanced_accuracy'],
                'macro_f1': L.put(sj['macro_f1'], 'num3', f'{at}.signal_jepa.macro_f1'),
                'interval_95': [x / 100 for x in pct_iv],
                'percent': {
                    'balanced_accuracy': L.put(sj['balanced_accuracy_percent'], 'pct2raw',
                                               f'{at}.signal_jepa.percent.balanced_accuracy'),
                    'interval_95': [L.put(x, 'pct2raw', f'{at}.signal_jepa.percent.interval_95[{j}]')
                                    for j, x in enumerate(pct_iv)],
                },
                'interval_includes_chance': sj['interval_includes_chance_50'],
                'comparison': {
                    'comparator': 'eegnet-cell',
                    'comparator_row': 'eegnet',
                    'comparator_file': f'{pid}-results.csv',
                    'comparator_percent': L.put(eegnet['y'], 'pct1raw', f'{at}.signal_jepa.comparison.comparator_percent'),
                    'comparator_label': d57_label,
                    'eegnet_mean_file': f'{pid}-protocol.json',
                    'eegnet_three_seed_mean_percent': L.put(
                        track['seedSensitivity']['meanPercent'], 'pct2raw',
                        f'{at}.signal_jepa.comparison.eegnet_three_seed_mean_percent'),
                    'difference_pp': L.put(c['paired_delta_percentage_points'], 'ppr2',
                                           f'{at}.signal_jepa.comparison.difference_pp'),
                    'interval_pp': [L.put(x, 'sgr2', f'{at}.signal_jepa.comparison.interval_pp[{j}]')
                                    for j, x in enumerate(c['paired_participant_bootstrap_95_percentage_points'])],
                    'paired_on_same_people': True,
                    'bootstrap': {'draws': L.put(10000, 'count', f'{at}.signal_jepa.comparison.bootstrap.draws'),
                                  'unit': 'participant'},
                    'multiplicity': 'none',
                },
            },
            'eegsimpleconv': {
                'seed_mean_balanced_accuracy': esc['seed_mean_balanced_accuracy'],
                'seed_mean_macro_f1': L.put(esc['seed_mean_macro_f1'], 'num3', f'{at}.eegsimpleconv.seed_mean_macro_f1'),
                'percent': {'seed_mean_balanced_accuracy': L.put(
                    esc['seed_mean_balanced_accuracy_percent'], 'pct2raw',
                    f'{at}.eegsimpleconv.percent.seed_mean_balanced_accuracy')},
                'parameters': L.put(esc['parameters'], 'count', f'{at}.eegsimpleconv.parameters'),
                'comparison': {
                    'comparator': 'eegnet-three-seed-mean',
                    'comparator_file': f'{pid}-protocol.json',
                    'comparator_percent': L.put(track['seedSensitivity']['meanPercent'], 'pct2raw',
                                                f'{at}.eegsimpleconv.comparison.comparator_percent'),
                    'mean_of_seed_matched_differences_pp': L.put(
                        e['mean_of_seed_matched_deltas_percentage_points'], 'ppr2',
                        f'{at}.eegsimpleconv.comparison.mean_of_seed_matched_differences_pp'),
                    'interval': None,
                    'interval_reason': 'the earlier study computed intervals per seed only',
                },
            },
        })
        require(c['bootstrap'].startswith('10,000 participant draws'), f'{pid}: draws')
        require(protocols[-1]['signal_jepa']['comparison']['comparator_percent'] == eegnet['y'], f'{pid}: cell anchor')
        require(protocols[-1]['eegsimpleconv']['comparison']['comparator_percent']
                == track['seedSensitivity']['meanPercent'], f'{pid}: mean anchor')

    # Notes: the English of the independent check's caveats; the three-seed mean becomes a slot read at build time.
    means = [p['signal_jepa']['comparison']['eegnet_three_seed_mean_percent'] for p in protocols]
    notes = []
    for note_id, caveat_id in NOTE_IDS:
        text = caveats[caveat_id]['en']
        note = {'id': note_id, 'text': text}
        if note_id == 'sj-comparator':
            m = MEAN_BRACES.search(text)
            require(m and [m.group(1), m.group(2)] == [site_rounding.rule(x, 'pct2raw')[:-1] for x in means],
                    'the comparator note names the two published three-seed means')
            require(not SEED_TEXT.search(text), 'the comparator note carries no seed number')
            note['text'] = text[:m.start()] + MEAN_SLOT + text[m.end():]
            note['slots'] = {'eegnet_three_seed_mean': {
                'leaf': 'protocols[].signal_jepa.comparison.eegnet_three_seed_mean_percent', 'fmt': 'pct2raw',
                'file': '<id>-protocol.json', 'field': 'seedSensitivity.meanPercent'}}
        notes.append(note)
    rule = caveats['comparison-rule']['en']

    sj_terms = inputs['models']['Signal-JEPA weights']
    data_rights = []
    for pid in PROTOCOLS:
        t, _ = mvp_track(mvp, pid)
        data_rights.append({'protocol': pid, 'dataset': t['dataset'], 'license': t['license'],
                            'license_url': t['licenseUrl'], 'attribution': t['attribution'], 'source': t['source']})
    pins = {r['path']: r['sha256'] for r in manifest['inputs']['records']}
    payload = {
        'schema_version': SCHEMA,
        'release_id': RELEASE_ID,
        'generated_at': DAY,
        'status': 'reviewed aggregate',
        'title': 'Signal-JEPA and EEGSimpleConv',
        'placement': {
            'pages': [f'/protocols/{pid}/' for pid in PROTOCOLS],
            'anchor': 'signal-jepa-eegsimpleconv',
            'position': 'the last section before methods-and-limits',
            'methods_anchors': ['signal-jepa', 'eegsimpleconv'],
            'directory_entries': ['Signal-JEPA', 'EEGSimpleConv'],
            'core_matrix_row': False, 'foundation_encoder_table': False, 'matrix_plot': False, 'leaderboard': False,
            'text': PLACEMENT_TEXT,
        },
        'models': {
            'signal_jepa': {
                'id': 'signal-jepa', 'name': 'Signal-JEPA', 'family': 'foundation', 'mode': SJ_MODE,
                'input_contract': sj_contract, 'input_short': SJ_INPUT_SHORT, 'input_adapter': adapter,
                'parameters': L.put(SJ_PARAMETERS, 'count', 'models.signal_jepa.parameters'),
                'head': {'kind': 'ridge', 'alpha': 100, 'standardised_on': 'the training people',
                         'class_weight': 'balanced', 'fitted_on': 'the training people only'},
                'checkpoint': dict(CHECKPOINT),
                'weights_licence': 'MIT', 'weights_licence_basis': 'model-card metadata at the pinned revision',
                'code_licence': 'BSD-3-Clause', 'code_basis': 'braindecode 1.5.1, SignalJEPA',
                'weights_distributed': False,
                'pretraining_data': 'Lee2019 (OpenBMI), as the model card names it',
                'pretraining_data_terms': 'not checked',
                'paper': sj_terms['paper'], 'model_card': sj_terms['url'],
            },
            'eegsimpleconv': {
                'id': 'eegsimpleconv', 'name': 'EEGSimpleConv', 'family': 'small', 'mode': ESC_MODE,
                'input_contract': esc_contract, 'input_short': ESC_INPUT_SHORT,
                'input_adapter': {'sampling_rate_hz': 250},
                'seeds': 3,
                'configuration': dict(configuration),
                'code_licence': 'BSD-3-Clause', 'code_basis': 'braindecode 1.5.1, EEGSimpleConv',
                'author_repository_licence': 'unclear', 'weights': None, 'weights_distributed': False,
                'paper': inputs['models']['EEGSimpleConv weights']['paper'],
                'docs': 'https://braindecode.org/stable/generated/braindecode.models.EEGSimpleConv.html',
            },
        },
        'protocols': protocols,
        'comparison_rule': rule,
        'notes': notes,
        'rights': {
            'data': data_rights,
            'signal_jepa': {'weights': 'MIT', 'weights_basis': 'the model card at revision 51232ee0',
                            'weights_distributed': False, 'code': 'BSD-3-Clause', 'code_basis': 'braindecode 1.5.1',
                            'pretraining_data': 'Lee2019 (OpenBMI)', 'pretraining_data_terms': 'not checked'},
            'eegsimpleconv': {'code': 'BSD-3-Clause', 'code_basis': 'braindecode 1.5.1',
                              'author_repository_licence': 'unclear', 'weights': 'none; trained from scratch',
                              'weights_distributed': False},
        },
        'correction': {
            'date': DAY, 'files': ['experiments.json'],
            'released_status': {name: RELEASED_STATUS for name in RELEASED_NOTES},
            'released_notes': dict(RELEASED_NOTES),
            'text_en': CORRECTION_EN,
            'href': SECTION_HREF,
        },
        'directory_status': {
            'released_status': RELEASED_STATUS, 'suggested_status': SUGGESTED_STATUS, 'page': SECTION_HREF,
            'notes': dict(DIRECTORY_NOTES),
        },
        'release_record': {
            'date': DAY, 'decided': '2026-11-05', 'placement_decided': DAY,
            'decision': DECISION, 'rights': RIGHTS, 'research_release': RESEARCH_RELEASE,
        },
        'audits': {'replication': REPLICATION, 'interpretation_review': 'independent',
                   'descriptive_interval': INTERVAL_AUDIT},
        'not_published': list(ind['not_published']),
        'printed_formats': dict(L.formats),
        'rounding': site_rounding.rounding_block(L.ties),
        'provenance': {
            'manifest_sha256': hashlib.sha256(manifest_bytes).hexdigest(),
            'aggregate_sha256': pins[REC['aggregate']], 'audit_sha256': pins[REC['audit']],
            'protocol_sha256': pins[REC['protocol']], 'amendments_sha256': pins[REC['amendments']],
            'inputs_sha256': pins[REC['inputs']], 'seal_sha256': pins[REC['seal']],
            'interpretation_review_sha256': pins[REC['interpretation']],
            'independent_interpretation_review_sha256': pins[REC['independent']],
            'results_handoff_sha256': pins[REC['handoff']],
            'study_aggregate_sha256': pins[REC['study_aggregate']],
            'study_replay_sha256': pins[REC['study_replay']],
            'mvp_sha256': served[MVP],
            'released_files_unchanged': list(UNCHANGED),
        },
    }
    check_payload(payload, forbidden, caveats, mvp)
    return payload


def prose(payload):
    """The reader-facing sentences whose typed figures must be payload leaves."""
    out = [payload['placement']['text'], payload['comparison_rule'], payload['correction']['text_en'],
           payload['release_record']['decision'], *payload['not_published'],
           *payload['directory_status']['notes'].values(), *(n['text'] for n in payload['notes']),
           payload['audits']['replication'], payload['audits']['descriptive_interval']]
    out += [p['signal_jepa']['comparison']['comparator_label'] for p in payload['protocols']]
    return out


def check_payload(payload, forbidden, caveats, mvp):
    refusals(payload, forbidden)
    require(json.loads(json.dumps(payload, allow_nan=False)) == payload, 'the payload is plain JSON')
    allowed = set()
    for _, x in numbers(payload):
        allowed |= {repr(x), str(x), f'{x:,}' if isinstance(x, int) else repr(x)}
        if isinstance(x, float) and x.is_integer():
            allowed.add(str(int(x)))
    for s in prose(payload):
        for m in FIGURE.finditer(re.sub(r'[A-Za-z]+\d+|\{[a-z_]+\}|SHA-256', ' ', s)):
            require(m.group(0).rstrip(',') in allowed, f'a typed figure outside the payload: {m.group(0)!r} in {s[:60]!r}')
    for p in payload['protocols']:
        sj, esc = p['signal_jepa']['comparison'], p['eegsimpleconv']['comparison']
        require(sj['comparator_label'] == caveats['d57-comparator-label']['en'], 'D57 label on Signal-JEPA')
        require(not any('label' in k for k in esc), 'no comparator label on EEGSimpleConv')
        require(esc['interval'] is None, 'no EEGSimpleConv interval')
        lo, hi = p['signal_jepa']['percent']['interval_95']
        require(p['signal_jepa']['interval_includes_chance'] is (lo <= 50 <= hi), 'chance flag')
    for name, fragment in payload['correction']['released_notes'].items():
        (m,) = [m for m in mvp['models'] if m['name'] == name]
        require(fragment in m['note'] and m['status'] == payload['correction']['released_status'][name],
                f'{name}: correction fragment')
    require(payload['not_published'] == [
        'Per-person, per-fold and per-window values, predictions, features, fitted heads, trained weights and participant identifiers.',
        'EEGSimpleConv’s per-seed balanced accuracies, their spread and range, and its per-seed intervals: only the mean of three seeds is published.',
        'An interval for EEGSimpleConv’s difference: the earlier study computed intervals per seed only.',
        'Measured run times, and the machines and storage paths of the runs.',
        'A partial fine-tuning arm, which was not run.',
        'The research aggregates, audits, reviews and handoffs themselves, pinned by SHA-256 in the release manifest because some carry private storage paths.',
    ], 'not_published is the six sentences of beside §3.3')
    ties = {(t['leaf'], t['fmt']) for t in payload['rounding']['ties']}
    for kt in site_rounding.known_ties(payload=NAME):
        require(any(t['value'] == kt.value and t['fmt'] == kt.fmt and t['prints'] == kt.expected
                    and t.get('unsnapped') == kt.unsnapped for t in payload['rounding']['ties']),
                f'KNOWN_TIES {kt.path} is not a tie of this payload')
    require(len(ties) == len(payload['rounding']['ties']) == len(site_rounding.known_ties(payload=NAME)),
            'the payload lists exactly its KNOWN_TIES')


# ------------------------------------------------------------------------------------------------------- output
def serialize(payload) -> bytes:
    return (json.dumps(payload, indent=2, ensure_ascii=False, allow_nan=False) + '\n').encode()


def export() -> bytes | None:
    ok, why = gate_open()
    if not ok:
        print(f'not exported: {why}; nothing written')
        return None
    manifest_bytes = MANIFEST.read_bytes()
    copies = copy_records(json.loads(manifest_bytes))
    data = serialize(build(manifest_bytes, copies))
    for out in OUTPUTS:
        out.parent.mkdir(parents=True, exist_ok=True)
        part = out.with_name(out.name + '.part')
        part.write_bytes(data)
        os.replace(part, out)
    require(all(out.read_bytes() == data for out in OUTPUTS), 'the two served copies differ')
    return data


def serialized_export() -> bytes:
    """The bytes the export would write now (for the build and HF checks)."""
    manifest_bytes = MANIFEST.read_bytes()
    return serialize(build(manifest_bytes, copy_records(json.loads(manifest_bytes))))


def inputs_available() -> bool:
    return all((PROJECT / p).is_file() for p in REC.values())


def main():
    data = export()
    if data is None:
        return 0
    payload = json.loads(data)
    print(f'exported {NAME}: {len(data)} bytes, sha256 {hashlib.sha256(data).hexdigest()}, '
          f'{len(payload["printed_formats"])} printed leaves, {len(payload["rounding"]["ties"])} ties, '
          f'{len(payload["protocols"])} protocols')
    return 0


if __name__ == '__main__':
    sys.exit(main())
