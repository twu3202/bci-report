"""Release the rows run under the core matrix's exact protocols in a dated file of their own (owner decision D51):
release core-matrix-update-20261106, schema bci-report-core-matrix-v1.

Three experiments enter the matrix, each audited and interpretation-reviewed:
- E1 (e1-fbcca-beta): FBCCA-M3-N7-H5 on beta-8ch and beta-4ch, training-free, with its four primary contrasts
  against the published CCA (C1, C3) and EEGNet (C2, C4) cells;
- E5 (e5-riemann-xdawn): TS+LR and MDM on mi-rest, arithmetic-rest and idle, XDAWNCov+TS+LR and xDAWN+LDA on
  p300-target and semantic-target, with P1-P4, the shown secondary groups, S1-S8 under D57, the ten sensitivity
  lines and the idle count differences;
- E2 (e2-core-cells): ShallowFBCSPNet, Deep4Net and CSP+LDA in the eighteen blank cells, with the 18 primary
  contrasts against the published EEGNet cells and the 7 descriptive ShallowFBCSPNet - Deep4Net contrasts.
E2 is always in: any failing E2 gate or mapping check stops the export.

Its own publication boundary. Every figure is read from a record the release manifest pins by SHA-256, through a
read-only copy under research/publication_review_20261106/inputs/core-matrix/ (D59): the exporter copies each pinned
record there, makes the copy read-only, checks it against the pin and the original, and reads only the copy.
- Release status from each experiment's aggregate, audit and interpretation review, never from a handoff.
- E2's review carries no machine-readable shown or caveat keys; the manifest's e2_review_map supplies them, and this
  exporter checks that map against the pinned handoff (every text equal to its quote, every row-note cell present,
  every typed figure equal to its leaf) and refuses instructions written as page text.
- Every printed leaf goes through pipeline/publication/site_rounding.py store(raw, fmt): the exact half is stored for
  a leaf within 1e-9 of a dyadic half, other leaves stay raw, and a TieError stops the export.
- Backend labels come from one table in this file (released style); the source labels that name a machine are
  matched with the host pattern of blocks_cca.REFUSED_TEXT and never spelled here.

What this export refuses:
- values per person, per fold, per trial, per window or per seed; seed ranges; predictions and fitted objects, by key;
- engineering keys (wall_seconds, near_tie_trials, total_seconds, peak_rss_bytes, people_bitwise_equal, run_facts,
  environment, machines, executable, venv, bridges_audit_record, device) and a non-empty seconds field (D61);
- the E5 idle mean test-window AUROC as any numeric leaf, in the JSON and every CSV;
- counts of people meeting a criterion (the idle abstain stays empty, D58);
- private paths and machine names, the thread rule of blocks_cca.REFUSED_TEXT, venue words, update markers, version
  labels and ranking words; an owner-decision id or an exporter instruction inside a printed caveat or row note.
experiments.json (= mvp.json), the eight <id>-results.csv and the eight <id>-protocol.json keep their bytes.

    cd pipeline/publication && python3 export_core_matrix_update.py           # write the JSON copies and 8 CSVs
    python3 export_core_matrix_update.py --check                              # rebuild and compare bytes
"""
from __future__ import annotations

import csv
import hashlib
import io
import json
import math
import os
import re
import shutil
import stat
import sys
from fractions import Fraction
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import site_rounding  # noqa: E402
from export_snapshot import validate_public  # noqa: E402
from site_rounding import TieError, store  # noqa: E402
from ssvep_followups.blocks_cca import REFUSED_TEXT  # noqa: E402

PROJECT = HERE.parents[1]
REVIEW = PROJECT / 'research/publication_review_20261106'
MANIFEST = REVIEW / 'core-matrix-release-manifest.json'
EXPORT_AUDIT = REVIEW / 'core-matrix-export-audit.json'
RELEASE_ID = 'core-matrix-update-20261106'
SCHEMA = 'bci-report-core-matrix-v1'
PAYLOAD = 'core-matrix-20261106.json'
OUTPUTS = (PROJECT / 'site/src/data' / PAYLOAD, PROJECT / 'site/public/data' / PAYLOAD)
CSV_DIR = PROJECT / 'site/public/data'
TRACKS = ('mi-rest', 'idle', 'beta-8ch', 'beta-4ch', 'arithmetic-rest', 'p300-target', 'semantic-target',
          'sleep-scalp')
EXPERIMENTS = ('e1', 'e5', 'e2')


def csv_name(track):
    return f'core-matrix-20261106-{track}.csv'


CSV_FILES = tuple(csv_name(t) for t in TRACKS)

# ---------------------------------------------------------------------------- the one label table (M32)
# Released style, never in a manifest. E2 maps its recorded device; a CPU cell ran on the machine of its protocol's
# network cells (the MPS protocols on the Mac, the CUDA protocols on the local Ubuntu machine).
BACKEND_LABEL = {
    ('e1', 'cpu'): 'Local Ubuntu / CPU, training-free',
    ('e5', 'core'): 'Local Ubuntu / CPU',
    ('e5', 'idle'): 'Apple M5 / CPU',
    ('e2', 'mps'): 'Apple M5 / MPS',
    ('e2', 'cuda'): 'Local Ubuntu / CUDA',
    ('e2', 'cpu', 'mps'): 'Apple M5 / CPU',
    ('e2', 'cpu', 'cuda'): 'Local Ubuntu / CPU',
}

# ---------------------------------------------------------------------------- the 112 cells (D64, M2)
# Not applicable only where the method's input assumption fails on the protocol: freq (CCA and FBCCA off SSVEP),
# erp (the three ERP-waveform methods on the four protocols whose classes no stimulus-locked transient defines),
# csp40 (the binary broadband CSP+LDA recipe on 40-target BETA). Temporal ridge, xDAWN+LDA and XDAWNCov+TS+LR on
# beta-8ch and beta-4ch are not run (D64). Everything else without a row is not run.
NON_SSVEP = ('mi-rest', 'idle', 'arithmetic-rest', 'p300-target', 'semantic-target', 'sleep-scalp')
NON_ERP = ('mi-rest', 'idle', 'arithmetic-rest', 'sleep-scalp')
APPLICABILITY = {
    **{('cca', t): 'freq' for t in NON_SSVEP},
    **{('fbcca', t): 'freq' for t in NON_SSVEP},
    **{(m, t): 'erp' for m in ('temporal-ridge', 'xdawn-lda', 'xdawncov-ts-lr') for t in NON_ERP},
    ('csp-lda', 'beta-8ch'): 'csp40',
    ('csp-lda', 'beta-4ch'): 'csp40',
}
REASONS = {
    'freq': 'they need the stimulation frequencies, and this protocol has none',
    'erp': ('they model the waveform of a stimulus-locked transient potential, and this protocol\'s classes are not '
            'defined by one'),
    'csp40': None,          # the E2 handoff's display wording, read from the pinned handoff
}
D64_NOT_RUN = (('temporal-ridge', 'beta-8ch'), ('temporal-ridge', 'beta-4ch'), ('xdawn-lda', 'beta-8ch'),
               ('xdawn-lda', 'beta-4ch'), ('xdawncov-ts-lr', 'beta-8ch'), ('xdawncov-ts-lr', 'beta-4ch'))
EXPECTED_COUNTS = {'cells': 112, 'methods': 14, 'protocols': 8, 'released': 39, 'in_this_file': 30, 'filled': 69,
                   'not_applicable': 26, 'not_run': 17}

# ---------------------------------------------------------------------------- names and pages
ADDED_NAMES = {'fbcca': 'FBCCA', 'ts-lr': 'TS+LR', 'mdm': 'MDM', 'xdawn-lda': 'xDAWN+LDA',
               'xdawncov-ts-lr': 'XDAWNCov+TS+LR'}
METHOD_PAGE = {'fbcca': '/methods/fbcca/', 'ts-lr': '/methods/riemannian/', 'mdm': '/methods/riemannian/',
               'xdawn-lda': '/methods/xdawn/', 'xdawncov-ts-lr': '/methods/xdawn/',
               'shallowfbcspnet': '/methods/shallowfbcspnet/', 'deep4net': '/methods/deep4net/',
               'csp-lda': '/methods/csp-lda/'}
E2_METHOD_MAP = {'shallowfbcspnet': 'shallowfbcspnet', 'deep4net': 'deep4net', 'csp-lda': 'csp-lda',
                 'csp-lda-ovr': 'csp-lda'}
E2_ORDER = ('shallowfbcspnet', 'deep4net', 'csp-lda', 'csp-lda-ovr')
E5_GROUP = {'primary': 'primary', 'S-vs-eegnet': 'vs-eegnet', 'S-other-method': 'vs-spectral-ridge',
            'S-vs-csp': 'vs-csp', 'S-vs-temporal-ridge': 'vs-temporal-ridge', 'S-vs-frozen-fm': 'vs-frozen',
            'S-arm': 'arms', 'S-within-family': 'within-family'}
E5_ARM = {('ts-lr', 'bp4-40'): 'OAS · 4–40 Hz', ('mdm', 'bp4-40'): 'OAS · 4–40 Hz',
          ('ts-lr', 'raw'): 'OAS · raw', ('mdm', 'raw'): 'OAS · raw',
          ('ts-lr', 'bp8-32'): 'OAS · 8–32 Hz', ('mdm', 'bp8-32'): 'OAS · 8–32 Hz',
          ('xdawncov-ts-lr', 'erp50'): '4 filters · 50 Hz', ('xdawn-lda', 'erp50'): '4 filters · 50 Hz',
          ('xdawncov-ts-lr', 'raw'): '4 filters · raw', ('xdawn-lda', 'raw'): '4 filters · raw',
          ('ts-lr', 'idle-native'): 'OAS · idle-native windows', ('mdm', 'idle-native'): 'OAS · idle-native windows'}
E5_PRIMARY_ARM = {'mi-rest': 'bp4-40', 'arithmetic-rest': 'bp4-40', 'p300-target': 'erp50',
                  'semantic-target': 'erp50'}
PAIRED = {'P3': 'S19', 'P4': 'S21'}                 # MIN-C rule 1: P3 and P4 print beside S19 and S21 (C3)
CARD_11 = '/topics/new-ssvep-frequencies/#practical-settings'
CAP_SHIFT = '/topics/fewer-electrodes/#cap-shift'
BETA_PAGES = ['/protocols/beta-8ch/', '/protocols/beta-4ch/']
E2_PROTOCOLS = ('mi-rest', 'beta-8ch', 'beta-4ch', 'arithmetic-rest', 'p300-target', 'semantic-target',
                'sleep-scalp')
D58_C10 = 'Left empty: counts of people meeting a criterion print only for cohorts of 10 or more.'
CSP_IDLE_LABEL_QUOTE = 'against the published CSP+LDA idle row (deterministic)'

FORMATS = {'balanced_accuracy_pct': 'pct1raw', 'interval_95_pct': 'pct1raw', 'macro_f1': 'num3',
           'mean_pp': 'ppr1', 'bounds': 'bnd1', 'idle_pct': 'pct1raw', 'chance_pct': 'pct1raw'}
INTERVAL_METHOD = 'participant bootstrap, 10,000 draws'
CONTRAST_METHOD = 'paired participant bootstrap, 10,000 draws'
RESULTS_COLUMNS = ('dataset', 'dataset_version', 'protocol_id', 'model', 'evaluation_mode', 'channels',
                   'participants', 'primary_metric', 'primary_percent', 'secondary_metric', 'secondary_value',
                   'descriptive_interval_low_percent', 'descriptive_interval_high_percent',
                   'always_abstain_participants', 'chance_level_percent', 'scoring_seconds', 'source', 'license',
                   'license_url', 'attribution', 'scope', 'model_rights')
ADDED_COLUMNS = ('release_id', 'method_id', 'experiment', 'recipe', 'role', 'backend', 'protocol_line',
                 'interval_method', 'at_or_below_chance', 'interval_includes_chance', 'commands_detected',
                 'command_trials', 'idle_false_activations', 'idle_trials')
COPIED_COLUMNS = ('dataset', 'dataset_version', 'protocol_id', 'source', 'license', 'license_url', 'attribution',
                  'scope')

# ---------------------------------------------------------------------------- refusals
REFUSED_KEYS = {'wall_seconds', 'near_tie_trials', 'total_seconds', 'peak_rss_bytes', 'people_bitwise_equal',
                'run_facts', 'environment', 'machines', 'executable', 'venv', 'bridges_audit_record', 'device',
                'host', 'min', 'max', 'median', 'p25', 'p75', 'private_outputs', 'publication_gate', 'internal',
                'scoring_seconds', 'secondary_mean_test_window_auroc', 'elapsed_seconds'}
