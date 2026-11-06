"""Release the simulated electrode shift on BETA, aggregate-only, as the #cap-shift section of the fewer-electrodes page.

The study: 70 BETA participants, six decoders fitted at the eight posterior sites the site uses (PO5 PO3 POZ PO4 PO6 O1
OZ O2) and tested with every electrode read one position over (one row forward, one column left or right), deployed and
recalibrated, plus interpolated (spline) doses of 1, 2 and 3 cm and a 1-second window. Owner decision D38 publishes it
after an interpretation check, with counts of people recomputed by an independent audit (D45) and seed-averaged values
only (D46).

Every figure is read from a record the release manifest pins by SHA-256 (D59, plan M33). The exporter copies each record
it reads into research/publication_review_20261106/inputs/electrode-shift/ (gitignored), makes the copy read-only,
checks it against the original and the pin, and reads only the copies:
- the 39 arms and all 144 contrasts from the study aggregate; the protocol's identity is that aggregate's
  protocol_sha256 (equal to the hash in the execution freeze), and no copy of the machine-readable protocol is read;
- the exact counts of people losing or gaining 10 points or more, and the channel-check sensitivity summary, from the
  independent person-count audit (the aggregate's own float count fields are wrong in 15 of 36 contrasts and never
  leave it);
- every method fact from the prose protocol (participant ids withheld in that copy), each checked as stated there;
- the bridges from mvp.json's beta-8ch rows, and the 8-electrode filter-bank CCA mean from E1's aggregate, which must
  equal this study's original-cap filter-bank CCA arm exactly (G2, M40);
- the audit receipt of 4 November is pinned only: nothing is read from it.

Rounding (plan M1, §12.1): every figure leaf passes through site_rounding.store() at its printed precisions (one and
two decimals in its printed unit). A leaf within 1e-9 of a half that is exact in binary is stored as that half; every
other leaf keeps its recorded double; each half is listed in rounding.ties with the string it prints. The plan's
KNOWN_TIES for this payload are confirmed here: each is a tie of the payload, or (the two spline arms) a half of the
record outside the payload's 39 arms, which the manifest names.

What this export refuses, by key and by text: per-seed EEGNet values, the aggregate's float count fields, the analysis
without the three flagged people as anything but its audited summary, prediction-file hashes, 5-point counts and
medians, participant ids (and the flagged people's ids anywhere near flag or exclusion text), private paths and host
names, conference or submission words, version labels and update words, 'pre-registered', 'keeps its direction', 'in
every direction', 'no loss', 'robust', 'within two points', and ranking words.

    python3 pipeline/publication/export_electrode_shift_update.py
"""
from __future__ import annotations

import hashlib
import json
import math
import re
import shutil
import stat
from pathlib import Path

import site_rounding as sr
from export_snapshot import validate_public
from nsp_guard import scan_json
from ssvep_followups.blocks_cca import REFUSED_TEXT

PROJECT = Path(__file__).resolve().parents[2]
REVIEW = PROJECT / 'research/publication_review_20261106'
MANIFEST = REVIEW / 'electrode-shift-release-manifest.json'
EXPORT_AUDIT = REVIEW / 'electrode-shift-export-audit.json'
FILE = 'electrode-shift-update.json'
OUTPUTS = (PROJECT / 'site/src/data' / FILE, PROJECT / 'site/public/data' / FILE)
RELEASE_ID = 'electrode-shift-update-20261106'
SCHEMA = 'bci-report-electrode-shift-update-v1'
RECORDS = ('aggregate', 'auditReceipt', 'personCountAudit', 'interpretationCheck', 'protocolProse', 'executionFreeze',
           'e1Aggregate')
TOL = 1e-9

METHODS = ('cca', 'fbcca', 'etrca', 'ridge', 'eegnet', 'cbramod')
TRAINED = ('etrca', 'ridge', 'eegnet', 'cbramod')
ONE_SECOND = ('cca', 'fbcca', 'etrca')
MAPS = ('NB-FORWARD-1', 'NB-LEFT-1', 'NB-RIGHT-1')
SAMPLES = {500: 2, 250: 1}            # window length in samples at 250 Hz → seconds
PRIMARY_DECODERS = ('cca', 'fbcca', 'etrca', 'eegnet')
INTERVAL_METHOD = 'participant bootstrap, 100,000 draws'

# What each contrast family is, checked against the arms of the aggregate below (contrast_families in the payload).
FAMILIES = {
    'P': 'primary: shifted minus original accuracy, decoders fitted at the original positions, 2-second window',
    'S1-drop': 'shifted minus original accuracy, fitted at the original positions, for spectral ridge and CBraMod',
    'S2-mismatch': 'fitted at the original positions minus recalibrated on the shifted cap, both on the shifted cap',
    'S3-refit-loss': 'recalibrated on the shifted cap minus original accuracy: the loss that remains after refitting',
    'S4-spline': 'cap interpolated 1, 2 or 3 cm forward, left or right minus original, fitted at the original positions',
    'S5-spline0': 'the spline rebuilding the original sites with no shift minus original',
    'S5-loo': 'each original site rebuilt from the other cap sites with no shift minus original',
    'S5-step-vs-nb': 'the spline at the neighbour map’s angle minus the neighbour map',
    'S6-1s-drop': 'shifted minus original accuracy, fitted at the original positions, 1-second window',
    'S6-1s-mismatch': 'fitted at the original positions minus recalibrated on the shifted cap, 1-second window',
    'S7-did': 'difference in drop: the first decoder’s change minus the second decoder’s change, same shift',
}
NO_SHIFT = {'S5-spline0': 'SPL-0', 'S5-loo': 'SPL-LOO'}

DECODER_FACTS = {   # each phrase must be stated by the prose protocol
    'cca': ('Joint CCA, 3 harmonics', '6–80 Hz window filter'),
    'fbcca': ('7 sub-bands, 5 harmonics, n^−1.25 + 0.25',),
    'etrca': ('Ensemble TRCA (Nakanishi et al., 2018)', 'per person, leave one block out (3 trials per target)',
              'same pinned filter bank and weights'),
    'ridge': ('across people, 7 participant folds', 'log power at 3 harmonics of 40 targets per channel; α = 100'),
    'eegnet': ('EEGNet from scratch', 'across people, 7 folds', 'EEGNet is averaged over its three seeds first'),
    'cbramod': ('Frozen CBraMod + ridge', 'across people, 7 folds (head only)'),
}
DECODERS = [
    {'id': 'cca', 'name': 'CCA', 'training': 'none',
     'detail': 'joint CCA, three harmonics, 6–80 Hz window filter', 'method_page': '/methods/cca/'},
    {'id': 'fbcca', 'name': 'Filter-bank CCA', 'training': 'none',
     'detail': 'seven sub-bands, five harmonics, weights n^−1.25 + 0.25', 'method_page': '/methods/fbcca/'},
    {'id': 'etrca', 'name': 'eTRCA', 'training': 'per person, leave one block out (three training trials per target)',
     'detail': 'ensemble TRCA (Nakanishi et al. 2018) on the same seven-band filter bank', 'method_page': '/methods/etrca/'},
    {'id': 'ridge', 'name': 'Spectral ridge', 'training': 'across people, seven participant folds',
     'detail': 'log power at three harmonics of the 40 targets per channel; ridge, alpha 100'},
    {'id': 'eegnet', 'name': 'EEGNet',
     'training': 'across people, seven participant folds, from scratch; three training seeds averaged',
     'method_page': '/methods/eegnet/'},
    {'id': 'cbramod', 'name': 'CBraMod', 'training': 'frozen encoder, ridge readout across people, seven participant folds',
     'method_page': '/methods/cbramod/', 'code_licence': 'MIT', 'weights_licence': 'Apache-2.0',
     'weights_licence_source': 'official model card', 'weights_distributed': False},
]
VARIANTS = {'deployed': 'fitted at the original positions and tested on the shifted cap',
            'recalibrated': 'fitted and tested on the shifted cap; the shift is known in advance'}
