"""Independent audit of eldbeta-cohort-update.json: every figure in the served file against the pinned records.

A separate program from export_eldbeta_cohort_update.py. It imports nothing from that export and nothing from
site_rounding.py: it reads the served bytes, the release manifest, the read-only copies of the records the manifest
pins, the two released files as released and the neutral owner decisions, builds its own table of what every number,
flag and null in the served file must be, and compares the two one for one:

- every number, boolean and null in the served file has an expected value here, type included, and every expected
  value is in the file: nothing unaudited, nothing missing;
- the cohort means and intervals from the independent audit's recomputed values, each a whole number of correct
  trials over 63; chance as one in the number of targets; the paired difference and whether its interval excludes zero;
  the binomial threshold and its two tail probabilities recomputed exactly here; the two counts of people from the
  audit's recount, the higher, equal and lower split from the ceiling recount, the equal group at 63 of 63;
- the cohort, the file checks and the non-finite location from the score-free checks, each equal to the aggregate's;
  the method from the frozen protocol; the order of work from the freeze, the pre-run check, the run receipt, the seal,
  the audit and the ceiling recount;
- the texts the page prints with figures in them (the task, the metric, the intake, the checks, the caveats, the
  attribution and the privacy sentence) against this file's own sentences filled from its own figures; the kept holds,
  the rights record and the consent record against the released bytes;
- rounding: every printed string of every printed leaf recomputed twice with this file's own Fraction arithmetic (what
  formatFig's toFixed prints for the stored double, and the exact value, a whole number over 63 or a count, rounded
  half away from zero); the two must agree, and rounding.ties must be exactly the halves found here (none);
- the two served copies are one; the served file names the manifest it was built from and the records' hashes; no
  per-participant, per-trial or per-target key, identifier, earlier one-participant figure, archive number, private
  path, host name, conference word, version label, ranking word or forbidden claim is in it, and no figure stands
  beside BETA or another filter-bank CCA recipe.

    python3 pipeline/publication/audit_eldbeta_cohort_export.py
"""
from __future__ import annotations

import hashlib
import json
import math
import re
import stat
from datetime import datetime
from fractions import Fraction
from math import comb
from pathlib import Path

from ssvep_followups.blocks_cca import REFUSED_TEXT

PROJECT = Path(__file__).resolve().parents[2]
REVIEW = PROJECT / 'research/publication_review_20261106'
MANIFEST = REVIEW / 'eldbeta-cohort-release-manifest.json'
AUDIT = REVIEW / 'eldbeta-cohort-export-audit.json'
SERVED = (PROJECT / 'site/src/data/eldbeta-cohort-update.json', PROJECT / 'site/public/data/eldbeta-cohort-update.json')
HELPER = PROJECT / 'pipeline/publication/site_rounding.py'
MINUS = '−'
GRID = 63          # every cohort accuracy is a count of correct trials over 63 (the mean over 100 people of k/63)

# formatFig, as this audit reads entities.ts: (places, style, suffix) for the formats this file prints; all raw-unit.
FORMAT = {
    'pct2raw': (2, 'js', '%'), 'pct1raw': (1, 'js', '%'),
    'ppr2': (2, 'signed', ' pp'), 'sgr2': (2, 'signed', ''), 'ppr1': (1, 'signed', ' pp'), 'sgr1': (1, 'signed', ''),
}
ACC = ('pct2raw', 'pct1raw')
PP = ('ppr2', 'sgr2', 'ppr1', 'sgr1')
RULE = 'exact value rounded half away from zero at the printed precision'
ENDORSEMENT = 'Derived analysis by BCI Report; not endorsed by the authors.'
TITLE = 'eldBETA: A Large Eldercare-oriented Benchmark Database of SSVEP-BCI for the Aging Population'
ABSENT_KEYS = ('per_participant', 'per_person', 'per_trial', 'participant_id', 'participant_ids', 'ids', 'age', 'gender',
               'bciq', 'snr', 'predictions', 'scores', 'confusions', 'per_target_accuracy', 'ceiling_counts',
               'bridge_participant_score', 'seconds', 'host')
FORBIDDEN_TEXT = (
    ('a private path', re.compile(r'/(?:Volumes|Users|home|mnt|media|private|tmp|srv|root)/|(?:^|[\s(])~/', re.I)),
    ('a host or refused name', REFUSED_TEXT),
    ('a conference or submission word', re.compile(r'ICLR|OpenReview|NeurIPS|submission|conference|anonymous', re.I)),
    ('a ranking word', re.compile(r'\b(?:best|top|highest|winners?|beats?|leads?|strongest|weakest|worst|ranks?|ranked'
                                  r'|ranking)\b|outperform|superior|state[- ]of[- ]the[- ]art', re.I)),
    ('a forbidden claim', re.compile(r'age effect|\baging\b|elder ?care|clinical|usability|\bITR\b|significan|\bexplain'
                                     r'|units? (?:code )?(?:is |are |was )?verified', re.I)),
    ('an earlier one-participant figure', re.compile(r'26/63|7/63|41\.27|41\.3%|0\.4127')),
    ('an archive number', re.compile(r'\bS\d{1,3}\b')),
    ('another filter-bank CCA recipe', re.compile(r'\bE1\b|250[ -]Hz')),
    ('workstation', re.compile(r'workstation', re.I)),
    ('an update word', re.compile(r'(?<![\w-])(?:updated?|added|newly|new)(?![\w.-])|\bsince\b', re.I)),
    ('a version label', re.compile(r'(?<![./\w-])v\d+\b')),
    ('a participant label', re.compile(r'\b(?:sub|subj|subject|participant|pt)[-_ ]?\d+\b', re.I)),
)