REFUSED_KEY_FRAGMENTS = ('per_fold', 'per_person', 'per_participant', 'per_subject', 'per_seed', 'per_trial',
                         'per_window', 'seed_range', 'prediction', 'probab', 'auroc', 'participant_id', 'subject_id',
                         'threshold', 'confusion', 'wall', 'rss', '_utc', 'elapsed', 'private', 'path')
LOCAL_ROOTS = re.compile(r'/(?:Volumes|Users|home|mnt|media|private|tmp|srv|root|opt)/|(?:^|[\s(])~/', re.I)
HOST = REFUSED_TEXT            # private path roots, machine names and the thread rule; never spelled in this file
STATION = re.compile(r'work\s*-?\s*station', re.I)
VENUE = re.compile(r'ICLR|OpenReview|NeurIPS|submission|double-blind|anonymous', re.I)
VERSION_LABEL = re.compile(r'(?<![./\w-])[vV]\d+\b')
UPDATE_MARKER = re.compile(r'(?<![\w-])(?:updated?|added|newly)(?![\w.-])|\bsince \d|\bnew in\b', re.I)
RANKING = re.compile(r'\bbest\b|\btop\b|\bstrongest\b|\bweakest\b|\bleading\b|\bleads\b|\bwinners?\b|\bwins?\b'
                     r'|state[- ]of[- ]the[- ]art|outperform|significan|\bbeats?\b|superior|\branks?\b(?!-)|\branked\b'
                     r'|\branking\b|\bhighest\b|\blowest\b|\bp[- ]?values?\b', re.I)
FIFTY_FIVE = re.compile(r'(?<![\d.])55(?:\.0+)?\s*(?:%|per ?cent)|fifty[- ]five|(?<![\d.])0\.55(?!\d)', re.I)
D_ID = re.compile(r'\bD\d{1,2}\b')
INSTRUCTION = re.compile(r'once for|\(cell note|already flagged', re.I)
NUMBER = re.compile(r'(?<![\w.])\d[\d,]*(?:\.\d+)?')
TOL = 1e-9
WITHHELD_TOL = 1e-12


# ---------------------------------------------------------------------------- helpers
def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def close(a, b, label, tol=TOL):
    require(abs(a - b) <= tol, f'{label}: {a!r} and {b!r} differ')


def number(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)


def strings(value, trail='$'):
    if isinstance(value, dict):
        for k, v in value.items():
            yield from strings(v, f'{trail}.{k}')
    elif isinstance(value, list):
        for i, v in enumerate(value):
            yield from strings(v, f'{trail}[{i}]')
    elif isinstance(value, str):
        yield trail, value


def leaves(value, trail='$'):
    if isinstance(value, dict):
        for k, v in value.items():
            yield from leaves(v, f'{trail}.{k}')
    elif isinstance(value, list):
        for i, v in enumerate(value):
            yield from leaves(v, f'{trail}[{i}]')
    else:
        yield trail, value


def keys(value, trail='$'):
    if isinstance(value, dict):
        for k, v in value.items():
            yield f'{trail}.{k}', k
            yield from keys(v, f'{trail}.{k}')
    elif isinstance(value, list):
        for i, v in enumerate(value):
            yield from keys(v, f'{trail}[{i}]')


def sentences(text):
    return [s for s in re.split(r'(?<=\.)\s+(?=[A-Z])', text.strip()) if s]


def figures(text):
    return sorted(m.group(0).replace(',', '') for m in NUMBER.finditer(text))


def digits_of(printed):
    """The figure in a printed string, without sign, unit or grouping: '+0.1 pp' -> '0.1', '50.0%' -> '50.0'."""
    m = NUMBER.search(printed.replace('−', '-').lstrip('+-'))
    require(m is not None, f'no figure in {printed!r}')
    return m.group(0).replace(',', '')


# ---------------------------------------------------------------------------- inputs (D59, M33)
def load_manifest():
    raw = MANIFEST.read_bytes()
    m = json.loads(raw)
    require(m['release_id'] == RELEASE_ID and m['schema'] == SCHEMA, 'the manifest names another release')
    require(m['approval']['decision'] == 'released' and m['holds'] == [], 'the manifest does not release the file')
    require(set(m['sources']) == set(EXPERIMENTS), 'the manifest pins other experiments')
    return m, raw


def stage_copies(manifest, project=PROJECT):
    """Copy every pinned record to its read-only copy, check both against the pin, and return the copies' bytes."""
    root = (project / manifest['copies']['dir']).resolve()
    out = {}
    for exp in EXPERIMENTS:
        out[exp] = {}
        for key, ref in manifest['sources'][exp]['records'].items():
            orig, copy = project / ref['path'], project / ref['copy']
            require(copy.resolve().is_relative_to(root), f'{exp}.{key}: the copy is outside {manifest["copies"]["dir"]}')
            if orig.exists():
                require(sha(orig.read_bytes()) == ref['sha256'],
                        f'{exp}.{key}: {ref["path"]} is not the pinned record ({ref["sha256"][:12]})')
            if not copy.exists():
                require(orig.exists(), f'{exp}.{key}: neither the record nor its copy is on this machine')
                copy.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(orig, copy)
            mode = copy.stat().st_mode
            if mode & (stat.S_IWUSR | stat.S_IWGRP | stat.S_IWOTH):
                os.chmod(copy, mode & ~(stat.S_IWUSR | stat.S_IWGRP | stat.S_IWOTH))
            data = copy.read_bytes()
            require(sha(data) == ref['sha256'], f'{exp}.{key}: the copy is not the pinned record')
            if orig.exists():
                require(data == orig.read_bytes(), f'{exp}.{key}: the copy and the record differ')
            out[exp][key] = data
    return out


def docs_of(raw):
    """Parsed copies: JSON records as objects, handoffs as text."""
    return {exp: {k: (v.decode('utf-8') if k.endswith('handoff') else json.loads(v)) for k, v in recs.items()}
            for exp, recs in raw.items()}


def owner_decisions(manifest):
    od = manifest['approval']['ownerDecisions']
    raw = (PROJECT / od['file']).read_bytes()
    require(sha(raw) == od['sha256'], 'the neutral owner-decision copy changed; the release must be checked again')
    doc = json.loads(raw)
    require(set(od['quoted']) == {'D45', 'D46', 'D51', 'D57', 'D58', 'D61', 'D64'}, 'the manifest quotes other decisions')
    for k, text in od['quoted'].items():
        require(doc['decisions'][k] == text, f'owner decision {k} changed; the release must be checked again')
    local = manifest['approval']['localDecisionRecord']       # informational: its hash is never compared (M17)
    require(set(local) == {'file', 'sha256_when_quoted', 'kept_local', 'informational'}
            and local['file'] == doc['source']['file'] and local['kept_local'] is True and local['informational'] is True,
            'the local decision record is not listed as informational')
    d = od['quoted']
    require(all(n in d['D51'] for n in ('FBCCA', 'ShallowFBCSPNet', 'Deep4Net', 'CSP+LDA', 'TS+LR', 'MDM',
                                         'xDAWN+LDA', 'XDAWNCov+TS+LR', 'core matrix')), 'D51 places other rows')
    labels = re.findall(r'"([^"]+)"', d['D57'])
    require(len(labels) == 1 and 'one-seed EEGNet cell' in labels[0], 'D57 carries no single label')
    require('n = 4' in d['D58'] and 'idle' in d['D58'], 'D58 does not fix the idle cohort size')
    require('seconds' in d['D61'] and 'empty' in d['D61'], 'D61 does not leave the seconds empty')
    require(all(n in d['D64'] for n in ('beta-8ch', 'beta-4ch', 'Temporal ridge', 'xDAWN+LDA', 'XDAWNCov+TS+LR',
                                        'not run')), 'D64 marks other cells')
    return {'quoted': d, 'd57_label': labels[0], 'sha256': od['sha256']}


def released(manifest):
    """The released files keep their bytes; mvp.json and experiments.json are one file."""
    files = manifest['released']['files']
    require(len(files) == 18, 'the manifest pins another set of released files')
    data = {}
    for rel, digest in files.items():
        raw = (PROJECT / rel).read_bytes()
        require(sha(raw) == digest, f'{rel} changed')
        data[rel] = raw
    require(data['site/src/data/mvp.json'] == data['site/public/data/experiments.json'],
            'mvp.json and experiments.json differ')
    mvp = json.loads(data['site/src/data/mvp.json'])
    require([t['id'] for t in mvp['tracks']] == list(TRACKS), 'the released tracks changed order')
    csvs = {}
    for t in TRACKS:
        rows = list(csv.DictReader(io.StringIO(data[f'site/public/data/{t}-results.csv'].decode('utf-8'))))
        require(rows and tuple(rows[0].keys()) == RESULTS_COLUMNS, f'{t}-results.csv has other columns')
        csvs[t] = rows
    shas = {Path(rel).name: digest for rel, digest in files.items() if rel.startswith('site/public/data/')}
    return mvp, csvs, shas


# ---------------------------------------------------------------------------- handoff parsing
def handoff_items(text, heading):
    require(heading in text, f'the handoff has no section {heading!r}')
    sec = text.split(heading, 1)[1].split('\n## ', 1)[0]
    items = {}
    for it in re.split(r'\n(?=\d+\. )', '\n' + sec):
        m = re.match(r'(\d+)\. ', it.strip())
        if m:
            items[int(m.group(1))] = {'raw': it, 'quotes': re.findall(r'"([^"]+)"', it)}
    return items


# ---------------------------------------------------------------------------- gates
def gate_e1(d, pins):
    ag, au, rv, fr = d['aggregate'], d['audit'], d['interpretation_review'], d['freeze']
    require(ag['status'] == 'complete', 'E1: the aggregate is not complete')
    require(ag['binding'] == {'mode': 'production', 'protocol_sha256': pins['protocol']['sha256'],
                              'freeze_sha256': pins['freeze']['sha256']}, 'E1: the aggregate binds another protocol')
    require(fr['protocol_sha256'] == pins['protocol']['sha256'], 'E1: the freeze binds another protocol')
    require(au['pass'] is True and au['verdict'] == 'PASS' and au['failed_checks'] == []
            and all(c['result'] == 'PASS' for c in au['checks']), 'E1: the audit did not pass')
    require(au['binding']['protocol_sha256'] == pins['protocol']['sha256']
            and au['audited_files_sha256']['aggregate.json'] == pins['aggregate']['sha256'],
            'E1: the audit covers another aggregate')
    require(rv['pass'] is True, 'E1: the interpretation review did not pass')
    for name, key in (('protocol.json', 'protocol'), ('freeze.json', 'freeze'), ('aggregate.json', 'aggregate'),
                      ('audit.json', 'audit'), ('seal.json', 'seal')):
        require(rv['inputs_sha256'][name] == pins[key]['sha256'], f'E1: the review read another {name}')


def gate_e5(d, pins):
    ag, au, rv, fr = d['aggregate'], d['audit'], d['interpretation_review'], d['freeze']
    require(ag['run_facts']['status'].startswith('complete'), 'E5: the run is not complete')
    require(ag['protocol_sha256'] == fr['protocol_sha256'] == au['protocol_sha256'] == pins['protocol']['sha256'],
            'E5: the records bind another protocol')
    require(ag['sources'] == {'aggregate-core.json': pins['aggregate_core']['sha256'],
                              'aggregate-idle.json': pins['aggregate_idle']['sha256']}, 'E5: other aggregate parts')
    require(d['aggregate_core']['cells'] == ag['core']['cells']
            and d['aggregate_core']['contrasts'] == ag['core']['contrasts']
            and d['aggregate_idle']['idle'] == ag['idle']['idle'], 'E5: the aggregate and its parts differ')
    require(au['pass'] is True and au['summary'] == '51 of 51 checks pass, 0 fail' and len(au['checks']) == 51
            and all(c['result'] == 'PASS' for c in au['checks']), 'E5: the audit did not pass')
    require(rv['pass'] is True and rv['holds'][0] == 'None on the results.', 'E5: the review did not pass')
    seen = set(rv['reviewed_sha256'].values())
    for key in ('protocol', 'freeze', 'aggregate', 'audit', 'seal', 'aggregate_core', 'aggregate_idle'):
        require(pins[key]['sha256'] in seen, f'E5: the review read another {key}')