SHIFT_WORDS = {'NB-FORWARD-1': 'forward one row', 'NB-LEFT-1': 'left one column', 'NB-RIGHT-1': 'right one column'}
METHOD_CREDITS = ['Nakanishi et al. 2018 (ensemble TRCA)',
                  'Chen et al. 2015, doi:10.1088/1741-2560/12/4/046008 (filter-bank CCA)']
CONSENT = 'participant consent described non-commercial scientific research'
SENSITIVITY_RULE = ('label-free channel check before decoding: any of the 60 cap sites above eight times the '
                    'person’s median channel SD')
COUNT_RULE = ('decided in whole trials: a change of exactly {threshold_pp} points ({threshold_trials} of {trials_per_person} '
              'trials; {eegnet_threshold_trials} of {eegnet_trials_per_person} for EEGNet) counts')
ACCURACY_UNIT = ('percent of trials correct; cohort mean of per-person accuracy over {trials_per_person} trials (EEGNet '
                 'over {eegnet_trials_per_person}, its three training seeds pooled)')

CAVEATS = (   # plan areas/topics.md §5.2; {…} are filled from leaves of this payload
    ('rigid-shift', 'The simulation moves the whole cap as one piece with the reference fixed; a real slip can be '
                    'partial, change contact and impedance, and move the reference too. Backward slips and slides '
                    'toward one ear are not simulated.'),
    ('template-positions', 'BETA gives template positions, so each person’s true displacement is unknown. The '
                           'neighbour maps move the read sites a mean of {fwd_cm} forward and {side_cm} sideways and '
                           'keep {fwd_kept} and {side_kept} of the eight original sites, so the directions are not '
                           'compared with each other.'),
    ('conditional-intervals', 'Intervals resample people with the fitted models held fixed; the variance of training '
                              'is not included.'),
    ('one-dataset', 'One dataset and offline {targets}-target classification, with no latency or online ITR '
                    'measured; nothing follows about any headset.'),
    ('baselines', 'The decoders start from very different accuracies, so a change in points is read beside its '
                  'baseline.'),
    ('interpolation', 'An interpolated site is a weighted mix of recorded sites, so for decoders fitted to positions '
                      'the spline doses mix displacement with interpolation and are indicative only.'),
    ('recalibration-known-shift', 'Recalibration uses the person’s own shifted trials (eTRCA) or other people recorded '
                                  'with the same shift (ridge, EEGNet, CBraMod); both assume the shift is known in '
                                  'advance, so they show what was lost, not a practical fix.'),
)
NOT_PUBLISHED = [
    'Per-person, per-fold, per-window and per-seed values, including EEGNet’s per-seed means and any spread across '
    'seeds.',
    'Participant identifiers, and which channel was flagged for whom.',
    'Predictions, scores, fitted models and the sealed files.',
    'Counts of people for a 5-point change, and medians.',
    'Intervals for the analysis without the three flagged people.',
    'The 1-s spline results.',
    'Accuracies of the interpolated (spline) arms and of the shifted 1-s arms as levels; they enter only through '
    'contrasts: minus the original cap, minus the neighbour map at the same angle (the spline steps), or deployed minus '
    'recalibrated (1-s eTRCA).',
    'Storage locations, hosts, compute times and the research records themselves (pinned by SHA-256 in the manifest).',
]

# ---------------------------------------------------------------------------- refusals
REFUSED_KEYS = {'eegnet_per_seed_mean_pp', 'people_down_10pp_or_more', 'people_up_10pp_or_more',
                'sensitivity_without_flagged', 'prediction_files_sha256', 'down5', 'up5', 'median',
                'sensitivity_exclude_participants', 'per_seed', 'per_seed_means', 'participants_flagged'}
REFUSED_KEY_FRAGMENTS = ('per_seed', 'per_person', 'per_participant', 'per_subject', 'per_fold', 'per_window',
                         'per_trial', 'participant_id', 'subject', 'prediction', 'probabilit', 'feature', 'private',
                         'host', 'path', 'elapsed', 'seconds', 'timing', 'checkpoint', '_utc', 'median', 'down5',
                         'up5', 'exclude', 'float_field')
COUNT_KEYS = {'trials_per_person', 'eegnet_trials_per_person'}   # trial counts of the design, not per-person values
LOCAL_ROOTS = re.compile(r'/(?:Volumes|Users|home|mnt|media|private|tmp|srv|root)/|(?:^|[\s(])~/', re.IGNORECASE)
SUBMISSION = re.compile(r'ICLR|OpenReview|NeurIPS|submission|conference|anonymous|double-blind', re.IGNORECASE)
VERSION_LABEL = re.compile(r'(?<![./\w-])v\d+\b')
FIGSHARE_VERSION = re.compile(r'Figshare(?: record)? \d+ v\d+(?![\w.])')
UPDATE_WORDS = re.compile(r'(?<![\w-])(?:updated?|added|newly)(?![\w.-])|\bsince\b', re.IGNORECASE)
REVIEW_FIXES = re.compile(r'pre-?registered|keeps? its direction|kept its direction|in every direction|\bno loss\b'
                          r'|robust|within two points', re.IGNORECASE)
RANKING = re.compile(r'\bbest\b|\btop\b|\bhighest\b|\blowest\b|\bwinners?\b|\bbeats?\b|\bleads?\b|\bstrongest\b'
                     r'|\bweakest\b|outperform|\branks?\b|\branked\b|\branking\b|superior|state[- ]of[- ]the[- ]art'
                     r'|\bworst\b|\bworse\b|\bbetter\b', re.IGNORECASE)
WORKSTATION = re.compile(r'workstation', re.IGNORECASE)
FLAG_TEXT = re.compile(r'flag|exclud', re.IGNORECASE)
# Participant numbers run from 1 to the cohort size. Near flag or exclusion text no such number may stand (strings), and
# a flag context holds whole numbers only as the two cohort counts: the flagged people are never named, not even here.
PERSON_NUMBER = re.compile(r'(?<![\d.,])(?:[1-9]|[1-6]\d|70)(?![\d.,])')
FLAG_COUNT_KEYS = {'people_flagged', 'people'}
ANCHORS = {'$.placement.page', '$.placement.section', '$.placement.after', '$.placement.before'}


# ---------------------------------------------------------------------------- helpers
def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def number(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)


def whole(x):
    return isinstance(x, int) and not isinstance(x, bool)


def close(a, b, label, tol=TOL):
    require(number(a) and number(b) and abs(a - b) <= tol, f'{label}: {a!r} does not equal {b!r}')


def flat(text):
    return re.sub(r'\s+', ' ', text).strip()


def stated(text, phrase, label):
    require(flat(phrase) in flat(text), f'{label}: the pinned protocol does not state {phrase!r}')


