"""Independent audit of electrode-shift-update.json: every figure in the served file against the pinned records.

A separate program from export_electrode_shift_update.py. It imports nothing from that export and nothing from
site_rounding.py: it reads the served bytes, the release manifest and the read-only copies of the records the manifest
pins, builds its own table of what every number, flag and null in the served file must be, and compares the two one
for one:

- every number, boolean and null in the served file has an expected value here, type included, and every expected
  value is in the file: nothing unaudited, nothing missing;
- the 39 arms and 144 contrasts from the study aggregate in its own reading (the arms by method, variant, condition and
  window; the contrasts in the aggregate's order); the reading of each contrast and its practical-band flag
  recomputed from its interval; the exact counts of people from the person-count audit's rows; the sensitivity
  summary recomputed from the aggregate's 67-person means and compared with that audit; the bridges from mvp.json and
  E1's aggregate; every method figure parsed from the prose protocol here, with its own patterns;
- rounding: each printed leaf must be its recorded double, or the exact half within 1e-9 of it when that half is exact
  in binary; every printed string of every figure leaf is recomputed twice with this file's own Fraction arithmetic
  (what formatFig's toFixed prints for the stored double, and the exact value rounded half away from zero) and the two
  must agree; rounding.ties must be exactly the halves found here, each with the string both give;
- the two served copies are one; the served file names the manifest it was built from and the records' hashes; no
  per-seed value, float count field, 67-person interval, prediction hash, 5-point count, median, participant id, private
  path, host name, conference word or version label is in it.

    python3 pipeline/publication/audit_electrode_shift_export.py
"""
from __future__ import annotations

import hashlib
import json
import math
import re
import stat
from decimal import ROUND_HALF_EVEN, Decimal, localcontext
from fractions import Fraction
from pathlib import Path

from ssvep_followups.blocks_cca import REFUSED_TEXT

PROJECT = Path(__file__).resolve().parents[2]
REVIEW = PROJECT / 'research/publication_review_20261106'
MANIFEST = REVIEW / 'electrode-shift-release-manifest.json'
AUDIT = REVIEW / 'electrode-shift-export-audit.json'
SERVED = (PROJECT / 'site/src/data/electrode-shift-update.json', PROJECT / 'site/public/data/electrode-shift-update.json')
HELPER = PROJECT / 'pipeline/publication/site_rounding.py'
NEAR = Fraction(1, 10 ** 9)
MINUS = '−'

# formatFig, as this audit reads entities.ts: (places, scale, sign style, suffix). Only the formats this file prints.
FORMAT = {
    'pct1raw': (1, 1, 'js', '%'), 'pct2raw': (2, 1, 'js', '%'), 'pct1': (1, 100, 'js', '%'),
    'ppr1': (1, 1, 'signed', ' pp'), 'sgr1': (1, 1, 'signed', ''), 'sgr2': (2, 1, 'signed', ''),
    'num1': (1, 1, 'minus', ''), 'cm2': (2, 1, 'js', ' cm'),
}
PRINTED = {'pct': ('pct1raw', 'pct2raw'), 'mean': ('ppr1', 'sgr2'), 'lower': ('sgr1', 'sgr2'),
           'upper': ('ppr1', 'sgr2'), 'shift': ('num1',), 'cm': ('cm2',), 'deg': ('num1',), 'level': ('pct1',),
           'band': ('ppr1',)}
ABSENT_KEYS = ('eegnet_per_seed_mean_pp', 'people_down_10pp_or_more', 'people_up_10pp_or_more',
               'sensitivity_without_flagged', 'prediction_files_sha256', 'down5', 'up5', 'median',
               'sensitivity_exclude_participants', 'interval_pp_without_flagged')
FORBIDDEN_TEXT = (
    ('a private path', re.compile(r'/(?:Volumes|Users|home|mnt|media|private|tmp|srv|root)/|(?:^|[\s(])~/', re.I)),
    ('a host or refused name', REFUSED_TEXT),
    ('a conference or submission word', re.compile(r'ICLR|OpenReview|NeurIPS|submission|conference|anonymous', re.I)),
    ('wording the interpretation check refused',
     re.compile(r'pre-?registered|its direction|in every direction|\bno loss\b|robust|within two points', re.I)),
    ('a ranking word', re.compile(r'\b(?:best|top|highest|lowest|winners?|beats?|leads?|strongest|weakest|worst|worse'
                                  r'|better|ranks?|ranked|ranking)\b|outperform|superior', re.I)),
    ('workstation', re.compile(r'workstation', re.I)),
    ('an update word', re.compile(r'(?<![\w-])(?:updated?|added|newly)(?![\w.-])|\bsince\b', re.I)),
    ('a version label', re.compile(r'(?<![./\w-])v\d+\b')),
)


class AuditFailure(Exception):
    pass


def check(ok, message):
    if not ok:
        raise AuditFailure(message)


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


# ---------------------------------------------------------------------------- the records, from their copies
def copy_bytes(ref, label):
    copy = PROJECT / ref['copy']
    check(copy.exists(), f'{label}: no read-only copy')
    check(not copy.stat().st_mode & (stat.S_IWUSR | stat.S_IWGRP | stat.S_IWOTH), f'{label}: the copy is writable')
    data = copy.read_bytes()
    check(digest(data) == ref['sha256'], f'{label}: the copy is not the pinned record')
    original = PROJECT / ref['path']
    if original.exists():
        check(digest(original.read_bytes()) == ref['sha256'], f'{label}: the record changed since it was pinned')
    return data