def gate_e2(d, pins):
    ag, au, rv, fr = d['aggregate'], d['audit'], d['interpretation_review'], d['freeze']
    require(ag['final'] is True and ag['fragment_final'] and all(ag['fragment_final'].values()) and ag['stopped'] == {},
            'E2: the aggregate is not final')
    require(ag['protocol_sha256'] == fr['protocol_sha256'] == pins['protocol']['sha256'],
            'E2: the records bind another protocol')
    require(fr['inputs_json_sha256'] == pins['inputs']['sha256'], 'E2: the freeze binds other inputs')
    require(au['pass'] is True and au['summary'] == {'checks': 128, 'pass': 128, 'fail': 0} and len(au['checks']) == 128
            and all(c['result'] == 'PASS' for c in au['checks']), 'E2: the audit did not pass 128/128')
    ar = au['audited_record']
    require(ar['aggregate_sha256'] == pins['aggregate']['sha256'] and ar['protocol_sha256'] == pins['protocol']['sha256']
            and ar['freeze_sha256'] == pins['freeze']['sha256'] and ar['seal_sha256'] == pins['seal']['sha256'],
            'E2: the audit covers other records')
    require(rv['pass'] is True and rv['holds'] == [], 'E2: the interpretation review did not pass with holds []')
    for name, key in (('protocol.json', 'protocol'), ('freeze.json', 'freeze'), ('inputs.json', 'inputs'),
                      ('seal.json', 'seal'), ('aggregate.json', 'aggregate'), ('audit.json', 'audit'),
                      ('review/pre-execution-review.json', 'pre_execution_review')):
        require(rv['inputs_sha256'][name] == pins[key]['sha256'], f'E2: the review read another {name}')
    require(rv['handoff']['sha256'] == pins['results_handoff']['sha256'], 'E2: the review binds another handoff')
    require(len(ag['cells']) == 18 and all(c['status'] == 'run' for c in ag['cells']), 'E2: a cell did not run')
    require(len(ag['contrasts']) == 25 and all(c['status'] == 'computed' for c in ag['contrasts']),
            'E2: a contrast was not computed')
    require(ag['bootstrap']['family_size'] == 18 and ag['bootstrap']['draws'] == 10000 and ag['bootstrap']['paired'],
            'E2: another contrast design')


# ---------------------------------------------------------------------------- printing (M1)
class Printer:
    """Every printed leaf goes through site_rounding.store; ties are recorded with where they sit."""

    def __init__(self):
        self.ties = []
        self.count = 0

    def __call__(self, raw, fmt, field, source):
        require(number(raw) and not isinstance(raw, bool), f'{field}: not a figure')
        try:
            stored, tie = store(float(raw), fmt)
        except TieError as e:
            raise ValueError(f'{field}: {e}') from None
        self.count += 1
        if tie:
            rec = {'field': field, 'source': source, 'value': tie['value'], 'fmt': tie['fmt'], 'prints': tie['prints']}
            if 'unsnapped' in tie:
                rec['unsnapped'] = tie['unsnapped']
            self.ties.append(rec)
        return stored

    def interval(self, pair, fmt, field, source):
        return [self(pair[0], fmt, f'{field}[0]', source), self(pair[1], fmt, f'{field}[1]', source)]


def reading_of(bounds):
    lo, hi = bounds
    return 'higher' if lo > 0 else 'lower' if hi < 0 else 'unresolved'


def interval_entry(p, level, adjustment, label, bounds, governs, field, source):
    b = p.interval(bounds, FORMATS['bounds'], f'{field}.intervals[{level}].bounds', source)
    return {'level': level, 'adjustment': adjustment, 'label': label, 'bounds': b, 'reading': reading_of(bounds),
            'governs': governs}


# ---------------------------------------------------------------------------- released matrix
def released_rows(mvp):
    return {t['id']: {r['id']: r for r in t['rows']} for t in mvp['tracks']}


def released_csv_row(csvs, track, name):
    rows = [r for r in csvs[track] if r['model'] == name]
    require(len(rows) == 1, f'{track}-results.csv: no single row for {name}')
    return rows[0]


def track_of(mvp, track):
    return next(t for t in mvp['tracks'] if t['id'] == track)


def channels_of(mvp, track):
    vals = {r['channels'] for r in track_of(mvp, track)['rows']}
    require(len(vals) == 1, f'{track}: the released rows carry several channel counts')
    return vals.pop()


def released_rights(mvp):
    vals = {r['modelRights'] for t in mvp['tracks'] for r in t['rows']
            if r['id'] in ('eegnet', 'csp-lda', 'shallowfbcspnet', 'deep4net')}
    require(len(vals) == 1, 'the released small-network and CSP rows carry several rights strings')
    return vals.pop()


def idle_note(mvp):
    vals = {r['note'] for r in track_of(mvp, 'idle')['rows']}
    require(len(vals) == 1 and next(iter(vals)).endswith(
        'Four-person case study; cohort aggregates only, no subgroup or population claim.'),
        'the released idle rows carry another note')
    return vals.pop()


def idle_counts(row):
    """(idle false activations, command detections) of a released idle row, from its detail strings."""
    x = re.fullmatch(r'(\d+) / 60 idle trials', row['xDetail'])
    y = re.fullmatch(r'(\d+) / 60 command trials', row['yDetail'])
    require(x and y, f'idle {row["id"]}: unreadable trial counts')
    fa, cd = int(x.group(1)), int(y.group(1))
    close(fa / 60 * 100, row['x'], f'idle {row["id"]} false activations')
    close(cd / 60 * 100, row['y'], f'idle {row["id"]} detections')
    return fa, cd


# ---------------------------------------------------------------------------- experiment texts
def e1_texts(d, host):
    items = handoff_items(d['results_handoff'], '## Caveats to print beside the numbers')
    require(sorted(items) == list(range(1, 8)), 'E1: the handoff lists other caveats')
    q = {n: items[n]['quotes'] for n in items}
    backend_src = q[7][0]
    require(host.search(backend_src) and backend_src.endswith(', training-free'),
            'E1: the handoff backend label is not the machine label this table maps')
    require(d['interpretation_review']['caveats_beside_the_numbers']['backend'].find(backend_src) >= 0,
            'E1: the review and the handoff give other backend labels')
    c1 = q[1][0]
    require(c1.startswith('Filter-bank CCA, recipe FBCCA-M3-N7-H5:') and c1.endswith('No training; folds unused.'),
            'E1: caveat 1 changed')
    ag = d['aggregate']['contrasts']
    require(ag['family_size'] == 4 and all(v['bonferroni_level'] == 0.9875 for v in ag['values'].values()),
            'E1: another contrast family')
    require(figures(q[4][0]) == sorted(['98.75', '95', '95']), 'E1: caveat 4 carries other figures')
    require('40 stimulus frequencies' in q[5][0], 'E1: caveat 5 changed')
    return {'c1': c1, 'c2': q[2][0], 'c3': q[3][0], 'c4': q[4][0], 'c5': q[5][0], 'c6': q[6][0],
            'protocol_line': ' '.join(sentences(c1)[1:3])}


def e5_texts(d, manifest):
    rv = d['interpretation_review']
    cav = {c['id']: c for c in rv['caveats_beside_the_numbers']}
    emap = manifest['e5_review_map']
    require([c['id'] for c in emap['caveats']] == [f'C{i}' for i in range(1, 11)], 'E5: the caveat map is incomplete')
    for c in emap['caveats']:
        require(c['review_text_sha256'] == sha(cav[c['id']]['text'].encode('utf-8')),
                f'E5: review caveat {c["id"]} changed since the map was written')
    c10 = next(c for c in emap['caveats'] if c['id'] == 'C10')
    require(c10['printed'] == D58_C10 and c10['reason'] == 'D58', 'E5: C10 is not worded under D58')
    gate = emap['d46_gate']
    require(gate['replaced_by'] == 'D57' and gate['ids'] == [f'S{i}' for i in range(1, 9)]
            and 'supersedes' in gate['statement'], 'E5: the map does not record D57 over the d46_gate')
    require(set(rv['d46_gate']) >= {'S-vs-eegnet (S1-S8)', 'idle EEGNet count difference'}, 'E5: the review gated others')
    shown = {g['group']: g['ids'] for g in rv['min_c_rule_applied']['groups'] if g['decision'].startswith('shown')}
    require(emap['shown_groups'] == shown, 'E5: the map shows other groups than the review')
    require(sorted(cav, key=lambda s: int(s[1:])) == [f'C{i}' for i in range(1, 11)], 'E5: other caveats')
    hand = d['results_handoff']
    sec = hand.split('## 7. Caveats to print beside the numbers', 1)[1].split('\n## ', 1)[0]
    for cid, c in cav.items():
        require(f'| {cid} | ' in sec and c['text'] in sec, f'E5: caveat {cid} differs between the review and the handoff')
    c1 = sentences(cav['C1']['text'])
    require(len(c1) == 3 and c1[2].startswith("The site's existing row note"), 'E5: caveat C1 changed')
    require(cav['C10']['text'].startswith('Left empty: counts of people print only for cohorts of 10 or more.'),
            'E5: caveat C10 changed')
    require(cav['C3']['text'].startswith('State the Spectral ridge value beside the contrast'), 'E5: caveat C3 changed')
    return {'C1': ' '.join(c1[:2]), **{k: cav[k]['text'] for k in ('C2', 'C4', 'C5', 'C6', 'C7', 'C8', 'C9')},
            'C10': D58_C10, 'protocol_line': c1[1], 'selection': c1[0]}


def e1_map(manifest):
    m = manifest['e1_caveat_map']
    require(sorted(m['exported']) == ['c1', 'c2', 'c4', 'c5', 'c6'] and sorted(m['not_exported']) == ['c3', 'c7']
            and m['tables'] == {'vs-cca': ['C1', 'C3'], 'vs-eegnet': ['C2', 'C4']}, 'E1: the caveat map changed')


