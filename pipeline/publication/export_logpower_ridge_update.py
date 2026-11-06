"""Release the log band-power ridge (5 bands, visible channels), aggregate-only, beside the Spectral ridge row of seven
core protocols.

The comparator takes five log band powers (1–4, 4–8, 8–13, 13–30 and 30–45 Hz) per channel on every recorded channel of
the protocol, from one Hann periodogram of each published window after removing each channel's window mean and a
per-window robust amplitude scaling, and reads them with the core ridge head (alpha 100) on the published windows and
participant-held-out folds. On each of the seven core protocols that have a Spectral ridge row it is set beside two
published rows on the same people: the Spectral ridge row (P1, primary) and one named frozen-encoder row (S1). It stays
beside the matrix (owner decision D51): mvp.json, experiments.json and every earlier payload keep their bytes.

Its own publication boundary. Every figure is read from a file the release manifest pins by SHA-256:
- the research records (protocol, inputs, freeze, aggregate, seal, audit, both pre-execution rounds, interpretation
  check, the two handoffs) are read only from their read-only copies under
  research/publication_review_20261106/inputs/logpower-ridge/, each checked against the original and the pin (D59);
- the comparator cells, intervals, macro F1 and the P1 and S1 contrasts from the audited aggregate (102 of 102 checks);
- the Spectral ridge and comparison-row values checked equal to mvp.json, foundation-models-update.json and
  eegpt-core-update.json; SingLEM (mi-rest), REVE Large (arithmetic-rest) and ST-EEGFormer Large (sleep-scalp) are stored
  equal to their served leaves of foundation-models-update.json (G4);
- the selection and its candidate count recomputed from the three payloads under the protocol's own rule; readings
  recomputed from the intervals; chance flags by the core rule (protocols.ts);
- owner decisions quoted from the neutral copy research/publication_review_20261106/owner-decisions.json by key and
  text; the local round file is informational only and no hash of it is compared.

Rounding (M1): percent and percentage-point blocks are 100 × the proportion rounded to 12 decimals, and every printed leaf
passes through site_rounding.store(); the payload carries rounding {rule, helper_sha256, ties}.

What this export refuses, by key, by value and by text: arms B and C, the S2 and D1 contrasts (except the beta-4ch D1
figures inside the approved methods line), validity-gate fractions, bridge receipts, run facts, code hashes, per-person,
per-fold, per-window, per-seed, feature and prediction fields; private paths, host and user names (read at run time from
the pinned records, never spelled here); any name of the pilot panel that shares this comparator or of the checkpoints
the selection rule excludes; version labels and update markers; the commenter's name and figure; and a claim the
results do not support (ordering words, equivalence words, chance wording on BETA, mechanism words).

    python3 pipeline/publication/export_logpower_ridge_update.py            # write both served copies
    python3 pipeline/publication/export_logpower_ridge_update.py --check    # build and compare; write nothing
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
import shutil
import stat
import sys
from fractions import Fraction
from pathlib import Path

import nsp_guard
import site_rounding
from export_snapshot import validate_public
from ssvep_followups import blocks_cca

PROJECT = Path(__file__).resolve().parents[2]
REVIEW = PROJECT / 'research/publication_review_20261106'
MANIFEST = REVIEW / 'logpower-ridge-release-manifest.json'
EXPORT_AUDIT = REVIEW / 'logpower-ridge-export-audit.json'
INPUTS = REVIEW / 'inputs/logpower-ridge'
OUTPUTS = (PROJECT / 'site/src/data/logpower-ridge-update.json',
           PROJECT / 'site/public/data/logpower-ridge-update.json')
RELEASE_ID = 'logpower-ridge-update-20261106'
SCHEMA = 'bci-report-logpower-ridge-update-v1'
GENERATED_AT = '2026-11-06'
OWNER_COPY = 'research/publication_review_20261106/owner-decisions.json'
RECORD_ROOT = 'research/site_round_20261105/experiments/e8-logpower-ridge/'
COPY_ROOT = 'research/publication_review_20261106/inputs/logpower-ridge/'
QUOTED = ('D38', 'D41', 'D45', 'D46', 'D48', 'D51')
RECORDS = ('protocol', 'inputs', 'freeze', 'aggregate', 'seal', 'audit', 'preExecution', 'interpretation',
           'resultsHandoff', 'runHandoff')
PAYLOADS = {'mvp': 'site/src/data/mvp.json', 'foundationModels': 'site/src/data/foundation-models-update.json',
            'eegptCore': 'site/src/data/eegpt-core-update.json'}

LABEL = 'log band-power ridge (5 bands, visible channels)'           # D41, exact; never shortened
TITLE = 'Log band-power ridge (5 bands, visible channels) beside the Spectral ridge row on seven core protocols'
BETA = ('beta-8ch', 'beta-4ch')
FIVE_FOLD = 'five-fold protocols'
G4 = {'mi-rest': 'singlem', 'arithmetic-rest': 'reve-large', 'sleep-scalp': 'steegformer-large'}
# The protocol's selection rule excludes these checkpoint families (an earlier owner decision); never exported.
EXCLUDED = ('zuna', 'eeg-fm-masking')
SELECTION = {'rule': 'highest-of-specified', 'beta': 'chosen-on-same-folds'}
READINGS = ('above', 'below', 'not separated')
TRIVIAL = {0.0, 0.5, 1.0, 2.0}

S2_LINE = ("Choosing the ridge alpha by the project's train-only rule (from 1, 100 and 10,000) in place of the fixed "
           "alpha 100 gave paired differences whose 95% intervals included zero on all seven protocols.")
D1_BEFORE = ('Computing the same 5 bands on the microvolt windows (250 Hz, no per-window scaling or clipping) in place '
             'of the scaled 200 Hz view gave paired differences whose 95% intervals included zero on six protocols; on '
             'the 4-channel BETA protocol the difference, scaled view minus microvolt view, was')
D1_AFTER = ', a small difference.'
D1_PROTOCOL = 'beta-4ch'

# Beside §2.3, verbatim (the handoff's last not-published bullet names a venue and is never copied).
NOT_PUBLISHED = (
    'Per-window predictions, per-person scores, per-fold values and row identifiers.',
    'Features, fitted scalers and heads, the ridge alpha chosen in each fold, and the inner validation scores.',
    ('The values of two internal checks, a train-selected alpha and a microvolt input view, and their per-protocol '
     'differences: the methods entry prints their two approved summary lines.'),
    'An input view without window-mean removal, which was never scored.',
    'Bridge and validity-gate receipts beyond pass or fail.',
    'Compute, hosts, paths and run times.',
    'The research protocol, aggregate, audit, reviews and handoffs themselves, pinned by SHA-256 in the release manifest.',
)

# The protocol pages' notes (beside §6.1) and the two methods notes (§6.3); EN here, ZH in logpower-ridge-zh.ts. The
# reproduction line keyed to the pilot panel's release switch is the site module's and is never in this payload.
CAVEATS = (
    ('beta-control', 'Run as a broad-band control stated before scoring: 5 broad bands cannot resolve 40 targets 0.2 Hz '
                     'apart.', BETA),
    ('erp-low-band', 'On these 1-second windows the 1–4 Hz band partly carries slow drift within the window and the slow '
                     'ERP itself, as the Spectral ridge row’s lowest bins do.', ('p300-target', 'semantic-target')),
    ('other-chains', 'The band-power rows in the pilot studies panels on this cohort come from their own input chains and '
                     'are read on their own.', ('mi-rest', 'arithmetic-rest')),
    ('recording-order', 'Recording order on this protocol: the limits below ↓', ('arithmetic-rest',)),
    ('sleep-periodogram', 'On sleep staging the 30-second spectrum is one long periodogram; the Spectral ridge row averages '
                          '29 Welch segments of 2 seconds, and the frozen encoders average 15 segments of 2 seconds.',
     'methods'),
    ('fixed-alpha', 'Alpha is fixed at 100, as for every published ridge row; it was not tuned for 5 features per '
                    'channel.', 'methods'),
)
METHODS_ANCHOR = '/methods/#log-band-power-ridge'

# Beside §6.3, the nine rows of the difference table (EN); checked against the protocol's own list below.
DIFFERENCES = (
    ('Resolution', '90 bins of 0.5 Hz per channel (2-second and 30-second windows) or 45 bins of 1 Hz (1-second '
                   'windows)', '5 broad bands per channel'),
    ('Normalisation', 'each channel’s 0.5–45 Hz power sums to 1',
     'one divisor per window, the median channel standard deviation, for all channels'),
    ('Clipping', 'none', '±15 median-channel standard deviations, before the spectrum'),
    ('Estimator', 'Welch with constant detrend: one Hann segment on 2-second and 1-second windows; 29 half-overlapping '
                  '2-second segments averaged on 30-second windows', 'one periodic-Hann periodogram over the whole window'),
    ('Window mean', 'removed per Welch segment', 'removed per window, before the input view'),
    ('Sampling rate', '250 Hz', '200 Hz'),
    ('Range', '0.5–45 Hz inclusive', '1–45 Hz, right-open'),
    ('Transform', 'log of the relative density per bin', 'log of the absolute band integral, in scaled units'),
    ('Head', 'the same scaler, alpha 100, solver, class weighting and folds', 'the same'),
)
# Phrases of the protocol's feature-difference list each table row rests on.
DIFFERENCE_SOURCES = {
    'Resolution': ('5 broad bands versus 45 or 90 narrow bins per channel',),
    'Normalisation': ("each channel's 0.5-45 Hz power sums to 1", 'one divisor per window (median across channels of '
                      'channel standard deviations) applied to all channels'),
    'Clipping': ('arm A clips samples at +/-15 median-channel standard deviations before the spectrum; the published '
                 'row does not clip',),
    'Estimator': ('29 half-overlapping 2 s Hann segments averaged', 'one Hann periodogram over the full window'),
    'Window mean': ('published: per Welch segment; E8: per window before the view',),
    'Sampling rate': ('Sampling rate: published 250 Hz; arm A 200 Hz',),
    'Range': ('Range: published 0.5-45 Hz inclusive; E8 1-45 Hz, right-open',),
    'Transform': ('Transform: published log of a relative density per bin; E8 log of an absolute band integral (arm A '
                  'in scaled units',),
}
BETA_DIFFERENCE = {
    'spectral_ridge': ('SSVEP-specific: log1p of the Hann-windowed projection powers at the 40 target frequencies and 3 '
                       'harmonics, 120 features per channel'),
    'comparator': 'the same 5 broad bands, 5 features per channel',
    'stated_before_scoring': 'a broad-band control: 5 bands cannot resolve 40 targets 0.2 Hz apart',
}
HEAD_DIFFERENCE = 'the same scaler, alpha 100, solver, class weighting and folds as the Spectral ridge row'

# Six datasets under their released records (beside §2.1 rights.data).
RIGHTS_DATA = {
    'mi-rest': ('ds003810', 'CC0-1.0', ('CC0-1.0',)),
    'arithmetic-rest': ('EEGMAT', 'ODC-By 1.0', ('Open Data Commons Attribution License 1.0',)),
    'p300-target': ('ds006593', 'CC0-1.0', ('CC0-1.0',)),
    'semantic-target': ('TMNRED / ds005383', 'CC BY 4.0, the stricter of the CC0 metadata and the CC BY 4.0 '
                        'publication terms', ('CC0', 'stricter applies: CC BY 4.0')),
    'sleep-scalp': ('EESM19 scalp subset', 'CC0-1.0', ('CC0-1.0',)),
    'beta-8ch': ('BETA', 'CC BY 4.0', ('CC BY 4.0',)),
}

# ------------------------------------------------------------------------------------------------- refusals
REFUSED_KEYS = {'run_facts', 'code_sha256', 'bridges', 'bridge_readings', 'validity_gate_fractions', 'internal_only',
                'best_encoder_model', 'pre_execution_review_sha256_at_run', 'clipped_sample_fraction',
                'floor_channel_window_fraction', 'cells', 'B', 'C'}
REFUSED_KEY_FRAGMENTS = ('per_', 'fold', 'seed_', 'prediction', 'feature', 'subject', 'host', 'path', 'machine',
                         'device', 'seconds', 'rss')
# 'per_' as a word start (per_person, per-fold), never inside another word (helper_sha256).
_FRAGMENT = {f: re.compile(r'(?:^|[_\s-])per[_\s-]' if f == 'per_' else re.escape(f)) for f in REFUSED_KEY_FRAGMENTS}
# 'folds' (a count) and the design's "five-fold protocols" are the allowlist's own keys.
FOLD_KEYS = {'folds', FIVE_FOLD}
# Lower-case substrings refused in every string and key. Host, volume and user words are refused through
# blocks_cca.REFUSED_TEXT and the private names read from the records, and the identity tokens the guard holds as
# digests through nsp_guard (NSP scope), so this file spells none of them.
REFUSED_SUBSTRINGS = ('nsp', 'stage a', 'iclr', 'openreview', 'zuna', 'eeg-fm-masking', 'workstation', 'anonymous')
LOCAL_ROOTS = re.compile(r'/(?:Users|home|Volumes|mnt|root|private|media|tmp|srv|opt|var)/|(?:^|[\s(])~/', re.IGNORECASE)
VERSION_LABEL = re.compile(r'(?<![./\w-])v\d+\b')
UPDATE_MARKER = re.compile(r'(?<![\w-])(?:updated?|added|newly)(?![\w.-])|\bnew in\b|\bsince \d', re.IGNORECASE)
COMMENTER = re.compile(r'(?<![\d.,])55(?:\.0+)?\s*(?:%|per ?cent|percent)|\b0\.55\b', re.IGNORECASE)
HAN = re.compile(r'[㐀-鿿豈-﫿]')
# Claim and ordering words: refused wherever they stand (the one exception is the selection value on non-BETA).
STRICT_CLAIMS = re.compile(r'\bbest\b|\bhighest\b|\btop\b|\bwinners?\b|\bleads?\b|\bstrongest\b|\bweakest\b'
                           r'|\bno difference\b|\bat chance\b|\bnear chance\b|\bdelta power\b|\branks?\b|\branked\b'
                           r'|\branking\b', re.IGNORECASE)
# Refused unless the sentence negates them.
NEGATABLE_CLAIMS = re.compile(r'\bbeats?\b|outperform|\bmatch(?:es)?\b|\bequals\b|\bas good as\b'
                              r'|\brecommended baseline\b|\bimproved baseline\b|\bweak\b|\bmis-specified\b',
                              re.IGNORECASE)
NEGATION = re.compile(r"\b(?:not|no|never|nor|neither|without|cannot|none|nothing|outside)\b|n't\b", re.IGNORECASE)
BAND_POWER = re.compile(r'band power', re.IGNORECASE)
VERBATIM_TRAILS = ('$.schema_version', '$.release_id')


# ---------------------------------------------------------------------------- helpers
class ExportRefused(ValueError):
    """A pinned input, a decision or a refusal rule stops the export."""


def require(condition, message):
    if not condition:
        raise ExportRefused(message)


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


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


def keys(value, trail='$'):
    if isinstance(value, dict):
        for k, v in value.items():
            yield f'{trail}.{k}', k
            yield from keys(v, f'{trail}.{k}')
    elif isinstance(value, list):
        for i, v in enumerate(value):
            yield from keys(v, f'{trail}[{i}]')


def numbers(value):
    if isinstance(value, dict):
        for v in value.values():
            yield from numbers(v)
    elif isinstance(value, list):
        for v in value:
            yield from numbers(v)
    elif number(value):
        yield value


def flat(text):
    return re.sub(r'\s+', ' ', text).strip()


def stated(text, phrase, label):
    require(flat(phrase) in flat(text), f'{label}: the pinned record does not state {phrase!r}')


def en_dash(text):
    """Digit-hyphen-digit ranges set as en dashes."""
    return re.sub(r'(?<=\d)-(?=\d)', '–', text)


def pct(x):
    """A proportion as percent, rounded to 12 decimals (the plan's percent blocks)."""
    return round(x * 100, 12)


def short_id(row):
    """'v9:singlem' -> 'singlem'; 'mvp:cbramod' -> 'cbramod'; 'eegpt:eegpt' -> 'eegpt'."""
    require(re.fullmatch(r'(?:v9|mvp|eegpt):[a-z0-9-]+', row) is not None, f'unexpected comparison row id {row!r}')
    return row.split(':', 1)[1]


def reading(lo, hi):
    if lo > 0:
        return 'above'
    if hi < 0:
        return 'below'
    return 'not separated'


def chance_flag(level, lower, chance):
    """protocols.ts: at or below chance when the level is; else interval-reaches when the lower bound is."""
    if Fraction(level) <= Fraction(chance):
        return 'at-or-below'
    if Fraction(lower) <= Fraction(chance):
        return 'interval-reaches'
    return None


# ---------------------------------------------------------------------------- inputs (M33, D59)
def _writable(path: Path) -> bool:
    return bool(path.stat().st_mode & (stat.S_IWUSR | stat.S_IWGRP | stat.S_IWOTH))


def record_copy(ref, label):
    """The record's read-only copy, made once from the original, checked against the original (where it is here) and
    the pin. The export reads only the copy; the original is hashed, never parsed."""
    require(ref['file'].startswith(RECORD_ROOT) and '..' not in ref['file'], f'{label}: not an E8 record')
    require(ref['copy'] == COPY_ROOT + ref['file'][len(RECORD_ROOT):], f'{label}: the copy is not at its place')
    original, copy = PROJECT / ref['file'], PROJECT / ref['copy']
    require(copy.resolve().is_relative_to(INPUTS.resolve()), f'{label}: the copy is outside {COPY_ROOT}')
    if not copy.exists():
        require(original.exists(), f'{label}: neither the record nor its copy is here')
        copy.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(original, copy)
        copy.chmod(copy.stat().st_mode & ~(stat.S_IWUSR | stat.S_IWGRP | stat.S_IWOTH))
    require(not _writable(copy), f'{label}: the copy is writable')
    data = copy.read_bytes()
    require(sha(data) == ref['sha256'], f'{label}: the copy is {sha(data)[:12]}, pinned {ref["sha256"][:12]}')
    if original.exists():
        require(sha(original.read_bytes()) == ref['sha256'], f'{label}: the original record no longer has its pin')
    return data


def published(ref, label):
    require(ref['file'] == PAYLOADS[label], f'{label}: another file than {PAYLOADS[label]}')
    data = (PROJECT / ref['file']).read_bytes()
    require(sha(data) == ref['sha256'], f'{label}: {Path(ref["file"]).name} is {sha(data)[:12]}, pinned {ref["sha256"][:12]}')
    return json.loads(data)


def load(manifest):
    refs = manifest['inputs']['records']
    require(set(refs) == set(RECORDS), 'the manifest pins another set of records')
    docs = {}
    for k in RECORDS:
        data = record_copy(refs[k], k)
        docs[k] = json.loads(data) if refs[k]['file'].endswith('.json') else data.decode('utf-8')
    pay = manifest['inputs']['comparison_payloads']
    require(set(pay) == set(PAYLOADS), 'the manifest pins another set of comparison payloads')
    for k in PAYLOADS:
        docs[k] = published(pay[k], k)
    return docs


def inputs_available():
    """Whether the pinned inputs are on this machine. The records are local-only, so a clone checks the served file
    against the export audit's hash; only the maintainer's checkout re-derives it."""
    manifest = json.loads(MANIFEST.read_bytes())
    refs = manifest['inputs']['records'].values()
    return (PROJECT / OWNER_COPY).exists() and all(
        (PROJECT / r['copy']).exists() or (PROJECT / r['file']).exists() for r in refs)


# ---------------------------------------------------------------------------- decisions
def owner_decisions(manifest):
    """The six quoted decisions, each still the current value at its key of the neutral copy. The local round file is
    named for information only; its hash is never compared (M17)."""
    od = manifest['approval']['ownerDecisions']
    require(od['file'] == OWNER_COPY, 'the manifest quotes another decision file')
    owner = json.loads((PROJECT / OWNER_COPY).read_bytes())
    quoted = od['quoted']
    require(tuple(quoted) == QUOTED, f'the manifest quotes {sorted(quoted)}, not {list(QUOTED)}')
    for k in QUOTED:
        require(owner['decisions'].get(k) == quoted[k], f'owner decision {k} changed')
    local, source = od['local'], owner['source']
    require(set(local) == {'file', 'sha256_when_quoted', 'kept_local', 'informational'}
            and local['kept_local'] is True and local['informational'] is True and local['file'] == source['file']
            and re.fullmatch(r'[0-9a-f]{64}', local['sha256_when_quoted']) is not None,
            'the local decision file is not listed as informational')
    stated(quoted['D41'], f'"{LABEL}"', 'owner decision D41')
    stated(quoted['D51'], 'the log band-power ridge', 'owner decision D51')
    stated(quoted['D51'], 'stays beside the matrix', 'owner decision D51')
    stated(quoted['D38'], 'a five-band log-power ridge comparator runs on the core protocols on CPU', 'owner decision D38')
    return quoted


def private_names(docs):
    """Host and user names the private records use, read from them at run time, never spelled in this file."""
    ag, pr = docs['aggregate'], docs['protocol']
    names = set()
    m = re.match(r'(\S+) \(host (\S+)\)', ag['run_facts']['machine'])
    require(m is not None, 'the run facts no longer name the machine they ran on')
    names |= {m.group(1), m.group(2)}
    for text in (json.dumps(pr['compute']), json.dumps(ag['run_facts'])):
        names |= {u for u in re.findall(r'/home/([^/\s"]+)/', text)}
        names |= {u for u in re.findall(r'/mnt/([^/\s"]+)/', text)}
    return {n for n in names if len(n) >= 3}


# ---------------------------------------------------------------------------- bindings
def bindings(manifest, docs):
    refs = manifest['inputs']['records']
    pin = {k: refs[k]['sha256'] for k in RECORDS}
    pr, ag, fr, se, au, pe, ir = (docs[k] for k in ('protocol', 'aggregate', 'freeze', 'seal', 'audit', 'preExecution',
                                                    'interpretation'))
    # The records bind one another.
    require(ag['protocol_sha256'] == fr['protocol_sha256'] == se['binding']['protocol_sha256'] == pin['protocol'],
            'the aggregate, freeze and seal bind another protocol')
    require(ag['inputs_sha256'] == fr['inputs_sha256'] == se['binding']['inputs_sha256'] == pin['inputs'],
            'the aggregate, freeze and seal bind other inputs')
    require(ag['freeze_sha256'] == se['binding']['freeze_sha256'] == pin['freeze'], 'the aggregate binds another freeze')
    require(se['records']['aggregate.json']['sha256'] == pin['aggregate'], 'the seal binds another aggregate')
    require(ag['record']['pre_execution_review_sha256_at_run'] == se['binding']['pre_execution_review_sha256']
            == pin['preExecution'], 'the run ran under another pre-execution round')
    require(ag['experiment_id'] == pr['experiment_id'] == 'e8-logpower-ridge' and ag['synthetic'] is False
            and ag['record']['status'] == 'complete' and ag['window_mean_removed_all_arms'] is True,
            'the aggregate is not the complete real run')
    require(fr['real_outcomes_seen_before_freeze'] is False, 'the freeze saw outcomes')
    # The numeric audit: all checks pass and it audited these records.
    aud = au['audited']
    require(au['pass'] is True and au['checks_failed'] == [] and au['checks_total'] == len(au['checks'])
            and all(c['result'] == 'PASS' for c in au['checks']), 'the numeric audit did not pass every check')
    for k, name in (('aggregate', 'aggregate.json'), ('seal', 'seal.json'), ('protocol', 'protocol.json'),
                    ('inputs', 'inputs.json'), ('freeze', 'freeze.json')):
        require(aud[name] == pin[k], f'the audit audited another {name}')
    # Both pre-execution rounds: round 2 is the file, round 1 is embedded verbatim and named by the protocol.
    emb = manifest['inputs']['embedded']['preExecutionRound1']
    require(emb['in'] == 'preExecution' and emb['at'] == 'previous_review.verbatim_text', 'round 1 is cited elsewhere')
    prev = pe['previous_review']
    require(pe['pass'] is True and pe['blockers'] == [] and pe['major'] == [], 'the pre-execution check did not pass')
    require(prev['round'] == 1 and prev['sha256'] == emb['sha256']
            and sha(prev['verbatim_text'].encode('utf-8')) == emb['sha256'], 'round 1 is not the embedded bytes')
    require(pr['authority']['pre_execution_review']['sha256'] == emb['sha256']
            == pr['amendments'][0]['review']['sha256'], 'the protocol names another round-1 file')
    # The interpretation check bound these records and passed with export conditions and no hold on the results.
    rs = ir['reviewed_sha256']
    for k, name in (('protocol', 'protocol.json'), ('inputs', 'inputs.json'), ('freeze', 'freeze.json'),
                    ('aggregate', 'aggregate.json'), ('seal', 'seal.json'), ('audit', 'audit.json')):
        require(rs[name] == pin[k], f'the interpretation check bound another {name}')
    require(next(v for k, v in rs.items() if k.startswith('review/pre-execution-review.json')) == pin['preExecution'],
            'the interpretation check bound another pre-execution round')
    require(rs['Log Band-Power Ridge Comparator Run Handoff.md'] == pin['runHandoff'],
            'the interpretation check bound another run handoff')
    require(ir['pass'] is True and ir['experiment_id'] == 'e8-logpower-ridge' and ir['export_conditions']
            and ir['holds'].startswith('None on the results'), 'the interpretation check did not pass')
    require(ir['handoff'] == RECORD_ROOT + 'Log Band-Power Ridge Comparator Results Handoff.md',
            'the interpretation check names another results handoff')
    # The results handoff names every pin it can (the record hashes and both pre-execution rounds).
    h = docs['resultsHandoff']
    for k in ('protocol', 'inputs', 'freeze', 'aggregate', 'seal', 'audit', 'preExecution', 'runHandoff'):
        stated(h, pin[k], f'results handoff ({k})')
    stated(h, emb['sha256'], 'results handoff (round 1)')
    # The comparison payloads are the ones the protocol and the inputs pinned and the interpretation check read.
    pay = {k: manifest['inputs']['comparison_payloads'][k]['sha256'] for k in PAYLOADS}
    bp = pr['comparators']['best_encoder']['payload_sha256']
    ip = docs['inputs']['published_payloads']
    for k, f in PAYLOADS.items():
        name = Path(f).name
        require(bp[name] == pay[k] and ip[f] == pay[k], f'{name}: not the payload the protocol pinned')
    return pin


# ---------------------------------------------------------------------------- the comparison rows
def mvp_rows(docs, pid):
    track = next(t for t in docs['mvp']['tracks'] if t['id'] == pid)
    return track, {r['id']: r for r in track['rows']}


def candidates_of(docs, pid):
    """Every frozen-encoder row the protocol's selection rule names, with its proportion and served leaf:
    the core LaBraM and CBraMod rows (mvp.json), EEGPT's cell and the scored further-encoder rows, outside the
    excluded families."""
    _, rows = mvp_rows(docs, pid)
    out = {}
    for r in rows.values():
        if r['family'] == 'foundation':
            require(r['mode'] == 'Frozen encoder + ridge head', f'{pid}: core foundation row {r["id"]} is not frozen')
            out[f'mvp:{r["id"]}'] = (Fraction(r['y']) / 100, r['y'], r['name'], f'{pid}-results.csv')
    cell = next(c for c in docs['eegptCore']['cells'] if c['protocol'] == pid)
    require(cell['status'] == 'complete' and number(cell['balanced_accuracy']), f'{pid}: EEGPT has no cell')
    out['eegpt:eegpt'] = (Fraction(cell['balanced_accuracy']), cell['balanced_accuracy'], docs['eegptCore']['model']['name'],
                          'eegpt-core-update.json')
    v9 = docs['foundationModels']['results']['foundation-models-v9']
    names = {m['id']: m for m in v9['models']}
    for row in v9['frozen_probe']:
        if row['protocol'] != pid or row['model'].startswith(EXCLUDED):
            continue
        m = names[row['model']]
        require(m['panel'] == 'matrix' and m['mode'] == 'Frozen encoder + ridge head',
                f'{pid}: {row["model"]} is outside the further-encoder matrix')
        if row['status'] != 'complete':
            require(row.get('balanced_accuracy') is None, f'{pid}: {row["model"]} not run but scored')
            continue
        out[f'v9:{row["model"]}'] = (Fraction(row['balanced_accuracy']), row['balanced_accuracy'], m['name'],
                                     'foundation-models-update.json')
    return out


def comparison_row(docs, pid, agg_protocol):
    """The selected row recomputed under the rule, equal to the protocol's, the aggregate's and the published value."""
    pr = docs['protocol']['comparators']['best_encoder']
    require(all(x in pr['rule'] for x in ('ZUNA', 'eeg-fm-masking', 'highest')), 'the selection rule changed')
    cands = candidates_of(docs, pid)
    top = max(v[0] for v in cands.values())
    winners = [k for k, v in cands.items() if v[0] == top]
    require(len(winners) == 1, f'{pid}: the selection is a tie')
    sel = winners[0]
    require(sel == pr['selected'][pid] == agg_protocol['best_encoder_model'], f'{pid}: another row is selected')
    require(len(cands) in (13, 14), f'{pid}: {len(cands)} candidate rows, not 13 or 14')
    _, leaf, name, file = cands[sel]
    be = agg_protocol['cells']['best_encoder']
    require(be['balanced_accuracy_published'] == be['balanced_accuracy_recomputed'], f'{pid}: the row was not reproduced')
    if sel.startswith('v9:'):
        require(be['balanced_accuracy_published'] == leaf, f'{pid}: the aggregate is not the served leaf (G4)')
        stored, percent = leaf, pct(leaf)
    else:
        require(be['balanced_accuracy_published'] * 100 == leaf and leaf / 100 == be['balanced_accuracy_published'],
                f'{pid}: the aggregate is not the core row')
        stored, percent = be['balanced_accuracy_published'], leaf
    if pid in G4:
        require(sel == f'v9:{G4[pid]}', f'{pid}: the G4 comparator is not {G4[pid]}')
    dp = docs['protocol']['data'][pid]['best_published_frozen_encoder']
    require(dp['row'] == sel and dp['balanced_accuracy'] == be['balanced_accuracy_published'],
            f'{pid}: the protocol recorded another row')
    return {'id': short_id(sel), 'name': name, 'file': file, 'balanced_accuracy': stored, 'percent': percent,
            'candidates': len(cands)}


# ---------------------------------------------------------------------------- rounding (M1)
class Rounder:
    """Every printed leaf through site_rounding.store; the ties it reports are collected once each."""

    def __init__(self):
        self.ties = []

    def _keep(self, tie):
        if tie and not any(t['value'] == tie['value'] and t['fmt'] == tie['fmt'] for t in self.ties):
            self.ties.append(tie)

    def __call__(self, raw, fmt):
        if isinstance(raw, int) and not isinstance(raw, bool):
            require(site_rounding.site(raw, fmt) == site_rounding.rule(raw, fmt), f'{raw} {fmt}: a count misprints')
            return raw
        stored, tie = site_rounding.store(raw, fmt)
        self._keep(tie)
        return stored

    def known(self, payload):
        """Confirm each KNOWN_TIES entry of this payload against its leaf; a listed value that is not a tie stops."""
        where = {
            'beta-8ch P1 interval upper': lambda p: proto(p, 'beta-8ch')['contrasts'][0]['interval_pp'][1],
            'mi-rest S1 interval upper': lambda p: proto(p, 'mi-rest')['contrasts'][1]['interval_pp'][1],
            'beta-8ch balanced accuracy interval lower': lambda p: proto(p, 'beta-8ch')['comparator']['percent']['interval_95'][0],
        }
        listed = site_rounding.known_ties(payload=OUTPUTS[0].name)
        require(len(listed) == len(where), f'{len(listed)} KNOWN_TIES name this payload, not {len(where)}')
        for kt in listed:
            key = next((k for k in where if kt.path.startswith(k)), None)
            require(key is not None, f'KNOWN_TIES entry {kt.path!r} has no leaf here')
            leaf = where[key](payload)
            require(leaf == kt.value, f'{kt.path}: the leaf is {leaf}, KNOWN_TIES says {kt.value}')
            stored, tie = site_rounding.store(leaf, kt.fmt)
            require(tie is not None and stored == kt.value and tie['prints'] == kt.expected,
                    f'{kt.path}: not a tie at {kt.fmt} here (KNOWN_TIES says {kt.expected!r})')
            self._keep(tie)


def proto(payload, pid):
    return next(p for p in payload['protocols'] if p['id'] == pid)


# ---------------------------------------------------------------------------- the blocks
def contrast_block(c, against, r):
    require(c['internal_only'] is False and c['validity_gate_pass'] is True and c['a'] == 'A', f'{c["id"]}: internal')
    lo, hi = c['interval_95']
    d = c['difference']
    require(lo <= d <= hi, f'{c["id"]}: the interval does not hold its estimate')
    rd = reading(lo, hi)
    require(rd == c['reading'] and c['interval_includes_zero'] is (rd == 'not separated'),
            f'{c["id"]}: the reading is not its interval’s')
    margin = abs(Fraction(d)) * 100 >= 2
    require(margin is c['at_least_practical_margin'], f'{c["id"]}: the practical-margin flag is not its difference’s')
    return {'id': c['id'], 'role': c['role'], 'against': against, 'difference': d, 'interval_95': [lo, hi],
            'difference_pp': r(pct(d), 'ppr2'), 'interval_pp': [r(pct(lo), 'sgr2'), r(pct(hi), 'sgr2')],
            'reading': rd, 'at_least_practical_margin': margin}


def protocol_block(docs, pid, r):
    ag = docs['aggregate']['protocols'][pid]
    data = docs['protocol']['data'][pid]
    track, rows = mvp_rows(docs, pid)
    sr = rows['spectral-ridge']
    beta = pid in BETA
    # Cohort facts: aggregate, protocol and the published row agree.
    people, windows, classes = ag['people'], ag['windows'], ag['classes']
    require(people == data['people'] == sr['subjects'] == track['subjects']
            == docs['protocol']['cohort_and_inclusions']['cohort_sizes_people'][pid], f'{pid}: people disagree')
    require(people >= 10, f'{pid}: a cohort under 10 people prints no count (D45)')
    require(windows == data['windows'] and classes == data['classes'], f'{pid}: windows or classes disagree')
    require(data['channels'] == sr['channels'], f'{pid}: channels disagree with the published row')
    chance = ag['chance_level']
    require(chance == 1 / classes and pct(chance) == track['chanceLevel'], f'{pid}: the chance level is not 1/K')
    require(data['folds'] == (7 if beta else 5), f'{pid}: folds')
    # The comparator cell (arm A).
    a = ag['cells']['A']
    require(a['internal_only'] is False and a['validity_gate_pass'] is True and ag['validity_gate']['A_B']['pass'] is True,
            f'{pid}: arm A did not pass its validity gate')
    require(a['label'].endswith('(primary)'), f'{pid}: arm A is not the primary cell')
    ba, (lo, hi), f1 = a['balanced_accuracy'], a['interval_95'], a['macro_f1']
    require(lo <= ba <= hi and 0 <= f1 <= 1, f'{pid}: the comparator interval does not hold its estimate')
    # The Spectral ridge row: published, recomputed equal, and the core row of mvp.json.
    s = ag['cells']['spectral_ridge']
    require(s['balanced_accuracy_published'] == data['published_spectral_ridge_balanced_accuracy']
            and s['balanced_accuracy_published'] * 100 == sr['y'] and sr['y'] / 100 == s['balanced_accuracy_published'],
            f'{pid}: the Spectral ridge value is not the published row')
    recomputed = s['balanced_accuracy_recomputed'] == s['balanced_accuracy_published']
    require(recomputed, f'{pid}: the Spectral ridge row was not reproduced')
    b3 = docs['aggregate']['bridges'][pid]['B3']
    require(b3['spectral_ridge']['pass'] is True and b3['spectral_ridge']['abs_difference_pp'] == 0.0
            and b3['best_encoder']['pass'] is True and b3['best_encoder']['abs_difference_pp'] == 0.0
            and docs['aggregate']['bridges'][pid]['B2']['pass'] is True, f'{pid}: a published row was not reproduced')
    cmp = comparison_row(docs, pid, ag)
    by_id = {c['id']: c for c in ag['contrasts']}
    require(by_id['P1']['b'] == 'spectral_ridge' and by_id['S1']['b'] == 'best_encoder', f'{pid}: contrasts moved')
    require(by_id['P1']['role'] == 'primary' and by_id['S1']['role'] == 'secondary', f'{pid}: contrast roles moved')
    row = {'model_id': cmp['id'], 'name': cmp['name'], 'file': cmp['file'], 'balanced_accuracy': cmp['balanced_accuracy'],
           'balanced_accuracy_percent': r(cmp['percent'], 'pct2raw'),
           'selection': SELECTION['beta'] if beta else SELECTION['rule']}
    if not beta:
        row['candidates'] = r(cmp['candidates'], 'count')
    caveats = [cid for cid, _, where in CAVEATS if where != 'methods' and pid in where]
    return {
        'id': pid,
        'dataset': track['dataset'],
        'people': r(people, 'count'),
        'windows': r(windows, 'count'),
        'channels': r(data['channels'], 'count'),
        'classes': classes,
        'folds': data['folds'],
        'chance_level': chance,
        'comparator': {
            'balanced_accuracy': ba,
            'interval_95': [lo, hi],
            'macro_f1': r(f1, 'num3'),
            'percent': {'balanced_accuracy': r(pct(ba), 'pct2raw'),
                        'interval_95': [r(pct(lo), 'pct2raw'), r(pct(hi), 'pct2raw')],
                        'chance_level': r(pct(chance), 'pct1raw')},
            'chance_flag': chance_flag(ba, lo, chance),
            'validity_gate': 'pass',
        },
        'spectral_ridge': {'row': 'spectral-ridge', 'file': f'{pid}-results.csv',
                           'balanced_accuracy_percent': r(sr['y'], 'pct2raw'), 'recomputed_equal': recomputed},
        'comparison_row': row,
        'negative_control': beta,
        'contrasts': [contrast_block(by_id['P1'], 'spectral_ridge', r),
                      contrast_block(by_id['S1'], 'comparison_row', r)],
        'caveats': caveats,
    }


def design_block(docs):
    pr = docs['protocol']
    m, fs, u = pr['methods'], pr['folds_and_seeds'], pr['uncertainty']
    require(m['bands_hz'] == [[1, 4], [4, 8], [8, 13], [13, 30], [30, 45]], 'the bands changed')
    require(m['band_edges'].startswith('left-closed, right-open'), 'the band edges changed')
    view = m['arms']['A']['input_view']
    for phrase in ('resample_poly(4, 5) 250 -> 200 Hz', 'median over channels of each channel', '+ 1e-6',
                   'clip to +/-15'):
        stated(view, phrase, 'arm A input view')
    stated(m['per_window_log_power'], 'periodic Hann over the whole window', 'the estimator')
    stated(m['per_window_log_power'], 'floor 1e-12', 'the log floor')
    stated(m['arms']['A']['head'], 'alpha fixed at 100', 'the head')
    require(docs['aggregate']['window_mean_removed_all_arms'] is True, 'the window mean was not removed')
    classes = {pid: pr['data'][pid]['head_class_weight'] for pid in pr['data']}
    require({classes[p] for p in BETA} == {None} and {classes[p] for p in classes if p not in BETA} == {'balanced'},
            'the class weighting changed')
    seeds = {pid: pr['data'][pid]['marginal_bootstrap_seed'] for pid in pr['data']}
    require({seeds[p] for p in BETA} == {20260912} and {seeds[p] for p in seeds if p not in BETA} == {20260919},
            'the marginal bootstrap seeds changed')
    require(u['draws'] == 10000 and u['paired_seed'] == fs['bootstrap_seeds']['paired_contrasts'] == 20261105
            and u['practical_margin_pp'] == 2 and 'no multiplicity correction' in u['status'], 'the uncertainty changed')
    stated(fs['training_seeds'], 'none: every arm is a deterministic closed-form fit', 'the seeds')
    stated(fs['folds'], '5 on the parallel-v1 protocols, 7 on BETA', 'the folds')
    return {
        'bands_hz': m['bands_hz'],
        'band_edges': 'left-closed, right-open',
        'window_mean_removed': True,
        'input_view': {'resample_hz': [250, 200],
                       'scaling': 'divide by the median of the channels’ standard deviations, plus 1e-6',
                       'clip_sd': 15, 'estimator': 'one periodic-Hann periodogram over the whole window',
                       'log_floor': 1e-12},
        'channels': 'all recorded channels of the protocol, as each published row used them',
        'head': {'scaler': 'training-fold StandardScaler', 'alpha': 100, 'solver': 'cholesky',
                 'class_weight': {FIVE_FOLD: 'balanced', 'beta': 'none'}},
        'folds': {FIVE_FOLD: 5, 'beta': 7},
        'seeds': 'none: deterministic closed-form fits',
        'bootstrap': {'draws': u['draws'], 'marginal_seed': {FIVE_FOLD: 20260919, 'beta': 20260912},
                      'contrast_seed': u['paired_seed']},
        'reading_rule': {'above': 'interval wholly above zero', 'below': 'interval wholly below zero',
                         'not separated': 'interval includes zero'},
        'practical_margin_pp': u['practical_margin_pp'],
        'multiplicity': 'none',
    }


def differences_block(docs):
    fd = docs['protocol']['feature_difference_from_published_spectral_ridge']
    text = ' '.join(fd['parallel_v1_protocols']['differences']) + ' ' + fd['parallel_v1_protocols']['published_spectral_ridge']
    for aspect, phrases in DIFFERENCE_SOURCES.items():
        for phrase in phrases:
            stated(text, phrase, f'difference {aspect}')
    stated(fd['parallel_v1_protocols']['published_spectral_ridge'], '90 per channel', 'the published resolution')
    stated(fd['parallel_v1_protocols']['published_spectral_ridge'], '45 per channel', 'the published resolution')
    stated(fd['head'], 'same scaler, alpha, solver, class weighting, folds', 'the head')
    b = fd['beta_protocols']
    stated(b['published_spectral_ridge'], '40 target frequencies x 3 harmonics (C x 120 features)', 'BETA row')
    stated(b['e8_arm_A'], 'the same 5 broad bands as elsewhere (C x 5), which cannot resolve 40 targets 0.2 Hz apart',
           'BETA comparator')
    require([d[0] for d in DIFFERENCES] == [*DIFFERENCE_SOURCES, 'Head'], 'the difference table lost a row')
    return {
        'core_protocols': [{'aspect': a, 'spectral_ridge': s, 'comparator': c} for a, s, c in DIFFERENCES],
        'beta': dict(BETA_DIFFERENCE),
        'head': HEAD_DIFFERENCE,
    }


def methods_lines(docs, r):
    """The two approved summary lines (interpretation check, internal_lines_decision); their claims recomputed."""
    ir = docs['interpretation']['internal_lines_decision']
    approved = {x['contrast']: x for x in ir['approved']}
    require(set(approved) == {'S2', 'D1'}, 'the approved lines changed')
    require(approved['S2']['line_en'] == S2_LINE, 'the approved S2 line changed')
    ag = docs['aggregate']['protocols']
    s2 = {pid: next(c for c in p['contrasts'] if c['id'] == 'S2') for pid, p in ag.items()}
    d1 = {pid: next(c for c in p['contrasts'] if c['id'] == 'D1') for pid, p in ag.items()}
    require(all(c['interval_95'][0] <= 0 <= c['interval_95'][1] for c in s2.values()) and len(s2) == 7,
            'S2: an interval excludes zero')
    excl = [pid for pid, c in d1.items() if not c['interval_95'][0] <= 0 <= c['interval_95'][1]]
    require(excl == [D1_PROTOCOL] and len(d1) - len(excl) == 6, f'D1: intervals exclude zero on {excl}')
    c = d1[D1_PROTOCOL]
    require(c['reading'] == 'above' and abs(Fraction(c['difference'])) * 100 < 2, 'D1: not a small difference above zero')
    # The approved words carry the same figures at two decimals.
    stated(approved['D1']['line_en'], 'the scaled view was 0.39 points higher [0.06, 0.74], a small difference', 'D1')
    approved_d1 = approved['D1']['line_en'].replace('five bands', '5 bands')
    stated(approved_d1, D1_BEFORE.split('; on the')[0], 'D1 wording')
    stated(approved['D1']['line_en'], 'on the 4-channel BETA protocol', 'D1')
    diff, lo, hi = pct(c['difference']), pct(c['interval_95'][0]), pct(c['interval_95'][1])
    for v, s in ((diff, '0.39'), (lo, '0.06'), (hi, '0.74')):
        require(site_rounding.rule(v, 'sgr2') == f'+{s}', f'D1: {v} does not print {s}')
    return {'s2': {'text': S2_LINE},
            'd1': {'text_before': D1_BEFORE, 'protocol': D1_PROTOCOL, 'difference_pp': r(diff, 'ppr2'),
                   'interval_pp': [r(lo, 'sgr2'), r(hi, 'sgr2')], 'text_after': D1_AFTER}}


def rights_block(docs):
    data = docs['protocol']['data']
    out = []
    for pid, (name, licence, phrases) in RIGHTS_DATA.items():
        for phrase in phrases:
            stated(data[pid]['licence'], phrase, f'{pid} licence')
        out.append({'dataset': name, 'licence': licence,
                    'record': 'beta-8ch-protocol.json and beta-4ch-protocol.json' if pid == 'beta-8ch'
                    else f'{pid}-protocol.json'})
    require(data['beta-4ch']['licence'] == data['beta-8ch']['licence'], 'the two BETA protocols carry other terms')
    run = docs['aggregate']['run_facts']['environment']
    require({'numpy', 'scipy', 'scikit-learn'} <= set(run), 'the run used other libraries')
    require(docs['protocol']['compute']['downloads_and_installs'] == 'none', 'the run downloaded or installed')
    return {
        'data': out,
        'comparison_rows': 'cited by their published values; their published credits apply',
        'code': 'the project’s own code, run with numpy, scipy and scikit-learn (BSD-3-Clause)',
        'third_party_weights_run': False,
    }


def caveats_block():
    out = []
    for cid, text, where in CAVEATS:
        pages = [METHODS_ANCHOR] if where == 'methods' else [f'/protocols/{p}/#logpower-ridge' for p in where]
        out.append({'id': cid, 'text': text, 'where': pages})
    return out


def placement_block(order):
    return {
        'pages': [f'/protocols/{p}/' for p in order],
        'anchor': 'logpower-ridge', 'after_section': 'results', 'before_section': 'foundation-v9',
        'methods_entry': METHODS_ANCHOR, 'pointer_from': ['/topics/does-pretraining-help/'],
        'pointer_carries_figures': False, 'core_matrix_row': False, 'home_matrix': False, 'leaderboard': False,
        'register_row': False, 'new_model_count': 0, 'new_dataset_count': 0,
        'protocols_outside_scope': [{'protocol': 'idle',
                                     'reason': 'it has no Spectral ridge row and is a within-person protocol'}],
        'text': ('One section on each of the seven protocol pages that have a Spectral ridge row, after the core '
                 'results and before the further-encoder rows: its table repeats the Spectral ridge row and puts this '
                 'comparator directly under it. A methods section and one figure-free pointer link to it. The core '
                 'matrix, the home matrix, every leaderboard and the register keep their rows.'),
    }


# ---------------------------------------------------------------------------- the boundary
# The allowlist (beside §2.1, plus rounding (M1) and comparison_row.balanced_accuracy, the served leaf G4 stores):
# a set is an object of scalar or scalar-list fields, a dict an object of those fields, a one-item list a list of that
# shape; a key starting with '?' is optional.
_CONTRAST = {'id', 'role', 'against', 'difference', 'interval_95', 'difference_pp', 'interval_pp', 'reading',
             'at_least_practical_margin'}
SHAPE = {
    'schema_version': None, 'release_id': None, 'generated_at': None, 'status': None, 'title': None, 'label': None,
    'definition': None,
    'placement': {'pages': None, 'anchor': None, 'after_section': None, 'before_section': None, 'methods_entry': None,
                  'pointer_from': None, 'pointer_carries_figures': None, 'core_matrix_row': None, 'home_matrix': None,
                  'leaderboard': None, 'register_row': None, 'new_model_count': None, 'new_dataset_count': None,
                  'protocols_outside_scope': [{'protocol', 'reason'}], 'text': None},
    'metric_units': {'level', 'difference'},
    'design': {'bands_hz': None, 'band_edges': None, 'window_mean_removed': None,
               'input_view': {'resample_hz', 'scaling', 'clip_sd', 'estimator', 'log_floor'}, 'channels': None,
               'head': {'scaler': None, 'alpha': None, 'solver': None, 'class_weight': {FIVE_FOLD, 'beta'}},
               'folds': {FIVE_FOLD, 'beta'}, 'seeds': None,
               'bootstrap': {'draws': None, 'marginal_seed': {FIVE_FOLD, 'beta'}, 'contrast_seed': None},
               'reading_rule': {'above', 'below', 'not separated'}, 'practical_margin_pp': None, 'multiplicity': None},
    'differences_from_spectral_ridge': {'core_protocols': [{'aspect', 'spectral_ridge', 'comparator'}],
                                        'beta': {'spectral_ridge', 'comparator', 'stated_before_scoring'},
                                        'head': None},
    'protocols': [{
        'id': None, 'dataset': None, 'people': None, 'windows': None, 'channels': None, 'classes': None, 'folds': None,
        'chance_level': None,
        'comparator': {'balanced_accuracy': None, 'interval_95': None, 'macro_f1': None,
                       'percent': {'balanced_accuracy', 'interval_95', 'chance_level'}, 'chance_flag': None,
                       'validity_gate': None},
        'spectral_ridge': {'row', 'file', 'balanced_accuracy_percent', 'recomputed_equal'},
        'comparison_row': {'model_id', 'name', 'file', 'balanced_accuracy', 'balanced_accuracy_percent', 'selection',
                           '?candidates'},
        'negative_control': None,
        'contrasts': [_CONTRAST],
        'caveats': None}],
    'caveats': [{'id', 'text', 'where'}],
    'methods_lines': {'s2': {'text'}, 'd1': {'text_before', 'protocol', 'difference_pp', 'interval_pp', 'text_after'}},
    'rights': {'data': [{'dataset', 'licence', 'record'}], 'comparison_rows': None, 'code': None,
               'third_party_weights_run': None},
    'release_record': {'date', 'decided', 'placement_decided', 'decision', 'rights', 'research_release'},
    'audits': {'numeric', 'interpretation_review', 'bridges'},
    'not_published': None,
    'provenance': {'manifest_sha256': None, 'protocol_sha256': None, 'inputs_sha256': None, 'freeze_sha256': None,
                   'aggregate_sha256': None, 'seal_sha256': None, 'audit_sha256': None,
                   'pre_execution_review_sha256': None, 'pre_execution_review_round1_sha256': None,
                   'interpretation_review_sha256': None, 'results_handoff_sha256': None, 'run_handoff_sha256': None,
                   'comparison_payload_sha256': {'mvp.json', 'foundation-models-update.json', 'eegpt-core-update.json'},
                   'released_files_unchanged': None},
    'rounding': {'rule': None, 'helper_sha256': None, 'ties': [{'value', 'fmt', 'prints', '?unsnapped'}]},
}


def _scalar(v):
    if isinstance(v, list):
        return all(_scalar(x) for x in v)
    return v is None or isinstance(v, (str, bool, int, float))


def shape_check(value, spec=SHAPE, trail='$'):
    """Every key of the payload is on the allowlist, and every required key is there."""
    if spec is None:
        require(_scalar(value), f'{trail}: not a scalar field')
        return
    if isinstance(spec, list):
        require(isinstance(value, list), f'{trail}: not a list')
        for i, v in enumerate(value):
            shape_check(v, spec[0], f'{trail}[{i}]')
        return
    fields = spec if isinstance(spec, dict) else {k: None for k in spec}
    require(isinstance(value, dict), f'{trail}: not an object')
    allowed = {k.lstrip('?'): v for k, v in fields.items()}
    required = {k for k in fields if not k.startswith('?')}
    extra = sorted(set(value) - set(allowed))
    require(not extra, f'{trail}: a key outside the allowlist: {extra}')
    missing = sorted(required - set(value))
    require(not missing, f'{trail}: missing {missing}')
    for k, v in value.items():
        shape_check(v, allowed[k], f'{trail}.{k}')


def key_check(payload):
    for trail, k in keys(payload):
        low = k.lower()
        require(k not in REFUSED_KEYS or (trail == '$.audits.bridges' and isinstance(payload['audits']['bridges'], str)),
                f'refused key in export: {trail}')
        frags = [f for f in REFUSED_KEY_FRAGMENTS if _FRAGMENT[f].search(low) and not (f == 'fold' and k in FOLD_KEYS)]
        require(not frags, f'refused key in export: {trail} ({frags})')
        require(not any(s in low for s in REFUSED_SUBSTRINGS) and not blocks_cca.REFUSED_TEXT.search(k),
                f'refused word in a key: {trail}')
        require(not nsp_guard.refused(k, 'nsp'), f'refused identity token in a key: {trail}')


def text_check(payload, private):
    for trail, text in strings(payload):
        low = text.lower()
        bad = [s for s in REFUSED_SUBSTRINGS if s in low]
        require(not bad, f'{trail}: refused word {bad}')
        require(not nsp_guard.refused(text, 'nsp'), f'{trail}: refused identity token')
        require(not LOCAL_ROOTS.search(text), f'{trail}: private path')
        require(not blocks_cca.REFUSED_TEXT.search(text), f'{trail}: refused text')
        require(not COMMENTER.search(text), f'{trail}: the commenter’s figure')
        require(not HAN.search(text), f'{trail}: Han characters belong in the site’s ZH map')
        for n in private:
            require(not re.search(rf'(?<![A-Za-z0-9]){re.escape(n)}', text, re.IGNORECASE), f'{trail}: a private name')
        if trail in VERBATIM_TRAILS:
            continue
        require(not VERSION_LABEL.search(text), f'{trail}: a version label')
        require(not UPDATE_MARKER.search(text), f'{trail}: an update marker')
        selection = re.fullmatch(r'\$\.protocols\[(\d)\]\.comparison_row\.selection', trail)
        claim = STRICT_CLAIMS.search(text)
        if claim and not (selection and text == SELECTION['rule']
                          and payload['protocols'][int(selection.group(1))]['id'] not in BETA):
            raise ExportRefused(f'{trail}: {claim.group(0)!r} is refused')
        for sentence in re.split(r'(?<=[.;:])\s+', text):
            if NEGATABLE_CLAIMS.search(sentence):
                require(NEGATION.search(sentence), f'{trail}: an unsupported claim: {sentence!r}')
        for m in BAND_POWER.finditer(text):
            ok = low.startswith('band powers', m.start()) or 'log band-power ridge' in low[:m.start()]
            require(ok, f'{trail}: "band power" without the label')
    require(payload['label'] == LABEL, 'the label is not the D41 string')


def beta_selection_check(payload):
    for p in payload['protocols']:
        row = p['comparison_row']
        if p['id'] in BETA:
            require(row['selection'] == SELECTION['beta'] and 'candidates' not in row and p['negative_control'] is True,
                    f'{p["id"]}: the BETA comparison row carries an ordering or a count')
        else:
            require(row['selection'] == SELECTION['rule'] and row.get('candidates') in (13, 14)
                    and p['negative_control'] is False, f'{p["id"]}: the comparison row lost its count')


def withheld_values(docs, approved):
    """Arms B and C, S2 and D1 (except beta-4ch D1), validity-gate fractions and bridge figures: never published.
    A withheld value equal to an approved one is that one (equal rationals), and trivial values are not screened."""
    ag = docs['aggregate']
    scores = set()
    for pid, p in ag['protocols'].items():
        for arm in ('B', 'C'):
            c = p['cells'][arm]
            scores |= {c['balanced_accuracy'], c['macro_f1'], *c['interval_95']}
        for c in p['contrasts']:
            if c['id'] in ('S2', 'D1') and not (c['id'] == 'D1' and pid == D1_PROTOCOL):
                scores |= {c['difference'], *c['interval_95']}
    out = scores | {pct(v) for v in scores}
    for pid, p in ag['protocols'].items():
        out |= set(numbers(p['validity_gate']))
    out |= set(numbers(ag['bridges'])) | set(numbers(ag['bridge_readings']))
    return {v for v in out if number(v) and v not in TRIVIAL and v not in approved}


def value_check(payload, docs):
    published = set(numbers(payload))
    approved = set()
    for pid, p in docs['aggregate']['protocols'].items():
        a = p['cells']['A']
        approved |= {a['balanced_accuracy'], a['macro_f1'], *a['interval_95']}
        for c in p['contrasts']:
            if c['id'] in ('P1', 'S1') or (c['id'] == 'D1' and pid == D1_PROTOCOL):
                approved |= {c['difference'], *c['interval_95']}
    approved |= {pct(v) for v in approved}
    # Design constants and counts are what they say (alpha 100, the log floor, draws, seeds, people, windows).
    approved |= set(numbers(payload['design'])) | set(numbers(payload['placement']))
    for p in payload['protocols']:
        approved |= {p['people'], p['windows'], p['channels'], p['classes'], p['folds'], p['chance_level'],
                     p['comparator']['percent']['chance_level']}
    leaked = sorted(v for v in withheld_values(docs, approved) if v in published)
    require(not leaked, f'a withheld value reached the export: {leaked[:3]}')
    require(not any(v in (0.55, 55.0) for v in published), 'the commenter’s figure')


def check_payload(payload, docs, private):
    """Every refusal of beside §2.2 on a finished payload (also run by the unit test on mutated payloads)."""
    shape_check(payload)
    for p in payload['protocols']:
        require([c['id'] for c in p['contrasts']] == ['P1', 'S1'], f'{p["id"]}: contrasts other than P1 and S1')
        require(all(c['reading'] in READINGS for c in p['contrasts']), f'{p["id"]}: another reading word')
    key_check(payload)
    text_check(payload, private)
    beta_selection_check(payload)
    value_check(payload, docs)
    validate_public(payload)


# ---------------------------------------------------------------------------- build
def build(manifest_bytes):
    manifest = json.loads(manifest_bytes)
    require(manifest['release_id'] == RELEASE_ID and manifest['freeze_date'] == GENERATED_AT, 'another release')
    require(manifest['holds'] == [], 'this release has no hold')
    require(tuple(manifest['notPublished']) == NOT_PUBLISHED, 'the not-published list is not beside §2.3')
    owner_decisions(manifest)
    docs = load(manifest)
    pin = bindings(manifest, docs)
    pr = docs['protocol']
    order = pr['cohort_and_inclusions']['protocols_in_scope']
    require(order == [t['id'] for t in docs['mvp']['tracks'] if t['id'] != 'idle'], 'the protocol order moved')
    require(set(docs['aggregate']['protocols']) == set(order) and 'idle' in pr['cohort_and_inclusions']['protocols_out_of_scope'],
            'the protocols in scope changed')
    require(pr['label_and_definition']['label'] == LABEL, 'the protocol label is not the D41 string')
    au = docs['audit']
    rr = manifest['releaseRecord']
    stated(rr['researchRelease'], f'{au["checks_total"]} of {au["checks_total"]} checks', 'the release record')
    stated(rr['researchRelease'], 'they do not themselves authorise publication', 'the release record')
    r = Rounder()
    payload = {
        'schema_version': SCHEMA,
        'release_id': RELEASE_ID,
        'generated_at': GENERATED_AT,
        'status': 'reviewed aggregate',
        'title': TITLE,
        'label': LABEL,
        'definition': en_dash(pr['label_and_definition']['definition_line']),
        'placement': placement_block(order),
        'metric_units': {
            'level': ('equal-person mean balanced accuracy; `percent` blocks are 100 × the proportion rounded to 12 '
                      'decimals; a published row’s balanced_accuracy_percent is that row’s served percent value'),
            'difference': 'percentage points, rounded to 12 decimals',
        },
        'design': design_block(docs),
        'differences_from_spectral_ridge': differences_block(docs),
        'protocols': [protocol_block(docs, pid, r) for pid in order],
        'caveats': caveats_block(),
        'methods_lines': methods_lines(docs, r),
        'rights': rights_block(docs),
        'release_record': {'date': rr['date'], 'decided': rr['decided'], 'placement_decided': rr['placement_decided'],
                           'decision': rr['decision'], 'rights': rr['rights'], 'research_release': rr['researchRelease']},
        'audits': {
            'numeric': f'{au["checks_total"]} of {au["checks_total"]} checks pass, independent code',
            'interpretation_review': 'pass with export conditions',
            'bridges': 'the published Spectral ridge and comparison rows reproduced at 0.0 pp on all seven protocols',
        },
        'not_published': list(NOT_PUBLISHED),
        'provenance': {
            'manifest_sha256': sha(manifest_bytes),
            'protocol_sha256': pin['protocol'], 'inputs_sha256': pin['inputs'], 'freeze_sha256': pin['freeze'],
            'aggregate_sha256': pin['aggregate'], 'seal_sha256': pin['seal'], 'audit_sha256': pin['audit'],
            'pre_execution_review_sha256': pin['preExecution'],
            'pre_execution_review_round1_sha256': manifest['inputs']['embedded']['preExecutionRound1']['sha256'],
            'interpretation_review_sha256': pin['interpretation'],
            'results_handoff_sha256': pin['resultsHandoff'], 'run_handoff_sha256': pin['runHandoff'],
            'comparison_payload_sha256': {Path(f).name: manifest['inputs']['comparison_payloads'][k]['sha256']
                                          for k, f in PAYLOADS.items()},
            'released_files_unchanged': ['mvp.json', 'experiments.json', 'foundation-models-update.json',
                                         'eegpt-core-update.json', 'neurolm-eegmat-update.json', 'neurorvq-update.json',
                                         'eegmat-ten-second-update.json'],
        },
    }
    r.known(payload)
    payload['rounding'] = site_rounding.rounding_block(r.ties)
    private = private_names(docs)
    require(len(private) >= 3, 'the private names were not read from the pinned records')
    check_payload(payload, docs, private)
    return payload


def serialized_export():
    return (json.dumps(build(MANIFEST.read_bytes()), indent=2, ensure_ascii=False) + '\n').encode()


def export():
    data = serialized_export()
    for out in OUTPUTS:
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(data)
    return {'release_id': RELEASE_ID, 'export_sha256': sha(data), 'outputs': [str(o.relative_to(PROJECT)) for o in OUTPUTS]}


def check():
    """Build and compare with the served copies; the export audit must name these bytes and this manifest."""
    served = [o.read_bytes() for o in OUTPUTS]
    problems = []
    if served[0] != served[1]:
        problems.append('the two served copies differ')
    if inputs_available():
        data = serialized_export()
        if data != served[0]:
            problems.append('the served file is not the build from the pinned inputs')
    else:
        data = served[0]
    audit = json.loads(EXPORT_AUDIT.read_bytes()) if EXPORT_AUDIT.exists() else {}
    if audit.get('status') != 'pass' or audit.get('export_sha256') != sha(data):
        problems.append('the export audit does not pass these bytes')
    if audit.get('manifest_sha256') != sha(MANIFEST.read_bytes()):
        problems.append('the export audit names another manifest')
    return problems


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--check', action='store_true', help='build and compare with the files on disk; write nothing')
    args = ap.parse_args()
    if args.check:
        found = check()
        print('\n'.join(found) if found else f'{RELEASE_ID}: the served copies are the build, and the audit passes them')
        sys.exit(1 if found else 0)
    print(json.dumps(export(), indent=2, ensure_ascii=False))