class AuditFailure(Exception):
    pass


def check(ok, message):
    if not ok:
        raise AuditFailure(message)


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def stamp(s: str) -> datetime:
    return datetime.fromisoformat(s.replace('Z', '+00:00'))


def grouped(n: int) -> str:
    return f'{n:,}'


WORD = {1: 'one', 3: 'three', 5: 'five', 7: 'seven', 9: 'nine'}


# ---------------------------------------------------------------------------- the records, from their copies
def copy_bytes(ref, label):
    copy = PROJECT / ref['copy']
    check(copy.exists(), f'{label}: no read-only copy')
    check(ref['copy'].startswith('research/publication_review_20261106/inputs/eldbeta-cohort/'), f'{label}: copy folder')
    check(not copy.stat().st_mode & (stat.S_IWUSR | stat.S_IWGRP | stat.S_IWOTH), f'{label}: the copy is writable')
    data = copy.read_bytes()
    check(digest(data) == ref['sha256'], f'{label}: the copy is not the pinned record')
    original = PROJECT / ref['path']
    if original.exists():
        check(digest(original.read_bytes()) == ref['sha256'], f'{label}: the record changed since it was pinned')
    return data


def records(manifest):
    names = ('aggregate', 'audit', 'ceilingAddendum', 'interpretationCheck', 'preRunCheck', 'protocol', 'qcAggregate',
             'bridge', 'predict', 'seal', 'runReceipt', 'freeze', 'figshareCapture')
    check(sorted(manifest['records']) == sorted(names), 'the manifest pins another set of records')
    docs = {k: json.loads(copy_bytes(manifest['records'][k], k)) for k in names}
    for k, ref in manifest['published'].items():
        data = (PROJECT / ref['path']).read_bytes()
        check(digest(data) == ref['sha256'], f'{ref["path"]} is not the released file')
        docs[k] = json.loads(data)
    check(sorted(manifest['published']) == ['dataQuality', 'datasetChecks'], 'released files')
    neutral = json.loads((PROJECT / manifest['owner_decisions']['path']).read_bytes())['decisions']
    check(sorted(manifest['owner_decisions']['quoted']) == ['D38', 'D45', 'D53'], 'quoted decisions')
    for k, text in manifest['owner_decisions']['quoted'].items():
        check(neutral.get(k) == text, f'owner decision {k} is not the neutral copy’s text')
    lf = manifest['owner_decisions']['local_file']
    check(lf.get('kept_local') is True and lf.get('informational') is True, 'the local decisions file is informational')
    return docs


# ---------------------------------------------------------------------------- printed strings, in Fractions
def digits(n: int, places: int) -> str:
    s = str(n).rjust(places + 1, '0')
    return s[:-places] + '.' + s[-places:] if places else s


def site_string(x: float, fmt: str) -> str:
    """What formatFig prints for the stored double: toFixed on its exact binary value (a tie to the larger magnitude)."""
    places, style, suffix = FORMAT[fmt]
    n = math.floor(abs(Fraction(x)) * 10 ** places + Fraction(1, 2))
    if style == 'js':
        return ('-' if x < 0 else '') + digits(n, places) + suffix
    return ('' if x == 0 else MINUS if x < 0 else '+') + digits(n, places) + suffix


def rule_string(v: Fraction, fmt: str) -> str:
    """The exact value rounded half away from zero."""
    places, style, suffix = FORMAT[fmt]
    q = abs(v) * 10 ** places
    n = math.floor(q)
    if q - n >= Fraction(1, 2):
        n += 1
    if style == 'js':
        return ('-' if v < 0 else '') + digits(n, places) + suffix
    return ('' if v == 0 else MINUS if v < 0 else '+') + digits(n, places) + suffix


def grid_value(x: float) -> Fraction:
    k = round(x * GRID)
    check(abs(Fraction(x) - Fraction(k, GRID)) <= Fraction(1, 10 ** 9), f'{x!r} is not a whole number of trials over 63')
    return Fraction(k, GRID)


class Printed:
    def __init__(self):
        self.strings, self.ties = 0, []

    def leaf(self, x, fmts, label):
        exact = grid_value(x)
        for fmt in fmts:
            a, b = site_string(x, fmt), rule_string(exact, fmt)
            check(a == b, f'{label} {fmt}: formatFig prints {a!r}, the rule gives {b!r}')
            self.strings += 1
            twice = exact * 10 ** FORMAT[fmt][0] * 2
            if twice.denominator == 1 and twice.numerator % 2 == 1:
                self.ties.append({'leaf': label, 'value': x, 'fmt': fmt, 'prints': a})

    def count(self, n, label):
        check(isinstance(n, int) and not isinstance(n, bool), f'{label}: not a whole number')
        check(f'{n:,}' == grouped(n) and (n >= 0), f'{label}: count')
        self.strings += 1


def tail(k, n, p):
    return sum(comb(n, j) * p ** j * (1 - p) ** (n - j) for j in range(k, n + 1))


# ---------------------------------------------------------------------------- the expected numbers
def flatten(v, trail='$', out=None):
    out = {} if out is None else out
    if isinstance(v, dict):
        for k, x in v.items():
            flatten(x, f'{trail}.{k}', out)
    elif isinstance(v, list):
        for i, x in enumerate(v):
            flatten(x, f'{trail}[{i}]', out)
    elif v is None or isinstance(v, (bool, int, float)):
        out[trail] = v
    return out


def same(a, b):
    return type(a) is type(b) and a == b