def e2_texts(d, manifest):
    """Check the manifest's e2_review_map against the review and the pinned handoff, and return the page texts."""
    rv, ag, proto = d['interpretation_review'], d['aggregate'], d['protocol']
    emap = manifest['e2_review_map']
    rc = rv['caveats_to_print_once_each']
    require(len(rc) == 10, 'E2: the review lists another number of caveats')
    cav = emap['caveats']
    require([c['index'] for c in cav] == list(range(1, 11)), 'E2: the caveat map does not cover the ten review caveats')
    for c in cav:
        require(c['review_text_sha256'] == sha(rc[c['index'] - 1].encode('utf-8')),
                f'E2: review caveat {c["index"]} changed since the map was written')
    items = handoff_items(d['results_handoff'], '## Caveats to print beside the numbers (once each)')
    require(sorted(items) == list(range(1, 11)), 'E2: the handoff lists other caveats')
    by = {c['index']: c for c in cav}
    # Page texts: free of instructions and owner-decision ids, and equal to the handoff's quote.
    for c in cav:
        t = c.get('text') or ''
        require(not D_ID.search(t) and not INSTRUCTION.search(t), f'E2: caveat {c["index"]} holds an instruction')
    texts = {}
    for c in cav:
        if c['maps_to'] in ('page_text', 'row_note') and c.get('text') is not None:
            require(c.get('handoff_item') in items, f'E2: caveat {c["index"]} names no handoff item')
            q = items[c['handoff_item']]['quotes']
            require(len(q) == 1 and c['text'] == q[0], f'E2: caveat {c["index"]} is not the handoff\'s quote')
            texts[c['index']] = c['text']
    require(set(texts) == {1, 2, 5, 9}, 'E2: the map prints other caveats')
    require([by[i]['maps_to'] for i in range(1, 11)] == ['page_text', 'page_text', 'covered', 'covered', 'page_text',
                                                         'row_note', 'row_note', 'row_note', 'row_note', 'none'],
            'E2: the caveat map routes a caveat elsewhere')
    require(by[3]['covered_by'] == 'D57 label' and by[3]['pages'] == [], 'E2: caveat 3 is not covered by the D57 label')
    require(by[4]['covered_by'] == 'E5 C4' and by[4]['pages'] == [], 'E2: caveat 4 is not covered by E5 C4')
    require(by[10]['pages'] == [], 'E2: caveat 10 prints')
    # Pages: c1 and c2 on the seven protocols with E2 cells; c5 on the three CUDA protocols.
    e2_pages = [f'/protocols/{t}/' for t in E2_PROTOCOLS]
    cuda = sorted({c['track'] for c in ag['cells'] if c['device'] == 'cuda'})
    require(by[1]['pages'] == e2_pages and by[2]['pages'] == e2_pages, 'E2: caveats 1 and 2 print elsewhere')
    require(sorted(by[5]['pages']) == sorted(f'/protocols/{t}/' for t in cuda)
            and cuda == ['p300-target', 'semantic-target', 'sleep-scalp'], 'E2: caveat 5 prints elsewhere')
    require(by[1]['where'] == 'record' and by[2]['where'] == 'paired-differences'
            and by[5]['where'] == 'paired-differences', 'E2: a caveat prints in another place')
    # Typed figures equal to their leaves.
    cells = {(c['track'], c['method']): c for c in ag['cells']}
    epochs = sorted({int(re.search(r'(\d+) epochs', c['mode']).group(1)) for c in ag['cells'] if 'epochs' in c['mode']})
    require(epochs == [10, 20] and all('10 epochs' in c['mode'] for c in ag['cells']
                                       if c['track'] == 'sleep-scalp' and 'epochs' in c['mode']),
            'E2: the recipe ran other epoch budgets')
    require(figures(texts[1]) == ['10', '20'], 'E2: caveat 1 types other figures')
    require(figures(texts[2]) == sorted(['95', '18', '95', '20']) and ag['bootstrap']['family_size'] == 18,
            'E2: caveat 2 types other figures')
    bridge = [b for b in ag['bridges_audit_record'] if b['track'] == 'semantic-target' and b['method'] == 'EEGNet']
    require(len(bridge) == 1 and bridge[0]['status'] == 'passed', 'E2: no single semantic-target EEGNet bridge')
    drift = site_rounding.rule(bridge[0]['delta_pp'], 'ppr1')
    require(figures(texts[5]) == [digits_of(drift)], 'E2: caveat 5\'s drift is not the recorded bridge delta')
    d4 = cells[('p300-target', 'deep4net')]
    lo = d4['interval_95_pct'][0]
    chance = d4['chance_pct']
    want9 = sorted([digits_of(site_rounding.rule(lo, 'pct2raw')), digits_of(site_rounding.rule(lo, 'pct1raw')),
                    digits_of(site_rounding.rule(Fraction(lo) - Fraction(chance), 'ppr2')),
                    digits_of(site_rounding.rule(chance, 'int0'))])
    require(figures(texts[9]) == want9, f'E2: caveat 9 types {figures(texts[9])}, its leaves give {want9}')
    # Row notes: every named cell present, its note the handoff's wording.
    q = {n: items[n]['quotes'] for n in items}
    sig = proto['methods']['network_signatures']['values']
    for t in by[6]['cells']:
        tr, m = t.split('/')
        note = cells[(tr, m)].get('note') or ''
        n = sig[f'{tr}/{m}']['parameters']
        require(note == q[6][0].replace('235,752 / 242,627', f'{n:,}'), f'E2: the {t} note is not the handoff\'s')
    for t in by[7]['cells']:
        tr, m = t.split('/')
        want = q[7][0] + (' ' + q[7][1] if tr in by[7]['erp_clause_on'] else '')
        require(cells[(tr, m)].get('note') == want, f'E2: the {t} note is not the handoff\'s')
    (t8,) = by[8]['cells']
    c8 = cells[tuple(t8.split('/'))]
    require(c8['label'] == by[8]['label'] == q[8][0] and q[8][1].rstrip('.') in c8['note'],
            'E2: the one-vs-rest label or note is not the handoff\'s')
    require(by[9]['cells'] == ['p300-target/deep4net'], 'E2: caveat 9 sits at another cell')
    noted = {tuple(t.split('/')) for i in (6, 7, 8, 9) for t in by[i]['cells']}
    require(noted <= set(cells), 'E2: a row-note cell is not in the aggregate')
    require({k for k, c in cells.items() if c.get('note')} <= noted, 'E2: an aggregate note is not mapped')
    # The narrower CSP+LDA reason on BETA (the handoff's display wording).
    m = re.search(r'Suggested display wording, which keeps the reason narrow: "([^"]+)"', d['results_handoff'])
    require(m is not None, 'E2: the handoff has no display wording for CSP+LDA on BETA')
    # The shown and secondary sets.
    prim = [c['id'] for c in ag['contrasts'] if c['role'] == 'primary']
    sec = [c['id'] for c in ag['contrasts'] if c['role'] == 'secondary']
    require(sorted(emap['shown']['ids']) == sorted(prim) and len(prim) == 18, 'E2: the shown set is not the 18 primaries')
    require(sorted(emap['secondary']['ids']) == sorted(sec) and len(sec) == 7
            and emap['secondary']['descriptive'] is True and emap['secondary']['pages'] == [],
            'E2: the secondary set is not the 7 descriptive contrasts')
    return {'c1': texts[1], 'c2': texts[2], 'c5': texts[5], 'c9': texts[9], 'csp40': m.group(1),
            'c1_sentence': sentences(texts[1])[0]}


# ---------------------------------------------------------------------------- rows
def row(p, *, method, name, label, experiment, recipe, role, family, mode, channels, people, track, ba, iv, f1,
        parameters, backend, note, rights, chance, idle=None):
    field = f'tracks[{track}].rows[{method}{"/" + label if method == "csp-lda" and "one-vs-rest" in label else ""}]'
    out = {'method': method, 'name': name, 'label': label, 'experiment': experiment, 'recipe': recipe, 'role': role,
           'family': family, 'mode': mode, 'channels': channels, 'subjects': people}
    if idle is None:
        out['balanced_accuracy_pct'] = p(ba, FORMATS['balanced_accuracy_pct'], f'{field}.balanced_accuracy_pct', experiment)
        out['interval_95_pct'] = p.interval(iv, FORMATS['interval_95_pct'], f'{field}.interval_95_pct', experiment)
        out['interval_method'] = INTERVAL_METHOD
        out['macro_f1'] = p(f1, FORMATS['macro_f1'], f'{field}.macro_f1', experiment)
        out['at_or_below_chance'] = ba <= chance
        out['interval_includes_chance'] = iv[0] <= chance <= iv[1]
    else:
        out.update({'balanced_accuracy_pct': None, 'interval_95_pct': None, 'interval_method': None, 'macro_f1': None,
                    'at_or_below_chance': None, 'interval_includes_chance': None})
    out.update({'parameters': parameters, 'backend': backend, 'seconds': None, 'abstain': None, 'note': note,
                'model_rights': rights, 'csv': csv_name(track)})
    if idle is not None:
        out['idle'] = idle
    return out


def rows_e1(p, d, mvp, texts):
    ag = d['aggregate']
    require(ag['people'] == 70 and ag['chance_pct'] == 2.5, 'E1: another cohort')
    rel = released_rows(mvp)
    out = {}
    for t in ('beta-8ch', 'beta-4ch'):
        pr = ag['protocols'][t]
        for key, mid in (('cca_published', 'cca'), ('eegnet_published', 'eegnet')):
            r = rel[t][mid]
            require(pr[key]['mean_balanced_accuracy_pct'] == r['y'] and pr[key]['mean_macro_f1'] == r['x']
                    and pr[key]['matrix_interval95_pct'] == r['interval'], f'E1: {t} {mid} is not the released cell')
        f = pr['fbcca']
        require(track_of(mvp, t)['subjects'] == ag['people'] and track_of(mvp, t)['chanceLevel'] == ag['chance_pct'],
                f'E1: {t} is another cohort')
        out[t] = [row(p, method='fbcca', name=ADDED_NAMES['fbcca'], label='Filter-bank CCA (FBCCA-M3-N7-H5)',
                      experiment='e1', recipe='FBCCA-M3-N7-H5', role=None, family='classical',
                      mode='Known-frequency reference · no fitting', channels=channels_of(mvp, t), people=ag['people'],
                      track=t, ba=f['mean_balanced_accuracy_pct'], iv=f['matrix_interval95_pct'],
                      f1=f['mean_macro_f1'], parameters=None, backend=BACKEND_LABEL[('e1', 'cpu')],
                      note='FBCCA-M3-N7-H5 · seven Chebyshev sub-bands, five harmonics · training-free',
                      rights=('Training-free; no weights. This project\'s own SciPy code; sub-band design after '
                              'TRCA-SSVEP filterbank.m (MIT).'),
                      chance=ag['chance_pct'])]
    b3 = [c for c in ag['checks'] if c['id'] == 'B3']
    require(len(b3) == 1 and b3[0]['pass'] and b3[0]['recomputed_pct'] == ag['protocols']['beta-8ch']['fbcca'][
        'mean_balanced_accuracy_pct'] == 79.08928571428571, 'E1: the 8-electrode FBCCA mean is not the one shared value')
    return out


def rows_e5(p, d, mvp):
    ag = d['aggregate']
    rel = released_rows(mvp)
    for c in ag['core']['published_comparators_recomputed']:
        require(c['matches_published'] is True, f'E5: {c["protocol"]} {c["model"]} does not match')
        close(c['subject_mean_balanced_accuracy_pct'], rel[c['protocol']][c['model']]['y'],
              f'E5: {c["protocol"]} {c["model"]} comparator')
    out = {}
    note = {'primary row': 'Primary row · one fixed configuration (MOABB-reference settings)',
            'secondary row': 'Secondary row · one fixed configuration (MOABB-reference settings)'}
    rights = 'Deterministic; no weights. pyRiemann 0.12 and scikit-learn, BSD-3-Clause.'
    for t in ('mi-rest', 'arithmetic-rest', 'p300-target', 'semantic-target'):
        cells = [c for c in ag['core']['cells'] if c['protocol'] == t and c['role'] in ('primary row', 'secondary row')]
        cells.sort(key=lambda c: c['role'] != 'primary row')
        require(len(cells) == 2 and all(c['arm'] == E5_PRIMARY_ARM[t] for c in cells), f'E5: {t} rows')
        tr = track_of(mvp, t)
        out[t] = []
        for c in cells:
            require(c['participants'] == tr['subjects'], f'E5: {t} cohort')
            out[t].append(row(p, method=c['method'], name=ADDED_NAMES[c['method']],
                              label=f'{ADDED_NAMES[c["method"]]} · {E5_ARM[(c["method"], c["arm"])]}', experiment='e5',
                              recipe=E5_ARM[(c['method'], c['arm'])], role=c['role'], family='classical',
                              mode='Supervised fit', channels=channels_of(mvp, t), people=c['participants'], track=t,
                              ba=c['subject_mean_balanced_accuracy_pct'], iv=c['descriptive_participant_interval_95_pct'],
                              f1=c['subject_mean_macro_f1'], parameters=None, backend=BACKEND_LABEL[('e5', 'core')],
                              note=note[c['role']], rights=rights, chance=tr['chanceLevel']))
    # Idle: n = 4 printed as a protocol fact (D58); the abstain count stays empty.
    pub_note = idle_note(mvp)
    tr = track_of(mvp, 'idle')
    out['idle'] = []
    for c in ag['idle']['idle']:
        require(c['participants'] == tr['subjects'] == 4 and c['idle_trials'] == c['mi_trials'] == 60
                and c['scripted_idle_exposure_seconds'] == 180 and c['arm'] == 'idle-native', 'E5: idle design')
        close(c['idle_false_trigger_trials'] / 60 * 100, c['idle_false_activation_pct'], 'E5: idle false activations')
        close(c['mi_detected_trials'] / 60 * 100, c['correct_command_pct'], 'E5: idle detections')
        idle = {'commands_detected': c['mi_detected_trials'], 'command_trials': c['mi_trials'],
                'idle_false_activations': c['idle_false_trigger_trials'], 'idle_trials': c['idle_trials'],
                'correct_command_pct': p(c['correct_command_pct'], FORMATS['idle_pct'],
                                         f'tracks[idle].rows[{c["method"]}].idle.correct_command_pct', 'e5'),
                'idle_false_activation_pct': p(c['idle_false_activation_pct'], FORMATS['idle_pct'],
                                               f'tracks[idle].rows[{c["method"]}].idle.idle_false_activation_pct', 'e5'),
                'scripted_idle_exposure_s': c['scripted_idle_exposure_seconds']}
        out['idle'].append(row(p, method=c['method'], name=ADDED_NAMES[c['method']],
                               label=f'{ADDED_NAMES[c["method"]]} · OAS', experiment='e5',
                               recipe=E5_ARM[(c['method'], c['arm'])], role=None, family='classical',
                               mode='Supervised fit', channels=channels_of(mvp, 'idle'), people=c['participants'],
                               track='idle', ba=None, iv=None, f1=None, parameters=None,
                               backend=BACKEND_LABEL[('e5', 'idle')], note=f'Summed test trials. {pub_note}',
                               rights=rights, chance=None, idle=idle))
    return out