def records(manifest):
    r = manifest['records']
    docs = {k: json.loads(copy_bytes(r[k], k)) for k in ('aggregate', 'personCountAudit', 'interpretationCheck',
                                                          'executionFreeze', 'e1Aggregate')}
    docs['prose'] = copy_bytes(r['protocolProse'], 'protocolProse').decode('utf-8')
    copy_bytes(r['auditReceipt'], 'auditReceipt')   # pinned only
    mvp = manifest['published']['mvp']
    data = (PROJECT / mvp['path']).read_bytes()
    check(digest(data) == mvp['sha256'], 'mvp.json is not the pinned released file')
    docs['mvp'] = json.loads(data)
    neutral = json.loads((PROJECT / manifest['owner_decisions']['path']).read_bytes())['decisions']
    for k, text in manifest['owner_decisions']['quoted'].items():
        check(neutral.get(k) == text, f'owner decision {k} is not the neutral copy’s text')
    check(sorted(manifest['owner_decisions']['quoted']) == ['D38', 'D45', 'D46'], 'quoted decisions')
    return docs


# ---------------------------------------------------------------------------- printed strings, in Fractions
def exact12(x: float) -> Fraction:
    with localcontext() as ctx:
        ctx.prec = 80
        return Fraction(Decimal(x).quantize(Decimal('1e-12'), rounding=ROUND_HALF_EVEN))


def digits(n: int, places: int) -> str:
    s = str(n).rjust(places + 1, '0')
    return s[:-places] + '.' + s[-places:] if places else s


def signed(magnitude: str, negative: bool, zero: bool, style: str) -> str:
    if style == 'js':
        return ('-' if negative else '') + magnitude
    if style == 'minus':
        return (MINUS if negative else '') + magnitude
    return ('' if zero else MINUS if negative else '+') + magnitude      # 'signed': blank at 0, else + or −


def site_string(x: float, fmt: str) -> str:
    """What formatFig prints: IEEE scaling of the stored double, then toFixed on the exact binary value (a tie goes to
    the larger magnitude)."""
    places, scale, style, suffix = FORMAT[fmt]
    y = x * 100.0 if scale == 100 else x
    q = abs(Fraction(y)) * 10 ** places
    n = math.floor(q + Fraction(1, 2))
    if style == 'signed':
        return signed(digits(n, places), x < 0, x == 0, style) + suffix
    return signed(digits(n, places), y < 0, y == 0, style) + suffix


def rule_string(x: float, fmt: str) -> str:
    """The exact value (the double snapped to 12 decimals) rounded half away from zero."""
    places, scale, style, suffix = FORMAT[fmt]
    v = exact12(x) * scale
    q = abs(v) * 10 ** places
    n = math.floor(q)
    if q - n >= Fraction(1, 2):
        n += 1
    return signed(digits(n, places), v < 0, v == 0, style) + suffix


def half_near(x: float, places: int, scale: int):
    """The half at `places` nearest to x (in x's own unit) if it lies within 1e-9 of x, else None."""
    v = Fraction(x) * scale
    step = Fraction(1, 10 ** places)
    k = math.floor(v / step)
    h = (k + Fraction(1, 2)) * step
    for cand in (h - step, h, h + step):
        if abs(v - cand) <= NEAR * scale:
            return cand / scale
    return None


def dyadic(f: Fraction) -> bool:
    return f.denominator & (f.denominator - 1) == 0


class Rounding:
    def __init__(self):
        self.ties, self.strings, self.snapped = [], 0, 0

    def expect(self, raw: float, kind: str):
        """The double this leaf must be stored as, and its ties."""
        check(isinstance(raw, float) and math.isfinite(raw), f'not a recorded double: {raw!r}')
        target = None
        for fmt in PRINTED[kind]:
            places, scale = FORMAT[fmt][0], FORMAT[fmt][1]
            h = half_near(raw, places, scale)
            if h is not None:
                check(dyadic(h), f'{raw!r}: a half that is not exact in binary ({fmt}); store it in its printed unit')
                check(target is None or target == h, f'{raw!r}: two different halves')
                target = h
        stored = float(target) if target is not None else raw
        check(target is None or Fraction(stored) == target, 'a half that does not survive as a double')
        if stored != raw:
            self.snapped += 1
        for fmt in PRINTED[kind]:
            a, b = site_string(stored, fmt), rule_string(stored, fmt)
            check(a == b, f'{stored!r} {fmt}: formatFig prints {a!r}, the rule gives {b!r}')
            self.strings += 1
            places, scale = FORMAT[fmt][0], FORMAT[fmt][1]
            if (exact12(stored) * scale * 10 ** places * 2).denominator == 1 and \
                    (exact12(stored) * scale * 10 ** places * 2).numerator % 2 == 1:
                tie = {'value': stored, 'fmt': fmt, 'prints': a}
                if stored != raw:
                    tie['unsnapped'] = raw
                self.ties.append(tie)
        return stored


