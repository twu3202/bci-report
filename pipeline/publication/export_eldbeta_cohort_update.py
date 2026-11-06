"""Release eldBETA on all its participants as the worked case #eldbeta of the data-quality page.

The study (E6): all 100 published eldBETA participants, nine-target SSVEP, seven blocks of nine trials each. Two
training-free decoders on fixed 3-second raw windows at the recordings' native 1,000 Hz: standard CCA with three
harmonics (CCA-RAW-H3) and filter-bank CCA (FBCCA-M3-N7-H5, realised at 1,000 Hz). Owner decision D38 runs it on all
100; D53 prints both counts of people (the one-person binomial threshold under each decoder, and filter-bank CCA
higher than, equal to or lower than CCA) for the cohort of 100, without identifiers, recounted by the independent audit
(D45). The split prints only beside the ceiling caveat, which the audit addendum recounted: the participants counted as
equal are at 63 of 63 under both decoders. Without a passing addendum this exporter writes nothing.

Every figure is read from a record the release manifest pins by SHA-256 (D59, plan M33). The exporter copies each record
it reads into research/publication_review_20261106/inputs/eldbeta-cohort/ (gitignored), makes the copy read-only,
checks it against the original and the pin, and reads only the copies:
- the means, intervals, chance, cohort, file checks, non-finite location and secondary counts from the aggregate, each
  equal to the independent audit's recomputed values;
- the ceiling recount from the audit addendum; the release status from the interpretation check (never from the
  aggregate's stage field); the pre-run check, the bridge, the label-blind predict record, the seal, the run receipt
  and the freeze for the order of work;
- method facts from the frozen protocol; the licence, title, authors and funding line from the Figshare capture.
The released data-quality-update.json and dataset-checks-update.json are read as released (pinned, never rewritten):
the rights record, the consent and ethics record, the two kept holds and the one-person cases.

Rounding (plan M1, §12.1): every printed leaf passes through site_rounding.store() at each precision it can print at.
No leaf of this release lies near a half, so every leaf keeps its recorded double and rounding.ties is empty; the plan's
KNOWN_TIES lists none for this payload.

G3 (plan M40): the filter-bank CCA recipe is named (FBCCA-M3-N7-H5, realised at 1,000 Hz) and no figure of this release
is set beside a filter-bank CCA figure of another recipe or another dataset.

What this export refuses, by key and by text: per-participant, per-trial and per-target keys, identifiers, age, gender,
BCIQ and SNR keys; the earlier one-participant figures; archive numbers; private paths and host names; conference and
submission words; version labels and update words; ranking words; the claims the results handoff forbids (age effect,
aging, elder care, clinical, usability, ITR, outperform, best, state of the art, significance wording, verified units,
explained non-finite values); figures beside BETA, E1 or a 250 Hz recipe.

    python3 pipeline/publication/export_eldbeta_cohort_update.py
"""
from __future__ import annotations

import hashlib
import json
import math
import re
import shutil
import stat
from datetime import datetime
from fractions import Fraction
from math import comb
from pathlib import Path

import site_rounding as sr
from export_snapshot import validate_public
from nsp_guard import scan_json
from ssvep_followups.blocks_cca import REFUSED_TEXT

PROJECT = Path(__file__).resolve().parents[2]
REVIEW = PROJECT / 'research/publication_review_20261106'
MANIFEST = REVIEW / 'eldbeta-cohort-release-manifest.json'
EXPORT_AUDIT = REVIEW / 'eldbeta-cohort-export-audit.json'
FILE = 'eldbeta-cohort-update.json'
OUTPUTS = (PROJECT / 'site/src/data' / FILE, PROJECT / 'site/public/data' / FILE)
RELEASE_ID = 'eldbeta-cohort-update-20261106'
SCHEMA = 'bci-report-eldbeta-cohort-update-v1'
RECORDS = ('aggregate', 'audit', 'ceilingAddendum', 'interpretationCheck', 'preRunCheck', 'protocol', 'qcAggregate',
           'bridge', 'predict', 'seal', 'runReceipt', 'freeze', 'figshareCapture')
PUBLISHED = ('dataQuality', 'datasetChecks')
QUOTED = ('D38', 'D45', 'D53')
TOL = 1e-12

ENDORSEMENT = 'Derived analysis by BCI Report; not endorsed by the authors.'
TITLE = 'eldBETA: A Large Eldercare-oriented Benchmark Database of SSVEP-BCI for the Aging Population'
MODIFICATIONS = ('Modifications: decoding of the original recording format with the header calibration; fixed channel '
                 'and window selection; window-local filter-bank filtering for FBCCA; cohort-level accuracies published, '
                 'no participant-level values.')
WORDS = {1: 'one', 3: 'three', 5: 'five', 7: 'seven', 9: 'nine'}
ORDINALS = {5: 'fifth'}
FBCCA_LABEL = 'FBCCA-M3-N7-H5, realised at the native {hz} Hz'

NOT_PUBLISHED = [
    'Per-participant accuracies and correct counts, and any ordering of participants.',
    'Participant identifiers of scored or excluded people.',
    'The earlier one-participant score, which stays unrestated.',
    'Per-trial predictions, correlations, sub-band values, per-block or per-trial file-check values, windows and signals.',
    'Age, gender, BCIQ and SNR, which were never read.',
    'Per-target accuracies, confusions and ceiling counts beyond the equal group.',
    'Compute times, storage sizes, hosts and locations.',
    'The research records, pinned by SHA-256.',
    'No eldBETA data are redistributed.',
]

# ---------------------------------------------------------------------------- refusals
REFUSED_KEY = re.compile(r'per_(?:participant|person|subject|trial|target|block|seed|fold|window)|participant_id|subject'
                         r'|(?:^|_)(?:ids|age|gender|bciq|snr)(?:_|$)|prediction|probabilit|correlation|confusion'
                         r'|(?:^|_)ranks?(?:_|$)|host|private|path|elapsed|seconds|timing|checkpoint|weights_file',
                         re.IGNORECASE)
COUNT_KEYS = {'trials_per_target_each'}   # a design count (seven trials per target for every participant), not a per-target value
LOCAL_ROOTS = re.compile(r'/(?:Volumes|Users|home|mnt|media|private|tmp|srv|root)/|(?:^|[\s(])~/', re.IGNORECASE)
SUBMISSION = re.compile(r'ICLR|OpenReview|NeurIPS|submission|conference|anonymous|double-blind', re.IGNORECASE)
VERSION_LABEL = re.compile(r'(?<![./\w-])v\d+\b')
UPDATE_WORDS = re.compile(r'(?<![\w-])(?:updated?|added|newly)(?![\w.-])|\bsince\b', re.IGNORECASE)
RANKING = re.compile(r'\bbest\b|\btop\b|\bhighest\b|\bwinners?\b|\bbeats?\b|\bleads?\b|\bstrongest\b|\bweakest\b'
                     r'|outperform|\branks?\b|\branked\b|\branking\b|superior|state[- ]of[- ]the[- ]art|\bworst\b',
                     re.IGNORECASE)