def rows_e2(p, d, mvp, texts):
    ag, proto = d['aggregate'], d['protocol']
    sig = proto['methods']['network_signatures']['values']
    rel = released_rows(mvp)
    rights = released_rights(mvp)
    modes = {r['mode'] for t in mvp['tracks'] for r in t['rows']}
    out = {}
    for t in E2_PROTOCOLS:
        cells = sorted((c for c in ag['cells'] if c['track'] == t), key=lambda c: E2_ORDER.index(c['method']))
        tr = track_of(mvp, t)
        net_devices = {c['device'] for c in cells if c['method'] in ('shallowfbcspnet', 'deep4net')}
        require(len(net_devices) == 1 and net_devices <= {'mps', 'cuda'}, f'E2: {t} networks ran on several devices')
        net_device = net_devices.pop()
        out[t] = []
        for c in cells:
            mid = E2_METHOD_MAP[c['method']]
            name = {'shallowfbcspnet': 'ShallowFBCSPNet', 'deep4net': 'Deep4Net', 'csp-lda': 'CSP+LDA'}[mid]
            require(name not in {r['name'] for r in tr['rows']}, f'E2: {t} {name} is a released cell')
            require(c['participants'] == tr['subjects'] and c['chance_pct'] == tr['chanceLevel'], f'E2: {t} cohort')
            require(c['interval_kind'].startswith('descriptive participant bootstrap, 10,000 draws'),
                    f'E2: {t} {name} interval')
            require(c['mode'] in modes, f'E2: {t} {name} mode is outside the released vocabulary')
            require('seconds' not in c and 'scoring_seconds' not in c, f'E2: {t} {name} carries a time (D61)')
            if c['device'] == 'cpu':
                backend = BACKEND_LABEL[('e2', 'cpu', net_device)]
            else:
                require(c['device'] == net_device, f'E2: {t} {name} device')
                backend = BACKEND_LABEL[('e2', c['device'])]
            if mid in ('shallowfbcspnet', 'deep4net'):
                recipe, family, params = 'matrix recipe · AdamW', 'small', sig[f'{t}/{mid}']['parameters']
            else:
                recipe = 'one-vs-rest CSP · shrinkage LDA' if c['method'] == 'csp-lda-ovr' else 'broadband CSP · shrinkage LDA'
                family, params = 'classical', None
            note = c.get('note')
            if (t, c['method']) == ('p300-target', 'deep4net'):
                note = f'{note} {texts["c9"]}'
            out[t].append(row(p, method=mid, name=name, label=c['label'], experiment='e2', recipe=recipe, role=None,
                              family=family, mode=c['mode'], channels=channels_of(mvp, t), people=c['participants'],
                              track=t, ba=c['mean_balanced_accuracy_pct'], iv=c['interval_95_pct'],
                              f1=c['mean_macro_f1'], parameters=params, backend=backend, note=note, rights=rights,
                              chance=tr['chanceLevel']))
        require(rel[t]['eegnet'], f'E2: {t} has no published EEGNet cell')
    return out


# ---------------------------------------------------------------------------- contrasts
def released_side(mvp, track, mid):
    r = released_rows(mvp)[track][mid]
    return {'method': mid, 'name': r['name'], 'file': 'experiments.json'}


def contrasts_e1(p, d, mvp, label):
    ag = d['aggregate']
    vals = ag['contrasts']['values']
    require(ag['contrasts']['bootstrap']['draws'] == 10000 and ag['contrasts']['bootstrap']['people'] == 70,
            'E1: another contrast bootstrap')
    out = []
    for cid, t, right in (('C1', 'beta-8ch', 'cca'), ('C2', 'beta-8ch', 'eegnet'), ('C3', 'beta-4ch', 'cca'),
                          ('C4', 'beta-4ch', 'eegnet')):
        name = released_rows(mvp)[t][right]['name']
        key = f'{t}: FBCCA - {"CCA" if right == "cca" else "EEGNet"}'
        v = vals[key]
        require(v['reading_bonferroni'] == 'above zero' and reading_of(v['interval_bonferroni']) == 'higher',
                f'E1: {cid} reading')
        close(v['mean'], ag['protocols'][t]['fbcca']['mean_balanced_accuracy_pct'] - released_rows(mvp)[t][right]['y'],
              f'E1: {cid} mean')
        field = f'contrasts[E1/{cid}]'
        c = {'id': f'E1/{cid}', 'experiment': 'e1', 'protocol': t, 'role': 'primary', 'group': 'primary',
             'table': 'vs-cca' if right == 'cca' else 'vs-eegnet',
             'left': {'method': 'fbcca', 'name': 'FBCCA', 'label': 'FBCCA-M3-N7-H5', 'file': PAYLOAD},
             'right': {'method': right, 'name': name, 'file': 'experiments.json'},
             'participants': ag['contrasts']['bootstrap']['people'],
             'mean_pp': p(v['mean'], FORMATS['mean_pp'], f'{field}.mean_pp', 'e1'),
             'interval_method': CONTRAST_METHOD,
             'intervals': [interval_entry(p, 0.9875, 'Bonferroni over 4', '98.75% interval, Bonferroni-adjusted for four contrasts',
                                          v['interval_bonferroni'], True, field, 'e1'),
                           interval_entry(p, 0.95, 'none', '95% interval, unadjusted', v['interval95'], False, field, 'e1')],
             'reading': reading_of(v['interval_bonferroni']), 'reading_level': 0.9875}
        if right == 'eegnet':
            c['comparator_label'] = label
        else:
            c['comparator_deterministic'] = True
        c.update({'pages': [f'/protocols/{t}/'], 'pair_with': []})
        out.append(c)
    return out


def contrasts_e5(p, d, mvp, label):
    ag = d['aggregate']
    rv = d['interpretation_review']
    groups = {g['group']: g for g in rv['min_c_rule_applied']['groups']}
    require(set(groups) == set(E5_GROUP), 'E5: the review decides other groups')
    shown = {i for g in groups.values() if g['decision'].startswith('shown') for i in g['ids']}
    held = groups['S-vs-eegnet']
    require(held['decision'].startswith('not shown') and held['ids'] == [f'S{i}' for i in range(1, 9)],
            'E5: the review held other contrasts')
    cells = {(c['protocol'], c['method'], c['arm']): c for c in ag['core']['cells']}
    rel = released_rows(mvp)
    out = []
    for c in ag['core']['contrasts']:
        cid, t, g = c['id'], c['protocol'], E5_GROUP[c['group']]
        require(cid in shown or c['group'] == 'S-vs-eegnet', f'E5: {cid} is in no decided group')
        a = c['a']
        left = {'method': a['method'], 'name': ADDED_NAMES[a['method']], 'arm': a['arm'],
                'label': f'{ADDED_NAMES[a["method"]]} · {E5_ARM[(a["method"], a["arm"])]}', 'file': PAYLOAD}
        b = c['b']
        if b['kind'] == 'published':
            right = released_side(mvp, t, b['model'])
            bval = rel[t][b['model']]['y']
        else:
            right = {'method': b['method'], 'name': ADDED_NAMES[b['method']], 'arm': b['arm'],
                     'label': f'{ADDED_NAMES[b["method"]]} · {E5_ARM[(b["method"], b["arm"])]}', 'file': PAYLOAD}
            bval = cells[(t, b['method'], b['arm'])]['subject_mean_balanced_accuracy_pct']
        close(c['mean_difference_pp'], cells[(t, a['method'], a['arm'])]['subject_mean_balanced_accuracy_pct'] - bval,
              f'E5: {cid} mean')
        field = f'contrasts[E5/{cid}]'
        primary = c['role'] == 'primary'
        ivs = []
        if primary:
            ivs.append(interval_entry(p, 0.9875, 'Bonferroni over 4', '98.75% interval, Bonferroni-adjusted for four contrasts',
                                      c['interval_0.98750'], True, field, 'e5'))
            ivs.append(interval_entry(p, 0.95, 'none', '95% interval, unadjusted', c['interval_0.95000'], False, field, 'e5'))
        else:
            require('interval_0.98750' not in c, f'E5: {cid} carries a familywise interval')
            ivs.append(interval_entry(p, 0.95, 'none', 'nominal 95% interval', c['interval_0.95000'], True, field, 'e5'))
        governs = c['interval_0.98750'] if primary else c['interval_0.95000']
        reading = reading_of(governs)
        recorded = {'within two points (unresolved sign)': 'unresolved'}.get(c['wording'], c['wording'])
        require(reading == recorded and c['reported_interval_level'] == (0.9875 if primary else 0.95),
                f'E5: {cid} reads {c["wording"]!r}, its interval gives {reading!r}')
        method_page = METHOD_PAGE[a['method']]
        if primary:
            pages = [f'/protocols/{t}/', method_page]
        elif cid in PAIRED.values():
            pages = [f'/protocols/{t}/', method_page]
        else:
            pages = [method_page]
        out_c = {'id': f'E5/{cid}', 'experiment': 'e5', 'protocol': t, 'role': c['role'], 'group': g,
                 'table': 'primary' if (primary or cid in PAIRED.values()) else g, 'anchor': f'#{g}',
                 'left': left, 'right': right, 'participants': c['participants'],
                 'mean_pp': p(c['mean_difference_pp'], FORMATS['mean_pp'], f'{field}.mean_pp', 'e5'),
                 'interval_method': CONTRAST_METHOD, 'intervals': ivs, 'reading': reading,
                 'reading_level': 0.9875 if primary else 0.95}
        if c['wording'].startswith('within two points'):
            out_c['within_two_points'] = True
        if b['kind'] == 'published' and b['model'] == 'eegnet':
            require(c['group'] == 'S-vs-eegnet' and c['role'] == 'secondary', f'E5: {cid} against EEGNet')
            out_c['comparator_label'] = label
        if cid in PAIRED or cid in PAIRED.values():
            out_c['print_right_value'] = True
        out_c['pages'] = pages
        out_c['pair_with'] = ([f'E5/{PAIRED[cid]}'] if cid in PAIRED else
                              [f'E5/{k}' for k, v in PAIRED.items() if v == cid])
        out.append(out_c)
    require(len(out) == 48, 'E5: other contrasts')
    eeg = [c for c in out if c['group'] == 'vs-eegnet']
    require([c['id'] for c in eeg] == [f'E5/S{i}' for i in range(1, 9)]
            and all(c['pages'] == ['/methods/riemannian/'] for c in eeg[:4])
            and all(c['pages'] == ['/methods/xdawn/'] for c in eeg[4:]), 'E5: S1-S8 pages')
    return out


def contrasts_e2(p, d, mvp, label, manifest):
    ag = d['aggregate']
    rel = released_rows(mvp)
    cells = {(c['track'], c['method']): c for c in ag['cells']}
    shown = set(manifest['e2_review_map']['shown']['ids'])
    out = []
    for c in ag['contrasts']:
        t = c['track']
        lm, rm = re.fullmatch(r'[PS]/[\w-]+/([\w-]+?)-minus-([\w-]+)', c['id']).groups()
        primary = c['role'] == 'primary'
        require(primary == (c['id'] in shown), f'E2: {c["id"]} role and map differ')
        left_cell = cells[(t, lm)]
        require(left_cell['label'] == c['left'], f'E2: {c["id"]} left side')
        lmid = E2_METHOD_MAP[lm]
        left = {'method': lmid, 'name': {'shallowfbcspnet': 'ShallowFBCSPNet', 'deep4net': 'Deep4Net',
                                         'csp-lda': 'CSP+LDA'}[lmid], 'label': c['left'], 'file': PAYLOAD}
        if rm == 'eegnet':
            require(c['right'] == 'EEGNet' and primary, f'E2: {c["id"]} right side')
            right = released_side(mvp, t, 'eegnet')
            bval = rel[t]['eegnet']['y']
        else:
            require(rm == 'deep4net' and not primary, f'E2: {c["id"]} right side')
            right = {'method': 'deep4net', 'name': 'Deep4Net', 'label': 'Deep4Net', 'file': PAYLOAD}
            bval = cells[(t, 'deep4net')]['mean_balanced_accuracy_pct']
        close(c['delta_pp'], left_cell['mean_balanced_accuracy_pct'] - bval, f'E2: {c["id"]} mean')
        require(reading_of(c['ci95_pp']) == c['reading'], f'E2: {c["id"]} 95% reading')
        field = f'contrasts[E2/{c["id"]}]'
        ivs = [interval_entry(p, 0.95, 'none', '95% interval, unadjusted' if primary else '95% interval',
                              c['ci95_pp'], True, field, 'e2')]
        if primary:
            require(reading_of(c['ci_bonferroni_pp']) == c['reading_bonferroni'], f'E2: {c["id"]} Bonferroni reading')
            ivs.append(interval_entry(p, 1 - 0.05 / 18, 'Bonferroni over 18', 'Bonferroni interval over 18 contrasts',
                                      c['ci_bonferroni_pp'], False, field, 'e2'))
        require(c['within_two_points_descriptive'] is False, f'E2: {c["id"]} carries a within-two-points flag')
        out_c = {'id': f'E2/{c["id"]}', 'experiment': 'e2', 'protocol': t, 'role': c['role'],
                 'group': 'primary' if primary else 'secondary', 'table': 'vs-eegnet' if primary else None,
                 'left': left, 'right': right, 'participants': c['participants'],
                 'mean_pp': p(c['delta_pp'], FORMATS['mean_pp'], f'{field}.mean_pp', 'e2'),
                 'interval_method': CONTRAST_METHOD, 'intervals': ivs, 'reading': c['reading'], 'reading_level': 0.95}
        if primary:
            out_c['comparator_label'] = label
        else:
            out_c['descriptive'] = True
        out_c['pages'] = [f'/protocols/{t}/'] if primary else []
        out_c['pair_with'] = []
        out.append(out_c)
    require(sum(c['role'] == 'primary' for c in out) == 18 and len(out) == 25, 'E2: other contrasts')
    return out


