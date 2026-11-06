"""Release the random-initialization controls for five further encoder checkpoints (E3), aggregate-only, as one
section of /topics/does-pretraining-help/ beside the core matrix.

For REVE Large, ST-EEGFormer Base, ST-EEGFormer Large, SingLEM and EEGMamba on motor imagery and rest (mi-rest),
mental arithmetic and rest (arithmetic-rest) and sleep staging (sleep-scalp): per cell, the published frozen pretrained
score, the mean of three constructor-random initializations of the same architecture, their paired difference with a
paired participant-bootstrap interval, and the reading of that interval, under the published fixed readout (15 rows)
and the train-selected readout (15 sensitivity rows).

Its own publication boundary (Release Layout Plan M18, M33, M41, M1; areas/fm.md §4, §13):
- every record it reads is pinned by SHA-256 in research/publication_review_20261106/random-init-controls-release-
  manifest.json and read only through a read-only copy under research/publication_review_20261106/inputs/
  random-init-controls/ whose hash equals the original and the pin (D59); no record is edited or deleted (D62);
- it refuses unless the numeric audit passes every check, the interpretation record passes with no holds, the
  aggregate is complete with nothing left unrun, the C5 sample re-extraction receipt matched, every released file the
  manifest lists keeps its bytes and the quoted owner decisions equal the neutral copy;
- the review's export conditions: C1 an explicit reading per row in the protocol phrases, taken from the
  interpretation record and checked against the exact interval (never a rounded bound): fixed readout 10 above, 1
  below, 4 including zero; train-selected 9, 1, 5, the train-selected EEGMamba mental-arithmetic lower bound stored as
  the exact zero the numeric audit found; C2 the role rule without the clause about encoders that already carry
  random-initialization evidence on the page; C5 the receipt pinned; C6 no conference wording, the five display names
  of the published rows, SingLEM's downstream-excluded checkpoint named in a methods line;
- G4 (M41): each pretrained value is the served frozen-probe leaf of foundation-models-update.json, equal as a double
  (asserted for all 15, among them the three cells the log band-power ridge section compares with), and 100 times it
  is within 1e-9 of the per-protocol CSV cell;
- seed means only (D46): no per-seed value, range or standard deviation; cohort sizes 10, 36 and 20 only (D45);
- rounding (M1): every printed leaf goes through site_rounding.store at its print format; the payload carries
  rounding {rule, helper_sha256, ties}.
It refuses per-person, per-fold, per-window and per-seed keys, private paths, host and user names, conference and
venue wording, update markers, ranking words and the aggregate's mechanical reading strings.

    cd pipeline/publication && python3 export_random_init_controls_update.py [--check]
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import re
import shutil
import stat
from decimal import ROUND_HALF_EVEN, Decimal, localcontext
from fractions import Fraction
from pathlib import Path

import nsp_guard
import site_rounding as sr
from export_snapshot import validate_public
from ssvep_followups import blocks_cca

PROJECT = Path(__file__).resolve().parents[2]
REVIEW = PROJECT / 'research/publication_review_20261106'
MANIFEST = REVIEW / 'random-init-controls-release-manifest.json'
EXPORT_AUDIT = REVIEW / 'random-init-controls-export-audit.json'
PAYLOAD_NAME = 'random-init-controls-update.json'
OUTPUTS = (PROJECT / 'site/src/data' / PAYLOAD_NAME, PROJECT / 'site/public/data' / PAYLOAD_NAME)
RELEASE_ID = 'random-init-controls-update-20261106'
SCHEMA = 'bci-report-random-init-controls-update-v1'
RELEASE_DATE = '2026-11-06'
COMPARATOR = 'foundation-models-update.json'
COMPARATOR_SHA256 = 'eaaaaccb2e8b70cacc85db71726d63de036c83c3d60b7b4a9097f9aafafad13a'

# The records the brief names, by manifest label and SHA-256 prefix; the manifest carries the full hashes.
PINS = {
    'protocol': '9ca83641', 'aggregate': 'd778e00d', 'numeric audit': 'c6f20d2f', 'interpretation record': 'ee9c59b1',
    'results handoff': '6a3e4155', 'seal': 'e9a47ddd', 'freeze': 'a5aa0f8f', 'inputs': '9ed199b8',
    'inputs run addendum': '48995305', 'smoke': '65b21682', 'pre-run protocol check': '4095215a',
    'run handoff': '54c22821',
}
READ = ('protocol', 'aggregate', 'numeric audit', 'interpretation record', 'results handoff')
# The interpretation record's own names for the records it lists, mapped to the manifest labels.
INTERPRETATION_NAMES = {
    'protocol.json': 'protocol', 'freeze.json': 'freeze', 'inputs.json': 'inputs',
    'inputs-run-addendum.json': 'inputs run addendum', 'smoke.json': 'smoke', 'seal.json': 'seal',
    'aggregate.json': 'aggregate', 'audit.json': 'numeric audit', 'review/pre-execution-review.json': 'pre-run protocol check',
    'Random-Initialisation Controls for Four Further Encoders Run Handoff.md': 'run handoff',
}

ENCODERS = ('reve-large', 'steegformer-base', 'steegformer-large', 'singlem', 'eegmamba')
NAMES = ('REVE Large', 'ST-EEGFormer Base', 'ST-EEGFormer Large', 'SingLEM', 'EEGMamba')   # the published rows (C6)
FAMILY = {'reve-large': 'reve', 'steegformer-base': 'st-eegformer', 'steegformer-large': 'st-eegformer',
          'singlem': 'singlem', 'eegmamba': 'eegmamba'}
PROTOCOLS = ('mi-rest', 'arithmetic-rest', 'sleep-scalp')
PEOPLE = {'mi-rest': 10, 'arithmetic-rest': 36, 'sleep-scalp': 20}
G4_CELLS = (('singlem', 'mi-rest'), ('reve-large', 'arithmetic-rest'), ('steegformer-large', 'sleep-scalp'))
READOUTS = (('R1', 'fixed', 'contrasts_R1', 'R1'), ('R2', 'selected', 'contrasts_R2_sensitivity', 'R2_sensitivity'))
TALLY = {'fixed': {'above': 10, 'below': 1, 'overlap': 4}, 'selected': {'above': 9, 'below': 1, 'overlap': 5}}
READOUT_DEPENDENT = (('steegformer-large', 'mi-rest', 'above', 'overlap'),
                     ('steegformer-large', 'arithmetic-rest', 'overlap', 'above'),
                     ('eegmamba', 'arithmetic-rest', 'above', 'overlap'))
EXACT_ZERO = ('selected', 'eegmamba', 'arithmetic-rest', 0)    # numeric audit decisions.flag_1: the lower bound is 0
CASES = ('above', 'below', 'overlap')
LABEL = {'above': 'pretrained higher', 'below': 'random initializations higher', 'overlap': 'no difference shown'}
RULE_TEXT = {'above': 'interval wholly above zero', 'below': 'interval wholly below zero',
             'overlap': 'interval includes zero'}
PRINT_FORMATS = {'balanced_accuracy': 'pct1', 'difference': 'pp2', 'interval_95': 'sgn2'}
PERCENT_FORMATS = {'balanced_accuracy': 'pct1raw', 'difference': 'ppr2', 'interval_95': 'sgr2'}
ROLE_CLAUSE = re.compile(r'already carry random-init', re.IGNORECASE)
ST_EEGFORMER_PAPER = 'https://openreview.net/forum?id=5Xwm8e6vbh'   # as the published rows cite it
REVE_LICENCE = 'REVE Responsible Use License v1.0'
BACKEND = {'cuda': 'Local Ubuntu / CUDA'}   # the released backend label (plan M32); never a host name

LOCAL_ROOTS = re.compile(r'/(?:Volumes|Users|home|mnt|media|private|tmp|srv|root)/|(?:^|[\s(])~/', re.IGNORECASE)
HOST = re.compile(r'\btrx\w*|TRX50|hy-TRX|\bGal4\b|BCI_Arena|\btwu\b', re.IGNORECASE)
VENUE = re.compile(r'\bICLR\b|openreview|\bsubmission|\banonymous|\bunder review\b|\bworkshop\b', re.IGNORECASE)
HAN = re.compile(r'[㐀-鿿豈-﫿]')
VERSION_LABEL = re.compile(r'(?<![./\w-])v\d+\b')
UPDATE_MARKER = re.compile(r'(?<![\w-])(?:updated?|added|newly)(?![\w.-])|\bsince \d|\bnew (?:rows?|results?)\b',
                           re.IGNORECASE)
RANKING = re.compile(r'\b(?:best|top|highest|lowest|winner|beats?|leads?|strongest|weakest|outperform\w*|largest|'
                     r'smallest|ranks?|ranked|ranking|superior)\b', re.IGNORECASE)
EXCLUDED_WORDS = re.compile(r'\bZUNA\b|eeg-fm-masking|the other eleven checkpoints|pending|superseded|workstation',
                            re.IGNORECASE)
MECHANICAL = re.compile(r'random at or above pretrained|\(interval (?:above|below) zero\)|1\.5227|e-17', re.IGNORECASE)
REFUSED_KEYS = {'seeds', 'seed_range', 'seed_sd', 'sd', 'std', 'standard_deviation', 'min', 'max', 'range',
                'minimum', 'maximum', 'median', 'q1', 'q3', 'selected_alpha', 'alphas', 'host', 'machine_name',
                'run_facts', 'timings', 'seconds', 'features_sha256', 'reading_flag'}
REFUSED_KEY_FRAGMENTS = ('per_seed', 'per_person', 'per_participant', 'per_subject', 'per_fold', 'per_window',
                         'per_trial', 'prediction', 'probabilit', 'private', 'path', 'host', 'elapsed', 'timing',
                         'wall', 'memory', 'helped', 'harmed', 'subject', '_utc', 'feature')


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def rel(path: Path) -> str:
    return path.relative_to(PROJECT).as_posix()


def us(text: str) -> str:
    """The English page's spelling (initialization); the records write initialisation."""
    return text.replace('initialisation', 'initialization').replace('Initialisation', 'Initialization')