CLAIMS = re.compile(r'age effect|\baging\b|elder ?care|clinical|usability|\bITR\b|significan|\bexplain'
                    r'|\bunits? (?:code )?(?:is |are |was )?verified|verified units?', re.IGNORECASE)
PILOT_FIGURES = re.compile(r'26/63|7/63|41\.27|41\.3%|0\.4127')
ARCHIVE_ID = re.compile(r'\bS\d{1,3}\b')
WORKSTATION = re.compile(r'workstation', re.IGNORECASE)
OTHER_RECIPE = re.compile(r'\bE1\b|250 Hz|250-Hz')
BETA_WORD = re.compile(r'(?<![A-Za-z])BETA\b')
FIGURE = re.compile(r'\d[\d,]*(?:\.\d+)?\s*(?:%|pp\b|points?\b)')


# ---------------------------------------------------------------------------- helpers
def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def whole(x):
    return isinstance(x, int) and not isinstance(x, bool)


def number(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)


def flat(text):
    return re.sub(r'\s+', ' ', text).strip()


def stated(text, phrase, label):
    require(flat(phrase) in flat(text), f'{label}: the pinned record does not state {phrase!r}')


def when(stamp: str) -> datetime:
    return datetime.fromisoformat(stamp.replace('Z', '+00:00'))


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


def numbers(value, trail='$'):
    if isinstance(value, dict):
        for k, v in value.items():
            yield from numbers(v, f'{trail}.{k}')
    elif isinstance(value, list):
        for i, v in enumerate(value):
            yield from numbers(v, f'{trail}[{i}]')
    elif number(value):
        yield trail, value


def on_grid(x, den=63):
    """x × den is a whole number to 1e-9: every cohort accuracy here is a count of correct trials over 63."""
    q = x * den
    return abs(q - round(q)) <= 1e-9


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
    """Every pinned input: the research records from their read-only copies, the released files and the neutral owner
    decisions as they are. Without the ceiling addendum the manifest names another set of records and nothing loads."""
    require(set(manifest['records']) == set(RECORDS), 'the manifest pins another set of records (the ceiling addendum '
                                                       'is required)')
    docs = {k: json.loads(ensure_copy(manifest['records'][k], k)) for k in RECORDS}
    require(set(manifest['published']) == set(PUBLISHED), 'the manifest pins another set of released files')
    for k in PUBLISHED:
        ref = manifest['published'][k]
        raw = (PROJECT / ref['path']).read_bytes()
        require(sha(raw) == ref['sha256'] and ref['unchanged'] is True, f'{ref["path"]} is not the pinned released file')
        docs[k] = json.loads(raw)
    od = manifest['owner_decisions']
    docs['ownerDecisions'] = json.loads((PROJECT / od['path']).read_bytes())
    return docs


def owner_decisions(manifest, docs):
    """The quoted decisions are still the owner's, by key and text in the neutral copy (M17); the local round file is
    listed for information only and no hash of it is compared."""
    od = manifest['owner_decisions']
    require(sorted(od['quoted']) == list(QUOTED), 'the manifest quotes another set of decisions')
    current = docs['ownerDecisions']['decisions']
    for k, text in od['quoted'].items():
        require(current.get(k) == text, f'owner decision {k} changed; the release must be checked again')
    require('eldBETA runs on all 100 participants with CCA and FBCCA, training-free' in current['D38'],
            'D38 does not run eldBETA on all 100')
    require('10 or more' in current['D45'] and 'independent audit' in current['D45'], 'D45 changed its rule')
    require(current['D53'].startswith('Both eldBETA person counts print') and 'higher than, equal to or lower than' in
            current['D53'] and 'recounted by the independent audit' in current['D53'], 'D53 does not print both counts')
    lf = od['local_file']
    require(set(lf) == {'file', 'sha256_when_quoted', 'kept_local', 'informational'}
            and lf['kept_local'] is True and lf['informational'] is True, 'the local decisions file is not informational')


# ---------------------------------------------------------------------------- rounding (M1)
PRINTED = {'acc': ('pct2raw', 'pct1raw'), 'pp': ('ppr2', 'sgr2', 'ppr1', 'sgr1'), 'count': ('count',)}


class Ties:
    def __init__(self):
        self.ties = []
        self.leaves = []

    def settle(self, raw, kind, leaf):
        """The stored double of one printed leaf, through store() at each printed format; every half is recorded."""
        require(isinstance(raw, float) and math.isfinite(raw), f'{leaf}: not a recorded double: {raw!r}')
        x = raw
        for f in PRINTED[kind]:
            x, _ = sr.store(x, f)
        for f in PRINTED[kind]:
            y, t = sr.store(x, f)
            require(y == x, f'{leaf}: store() moves the stored double again under {f}')
            if t:
                rec = {'leaf': leaf, 'value': x, 'fmt': f, 'prints': t['prints']}
                if x != raw:
                    rec['unsnapped'] = raw
                self.ties.append(rec)
        require(abs(x - raw) <= 1e-9, f'{leaf}: snapped by more than 1e-9')
        self.leaves.append((leaf, kind))
        return x

    def count(self, n, leaf):
        require(whole(n), f'{leaf}: a count must be a whole number, not {n!r}')
        stored, tie = sr.store(n, 'count')
        require(stored == n and tie is None, f'{leaf}: count prints differently')
        self.leaves.append((leaf, 'count'))
        return n


# ---------------------------------------------------------------------------- facts the records must state
def binomial_tail(k, n, p):
    return sum(comb(n, j) * p ** j * (1 - p) ** (n - j) for j in range(k, n + 1))


def shared_harmonics(freqs, harmonics):
    """Candidate harmonics (Hz) that two different targets share with harmonics 1..H."""
    seen = {}
    for f in freqs:
        for h in range(1, harmonics + 1):
            seen.setdefault(f * h, set()).add(f)
    return sorted(int(v) if v.denominator == 1 else float(v) for v, fs in seen.items() if len(fs) > 1)


def hz_list(values):
    s = [f'{v:g}' for v in values]
    return s[0] if len(s) == 1 else ', '.join(s[:-1]) + ' and ' + s[-1]


def order_of_work(docs):
    """Score-free checks, freeze, pre-run check, bridge, label-blind predict, score, seal, audit, interpretation check,
    ceiling recount: each before the next."""
    freeze, pre, run, seal = docs['freeze'], docs['preRunCheck'], docs['runReceipt'], docs['seal']
    audit, chk, add = docs['audit'], docs['interpretationCheck'], docs['ceilingAddendum']
    stages = run['stages_in_order']
    names = [s['stage'] for s in stages]
    require(names[:3] == ['bridge', 'predict (label-blind)', 'score'] and all(s['exit_status'] == 0 and s['pass'] is True
                                                                              for s in stages[:3]),
            'the stages did not run bridge, predict, score in order, each passing')
    starts = [when(s['started_utc']) for s in stages[:3]]
    times = [when(freeze['frozen_at_utc']), when(pre['reviewed_at']), *starts, when(seal['sealed_at']),
             when(audit['audited_at']), when(add['audited_at'])]
    require(all(a < b for a, b in zip(times, times[1:])), 'the order of work is not freeze, pre-run check, bridge, '
                                                         'predict, score, seal, audit, ceiling recount')
    require(chk['reviewed_at'] >= audit['audited_at'][:10] and chk['reviewed_at'] <= add['audited_at'][:10],
            'the interpretation check does not sit between the audit and the ceiling recount')
    return {'frozen': times[0]}