def sensitivity_e5(p, d):
    out = []
    for c in d['aggregate']['core']['cells']:
        if c['role'] != 'sensitivity':
            continue
        name = ADDED_NAMES[c['method']]
        field = f'sensitivity[{c["protocol"]}/{c["method"]}/{c["arm"]}]'
        out.append({'experiment': 'e5', 'protocol': c['protocol'], 'method': c['method'], 'name': name,
                    'arm': c['arm'], 'label': f'{name} · {E5_ARM[(c["method"], c["arm"])]}', 'role': 'sensitivity',
                    'subjects': c['participants'],
                    'balanced_accuracy_pct': p(c['subject_mean_balanced_accuracy_pct'], FORMATS['balanced_accuracy_pct'],
                                               f'{field}.balanced_accuracy_pct', 'e5'),
                    'interval_95_pct': p.interval(c['descriptive_participant_interval_95_pct'],
                                                  FORMATS['interval_95_pct'], f'{field}.interval_95_pct', 'e5'),
                    'interval_method': INTERVAL_METHOD,
                    'macro_f1': p(c['subject_mean_macro_f1'], FORMATS['macro_f1'], f'{field}.macro_f1', 'e5'),
                    'pages': [METHOD_PAGE[c['method']]]})
    require(len(out) == 10, 'E5: other sensitivity cells')
    return out


def idle_differences(d, mvp, label):
    rel = released_rows(mvp)['idle']
    out = []
    for c in d['aggregate']['idle']['idle']:
        dv = c['descriptive_count_differences_vs_published']
        require(set(dv) == {'eegnet', 'csp-lda'}, 'E5: idle differences against other rows')
        for versus in ('eegnet', 'csp-lda'):
            v = dv[versus]
            fa, cd = idle_counts(rel[versus])
            require(v['idle_false_trigger_trials_difference'] == c['idle_false_trigger_trials'] - fa
                    and v['mi_detected_trials_difference'] == c['mi_detected_trials'] - cd,
                    f'E5: idle {c["method"]} − {versus} counts')
            if versus == 'csp-lda':
                require(v['comparator_label'] == CSP_IDLE_LABEL_QUOTE, 'E5: the CSP+LDA idle label changed')
            out.append({'experiment': 'e5', 'protocol': 'idle', 'method': c['method'], 'name': ADDED_NAMES[c['method']],
                        'versus': {'method': versus, 'name': rel[versus]['name'], 'file': 'experiments.json'},
                        'idle_false_trigger_trials_difference': v['idle_false_trigger_trials_difference'],
                        'mi_detected_trials_difference': v['mi_detected_trials_difference'],
                        'unit': 'summed test trials over the cohort', 'interval': None,
                        'comparator_label': label if versus == 'eegnet' else v['comparator_label'],
                        'pages': ['/protocols/idle/']})
    lines = d['interpretation_review']['idle_lines']
    require(CSP_IDLE_LABEL_QUOTE in lines['csp-lda difference'] and 'approved' in lines['csp-lda difference'],
            'E5: the review did not approve the CSP+LDA idle line')
    return out


# ---------------------------------------------------------------------------- matrix
def matrix(mvp, tracks, reasons):
    order, seen = [], set()
    for t in mvp['tracks']:
        for r in t['rows']:
            if r['name'] not in seen:
                seen.add(r['name'])
                order.append({'id': r['id'], 'name': r['name']})
    for tid in TRACKS:
        for r in tracks[tid]:
            if r['name'] not in seen:
                seen.add(r['name'])
                order.append({'id': r['method'], 'name': r['name']})
    require(len(order) == 14, f'the matrix has {len(order)} methods, not 14')
    rel = released_rows(mvp)
    cells = []
    for tid in TRACKS:
        rel_names = {r['name'] for r in rel[tid].values()}
        added = {r['name']: r for r in tracks[tid]}
        require(not (rel_names & set(added)), f'{tid}: a row of this file is a released cell')
        for m in order:
            cell = {'track': tid, 'method': m['name'], 'method_id': m['id']}
            na = APPLICABILITY.get((m['id'], tid))
            if m['name'] in rel_names:
                require(na is None, f'{tid} {m["name"]}: a released cell is marked not applicable')
                cell['status'] = 'released'
            elif m['name'] in added:
                require(na is None, f'{tid} {m["name"]}: a row of this file sits in a not-applicable cell')
                cell.update({'status': 'in_this_file', 'experiment': added[m['name']]['experiment']})
            elif na:
                cell.update({'status': 'not_applicable', 'reason': na})
            else:
                cell['status'] = 'not_run'
            cells.append(cell)
    by = lambda s: sum(c['status'] == s for c in cells)  # noqa: E731
    counts = {'cells': len(cells), 'methods': len(order), 'protocols': len(TRACKS), 'released': by('released'),
              'in_this_file': by('in_this_file'), 'filled': by('released') + by('in_this_file'),
              'not_applicable': by('not_applicable'), 'not_run': by('not_run')}
    require(counts == EXPECTED_COUNTS, f'the matrix counts are {counts}')
    require(counts['filled'] + counts['not_applicable'] + counts['not_run'] == counts['cells'] == 112,
            'the cells do not add up')
    for mid, tid in D64_NOT_RUN:
        require(next(c for c in cells if c['method_id'] == mid and c['track'] == tid)['status'] == 'not_run',
                f'D64: {mid} on {tid} is not marked not run')
    return {'methods': order, 'counts': counts,
            'reasons': {k: {'en': v} for k, v in reasons.items()},
            'cells': cells}


# ---------------------------------------------------------------------------- scans
def scan(payload, csvs, withheld, seeds, printed_texts):
    validate_public(payload)
    for trail, k in keys(payload):
        require(k not in REFUSED_KEYS and not any(f in k for f in REFUSED_KEY_FRAGMENTS), f'refused key {trail}')
    for trail, s in strings(payload):
        for rx, why in ((LOCAL_ROOTS, 'a private path'), (HOST, 'a private name or the thread rule'),
                        (STATION, 'the word for the machine'), (VENUE, 'a venue word'),
                        (VERSION_LABEL, 'a version label'), (UPDATE_MARKER, 'an update marker'),
                        (RANKING, 'a ranking word'), (FIFTY_FIVE, 'the commenter\'s figure')):
            require(not rx.search(s), f'{trail}: {why}')
        require(not re.search(r'[一-鿿]', s), f'{trail}: Han characters')
        for seed in seeds:
            require(str(seed) not in s, f'{trail}: a seed number')
    for trail, v in leaves(payload):
        if number(v):
            require(not any(abs(v - w) < WITHHELD_TOL for w in withheld), f'{trail}: a withheld value')
            require(v not in (55, 0.55), f'{trail}: the commenter\'s figure as a value')
            require(int(v) != v or int(v) not in seeds, f'{trail}: a seed number')
    for trail, s in printed_texts:
        require(not D_ID.search(s) and not INSTRUCTION.search(s), f'{trail}: an instruction or decision id prints')
    # Seconds empty (D61) and no count of people meeting a criterion (D58).
    for t in payload['tracks']:
        for r in t['rows']:
            require(r['seconds'] is None and r['abstain'] is None, f'{t["id"]} {r["name"]}: seconds or abstain filled')
    for name, text in csvs.items():
        for rx in (LOCAL_ROOTS, HOST, STATION, VENUE, UPDATE_MARKER, RANKING, FIFTY_FIVE):
            require(not rx.search(text), f'{name}: refused text')
        rows = list(csv.DictReader(io.StringIO(text)))
        for r in rows:
            require(r['scoring_seconds'] == '' and r['always_abstain_participants'] == '',
                    f'{name}: seconds or abstain filled')
            for k, v in r.items():
                try:
                    x = float(v)
                except ValueError:
                    continue
                require(not any(abs(x - w) < WITHHELD_TOL for w in withheld), f'{name} {k}: a withheld value')


# ---------------------------------------------------------------------------- CSV
def csv_cell(v):
    if v is None:
        return ''
    if isinstance(v, bool):
        return 'true' if v else 'false'
    if isinstance(v, float):
        return repr(v)
    return str(v)


E2_NETWORKS = ('shallowfbcspnet', 'deep4net')
TRAINING_WORDS = re.compile(r'AdamW|epoch|seed|training run', re.IGNORECASE)


def e2_csp_lines(added):
    """The protocol line of an E2 CSP+LDA row: the first sentence of its aggregate cell note, one per recipe.

    E2 caveat c1's first sentence describes the network training runs (AdamW, epochs, the matrix seed); the
    CSP+LDA cells are a supervised CSP fit with a shrinkage LDA and have none of these.
    """
    lines = {}
    for t in TRACKS:
        for r in added[t]:
            if r['experiment'] != 'e2' or r['method'] in E2_NETWORKS:
                continue
            require(r['method'] == 'csp-lda' and r['note'], f'E2: {t} {r["method"]} has no note to read a protocol line from')
            line = sentences(r['note'])[0]
            require(lines.setdefault(r['recipe'], line) == line, f'E2: the {r["recipe"]} rows describe their recipe twice')
    require(sorted(lines) == ['broadband CSP · shrinkage LDA', 'one-vs-rest CSP · shrinkage LDA'],
            'E2: the CSP+LDA rows carry other recipes')
    require(all('CSP' in s and not TRAINING_WORDS.search(s) for s in lines.values()),
            'E2: a CSP+LDA protocol line names a training run')
    return lines


def protocol_line_of(r, protocol_lines):
    if r['experiment'] == 'e2':
        if r['method'] in E2_NETWORKS:
            return protocol_lines[('e2', 'networks')]
        return protocol_lines[('e2', 'csp-lda', r['recipe'])]
    return protocol_lines[(r['experiment'], 'idle' if r.get('idle') else 'core')]


def csv_text(track, rows, released_csv, protocol_lines):
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator='\n')
    w.writerow(RESULTS_COLUMNS + ADDED_COLUMNS)
    src = released_csv[0]
    require(all(all(r[k] == src[k] for k in COPIED_COLUMNS) for r in released_csv),
            f'{track}-results.csv: the track columns differ between rows')
    for r in rows:
        idle = r.get('idle')
        rec = {k: src[k] for k in COPIED_COLUMNS}
        rec.update({
            'model': r['name'], 'evaluation_mode': r['mode'], 'channels': r['channels'], 'participants': r['subjects'],
            'primary_metric': released_csv[0]['primary_metric'],
            'primary_percent': idle['correct_command_pct'] if idle else r['balanced_accuracy_pct'],
            'secondary_metric': released_csv[0]['secondary_metric'],
            'secondary_value': idle['idle_false_activation_pct'] if idle else r['macro_f1'],
            'descriptive_interval_low_percent': None if idle else r['interval_95_pct'][0],
            'descriptive_interval_high_percent': None if idle else r['interval_95_pct'][1],
            'always_abstain_participants': None, 'chance_level_percent': src['chance_level_percent'] or None,
            'scoring_seconds': None, 'model_rights': r['model_rights'],
            'release_id': RELEASE_ID, 'method_id': r['method'], 'experiment': r['experiment'], 'recipe': r['recipe'],
            'role': r['role'], 'backend': r['backend'],
            'protocol_line': protocol_line_of(r, protocol_lines),
            'interval_method': r['interval_method'], 'at_or_below_chance': r['at_or_below_chance'],
            'interval_includes_chance': r['interval_includes_chance'],
            'commands_detected': idle['commands_detected'] if idle else None,
            'command_trials': idle['command_trials'] if idle else None,
            'idle_false_activations': idle['idle_false_activations'] if idle else None,
            'idle_trials': idle['idle_trials'] if idle else None})
        w.writerow([csv_cell(rec[k]) for k in RESULTS_COLUMNS + ADDED_COLUMNS])
    return buf.getvalue()