def strings(value, trail='$'):
    if isinstance(value, dict):
        for k, v in value.items():
            yield f'{trail}.<key>', str(k)
            yield from strings(v, f'{trail}.{k}')
    elif isinstance(value, list):
        for i, v in enumerate(value):
            yield from strings(v, f'{trail}[{i}]')
    elif isinstance(value, str):
        yield trail, value


def keys(value, trail='$'):
    if isinstance(value, dict):
        for k, v in value.items():
            yield f'{trail}.{k}', k
            yield from keys(v, f'{trail}.{k}')
    elif isinstance(value, list):
        for i, v in enumerate(value):
            yield from keys(v, f'{trail}[{i}]')


# ---------------------------------------------------------------------------- records (D59, M33)
def ensure_copy(ref, label):
    """The read-only copy of one pinned record: made from the original when absent, never overwritten or deleted.
    The original (when this machine has it), the copy and the manifest's pin must be the same bytes."""
    original, copy = PROJECT / ref['path'], PROJECT / ref['copy']
    if original.exists():
        require(sha(original.read_bytes()) == ref['sha256'], f'{label}: {ref["path"]} is not the pinned record')
    if not copy.exists():
        require(original.exists(), f'{label}: neither the record nor its copy is on this machine')
        copy.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(original, copy)
        copy.chmod(stat.S_IRUSR | stat.S_IRGRP | stat.S_IROTH)
    data = copy.read_bytes()
    require(sha(data) == ref['sha256'], f'{label}: the copy {ref["copy"]} is not the pinned record')
    require(not copy.stat().st_mode & (stat.S_IWUSR | stat.S_IWGRP | stat.S_IWOTH), f'{label}: the copy is writable')
    return data


def load(manifest):
    """Every pinned input, read from its read-only copy (the receipt is pinned and copied, never parsed)."""
    require(set(manifest['records']) == set(RECORDS), 'the manifest pins another set of records')
    docs = {}
    for k in RECORDS:
        data = ensure_copy(manifest['records'][k], k)
        if k == 'auditReceipt':
            continue
        docs[k] = data.decode('utf-8') if k == 'protocolProse' else json.loads(data)
    mvp = manifest['published']['mvp']
    raw = (PROJECT / mvp['path']).read_bytes()
    require(sha(raw) == mvp['sha256'], 'mvp.json is not the pinned released file')
    docs['mvp'] = json.loads(raw)
    od = manifest['owner_decisions']
    docs['ownerDecisions'] = json.loads((PROJECT / od['path']).read_bytes())
    return docs


def owner_decisions(manifest, docs):
    """The quoted decisions are still the owner's, by key and text in the neutral copy (M17); the local round file
    is listed for information only and no hash of it is compared."""
    od = manifest['owner_decisions']
    require(sorted(od['quoted']) == ['D38', 'D45', 'D46'], 'the manifest quotes another set of decisions')
    current = docs['ownerDecisions']['decisions']
    for k, text in od['quoted'].items():
        require(current.get(k) == text, f'owner decision {k} changed; the release must be checked again')
    require('electrode-shift' in current['D38'] and 'interpretation check' in current['D38']
            and 'cohorts of 10 or more' in current['D38'], 'D38 does not publish the electrode shift as approved')
    require('10 or more' in current['D45'] and 'independent audit' in current['D45'], 'D45 changed its rule')
    require('no per-seed value and no seed range' in current['D46'], 'D46 changed its rule')
    lf = od['local_file']
    require(set(lf) == {'file', 'sha256_when_quoted', 'kept_local', 'informational'}
            and lf['kept_local'] is True and lf['informational'] is True, 'the local decisions file is not informational')


# ---------------------------------------------------------------------------- rounding (M1)
def fmts_of(kind):
    return {
        'pct': ('pct1raw', 'pct2raw'), 'mean': ('ppr1', 'sgr2'), 'lower': ('sgr1', 'sgr2'), 'upper': ('ppr1', 'sgr2'),
        'shift': ('num1',), 'cm': ('cm2',), 'deg': ('num1',), 'level': ('pct1',), 'band': ('ppr1',),
    }[kind]


class Ties:
    def __init__(self):
        self.ties = []

    def settle(self, raw, kind, leaf):
        """The stored double of one printed leaf: snapped through store() at each printed format, then each format
        checked again on the stored double; every half is recorded with the string it prints."""
        require(number(raw) and isinstance(raw, float), f'{leaf}: not a recorded double: {raw!r}')
        x = raw
        for f in fmts_of(kind):
            x, _ = sr.store(x, f)
        for f in fmts_of(kind):
            y, t = sr.store(x, f)
            require(y == x, f'{leaf}: store() moves the stored double again under {f}')
            if t:
                rec = {'leaf': leaf, 'value': x, 'fmt': f, 'prints': t['prints']}
                if x != raw:
                    rec['unsnapped'] = raw
                self.ties.append(rec)
        require(abs(x - raw) <= TOL, f'{leaf}: snapped by more than 1e-9')
        return x

    @staticmethod
    def count(n, leaf):
        require(whole(n), f'{leaf}: a count must be a whole number, not {n!r}')
        require(sr.rule(n, 'count') == sr.site(n, 'count'), f'{leaf}: count prints differently')
        return n


def confirm_known_ties(ties, aggregate):
    """Each KNOWN_TIES entry of this payload is a tie here, or a half of the record outside the 39 arms (reported)."""
    outside = []
    for kt in sr.known_ties(payload=FILE):
        hit = [t for t in ties if t['value'] == kt.value and t['fmt'] == kt.fmt and t['prints'] == kt.expected
               and t.get('unsnapped') == kt.unsnapped]
        if hit:
            continue
        m = re.match(r'arm (\w+) (deployed|recalibrated) (\S+) accuracy_pct', kt.path)
        require(m, f'KNOWN_TIES {kt.path}: not a tie of this payload')
        method, variant, condition = m.groups()
        arm = [a for a in aggregate['arms'] if (a['method'], a['variant'], a['condition'], a['window'])
               == (method, variant, condition, 500)]
        require(len(arm) == 1 and abs(arm[0]['accuracy_pct'] - kt.value) <= TOL
                and kt.unsnapped == arm[0]['accuracy_pct'] and not condition.startswith(('NB-', 'ORIG')),
                f'KNOWN_TIES {kt.path}: neither a tie of this payload nor a half of the record outside it')
        stored, tie = sr.store(arm[0]['accuracy_pct'], kt.fmt)
        require(tie and stored == kt.value and tie['prints'] == kt.expected, f'KNOWN_TIES {kt.path}: prints otherwise')
        outside.append({'value': kt.value, 'fmt': kt.fmt, 'prints': kt.expected,
                        'leaf': f'arm {method} {variant} {condition} accuracy_pct'})
    return outside