# ---------------------------------------------------------------------------- the build
def build(manifest_bytes):
    manifest = json.loads(manifest_bytes)
    docs = load(manifest)
    return assemble(manifest, docs, manifest_bytes)


def assemble(manifest, docs, manifest_bytes):
    require(manifest['release_id'] == RELEASE_ID and manifest['payload']['schema_version'] == SCHEMA
            and manifest['payload']['file'] == FILE, 'the manifest names another release')
    owner_decisions(manifest, docs)
    require(isinstance(docs.get('ceilingAddendum'), dict) and docs['ceilingAddendum'].get('pass') is True,
            'no passing ceiling recount: the higher, equal and lower split cannot print, so nothing is exported')
    rec = manifest['records']
    pin = {k: rec[k]['sha256'] for k in RECORDS}
    agg, audit, add, chk = docs['aggregate'], docs['audit'], docs['ceilingAddendum'], docs['interpretationCheck']
    pre, proto, qc, bridge = docs['preRunCheck'], docs['protocol'], docs['qcAggregate'], docs['bridge']
    predict, seal, run, freeze, cap = docs['predict'], docs['seal'], docs['runReceipt'], docs['freeze'], docs['figshareCapture']
    dq, dc = docs['dataQuality'], docs['datasetChecks']
    E = dq['eldbeta']
    for d in (agg, audit, add, chk, pre, qc, bridge, predict, seal, run):
        require(d.get('experiment') == 'e6-eldbeta-full', 'a record of another experiment')
    require(proto['experiment_id'] == freeze['experiment_id'] == 'e6-eldbeta-full', 'a protocol of another experiment')

    # ---- identity: one protocol, one freeze, one aggregate through every record
    p_sha, f_sha = pin['protocol'], pin['freeze']
    require(agg['protocol_sha256'] == freeze['protocol_sha256'] == bridge['protocol_sha256'] == predict['protocol_sha256']
            == run['binding']['protocol_sha256'] == seal['binding']['protocol_sha256'] == audit['binding']['protocol_sha256']
            == p_sha, 'the records name different protocols')
    require(run['binding']['freeze_sha256'] == seal['binding']['freeze_sha256'] == audit['binding']['freeze_sha256'] == f_sha,
            'the records name different freezes')
    require(run['binding']['amendments'] == [] and proto['amendments'] == [] and agg['run_facts']['amendments'] == [],
            'the protocol was amended')
    require(run['status'] == 'complete' and seal['status'] == 'complete', 'the run or the seal is not complete')
    require(agg['predictions_combined_sha256'] == predict['predictions_combined_sha256']
            == seal['binding']['predictions_combined_sha256'] == audit['binding']['predictions_combined_sha256'],
            'the predictions the aggregate scored are not the sealed ones')
    require(predict['labels_read'] is False and predict['stage'] == 'predict (label-blind)'
            and predict['participants_predicted'] == 100 and predict['independent_checks']['pass_'] is True,
            'the predictions were not made label-blind')
    stage_records = agg['run_facts']['stage_records_sha256']
    require(stage_records == {'bridge.json': pin['bridge'], 'predict.json': pin['predict'],
                              'qc-aggregate.json': pin['qcAggregate']}, 'the aggregate names other stage records')
    require(proto['data']['qc_aggregate_sha256'] == pin['qcAggregate']
            and qc['qc_report_sha256'] == freeze['qc_report_sha256'] == proto['data']['qc_report_sha256'],
            'the score-free checks are not the ones the protocol froze')
    require(qc['scores_computed'] is False and qc['stage'] == 'qc (score-free)', 'the file checks computed a score')
    pre_bound = run['binding']['pre_execution_review']
    require(pre['pass'] is True and pre['blockers'] == [] and pre['major_issues'] == [] and pin['preRunCheck'] in pre_bound,
            'the pre-run check did not pass the frozen protocol')
    require(pre['reviewed_artifacts']['protocol.json'].startswith(p_sha) and pre['reviewed_artifacts']['freeze.json'] == f_sha,
            'the pre-run check read another protocol')
    require(bridge['pass'] is True and bridge['file_checks']['pass'] is True and bridge['cca']['pass'] is True
            and bridge['file_checks']['source_sha256'] == manifest['published']['dataQuality']['sha256'],
            'the bridge did not pass on the released page counts')
    order_of_work(docs)

    # ---- the independent audit: pass, on these files, every cohort value recomputed
    require(audit['pass'] is True and audit['verdict'] == 'PASS' and audit['failed_checks'] == []
            and all(c['result'] == 'PASS' for c in audit['checks']), 'the independent audit did not pass')
    af = audit['audited_files_sha256']
    require(af == {'aggregate.json': pin['aggregate'], 'seal.json': pin['seal'], 'protocol.json': p_sha, 'freeze.json': f_sha,
                   'bridge.json': pin['bridge'], 'predict.json': pin['predict'], 'qc-aggregate.json': pin['qcAggregate'],
                   'run-receipt.json': pin['runReceipt']}, 'the audit read other files')
    ac = {c['id']: c for c in audit['checks']}
    R = audit['recomputed_cohort_values']
    P = agg['primary']
    for key in ('cca_mean_accuracy_percent', 'fbcca_mean_accuracy_percent', 'fbcca_minus_cca_pp'):
        require(R[key]['mean'] == P[key]['mean'] and R[key]['ci95'] == P[key]['ci95'], f'{key}: the audit recomputed another value')
    sec = agg['secondary_descriptive']
    require(R['chance_percent'] == agg['chance']['level_percent']
            and R['binomial_threshold_correct_of_63'] == sec['binomial_threshold_correct_of_63']
            and R['people_at_or_above_threshold'] == sec['people_above_binomial_threshold'] == ac['D6-person-counts-D45']['people_at_or_above_threshold']
            and R['people_fbcca_vs_cca'] == sec['people_fbcca_vs_cca'] == ac['D6-person-counts-D45']['people_fbcca_vs_cca'],
            'the secondary counts are not the audit’s recount')
    require(R['participants_run'] == agg['cohort']['participants_run'] and R['participants_scored'] == agg['cohort']['participants_scored']
            and R['participants_excluded'] == agg['cohort']['participants_excluded'], 'the audit recounted another cohort')
    require(ac['D3-bootstrap-exact']['endpoints_bit_identical'] is True
            and ac['D3-bootstrap-exact']['index_matrix_sha256'] == agg['bootstrap']['index_matrix_sha256'],
            'the audit did not reproduce the bootstrap exactly')
    trials_total = agg['file_checks_all_participants']['page_checks_64ch']['trials_checked']
    require(ac['C4-windows-from-raw']['windows_bit_identical'] == trials_total
            and ac['C2-recompute-cca-all']['predictions_agree'] == ac['C2-recompute-cca-all']['trials'] == trials_total
            and ac['C3-recompute-fbcca-all-m6']['predictions_agree'] == ac['C3-recompute-fbcca-all-m6']['trials'] == trials_total,
            'the audit did not re-cut every window and reproduce every prediction')
    require(ac['E1-file-checks-from-raw']['fields_equal'] and all(ac['E1-file-checks-from-raw']['fields_equal'].values()),
            'the audit did not re-read the file checks from the raw archives')

    # ---- the ceiling recount (P2): required; the split and its caveat print only with it
    require(isinstance(add, dict) and add.get('pass') is True and add.get('stage') == 'audit addendum',
            'no passing ceiling recount: the higher, equal and lower split cannot print, so nothing is exported')
    require(add['inputs_sha256']['aggregate'] == pin['aggregate'] and add['inputs_sha256']['audit'] == pin['audit']
            and add['inputs_sha256']['seal'] == pin['seal'], 'the ceiling recount read other records')
    require(all(c['result'] == 'PASS' for c in add['checks']), 'a check of the ceiling recount failed')
    split = sec['people_fbcca_vs_cca']
    addc = {c['id']: c for c in add['checks']}
    require(addc['B3-split-equals-audit']['people_fbcca_vs_cca'] == split, 'the ceiling recount found another split')
    require(add['people_equal'] == split['equal'] == addc['C1-equal-count']['people_equal']
            and add['people_equal_at_63_of_63_both'] == add['people_equal'] == addc['C2-equal-group-at-ceiling']['people_equal_at_63_of_63_both']
            and add['equal_group_all_at_ceiling'] is True, 'the equal group is not all at 63 of 63 under both decoders')
    require(addc['B1-decode-reproduces-seal']['cca_predictions_agree'] == addc['B1-decode-reproduces-seal']['fbcca_predictions_agree']
            == trials_total, 'the ceiling recount did not reproduce every sealed prediction')

    # ---- the interpretation check: the release status
    require(chk['pass'] is True and chk['verdict'].startswith('PASS.'), 'the interpretation check did not pass')
    ra = chk['reviewed_artifacts_sha256']
    for name, key in (('aggregate.json', 'aggregate'), ('audit.json', 'audit'), ('protocol.json', 'protocol'),
                      ('freeze.json', 'freeze'), ('seal.json', 'seal'), ('bridge.json', 'bridge'), ('predict.json', 'predict'),
                      ('qc-aggregate.json', 'qcAggregate'), ('run-receipt.json', 'runReceipt')):
        require(ra[name] == pin[key], f'the interpretation check read another {name}')
    require(ra['site/src/data/data-quality-update.json'].startswith(manifest['published']['dataQuality']['sha256']),
            'the interpretation check read another data-quality-update.json')
    status = 'released'

    # ---- cohort
    c = agg['cohort']
    fc = agg['file_checks_all_participants']
    people = c['participants_scored']
    tars = [f for f in cap['files'] if re.fullmatch(r'S\d+\.tar\.gz', f['name'])]
    require(c['participants_published_in_dataset'] == c['participants_run'] == people == len(tars)
            == proto['cohort']['participants_in_dataset'] == predict['participants_predicted'] == 100,
            'the cohort is not every published participant')
    require(c['participants_excluded'] == agg['exclusions']['participants_excluded'] == 0
            and agg['exclusions']['excluded_people_by_reason'] == {}, 'a participant was excluded')
    require(people >= 10, 'counts of people need a cohort of 10 or more (D45)')
    targets, trials_each = c['targets'], c['trials_per_participant']
    require(trials_each % targets == 0, 'trials per participant are not whole blocks of targets')
    blocks_each = trials_each // targets
    require(fc['blocks_read'] == people * blocks_each and trials_total == people * trials_each, 'blocks × targets × people ≠ trials')
    require(f'each target once per block ({blocks_each} per participant)' in agg['chance']['basis'], 'the chance basis')
    stated(proto['metrics']['chance'], f'{blocks_each} trials per target per person', 'balanced targets')
    stated(proto['cohort']['inclusion_rule'], 'whole-participant exclusion, no trial dropping, no repair', 'exclusion rule')
    stated(agg['exclusions']['rule'], 'no trial dropping, no repair', 'exclusion rule')
    T = Ties()
    cohort = {
        'participants_published': T.count(c['participants_published_in_dataset'], 'cohort.participants_published'),
        'participants_run': T.count(c['participants_run'], 'cohort.participants_run'),
        'participants_scored': T.count(people, 'cohort.participants_scored'),
        'participants_excluded': T.count(c['participants_excluded'], 'cohort.participants_excluded'),
        'blocks': T.count(fc['blocks_read'], 'cohort.blocks'),
        'blocks_each': T.count(blocks_each, 'cohort.blocks_each'),
        'trials': T.count(trials_total, 'cohort.trials'),
        'trials_each': T.count(trials_each, 'cohort.trials_each'),
        'targets': T.count(targets, 'cohort.targets'),
        'trials_per_target_each': T.count(blocks_each, 'cohort.trials_per_target_each'),
        'complete_cohort': people == c['participants_published_in_dataset'],
        'exclusion_rule': 'whole participant, fixed before scoring; no trial dropped and no repair',
    }

    # ---- result
    cca, fb, diff = P['cca_mean_accuracy_percent'], P['fbcca_mean_accuracy_percent'], P['fbcca_minus_cca_pp']
    for label, v in (('cca', cca), ('fbcca', fb), ('difference', diff)):
        lo, hi = v['ci95']
        require(lo <= v['mean'] <= hi, f'{label}: the mean lies outside its interval')
        require(all(on_grid(x) for x in (v['mean'], lo, hi)), f'{label}: not a count of correct trials over 63')
    require(abs(diff['mean'] - (fb['mean'] - cca['mean'])) <= TOL, 'the paired difference is not the difference of the means')
    chance = agg['chance']['level_percent']
    require(chance == 100 / targets and Fraction(chance) != 0, 'chance is not one in the number of targets')
    require(ac['D5-chance-and-binomial']['chance_percent'] == chance, 'the audit states another chance level')
    result = {
        'metric': f'mean participant accuracy; with {WORDS[blocks_each]} trials per target for every participant it equals '
                  'balanced accuracy in this cohort',
        'cca_pct': T.settle(cca['mean'], 'acc', 'result.cca_pct'),
        'cca_interval_95_pct': [T.settle(cca['ci95'][0], 'acc', 'result.cca_interval_95_pct lower'),
                                T.settle(cca['ci95'][1], 'acc', 'result.cca_interval_95_pct upper')],
        'fbcca_pct': T.settle(fb['mean'], 'acc', 'result.fbcca_pct'),
        'fbcca_interval_95_pct': [T.settle(fb['ci95'][0], 'acc', 'result.fbcca_interval_95_pct lower'),
                                  T.settle(fb['ci95'][1], 'acc', 'result.fbcca_interval_95_pct upper')],
        'fbcca_minus_cca_pp': T.settle(diff['mean'], 'pp', 'result.fbcca_minus_cca_pp'),
        'fbcca_minus_cca_interval_95_pp': [T.settle(diff['ci95'][0], 'pp', 'result.fbcca_minus_cca_interval_95_pp lower'),
                                           T.settle(diff['ci95'][1], 'pp', 'result.fbcca_minus_cca_interval_95_pp upper')],
        'interval_excludes_zero': diff['ci95'][0] > 0 or diff['ci95'][1] < 0,
        'chance_pct': T.settle(chance, 'acc', 'result.chance_pct'),
        'chance_basis': f'one in {WORDS[targets]} balanced targets',
    }
    require(result['interval_excludes_zero'] is True, 'the paired interval holds zero')

    # ---- interval
    b, sb = agg['bootstrap'], proto['statistics']['bootstrap']
    require(b['paired'] is True and b['unit'] == sb['unit'] == 'participant' and b['interval'] == 'percentile 2.5-97.5'
            and sb['interval'] == 'percentile 2.5 and 97.5' and b['draws'] == sb['draws'] and b['seed'] == sb['seed'],
            'the bootstrap is not the protocol’s paired participant percentile bootstrap')
    lo_q, hi_q = (Fraction(x) for x in re.fullmatch(r'percentile ([\d.]+)-([\d.]+)', b['interval']).groups())
    level = float((hi_q - lo_q) / 100)
    require(level == 0.95, 'the interval is not the central 95%')
    interval = {'kind': 'paired participant bootstrap percentile interval', 'level': level,
                'resamples': T.count(b['draws'], 'interval.resamples'), 'seed': b['seed'], 'unit': 'participant',
                'descriptive': True, 'test': False}

    # ---- secondary counts (D53, D45; audited)
    thr = sec['binomial_threshold_correct_of_63']
    d5 = ac['D5-chance-and-binomial']
    p = Fraction(1, targets)
    alpha = Fraction(5, 100)
    k_min = min(k for k in range(trials_each + 1) if binomial_tail(k, trials_each, p) <= alpha)
    require(thr == k_min == d5['threshold'], 'the binomial threshold is not the smallest k with P(X ≥ k) ≤ 5%')
    p_at, p_below = binomial_tail(thr, trials_each, p), binomial_tail(thr - 1, trials_each, p)
    require(abs(float(p_at) - d5['p_at_least_12']) <= 1e-15 and abs(float(p_below) - d5['p_at_least_11']) <= 1e-15,
            'the tail probabilities do not recompute')
    stated(proto['metrics']['binomial_reference'], f'(computed: {thr})', 'binomial reference')
    above = sec['people_above_binomial_threshold']
    require(all(whole(v) and 0 <= v <= people for v in above.values()) and set(above) == {'cca', 'fbcca'}, 'threshold counts')
    require(set(split) == {'higher', 'equal', 'lower'} and sum(split.values()) == people
            and all(whole(v) for v in split.values()), 'the split does not cover the cohort')
    secondary = {
        'descriptive': True, 'approved_by': 'D53', 'audited': True,
        'threshold': {'correct': T.count(thr, 'secondary.threshold.correct'),
                      'of': T.count(trials_each, 'secondary.threshold.of'),
                      'one_sided_alpha': float(alpha),
                      'one_sided_alpha_pct': T.count(int(alpha * 100), 'secondary.threshold.one_sided_alpha_pct'),
                      'p_at_threshold': d5['p_at_least_12'], 'p_one_below': d5['p_at_least_11'],
                      'corrected_across_people': False},
        'people_at_or_above_threshold': {'cca': T.count(above['cca'], 'people_at_or_above_threshold.cca'),
                                         'fbcca': T.count(above['fbcca'], 'people_at_or_above_threshold.fbcca'),
                                         'of': T.count(people, 'people_at_or_above_threshold.of')},
        'people_fbcca_vs_cca': {'higher': T.count(split['higher'], 'people_fbcca_vs_cca.higher'),
                                'equal': T.count(split['equal'], 'people_fbcca_vs_cca.equal'),
                                'lower': T.count(split['lower'], 'people_fbcca_vs_cca.lower'),
                                'of': T.count(people, 'people_fbcca_vs_cca.of'),
                                'equal_all_at_63_of_63_both': add['equal_group_all_at_ceiling'] is True
                                and add['people_equal_at_63_of_63_both'] == split['equal']},
    }
    require(secondary['people_fbcca_vs_cca']['equal_all_at_63_of_63_both'] is True and trials_each == 63,
            'the equal group is not at 63 of 63')

    # ---- method, from the frozen protocol
    W = proto['windows_channels_preprocessing']
    M = proto['methods']
    channels = W['channels']
    hz = W['sampling_rate_hz']
    require(hz == 1000 and W['window_seconds'] == 3.0 and W['latency_samples'] == 140 and len(channels) == 9,
            'the window is not 3 s at 1,000 Hz from 140 samples, on nine channels')
    stated(W['window'], '140 samples is an analysis convention, not a measured latency', 'window offset')
    stated(W['preprocessing_cca'], 'no filter', 'CCA filter')
    stated(W['preprocessing_cca'], 'population standardisation', 'CCA standardisation')
    stated(W['preprocessing_fbcca'], 'window-local only', 'FBCCA window-local')
    sb_ = M['fbcca']['sub_bands']
    lows = [lo for lo, _ in sb_['passband_hz']]
    highs = {hi for _, hi in sb_['passband_hz']}
    require(len(highs) == 1, 'one upper band edge')
    stated(sb_['design'], 'cheb1ord', 'Chebyshev type I')
    stated(sb_['design'], 'zero-phase sosfiltfilt', 'zero-phase')
    require(M['cca']['harmonics'] == [1, 2, 3] and M['cca']['fitted_parameters'] == 0 and M['fbcca']['fitted_parameters'] == 0
            and M['fbcca']['harmonics'] == 5 and M['fbcca']['sub_band_count'] == len(lows) == 7, 'the decoder recipes')
    stated(M['cca']['id'], 'CCA-RAW-H3', 'CCA recipe')
    stated(M['fbcca']['id'], 'FBCCA-M3-N7-H5', 'FBCCA recipe')
    stated(M['fbcca']['weights'], 'k^-1.25 + 0.25', 'FBCCA weights')
    stated(M['fbcca']['adaptation_from_e1'], 'runs at the native 1000 Hz with no resampling', 'FBCCA rate')
    stated(agg['labels']['fbcca'], 'FBCCA-M3-N7-H5, realised at the native 1000 Hz', 'FBCCA label')
    stated(agg['labels']['contrast'], f'recipe contrast ({len(lows)} sub-bands with {M["fbcca"]["harmonics"]} harmonics '
                                      f'against unfiltered CCA with {len(M["cca"]["harmonics"])} harmonics)', 'recipe contrast')
    reasons = {x['id']: x['finding'] for x in chk['reasons']}
    require('/methods/fbcca/' in reasons['R7-fbcca-label'], 'the filter-bank CCA code is not the method page’s')
    method = {
        'channels': channels,
        'sampling_hz': T.count(hz, 'method.sampling_hz'),
        'window_s': T.count(int(W['window_seconds']), 'method.window_s'),
        'window_offset_samples': T.count(W['latency_samples'], 'method.window_offset_samples'),
        'window_offset_note': 'an analysis convention rather than a measured latency',
        'training_free': True,
        'tuning': False,
        'trials_dropped': fc['page_checks_64ch']['trials_dropped'],
        'cca': {'recipe': 'CCA-RAW-H3', 'harmonics': T.count(len(M['cca']['harmonics']), 'method.cca.harmonics'),
                'filter': 'none; columns standardised'},
        'fbcca': {'recipe': 'FBCCA-M3-N7-H5', 'label': FBCCA_LABEL.format(hz=f'{hz:,}'),
                  'sub_bands': T.count(len(lows), 'method.fbcca.sub_bands'),
                  'band_low_hz': [T.count(x, f'method.fbcca.band_low_hz[{i}]') for i, x in enumerate(lows)],
                  'band_high_hz': T.count(int(highs.pop()), 'method.fbcca.band_high_hz'),
                  'harmonics': T.count(M['fbcca']['harmonics'], 'method.fbcca.harmonics'),
                  'weights': 'k^−1.25 + 0.25', 'filter': 'Chebyshev type I, zero-phase inside each window only',
                  'realised_at_hz': T.count(hz, 'method.fbcca.realised_at_hz'), 'code': 'the code behind /methods/fbcca/'},
    }
    require(method['trials_dropped'] == 0, 'a trial was dropped')

    # ---- intake: the file checks on every participant
    require(qc['archives'] == fc['archives'] and qc['blocks_read'] == fc['blocks_read'] and qc['gdf_layout'] == fc['gdf_layout']
            and qc['analysis_checks_9ch'] == fc['analysis_checks_9ch'] and qc['page_checks_64ch'] == fc['page_checks_64ch']
            and qc['nonfinite_location'] == fc['nonfinite_location'] and qc['mat_reported'] == fc['mat_reported'],
            'the aggregate’s file checks are not the score-free checks')
    arch, p64, p9, nf, gdf, mat = (fc['archives'], fc['page_checks_64ch'], fc['analysis_checks_9ch'], fc['nonfinite_location'],
                                   fc['gdf_layout'], fc['mat_reported'])
    require(arch['expected'] == arch['present_and_md5_verified'] == arch['readable_with_expected_members'] == people,
            'every archive verified and readable')
    require(p64['trials_passing'] == p64['trials_checked'] == trials_total and p64['trials_failing_by_reason'] == {}
            and p9['trials_eligible'] == p9['trials_checked'] == trials_total and p9['trials_failing_by_reason'] == {},
            'every trial passes both checks')
    depositor = [f for f in tars if not f.get('computed_md5')]
    require(len(depositor) == 1 and depositor[0].get('supplied_md5'), 'one archive checked against its depositor’s MD5')
    gdf_version = re.search(r'raw GDF (\d+\.\d+) recordings', proto['data']['route'])
    require(gdf_version, 'the GDF version')
    recorded = re.fullmatch(r'not (\d+) channels or not (\d+) Hz', proto['cohort']['excluding_findings']['gdf_contract'])
    require(recorded and int(recorded[2]) == hz and nf['runs_all_64_channels'] == nf['runs']
            and int(recorded[1]) == 64, 'every recording has 64 channels at 1,000 Hz')
    stated(proto['data']['route'], 'read as streams with the header calibration applied', 'header calibration')
    stated(proto['data']['route'], 'never analysed', 'MATLAB epochs')
    require([len(gdf[k]) for k in ('unit_codes', 'samples_per_record', 'event_modes')] == [1, 1, 1], 'one GDF layout')
    require(gdf['samples_per_record'][0] == hz, 'one-second data records')
    require(len(set(mat.values())) == 1 and mat['read'] == people, 'every MATLAB record agrees')
    require(nf['runs'] == nf['blocks_with_nonfinite'] == nf['runs_all_64_channels'] == nf['runs_touching_recording_end']
            == nf['runs_within_final_record'] and nf['runs_by_position'] == {'after_last_window': nf['runs']}
            and nf['blocks_with_nonfinite'] <= fc['blocks_read'], 'the non-finite runs are not located as stated')
    require(p64['nonfinite_values_in_analysed_windows'] == 0, 'a non-finite value inside an analysed window')
    require(ac['E1-file-checks-from-raw']['runs_every_value_nonfinite'] is True, 'the runs are not wholly non-finite')
    stated(proto['data']['converter']['role'], 'never executed', 'converter')
    stated(proto['data']['converter']['source'], 'figshare.17260877 (version 6', 'converter record')
    stated(proto['data']['converter']['source'], 'CC BY 4.0', 'converter licence')
    reading = 'consistent with padding of the last data record; left as recorded'
    require(any('consistent with padding of the last data record' in o for o in audit['observations'])
            and 'is as far as the evidence goes' in reasons['R5-nonfinite-located'], 'the non-finite reading')
    intake = {
        'text': f'One GDF {gdf_version[1]} recording per block, read with the header calibration applied; every archive was '
                f'checked against its MD5, {WORDS[len(depositor)]} of them against the value its depositor supplied; the '
                'derived MATLAB epochs were only checked for agreement and never analysed.',
        'archives': {'expected': T.count(arch['expected'], 'intake.archives.expected'),
                     'verified': T.count(arch['present_and_md5_verified'], 'intake.archives.verified'),
                     'readable': T.count(arch['readable_with_expected_members'], 'intake.archives.readable')},
        'blocks_read': T.count(fc['blocks_read'], 'intake.blocks_read'),
        'channels_recorded': T.count(int(recorded[1]), 'intake.channels_recorded'),
        'channels_analysed': T.count(len(channels), 'intake.channels_analysed'),
        'trials_64ch': {'checked': T.count(p64['trials_checked'], 'intake.trials_64ch.checked'),
                        'passing': T.count(p64['trials_passing'], 'intake.trials_64ch.passing')},
        'trials_9ch': {'checked': T.count(p9['trials_checked'], 'intake.trials_9ch.checked'),
                       'passing': T.count(p9['trials_eligible'], 'intake.trials_9ch.passing')},
        'trials_dropped': T.count(p64['trials_dropped'], 'intake.trials_dropped'),
        'gdf': {'version': gdf_version[1], 'unit_code': gdf['unit_codes'][0],
                'samples_per_record': T.count(gdf['samples_per_record'][0], 'intake.gdf.samples_per_record'),
                'event_mode': gdf['event_modes'][0], 'max_onset_residual_s': gdf['max_onset_residual_s']},
        'mat_records_agreeing': T.count(mat['read'], 'intake.mat_records_agreeing'),
        'mat_records_analysed': False,
        'non_finite': {'values': T.count(p64['nonfinite_values_outside_analysed_windows'], 'intake.non_finite.values'),
                       'in_analysed_windows': T.count(p64['nonfinite_values_in_analysed_windows'], 'intake.non_finite.in_analysed_windows'),
                       'runs': T.count(nf['runs'], 'intake.non_finite.runs'),
                       'blocks_with_a_run': T.count(nf['blocks_with_nonfinite'], 'intake.non_finite.blocks_with_a_run'),
                       'blocks': T.count(fc['blocks_read'], 'intake.non_finite.blocks'),
                       'runs_per_affected_block': T.count(nf['runs'] // nf['blocks_with_nonfinite'],
                                                          'intake.non_finite.runs_per_affected_block'),
                       'all_64_channels': nf['runs_all_64_channels'] == nf['runs'],
                       'after_last_window': nf['runs_by_position'] == {'after_last_window': nf['runs']},
                       'ends_at_recording_end_in_final_record': nf['runs_touching_recording_end'] == nf['runs_within_final_record'] == nf['runs'],
                       'run_length_samples': [T.count(n, f'intake.non_finite.run_length_samples[{i}]')
                                              for i, n in enumerate(nf['run_length_samples_min_max'])],
                       'reading': reading},
    }
    require(nf['runs'] % nf['blocks_with_nonfinite'] == 0, 'runs per affected block')

    # ---- how it was checked
    c4 = ac['C4-windows-from-raw']['windows_bit_identical']
    how_checked = [
        {'id': 'files-before-freeze', 'state': 'pass',
         'text': 'Every participant file was read and checked, with no score, before the protocol was frozen.'},
        {'id': 'pre-run-review', 'state': 'pass',
         'text': 'An independent review passed the frozen protocol before any score.'},
        {'id': 'bridge', 'state': 'pass',
         'text': 'A bridge reproduced this page’s one-participant file counts and the earlier one-participant CCA count '
                 'exactly.'},
        {'id': 'sealed-before-scoring', 'state': 'pass',
         'text': 'Predictions were sealed without reading labels, then scored.'},
        {'id': 'independent-audit', 'state': 'pass',
         'text': f'An independent audit re-cut all {c4:,} windows from the raw archives, recomputed every prediction with '
                 'its own code and reproduced the bootstrap exactly.'},
        {'id': 'interpretation-review', 'state': 'pass',
         'text': 'An independent review checked the figures and the wording against the audit aggregate.'},
    ]

    # ---- caveats (topics §3, §5.3; D53 with the ceiling recount)
    freqs = [Fraction(str(x)) for x in json.loads(re.search(r'FREQUENCIES = (\[[^\]]+\])', W['labels'])[1])]
    require(len(freqs) == targets, 'nine candidate frequencies')
    h_fb, h_cca = M['fbcca']['harmonics'], len(M['cca']['harmonics'])
    both, fb_only = shared_harmonics(freqs, h_cca), shared_harmonics(freqs, h_fb)
    g3 = ac['G3-label-numbers']
    require(both == g3['shared_harmonics_hz_3'] and fb_only == g3['shared_harmonics_hz_5'], 'shared candidate harmonics')
    extra = [h for h in fb_only if h not in both]
    mains = Fraction(10) * h_fb
    require(Fraction(10) in freqs and mains == 50, 'the fifth harmonic of 10 Hz')
    require(any(f'the 5th harmonic of 10 Hz is {mains} Hz, the power-line frequency (hardware notch at {mains} Hz)' in x
                for x in proto['risks_and_limits']), 'mains')
    ring = g3['ringing_s']
    ring_print = sr.site(ring, 'num1')
    require(ring > W['window_seconds'] and ring_print == sr.rule(ring, 'num1') == '3.5', 'the lowest sub-band rings past the window')
    stated(W['calibration'], 'both decoders are invariant to any per-channel affine calibration', 'scale')
    caveats = [
        {'id': 'recipe', 'text': f'Filter-bank CCA minus CCA compares two fixed recipes, {WORDS[len(lows)]} sub-bands with '
                                 f'{WORDS[h_fb]} harmonics against unfiltered CCA with {WORDS[h_cca]}, so it does not '
                                 'isolate the filter bank.'},
        {'id': 'native-rate', 'text': 'Filter-bank CCA ran with the code behind the filter-bank CCA method page, its filters '
                                      f'designed at the recordings’ native {hz:,} Hz; the lowest sub-band rings for about '
                                      f'{ring_print} seconds, longer than the {method["window_s"]}-second window, so the '
                                      'value is not comparable with filter-bank CCA values on BETA.'},
        {'id': 'mains', 'text': f'The {ORDINALS[h_fb]} harmonic of 10 Hz is {mains} Hz, the mains frequency the amplifier '
                                f'notch-filters, and candidate harmonics coincide at {hz_list(both)} Hz for both decoders '
                                f'and at {hz_list(extra)} Hz for filter-bank CCA; the references were left unchanged.'},
        {'id': 'window', 'text': f'The window is {method["window_s"]} seconds from {method["window_offset_samples"]} samples '
                                 'after each event marker, an analysis convention rather than a measured latency; the '
                                 'filtering runs forward and backward inside each window, so the pipeline is offline and '
                                 'gives no response-time or information-transfer-rate figure.'},
        {'id': 'scale', 'text': 'Neither decoder depends on a per-channel amplitude scale.'},
        {'id': 'own-pipeline', 'text': 'The pipeline is BCI Report’s fixed recipe and does not reproduce the data '
                                       'descriptor’s processing.'},
        {'id': 'other-datasets', 'text': 'Targets, people, window length, sampling rate and preprocessing differ from BETA and '
                                         'the other SSVEP cases, so absolute accuracies across datasets are not comparable.'},
        {'id': 'threshold', 'text': f'The {thr}-of-{trials_each} threshold is a per-person one-sided '
                                    f'{secondary["threshold"]["one_sided_alpha_pct"]}% binomial with no correction across '
                                    f'the {people} people.'},
        {'id': 'ceiling', 'text': f'The {add["people_equal_at_63_of_63_both"]} participants counted as equal are at '
                                  f'{trials_each} of {trials_each} under both decoders.'},
    ]
    require(caveats[-1]['text'] == 'The 11 participants counted as equal are at 63 of 63 under both decoders.',
            'the ceiling caveat')

    # ---- what the release keeps and closes from the released files
    require(dq['release_id'] == 'data-quality-update-20261020' and E['id'] == 'eldbeta', 'the released data-quality file')
    require(len(E['holds']) == 4 and 'MATLAB epochs were not used' in E['holds'][0]
            and 'header calibration applied' in E['holds'][1] and 'neither located nor explained' in E['holds'][2]
            and 'other 99' in E['holds'][3], 'the released eldBETA holds are not the four the plan names')
    hold = dq['holds'][0]
    require(hold['case'] == 'eldbeta' and hold['id'] == 'eldbeta-one-participant-score', 'the hold this release closes')
    one = dc['one_person']
    cases_now = [x for x in one['cases'] if x != 'eldbeta']
    order = dc['placement']['page_order']
    require(one['cases'][0] == 'eldbeta' and cases_now == ['damm', 'nebula']
            and dc['placement']['one_person_lead_before'] == 'eldbeta'
            and order.index('eldbeta') + 1 == order.index(cases_now[0]), 'the one-person cases and the page order')
    supersedes = {
        'file': 'data-quality-update.json', 'release_id': dq['release_id'], 'case': 'eldbeta',
        'page_no_longer_prints': ['status_text', 'holds[2]', 'holds[3]', 'rights.attribution', 'rights.privacyReview', 'counts'],
        'one_person': {'file': 'dataset-checks-update.json', 'cases_now': cases_now, 'lead_before': cases_now[0]},
        'hold_closed': hold['id'],
    }

    # ---- rights: the released record, its attribution and privacy sentence changed (handoff §10)
    r = E['rights']
    terms = r['terms']
    lic = cap['license']
    require(pin['figshareCapture'] == terms['data_licence']['capture_sha256'] == proto['data']['input_hashes']['figshare_api_capture_sha256'],
            'the Figshare capture is not the one the released rights record names')
    require(lic['name'] == r['license'] == terms['data_licence']['value'] == 'CC BY 4.0' and lic['url'] == r['licenseUrl']
            and cap['version'] == terms['data_licence']['pinned_version'] == proto['data']['figshare_version'] == 3
            and proto['data']['versions_listed_on_2026_11_05'] == terms['data_licence']['versions_listed'] == 3
            and cap['doi'] == '10.6084/m9.figshare.18032669.v3' and cap['title'] == TITLE, 'the record’s licence or version')
    authors = [a['full_name'] for a in cap['authors']]
    head = f'{", ".join(authors[:-1])} and {authors[-1]} · {TITLE}, figshare, doi:{cap["doi"]}, {lic["name"]}.'
    require(r['attribution'].startswith(head), 'the released attribution names other authors')
    require(any(f['title'] == 'National Natural Science Foundation of China (No. 62171473)' for f in cap['funding_list']),
            'the funding line')
    prefix = r['attribution'].split(' Modifications: ')[0]
    require(prefix.endswith('Funding: National Natural Science Foundation of China (No. 62171473).'), 'the attribution prefix')
    attribution = f'{prefix} {MODIFICATIONS} {ENDORSEMENT}'
    ce = E['consent_and_ethics']
    require(r['privacyReview'].startswith(f'{ce["ethics_approval"]["statement"]} {ce["informed_consent"]["statement"]} '),
            'the released privacy sentence')
    privacy = (f'{ce["ethics_approval"]["statement"]} {ce["informed_consent"]["statement"]} Published here: file-check counts '
               f'for all {people} participants’ recordings and cohort means with their intervals; no identifier, '
               'per-participant or per-trial value, or signal.')
    reviewed = chk['reviewed_at']
    require(re.fullmatch(r'\d{4}-\d{2}-\d{2}', reviewed), 'the date of the interpretation check')
    rights = {
        'name': r['name'], 'task': r['task'], 'version': r['version'], 'source': r['source'],
        'license': r['license'], 'licenseUrl': r['licenseUrl'],
        'attribution': attribution, 'privacyReview': privacy, 'reviewedAt': reviewed, 'reviewBasis': r['reviewBasis'],
        'terms': terms,
        'method_credits': {'fbcca': 'Chen et al. 2015, doi:10.1088/1741-2560/12/4/046008',
                           'filter_design': 'follows Nakanishi’s MIT-licensed implementation; notice kept',
                           'code_distributed': False},
        'converter_code': {'record': 'Figshare 17260877, version 6', 'licence': 'CC BY 4.0',
                           'use': 'read for lineage only; never executed or published'},
    }

    rounding = sr.rounding_block(T.ties)
    require(sr.known_ties(payload=FILE) == [] and manifest['rounding']['known_ties'] == [] and T.ties == [],
            'this payload has no known ties; a half appeared')

    payload = {
        'schema_version': SCHEMA,
        'release_id': manifest['release_id'],
        'generated_at': manifest['release_date'],
        'status': status,
        'id': 'eldbeta',
        'kind': 'worked_case',
        'section': 'eldbeta',
        'name': 'eldBETA',
        'question': 'What do training-free CCA and filter-bank CCA give across all of eldBETA?',
        'task': f'Which of {WORDS[targets]} flickering targets a participant attends, from a {method["window_s"]}-second '
                'window, with no training data.',
        'placement': {'page': '/topics/data-quality/', 'section': 'eldbeta', 'page_order': order,
                      'one_person_lead_before': cases_now[0], 'one_person_cases': cases_now, 'leaderboard': False,
                      'core_matrix': False, 'dataset_page': None, 'method_links': ['/methods/cca/', '/methods/fbcca/']},
        'cohort': cohort,
        'result': result,
        'interval': interval,
        'secondary': secondary,
        'method': method,
        'intake': intake,
        'how_checked': how_checked,
        'caveats': caveats,
        'holds_kept': E['holds'][:2],
        'supersedes': supersedes,
        'rights': rights,
        'consent_and_ethics': ce,
        'related': {'file': 'data-quality-update.json', 'field': 'eldbeta.related'},
        'not_published': NOT_PUBLISHED,
        'release_record': {'date': manifest['release_date'], 'decision': 'D38, D53'},
        'rounding': rounding,
        'provenance': {
            'manifest_sha256': sha(manifest_bytes),
            'sources': {re.sub(r'(?<!^)(?=[A-Z])', '_', k).lower(): pin[k] for k in RECORDS},
            'protocol_sha256': p_sha,
            'released_files_unchanged': {'data-quality-update.json': manifest['published']['dataQuality']['sha256'],
                                         'dataset-checks-update.json': manifest['published']['datasetChecks']['sha256']},
        },
    }
    require(payload['placement']['section'] == payload['section'] == E['section'], 'the section anchor')
    refuse(payload)
    return payload