# ------------------------------------------------------------------------------------------------ records (D59)
def _read_only(path: Path) -> bool:
    return not (path.stat().st_mode & (stat.S_IWUSR | stat.S_IWGRP | stat.S_IWOTH))


def prepare_copies(manifest: dict, write: bool = True) -> dict:
    """Check every pinned record against its pin; copy each record the export reads (once), make the copy read-only
    and check it against the original and the pin. Returns {label: copy path} for the records read."""
    copies = {}
    entries = [(r['label'], r['path'], r['sha256'], r['copy']) for r in manifest['records']]
    entries += [(f"evidence {k}", e['path'], e['sha256'], e['copy']) for k, e in manifest['evidence'].items()]
    for label, path, pin, copy in entries:
        original = PROJECT / path
        require(original.is_file(), f'{label}: the pinned record is missing')
        require(sha(original.read_bytes()) == pin, f'{label}: the record no longer matches its pin')
        if copy is None:
            continue
        target = PROJECT / copy
        require(rel(target).startswith('research/publication_review_20261106/inputs/random-init-controls/'),
                f'{label}: the copy sits outside the inputs directory')
        if not target.exists():
            require(write, f'{label}: the read-only copy is missing (run the exporter without --check first)')
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(original, target)
            os.chmod(target, target.stat().st_mode & ~(stat.S_IWUSR | stat.S_IWGRP | stat.S_IWOTH))
        require(_read_only(target), f'{label}: the copy is writable')
        require(sha(target.read_bytes()) == pin, f'{label}: the copy differs from its pin')
        copies[label] = target
    for label, prefix in PINS.items():
        hit = [r for r in manifest['records'] if r['label'] == label]
        require(len(hit) == 1 and hit[0]['sha256'].startswith(prefix), f'{label}: the manifest pin is not {prefix}')
        require((hit[0]['copy'] is not None) == (label in READ), f'{label}: read/pinned-only status changed')
    return copies


def load_json(path: Path):
    return json.loads(path.read_text())


# ------------------------------------------------------------------------------------------------ figures (M1)
def percent(x: float) -> float:
    """100 times the stored double, rounded half even to 12 decimals (the percent blocks)."""
    with localcontext() as ctx:
        ctx.prec = 80
        return float((Decimal(x) * 100).quantize(Decimal(1).scaleb(-12), rounding=ROUND_HALF_EVEN))