# ---------------------------------------------------------------------------- the protocol, parsed here
def prose_facts(text):
    one = ' '.join(text.split())
    f = {}
    m = re.search(r'(\d+) participants, (\d) blocks, (\d+) targets from (\d+\.\d) to (\d+\.\d) Hz: (\d+),(\d+) trials', one)
    check(m, 'cohort line')
    f['people'], f['blocks'], f['targets'] = int(m[1]), int(m[2]), int(m[3])
    f['hz'] = [float(m[4]), float(m[5])]
    f['trials'] = int(m[6] + m[7])
    m = re.search(r'samples (\d+):(\d+)\)', one)
    f['samples'] = int(m[2]) - int(m[1])
    m = re.search(r'Window:\*\* 0–(\d) s', one)
    f['window_s'] = int(m[1])
    m = re.search(r'eight posterior sites, ((?:[A-Z0-9]+, ){7}[A-Z0-9]+)\.', one)
    f['sites'] = m[1].split(', ')
    f['rotation'] = {}
    for key, word in (('forward', 'Forward'), ('sideways', 'Sideways')):
        m = re.search(rf'\*\*{word}:\*\* one (?:row|column) \([^)]*?(\d+\.\d)°\)\. The eight sites move a mean of (\d+\.\d+) cm', one)
        check(m, f'{key} rotation')
        f['rotation'][key] = (float(m[1]), float(m[2]))
    f['maps'] = {}
    for m in re.finditer(r'\| (NB-\w+-1) \| ([^|]+) \| (\d\.\d)–(\d\.\d) cm \(mean (\d\.\d\d)\) \| ≤ (\d\.\d\d) cm \|', text):
        f['maps'][m[1]] = (m[2].strip().split(', '), float(m[3]), float(m[4]), float(m[5]), float(m[6]))
    m = re.search(r'move a mean of (\d), (\d) or (\d) cm in each direction', one)
    f['doses'] = [int(m[1]), int(m[2]), int(m[3])]
    m = re.search(r'An interval inside ±(\d) pp may be called', one)
    f['band'] = float(m[1])
    check('EEGNet is averaged over its three seeds first' in one, 'three EEGNet seeds')
    f['seeds'] = 3
    return f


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


def differences(cid):
    """The arm differences a contrast id names, by this audit's own reading of the families: [(first, second), ...];
    the contrast is the first difference, or for S7-did the first minus the second."""
    parts = cid.split('/')
    fam = parts[0]
    w = 250 if fam.startswith('S6') else 500
    if fam == 'S7-did':
        a, b = parts[1].split('-vs-')
        return [((d, 'deployed', parts[2], w), (d, 'deployed', 'ORIG', w)) for d in (a, b)]
    m = parts[1]
    cond = parts[2] if len(parts) == 3 else None
    orig = (m, 'deployed', 'ORIG', w)
    if fam in ('P', 'S1-drop', 'S6-1s-drop'):
        return [((m, 'deployed', cond, w), orig)]
    if fam in ('S2-mismatch', 'S6-1s-mismatch'):
        return [((m, 'deployed', cond, w), (m, 'recalibrated', cond, w))]
    if fam == 'S3-refit-loss':
        return [((m, 'recalibrated', cond, w), orig)]
    if fam == 'S4-spline':
        return [((m, 'deployed', 'SPL-' + cond.removesuffix('cm'), w), orig)]
    if fam == 'S5-spline0':
        return [((m, 'deployed', 'SPL-0', w), orig)]
    if fam == 'S5-loo':
        return [((m, 'deployed', 'SPL-LOO', w), orig)]
    check(fam == 'S5-step-vs-nb', f'{cid}: unknown family')
    return [((m, 'deployed', f'SPL-{cond}-STEP', w), (m, 'deployed', f'NB-{cond}-1', w))]


def trace_outside_arms(payload, agg, arm, order):
    """not_published says the spline arms and the shifted 1-s arms are absent as levels and enter only through
    contrasts minus the original cap, minus the neighbour map at the same angle (spline steps), or as 1-s eTRCA deployed
    minus recalibrated. Recompute every contrast mean from the arms, then trace each arm outside the payload."""
    used = []
    for c in agg['contrasts']:
        diffs = differences(c['id'])
        for a, b in diffs:
            check(a in arm and b in arm, f'{c["id"]}: an arm it names is missing')
        vals = [Fraction(arm[a]['accuracy_pct']) - Fraction(arm[b]['accuracy_pct']) for a, b in diffs]
        mean = vals[0] - vals[1] if len(vals) == 2 else vals[0]
        check(abs(mean - Fraction(c['mean_pp'])) <= NEAR, f'{c["id"]}: mean is not the difference of its arms')
        used += diffs
    outside = set(arm) - set(order)
    check(len(outside) == len(arm) - 39, 'arms outside the payload')
    for k in outside:
        m, variant, cond, w = k
        spline = w == 500 and variant == 'deployed' and cond.startswith('SPL-')
        shifted_1s = w == 250 and cond.startswith('NB-')
        check(spline or shifted_1s, f'{k}: outside the payload but neither a spline arm nor a shifted 1-s arm')
        pairs = [(a, b) for a, b in used if k in (a, b)]
        check(pairs, f'{k}: enters no contrast')
        for a, b in pairs:
            if cond.endswith('-STEP'):
                want = a == k and b == (m, 'deployed', cond.replace('SPL-', 'NB-').replace('-STEP', '-1'), 500)
            elif spline:
                want = a == k and b == (m, 'deployed', 'ORIG', 500)
            elif variant == 'deployed':
                want = a == k and b in ((m, 'deployed', 'ORIG', 250), (m, 'recalibrated', cond, 250))
            else:
                want = m == 'etrca' and b == k and a == (m, 'deployed', cond, 250)
            check(want, f'{k}: enters a contrast other than not_published states')
    item = [s for s in payload['not_published'] if s.startswith('Accuracies of the interpolated (spline) arms')]
    check(len(item) == 1 and all(p in item[0] for p in (
        'and of the shifted 1-s arms as levels', 'minus the original cap',
        'minus the neighbour map at the same angle (the spline steps)', 'deployed minus recalibrated (1-s eTRCA)')),
          'the not_published item on arm levels does not state how they enter')