# ---------------------------------------------------------------------------- build
def build(manifest_bytes, docs, mvp, released_csvs, released_shas):
    manifest = json.loads(manifest_bytes)
    od = owner_decisions(manifest)
    label = od['d57_label']
    src = manifest['sources']
    e = docs
    gate_e1(e['e1'], src['e1']['records'])
    gate_e5(e['e5'], src['e5']['records'])
    gate_e2(e['e2'], src['e2']['records'])
    t1 = e1_texts(e['e1'], HOST)
    t5 = e5_texts(e['e5'], manifest)
    e1_map(manifest)
    t2 = e2_texts(e['e2'], manifest)
    reasons = dict(REASONS, csp40=t2['csp40'])
    p = Printer()

    added = {t: [] for t in TRACKS}
    for part in (rows_e1(p, e['e1'], mvp, t1), rows_e5(p, e['e5'], mvp), rows_e2(p, e['e2'], mvp, t2)):
        for t, rs in part.items():
            added[t].extend(rs)
    tracks = []
    for t in TRACKS:
        tr = track_of(mvp, t)
        chance = tr.get('chanceLevel')
        tracks.append({'id': t, 'chance_pct': None if chance is None else p(chance, FORMATS['chance_pct'],
                                                                            f'tracks[{t}].chance_pct', 'released'),
                       'subjects': tr['subjects'], 'csv': csv_name(t), 'rows': added[t]})
    contrasts = (contrasts_e1(p, e['e1'], mvp, label) + contrasts_e5(p, e['e5'], mvp, label)
                 + contrasts_e2(p, e['e2'], mvp, label, manifest))
    sens = sensitivity_e5(p, e['e5'])
    idle_diff = idle_differences(e['e5'], mvp, label)
    mtx = matrix(mvp, added, reasons)

    e2_pages = [f'/protocols/{t}/' for t in E2_PROTOCOLS]
    cuda_pages = next(c for c in manifest['e2_review_map']['caveats'] if c['index'] == 5)['pages']
    e5_protocol_pages = ['/protocols/mi-rest/', '/protocols/arithmetic-rest/', '/protocols/p300-target/',
                         '/protocols/semantic-target/']
    RIE, XD = '/methods/riemannian/', '/methods/xdawn/'
    experiments = [
        {'id': 'e1', 'record': 'e1-fbcca-beta', 'title': 'FBCCA on beta-8ch and beta-4ch',
         'methods': ['fbcca'], 'protocols': ['beta-8ch', 'beta-4ch'],
         'recipe': 'FBCCA-M3-N7-H5', 'protocol_line': t1['protocol_line'],
         'backend_labels': [BACKEND_LABEL[('e1', 'cpu')]],
         'interval_method': INTERVAL_METHOD, 'contrast_interval_method': CONTRAST_METHOD,
         'reading_rule': {'governing_level': 0.9875, 'adjustment': 'Bonferroni over 4', 'beside_level': 0.95,
                          'family': ['E1/C1', 'E1/C2', 'E1/C3', 'E1/C4']},
         'tables': {'vs-cca': ['E1/C1', 'E1/C3'], 'vs-eegnet': ['E1/C2', 'E1/C4']},
         'caveats': [
             {'id': 'c1', 'text': t1['c1'], 'where': 'core-rows', 'pages': BETA_PAGES},
             {'id': 'c2', 'text': t1['c2'], 'where': 'paired-differences', 'table': 'vs-cca', 'pages': BETA_PAGES},
             {'id': 'c4', 'text': t1['c4'], 'where': 'paired-differences', 'table': 'vs-eegnet', 'pages': BETA_PAGES},
             {'id': 'c5', 'text': t1['c5'], 'where': 'core-rows', 'pages': BETA_PAGES},
             {'id': 'c6', 'text': t1['c6'], 'where': 'core-rows', 'pages': BETA_PAGES, 'links': [CARD_11, CAP_SHIFT]}],
         'errata': [{'id': 'm8', 'text': ('The protocol\'s contrasts.not_contrasted names \'EEGPT rows\', but the '
                                          'published BETA tracks have no EEGPT row; no computation changes.')}]},
        {'id': 'e5', 'record': 'e5-riemann-xdawn', 'title': 'Riemannian and xDAWN baselines',
         'methods': ['ts-lr', 'mdm', 'xdawncov-ts-lr', 'xdawn-lda'],
         'protocols': ['mi-rest', 'arithmetic-rest', 'p300-target', 'semantic-target', 'idle'],
         'recipe': {'ts-lr': 'OAS · 4–40 Hz', 'mdm': 'OAS · 4–40 Hz', 'xdawncov-ts-lr': '4 filters · 50 Hz',
                    'xdawn-lda': '4 filters · 50 Hz', 'idle': 'OAS · idle-native windows'},
         'protocol_line': t5['protocol_line'], 'protocol_line_idle': track_of(mvp, 'idle')['protocol'][0],
         'selection': t5['selection'],
         'backend_labels': [BACKEND_LABEL[('e5', 'core')], BACKEND_LABEL[('e5', 'idle')]],
         'interval_method': INTERVAL_METHOD, 'contrast_interval_method': CONTRAST_METHOD,
         'reading_rule': {'governing_level': 0.9875, 'adjustment': 'Bonferroni over 4', 'beside_level': 0.95,
                          'family': ['E5/P1', 'E5/P2', 'E5/P3', 'E5/P4'], 'secondary_level': 0.95,
                          'secondary_adjustment': 'none'},
         'groups': {g: [c['id'] for c in contrasts if c['experiment'] == 'e5' and c['group'] == g]
                    for g in ('primary', 'vs-eegnet', 'vs-spectral-ridge', 'vs-csp', 'vs-temporal-ridge',
                              'vs-frozen', 'arms', 'within-family')},
         'caveats': [
             {'id': 'C1', 'text': t5['C1'], 'where': 'core-rows', 'pages': e5_protocol_pages + [RIE, XD]},
             {'id': 'C2', 'text': t5['C2'], 'where': 'paired-differences', 'pages': e5_protocol_pages + [RIE, XD]},
             {'id': 'C4', 'text': t5['C4'], 'where': 'paired-differences', 'pages': ['/protocols/mi-rest/', RIE]},
             {'id': 'C5', 'text': t5['C5'], 'where': 'paired-differences', 'pages': ['/protocols/arithmetic-rest/'],
              'unless_present': 'p#recording-order'},
             {'id': 'C6', 'text': t5['C6'], 'where': 'core-rows', 'pages': ['/protocols/arithmetic-rest/', RIE]},
             {'id': 'C7', 'text': t5['C7'], 'where': 'vs-frozen', 'pages': [RIE, XD]},
             {'id': 'C8', 'text': t5['C8'], 'where': 'vs-csp', 'pages': [RIE]},
             {'id': 'C9', 'text': t5['C9'], 'where': 'row:idle/mdm', 'pages': ['/protocols/idle/']},
             {'id': 'C10', 'text': t5['C10'], 'where': 'abstain:idle', 'pages': ['/protocols/idle/']}]},
        {'id': 'e2', 'record': 'e2-core-cells', 'title': 'ShallowFBCSPNet, Deep4Net and CSP+LDA in the blank cells',
         'methods': ['shallowfbcspnet', 'deep4net', 'csp-lda'], 'protocols': list(E2_PROTOCOLS),
         'recipe': {'networks': 'matrix recipe · AdamW', 'csp-lda': 'broadband CSP · shrinkage LDA',
                    'csp-lda/sleep-scalp': 'one-vs-rest CSP · shrinkage LDA'},
         'protocol_line': t2['c1_sentence'],
         'backend_labels': sorted({r['backend'] for t in TRACKS for r in added[t] if r['experiment'] == 'e2'}),
         'software': ['braindecode 1.5.1 (MPS protocols)', 'braindecode 1.2.0 (CUDA protocols)',
                      'MNE (CSP)', 'scikit-learn (shrinkage LDA)'],
         'interval_method': INTERVAL_METHOD, 'contrast_interval_method': CONTRAST_METHOD,
         'reading_rule': {'governing_level': 0.95, 'adjustment': 'none', 'beside_level': 1 - 0.05 / 18,
                          'beside_adjustment': 'Bonferroni over 18',
                          'family': [c['id'] for c in contrasts if c['experiment'] == 'e2' and c['role'] == 'primary']},
         'tables': {'vs-eegnet': [c['id'] for c in contrasts if c['experiment'] == 'e2' and c['role'] == 'primary']},
         'caveats': [
             {'id': 'c1', 'text': t2['c1'], 'where': 'record', 'pages': e2_pages},
             {'id': 'c2', 'text': t2['c2'], 'where': 'paired-differences', 'table': 'vs-eegnet', 'pages': e2_pages},
             {'id': 'c5', 'text': t2['c5'], 'where': 'paired-differences', 'table': 'vs-eegnet', 'pages': cuda_pages}],
         'caveats_covered': [{'id': 'c4', 'covered_by': 'E5 C4', 'pages': [],
                              'check': {'page': '/protocols/mi-rest/', 'starts': 'Ten people:', 'count': 1}}]},
    ]
    require('Ten people:' in t5['C4'], 'E5: C4 no longer starts the Ten-people sentence')

    m = manifest
    rr = m['releaseRecord']
    payload = {
        'schema_version': SCHEMA,
        'release_id': RELEASE_ID,
        'generated_at': m['release_date'],
        'status': 'released',
        'title': 'Core matrix: rows run under its exact protocols',
        'placement': {
            'core_matrix': True,
            'pages': (['/', '/protocols/'] + [f'/protocols/{t}/' for t in TRACKS] +
                      ['/methods/', '/methods/fbcca/', RIE, XD, '/methods/shallowfbcspnet/', '/methods/deep4net/',
                       '/methods/csp-lda/']),
            'released_files_unchanged': dict(sorted(released_shas.items())),
        },
        'decisions': {k: od['quoted'][k] for k in ('D45', 'D46', 'D51', 'D57', 'D58', 'D61', 'D64')},
        'metric_units': {'balanced_accuracy': 'percent', 'macro_f1': 'proportion', 'contrast': 'percentage points',
                         'idle': 'percent of summed test trials, with the trial counts',
                         'idle_count_differences': 'summed test trials', 'parameters': 'count'},
        'comparator_labels': {'one_seed_eegnet': label, 'csp_lda_idle': CSP_IDLE_LABEL_QUOTE},
        'methods': methods_block(e, manifest),
        'rights': rights_block(mvp),
        'experiments': experiments,
        'tracks': tracks,
        'matrix': mtx,
        'contrasts': contrasts,
        'sensitivity': sens,
        'idle_count_differences': idle_diff,
        'rounding': {'rule': site_rounding.RULE, 'helper': 'pipeline/publication/site_rounding.py',
                     'helper_sha256': site_rounding.helper_sha256(), 'formats': FORMATS, 'ties': p.ties},
        'not_published': list(m['notPublished']),
        'release_record': {'date': rr['date'], 'decided': m['reviewed_at'], 'decision': rr['decision'],
                           'rights': rr['rights'], 'credits': list(rr['credits'])},
        'provenance': {
            'manifest_sha256': sha(manifest_bytes),
            'export_audit': 'research/publication_review_20261106/core-matrix-export-audit.json',
            'source_sha256': {exp: {k: v['sha256'] for k, v in src[exp]['records'].items()} for exp in EXPERIMENTS},
            'released_inputs_sha256': dict(sorted(released_shas.items())),
            'owner_decisions_sha256': od['sha256'],
            'rounding_helper_sha256': site_rounding.helper_sha256(),
        },
    }
    protocol_lines = {('e1', 'core'): t1['protocol_line'], ('e5', 'core'): t5['protocol_line'],
                      ('e5', 'idle'): track_of(mvp, 'idle')['protocol'][0], ('e2', 'networks'): t2['c1_sentence']}
    protocol_lines.update({('e2', 'csp-lda', recipe): s for recipe, s in e2_csp_lines(added).items()})
    csvs = {csv_name(t): csv_text(t, added[t], released_csvs[t], protocol_lines) for t in TRACKS}
    withheld = [c['secondary_mean_test_window_auroc'] for c in e['e5']['aggregate']['idle']['idle']]
    seeds = seeds_of(e)
    printed = [(f'experiments[{x["id"]}].caveats[{c["id"]}]', c['text']) for x in experiments for c in x['caveats']]
    printed += [(f'tracks[{t["id"]}].rows[{r["method"]}].note', r['note']) for t in tracks for r in t['rows'] if r['note']]
    scan(payload, csvs, withheld, seeds, printed)
    check_ties(p.ties)
    return payload, csvs