class Figures:
    """Every printed leaf goes through site_rounding.store; collects the tie records."""

    def __init__(self):
        self.ties, self.leaves = [], 0

    def leaf(self, raw: float, fmt: str, where: str, exact_value=None) -> float:
        stored, tie = sr.store(raw, fmt, exact_value=exact_value)
        if exact_value is None:
            require(stored == raw, f'{where}: store changed a leaf ({raw!r} -> {stored!r})')
        self.leaves += 1
        if tie:
            tie = dict(tie)
            require('unsnapped' not in tie, f'{where}: a half whose double is not exact; store it in its printed unit')
            tie['leaf'] = where
            self.ties.append(tie)
        return stored

    def count(self, n: int, where: str) -> int:
        require(isinstance(n, int) and not isinstance(n, bool), f'{where}: a count must be a whole number')
        require(sr.site(n, 'count') == sr.rule(n, 'count'), f'{where}: the count would not print as itself')
        self.leaves += 1
        return n


# ------------------------------------------------------------------------------------------------ readings (C1)
def exact_bound(x: float) -> Fraction:
    return sr.exact(x)


def interval_case(lo: Fraction, hi: Fraction) -> str:
    if lo > 0:
        return 'above'
    if hi < 0:
        return 'below'
    return 'overlap'


def phrases(protocol: dict) -> dict:
    """The protocol's reading phrases (quoted in its reading_rules), in the English page's spelling."""
    out = {}
    for case in CASES:
        m = re.search(r'"([^"]+)"', protocol['reading_rules'][case])
        require(m, f'protocol reading_rules.{case}: no quoted phrase')
        out[case] = us(m.group(1))
    require(out['overlap'] == 'no difference shown', 'the overlap phrase changed')
    return out