# ---------------------------------------------------------------------------- method facts from the prose protocol
def method_facts(prose):
    m = re.search(r'(\d+) participants, (\d+) blocks, (\d+) targets from ([\d.]+) to ([\d.]+) Hz: ([\d,]+) trials', prose)
    require(m, 'the protocol does not state the cohort')
    people, blocks, targets = int(m[1]), int(m[2]), int(m[3])
    lo_hz, hi_hz, trials = float(m[4]), float(m[5]), int(m[6].replace(',', ''))
    w = re.search(r'0–(\d+) s after onset \(samples (\d+):(\d+)\)', prose)
    require(w, 'the protocol does not state the window')
    window_s, a, b = int(w[1]), int(w[2]), int(w[3])
    require((b - a) % window_s == 0, 'the window is not a whole number of samples per second')
    stated(prose, 'The secondary window is the first second.', 'window')
    stated(prose, f'40-way classification over all 40 frequencies, chance 2.5%', 'task')
    d = re.search(r"\*\*Decoding set:\*\* the site's eight posterior sites, ([A-Z0-9, ]+)\.", prose)
    require(d, 'the protocol does not state the decoding sites')
    sites = [s.strip() for s in d[1].split(',')]
    require(len(sites) == 8, 'eight decoding sites')
    rot = {}
    for key, pat in (('forward', r'\*\*Forward:\*\* one row \(POZ to PZ, ([\d.]+)°\)\. The eight sites move a mean of ([\d.]+) cm\.'),
                     ('sideways', r'\*\*Sideways:\*\* one column \(OZ to O1 or O2 azimuth, ([\d.]+)°\)\. The eight sites move a mean of ([\d.]+) cm\.')):
        r = re.search(pat, prose)
        require(r, f'the protocol does not state the {key} rotation')
        rot[key] = (float(r[1]), float(r[2]))
    maps = {}
    for line in prose.splitlines():
        r = re.fullmatch(r'\| (NB-(?:FORWARD|LEFT|RIGHT)-1) \| ([A-Z0-9, ]+) \| ([\d.]+)–([\d.]+) cm \(mean ([\d.]+)\) \| ≤ ([\d.]+) cm \|', line)
        if r:
            maps[r[1]] = {'reads': [s.strip() for s in r[2].split(',')], 'min': float(r[3]), 'max': float(r[4]),
                          'mean': float(r[5]), 'off': float(r[6])}
    require(sorted(maps) == sorted(MAPS), 'the protocol does not state the three neighbour maps')
    stated(prose, 'Reads (in PO5, PO3, POZ, PO4, PO6, O1, OZ, O2 order)', 'map order')
    stated(prose, ', '.join(sites), 'map order')
    stated(prose, 'NB-FORWARD-1 keeps 3 of the 8 original sites (PO3, POZ, PO4).', 'forward kept')
    stated(prose, 'NB-LEFT-1 keeps 6 and swaps PO4 and PO6 for P5 and PO7.', 'left kept')
    stated(prose, 'NB-RIGHT-1 keeps 6 and swaps PO3 and PO5 for P6 and PO8.', 'right kept')
    stated(prose, 'So directions are not compared through the NB maps', 'directions')
    stated(prose, 'Perrin spherical splines (order 4, 50 Legendre terms, exact interpolation) from the 60 cap sites with coordinates.', 'spline')
    stated(prose, 'The rotation is set so the eight sites move a mean of 1, 2 or 3 cm in each direction.', 'doses')
    for dec, phrases in DECODER_FACTS.items():
        for p in phrases:
            stated(prose, p, f'decoder {dec}')
    stated(prose, '**Deployed:** fitted on the original montage and tested on the shifted one', 'deployed')
    stated(prose, '**Recalibrated:** fitted and tested on the shifted montage.', 'recalibrated')
    stated(prose, 'Percentile bootstrap over participants, 100,000 draws, seed 20261104, with the same draws for every contrast.', 'bootstrap')
    stated(prose, 'They are conditional on the fitted models', 'conditional')
    stated(prose, 'Bonferroni-adjusted intervals (99.583%)', 'primary level')
    stated(prose, '**Secondary contrasts (132):** nominal 95%, with no familywise claim.', 'secondary')
    stated(prose, 'An interval wholly below zero is "lower", wholly above is "higher", and otherwise "unresolved".', 'direction')
    stated(prose, 'An interval inside ±2 pp may be called "within two points".', 'band')
    stated(prose, 'Counts of people losing or gaining 10 pp or more are descriptive.', 'counts')
    stated(prose, 'above 8× the person\'s median channel', 'channel check')
    stated(prose, '(`Bingchuan/BETA`, revision `d4290c0`, CC BY 4.0)', 'source')
    return {'people': people, 'blocks': blocks, 'targets': targets, 'hz': [lo_hz, hi_hz], 'trials': trials,
            'window_s': window_s, 'sampling_hz': (b - a) // window_s, 'sites': sites, 'rotation': rot, 'maps': maps}


# ---------------------------------------------------------------------------- the build
def contrast_parts(cid):
    parts = cid.split('/')
    fam = parts[0]
    require(fam in FAMILIES, f'{cid}: an unknown contrast family')
    out = {'family': fam}
    if fam == 'S7-did':
        first, second = parts[1].split('-vs-')
        out['pair'] = [first, second]
        out['condition'] = parts[2]
    elif fam in NO_SHIFT:
        require(len(parts) == 2, f'{cid}: a no-shift diagnostic has no condition part')
        out['decoder'], out['condition'] = parts[1], NO_SHIFT[fam]
    else:
        require(len(parts) == 3, f'{cid}: decoder and condition expected')
        out['decoder'], out['condition'] = parts[1], parts[2]
    out['window_s'] = 1 if fam.startswith('S6') else 2
    return out


def check_contrast_definitions(agg):
    """Every contrast mean is the difference of the aggregate's arm means its family names (to 1e-9). Returns each
    difference used as (family, first arm, second arm), so the arms outside the payload can be traced to the contrasts
    that carry them."""
    arm = {(a['method'], a['variant'], a['condition'], a['window']): a['accuracy_pct'] for a in agg['arms']}
    pairs = []

    def diff(fam, first, second):
        for k in (first, second):
            require(k in arm, f'no arm {k}')
        pairs.append((fam, first, second))
        return arm[first] - arm[second]

    for c in agg['contrasts']:
        p, mean = contrast_parts(c['id']), c['mean_pp']
        fam, w = p['family'], 250 if p['family'].startswith('S6') else 500
        m, cond = p.get('decoder'), p['condition']
        if fam in ('P', 'S1-drop', 'S6-1s-drop'):
            want = diff(fam, (m, 'deployed', cond, w), (m, 'deployed', 'ORIG', w))
        elif fam in ('S2-mismatch', 'S6-1s-mismatch'):
            want = diff(fam, (m, 'deployed', cond, w), (m, 'recalibrated', cond, w))
        elif fam == 'S3-refit-loss':
            want = diff(fam, (m, 'recalibrated', cond, w), (m, 'deployed', 'ORIG', w))
        elif fam == 'S4-spline':
            direction, dose = re.fullmatch(r'(FORWARD|LEFT|RIGHT)-(\d)cm', cond).groups()
            want = diff(fam, (m, 'deployed', f'SPL-{direction}-{dose}', w), (m, 'deployed', 'ORIG', w))
        elif fam in NO_SHIFT:
            want = diff(fam, (m, 'deployed', NO_SHIFT[fam], w), (m, 'deployed', 'ORIG', w))
        elif fam == 'S5-step-vs-nb':
            want = diff(fam, (m, 'deployed', f'SPL-{cond}-STEP', w), (m, 'deployed', f'NB-{cond}-1', w))
        else:   # S7-did
            a, b = p['pair']
            want = (diff(fam, (a, 'deployed', cond, w), (a, 'deployed', 'ORIG', w))
                    - diff(fam, (b, 'deployed', cond, w), (b, 'deployed', 'ORIG', w)))
        close(mean, want, f'{c["id"]}: mean against its arms')
        lo, hi = c['interval_pp']
        require(lo <= mean <= hi, f'{c["id"]}: the mean lies outside its interval')
        direction = 'lower' if hi < 0 else 'higher' if lo > 0 else 'unresolved'
        require(c['direction'] == direction, f'{c["id"]}: direction {c["direction"]} against its interval')
        require(c['within_practical_band'] == (lo >= -2 and hi <= 2), f'{c["id"]}: practical-band flag')
        require(abs(lo) != 2 and abs(hi) != 2, f'{c["id"]}: a bound on the band edge')
        require(c['role'] == ('primary' if p['family'] == 'P' else 'secondary'), f'{c["id"]}: role')
        require(c['interval_level'] == (agg['contrasts'][0]['interval_level'] if p['family'] == 'P' else 0.95),
                f'{c["id"]}: interval level')
    return pairs


def trace_arms_outside(agg, wanted, pairs):
    """The not_published item on arm levels, checked: the arms outside the payload are exactly the spline arms (2 s) and
    the shifted 1-s arms, and each enters only through a contrast minus the original cap, minus the neighbour map at the
    same angle (the spline steps), or as 1-s eTRCA deployed minus recalibrated."""
    outside = {(a['method'], a['variant'], a['condition'], a['window']) for a in agg['arms']} - set(wanted)
    require(outside == {k for k in outside if (k[3] == 500 and k[1] == 'deployed' and k[2].startswith('SPL-'))
                        or (k[3] == 250 and k[2] in MAPS)}, 'an arm outside the payload is neither spline nor shifted 1-s')
    for k in sorted(outside):
        m, variant, cond, w = k
        uses = [(f, a, b) for f, a, b in pairs if k in (a, b)]
        require(uses, f'{k}: an arm outside the payload enters no contrast')
        for f, a, b in uses:
            if cond.endswith('-STEP'):
                ok = a == k and b == (m, 'deployed', f'NB-{cond[4:-5]}-1', 500)
            elif cond.startswith('SPL-'):
                ok = a == k and b == (m, 'deployed', 'ORIG', 500)
            elif variant == 'deployed':
                ok = a == k and b in ((m, 'deployed', 'ORIG', 250), (m, 'recalibrated', cond, 250))
            else:
                ok = m == 'etrca' and b == k and a == (m, 'deployed', cond, 250)
            require(ok, f'{k}: enters {f} otherwise than not_published states')
    return len(outside)


def build(manifest_bytes):
    manifest = json.loads(manifest_bytes)
    docs = load(manifest)
    return assemble(manifest, docs, manifest_bytes)


def assemble(manifest, docs, manifest_bytes):
    require(manifest['release_id'] == RELEASE_ID and manifest['payload']['schema_version'] == SCHEMA
            and manifest['payload']['file'] == FILE, 'the manifest names another release')
    owner_decisions(manifest, docs)
    agg, pca, chk, prose = docs['aggregate'], docs['personCountAudit'], docs['interpretationCheck'], docs['protocolProse']
    freeze, e1, mvp = docs['executionFreeze'], docs['e1Aggregate'], docs['mvp']
    rec = manifest['records']
    facts = method_facts(prose)

    # ---- identity and order of work
    require(agg['protocol_sha256'] == manifest['protocol_identity']['sha256'] == freeze['files_sha256']['protocol.json'],
            'the aggregate, the freeze and the manifest name different protocols')
    require(agg['analysis_sha256'] == freeze['files_sha256']['analyze.py'], 'the aggregate came from unfrozen analysis code')
    require(freeze['bridges']['status'] == 'all passed before any shifted score', 'the bridges did not pass first')
    require(freeze['frozen_at_utc'] < pca['run_at_utc'], 'the freeze does not precede the audit')
    read = [v for k, v in pca.items() if k.startswith('files_read_on_') and k.endswith('_sha256')]
    require(pca['verdict'] == 'PASS' and len(read) == 1
            and read[0].get('analysis/aggregate.json') == rec['aggregate']['sha256'],
            'the person-count audit did not pass on the pinned aggregate')
    m = re.fullmatch(r'(\d+) of (\d+)', pca['checks_passed'])
    require(m and m[1] == m[2], 'the person-count audit has failed checks')
    audit_checks = int(m[1])
    require(pca['prediction_files_match_aggregate_pins'] is True, 'the audit read other prediction files')
    ins = chk['inputs_sha256']
    require(ins['aggregate.json'] == rec['aggregate']['sha256'] and ins['execution-freeze.json'] == rec['executionFreeze']['sha256']
            and ins['protocol.json (source; = protocol_sha256)'] == agg['protocol_sha256']
            and ins['Electrode Shift Experiment Protocol.md (source)'] == rec['protocolProse']['source_sha256'],
            'the interpretation check read other records')
    require(chk['verdict'].startswith('Supports publication as a section on /topics/fewer-electrodes/'),
            'the interpretation check does not support this section')
    require('10 of 12 lower; CCA and FBCCA to the right unresolved' in chk['what_is_primary']['outcome'],
            'the interpretation check states another primary outcome')

    # ---- cohort
    people = agg['participants']
    require(whole(people) and people == facts['people'] == 70, 'the cohort is not the 70 BETA people')
    require(facts['blocks'] * facts['targets'] * people == facts['trials'], 'blocks × targets × people ≠ trials')
    require(agg['chance_pct'] == 100 / facts['targets'], 'chance is not one in the number of targets')
    require(facts['sampling_hz'] == 250 and facts['window_s'] == 2, 'the window is not 2 s at 250 Hz')
    require(sorted(SAMPLES) == [250, 500] and all(k == v * facts['sampling_hz'] for k, v in SAMPLES.items()),
            'window samples')
    ties = Ties()

    # ---- arms: 24 deployed 2-s (original and three maps), 12 recalibrated 2-s, 3 deployed 1-s original
    by_key = {}
    for a in agg['arms']:
        k = (a['method'], a['variant'], a['condition'], a['window'])
        require(k not in by_key, f'duplicate arm {k}')
        by_key[k] = a
    wanted = ([(m, 'deployed', c, 500) for m in METHODS for c in ('ORIG',) + MAPS]
              + [(m, 'recalibrated', c, 500) for m in TRAINED for c in MAPS]
              + [(m, 'deployed', 'ORIG', 250) for m in ONE_SECOND])
    require(len(wanted) == 39, 'thirty-nine arms')
    arms = []
    for k in wanted:
        a = by_key[k]
        lab = f'arm {k[0]} {k[1]} {k[2]} {SAMPLES[k[3]]}s'
        lo, hi = a['interval95_pct']
        require(lo <= a['accuracy_pct'] <= hi, f'{lab}: accuracy outside its interval')
        arms.append({'method': k[0], 'variant': k[1], 'condition': k[2], 'window_s': SAMPLES[k[3]],
                     'accuracy_pct': ties.settle(a['accuracy_pct'], 'pct', f'{lab} accuracy_pct'),
                     'interval95_pct': [ties.settle(lo, 'pct', f'{lab} interval95_pct lower'),
                                        ties.settle(hi, 'pct', f'{lab} interval95_pct upper')]})

    # ---- contrasts: all 144, in the aggregate's order
    trace_arms_outside(agg, wanted, check_contrast_definitions(agg))
    require(len(agg['contrasts']) == 144 and len({c['id'] for c in agg['contrasts']}) == 144, 'all 144 contrasts')
    primary = [c for c in agg['contrasts'] if c['role'] == 'primary']
    require(len(primary) == agg['primary_family_size'] == 12, 'twelve primary contrasts')
    level = primary[0]['interval_level']
    require(all(c['interval_level'] == level and c['family_size'] == 12 for c in primary)
            and abs(level - (1 - 0.05 / 12)) < 1e-15, 'the primary level is not Bonferroni over the twelve')
    require({(contrast_parts(c['id'])['decoder'], contrast_parts(c['id'])['condition']) for c in primary}
            == {(d, c) for d in PRIMARY_DECODERS for c in MAPS}, 'the primary family is not the four decoders × three maps')
    contrasts = []
    for c in agg['contrasts']:
        p = contrast_parts(c['id'])
        lo, hi = c['interval_pp']
        row = {'id': c['id'], 'role': c['role'], **p, 'interval_level': c['interval_level'],
               'mean_pp': ties.settle(c['mean_pp'], 'mean', f'{c["id"]} mean_pp'),
               'interval_pp': [ties.settle(lo, 'lower', f'{c["id"]} interval_pp lower'),
                               ties.settle(hi, 'upper', f'{c["id"]} interval_pp upper')],
               'direction': c['direction'], 'within_practical_band': c['within_practical_band']}
        contrasts.append(row)

    # ---- people counts from the person-count audit (exact; the aggregate's float fields stay behind)
    audited = pca['contrasts']
    s1 = [c['id'] for c in agg['contrasts'] if c['id'].startswith('S1-drop/')]
    s4 = [c['id'] for c in agg['contrasts'] if re.fullmatch(r'S4-spline/\w+/(?:FORWARD|LEFT|RIGHT)-1cm', c['id'])]
    require(len(s1) == 6 and len(s4) == 18 and set(audited) == {c['id'] for c in primary} | set(s1) | set(s4),
            'the audit covers another set of contrasts')
    agg_by_id = {c['id']: c for c in agg['contrasts']}

    def counted(cid):
        a = audited[cid]
        down, up = a['people_down_10pp_or_more_exact'], a['people_up_10pp_or_more_exact']
        require(whole(down) and whole(up) and 0 <= down + up <= people, f'{cid}: counts')
        require(a['aggregate_float_field_down_up'] == [agg_by_id[cid]['people_down_10pp_or_more'],
                                                       agg_by_id[cid]['people_up_10pp_or_more']],
                f'{cid}: the audit read another aggregate')
        close(a['mean_pp'], agg_by_id[cid]['mean_pp'], f'{cid}: audited mean', 1e-12)
        require(all(v is True for v in a['checks'].values()), f'{cid}: an audit check failed')
        return {'losing_10pp_or_more_exact': ties.count(down, f'{cid} losing'),
                'gaining_10pp_or_more_exact': ties.count(up, f'{cid} gaining')}

    by_decoder = pca['results']['primary_people_down_10pp_or_more_of_70']
    for c in primary:
        p = contrast_parts(c['id'])
        word = p['condition'].split('-')[1].lower()
        require(by_decoder[p['decoder']][word] == audited[c['id']]['people_down_10pp_or_more_exact'],
                f'{c["id"]}: the audit\'s summary and its row differ')
    people_counts = {
        'of': ties.count(people, 'people_counts.of'), 'descriptive': True, 'prespecified': True,
        'audited_by': 'person-count audit', 'rule': None,
        'threshold_pp': 10, 'threshold_trials': 16, 'trials_per_person': 160, 'eegnet_threshold_trials': 48,
        'eegnet_trials_per_person': 480,
        'primary': {c['id']: counted(c['id']) for c in primary},
        'secondary_descriptive': {cid: counted(cid) for cid in s1 + s4},
    }
    require(people_counts['threshold_trials'] * 10 == people_counts['trials_per_person']
            and people_counts['eegnet_threshold_trials'] * 10 == people_counts['eegnet_trials_per_person']
            and facts['blocks'] * facts['targets'] == people_counts['trials_per_person']
            and people_counts['eegnet_trials_per_person'] == 3 * people_counts['trials_per_person'], 'the count rule')
    stated(prose, 'EEGNet is averaged over its three seeds first', 'three EEGNet seeds')
    require(f'10*D <= -n with D the per-person difference in correct trials and n = {people_counts["trials_per_person"]} '
            f'({people_counts["eegnet_trials_per_person"]} for EEGNet)' in pca['method']['count_rule']
            and people_counts['threshold_pp'] == 10, 'the person-count audit applied another rule')
    people_counts['rule'] = COUNT_RULE.format(**people_counts)

    # ---- sensitivity: the audited summary; the 67-person analysis itself stays behind
    cs = pca['results']['channel_check_sensitivity']
    require(cs['flagged_people'] == 3 and cs['people_in_sensitivity_analysis'] == people - 3 == 67
            and cs['flag_set_equals_the_protocol_set'] is True and cs['all_12_primary_means_keep_their_sign'] is True
            and cs['sensitivity_means_equal_aggregate'] is True, 'the channel-check sensitivity did not hold')
    shifts = []
    for c in primary:
        s = c['sensitivity_without_flagged']
        require(s['participants'] == 67 and (s['mean_pp'] < 0) == (c['mean_pp'] < 0), f'{c["id"]}: sensitivity sign')
        shifts.append(abs(s['mean_pp'] - c['mean_pp']))
    close(max(shifts), cs['max_abs_shift_of_the_12_primary_means_pp'], 'largest primary shift', 1e-12)
    max_shift = cs['max_abs_shift_of_the_12_primary_means_pp']
    require(sr.site(max_shift, 'num1') == '1.1', 'the sensitivity shift prints at most 1.1')
    sensitivity = {'rule': SENSITIVITY_RULE, 'people_flagged': ties.count(cs['flagged_people'], 'sensitivity.people_flagged'),
                   'people': ties.count(cs['people_in_sensitivity_analysis'], 'sensitivity.people'),
                   'max_abs_shift_of_primary_means_pp': ties.settle(max_shift, 'shift', 'sensitivity max shift'),
                   'primary_means_keep_sign': True}

    # ---- bridges (mvp.json) and the core-protocol filter-bank CCA (E1)
    track = next(t for t in mvp['tracks'] if t['id'] == 'beta-8ch')
    row = {r['id']: r for r in track['rows']}
    orig = {m: by_key[(m, 'deployed', 'ORIG', 500)]['accuracy_pct'] for m in METHODS}
    bridges = {}
    for key, rid in (('cca', 'cca'), ('ridge', 'spectral-ridge'), ('cbramod', 'cbramod')):
        require(orig[key] == row[rid]['y'], f'{key}: the original cap does not reproduce its published cell exactly')
        o = ties.settle(orig[key], 'pct', f'bridges.{key}.original_pct')
        pub = ties.settle(row[rid]['y'], 'pct', f'bridges.{key}.published_pct')
        require(o == orig[key] and pub == row[rid]['y'], f'{key}: a bridge value moved in rounding')
        bridges[key] = {'original_pct': o, 'published_pct': pub, 'equal': True}
    three, one = orig['eegnet'], row['eegnet']['y']
    require(abs(three - one) < 0.23 and 'MPS' in track['backend'], 'EEGNet is not within 0.23 points of its cell')
    bridges['eegnet'] = {'three_seed_mean_pct': ties.settle(three, 'pct', 'bridges.eegnet.three_seed_mean_pct'),
                         'published_one_seed_pct': ties.settle(one, 'pct', 'bridges.eegnet.published_one_seed_pct'),
                         'published_device': 'another device'}
    e1_fbcca = e1['protocols']['beta-8ch']['fbcca']['mean_balanced_accuracy_pct']
    require(e1_fbcca == orig['fbcca'] == 79.08928571428571 and e1['people'] == people,
            'the core protocol’s filter-bank CCA mean is not the original-cap arm')
    bridges['fbcca_original_pct'] = ties.settle(orig['fbcca'], 'pct', 'bridges.fbcca_original_pct')
    require(bridges['fbcca_original_pct'] == e1_fbcca, 'the filter-bank CCA bridge moved in rounding')

    # ---- maps, rotation, spline
    neighbour_maps = []
    for mid in MAPS:
        mp = facts['maps'][mid]
        kept = [s for s in facts['sites'] if s in mp['reads']]
        entry = {'id': mid, 'shift': SHIFT_WORDS[mid], 'reads': mp['reads'], 'sites_kept': ties.count(len(kept), f'{mid} kept'),
                 'kept': kept, 'swapped_in': [s for s in mp['reads'] if s not in facts['sites']],
                 'swapped_out': [s for s in facts['sites'] if s not in mp['reads']],
                 'read_site_displacement_cm': {k: ties.settle(mp[k], 'cm', f'{mid} displacement {k}')
                                               for k in ('min', 'max', 'mean')},
                 'max_off_rotation_cm': ties.settle(mp['off'], 'cm', f'{mid} off rotation')}
        neighbour_maps.append(entry)
    require([m['sites_kept'] for m in neighbour_maps] == [3, 6, 6], 'the maps keep 3, 6 and 6 sites')
    rotation = {k: {'degrees': ties.settle(d, 'deg', f'rotation {k} degrees'),
                    'mean_site_move_cm': ties.settle(cm, 'cm', f'rotation {k} cm')}
                for k, (d, cm) in facts['rotation'].items()}
    spline = {'method': 'Perrin spherical splines, order 4, 50 Legendre terms, exact interpolation from the 60 cap '
                        'sites with coordinates', 'doses_cm': [1, 2, 3]}

    # ---- statistics
    secondary_levels = {c['interval_level'] for c in agg['contrasts'] if c['role'] == 'secondary'}
    require(secondary_levels == {0.95}, 'the secondary level is not a nominal 95%')
    secondary_level = secondary_levels.pop()
    require(agg['bootstrap'] == {'draws': 100000, 'seed': 20261104}, 'the bootstrap is not the protocol’s')
    require(INTERVAL_METHOD == f'participant bootstrap, {agg["bootstrap"]["draws"]:,} draws', 'interval method')
    statistics = {
        'unit': 'participant',
        'bootstrap': {'draws': agg['bootstrap']['draws'], 'seed': agg['bootstrap']['seed'], 'interval': 'percentile',
                      'same_draws_every_contrast': True, 'conditional_on_fitted_models': True},
        'primary': {'family_size': 12, 'interval_level': ties.settle(level, 'level', 'primary level'),
                    'correction': 'Bonferroni over the 12'},
        'secondary': {'contrasts': 132, 'interval_level': ties.settle(secondary_level, 'level', 'secondary level'),
                      'familywise_claim': False},
        'practical_band_pp': ties.settle(2.0, 'band', 'practical band'),
        'direction_rule': 'interval wholly below 0: lower; wholly above: higher; otherwise unresolved',
    }
    require(len(agg['contrasts']) - len(primary) == statistics['secondary']['contrasts'], '132 secondary contrasts')

    # ---- the primary outcome the interpretation check states
    dirs = [c['direction'] for c in primary]
    require(dirs.count('lower') == 10 and dirs.count('unresolved') == 2
            and {c['id'] for c in primary if c['direction'] == 'unresolved'} == {'P/cca/NB-RIGHT-1', 'P/fbcca/NB-RIGHT-1'}
            and not any(c['within_practical_band'] for c in primary), 'the primary outcome changed')

    # ---- rights, caveats, how it was checked
    version = json.loads(track['version'].split(' · ', 1)[1])
    revision = version['mirror']
    require(revision.startswith('d4290c0') and 'Bingchuan/BETA' in track['attribution'], 'the BETA source revision')
    require(track['license'] == 'CC BY 4.0' and row['cbramod']['modelRights'] == 'Code: MIT · Weights: Apache-2.0 (official model card)',
            'the released rights changed')
    rights = {
        'dataset': {'name': 'BETA', 'attribution': track['attribution'], 'license': track['license'],
                    'licenseUrl': track['licenseUrl'], 'consent_use': CONSENT, 'repository': 'Bingchuan/BETA',
                    'revision': revision, 'reused_record': 'the released BETA rights record'},
        'cbramod': {'code': 'MIT', 'weights': 'Apache-2.0 (official model card)', 'distributed': False},
        'methods': METHOD_CREDITS,
    }
    fill = {'fwd_cm': sr.site(neighbour_maps[0]['read_site_displacement_cm']['mean'], 'cm2'),
            'side_cm': sr.site(neighbour_maps[1]['read_site_displacement_cm']['mean'], 'cm2'),
            'fwd_kept': neighbour_maps[0]['sites_kept'], 'side_kept': neighbour_maps[1]['sites_kept'],
            'targets': facts['targets']}
    require(neighbour_maps[1]['read_site_displacement_cm'] == neighbour_maps[2]['read_site_displacement_cm']
            and neighbour_maps[1]['sites_kept'] == neighbour_maps[2]['sites_kept'], 'the two sideways maps differ')
    caveats = [{'id': i, 'text': t.format(**fill)} for i, t in CAVEATS]
    recomputed = pca['results']['primary_intervals']
    require(recomputed['reproduced_by_the_informational_scheme'] is True and recomputed['max_abs_diff_pp'] < 1e-12,
            'the audit did not reproduce the primary intervals')
    # One audit (the person-count audit) stands behind the audit item: what its text says, the record states.
    require('does not import or copy the study code' in pca['independence']
            and 'opened files read-only and wrote nothing' in pca['read_only']
            and f'Per-person accuracy over {people_counts["trials_per_person"]} trials' in pca['method']['unit']
            and 'sealed scores' in pca['method']['unit']
            and 'by the protocol rule' in pca['method']['channel_check'],
            'the person-count audit does not state what the audit item says')
    # The interpretation check: a reader outside the study, before the release date.
    require('Did not design, run or audit' in chk['reviewer'] and chk['reviewed_at'] < manifest['release_date']
            and chk['claims'] and all('verdict' in c for c in chk['claims']),
            'the interpretation check is not an outside reading made before publication')
    how_checked = [
        {'id': 'prespecified', 'state': 'pass',
         'text': 'The decoders, shifts, windows and contrasts were prespecified and independently reviewed before any '
                 'shifted score existed.'},
        {'id': 'freeze', 'state': 'pass',
         'text': 'The protocol, the spatial operators and every code file were frozen by SHA-256 before the shifted runs, '
                 'and the bridges to the published cells passed first.'},
        {'id': 'audit', 'state': 'pass',
         'text': 'A read-only independent audit recomputed from the sealed predictions every person’s accuracy, the '
                 f'twelve primary intervals and the counts of people losing or gaining {people_counts["threshold_pp"]} '
                 'points or more (in whole trials), and repeated the channel check.',
         'max_abs_interval_difference_pp': recomputed['max_abs_diff_pp'],
         'checks_passed': audit_checks, 'checks': audit_checks},
        {'id': 'interpretation', 'state': 'pass',
         'text': 'An independent reader who had no part in the study checked the interpretation of the results against '
                 'the records before publication.'},
    ]

    rounding = sr.rounding_block(ties.ties)
    outside = confirm_known_ties(ties.ties, agg)
    require([o['value'] for o in outside] == [o['value'] for o in manifest['rounding']['known_ties_outside_payload']]
            and all(o == {k: m[k] for k in ('value', 'fmt', 'prints', 'leaf')}
                    for o, m in zip(outside, manifest['rounding']['known_ties_outside_payload'])),
            'the manifest names other known ties outside the payload')
    require(manifest['interval_method'] == INTERVAL_METHOD, 'the manifest names another interval method')

    payload = {
        'schema_version': SCHEMA,
        'release_id': manifest['release_id'],
        'generated_at': manifest['release_date'],
        'status': 'aggregate_preview',
        'question': 'What if the cap sits one electrode off?',
        'placement': {'page': '/topics/fewer-electrodes/', 'section': 'cap-shift', 'after': 'v9-montage',
                      'before': 'methods-and-limits', 'leaderboard': False, 'core_matrix': False,
                      'dataset_page': False, 'new_dataset_count': 0, 'new_model_count': 0,
                      'transfer_map': {'row': 'sensor', 'state': 'measured', 'key': 'sensor:cap-shift',
                                       'comparison': False, 'with': None}},
        'metric_units': {
            'accuracy_pct': ACCURACY_UNIT.format(**people_counts),
            'mean_pp': 'percentage points, shifted minus original, paired by person'},
        'interval_method': INTERVAL_METHOD,
        'cohort': {'dataset': 'BETA', 'people': ties.count(people, 'cohort.people'), 'blocks': facts['blocks'],
                   'trials_per_person': facts['blocks'] * facts['targets'], 'trials': ties.count(facts['trials'], 'trials'),
                   'targets': facts['targets'], 'frequency_range_hz': facts['hz'],
                   'chance_pct': ties.settle(agg['chance_pct'], 'pct', 'cohort.chance_pct'),
                   'window_s': facts['window_s'], 'secondary_window_s': 1, 'sampling_hz': facts['sampling_hz'],
                   'decoding_sites': facts['sites']},
        'decoders': DECODERS,
        'variants': VARIANTS,
        'neighbour_maps': neighbour_maps,
        'rotation': rotation,
        'spline': spline,
        'statistics': statistics,
        'contrast_families': FAMILIES,
        'arms': arms,
        'contrasts': contrasts,
        'people_counts': people_counts,
        'sensitivity': sensitivity,
        'bridges': bridges,
        'rights': rights,
        'caveats': caveats,
        'how_checked': how_checked,
        'not_published': NOT_PUBLISHED,
        'release_record': {
            'date': manifest['release_date'], 'decision': 'D38',
            'rights': ('BETA keeps its released record: CC BY 4.0, cohort aggregates only, with participant consent '
                       'described for noncommercial scientific research. CBraMod: code MIT, weights Apache-2.0 as its '
                       'official model card states; no weights are distributed. Ensemble TRCA is credited to Nakanishi '
                       'et al. 2018 and filter-bank CCA to Chen et al. 2015.')},
        'rounding': rounding,
        'provenance': {
            'manifest_sha256': sha(manifest_bytes),
            'sources': {'aggregate': rec['aggregate']['sha256'], 'audit_receipt': rec['auditReceipt']['sha256'],
                               'person_count_audit': rec['personCountAudit']['sha256'],
                               'interpretation_check': rec['interpretationCheck']['sha256'],
                               'protocol_prose': rec['protocolProse']['sha256'],
                               'execution_freeze': rec['executionFreeze']['sha256'],
                               'core_protocol_fbcca': rec['e1Aggregate']['sha256']},
            'protocol_sha256': agg['protocol_sha256'],
            'released_files_unchanged': ['mvp.json'],
        },
    }
    refuse(payload)
    return payload


def refuse(payload):
    """Keys, values and text that never leave the records."""
    for trail, k in keys(payload):
        require(k not in REFUSED_KEYS, f'refused key {trail}')
        if k in COUNT_KEYS:
            continue
        require(not any(f in k.lower() for f in REFUSED_KEY_FRAGMENTS), f'refused key {trail}')
    for trail, s in strings(payload):
        if trail in ANCHORS:   # page anchors such as 'v9-montage' name a section, not a version
            require(re.fullmatch(r'/[\w/-]*/|[a-z0-9-]+', s), f'{trail}: not an anchor')
            s = ''
        s = FIGSHARE_VERSION.sub('Figshare record', s)   # a dataset record's version, as the released attribution states
        for name, rx in (('private path', LOCAL_ROOTS), ('host or refused text', REFUSED_TEXT),
                         ('conference or submission', SUBMISSION), ('version label', VERSION_LABEL),
                         ('update word', UPDATE_WORDS), ('wording the interpretation check refused', REVIEW_FIXES),
                         ('ranking word', RANKING), ('workstation', WORKSTATION)):
            require(not rx.search(s), f'{trail}: {name}')
        require(not (FLAG_TEXT.search(s) and PERSON_NUMBER.search(s)), f'{trail}: a number beside flag or exclusion text')
        require(not re.search(r'[\u3400-\u9fff]', s), f'{trail}: Han characters belong to the site’s Chinese map')

    def walk(v, trail='$', near_flag=False, key=None):
        if isinstance(v, dict):
            flagged = near_flag or any(FLAG_TEXT.search(str(k)) or (isinstance(x, str) and FLAG_TEXT.search(x))
                                       for k, x in v.items())
            for k, x in v.items():
                walk(x, f'{trail}.{k}', flagged, k)
        elif isinstance(v, list):
            require(not (near_flag and any(whole(x) for x in v)), f'{trail}: a list of numbers beside flag text')
            for i, x in enumerate(v):
                walk(x, f'{trail}[{i}]', near_flag, key)
        elif whole(v):
            require(not near_flag or key in FLAG_COUNT_KEYS, f'{trail}: a number beside flag or exclusion text')
        elif isinstance(v, float):
            require(math.isfinite(v), f'{trail}: not finite')
    walk(payload)
    require(not scan_json(payload), f'refused token: {scan_json(payload)[:3]}')
    validate_public(payload)


# ---------------------------------------------------------------------------- outputs
def inputs_available():
    """Whether the pinned records (or their read-only copies) are on this machine. They are local: a clone checks the
    served file against the committed export audit's hash; only the maintainer's checkout re-derives it."""
    manifest = json.loads(MANIFEST.read_bytes())
    return all((PROJECT / r['path']).exists() or (PROJECT / r['copy']).exists() for r in manifest['records'].values()) \
        and (PROJECT / manifest['owner_decisions']['path']).exists()


def serialized_export():
    return (json.dumps(build(MANIFEST.read_bytes()), indent=2, ensure_ascii=False) + '\n').encode()


def export():
    data = serialized_export()
    for out in OUTPUTS:
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(data)
    return {'release_id': RELEASE_ID, 'export_sha256': sha(data), 'files': [str(o.relative_to(PROJECT)) for o in OUTPUTS]}


if __name__ == '__main__':
    print(json.dumps(export(), indent=2, ensure_ascii=False))