def audit():
    manifest_bytes = MANIFEST.read_bytes()
    manifest = json.loads(manifest_bytes)
    datas = [p.read_bytes() for p in SERVED]
    check(datas[0] == datas[1], 'the two served copies differ')
    data = datas[0]
    payload = json.loads(data)
    docs = records(manifest)
    agg, au, add, chk = docs['aggregate'], docs['audit'], docs['ceilingAddendum'], docs['interpretationCheck']
    pre, proto, qc, br = docs['preRunCheck'], docs['protocol'], docs['qcAggregate'], docs['bridge']
    pr, seal, run, fz, cap = docs['predict'], docs['seal'], docs['runReceipt'], docs['freeze'], docs['figshareCapture']
    dq, dc = docs['dataQuality'], docs['datasetChecks']
    pins = {k: v['sha256'] for k, v in manifest['records'].items()}
    A = {c['id']: c for c in au['checks']}
    D = {c['id']: c for c in add['checks']}

    # ---- verdicts and the order of work
    check(au['pass'] is True and au['verdict'] == 'PASS' and not au['failed_checks'], 'the numeric audit passed')
    check(add['pass'] is True and add['equal_group_all_at_ceiling'] is True
          and all(c['result'] == 'PASS' for c in add['checks']), 'the ceiling recount passed')
    check(add['inputs_sha256']['aggregate'] == pins['aggregate'] and add['inputs_sha256']['audit'] == pins['audit']
          and add['inputs_sha256']['seal'] == pins['seal'], 'the ceiling recount read the pinned records')
    check(chk['pass'] is True and chk['verdict'][:5] == 'PASS.', 'the interpretation check passed')
    check(pre['pass'] is True and pre['blockers'] == [], 'the pre-run check passed')
    check(br['pass'] is True and pr['labels_read'] is False, 'the bridge passed and the predictions read no label')
    check(au['audited_files_sha256']['aggregate.json'] == pins['aggregate']
          and au['audited_files_sha256']['protocol.json'] == pins['protocol'], 'the audit read the pinned aggregate')
    check(agg['protocol_sha256'] == fz['protocol_sha256'] == pins['protocol'], 'one protocol')
    stages = {s['stage']: stamp(s['started_utc']) for s in run['stages_in_order'] if 'started_utc' in s}
    order = [stamp(fz['frozen_at_utc']), stamp(pre['reviewed_at']), stages['bridge'], stages['predict (label-blind)'],
             stages['score'], stamp(seal['sealed_at']), stamp(au['audited_at']), stamp(add['audited_at'])]
    check(order == sorted(order) and len(set(order)) == len(order), 'the order of work')
    check(qc['scores_computed'] is False, 'the file checks ran before any score')

    E, how = {}, {}

    def put(path, value, source):
        E[path] = value
        how[path] = source

    rnd = Printed()

    # ---- identity and placement
    check(payload['schema_version'] == manifest['payload']['schema_version'] == 'bci-report-eldbeta-cohort-update-v1'
          and payload['release_id'] == manifest['release_id'] == 'eldbeta-cohort-update-20261106'
          and payload['generated_at'] == manifest['release_date'] == '2026-11-06', 'identity')
    check(payload['status'] == 'released' and (payload['id'], payload['kind'], payload['section'], payload['name'])
          == ('eldbeta', 'worked_case', 'eldbeta', 'eldBETA'), 'status from the interpretation check, and the case')
    cases_now = [c for c in dc['one_person']['cases'] if c != 'eldbeta']
    pl = payload['placement']
    check(pl['page'] == '/topics/data-quality/' and pl['section'] == 'eldbeta' and pl['page_order'] == dc['placement']['page_order']
          and pl['one_person_cases'] == cases_now == ['damm', 'nebula'] and pl['one_person_lead_before'] == 'damm'
          and pl['method_links'] == ['/methods/cca/', '/methods/fbcca/'], 'placement')
    put('$.placement.leaderboard', False, 'recomputed')
    put('$.placement.core_matrix', False, 'recomputed')
    put('$.placement.dataset_page', None, 'recomputed')

    # ---- cohort
    c, fc = agg['cohort'], agg['file_checks_all_participants']
    archives = [f for f in cap['files'] if re.fullmatch(r'S\d+\.tar\.gz', f['name'])]
    people = c['participants_scored']
    check(len(archives) == c['participants_published_in_dataset'] == c['participants_run'] == people, 'every participant')
    check(people >= 10, 'D45: counts of people for a cohort of 10 or more')
    trials_each, targets = c['trials_per_participant'], c['targets']
    blocks_each = fc['blocks_read'] // people
    check(blocks_each * people == fc['blocks_read'] and blocks_each * targets == trials_each, 'blocks and targets')
    trials = fc['page_checks_64ch']['trials_checked']
    check(trials == people * trials_each, 'trials')
    for k, v, src in (('participants_published', len(archives), 'recomputed'), ('participants_run', c['participants_run'], 'copied'),
                      ('participants_scored', people, 'copied'), ('participants_excluded', c['participants_excluded'], 'copied'),
                      ('blocks', fc['blocks_read'], 'copied'), ('blocks_each', blocks_each, 'recomputed'),
                      ('trials', trials, 'copied'), ('trials_each', trials_each, 'copied'), ('targets', targets, 'copied'),
                      ('trials_per_target_each', trials_each // targets, 'recomputed')):
        put(f'$.cohort.{k}', v, src)
        rnd.count(v, f'cohort.{k}')
    put('$.cohort.complete_cohort', people == len(archives), 'recomputed')

    # ---- result
    R = au['recomputed_cohort_values']
    cca, fb, dd = R['cca_mean_accuracy_percent'], R['fbcca_mean_accuracy_percent'], R['fbcca_minus_cca_pp']
    for name, v, fmts in (('cca_pct', cca, ACC), ('fbcca_pct', fb, ACC), ('fbcca_minus_cca_pp', dd, PP)):
        put(f'$.result.{name}', v['mean'], 'copied')
        rnd.leaf(v['mean'], fmts, f'result.{name}')
        iv = name.replace('_pct', '_interval_95_pct').replace('_pp', '_interval_95_pp')
        for i in (0, 1):
            put(f'$.result.{iv}[{i}]', v['ci95'][i], 'copied')
            rnd.leaf(v['ci95'][i], fmts, f'result.{iv}[{i}]')
        check(v['ci95'][0] <= v['mean'] <= v['ci95'][1], f'{name}: inside its interval')
        check(agg['primary'][{'cca_pct': 'cca_mean_accuracy_percent', 'fbcca_pct': 'fbcca_mean_accuracy_percent',
                              'fbcca_minus_cca_pp': 'fbcca_minus_cca_pp'}[name]] == v, f'{name}: the aggregate equals the audit')
    check(grid_value(dd['mean']) == grid_value(fb['mean']) - grid_value(cca['mean']), 'the paired difference')
    put('$.result.interval_excludes_zero', dd['ci95'][0] > 0 or dd['ci95'][1] < 0, 'recomputed')
    chance = 100 / targets
    check(chance == R['chance_percent'] == agg['chance']['level_percent'], 'chance')
    put('$.result.chance_pct', chance, 'recomputed')
    rnd.leaf(chance, ACC, 'result.chance_pct')

    # ---- interval
    m = re.fullmatch(r'percentile ([\d.]+)-([\d.]+)', agg['bootstrap']['interval'])
    level = float((Fraction(m[2]) - Fraction(m[1])) / 100)
    put('$.interval.level', level, 'recomputed')
    put('$.interval.resamples', agg['bootstrap']['draws'], 'copied')
    rnd.count(agg['bootstrap']['draws'], 'interval.resamples')
    put('$.interval.seed', agg['bootstrap']['seed'], 'copied')
    put('$.interval.descriptive', True, 'recomputed')
    put('$.interval.test', False, 'recomputed')
    check(agg['bootstrap']['paired'] is True and agg['bootstrap']['unit'] == 'participant'
          and proto['statistics']['bootstrap']['draws'] == agg['bootstrap']['draws']
          and proto['statistics']['bootstrap']['seed'] == agg['bootstrap']['seed']
          and A['D3-bootstrap-exact']['endpoints_bit_identical'] is True, 'the paired bootstrap, reproduced exactly')

    # ---- secondary (D53): both counts, the threshold recomputed exactly here
    p, alpha = Fraction(1, targets), Fraction(1, 20)
    thr = next(k for k in range(trials_each + 1) if tail(k, trials_each, p) <= alpha)
    check(thr == agg['secondary_descriptive']['binomial_threshold_correct_of_63'], 'the binomial threshold')
    put('$.secondary.descriptive', True, 'recomputed')
    put('$.secondary.audited', True, 'recomputed')
    put('$.secondary.threshold.correct', thr, 'recomputed')
    put('$.secondary.threshold.of', trials_each, 'copied')
    put('$.secondary.threshold.one_sided_alpha', float(alpha), 'recomputed')
    put('$.secondary.threshold.one_sided_alpha_pct', int(alpha * 100), 'recomputed')
    put('$.secondary.threshold.p_at_threshold', float(tail(thr, trials_each, p)), 'recomputed')
    put('$.secondary.threshold.p_one_below', float(tail(thr - 1, trials_each, p)), 'recomputed')
    put('$.secondary.threshold.corrected_across_people', False, 'recomputed')
    for v, lab in ((thr, 'threshold.correct'), (trials_each, 'threshold.of'), (5, 'threshold.one_sided_alpha_pct')):
        rnd.count(v, f'secondary.{lab}')
    above = A['D6-person-counts-D45']['people_at_or_above_threshold']
    for k in ('cca', 'fbcca'):
        put(f'$.secondary.people_at_or_above_threshold.{k}', above[k], 'copied')
        rnd.count(above[k], f'people_at_or_above_threshold.{k}')
    put('$.secondary.people_at_or_above_threshold.of', people, 'copied')
    split = D['B3-split-equals-audit']['people_fbcca_vs_cca']
    check(split == A['D6-person-counts-D45']['people_fbcca_vs_cca'] == agg['secondary_descriptive']['people_fbcca_vs_cca']
          and sum(split.values()) == people, 'the split is the audit’s, over the whole cohort')
    check(add['people_equal'] == split['equal'] == add['people_equal_at_63_of_63_both'], 'the equal group at 63 of 63')
    for k in ('higher', 'equal', 'lower'):
        put(f'$.secondary.people_fbcca_vs_cca.{k}', split[k], 'copied')
        rnd.count(split[k], f'people_fbcca_vs_cca.{k}')
    put('$.secondary.people_fbcca_vs_cca.of', people, 'copied')
    put('$.secondary.people_fbcca_vs_cca.equal_all_at_63_of_63_both', True, 'copied')
    sec = payload['secondary']
    check(sec['approved_by'] == 'D53' and 'D53' in manifest['owner_decisions']['quoted'], 'approved by D53')

    # ---- method, from the frozen protocol
    W, M = proto['windows_channels_preprocessing'], proto['methods']
    lows = [lo for lo, _ in M['fbcca']['sub_bands']['passband_hz']]
    high = {hi for _, hi in M['fbcca']['sub_bands']['passband_hz']}
    check(len(high) == 1, 'one upper band edge')
    hz = W['sampling_rate_hz']
    method_nums = {'sampling_hz': hz, 'window_s': int(W['window_seconds']), 'window_offset_samples': W['latency_samples'],
                   'trials_dropped': fc['page_checks_64ch']['trials_dropped'],
                   'cca.harmonics': len(M['cca']['harmonics']), 'fbcca.sub_bands': M['fbcca']['sub_band_count'],
                   'fbcca.band_high_hz': int(high.pop()), 'fbcca.harmonics': M['fbcca']['harmonics'],
                   'fbcca.realised_at_hz': hz}
    for k, v in method_nums.items():
        put(f'$.method.{k}', v, 'copied')
    for i, v in enumerate(lows):
        put(f'$.method.fbcca.band_low_hz[{i}]', v, 'copied')
        rnd.count(v, f'method.fbcca.band_low_hz[{i}]')
    put('$.method.training_free', M['cca']['fitted_parameters'] == M['fbcca']['fitted_parameters'] == 0, 'recomputed')
    put('$.method.tuning', False, 'recomputed')
    mt = payload['method']
    check(mt['channels'] == W['channels'] and mt['cca']['recipe'] == 'CCA-RAW-H3' and mt['fbcca']['recipe'] == 'FBCCA-M3-N7-H5'
          and mt['fbcca']['label'] == f'FBCCA-M3-N7-H5, realised at the native {grouped(hz)} Hz'
          and 'FBCCA-M3-N7-H5, realised at the native 1000 Hz' in agg['labels']['fbcca']
          and mt['fbcca']['weights'] == 'k^−1.25 + 0.25' and 'k^-1.25 + 0.25' in M['fbcca']['weights']
          and mt['window_offset_note'] == 'an analysis convention rather than a measured latency',
          'the recipes as the protocol states them; the filter-bank CCA recipe named with its rate')

    # ---- intake: the score-free checks, equal to the aggregate's
    for k in ('archives', 'blocks_read', 'analysis_checks_9ch', 'page_checks_64ch', 'nonfinite_location', 'mat_reported',
              'gdf_layout'):
        check(qc[k] == fc[k], f'{k}: the aggregate’s file checks are the score-free ones')
    check(A['E1-file-checks-from-raw']['recomputed']['page_checks_64ch'] == fc['page_checks_64ch']
          and A['E1-file-checks-from-raw']['recomputed']['nonfinite_location'] == fc['nonfinite_location'],
          'the audit re-read the file checks from the raw archives')
    a, p64, p9, nf, g, mat = (fc['archives'], fc['page_checks_64ch'], fc['analysis_checks_9ch'], fc['nonfinite_location'],
                              fc['gdf_layout'], fc['mat_reported'])
    channels_recorded = int(re.fullmatch(r'not (\d+) channels or not \d+ Hz',
                                         proto['cohort']['excluding_findings']['gdf_contract'])[1])
    nums = {
        'archives.expected': a['expected'], 'archives.verified': a['present_and_md5_verified'],
        'archives.readable': a['readable_with_expected_members'], 'blocks_read': fc['blocks_read'],
        'channels_recorded': channels_recorded, 'channels_analysed': len(W['channels']),
        'trials_64ch.checked': p64['trials_checked'], 'trials_64ch.passing': p64['trials_passing'],
        'trials_9ch.checked': p9['trials_checked'], 'trials_9ch.passing': p9['trials_eligible'],
        'trials_dropped': p64['trials_dropped'], 'mat_records_agreeing': min(mat.values()),
        'non_finite.values': p64['nonfinite_values_outside_analysed_windows'],
        'non_finite.in_analysed_windows': p64['nonfinite_values_in_analysed_windows'],
        'non_finite.runs': nf['runs'], 'non_finite.blocks_with_a_run': nf['blocks_with_nonfinite'],
        'non_finite.blocks': fc['blocks_read'], 'non_finite.runs_per_affected_block': nf['runs'] // nf['blocks_with_nonfinite'],
        'non_finite.run_length_samples[0]': nf['run_length_samples_min_max'][0],
        'non_finite.run_length_samples[1]': nf['run_length_samples_min_max'][1],
        'gdf.unit_code': g['unit_codes'][0], 'gdf.samples_per_record': g['samples_per_record'][0],
        'gdf.event_mode': g['event_modes'][0],
    }
    for k, v in nums.items():
        put(f'$.intake.{k}', v, 'copied')
        rnd.count(v, f'intake.{k}')
    put('$.intake.gdf.max_onset_residual_s', g['max_onset_residual_s'], 'copied')
    put('$.intake.mat_records_analysed', False, 'recomputed')
    put('$.intake.non_finite.all_64_channels', nf['runs_all_64_channels'] == nf['runs'], 'recomputed')
    put('$.intake.non_finite.after_last_window', nf['runs_by_position'] == {'after_last_window': nf['runs']}, 'recomputed')
    put('$.intake.non_finite.ends_at_recording_end_in_final_record',
        nf['runs_touching_recording_end'] == nf['runs_within_final_record'] == nf['runs'], 'recomputed')
    check(nf['runs'] % nf['blocks_with_nonfinite'] == 0 and p64['nonfinite_values_in_analysed_windows'] == 0
          and channels_recorded == 64 and len(set(mat.values())) == 1, 'the non-finite runs and the 64-channel recordings')

    # ---- texts with figures, against this file's own sentences
    depositor = sum(1 for f in archives if not f.get('computed_md5') and f.get('supplied_md5'))
    gdf_v = re.search(r'raw GDF (\d+\.\d+) recordings', proto['data']['route'])[1]
    freqs = [Fraction(str(x)) for x in json.loads(re.search(r'FREQUENCIES = (\[[^\]]+\])', W['labels'])[1])]

    def shared(h):
        seen = {}
        for f in freqs:
            for k in range(1, h + 1):
                seen.setdefault(f * k, set()).add(f)
        return sorted(v for v, fs in seen.items() if len(fs) > 1)

    s3, s5 = shared(len(M['cca']['harmonics'])), shared(M['fbcca']['harmonics'])
    g3 = A['G3-label-numbers']
    check([float(x) for x in s3] == g3['shared_harmonics_hz_3'] and [float(x) for x in s5] == g3['shared_harmonics_hz_5'],
          'shared candidate harmonics')
    extra = [x for x in s5 if x not in s3]
    ring = Fraction(g3['ringing_s'])
    ring_s = digits(math.floor(ring * 10 + Fraction(1, 2)), 1)
    check(ring > Fraction(int(W['window_seconds'])) and ring_s == '3.5', 'the lowest sub-band rings past the window')
    hz_s = grouped(hz)
    expected_text = {
        'question': 'What do training-free CCA and filter-bank CCA give across all of eldBETA?',
        'task': f'Which of {WORD[targets]} flickering targets a participant attends, from a {int(W["window_seconds"])}-second '
                'window, with no training data.',
        'metric': f'mean participant accuracy; with {WORD[trials_each // targets]} trials per target for every participant '
                  'it equals balanced accuracy in this cohort',
        'chance_basis': f'one in {WORD[targets]} balanced targets',
        'intake': f'One GDF {gdf_v} recording per block, read with the header calibration applied; every archive was '
                  f'checked against its MD5, {WORD[depositor]} of them against the value its depositor supplied; the '
                  'derived MATLAB epochs were only checked for agreement and never analysed.',
    }
    check(payload['question'] == expected_text['question'] and payload['task'] == expected_text['task']
          and payload['result']['metric'] == expected_text['metric'] and payload['result']['chance_basis'] == expected_text['chance_basis']
          and payload['intake']['text'] == expected_text['intake'], 'the question, task, metric, chance basis and intake text')
    check(payload['intake']['gdf']['version'] == gdf_v and payload['intake']['non_finite']['reading']
          == 'consistent with padding of the last data record; left as recorded', 'the GDF version and the non-finite reading')
    hc = [
        ('files-before-freeze', 'Every participant file was read and checked, with no score, before the protocol was frozen.'),
        ('pre-run-review', 'An independent review passed the frozen protocol before any score.'),
        ('bridge', 'A bridge reproduced this page’s one-participant file counts and the earlier one-participant CCA count exactly.'),
        ('sealed-before-scoring', 'Predictions were sealed without reading labels, then scored.'),
        ('independent-audit', f'An independent audit re-cut all {grouped(A["C4-windows-from-raw"]["windows_bit_identical"])} windows '
                              'from the raw archives, recomputed every prediction with its own code and reproduced the '
                              'bootstrap exactly.'),
        ('interpretation-review', 'An independent review checked the figures and the wording against the audit aggregate.'),
    ]
    check([(h['id'], h['state'], h['text']) for h in payload['how_checked']] == [(i, 'pass', t) for i, t in hc],
          'how it was checked')
    check(A['C4-windows-from-raw']['windows_bit_identical'] == trials, 'every window re-cut')
    fmt_hz = lambda xs: (f'{xs[0]}' if len(xs) == 1 else ', '.join(str(x) for x in xs[:-1]) + f' and {xs[-1]}')
    cv = [
        ('recipe', f'Filter-bank CCA minus CCA compares two fixed recipes, {WORD[len(lows)]} sub-bands with '
                   f'{WORD[M["fbcca"]["harmonics"]]} harmonics against unfiltered CCA with {WORD[len(M["cca"]["harmonics"])]}, '
                   'so it does not isolate the filter bank.'),
        ('native-rate', 'Filter-bank CCA ran with the code behind the filter-bank CCA method page, its filters designed at '
                        f'the recordings’ native {hz_s} Hz; the lowest sub-band rings for about {ring_s} seconds, longer '
                        f'than the {int(W["window_seconds"])}-second window, so the value is not comparable with filter-bank '
                        'CCA values on BETA.'),
        ('mains', f'The fifth harmonic of 10 Hz is {10 * M["fbcca"]["harmonics"]} Hz, the mains frequency the amplifier '
                  f'notch-filters, and candidate harmonics coincide at {fmt_hz(s3)} Hz for both decoders and at '
                  f'{fmt_hz(extra)} Hz for filter-bank CCA; the references were left unchanged.'),
        ('window', f'The window is {int(W["window_seconds"])} seconds from {W["latency_samples"]} samples after each event '
                   'marker, an analysis convention rather than a measured latency; the filtering runs forward and backward '
                   'inside each window, so the pipeline is offline and gives no response-time or information-transfer-rate '
                   'figure.'),
        ('scale', 'Neither decoder depends on a per-channel amplitude scale.'),
        ('own-pipeline', 'The pipeline is BCI Report’s fixed recipe and does not reproduce the data descriptor’s processing.'),
        ('other-datasets', 'Targets, people, window length, sampling rate and preprocessing differ from BETA and the other '
                           'SSVEP cases, so absolute accuracies across datasets are not comparable.'),
        ('threshold', f'The {thr}-of-{trials_each} threshold is a per-person one-sided {int(alpha * 100)}% binomial with no '
                      f'correction across the {people} people.'),
        ('ceiling', f'The {add["people_equal_at_63_of_63_both"]} participants counted as equal are at {trials_each} of '
                    f'{trials_each} under both decoders.'),
    ]
    check([(x['id'], x['text']) for x in payload['caveats']] == cv, 'the caveats, each once, the ceiling caveat beside the split')
    check(cv[-1][1] == 'The 11 participants counted as equal are at 63 of 63 under both decoders.', 'the ceiling caveat')

    # ---- released records, kept or changed
    E0 = dq['eldbeta']
    check(payload['holds_kept'] == E0['holds'][:2] and payload['holds_kept'][0].startswith('The derived MATLAB epochs')
          and payload['holds_kept'][1].startswith('The raw recordings were read with the header calibration'),
          'the two kept holds, as released')
    check(payload['consent_and_ethics'] == E0['consent_and_ethics'], 'the consent and ethics record, as released')
    put('$.consent_and_ethics.ethics_approval.stated', True, 'copied')
    put('$.consent_and_ethics.informed_consent.stated', True, 'copied')
    r0, r = E0['rights'], payload['rights']
    for k in ('name', 'task', 'version', 'source', 'license', 'licenseUrl', 'reviewBasis', 'terms'):
        check(r[k] == r0[k], f'rights.{k}, as released')
    t = r0['terms']['data_licence']
    put('$.rights.terms.data_licence.pinned_version', t['pinned_version'], 'copied')
    put('$.rights.terms.data_licence.versions_listed', t['versions_listed'], 'copied')
    put('$.rights.terms.data_licence.pinned_version_is_latest', t['pinned_version_is_latest'], 'copied')
    put('$.rights.method_credits.code_distributed', False, 'recomputed')
    check(t['capture_sha256'] == pins['figshareCapture'] and cap['license']['name'] == r0['license'] == 'CC BY 4.0'
          and cap['version'] == t['pinned_version'] and proto['data']['versions_listed_on_2026_11_05'] == t['versions_listed'],
          'the 11-05 Figshare capture is the released one: same licence and version')
    attribution = ('Bingchuan Liu, Yijun Wang, Xiaorong Gao and Xiaogang Chen · ' + TITLE + ', figshare, '
                   'doi:10.6084/m9.figshare.18032669.v3, CC BY 4.0. Data descriptor: Scientific Data, '
                   'doi:10.1038/s41597-022-01372-9. Funding: National Natural Science Foundation of China (No. 62171473). '
                   'Modifications: decoding of the original recording format with the header calibration; fixed channel and '
                   'window selection; window-local filter-bank filtering for FBCCA; cohort-level accuracies published, no '
                   'participant-level values. ' + ENDORSEMENT)
    privacy = ('The protocol followed the Declaration of Helsinki and was approved by the institutional review board of '
               'Tsinghua University, approval number 20210032. The participants were familiarised with the protocol and gave '
               f'full written consent before the experiment. Published here: file-check counts for all {people} participants’ '
               'recordings and cohort means with their intervals; no identifier, per-participant or per-trial value, or signal.')
    check(r['attribution'] == attribution and r['attribution'].endswith(ENDORSEMENT)
          and r0['attribution'].split(' Modifications: ')[0] == attribution.split(' Modifications: ')[0], 'the attribution')
    check(r['privacyReview'] == privacy, 'the privacy sentence')
    check(r['reviewedAt'] == chk['reviewed_at'] == '2026-11-05', 'the date of the rights check')
    check(r['method_credits'] == {'fbcca': 'Chen et al. 2015, doi:10.1088/1741-2560/12/4/046008',
                                  'filter_design': 'follows Nakanishi’s MIT-licensed implementation; notice kept',
                                  'code_distributed': False}
          and r['converter_code'] == {'record': 'Figshare 17260877, version 6', 'licence': 'CC BY 4.0',
                                      'use': 'read for lineage only; never executed or published'}, 'credits')
    check('figshare.17260877 (version 6' in proto['data']['converter']['source'], 'the converter record')
    sup = payload['supersedes']
    check(sup == {'file': 'data-quality-update.json', 'release_id': dq['release_id'], 'case': 'eldbeta',
                  'page_no_longer_prints': ['status_text', 'holds[2]', 'holds[3]', 'rights.attribution', 'rights.privacyReview', 'counts'],
                  'one_person': {'file': 'dataset-checks-update.json', 'cases_now': cases_now, 'lead_before': cases_now[0]},
                  'hold_closed': dq['holds'][0]['id']} and dq['holds'][0]['id'] == 'eldbeta-one-participant-score'
          and dq['holds'][0]['case'] == 'eldbeta', 'what this release takes over from the released files')
    check(payload['related'] == {'file': 'data-quality-update.json', 'field': 'eldbeta.related'} and 'related' in E0, 'related')
    check(payload['release_record'] == {'date': '2026-11-06', 'decision': 'D38, D53'}, 'release record')
    check(len(payload['not_published']) == 9 and payload['not_published'][-1] == 'No eldBETA data are redistributed.'
          and any('Age, gender, BCIQ and SNR' in x for x in payload['not_published'])
          and any('earlier one-participant score' in x for x in payload['not_published']), 'not published')

    # ---- rounding
    rr = payload['rounding']
    check(rr['rule'] == RULE and rr['helper_sha256'] == digest(HELPER.read_bytes()), 'the rounding block names the helper')
    check(rr['ties'] == rnd.ties == [] and manifest['rounding']['known_ties'] == [], 'no half among the printed leaves')

    # ---- provenance
    prov = payload['provenance']
    snake = lambda k: re.sub(r'(?<!^)(?=[A-Z])', '_', k).lower()
    check(prov['manifest_sha256'] == digest(manifest_bytes), 'the served file names another manifest')
    check(prov['sources'] == {snake(k): v for k, v in pins.items()} and list(prov['sources']) == [snake(k) for k in manifest['records']],
          'record hashes')
    check(prov['protocol_sha256'] == pins['protocol'], 'protocol identity')
    check(prov['released_files_unchanged'] == {'data-quality-update.json': manifest['published']['dataQuality']['sha256'],
                                               'dataset-checks-update.json': manifest['published']['datasetChecks']['sha256']},
          'the released files keep their bytes')

    # ---- every number, flag and null
    got = flatten(payload)
    missing = sorted(set(E) - set(got))
    extra_leaves = sorted(set(got) - set(E))
    check(not missing, f'expected leaves absent: {missing[:5]}')
    check(not extra_leaves, f'unaudited leaves: {extra_leaves[:5]}')
    wrong = [k for k in E if not same(got[k], E[k])]
    check(not wrong, f'leaves differ: {[(k, got[k], E[k]) for k in wrong[:5]]}')

    # ---- what stays out
    keys = set()

    def walk(v):
        if isinstance(v, dict):
            for k, x in v.items():
                keys.add(k)
                walk(x)
        elif isinstance(v, list):
            for x in v:
                walk(x)
    walk(payload)
    for k in ABSENT_KEYS:
        check(k not in keys, f'refused key {k}')
    check(not any(re.search(r'per_(?:participant|person|trial|block|seed)|participant_id|(?:^|_)(?:age|gender|bciq|snr)(?:_|$)', k)
                  or (re.search(r'per_target', k) and k != 'trials_per_target_each') for k in keys), 'a per-person key')
    for s in strings(payload):
        for name, rx in FORBIDDEN_TEXT:
            check(not rx.search(s.replace(TITLE, '')), f'{name} in the served file: {s[:60]!r}')
        check(not (re.search(r'(?<![A-Za-z])BETA\b', s) and re.search(r'\d[\d,]*(?:\.\d+)?\s*(?:%|pp\b|points?\b)', s)),
              'a figure beside BETA')
    text = json.dumps(payload, ensure_ascii=False)
    check(not re.search(r'[㐀-鿿]', text), 'Han characters')
    for x in got.values():
        if isinstance(x, float):
            check(abs(x - 2600 / 63) > 1e-6 and abs(x - 26 / 63) > 1e-6, 'the earlier one-participant score')

    counts = {'copied': sum(1 for k in E if how[k] == 'copied'), 'recomputed': sum(1 for k in E if how[k] == 'recomputed')}
    return {
        'status': 'pass',
        'release_id': payload['release_id'],
        'export_sha256': digest(data),
        'manifest_sha256': digest(manifest_bytes),
        'auditor': 'pipeline/publication/audit_eldbeta_cohort_export.py',
        'independence': ('A separate program from the export, importing nothing from it or from the rounding helper. It '
                         'reads the served bytes, the release manifest, the read-only copies of the pinned records and '
                         'the two released files, recomputes the binomial threshold and its tail probabilities exactly, '
                         'chance, the paired difference and the derived counts, fills the printed sentences with its own '
                         'figures, and recomputes every printed string with its own Fraction arithmetic.'),
        'figures_compared': len(E),
        'copied_from_records': counts['copied'],
        'recomputed': counts['recomputed'],
        'printed_strings_recomputed': rnd.strings,
        'ties': len(rr['ties']),
        'people_counts': {'at_or_above_threshold': [above['cca'], above['fbcca']], 'fbcca_vs_cca': [split['higher'],
                          split['equal'], split['lower']], 'of': people, 'equal_group_at_63_of_63_both': add['people_equal_at_63_of_63_both']},
        'refused_keys_checked_absent': list(ABSENT_KEYS),
        'checks': [
            'the two served copies are byte-identical, and the served file names the manifest and the record hashes it was built from',
            'every record copy is read-only and is the pinned record; the two released files are the pinned bytes and keep them',
            'the quoted owner decisions D38, D45 and D53 are the neutral copy’s texts',
            'the numeric audit, the ceiling recount, the pre-run check and the interpretation check passed; the order of work is freeze, pre-run check, bridge, label-blind predict, score, seal, audit, ceiling recount',
            'every number, flag and null in the served file has an expected value derived here, type included, and every expected value is in the file',
            'the two means, their intervals and the paired difference equal the audit’s recomputed values and are whole numbers of trials over 63; chance is one in nine',
            'the binomial threshold and its tail probabilities are recomputed exactly; both counts of people equal the audit’s recount and the split equals the ceiling recount, with every equal participant at 63 of 63 under both decoders',
            'the file checks equal the score-free checks and the audit’s re-read of the raw archives; the method equals the frozen protocol and names the filter-bank CCA recipe with its rate',
            'the question, task, metric, intake text, checks and caveats equal this audit’s own sentences filled with its own figures; the ceiling caveat stands beside the split',
            'the kept holds, the consent record and the rights record equal the released bytes; the attribution and the privacy sentence equal the plan’s texts',
            'every printed string is recomputed by toFixed emulation and by the half-away rule on the exact value, and they agree; rounding.ties is empty, as found here',
            'no per-participant, per-trial or per-target key, identifier, earlier one-participant figure, archive number, private path, host name, conference word, version label, ranking word or forbidden claim, and no figure beside BETA or another filter-bank CCA recipe',
        ],
    }


def strings(v):
    if isinstance(v, dict):
        for k, x in v.items():
            yield str(k)
            yield from strings(x)
    elif isinstance(v, list):
        for x in v:
            yield from strings(x)
    elif isinstance(v, str):
        yield v


def write_audit():
    result = audit()
    AUDIT.write_text(json.dumps(result, indent=2, ensure_ascii=False) + '\n')
    return result


if __name__ == '__main__':
    print(json.dumps(write_audit(), indent=2, ensure_ascii=False))