# ------------------------------------------------------------------------------------------------ the payload
def build(manifest_bytes: bytes, write_copies: bool = True) -> dict:
    manifest = json.loads(manifest_bytes)
    require(manifest['release_id'] == RELEASE_ID and manifest['schema_version'] == SCHEMA, 'manifest release or schema')
    require(manifest['freeze_date'] == RELEASE_DATE, 'manifest freeze date')
    require(manifest['outputs'] == [rel(p) for p in OUTPUTS], 'manifest outputs')
    copies = prepare_copies(manifest, write=write_copies)
    pin = {r['label']: r['sha256'] for r in manifest['records']}

    protocol = load_json(copies['protocol'])
    agg = load_json(copies['aggregate'])
    audit = load_json(copies['numeric audit'])
    interp = load_json(copies['interpretation record'])
    receipt = load_json(copies['evidence c5_receipt'])

    # ---- gates: the numeric audit, the interpretation record, the aggregate
    require(audit['pass'] is True, 'numeric audit: not passed')
    require(audit['counts']['checks'] == audit['counts']['passed'] == 48 and audit['counts']['failed'] == 0,
            'numeric audit: not 48 of 48')
    require(audit['audited_records']['aggregate.json'] == pin['aggregate'], 'numeric audit: another aggregate')
    require(audit['audited_records']['protocol.json'] == pin['protocol'], 'numeric audit: another protocol')
    require(interp['pass'] is True and interp['holds'] == [], 'interpretation record: not a pass with no holds')
    for name, h in interp['records_reviewed_sha256'].items():
        require(pin[INTERPRETATION_NAMES[name]] == h, f'interpretation record: {name} differs from the pin')
    require(agg['status'] == 'complete' and agg['not_run'] == [], 'aggregate: not complete')
    require(agg['protocol_sha256'] == pin['protocol'] and agg['freeze_sha256'] == pin['freeze'],
            'aggregate: protocol or freeze hash differs from the pin')
    require(agg['R2_status'].startswith('B3 passed'), 'aggregate: the train-selected rows are not a sensitivity table')
    gates = agg['gates']
    require(gates['B0']['pass'] and gates['B3']['pass'] and gates['B4']['pass'] and gates['stopped'] is False,
            'aggregate: a gate failed')
    require(len(gates['B1_B2']) == 15 and all(g['pass'] for g in gates['B1_B2'].values()), 'aggregate: a bridge failed')
    require(gates['B4']['random_arms'] == gates['B4']['matches'] == 45, 'aggregate: random-state digests')
    require(all(r['run_minus_published'] == 0.0 for r in agg['pretrained_run_minus_published'])
            and len(agg['pretrained_run_minus_published']) == 15, 'aggregate: a pretrained arm differs from its cell')
    flag = audit['decisions']['flag_1_R2_boundary_eegmamba_arithmetic_rest']
    require('exactly 0' in flag['finding'] and 'no difference shown' in flag['decision'], 'numeric audit: zero decision')

    # ---- C5 receipt
    ev = manifest['evidence']
    require(receipt['result'] == 'matched', 'C5 receipt: not matched')
    require(receipt['freeze_sha256'] == pin['freeze'] and receipt['seal_sha256'] == pin['seal'], 'C5 receipt: binding')
    require(receipt['script_sha256'] == ev['c5_script']['sha256'], 'C5 receipt: script hash')
    require(receipt['state_sha256_equals_frozen_digest'] is True
            and all(receipt['sealed_features_checked'].values()), 'C5 receipt: state or sealed features')
    require(receipt['encoder'].startswith('REVE Large') and receipt['protocol'] == 'mi-rest'
            and receipt['extraction']['device'] == 'CPU' and receipt['extraction']['gpu_visible'] is False,
            'C5 receipt: arm')
    require(manifest['conditions']['C5'] == {'state': 'run', 'receipt': ev['c5_receipt']['path'], 'result': 'matched'},
            'manifest C5')

    # ---- owner decisions: the neutral copy, by key and text (M17)
    od = manifest['owner_decisions']
    neutral = load_json(PROJECT / od['file'])['decisions']
    require(set(od['quoted']) == {'D37', 'D45', 'D46'}, 'owner decisions: quoted keys')
    for k, text in od['quoted'].items():
        require(neutral.get(k) == text, f'owner decision {k}: the quoted text is not the current value')
    loc = od['local_source']
    require(loc['kept_local'] is True and loc['informational'] is True and set(loc) ==
            {'file', 'sha256_when_quoted', 'kept_local', 'informational'}, 'owner decisions: local source entry')

    # ---- released files keep their bytes; the comparator
    for path, h in manifest['released_files_unchanged'].items():
        require(sha((PROJECT / path).read_bytes()) == h, f'released file changed: {path}')
    comp = manifest['comparator']
    require(comp['sha256'] == COMPARATOR_SHA256 and comp['file'].endswith(COMPARATOR), 'comparator pin')
    require(manifest['released_files_unchanged'][comp['file']] == COMPARATOR_SHA256, 'comparator not in the unchanged list')
    fm_bytes = (PROJECT / comp['file']).read_bytes()
    require(sha(fm_bytes) == COMPARATOR_SHA256, 'comparator bytes')
    v9 = json.loads(fm_bytes)['results']['foundation-models-v9']
    v9_models = {m['id']: m for m in v9['models']}
    v9_cell = {(c['model'], c['protocol']): c for c in v9['frozen_probe']}
    v9_proto = {p['id']: p for p in v9['protocols']}
    csv_cell = {}
    for p in PROTOCOLS:
        path = PROJECT / 'site/public/data' / v9_proto[p]['file']
        require(sha(path.read_bytes()) == manifest['released_files_unchanged'][rel(path)], f'{path.name}: pin')
        for row in csv.DictReader(path.read_text().splitlines()):
            csv_cell[(row['model_id'], p)] = row
    require([tuple(c.values()) for c in comp['cells']] == list(G4_CELLS), 'comparator cells')

    # ---- encoders (C6) and protocols
    proto_enc = {e['id']: e for e in protocol['encoders']}
    require(tuple(e['id'] for e in protocol['encoders']) == ENCODERS, 'protocol encoders')
    encoders = []
    for eid, name in zip(ENCODERS, NAMES):
        pe, vm = proto_enc[eid], v9_models[eid]
        require(vm['name'] == name, f'{eid}: the published row is named {vm["name"]!r}')
        require(pe['checkpoint']['sha256'] == vm['checkpoint_sha256'], f'{eid}: another checkpoint than the published row')
        require(pe['feature_dim'].keys() == set(PROTOCOLS), f'{eid}: feature widths')
        encoders.append({
            'id': eid, 'name': name, 'family_slug': FAMILY[eid], 'revision': vm['revision'],
            'checkpoint_file': pe['checkpoint']['file'].rsplit('/', 1)[-1], 'checkpoint_sha256': vm['checkpoint_sha256'],
            'licence': vm['weights_licence'], 'paper': vm['paper'],
            'pooled_width': {p: pe['feature_dim'][p] for p in PROTOCOLS},
            'row_note': ROW_NOTES[eid],
        })
    require(encoders[3]['checkpoint_file'] == 'singlem_downstream_excluded.pt', 'SingLEM checkpoint')
    require(encoders[1]['paper'] == encoders[2]['paper'] == ST_EEGFORMER_PAPER, 'ST-EEGFormer paper link')
    fig = Figures()
    proto_data = {p['id']: p for p in protocol['data']['protocols']}
    protocols = []
    for p in PROTOCOLS:
        d, vp = proto_data[p], v9_proto[p]
        require(d['people'] == PEOPLE[p] == vp['people'], f'{p}: cohort size')
        require(d['chance_level'] == vp['chance_level'] == protocol['metrics']['chance'][p], f'{p}: chance level')
        protocols.append({
            'id': p, 'title': d['title'], 'dataset': d['dataset'], 'dataset_id': d['prepared_package_dir'],
            'people': fig.count(d['people'], f'protocols.{p}.people'),
            'windows': fig.count(d['windows'], f'protocols.{p}.windows'),
            'window_seconds': fig.count(d['window_seconds'], f'protocols.{p}.window_seconds'),
            'classes': fig.count(len(d['classes']), f'protocols.{p}.classes'),
            'chance': fig.leaf(d['chance_level'], 'pct1', f'protocols.{p}.chance'),
        })

    # ---- rows
    phrase = phrases(protocol)
    for case in CASES:
        require(us(protocol['reading_rules'][case]).endswith(f'"{phrase[case]}"'), f'reading rule {case}')
    proto_roles = {(c['encoder'], c['protocol']): c['role'] for c in protocol['contrasts']['cells']}
    sections = {}
    for key, readout, agg_key, interp_key in READOUTS:
        rows_a, rows_i = agg[agg_key], interp['results_full_precision'][interp_key]
        require([(r['encoder'], r['protocol']) for r in rows_a] == [(e, p) for p in PROTOCOLS for e in ENCODERS],
                f'{agg_key}: rows not in the fixed protocol and family order')
        require([(r['encoder'], r['protocol']) for r in rows_i] == [(r['encoder'], r['protocol']) for r in rows_a],
                f'{interp_key}: rows differ from the aggregate')
        out = []
        for i, (a, r) in enumerate(zip(rows_a, rows_i)):
            enc, p = a['encoder'], a['protocol']
            where = f'{"contrasts" if readout == "fixed" else "sensitivity"}[{i}]'
            for k in ('people', 'pretrained_balanced_accuracy', 'random_seed_averaged_balanced_accuracy', 'difference',
                      'paired_participant_bootstrap_95'):
                require(a[k] == r[k], f'{where}: {k} differs between the aggregate and the interpretation record')
            require(a['readout'] == key and a['people'] == PEOPLE[p], f'{where}: readout or people')
            pre, ran, diff = a['pretrained_balanced_accuracy'], a['random_seed_averaged_balanced_accuracy'], a['difference']
            lo, hi = a['paired_participant_bootstrap_95']
            require(abs((pre - ran) - diff) < 1e-12, f'{where}: difference is not pretrained minus random')
            require(lo <= diff <= hi, f'{where}: the difference lies outside its interval')
            if readout == 'fixed':
                cell = v9_cell[(enc, p)]
                require(pre == cell['balanced_accuracy'] == a['published_pretrained_balanced_accuracy'],
                        f'{where}: the pretrained value is not the served leaf of {COMPARATOR}')
                require(abs(100 * pre - float(csv_cell[(enc, p)]['primary_percent'])) < 1e-9,
                        f'{where}: the pretrained value differs from the per-protocol CSV cell')
                require(cell['people'] == PEOPLE[p] and cell['status'] == 'complete', f'{where}: published cell')
                role = a['role']
                require(role == r['role'] == proto_roles[(enc, p)], f'{where}: role')
            else:
                role = 'sensitivity'
            # C1: the reading is the interpretation record's, checked against the exact interval
            case = r['reading_rule_case']
            require(case in CASES and us(r['reading_phrase']) == phrase[case], f'{where}: reading phrase')
            exact_lo, exact_hi = exact_bound(lo), exact_bound(hi)
            zero_lo = (readout, enc, p, 0) == EXACT_ZERO
            if zero_lo:
                require(exact_lo == 0 and a.get('reading_flag') and 'exactly 0' in r.get('note', ''),
                        f'{where}: the exact-zero lower bound')
                require(a['reading'].startswith('pretrained above'), f'{where}: the mechanical reading changed')
            require(interval_case(exact_lo, exact_hi) == case, f'{where}: the reading does not follow its interval')
            row = {
                'encoder': enc, 'protocol': p, 'readout': readout, 'role': role,
                'people': fig.count(a['people'], f'{where}.people'),
                'pretrained': fig.leaf(pre, PRINT_FORMATS['balanced_accuracy'], f'{where}.pretrained'),
                'random_mean': fig.leaf(ran, PRINT_FORMATS['balanced_accuracy'], f'{where}.random_mean'),
                'difference': fig.leaf(diff, PRINT_FORMATS['difference'], f'{where}.difference'),
                'interval_95': [
                    fig.leaf(lo, PRINT_FORMATS['interval_95'], f'{where}.interval_95[0]',
                             exact_value=Fraction(0) if zero_lo else None),
                    fig.leaf(hi, PRINT_FORMATS['interval_95'], f'{where}.interval_95[1]')],
                'reading_case': case,
                'reading': phrase[case],
            }
            if zero_lo:
                require(row['interval_95'][0] == 0.0, f'{where}: zero bound')
            note = row_note(readout, enc, p, v9_cell)
            if note:
                row['note'] = note
            row['percent'] = {
                'pretrained': fig.leaf(percent(pre), PERCENT_FORMATS['balanced_accuracy'], f'{where}.percent.pretrained'),
                'random_mean': fig.leaf(percent(ran), PERCENT_FORMATS['balanced_accuracy'], f'{where}.percent.random_mean'),
                'difference': fig.leaf(percent(diff), PERCENT_FORMATS['difference'], f'{where}.percent.difference'),
                'interval_95': [fig.leaf(percent(row['interval_95'][j]), PERCENT_FORMATS['interval_95'],
                                         f'{where}.percent.interval_95[{j}]') for j in (0, 1)],
            }
            out.append(row)
        sections[readout] = out

    # ---- tallies, readout dependence, roles (C1, C2)
    tally = {ro: {c: sum(r['reading_case'] == c for r in rows) for c in CASES} for ro, rows in sections.items()}
    require(tally == TALLY, f'readings: {tally}')
    require(tally['fixed'] == interp['results_full_precision']['tally_R1']
            and tally['selected'] == interp['results_full_precision']['tally_R2_after_audit_decision'], 'tallies')
    dependent = [(a['encoder'], a['protocol'], a['reading_case'], b['reading_case'])
                 for a, b in zip(sections['fixed'], sections['selected']) if a['reading_case'] != b['reading_case']]
    require(tuple(dependent) == READOUT_DEPENDENT, f'readout-dependent cells: {dependent}')
    by_name = dict(zip(ENCODERS, NAMES))
    require([d['cell'] for d in interp['results_full_precision']['readings_that_differ_between_R1_and_R2']]
            == [f'{by_name[e]} x {p}' for e, p, _, _ in READOUT_DEPENDENT], 'readout-dependent cells (record)')
    roles = [r['role'] for r in sections['fixed']]
    require(roles.count('primary') == 7 and roles.count('secondary') == 8, 'roles: 7 primary, 8 secondary')
    role_rule = interp['primary_contrasts']['role_rule_as_it_should_read_in_the_export']
    require(not ROLE_CLAUSE.search(role_rule) and ROLE_CLAUSE.search(protocol['contrasts']['role_rule']),
            'C2: the corrected role rule')
    role_rule = role_rule.replace('published v9 frozen score', 'published frozen score')
    require('v9' not in role_rule, 'role rule: version label')
    chance_rows = [(e, p) for p in PROTOCOLS for e in ENCODERS if v9_cell[(e, p)]['interval_includes_chance']]
    require(chance_rows == [('singlem', 'arithmetic-rest')], f'published intervals including chance: {chance_rows}')

    # ---- exposure, coverage, methods
    for e in ENCODERS:
        for p in PROTOCOLS:
            require(v9_cell[(e, p)]['exposure']['status'] == 'not_exposed', f'{e} x {p}: exposure')
    require('not_exposed' in agg['exposure'] and 'fifteen' in agg['exposure'], 'aggregate exposure statement')
    topics = load_json(PROJECT / 'site/src/data/deployment-topics.json')
    eegpt = load_json(PROJECT / 'site/src/data/eegpt-core-update.json')
    dataset_protocol = {'ds003810': 'mi-rest', 'physionet-eegmat-1.0.0': 'arithmetic-rest'}
    earlier = sorted({(r['model'], dataset_protocol[r['dataset_id']]) for r in topics['rows']
                      if r.get('initialization') == 'constructor-random-mean'}
                     | {(r['model'], dataset_protocol[r['dataset_id']]) for r in eegpt['pretraining_attribution']['rows']
                        if r.get('initialization') == 'constructor-random-mean'})
    require(earlier == sorted((m, p) for m in ('labram', 'cbramod', 'eegpt') for p in ('mi-rest', 'arithmetic-rest')),
            f'earlier random-initialization controls: {earlier}')
    eeg_bridge = [g for k, g in gates['B1_B2'].items() if k.startswith('eegmamba/')]
    bitwise = sum(g['features_bitwise_equal'] for g in gates['B1_B2'].values())
    require(bitwise == 12 and all(g['prediction_disagreements'] == 0 for g in gates['B1_B2'].values()), 'bridges')
    eeg_max = max(g['features_max_abs_difference'] for g in eeg_bridge)
    eeg_max_text = f'{eeg_max:.1e}'.replace('e-0', 'e-')
    require(eeg_max_text == '2.6e-6', f'EEGMamba bridge: {eeg_max_text}')
    b3 = len(gates['B3']['rows'])
    devices = {g['device'] for g in gates['B1_B2'].values()} | {g['published_device'] for g in gates['B1_B2'].values()}
    require(devices == {'cuda'}, f'devices {devices}')
    backend = BACKEND['cuda']
    require(b3 == 4 and gates['B0']['cells'] == 15, 'B0, B3')
    r2 = protocol['methods']['readouts']['R2']
    alphas = ', '.join(f'{a:,.0f}' for a in r2['alpha_candidates_tie_order'][:-1]) + \
        f' and {r2["alpha_candidates_tie_order"][-1]:,.0f}'
    require(alphas == '100, 10,000 and 1' and protocol['methods']['readouts']['R1']['hyperparameters']['alpha'] == 100.0,
            f'readout alphas: {alphas}')
    unc = protocol['uncertainty']
    require(unc['draws'] == 10000 and unc['rng_seed'] == 20260920, 'bootstrap draws and seed')
    n_contrasts = len(sections['fixed'])
    exposure_checked = v9['pretraining_exposure']['checked_on']
    require(exposure_checked == '2026-10-04', 'exposure check date')

    payload = {
        'schema_version': SCHEMA,
        'release_id': RELEASE_ID,
        'generated_at': RELEASE_DATE,
        'status': 'reviewed aggregate',
        'title': 'Random-initialization controls for five further encoder checkpoints',
        'question': us(
            'For REVE Large, ST-EEGFormer Base, ST-EEGFormer Large, SingLEM and EEGMamba, on motor imagery and rest, '
            'mental arithmetic and rest, and sleep staging: the paired difference, over the same held-out people, '
            'between the published pretrained encoder and the same architecture with constructor-random weights (the '
            'mean of three initialisations), both read by the published frozen ridge head.'),
        'placement': {'page': '/topics/does-pretraining-help/', 'anchor': 'random-init-further', 'matrix': False,
                      'leaderboard': False,
                      'beside': 'the published pretrained-minus-random rows of LaBraM, CBraMod and EEGPT'},
        'metric_units': ('Balanced accuracy is the equal-person mean of per-person balanced accuracy, a proportion in '
                         '[0, 1]; differences and interval bounds are differences of proportions (100 times for '
                         'percent or percentage points). Percent blocks hold 100 times the value rounded to 12 '
                         'decimals. People and windows are whole numbers.'),
        'print_formats': {**PRINT_FORMATS, 'percent': dict(PERCENT_FORMATS), 'counts': 'count'},
        'design': {
            'backend': backend,
            'frozen_recipe': ('The published frozen-probe recipe with only the weights changed: the published 250 Hz '
                              'microvolt windows (2 s; a 30 s sleep epoch is the mean of the pooled features of 15 '
                              'two-second segments), recorded channels only, each encoder’s published input view '
                              'and pooling, strict fp32, and the published participant-disjoint folds, five per task.'),
            'readouts': {
                'fixed': {'label': 'Fixed readout', 'role': 'primary',
                          'text': ('The published rows’ head: ridge, alpha 100, on features standardized on the '
                                   'training folds, class-balanced.')},
                'selected': {'label': 'Train-selected readout', 'role': 'sensitivity',
                             'text': (f'Alpha chosen among {alphas} on inner-validation people drawn from the '
                                      f'outer-training people only, then refit on all outer-training people.')},
            },
            'random_init': {
                'count': fig.count(len(protocol['methods']['random_initialisation']['seeds']), 'design.random_init.count'),
                'rule': ('Each encoder’s own upstream constructor, built on CPU after fixed seeds (the published '
                         'controls’ seeds); every parameter and buffer of the encoder is replaced, and the input '
                         'view, channel tables, electrode positions, pooling, head and folds stay as published.'),
                'only_mean_published': True,
            },
            'contrast': ('Per person, the pretrained balanced accuracy minus the mean over the three random '
                         'initializations; the cohort value is the equal-person mean of these differences.'),
            'interval': {
                'kind': 'paired participant bootstrap', 'statistic': 'equal-person mean of per-person differences',
                'level': 0.95, 'draws': fig.count(protocol['uncertainty']['draws'], 'design.interval.draws'),
                'seed': protocol['uncertainty']['rng_seed'], 'percentiles': [2.5, 97.5],
                'multiplicity_correction': False,
                'text': (f'{unc["draws"]:,} paired participant draws (seed {unc["rng_seed"]}), 2.5 and 97.5 '
                         f'percentiles; each draw keeps a person’s pretrained and random values together.'),
            },
            'reading_rules': {c: {'label': LABEL[c], 'rule': RULE_TEXT[c], 'phrase': phrase[c]} for c in CASES},
            'roles': {
                'rule': role_rule, 'primary': roles.count('primary'), 'secondary': roles.count('secondary'),
                'use': ('Roles set reporting priority only: all fifteen fixed-readout contrasts are printed with equal '
                        'prominence, and the roles are not confirmatory.'),
            },
            'multiplicity': {'contrasts': fig.count(n_contrasts, 'design.multiplicity.contrasts'),
                             'note': (f'With {n_contrasts} uncorrected intervals, about one in twenty can exclude '
                                      f'zero by chance.')},
        },
        'encoders': encoders,
        'protocols': protocols,
        'contrasts': sections['fixed'],
        'sensitivity': sections['selected'],
        'readings': {
            'tally': tally,
            'readout_dependent': [{'encoder': e, 'protocol': p, 'fixed': f, 'selected': s}
                                  for e, p, f, s in READOUT_DEPENDENT],
        },
        'coverage': {
            'checkpoints': len(ENCODERS), 'models': len(set(FAMILY.values())), 'protocols': list(PROTOCOLS),
            'earlier_controls': {'models': ['labram', 'cbramod', 'eegpt'], 'protocols': ['mi-rest', 'arithmetic-rest']},
        },
        'pretrained_equals_published': True,
        'gates': {'B0': 'pass', 'B1_B2': f'{len(gates["B1_B2"])} of {len(gates["B1_B2"])} pass', 'B3': 'pass',
                  'B4': 'pass'},
        'methods_note': [
            {'id': 'machine', 'text': (f'Every arm ran on {backend} with deterministic settings; the pretrained and '
                                       f'random arms of a cell share the device and the session.')},
            {'id': 'pretrained-arm', 'text': (
                f'Each pretrained arm was re-extracted and matched its published cell before its random arms ran: '
                f'identical predictions in all {len(gates["B1_B2"])} cells, features bitwise equal in {bitwise} and '
                f'within {eeg_max_text} for EEGMamba (CUDA kernel arithmetic). Only the random arms are new.')},
            {'id': 'checkpoints', 'text': (
                f'SingLEM is its downstream-excluded checkpoint ({encoders[3]["checkpoint_file"]}), the checkpoint of '
                f'the published row; ST-EEGFormer Base and Large are the official release files '
                f'{encoders[1]["checkpoint_file"]} and {encoders[2]["checkpoint_file"]}.')},
            {'id': 'gates', 'text': (
                f'The published head reproduced all {gates["B0"]["cells"]} published cells from their saved features; '
                f'every random state matched its digest, frozen before the run; the train-selected head reproduced '
                f'the {b3} published LaBraM and CBraMod train-selected values.')},
            {'id': 'export-sample', 'text': (
                f'An export check rebuilt one of REVE Large’s three random initializations on CPU, re-extracted '
                f'{receipt["windows"]} of the {receipt["of_windows"]:,} motor-imagery windows and matched the sealed '
                f'features.'),
             'windows': fig.count(receipt['windows'], 'methods_note.export-sample.windows'),
             'of_windows': fig.count(receipt['of_windows'], 'methods_note.export-sample.of_windows'),
             'result': receipt['result']},
        ],
        'exposure': {
            'checked_on': exposure_checked, 'status': 'not_exposed',
            'cells': fig.count(len(ENCODERS) * len(PROTOCOLS), 'exposure.cells'),
            'confidence': {e: v9_cell[(e, 'mi-rest')]['exposure']['confidence'] for e in ENCODERS},
            'text': (f'None of the three datasets is in these four models’ published pretraining lists (checked '
                     f'{exposure_checked}; EEGMamba’s list read from its official code).'),
        },
        'rights': {
            'models': [
                {'family': 'reve', 'encoders': ['reve-large'], 'licence': REVE_LICENCE, 'version': 'reve-large @ 317531c7',
                 'conditions': ['aggregate scientific results only',
                                'no re-identification, inversion, membership inference or profiling',
                                'cite the REVE paper and name the model version', 'no adapted weights'],
                 'paper': encoders[0]['paper'],
                 'positions': f'brain-bzh/reve-positions @ {_short(proto_enc["reve-large"]["checkpoint"]["position_bank"])}'},
                {'family': 'st-eegformer', 'encoders': ['steegformer-base', 'steegformer-large'], 'licence': 'MIT',
                 'note': ('The repository README reserves the paper, the diagrams and the ST-EEGFormer name; none is '
                          'reproduced.'),
                 'paper': ST_EEGFORMER_PAPER},
                {'family': 'singlem', 'encoders': ['singlem'], 'licence': 'MIT', 'paper': encoders[3]['paper']},
                {'family': 'eegmamba', 'encoders': ['eegmamba'], 'licence': 'MIT', 'paper': encoders[4]['paper']},
            ],
            'datasets': [{'protocol': p, 'dataset': v9_proto[p]['rights']['name'], 'source': v9_proto[p]['rights']['source'],
                          'version': v9_proto[p]['rights']['version'], 'licence': v9_proto[p]['rights']['license'],
                          'licence_url': v9_proto[p]['rights']['licenseUrl'],
                          'attribution': v9_proto[p]['rights']['attribution']} for p in PROTOCOLS],
            'weights_distributed': False,
            'random_weights_distributed': False,
            'text': 'Aggregate results only; downloaded and random weights stay local.',
        },
        'required_limitations': required_limitations(n_contrasts, protocol),
        'not_published': NOT_PUBLISHED,
        'release_record': {
            'date': RELEASE_DATE,
            'decision': ('Publish the random-initialization controls for REVE Large, ST-EEGFormer Base and Large, '
                         'SingLEM and EEGMamba on three tasks as aggregates: one section of the does-pretraining-help '
                         'page beside the published rows, outside the core matrix.'),
            'rights': ('REVE Large under the REVE Responsible Use License v1.0 (reve-large @ 317531c7): aggregate '
                       'scientific results only. ST-EEGFormer, SingLEM and EEGMamba under MIT. Downloaded and random '
                       'weights stay local.'),
        },
        'audits': {
            'numeric': {'checks': audit['counts']['checks'], 'passed': audit['counts']['passed']},
            'interpretation': {'pass': True, 'holds': 0},
            'export': {'file': EXPORT_AUDIT.name},
        },
        'rounding': sr.rounding_block(fig.ties),
        'provenance': {
            'manifest_sha256': sha(manifest_bytes),
            'records_sha256': {
                'protocol': pin['protocol'], 'freeze': pin['freeze'], 'aggregate': pin['aggregate'],
                'numeric_audit': pin['numeric audit'], 'interpretation': pin['interpretation record'],
                'results_handoff': pin['results handoff'], 'seal': pin['seal']},
            'c5_receipt_sha256': ev['c5_receipt']['sha256'],
            'comparator': {'file': COMPARATOR, 'sha256': COMPARATOR_SHA256},
            'released_files_unchanged': sorted({Path(p).name for p in manifest['released_files_unchanged']}),
        },
    }
    scrub(payload)
    return payload