def seeds_of(docs):
    """Training and bootstrap seeds named by the records: none prints anywhere in this file."""
    s = {docs['e1']['aggregate']['contrasts']['bootstrap']['seed'], docs['e2']['aggregate']['bootstrap']['seed']}
    s |= {int(x) for x in re.findall(r'seed (\d{8})', json.dumps(docs['e2']['aggregate']['cells']))}
    s |= {int(x) for x in re.findall(r'\b(20\d{6})\b', docs['e1']['results_handoff']) if x.startswith('202609')}
    require(len(s) >= 3, 'the seeds were not read from the records')
    return s


def check_ties(ties):
    """Every KNOWN_TIES entry this payload holds prints as pinned; a listed half that is not a leaf here is the E1
    released cell, which experiments.json carries."""
    for k in site_rounding.known_ties(payload=PAYLOAD):
        if k.source == 'E1':
            continue
        hits = [t for t in ties if t['fmt'] == k.fmt and t['value'] == k.value and t['prints'] == k.expected
                and t['source'] == k.source.lower() and (k.unsnapped is None or t.get('unsnapped') == k.unsnapped)]
        require(hits, f'KNOWN_TIES {k.source} {k.path}: not printed as pinned')


def rights_block(mvp):
    scopes = {t['rightsScope'] for t in mvp['tracks']}
    require(len(scopes) == 1, 'the released tracks carry several rights scopes')
    return {'datasets': ('Each protocol keeps its released dataset record, licence and attribution; nothing was '
                         'downloaded for these rows.'),
            'scope': scopes.pop(),
            'software': ['pyRiemann 0.12, BSD-3-Clause', 'braindecode 1.5.1 and 1.2.0, BSD-3-Clause',
                         'MNE, scikit-learn, SciPy and NumPy, BSD-family',
                         'MOABB reference pipelines, BSD-3-Clause, read for citation and not executed',
                         ('FBCCA sub-band design after TRCA-SSVEP src/filterbank.m, MIT; the code that ran is this '
                          'project\'s own SciPy realisation')],
            'weights': 'No weights are distributed; trained network states stay private.'}


def methods_block(docs, manifest):
    e2rv = docs['e2']['interpretation_review']
    require('1.5.1 Mac, 1.2.0' in e2rv['rights_and_credits']['software'], 'E2: other braindecode versions')
    pyr = [s for s in docs['e5']['interpretation_review']['rights_and_credits']['software'] if s.startswith('pyRiemann 0.12')]
    require(len(pyr) == 1 and 'BSD-3-Clause' in pyr[0], 'E5: another pyRiemann licence')
    wheel = re.search(r'wheel SHA-256 ([0-9a-f]{64})', pyr[0]).group(1)
    e1rc = docs['e1']['interpretation_review']['rights_and_credits']
    require('35c1b8a7ebfa3774dd7266931784d04ae09f3461' in e1rc['code_credit'] and 'MIT' in e1rc['code_credit'],
            'E1: another code credit')
    riem = [{'text': ('Barachant, Bonnet, Congedo and Jutten. Multiclass brain–computer interface classification by '
                      'Riemannian geometry. IEEE Transactions on Biomedical Engineering 59(4), 2012.'),
             'doi': '10.1109/TBME.2011.2172210'},
            {'text': ('Barachant, Bonnet, Congedo and Jutten. Classification of covariance matrices using a '
                      'Riemannian-based kernel for BCI applications. Neurocomputing 112, 2013.'),
             'doi': '10.1016/j.neucom.2012.12.039'}]
    oas = [{'text': ('Chen, Wiesel, Eldar and Hero. Shrinkage algorithms for MMSE covariance estimation. IEEE '
                     'Transactions on Signal Processing 58(10), 2010.'), 'doi': '10.1109/TSP.2010.2053029'}]
    moabb = {'text': ('Jayaram and Barachant. MOABB: trustworthy algorithm benchmarking for BCIs. Journal of Neural '
                      'Engineering 15(6), 2018.'), 'doi': '10.1088/1741-2552/aadea0'}
    xdawn = {'text': ('Rivet, Souloumiac, Attina and Gibert. xDAWN algorithm to enhance evoked potentials: application '
                      'to brain–computer interface. IEEE Transactions on Biomedical Engineering 56(8), 2009.'),
             'doi': '10.1109/TBME.2009.2012869'}
    xcov = {'text': 'Barachant and Congedo. A Plug&Play P300 BCI using information geometry. arXiv:1409.0107, 2014.',
            'doi': None}
    lw = {'text': ('Ledoit and Wolf. A well-conditioned estimator for large-dimensional covariance matrices. Journal '
                   'of Multivariate Analysis 88(2), 2004.'), 'doi': '10.1016/S0047-259X(03)00096-4'}
    pyr_impl = f'pyRiemann 0.12 (wheel SHA-256 {wheel}) and scikit-learn'
    schirr = {'text': ('Schirrmeister et al. Deep learning with convolutional neural networks for EEG decoding and '
                       'visualization. Human Brain Mapping 38(11), 2017.'), 'doi': '10.1002/hbm.23730'}
    return [
        {'id': 'fbcca', 'name': 'FBCCA', 'page': METHOD_PAGE['fbcca'], 'family': 'classical',
         'mode': 'Known-frequency reference · no fitting', 'implementation': 'this project\'s own SciPy realisation',
         'code_licence': None,
         'code_credit': ('Sub-band edges, orders and ripple follow Masaki Nakanishi\'s TRCA-SSVEP src/filterbank.m (MIT, '
                         'revision 35c1b8a7ebfa3774dd7266931784d04ae09f3461); the MIT notice is kept beside the code.'),
         'references': [{'text': ('Chen, Wang, Gao, Jung and Gao. Filter bank canonical correlation analysis for '
                                  'implementing a high-speed SSVEP-based brain–computer interface. Journal of Neural '
                                  'Engineering 12(4):046008, 2015.'), 'doi': '10.1088/1741-2560/12/4/046008'}],
         'recipe_codes': ['FBCCA-M3-N7-H5']},
        {'id': 'ts-lr', 'name': 'TS+LR', 'page': METHOD_PAGE['ts-lr'], 'family': 'classical', 'mode': 'Supervised fit',
         'implementation': pyr_impl, 'code_licence': 'BSD-3-Clause',
         'reference_pipeline': 'MOABB TSLR.yml, with max_iter raised to 5000',
         'references': riem + oas + [moabb], 'recipe_codes': ['OAS · 4–40 Hz', 'OAS · idle-native windows']},
        {'id': 'mdm', 'name': 'MDM', 'page': METHOD_PAGE['mdm'], 'family': 'classical', 'mode': 'Supervised fit',
         'implementation': pyr_impl, 'code_licence': 'BSD-3-Clause', 'reference_pipeline': 'MOABB MDM.yml, unchanged',
         'references': riem + oas + [moabb], 'recipe_codes': ['OAS · 4–40 Hz', 'OAS · idle-native windows']},
        {'id': 'xdawncov-ts-lr', 'name': 'XDAWNCov+TS+LR', 'page': METHOD_PAGE['xdawncov-ts-lr'], 'family': 'classical',
         'mode': 'Supervised fit', 'implementation': pyr_impl, 'code_licence': 'BSD-3-Clause',
         'reference_pipeline': 'MOABB XdawnCov_TS_SVM.yml, with the SVM and its grid replaced by the TS+LR head',
         'references': [xdawn, xcov] + riem[:1] + oas + [moabb], 'recipe_codes': ['4 filters · 50 Hz']},
        {'id': 'xdawn-lda', 'name': 'xDAWN+LDA', 'page': METHOD_PAGE['xdawn-lda'], 'family': 'classical',
         'mode': 'Supervised fit', 'implementation': pyr_impl, 'code_licence': 'BSD-3-Clause',
         'reference_pipeline': 'MOABB xDAWN_LDA.yml, with shrinkage LDA (lsqr, Ledoit–Wolf)',
         'references': [xdawn] + oas + [lw, moabb], 'recipe_codes': ['4 filters · 50 Hz']},
        {'id': 'shallowfbcspnet', 'name': 'ShallowFBCSPNet', 'page': METHOD_PAGE['shallowfbcspnet'], 'family': 'small',
         'mode': 'Scratch · 20 epochs (sleep 10)',
         'implementation': 'braindecode 1.5.1 (MPS protocols) and 1.2.0 (CUDA protocols), identical network signatures',
         'code_licence': 'BSD-3-Clause', 'references': [schirr], 'recipe_codes': ['matrix recipe · AdamW']},
        {'id': 'deep4net', 'name': 'Deep4Net', 'page': METHOD_PAGE['deep4net'], 'family': 'small',
         'mode': 'Scratch · 20 epochs (sleep 10)',
         'implementation': 'braindecode 1.5.1 (MPS protocols) and 1.2.0 (CUDA protocols), identical network signatures',
         'code_licence': 'BSD-3-Clause', 'references': [schirr], 'recipe_codes': ['matrix recipe · AdamW']},
        {'id': 'csp-lda', 'name': 'CSP+LDA', 'page': METHOD_PAGE['csp-lda'], 'family': 'classical',
         'mode': 'Supervised fit', 'implementation': 'MNE (CSP) and scikit-learn (shrinkage LDA)',
         'code_licence': 'BSD-3-Clause',
         'references': [{'text': ('Ramoser, Müller-Gerking and Pfurtscheller. Optimal spatial filtering of single '
                                  'trial EEG during imagined hand movement. IEEE Transactions on Rehabilitation '
                                  'Engineering 8(4), 2000.'), 'doi': '10.1109/86.895946'}],
         'recipe_codes': ['broadband CSP · shrinkage LDA', 'one-vs-rest CSP · shrinkage LDA']},
    ]


# ---------------------------------------------------------------------------- entry points
def inputs():
    manifest, raw = load_manifest()
    docs = docs_of(stage_copies(manifest))
    mvp, csvs, shas = released(manifest)
    return raw, docs, mvp, csvs, shas


def serialized():
    raw, docs, mvp, csvs, shas = inputs()
    payload, csv_texts = build(raw, docs, mvp, csvs, shas)
    data = (json.dumps(payload, indent=2, ensure_ascii=False) + '\n').encode('utf-8')
    return data, {k: v.encode('utf-8') for k, v in csv_texts.items()}


def export():
    data, csvs = serialized()
    for out in OUTPUTS:
        out.write_bytes(data)
    for name, text in csvs.items():
        (CSV_DIR / name).write_bytes(text)
    return {'payload': sha(data), 'csv': {k: sha(v) for k, v in csvs.items()}}


def check():
    data, csvs = serialized()
    problems = [str(o.relative_to(PROJECT)) for o in OUTPUTS if not o.exists() or o.read_bytes() != data]
    problems += [name for name, text in csvs.items()
                 if not (CSV_DIR / name).exists() or (CSV_DIR / name).read_bytes() != text]
    if EXPORT_AUDIT.exists():
        audit = json.loads(EXPORT_AUDIT.read_bytes())
        if audit.get('export_sha256') != sha(data) or audit.get('csv_sha256') != {k: sha(v) for k, v in csvs.items()}:
            problems.append('core-matrix-export-audit.json (another export)')
    else:
        problems.append('core-matrix-export-audit.json (missing)')
    return problems


if __name__ == '__main__':
    if '--check' in sys.argv[1:]:
        bad = check()
        if bad:
            print('core-matrix export differs:', ', '.join(bad))
            sys.exit(1)
        print('core-matrix export: the JSON copies, the 8 CSVs and the export audit match a fresh build')
    else:
        print(json.dumps(export(), indent=2))