def refuse(payload):
    """Keys, values and text that never leave the records."""
    for trail, k in keys(payload):
        if k in COUNT_KEYS:
            continue
        require(not REFUSED_KEY.search(k), f'refused key {trail}')
    for trail, s in strings(payload):
        for name, rx in (('private path', LOCAL_ROOTS), ('host or refused text', REFUSED_TEXT),
                         ('conference or submission', SUBMISSION), ('version label', VERSION_LABEL),
                         ('update word', UPDATE_WORDS), ('ranking word', RANKING), ('workstation', WORKSTATION),
                         ('the earlier one-participant figures', PILOT_FIGURES), ('an archive number', ARCHIVE_ID),
                         ('another filter-bank CCA recipe', OTHER_RECIPE)):
            require(not rx.search(s), f'{trail}: {name}')
        require(not CLAIMS.search(s.replace(TITLE, '')), f'{trail}: a claim the results handoff forbids')
        require(not (BETA_WORD.search(s) and FIGURE.search(s)), f'{trail}: a figure beside BETA')
        require(not re.search(r'[㐀-鿿]', s), f'{trail}: Han characters belong to the site’s Chinese map')
    for trail, v in numbers(payload):
        if isinstance(v, float):
            for bad in (Fraction(26, 63), Fraction(2600, 63)):
                require(abs(Fraction(v) - bad) > Fraction(1, 10 ** 6), f'{trail}: the earlier one-participant score')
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