def _short(position_bank: str) -> str:
    m = re.search(r'@ ([0-9a-f]{8})', position_bank)
    require(m, 'REVE position bank revision')
    return m.group(1)


# The published rows' footnotes that travel with these rows, each once (caveat 11), as what they are.
ROW_NOTES = {
    'reve-large': 'Input removes the per-segment per-channel mean, as in the published row.',
    'steegformer-base': None,
    'steegformer-large': ('The authors’ downstream class uses a 1-based temporal index and Large may have been '
                          'pretrained with a 0-based one, so its temporal sinusoid may sit one position off; this '
                          'concerns the pretrained arm’s input handling.'),
    'singlem': ('Each channel is encoded independently, and the tokenizer leaves the last 0.25 s of each 2 s segment '
                'unseen, as in the published row.'),
    'eegmamba': None,
}


def row_note(readout, enc, p, v9_cell):
    """A caveat that belongs on one row (the interpretation record's caveats 6 and 8, and the exact-zero bound)."""
    if readout == 'fixed' and v9_cell[(enc, p)]['interval_includes_chance']:
        return 'Its published pretrained interval includes chance.'
    if readout == 'selected' and (enc, p) == EXACT_ZERO[1:3]:
        return 'The lower bound is exactly zero in exact arithmetic, so the interval includes zero.'
    if readout == 'selected' and p == 'sleep-scalp':
        return 'A five-class extension of the published binary train-selected readout, with no published reproduction.'
    return None