def expected(payload, manifest, docs, rnd):
    agg, pca, freeze, e1, mvp = (docs['aggregate'], docs['personCountAudit'], docs['executionFreeze'], docs['e1Aggregate'],
                                 docs['mvp'])
    f = prose_facts(docs['prose'])
    E, how = {}, {}

    def put(path, value, kind='copied'):
        E[path] = value
        how[path] = kind

    for k in ('leaderboard', 'core_matrix', 'dataset_page'):
        put(f'$.placement.{k}', False, 'recomputed')
    put('$.placement.new_dataset_count', 0, 'recomputed')
    put('$.placement.new_model_count', 0, 'recomputed')
    put('$.placement.transfer_map.comparison', False, 'recomputed')
    put('$.placement.transfer_map.with', None, 'recomputed')

    people = agg['participants']
    check(people == f['people'] == 70, 'cohort size')
    tpp = f['blocks'] * f['targets']
    check(tpp * people == f['trials'], 'trials')
    put('$.cohort.people', people)
    put('$.cohort.blocks', f['blocks'])
    put('$.cohort.trials_per_person', tpp, 'recomputed')
    put('$.cohort.trials', f['trials'])
    put('$.cohort.targets', f['targets'])
    put('$.cohort.frequency_range_hz[0]', f['hz'][0])
    put('$.cohort.frequency_range_hz[1]', f['hz'][1])
    check(Fraction(agg['chance_pct']) == Fraction(100, f['targets']), 'chance')
    put('$.cohort.chance_pct', rnd.expect(agg['chance_pct'], 'pct'))
    put('$.cohort.window_s', f['window_s'])
    put('$.cohort.secondary_window_s', 1)
    put('$.cohort.sampling_hz', f['samples'] // f['window_s'], 'recomputed')
    check([d['id'] for d in payload['decoders']] == ['cca', 'fbcca', 'etrca', 'ridge', 'eegnet', 'cbramod'], 'decoders')
    put('$.decoders[5].weights_distributed', False)

    for i, mid in enumerate(('NB-FORWARD-1', 'NB-LEFT-1', 'NB-RIGHT-1')):
        reads, lo, hi, mean, off = f['maps'][mid]
        put(f'$.neighbour_maps[{i}].sites_kept', len(set(reads) & set(f['sites'])), 'recomputed')
        put(f'$.neighbour_maps[{i}].read_site_displacement_cm.min', rnd.expect(lo, 'cm'))
        put(f'$.neighbour_maps[{i}].read_site_displacement_cm.max', rnd.expect(hi, 'cm'))
        put(f'$.neighbour_maps[{i}].read_site_displacement_cm.mean', rnd.expect(mean, 'cm'))
        put(f'$.neighbour_maps[{i}].max_off_rotation_cm', rnd.expect(off, 'cm'))
        check(payload['neighbour_maps'][i]['reads'] == reads and payload['neighbour_maps'][i]['id'] == mid, f'{mid} reads')
        check(payload['neighbour_maps'][i]['kept'] == [s for s in f['sites'] if s in reads], f'{mid} kept sites')
    for key in ('forward', 'sideways'):
        d, cm = f['rotation'][key]
        put(f'$.rotation.{key}.degrees', rnd.expect(d, 'deg'))
        put(f'$.rotation.{key}.mean_site_move_cm', rnd.expect(cm, 'cm'))
    for i, d in enumerate(f['doses']):
        put(f'$.spline.doses_cm[{i}]', d)

    primary = [c for c in agg['contrasts'] if c['id'].startswith('P/')]
    put('$.statistics.bootstrap.draws', agg['bootstrap']['draws'])
    put('$.statistics.bootstrap.seed', agg['bootstrap']['seed'])
    put('$.statistics.bootstrap.same_draws_every_contrast', True)
    put('$.statistics.bootstrap.conditional_on_fitted_models', True)
    put('$.statistics.primary.family_size', len(primary), 'recomputed')
    level = primary[0]['interval_level']
    check(abs(Fraction(level) - (1 - Fraction(5, 1200))) < Fraction(1, 10 ** 15), 'Bonferroni level')
    put('$.statistics.primary.interval_level', rnd.expect(level, 'level'))
    put('$.statistics.secondary.contrasts', len(agg['contrasts']) - len(primary), 'recomputed')
    levels = {c['interval_level'] for c in agg['contrasts'] if not c['id'].startswith('P/')}
    check(levels == {0.95}, 'nominal 95% for every secondary contrast')
    put('$.statistics.secondary.interval_level', rnd.expect(levels.pop(), 'level'))
    put('$.statistics.secondary.familywise_claim', False)
    put('$.statistics.practical_band_pp', rnd.expect(f['band'], 'band'))

    # arms, by key
    arm = {(a['method'], a['variant'], a['condition'], a['window']): a for a in agg['arms']}
    order = ([(m, 'deployed', c, 500) for m in ('cca', 'fbcca', 'etrca', 'ridge', 'eegnet', 'cbramod')
              for c in ('ORIG', 'NB-FORWARD-1', 'NB-LEFT-1', 'NB-RIGHT-1')]
             + [(m, 'recalibrated', c, 500) for m in ('etrca', 'ridge', 'eegnet', 'cbramod')
                for c in ('NB-FORWARD-1', 'NB-LEFT-1', 'NB-RIGHT-1')]
             + [(m, 'deployed', 'ORIG', 250) for m in ('cca', 'fbcca', 'etrca')])
    check(len(payload['arms']) == len(order) == 39, '39 arms')
    for i, k in enumerate(order):
        a, served = arm[k], payload['arms'][i]
        check((served['method'], served['variant'], served['condition']) == k[:3], f'arm {i} is {k}')
        put(f'$.arms[{i}].window_s', k[3] // 250, 'recomputed')
        put(f'$.arms[{i}].accuracy_pct', rnd.expect(a['accuracy_pct'], 'pct'))
        put(f'$.arms[{i}].interval95_pct[0]', rnd.expect(a['interval95_pct'][0], 'pct'))
        put(f'$.arms[{i}].interval95_pct[1]', rnd.expect(a['interval95_pct'][1], 'pct'))

    # contrasts, in the aggregate's order
    check([c['id'] for c in payload['contrasts']] == [c['id'] for c in agg['contrasts']] and len(agg['contrasts']) == 144,
          'the 144 contrasts in the aggregate’s order')
    for i, c in enumerate(agg['contrasts']):
        s = payload['contrasts'][i]
        lo, hi = c['interval_pp']
        reading = 'lower' if hi < 0 else 'higher' if lo > 0 else 'unresolved'
        check(s['direction'] == reading == c['direction'], f'{c["id"]}: reading')
        check(s['role'] == ('primary' if c['id'].startswith('P/') else 'secondary') == c['role'], f'{c["id"]}: role')
        parts = c['id'].split('/')
        check(s['family'] == parts[0], f'{c["id"]}: family')
        if parts[0] == 'S7-did':
            check(s['pair'] == parts[1].split('-vs-') and s['condition'] == parts[2] and 'decoder' not in s, c['id'])
        else:
            check(s['decoder'] == parts[1] and 'pair' not in s, c['id'])
            check(s['condition'] == (parts[2] if len(parts) == 3 else {'S5-spline0': 'SPL-0', 'S5-loo': 'SPL-LOO'}[parts[0]]),
                  f'{c["id"]}: condition')
        put(f'$.contrasts[{i}].window_s', 1 if parts[0].startswith('S6') else 2, 'recomputed')
        put(f'$.contrasts[{i}].interval_level', c['interval_level'])
        put(f'$.contrasts[{i}].mean_pp', rnd.expect(c['mean_pp'], 'mean'))
        put(f'$.contrasts[{i}].interval_pp[0]', rnd.expect(lo, 'lower'))
        put(f'$.contrasts[{i}].interval_pp[1]', rnd.expect(hi, 'upper'))
        band = lo >= -f['band'] and hi <= f['band']
        check(band == c['within_practical_band'], f'{c["id"]}: band flag')
        put(f'$.contrasts[{i}].within_practical_band', band, 'recomputed')
    trace_outside_arms(payload, agg, arm, order)

    # people counts, from the person-count audit's rows
    rows = pca['contrasts']
    m = re.search(r'10\*D <= -n with D the per-person difference in correct trials and n = (\d+) \((\d+) for EEGNet\)',
                  pca['method']['count_rule'])
    check(m and int(m[1]) == tpp and int(m[2]) == f['seeds'] * tpp, 'the count rule')
    put('$.people_counts.of', people)
    put('$.people_counts.descriptive', True)
    put('$.people_counts.prespecified', True)
    put('$.people_counts.threshold_pp', 10)
    put('$.people_counts.threshold_trials', tpp // 10, 'recomputed')
    put('$.people_counts.trials_per_person', tpp, 'recomputed')
    put('$.people_counts.eegnet_threshold_trials', f['seeds'] * tpp // 10, 'recomputed')
    put('$.people_counts.eegnet_trials_per_person', f['seeds'] * tpp, 'recomputed')
    s1 = [c['id'] for c in agg['contrasts'] if c['id'].startswith('S1-drop/')]
    s4 = [c['id'] for c in agg['contrasts'] if re.fullmatch(r'S4-spline/[a-z]+/[A-Z]+-1cm', c['id'])]
    check(list(payload['people_counts']['primary']) == [c['id'] for c in primary], 'primary count ids')
    check(list(payload['people_counts']['secondary_descriptive']) == s1 + s4, 'secondary count ids')
    for group, ids in (('primary', [c['id'] for c in primary]), ('secondary_descriptive', s1 + s4)):
        for cid in ids:
            r = rows[cid]
            check(r['checks'] and all(r['checks'].values()), f'{cid}: an audit check failed')
            put(f'$.people_counts.{group}.{cid}.losing_10pp_or_more_exact', r['people_down_10pp_or_more_exact'])
            put(f'$.people_counts.{group}.{cid}.gaining_10pp_or_more_exact', r['people_up_10pp_or_more_exact'])
    summary = pca['results']['primary_people_down_10pp_or_more_of_70']
    for c in primary:
        _, dec, cond = c['id'].split('/')
        check(summary[dec][cond.split('-')[1].lower()] == rows[c['id']]['people_down_10pp_or_more_exact'], c['id'])

    # sensitivity: the audit's summary, recomputed from the 67-person means
    cs = pca['results']['channel_check_sensitivity']
    moved = max(abs(Fraction(c['sensitivity_without_flagged']['mean_pp']) - Fraction(c['mean_pp'])) for c in primary)
    check(abs(moved - Fraction(cs['max_abs_shift_of_the_12_primary_means_pp'])) < Fraction(1, 10 ** 12), 'largest shift')
    keep = all((c['sensitivity_without_flagged']['mean_pp'] < 0) == (c['mean_pp'] < 0) for c in primary)
    check(keep and cs['all_12_primary_means_keep_their_sign'] is True, 'signs')
    flagged = people - primary[0]['sensitivity_without_flagged']['participants']
    check(flagged == cs['flagged_people'] == 3, 'three flagged people')
    put('$.sensitivity.people_flagged', flagged, 'recomputed')
    put('$.sensitivity.people', cs['people_in_sensitivity_analysis'])
    put('$.sensitivity.max_abs_shift_of_primary_means_pp', rnd.expect(cs['max_abs_shift_of_the_12_primary_means_pp'], 'shift'))
    put('$.sensitivity.primary_means_keep_sign', keep, 'recomputed')
    check(site_string(payload['sensitivity']['max_abs_shift_of_primary_means_pp'], 'num1') == '1.1', 'at most 1.1')

    # bridges
    track = next(t for t in mvp['tracks'] if t['id'] == 'beta-8ch')
    pub = {r['id']: r['y'] for r in track['rows']}
    for key, rid in (('cca', 'cca'), ('ridge', 'spectral-ridge'), ('cbramod', 'cbramod')):
        o = arm[(key, 'deployed', 'ORIG', 500)]['accuracy_pct']
        put(f'$.bridges.{key}.original_pct', rnd.expect(o, 'pct'))
        put(f'$.bridges.{key}.published_pct', rnd.expect(pub[rid], 'pct'))
        put(f'$.bridges.{key}.equal', o == pub[rid], 'recomputed')
    three = arm[('eegnet', 'deployed', 'ORIG', 500)]['accuracy_pct']
    check(abs(three - pub['eegnet']) < 0.23, 'EEGNet within 0.23 points')
    put('$.bridges.eegnet.three_seed_mean_pct', rnd.expect(three, 'pct'))
    put('$.bridges.eegnet.published_one_seed_pct', rnd.expect(pub['eegnet'], 'pct'))
    fb = arm[('fbcca', 'deployed', 'ORIG', 500)]['accuracy_pct']
    check(fb == e1['protocols']['beta-8ch']['fbcca']['mean_balanced_accuracy_pct'] == 79.08928571428571, 'E1 equality')
    put('$.bridges.fbcca_original_pct', rnd.expect(fb, 'pct'))
    put('$.rights.cbramod.distributed', False)

    # how it was checked
    check(pca['verdict'] == 'PASS', 'person-count audit verdict')
    n_ok, n_all = map(int, re.fullmatch(r'(\d+) of (\d+)', pca['checks_passed']).groups())
    check(n_ok == n_all, 'person-count audit checks')
    # One audit, the person-count audit, stands behind the audit item: its interval figure and its checks.
    check([h['id'] for h in payload['how_checked']] == ['prespecified', 'freeze', 'audit', 'interpretation']
          and all(h['state'] == 'pass' for h in payload['how_checked']), 'how it was checked')
    check(pca['results']['primary_intervals']['reproduced_by_the_informational_scheme'] is True, 'primary intervals')
    put('$.how_checked[2].max_abs_interval_difference_pp', pca['results']['primary_intervals']['max_abs_diff_pp'])
    put('$.how_checked[2].checks_passed', n_ok)
    put('$.how_checked[2].checks', n_all)
    check(freeze['files_sha256']['protocol.json'] == agg['protocol_sha256'] == manifest['protocol_identity']['sha256'],
          'protocol identity')
    return E, how, f


def audit():
    manifest_bytes = MANIFEST.read_bytes()
    manifest = json.loads(manifest_bytes)
    data = SERVED[0].read_bytes()
    check(all(p.read_bytes() == data for p in SERVED), 'the two served copies differ')
    payload = json.loads(data)
    check(payload['schema_version'] == manifest['payload']['schema_version'] == 'bci-report-electrode-shift-update-v1'
          and payload['release_id'] == manifest['release_id'] == 'electrode-shift-update-20261106', 'release identity')
    check(payload['generated_at'] == manifest['release_date'], 'release date')
    docs = records(manifest)
    chk = docs['interpretationCheck']
    check(chk['verdict'].startswith('Supports publication') and chk['inputs_sha256']['aggregate.json']
          == manifest['records']['aggregate']['sha256'], 'the interpretation check does not support this file')
    check(chk['what_is_primary']['outcome'].startswith('10 of 12 lower; CCA and FBCCA to the right unresolved'),
          'primary outcome')
    rnd = Rounding()
    E, how, facts = expected(payload, manifest, docs, rnd)

    served = {k: v for k, v in flatten(payload).items() if not k.startswith('$.rounding.')}
    missing = sorted(set(E) - set(served))
    extra = sorted(set(served) - set(E))
    check(not missing, f'expected but not served: {missing[:5]}')
    check(not extra, f'served but not audited: {extra[:5]}')
    wrong = [k for k in E if not same(E[k], served[k])]
    check(not wrong, f'served values differ: {[(k, served[k], E[k]) for k in wrong[:5]]}')

    # rounding block
    r = payload['rounding']
    check(r['rule'] == manifest['rounding']['rule'] == 'exact value rounded half away from zero at the printed precision',
          'rounding rule')
    check(r['helper_sha256'] == digest(HELPER.read_bytes()), 'the payload names another rounding helper')
    got = sorted(json.dumps({k: t[k] for k in t if k != 'leaf'}, sort_keys=True) for t in r['ties'])
    want = sorted(json.dumps(t, sort_keys=True) for t in rnd.ties)
    check(got == want, f'rounding.ties differ from the halves found here: {len(got)} against {len(want)}')
    values = set(served.values())
    for t in r['ties']:
        check(t['value'] in values and site_string(t['value'], t['fmt']) == rule_string(t['value'], t['fmt']) == t['prints'],
              f'tie {t["leaf"]}: not a leaf or prints otherwise')
    outside = manifest['rounding']['known_ties_outside_payload']
    arm_conds = {(a['method'], a['variant'], a['condition']) for a in payload['arms']}
    for o in outside:
        method, variant, cond = o['leaf'].split()[1:4]
        rec = [a for a in docs['aggregate']['arms'] if (a['method'], a['variant'], a['condition'], a['window'])
               == (method, variant, cond, 500)]
        check(len(rec) == 1 and (method, variant, cond) not in arm_conds and abs(rec[0]['accuracy_pct'] - o['value']) <= 1e-9
              and site_string(o['value'], o['fmt']) == rule_string(rec[0]['accuracy_pct'], o['fmt']) == o['prints'],
              f'{o["leaf"]}: not a half of the record outside the payload')

    # strings: identity, rights, caveats and provenance
    track = next(t for t in docs['mvp']['tracks'] if t['id'] == 'beta-8ch')
    ds = payload['rights']['dataset']
    check(ds['attribution'] == track['attribution'] and ds['license'] == track['license'] == 'CC BY 4.0'
          and ds['licenseUrl'] == track['licenseUrl'] and ds['revision'] == json.loads(track['version'].split(' · ', 1)[1])['mirror'],
          'BETA rights are not the released record')
    cb = next(r for r in track['rows'] if r['id'] == 'cbramod')['modelRights']
    check(cb == 'Code: MIT · Weights: Apache-2.0 (official model card)' and payload['rights']['cbramod']['code'] == 'MIT'
          and payload['rights']['cbramod']['weights'] == 'Apache-2.0 (official model card)', 'CBraMod terms')
    check(payload['interval_method'] == manifest['interval_method']
          == f'participant bootstrap, {docs["aggregate"]["bootstrap"]["draws"]:,} draws', 'interval method')
    check('interval' not in json.dumps(payload['bridges']), 'a bridge carries an interval')
    check(payload['cohort']['decoding_sites'] == facts['sites'], 'decoding sites')
    cav = {c['id']: c['text'] for c in payload['caveats']}
    pc = payload['people_counts']
    check(pc['rule'] == (f'decided in whole trials: a change of exactly {pc["threshold_pp"]} points '
                         f'({pc["threshold_trials"]} of {pc["trials_per_person"]} trials; {pc["eegnet_threshold_trials"]} '
                         f'of {pc["eegnet_trials_per_person"]} for EEGNet) counts'), 'the count rule string')
    check(f'over {pc["trials_per_person"]} trials (EEGNet over {pc["eegnet_trials_per_person"]},'
          in payload['metric_units']['accuracy_pct'], 'the accuracy unit string')
    hc = {h['id']: h['text'] for h in payload['how_checked']}
    check(f'losing or gaining {pc["threshold_pp"]} points or more' in hc['audit']
          and 'repeated the channel check' in hc['audit'] and 'from the sealed predictions' in hc['audit'],
          'the audit item text')
    pca = docs['personCountAudit']
    check('does not import or copy the study code' in pca['independence']
          and 'opened files read-only and wrote nothing' in pca['read_only']
          and 'sealed scores' in pca['method']['unit'], 'the person-count audit does not state what the audit item says')
    check(not any(re.search(r'\bsecond\b|every claim', t, re.I) for t in hc.values()),
          'how_checked counts the one audit twice or claims more than the records show')
    check('Did not design, run or audit' in chk['reviewer'] and chk['reviewed_at'] < manifest['release_date']
          and hc['interpretation'].endswith('against the records before publication.'), 'the interpretation item')
    check(list(cav) == ['rigid-shift', 'template-positions', 'conditional-intervals', 'one-dataset', 'baselines',
                        'interpolation', 'recalibration-known-shift'], 'caveat ids')
    nm = payload['neighbour_maps']
    tp = cav['template-positions']
    for s in (f'{nm[0]["read_site_displacement_cm"]["mean"]:.2f} cm forward',
              f'{nm[1]["read_site_displacement_cm"]["mean"]:.2f} cm sideways',
              f'keep {nm[0]["sites_kept"]} and {nm[1]["sites_kept"]} of the eight'):
        check(s in tp, f'the template-positions caveat does not carry {s!r} from its leaves')
    check(f'offline {payload["cohort"]["targets"]}-target' in cav['one-dataset'], 'one-dataset caveat')
    prov = payload['provenance']
    rec = manifest['records']
    check(prov['manifest_sha256'] == digest(manifest_bytes), 'the served file names another manifest')
    check(prov['sources'] == {'aggregate': rec['aggregate']['sha256'], 'audit_receipt': rec['auditReceipt']['sha256'],
                                     'person_count_audit': rec['personCountAudit']['sha256'],
                                     'interpretation_check': rec['interpretationCheck']['sha256'],
                                     'protocol_prose': rec['protocolProse']['sha256'],
                                     'execution_freeze': rec['executionFreeze']['sha256'],
                                     'core_protocol_fbcca': rec['e1Aggregate']['sha256']}, 'record hashes')
    check(prov['protocol_sha256'] == manifest['protocol_identity']['sha256'], 'protocol identity')

    # what stays out
    text = json.dumps(payload, ensure_ascii=False)
    for k in ABSENT_KEYS:
        check(f'"{k}"' not in text, f'refused key {k}')
    check(not re.search(r'per_seed|per_person_|down5|up5|"median', text), 'per-seed, per-person, 5-point or median key')
    for name, rx in FORBIDDEN_TEXT:
        for s in strings(payload):
            check(not rx.search(s), f'{name} in the served file')
    people = payload['cohort']['people']
    for s in strings(payload):
        if re.search(r'flag|exclud', s, re.I):
            numbers = [int(n) for n in re.findall(r'(?<![\d.,])\d+(?![\d.,])', s)]
            check(not any(1 <= n <= people for n in numbers), 'a participant number beside flag or exclusion text')
    flag_ints = {k: v for k, v in payload['sensitivity'].items() if isinstance(v, int) and not isinstance(v, bool)}
    check(flag_ints == {'people_flagged': 3, 'people': people - 3}, 'the flag block holds only the two cohort counts')
    check(not re.search(r'[\u3400-\u9fff]', text), 'Han characters')

    counts = {'copied': 0, 'recomputed': 0}
    for k in E:
        counts['recomputed' if how[k] == 'recomputed' else 'copied'] += 1
    return {
        'status': 'pass',
        'release_id': payload['release_id'],
        'export_sha256': digest(data),
        'manifest_sha256': digest(manifest_bytes),
        'auditor': 'pipeline/publication/audit_electrode_shift_export.py',
        'independence': ('A separate program from the export, importing nothing from it or from the rounding helper. It '
                         'reads the served bytes, the release manifest and the read-only copies of the pinned records, '
                         'parses the prose protocol with its own patterns, takes the counts of people from the '
                         'person-count audit’s rows, recomputes the readings, the practical-band flags and the '
                         'sensitivity summary, and recomputes every printed string with its own Fraction arithmetic.'),
        'figures_compared': len(E),
        'copied_from_records': counts['copied'],
        'recomputed': counts['recomputed'],
        'stored_as_exact_halves': rnd.snapped,
        'printed_strings_recomputed': rnd.strings,
        'ties': len(r['ties']),
        'known_ties_outside_payload': len(outside),
        'arms': len(payload['arms']),
        'contrasts': len(payload['contrasts']),
        'refused_keys_checked_absent': list(ABSENT_KEYS),
        'checks': [
            'the two served copies are byte-identical, and the served file names the manifest and the record hashes it was built from',
            'every record copy is read-only and is the pinned record; the audit receipt is pinned and never parsed; mvp.json is the pinned released file',
            'the quoted owner decisions D38, D45 and D46 are the neutral copy’s texts',
            'every number, flag and null in the served file has an expected value derived here, type included, and every expected value is in the file',
            'the 39 arms and 144 contrasts equal the aggregate; each reading and practical-band flag follows from its interval',
            'every contrast mean is the difference of the arms its family names; each arm outside the 39 is a spline arm or a shifted 1-s arm and enters only through the contrasts not_published names',
            'how_checked names the person-count audit once, with its interval figure and its checks, and the interpretation check as the record states it',
            'the counts of people equal the person-count audit’s exact rows; its summary table agrees with them',
            'the sensitivity summary is recomputed from the 67-person means: largest shift and signs',
            'the bridges equal mvp.json’s beta-8ch cells and E1’s 8-electrode filter-bank CCA mean; no bridge carries an interval',
            'each printed leaf is its recorded double or the exact half within 1e-9 of it; every printed string is recomputed by toFixed emulation and by the half-away rule, and they agree; rounding.ties are exactly the halves found here',
            'the two spline-arm halves the plan lists are halves of the record outside the 39 arms',
            'no per-seed value, float count field, 67-person interval, prediction hash, 5-point count, median, participant id, private path, host name, conference word, update word, refused wording or ranking word in the served file',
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
        if re.fullmatch(r'[a-z0-9-]+', v) and v.startswith('v9-'):   # a page anchor, not a version label
            return
        yield re.sub(r'Figshare(?: record)? \d+ v\d+(?![\w.])', 'Figshare record', v)


def write_audit():
    result = audit()
    AUDIT.write_text(json.dumps(result, indent=2, ensure_ascii=False) + '\n')
    return result


if __name__ == '__main__':
    print(json.dumps(write_audit(), indent=2, ensure_ascii=False))