TASK = {'mi-rest': 'MI/rest', 'arithmetic-rest': 'mental workload', 'sleep-scalp': 'sleep staging'}   # page labels
WORDS = {1: 'one', 2: 'two', 3: 'three', 4: 'four', 5: 'five'}


def required_limitations(n_contrasts: int, protocol: dict) -> list:
    enc = {e['id']: e for e in protocol['encoders']}
    require('N(0, 0.02)' in enc['reve-large']['constructor_random_note']
            and 'zero-initialised' in enc['steegformer-base']['constructor_random_note'], 'constructor notes')
    require('C x 200' in enc['eegmamba']['pooling'] and 'concatenated' in enc['singlem']['pooling'], 'pooling notes')
    by_name = dict(zip(ENCODERS, NAMES))
    grouped = {}
    for e, p, _, _ in READOUT_DEPENDENT:
        grouped.setdefault(e, []).append(TASK[p])
    cells = ', and '.join(f'{by_name[e]} on {" and on ".join(ts)}' for e, ts in grouped.items())
    cohorts = (f'Cohorts of {PEOPLE["mi-rest"]} people on {TASK["mi-rest"]}, {PEOPLE["arithmetic-rest"]} on '
               f'{TASK["arithmetic-rest"]} and {PEOPLE["sleep-scalp"]} on {TASK["sleep-scalp"]}')
    return [
        {'id': 'frozen-readout', 'text': (
            'Each difference is for frozen encoders read by the published ridge head (alpha 100 on features '
            'standardized on the training folds, class-balanced); fine-tuning and adaptation are separate questions.')},
        {'id': 'random-baseline', 'text': (
            'The random arm is each upstream constructor\u2019s own initialization in the pinned environment (for '
            'example, REVE\u2019s linear weights drawn from N(0, 0.02) and ST-EEGFormer\u2019s channel-embedding '
            'projection starting at zero); three initializations with the published controls\u2019 seeds, mean only, '
            'and the intervals are paired participant bootstraps conditional on those three.')},
        {'id': 'within-encoder', 'text': (
            'Both arms of an encoder share its input view, pooling and feature width. Widths differ across encoders '
            '(EEGMamba keeps channels \u00d7 200 dimensions; SingLEM concatenates per-channel tokens), and random '
            'features can score well under a wide linear readout, so each difference is read within its encoder.')},
        {'id': 'readout-dependence', 'text': (
            f'The train-selected readout changes the reading of {WORDS[len(READOUT_DEPENDENT)]} cells: {cells}.')},
        {'id': 'cohorts-multiplicity', 'text': (
            f'{cohorts}; the intervals are descriptive participant bootstraps that ignore cross-validation '
            f'dependence, and with {n_contrasts} intervals without multiplicity correction about one in twenty can '
            f'exclude zero by chance.')},
        {'id': 'scope', 'text': (
            'Same task and recording setup with new people; cross-dataset, cross-day and deployment questions lie '
            'outside these results.')},
    ]


NOT_PUBLISHED = [
    'Per-seed values, seed ranges and seed standard deviations: only the mean of the three random initializations '
    'is published.',
    'Per-person, per-fold and per-window values; features, predictions, fitted heads and participant identifiers.',
    'Counts of people helped or harmed: none were computed.',
    'Random or adapted weights of any encoder: random states stay local, and downloaded weights are never '
    'redistributed.',
    'The alpha the train-selected readout chose in each fold.',
    'Timings, memory and device readings from the run.',
    'Bridge and gate details beyond the methods notes.',
    'The research records themselves, pinned by SHA-256 in the release manifest because several carry private '
    'storage paths.',
]


# ------------------------------------------------------------------------------------------------ refusals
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


def scrub(payload: dict) -> None:
    validate_public(payload)
    for trail, k in keys(payload):
        require(k not in REFUSED_KEYS and not any(f in k for f in REFUSED_KEY_FRAGMENTS), f'{trail}: refused key')
    for trail, s in strings(payload):
        bare = re.sub(r'https?://\S+', ' ', s)
        require(not LOCAL_ROOTS.search(s), f'{trail}: private path')
        require(not HOST.search(s), f'{trail}: host or user name')
        require(not blocks_cca.REFUSED_TEXT.search(bare), f'{trail}: refused text')
        require(not nsp_guard.refused(s, 'site'), f'{trail}: a refused token')
        require(not VENUE.search(bare), f'{trail}: conference or venue wording')
        require(not HAN.search(s), f'{trail}: Han characters belong in the site’s ZH module')
        require(trail.startswith('$.rights.datasets') or not VERSION_LABEL.search(s.replace(REVE_LICENCE, '')),
                f'{trail}: a version label')
        require('v9' not in s.lower(), f'{trail}: the published rows are named without their release label')
        require(not UPDATE_MARKER.search(s), f'{trail}: an update marker')
        require(not RANKING.search(s), f'{trail}: a ranking word')
        require(not EXCLUDED_WORDS.search(s), f'{trail}: an excluded word')
        require(not MECHANICAL.search(s), f'{trail}: the aggregate’s mechanical reading or residue')
        require(not ROLE_CLAUSE.search(s), f'{trail}: the role clause C2 drops')
    venue_urls = [s for _, s in strings(payload) if 'openreview' in s.lower()]
    require(set(venue_urls) <= {ST_EEGFORMER_PAPER}, 'a venue link other than the published rows’ citation')
    people = {r['people'] for r in payload['contrasts'] + payload['sensitivity']} | {p['people'] for p in payload['protocols']}
    require(people == {10, 36, 20}, f'cohort sizes {people}')


# ------------------------------------------------------------------------------------------------ main
def export_bytes(write_copies: bool = True) -> bytes:
    payload = build(MANIFEST.read_bytes(), write_copies=write_copies)
    return (json.dumps(payload, indent=2, ensure_ascii=False) + '\n').encode()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    parser.add_argument('--check', action='store_true', help='rebuild in memory and compare with the files on disk')
    args = parser.parse_args()
    data = export_bytes(write_copies=not args.check)
    if args.check:
        for out in OUTPUTS:
            require(out.read_bytes() == data, f'{rel(out)} differs from a fresh export')
        print(f'check: {PAYLOAD_NAME} matches a fresh export ({sha(data)})')
        return
    for out in OUTPUTS:
        out.write_bytes(data)
    print(f'wrote {PAYLOAD_NAME} ({len(data):,} bytes, sha256 {sha(data)}) to {", ".join(rel(o) for o in OUTPUTS)}')


if __name__ == '__main__':
    main()
