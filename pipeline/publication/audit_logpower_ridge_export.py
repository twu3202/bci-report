"""Independent audit of logpower-ridge-update.json: every figure in the served file against the pinned sources.

A separate program from export_logpower_ridge_update.py. It imports nothing from that export and nothing from
site_rounding.py (it reads that helper's bytes only to compare its hash): it reads the served bytes, the release
manifest, the read-only copies of the research records the manifest pins and the three comparison payloads, builds its
own table of what every number, flag and null in the served file must be, and compares the two one for one:

- every number, boolean and null in the served file has an expected value here, type included, and every expected
  value is in the file: nothing unaudited, nothing missing;
- the comparator cells and the P1 and S1 contrasts come from the aggregate, required equal to the full-precision
  tables of the results handoff (a second record); the selection and its candidate count are recomputed here from the
  three comparison payloads under the protocol's rule and required equal to the numeric audit's own count; readings
  from the intervals; chance flags by the core rule; the G4 comparators equal to their served leaves;
- every printed figure is formatted here twice, with this file's own code: the exact value rounded half away from
  zero (Fraction arithmetic) and what the site's toFixed prints for the stored double (Decimal, half up on the exact
  binary value); the two must agree, and every half is listed in rounding.ties;
- strings: the label, definition, reading words, selection words, approved methods lines, caveat placement, rights,
  hashes and the not-published list; and the refusals of beside §2.2 by key, value and text, with this file's own
  patterns.

    python3 pipeline/publication/audit_logpower_ridge_export.py
"""
from __future__ import annotations

import hashlib
import json
import math
import re
from decimal import ROUND_HALF_UP, Decimal, localcontext
from fractions import Fraction
from pathlib import Path

import nsp_guard
from ssvep_followups import blocks_cca

PROJECT = Path(__file__).resolve().parents[2]
REVIEW = PROJECT / 'research/publication_review_20261106'
MANIFEST = REVIEW / 'logpower-ridge-release-manifest.json'
AUDIT = REVIEW / 'logpower-ridge-export-audit.json'
SERVED = (PROJECT / 'site/src/data/logpower-ridge-update.json',
          PROJECT / 'site/public/data/logpower-ridge-update.json')
HELPER = PROJECT / 'pipeline/publication/site_rounding.py'
NEUTRAL_OWNER = 'research/publication_review_20261106/owner-decisions.json'
COPIES = 'research/publication_review_20261106/inputs/logpower-ridge/'
ORIGINALS = 'research/site_round_20261105/experiments/e8-logpower-ridge/'

D41_LABEL = 'log band-power ridge (5 bands, visible channels)'
ORDER = ['mi-rest', 'beta-8ch', 'beta-4ch', 'arithmetic-rest', 'p300-target', 'semantic-target', 'sleep-scalp']
SSVEP = {'beta-8ch', 'beta-4ch'}
NEGATIVE_CONTROL = SSVEP
SAME_LEAF = {'mi-rest': 'singlem', 'arithmetic-rest': 'reve-large', 'sleep-scalp': 'steegformer-large'}
NOT_IN_SELECTION = re.compile(r'^(?:zuna\b|eeg-fm-masking/)')
NOTES_ON = {'mi-rest': ['other-chains'], 'beta-8ch': ['beta-control'], 'beta-4ch': ['beta-control'],
            'arithmetic-rest': ['other-chains', 'recording-order'], 'p300-target': ['erp-low-band'],
            'semantic-target': ['erp-low-band'], 'sleep-scalp': []}
METHOD_NOTES = ['sleep-periodogram', 'fixed-alpha']
# The three halves the plan lists for this payload (§12.1): value in the stored unit, format, printed string.
PLAN_TIES = {(-40.625, 'sgr2', '−40.63'), (-9.75, 'sgr1', '−9.8'), (4.75, 'pct1raw', '4.8%')}
NOT_PUBLISHED = [
    'Per-window predictions, per-person scores, per-fold values and row identifiers.',
    'Features, fitted scalers and heads, the ridge alpha chosen in each fold, and the inner validation scores.',
    'The values of two internal checks, a train-selected alpha and a microvolt input view, and their per-protocol '
    'differences: the methods entry prints their two approved summary lines.',
    'An input view without window-mean removal, which was never scored.',
    'Bridge and validity-gate receipts beyond pass or fail.',
    'Compute, hosts, paths and run times.',
    'The research protocol, aggregate, audit, reviews and handoffs themselves, pinned by SHA-256 in the release manifest.',
]
ASPECTS = ['Resolution', 'Normalisation', 'Clipping', 'Estimator', 'Window mean', 'Sampling rate', 'Range', 'Transform',
           'Head']
LICENCES = [('ds003810', 'CC0-1.0'), ('EEGMAT', 'ODC-By 1.0'), ('ds006593', 'CC0-1.0'),
            ('TMNRED / ds005383', 'CC BY 4.0, the stricter of the CC0 metadata and the CC BY 4.0 publication terms'),
            ('EESM19 scalp subset', 'CC0-1.0'), ('BETA', 'CC BY 4.0')]

# Refusals (beside §2.2), this file's own patterns.
KEYS_NEVER = {'run_facts', 'code_sha256', 'bridge_readings', 'internal_only', 'best_encoder_model', 'cells', 'B', 'C',
              'pre_execution_review_sha256_at_run', 'clipped_sample_fraction', 'floor_channel_window_fraction'}
KEY_WORDS = re.compile(r'(?:^|[_\s-])per[_\s-]|seed_|prediction|feature|subject|host|path|machine|device|seconds|rss')
FOLD_WORD = re.compile(r'fold')
# Host, volume and user words come through blocks_cca.REFUSED_TEXT and the names read from the records.
TEXT_NEVER = re.compile(r'nsp|stage a|iclr|openreview|zuna|eeg-fm-masking|workstation|anonymous', re.IGNORECASE)
ROOTS = re.compile(r'/(?:Users|home|Volumes|mnt|root|private|media|tmp|srv|opt|var)/|(?:^|[\s(])~/', re.IGNORECASE)
VERSION = re.compile(r'(?<![./\w-])v\d+\b')
UPDATED = re.compile(r'(?<![\w-])(?:updated?|added|newly)(?![\w.-])|\bnew in\b|\bsince \d', re.IGNORECASE)
ORDERING = re.compile(r'\b(?:best|highest|top|winners?|leads?|strongest|weakest|ranks?|ranked|ranking)\b'
                      r'|\bno difference\b|\b(?:at|near) chance\b|\bdelta power\b', re.IGNORECASE)
CLAIMS = re.compile(r'\bbeats?\b|outperform|\bmatch(?:es)?\b|\bequals\b|\bas good as\b|\brecommended baseline\b'
                    r'|\bimproved baseline\b|\bweak\b|\bmis-specified\b', re.IGNORECASE)
NEGATED = re.compile(r"\b(?:not|no|never|nor|neither|without|cannot|none|nothing|outside)\b|n't\b", re.IGNORECASE)
HAN = re.compile(r'[㐀-鿿豈-﫿]')
FIGURE_55 = re.compile(r'(?<![\d.,])55(?:\.0+)?\s*(?:%|per ?cent|percent)|\b0\.55\b', re.IGNORECASE)


class AuditFailure(Exception):
    pass


def check(ok, message):
    if not ok:
        raise AuditFailure(message)


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def is_num(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool)


# ------------------------------------------------------------------------------------- number formatting (own)
FMT = {   # places, sign style, suffix, scale; every format here takes the stored value in its printed unit
    'pct2raw': (2, 'js', '%'), 'pct1raw': (1, 'js', '%'), 'num3': (3, 'minus', ''), 'ppr2': (2, 'blank0', ' pp'),
    'sgr2': (2, 'blank0', ''), 'sgr1': (1, 'blank0', ''), 'count': (None, 'locale', ''),
}


def to_fixed(x: float, places: int) -> str:
    """What Number.prototype.toFixed prints: the double's exact binary value, half up on the magnitude."""
    with localcontext() as ctx:
        ctx.prec = 90
        d = Decimal(abs(x)).quantize(Decimal(1).scaleb(-places), rounding=ROUND_HALF_UP)
    return ('-' if x < 0 else '') + format(d, 'f')


def half_away(q: Fraction, places: int) -> str:
    """|q| rounded half away from zero at `places`, as digits."""
    n = abs(q) * 10 ** places
    whole = n.numerator // n.denominator
    if n - whole >= Fraction(1, 2):
        whole += 1
    s = str(whole).rjust(places + 1, '0')
    return f'{s[:-places]}.{s[-places:]}' if places else s


def signed(digits: str, negative: bool, zero: bool, style: str) -> str:
    if style == 'js':
        return ('-' if negative else '') + digits
    if style == 'minus':
        return ('−' if negative else '') + digits
    if style == 'blank0':
        return ('' if zero else '−' if negative else '+') + digits
    raise ValueError(style)


def exact_of(stored: float) -> Fraction:
    """The exact value a stored double stands for: snapped to 12 decimals, as every percent block is."""
    with localcontext() as ctx:
        ctx.prec = 90
        return Fraction(Decimal(stored).quantize(Decimal(1).scaleb(-12)))


def rule_string(exact: Fraction, fmt: str) -> str:
    places, style, suffix = FMT[fmt]
    if style == 'locale':
        check(exact.denominator == 1, 'a count is a whole number')
        return f'{exact.numerator:,}'
    return signed(half_away(exact, places), exact < 0, exact == 0, style) + suffix


def site_string(stored, fmt: str) -> str:
    places, style, suffix = FMT[fmt]
    if style == 'locale':
        return f'{int(stored):,}'
    if style == 'js':
        return to_fixed(float(stored), places) + suffix
    mag = to_fixed(abs(float(stored)), places)
    return signed(mag, stored < 0, stored == 0, style) + suffix


def is_half(exact: Fraction, fmt: str) -> bool:
    places = FMT[fmt][0]
    if places is None:
        return False
    q = abs(exact) * 10 ** places
    return q - (q.numerator // q.denominator) == Fraction(1, 2)


def stored_for(raw: float, fmt: str) -> float:
    """The double the site should carry for a printed leaf: the value itself, or, within 1e-9 of a half that binary
    holds exactly, that half."""
    places = FMT[fmt][0]
    if places is None:
        return raw
    step = Fraction(1, 10 ** places)
    x = Fraction(raw)
    k = math.floor(x / step - Fraction(1, 2))
    lo, hi = (k + Fraction(1, 2)) * step, (k + Fraction(3, 2)) * step
    h = lo if abs(x - lo) <= abs(x - hi) else hi
    dyadic = h.denominator & (h.denominator - 1) == 0
    if abs(x - h) <= Fraction(1, 10 ** 9) and dyadic:
        return float(h)
    return raw


# ------------------------------------------------------------------------------------- sources
def sources(manifest):
    """The research records from their read-only copies only (checked against the pin and the original), and the
    comparison payloads in place (checked against the pin)."""
    docs = {}
    for k, ref in manifest['inputs']['records'].items():
        check(ref['file'].startswith(ORIGINALS) and ref['copy'] == COPIES + ref['file'][len(ORIGINALS):],
              f'{k}: the record or its copy is out of place')
        copy = PROJECT / ref['copy']
        check(copy.exists() and not copy.stat().st_mode & 0o222, f'{k}: the copy is missing or writable')
        data = copy.read_bytes()
        check(digest(data) == ref['sha256'], f'{k}: the copy is not the pinned record')
        original = PROJECT / ref['file']
        if original.exists():
            check(digest(original.read_bytes()) == ref['sha256'], f'{k}: the original no longer has its pin')
        docs[k] = json.loads(data) if ref['file'].endswith('.json') else data.decode('utf-8')
    for k, ref in manifest['inputs']['comparison_payloads'].items():
        data = (PROJECT / ref['file']).read_bytes()
        check(digest(data) == ref['sha256'], f'{k}: the comparison payload is not the pinned one')
        docs[k] = json.loads(data)
    emb = manifest['inputs']['embedded']['preExecutionRound1']
    check(digest(docs['preExecution']['previous_review']['verbatim_text'].encode('utf-8')) == emb['sha256'],
          'round 1 of the pre-execution check is not the embedded bytes')
    return docs


def handoff_tables(text):
    """The results handoff's §3.1 and §3.2 rows at full precision, in percent (a second record of every value)."""
    num = r'[−+-]?\d+(?:\.\d+)?'
    val = lambda s: float(s.replace('−', '-'))
    cells, contrasts = {}, {}
    for pid in ORDER:
        m = re.search(rf'^\| {re.escape(pid)} \| (\d+) \| ({num}) \| ({num}) \| \[({num}), ({num})\] \| ({num}) \| '
                      rf'({num}) \| ({num}) \((.+?)\) \|$', text, re.M)
        check(m is not None, f'{pid}: the handoff has no cell row')
        cells[pid] = {'people': int(m.group(1)), 'chance': val(m.group(2)), 'ba': val(m.group(3)),
                      'lo': val(m.group(4)), 'hi': val(m.group(5)), 'f1': val(m.group(6)), 'sr': val(m.group(7)),
                      'comp': val(m.group(8)), 'comp_name': m.group(9)}
        m = re.search(rf'^\| {re.escape(pid)} \| ({num}) \[({num}), ({num})\], ([a-z ]+) \| ({num}) \[({num}), ({num})\], '
                      rf'([a-z ]+) \|$', text, re.M)
        check(m is not None, f'{pid}: the handoff has no contrast row')
        contrasts[pid] = {'P1': (val(m.group(1)), val(m.group(2)), val(m.group(3)), m.group(4)),
                          'S1': (val(m.group(5)), val(m.group(6)), val(m.group(7)), m.group(8))}
    m = re.search(rf'^\| beta-4ch \| .+? \| ({num}) \[({num}), ({num})\], above \(small\) \|$', text, re.M)
    check(m is not None, 'the handoff has no beta-4ch D1 row')
    d1 = tuple(val(m.group(i)) for i in (1, 2, 3))
    return cells, contrasts, d1


def near(a, b, tol=1e-9):
    return abs(a - b) <= tol


# ------------------------------------------------------------------------------------- the selection, recomputed
def frozen_rows(docs, pid):
    """(id, proportion, served leaf, name, file) of every frozen-encoder row the protocol's rule names."""
    rows = []
    track = next(t for t in docs['mvp']['tracks'] if t['id'] == pid)
    for r in track['rows']:
        if r['family'] == 'foundation' and r['mode'].startswith('Frozen encoder'):
            rows.append((f'mvp:{r["id"]}', Fraction(r['y']) / 100, r['y'], r['name'], f'{pid}-results.csv'))
    for c in docs['eegptCore']['cells']:
        if c['protocol'] == pid and c.get('balanced_accuracy') is not None:
            rows.append(('eegpt', Fraction(c['balanced_accuracy']), c['balanced_accuracy'], 'EEGPT',
                         'eegpt-core-update.json'))
    v9 = docs['foundationModels']['results']['foundation-models-v9']
    model = {m['id']: m for m in v9['models']}
    for r in v9['frozen_probe']:
        if r['protocol'] != pid or NOT_IN_SELECTION.match(r['model']) or r.get('balanced_accuracy') is None:
            continue
        if model[r['model']]['panel'] != 'matrix':
            continue
        rows.append((f'v9:{r["model"]}', Fraction(r['balanced_accuracy']), r['balanced_accuracy'],
                     model[r['model']]['name'], 'foundation-models-update.json'))
    return rows


# ------------------------------------------------------------------------------------- expected table
def flatten(value, trail=()):
    if isinstance(value, dict):
        for k, v in value.items():
            yield from flatten(v, trail + (k,))
    elif isinstance(value, list):
        for i, v in enumerate(value):
            yield from flatten(v, trail + (i,))
    else:
        yield trail, value


def expected_table(docs, served):
    """Every number, boolean and null the served file must hold, and the printed format of each printed leaf."""
    E, P = {}, {}       # trail -> expected value; trail -> printed format
    ag, pr = docs['aggregate'], docs['protocol']
    cells, hand, d1h = handoff_tables(docs['resultsHandoff'])
    audit_rows = {c['id'].split('.')[0]: c['detail'] for c in docs['audit']['checks'] if c['id'].endswith('.comparators')}

    def put(trail, value, fmt=None):
        E[trail] = value
        if fmt:
            P[trail] = fmt

    def pct12(x):
        return round(x * 100, 12)

    # placement
    for k, v in {'pointer_carries_figures': False, 'core_matrix_row': False, 'home_matrix': False,
                 'leaderboard': False, 'register_row': False, 'new_model_count': 0, 'new_dataset_count': 0}.items():
        put(('placement', k), v)
    # design, read here from the protocol's own text
    m = pr['methods']
    view = m['arms']['A']['input_view']
    rs = re.search(r'resample_poly\(4, 5\) (\d+) -> (\d+) Hz', view)
    clip = re.search(r'clip to \+/-(\d+)', view)
    floor = re.search(r'floor (1e-\d+)', m['per_window_log_power'])
    alpha = re.search(r'alpha fixed at (\d+)', m['arms']['A']['head'])
    check(rs and clip and floor and alpha, 'the protocol no longer states the input view')
    for i, band in enumerate(m['bands_hz']):
        for j, edge in enumerate(band):
            put(('design', 'bands_hz', i, j), edge)
    put(('design', 'window_mean_removed'), ag['window_mean_removed_all_arms'])
    put(('design', 'input_view', 'resample_hz', 0), int(rs.group(1)))
    put(('design', 'input_view', 'resample_hz', 1), int(rs.group(2)))
    put(('design', 'input_view', 'clip_sd'), int(clip.group(1)))
    put(('design', 'input_view', 'log_floor'), float(floor.group(1)))
    put(('design', 'head', 'alpha'), int(alpha.group(1)))
    folds = {pid: pr['data'][pid]['folds'] for pid in ORDER}
    seeds = {pid: pr['data'][pid]['marginal_bootstrap_seed'] for pid in ORDER}
    check(len({folds[p] for p in ORDER if p not in SSVEP}) == 1 and len({folds[p] for p in SSVEP}) == 1
          and len({seeds[p] for p in ORDER if p not in SSVEP}) == 1 and len({seeds[p] for p in SSVEP}) == 1,
          'folds or seeds differ within a protocol family')
    put(('design', 'folds', 'five-fold protocols'), folds['mi-rest'])
    put(('design', 'folds', 'beta'), folds['beta-8ch'])
    put(('design', 'bootstrap', 'draws'), pr['uncertainty']['draws'])
    put(('design', 'bootstrap', 'marginal_seed', 'five-fold protocols'), seeds['mi-rest'])
    put(('design', 'bootstrap', 'marginal_seed', 'beta'), seeds['beta-8ch'])
    put(('design', 'bootstrap', 'contrast_seed'), pr['folds_and_seeds']['bootstrap_seeds']['paired_contrasts'])
    put(('design', 'practical_margin_pp'), pr['uncertainty']['practical_margin_pp'])
    put(('rights', 'third_party_weights_run'), False)

    for i, pid in enumerate(ORDER):
        a, d = ag['protocols'][pid], pr['data'][pid]
        A, sr = a['cells']['A'], a['cells']['spectral_ridge']
        track = next(t for t in docs['mvp']['tracks'] if t['id'] == pid)
        srow = next(r for r in track['rows'] if r['id'] == 'spectral-ridge')
        h = cells[pid]
        # second record: the handoff's full-precision percent values
        check(h['people'] == a['people'] and near(h['ba'], A['balanced_accuracy'] * 100)
              and near(h['lo'], A['interval_95'][0] * 100) and near(h['hi'], A['interval_95'][1] * 100)
              and near(h['f1'], A['macro_f1'] * 100) and near(h['sr'], srow['y']) and near(h['chance'], a['chance_level'] * 100),
              f'{pid}: the aggregate and the results handoff disagree')
        base = ('protocols', i)
        put(base + ('people',), a['people'], 'count')
        put(base + ('windows',), a['windows'], 'count')
        put(base + ('channels',), srow['channels'], 'count')
        check(d['channels'] == srow['channels'] and d['people'] == srow['subjects'] == a['people'], f'{pid}: cohort')
        put(base + ('classes',), a['classes'])
        put(base + ('folds',), d['folds'])
        put(base + ('chance_level',), a['chance_level'])
        c = base + ('comparator',)
        put(c + ('balanced_accuracy',), A['balanced_accuracy'])
        put(c + ('interval_95', 0), A['interval_95'][0])
        put(c + ('interval_95', 1), A['interval_95'][1])
        put(c + ('macro_f1',), A['macro_f1'], 'num3')
        put(c + ('percent', 'balanced_accuracy'), stored_for(pct12(A['balanced_accuracy']), 'pct2raw'), 'pct2raw')
        put(c + ('percent', 'interval_95', 0), stored_for(pct12(A['interval_95'][0]), 'pct2raw'), 'pct2raw')
        put(c + ('percent', 'interval_95', 1), stored_for(pct12(A['interval_95'][1]), 'pct2raw'), 'pct2raw')
        put(c + ('percent', 'chance_level'), stored_for(pct12(a['chance_level']), 'pct1raw'), 'pct1raw')
        chance = Fraction(track['chanceLevel']) / 100
        flag = ('at-or-below' if Fraction(A['balanced_accuracy']) <= chance
                else 'interval-reaches' if Fraction(A['interval_95'][0]) <= chance else None)
        put(c + ('chance_flag',), flag)
        s = base + ('spectral_ridge',)
        check(sr['balanced_accuracy_published'] == sr['balanced_accuracy_recomputed'] and near(sr['balanced_accuracy_published'] * 100, srow['y'], 1e-12),
              f'{pid}: the Spectral ridge row is not the published one')
        put(s + ('balanced_accuracy_percent',), stored_for(srow['y'], 'pct2raw'), 'pct2raw')
        put(s + ('recomputed_equal',), True)
        # the selection
        rows = frozen_rows(docs, pid)
        top = max(r[1] for r in rows)
        sel = [r for r in rows if r[1] == top]
        check(len(sel) == 1, f'{pid}: a tie at the top of the frozen rows')
        sel = sel[0]
        det = audit_rows[pid]
        check(det['candidates_considered'] == len(rows) and det['selected'] == sel[0] == a['best_encoder_model']
              and det['max_non_d4_frozen_rows'] == [sel[0]], f'{pid}: the numeric audit selected or counted otherwise')
        check(len(rows) in (13, 14), f'{pid}: {len(rows)} candidates')
        check(sel[3] == h['comp_name'] and near(h['comp'], float(sel[1] * 100)), f'{pid}: the handoff names another row')
        k = base + ('comparison_row',)
        if sel[0].startswith('v9:'):
            put(k + ('balanced_accuracy',), sel[2])
            put(k + ('balanced_accuracy_percent',), stored_for(pct12(sel[2]), 'pct2raw'), 'pct2raw')
        else:
            put(k + ('balanced_accuracy',), a['cells']['best_encoder']['balanced_accuracy_published'])
            put(k + ('balanced_accuracy_percent',), stored_for(sel[2], 'pct2raw'), 'pct2raw')
        check(a['cells']['best_encoder']['balanced_accuracy_published'] == (sel[2] if sel[0].startswith('v9:') else sel[2] / 100),
              f'{pid}: the aggregate is not the served comparison value')
        if pid in SAME_LEAF:
            leaf = next(r for r in docs['foundationModels']['results']['foundation-models-v9']['frozen_probe']
                        if r['model'] == SAME_LEAF[pid] and r['protocol'] == pid)['balanced_accuracy']
            check(served['protocols'][i]['comparison_row']['balanced_accuracy'] == leaf, f'{pid}: G4 — not the served leaf')
        if pid not in SSVEP:
            put(k + ('candidates',), len(rows), 'count')
        put(base + ('negative_control',), pid in NEGATIVE_CONTROL)
        for j, cid in enumerate(('P1', 'S1')):
            con = next(x for x in a['contrasts'] if x['id'] == cid)
            hd, hlo, hhi, hread = hand[pid][cid]
            check(near(hd, con['difference'] * 100) and near(hlo, con['interval_95'][0] * 100)
                  and near(hhi, con['interval_95'][1] * 100) and hread == con['reading'],
                  f'{pid} {cid}: the aggregate and the results handoff disagree')
            t = base + ('contrasts', j)
            put(t + ('difference',), con['difference'])
            put(t + ('interval_95', 0), con['interval_95'][0])
            put(t + ('interval_95', 1), con['interval_95'][1])
            put(t + ('difference_pp',), stored_for(pct12(con['difference']), 'ppr2'), 'ppr2')
            put(t + ('interval_pp', 0), stored_for(pct12(con['interval_95'][0]), 'sgr2'), 'sgr2')
            put(t + ('interval_pp', 1), stored_for(pct12(con['interval_95'][1]), 'sgr2'), 'sgr2')
            put(t + ('at_least_practical_margin',), abs(Fraction(con['difference'])) >= Fraction(2, 100))
    d1 = next(x for x in ag['protocols']['beta-4ch']['contrasts'] if x['id'] == 'D1')
    check(near(d1h[0], d1['difference'] * 100) and near(d1h[1], d1['interval_95'][0] * 100)
          and near(d1h[2], d1['interval_95'][1] * 100), 'D1: the aggregate and the results handoff disagree')
    put(('methods_lines', 'd1', 'difference_pp'), stored_for(pct12(d1['difference']), 'ppr2'), 'ppr2')
    put(('methods_lines', 'd1', 'interval_pp', 0), stored_for(pct12(d1['interval_95'][0]), 'sgr2'), 'sgr2')
    put(('methods_lines', 'd1', 'interval_pp', 1), stored_for(pct12(d1['interval_95'][1]), 'sgr2'), 'sgr2')
    # rounding.ties: every printed half, plus the plan's one-decimal halves of this payload
    ties = set()
    for trail, fmt in P.items():
        v = E[trail]
        if is_num(v) and not isinstance(v, int) and is_half(exact_of(v), fmt):
            ties.add((v, fmt, site_string(v, fmt)))
    # The plan's halves sit at these leaves (beta-8ch P1 upper; mi-rest S1 upper; beta-8ch comparator lower).
    check(E[('protocols', 1, 'contrasts', 0, 'interval_pp', 1)] == -40.625
          and E[('protocols', 0, 'contrasts', 1, 'interval_pp', 1)] == -9.75
          and E[('protocols', 1, 'comparator', 'percent', 'interval_95', 0)] == 4.75, 'the plan’s halves moved')
    ties |= PLAN_TIES
    return E, P, ties


def withheld(docs):
    """Values the payload must not hold: arms B and C, S2 and D1 other than beta-4ch D1, validity-gate fractions and
    bridge figures, raw and in percent."""
    ag = docs['aggregate']
    vals = set()
    for pid, p in ag['protocols'].items():
        for arm in ('B', 'C'):
            x = p['cells'][arm]
            vals |= {x['balanced_accuracy'], x['macro_f1'], *x['interval_95']}
        for x in p['contrasts']:
            if x['id'] == 'S2' or (x['id'] == 'D1' and pid != 'beta-4ch'):
                vals |= {x['difference'], *x['interval_95']}
    vals |= {round(v * 100, 12) for v in vals}
    for _, v in flatten({'g': [p['validity_gate'] for p in ag['protocols'].values()], 'b': ag['bridges'],
                         'r': ag['bridge_readings']}):
        if is_num(v):
            vals.add(v)
    return {v for v in vals if v not in (0, 0.5, 1, 2)}


# ------------------------------------------------------------------------------------- strings
def strings_of(value, trail='$'):
    if isinstance(value, dict):
        for k, v in value.items():
            yield from strings_of(v, f'{trail}.{k}')
    elif isinstance(value, list):
        for i, v in enumerate(value):
            yield from strings_of(v, f'{trail}[{i}]')
    elif isinstance(value, str):
        yield trail, value


def keys_of(value, trail='$'):
    if isinstance(value, dict):
        for k, v in value.items():
            yield f'{trail}.{k}', k, v
            yield from keys_of(v, f'{trail}.{k}')
    elif isinstance(value, list):
        for i, v in enumerate(value):
            yield from keys_of(v, f'{trail}[{i}]')


def refusals(s, private):
    """Beside §2.2 by key and text, with this file's patterns."""
    for trail, k, v in keys_of(s):
        check(k not in KEYS_NEVER and not (k == 'bridges' and trail != '$.audits.bridges'), f'refused key {trail}')
        check(not KEY_WORDS.search(k.lower()), f'refused key {trail}')
        check(not FOLD_WORD.search(k) or k in ('folds', 'five-fold protocols'), f'refused key {trail}')
        check(not TEXT_NEVER.search(k) and not nsp_guard.refused(k, 'nsp') and not blocks_cca.REFUSED_TEXT.search(k),
              f'refused word in key {trail}')
    for trail, text in strings_of(s):
        check(not TEXT_NEVER.search(text), f'{trail}: refused word')
        check(not nsp_guard.refused(text, 'nsp'), f'{trail}: refused identity token')
        check(not ROOTS.search(text) and not blocks_cca.REFUSED_TEXT.search(text) and not FIGURE_55.search(text),
              f'{trail}: private root, host word or the commenter’s figure')
        check(not HAN.search(text), f'{trail}: Han characters')
        for n in private:
            check(n.lower() not in text.lower(), f'{trail}: a private name')
        if trail in ('$.schema_version', '$.release_id'):
            continue
        check(not VERSION.search(text) and not UPDATED.search(text), f'{trail}: a version label or update marker')
        m = re.fullmatch(r'\$\.protocols\[(\d)\]\.comparison_row\.selection', trail)
        exempt = m and text == 'highest-of-specified' and ORDER[int(m.group(1))] not in SSVEP
        check(exempt or not ORDERING.search(text), f'{trail}: an ordering or chance word')
        for sentence in re.split(r'(?<=[.;:])\s+', text):
            check(not CLAIMS.search(sentence) or NEGATED.search(sentence), f'{trail}: an unsupported claim')
        for m in re.finditer(r'band power', text, re.IGNORECASE):
            low = text.lower()
            check(low.startswith('band powers', m.start()) or 'log band-power ridge' in low[:m.start()],
                  f'{trail}: "band power" without the label')


def private_names(docs):
    rf, comp = docs['aggregate']['run_facts'], docs['protocol']['compute']
    out = set(re.findall(r'^(\S+) \(host ([^)]+)\)', rf['machine'])[0])
    out |= set(re.findall(r'/home/([^/\s"]+)/', json.dumps(comp)))
    out |= set(re.findall(r'/mnt/([^/\s"]+)/', json.dumps(comp)))
    return {n for n in out if len(n) >= 3}


def string_checks(s, docs, manifest, private):
    pr, ir = docs['protocol'], docs['interpretation']
    check(s['schema_version'] == 'bci-report-logpower-ridge-update-v1' and s['release_id'] == manifest['release_id']
          == 'logpower-ridge-update-20261106' and s['generated_at'] == '2026-11-06' and s['status'] == 'reviewed aggregate',
          'the identity fields')
    check(s['label'] == D41_LABEL == pr['label_and_definition']['label'], 'the label is not the D41 string')
    check(f'"{D41_LABEL}"' in manifest['approval']['ownerDecisions']['quoted']['D41'], 'D41 does not quote the label')
    check(s['title'].startswith('Log band-power ridge (5 bands, visible channels)'), 'the title')
    check(s['definition'] == re.sub(r'(?<=\d)-(?=\d)', '–', pr['label_and_definition']['definition_line']),
          'the definition is not the protocol’s line')
    pl = s['placement']
    check(pl['pages'] == [f'/protocols/{p}/' for p in ORDER] and pl['anchor'] == 'logpower-ridge'
          and pl['methods_entry'] == '/methods/#log-band-power-ridge' and pl['before_section'] == 'foundation-v9'
          and pl['pointer_from'] == ['/topics/does-pretraining-help/']
          and [x['protocol'] for x in pl['protocols_outside_scope']] == ['idle'], 'the placement')
    check(ORDER == pr['cohort_and_inclusions']['protocols_in_scope'], 'the protocol order')
    for i, pid in enumerate(ORDER):
        p = s['protocols'][i]
        check(p['id'] == pid and p['caveats'] == NOTES_ON[pid], f'{pid}: id or notes')
        check(p['comparator']['validity_gate'] == 'pass' and docs['aggregate']['protocols'][pid]['validity_gate']['A_B']['pass'],
              f'{pid}: validity gate')
        check(p['spectral_ridge']['row'] == 'spectral-ridge' and p['spectral_ridge']['file'] == f'{pid}-results.csv',
              f'{pid}: the reference row')
        row = p['comparison_row']
        rows = frozen_rows(docs, pid)
        sel = max(rows, key=lambda r: r[1])
        check(row['model_id'] == sel[0].split(':')[-1] and row['name'] == sel[3] and row['file'] == sel[4],
              f'{pid}: the comparison row')
        check(row['selection'] == ('chosen-on-same-folds' if pid in SSVEP else 'highest-of-specified'),
              f'{pid}: the selection wording')
        check(('candidates' in row) is (pid not in SSVEP), f'{pid}: candidates on BETA or missing elsewhere')
        for j, cid in enumerate(('P1', 'S1')):
            c = p['contrasts'][j]
            lo, hi = c['interval_95']
            want = 'above' if lo > 0 else 'below' if hi < 0 else 'not separated'
            check(c['id'] == cid and c['reading'] == want and c['role'] == ('primary' if cid == 'P1' else 'secondary')
                  and c['against'] == ('spectral_ridge' if cid == 'P1' else 'comparison_row'), f'{pid} {cid}: words')
        check(len(p['contrasts']) == 2, f'{pid}: only P1 and S1 are public')
    cav = {c['id']: c for c in s['caveats']}
    check(list(cav) == ['beta-control', 'erp-low-band', 'other-chains', 'recording-order', *METHOD_NOTES], 'caveat ids')
    for cid in METHOD_NOTES:
        check(cav[cid]['where'] == ['/methods/#log-band-power-ridge'], f'{cid}: placement')
    for cid in ('beta-control', 'erp-low-band', 'other-chains', 'recording-order'):
        check(cav[cid]['where'] == [f'/protocols/{p}/#logpower-ridge' for p in ORDER if cid in NOTES_ON[p]],
              f'{cid}: placement')
    # the approved methods lines
    approved = {x['contrast']: x for x in ir['internal_lines_decision']['approved']}
    check(s['methods_lines']['s2']['text'] == approved['S2']['line_en'], 'the S2 line is not the approved one')
    d1 = s['methods_lines']['d1']
    words = approved['D1']['line_en'].replace('five bands', '5 bands')
    check(words.startswith(d1['text_before'].split('; on the')[0]) and d1['text_after'] == ', a small difference.'
          and d1['protocol'] == 'beta-4ch' and 'on the 4-channel BETA protocol' in d1['text_before'], 'the D1 line')
    figs = re.search(r'(\d\.\d\d) points higher \[(\d\.\d\d), (\d\.\d\d)\]', approved['D1']['line_en']).groups()
    got = [site_string(d1['difference_pp'], 'ppr2'), site_string(d1['interval_pp'][0], 'sgr2'),
           site_string(d1['interval_pp'][1], 'sgr2')]
    check(got == [f'+{figs[0]} pp', f'+{figs[1]}', f'+{figs[2]}'], 'the D1 figures are not the approved ones')
    # differences, rights, audits, release record, not published, provenance
    check([r['aspect'] for r in s['differences_from_spectral_ridge']['core_protocols']] == ASPECTS, 'the difference rows')
    check([(r['dataset'], r['licence']) for r in s['rights']['data']] == LICENCES, 'the data licences')
    for name, phrase in (('mi-rest', 'CC0-1.0'), ('arithmetic-rest', 'Open Data Commons Attribution License 1.0'),
                         ('semantic-target', 'stricter applies: CC BY 4.0'), ('beta-8ch', 'CC BY 4.0')):
        check(phrase in pr['data'][name]['licence'], f'{name}: the record states other terms')
    au = docs['audit']
    check(au['pass'] is True and au['checks_failed'] == [] and len(au['checks']) == au['checks_total']
          and s['audits']['numeric'] == f'{au["checks_total"]} of {au["checks_total"]} checks pass, independent code',
          'the numeric audit line')
    check(ir['pass'] is True and s['audits']['interpretation_review'] == 'pass with export conditions', 'the check line')
    check(all(b['B3']['spectral_ridge']['abs_difference_pp'] == 0.0 == b['B3']['best_encoder']['abs_difference_pp']
              for b in docs['aggregate']['bridges'].values()) and len(docs['aggregate']['bridges']) == 7,
          'the bridges line')
    rr, mr = s['release_record'], manifest['releaseRecord']
    check(rr == {'date': mr['date'], 'decided': mr['decided'], 'placement_decided': mr['placement_decided'],
                 'decision': mr['decision'], 'rights': mr['rights'], 'research_release': mr['researchRelease']},
          'the release record is not the manifest’s')
    check(s['not_published'] == NOT_PUBLISHED == manifest['notPublished'], 'the not-published list')
    pv, recs = s['provenance'], manifest['inputs']['records']
    for key, rec in (('protocol_sha256', 'protocol'), ('inputs_sha256', 'inputs'), ('freeze_sha256', 'freeze'),
                     ('aggregate_sha256', 'aggregate'), ('seal_sha256', 'seal'), ('audit_sha256', 'audit'),
                     ('pre_execution_review_sha256', 'preExecution'), ('interpretation_review_sha256', 'interpretation'),
                     ('results_handoff_sha256', 'resultsHandoff'), ('run_handoff_sha256', 'runHandoff')):
        check(pv[key] == recs[rec]['sha256'], f'provenance {key}')
    check(pv['pre_execution_review_round1_sha256'] == manifest['inputs']['embedded']['preExecutionRound1']['sha256']
          == docs['preExecution']['previous_review']['sha256'], 'provenance round 1')
    check(pv['comparison_payload_sha256'] == {Path(r['file']).name: r['sha256']
                                              for r in manifest['inputs']['comparison_payloads'].values()},
          'provenance comparison payloads')
    check({'mvp.json', 'experiments.json', 'foundation-models-update.json', 'eegpt-core-update.json'}
          <= set(pv['released_files_unchanged']), 'the released files list')
    # the rounding block
    ro = s['rounding']
    check(ro['rule'] == 'exact value rounded half away from zero at the printed precision'
          and ro['helper_sha256'] == digest(HELPER.read_bytes()), 'the rounding rule or its helper hash')
    refusals(s, private)


# ------------------------------------------------------------------------------------- the audit
def owner_quotes(manifest):
    od = manifest['approval']['ownerDecisions']
    neutral = json.loads((PROJECT / NEUTRAL_OWNER).read_bytes())
    check(od['file'] == NEUTRAL_OWNER and list(od['quoted']) == ['D38', 'D41', 'D45', 'D46', 'D48', 'D51'],
          'the manifest quotes another file or other keys')
    for k, text in od['quoted'].items():
        check(neutral['decisions'][k] == text, f'{k} is no longer the quoted text')
    check(od['local']['informational'] is True and od['local']['kept_local'] is True, 'the local file is not informational')


def audit():
    manifest_bytes = MANIFEST.read_bytes()
    manifest = json.loads(manifest_bytes)
    raw = [p.read_bytes() for p in SERVED]
    check(raw[0] == raw[1], 'the two served copies differ')
    s = json.loads(raw[0])
    check(s['provenance']['manifest_sha256'] == digest(manifest_bytes), 'the served file names another manifest')
    owner_quotes(manifest)
    docs = sources(manifest)
    E, P, ties = expected_table(docs, s)
    leaves = dict(flatten(s))
    got = {t: v for t, v in leaves.items() if (not isinstance(v, str) or t in E) and t[:2] != ('rounding', 'ties')}
    got_ties = s['rounding']['ties']
    # The rounding ties are compared as a set of (value, format, printed string).
    served_ties = {(t['value'], t['fmt'], t['prints']) for t in got_ties}
    check(len(served_ties) == len(got_ties) and served_ties == ties, f'rounding.ties is not the set of halves: {served_ties ^ ties}')
    for t in got_ties:
        check(rule_string(exact_of(t['value']), t['fmt']) == t['prints'] == site_string(t['value'], t['fmt']),
              f'tie {t}: the rule and the site disagree')
        check(set(t) == {'value', 'fmt', 'prints'} or ('unsnapped' in t and set(t) == {'value', 'fmt', 'prints', 'unsnapped'}),
              f'tie {t}: fields')
    unaudited = sorted(set(got) - set(E), key=str)
    check(not unaudited, f'no audit rule for {"/".join(map(str, unaudited[0]))}' if unaudited else '')
    missing = sorted(set(E) - set(got), key=str)
    check(not missing, f'missing {"/".join(map(str, missing[0]))}' if missing else '')
    for t, want in E.items():
        have = got[t]
        check(type(have) is type(want) and have == want, f'{"/".join(map(str, t))}: {have!r}, expected {want!r}')
    printed = 0
    for t, fmt in P.items():
        v = got[t]
        ex = Fraction(v) if isinstance(v, int) else exact_of(v)
        check(rule_string(ex, fmt) == site_string(v, fmt), f'{"/".join(map(str, t))}: prints '
              f'{site_string(v, fmt)!r}, the rule gives {rule_string(ex, fmt)!r}')
        printed += 1
    held = withheld(docs)
    approved = {v for t, v in E.items() if is_num(v)}
    leaked = sorted(v for v in held - approved if v in {v for v in got.values() if is_num(v)})
    check(not leaked, f'a withheld value is in the served file: {leaked[:3]}')
    private = private_names(docs)
    check(len(private) >= 3, 'the private names were not read')
    string_checks(s, docs, manifest, private)
    return {
        'status': 'pass',
        'release_id': s['release_id'],
        'export_sha256': digest(raw[0]),
        'manifest_sha256': digest(manifest_bytes),
        'auditor': 'pipeline/publication/audit_logpower_ridge_export.py',
        'independence': ('A separate program from the export, importing nothing from it or from the rounding helper. '
                         'It reads the served bytes, the release manifest, the read-only copies of the records the '
                         'manifest pins and the three comparison payloads. The cells and contrasts are checked against '
                         'the results handoff’s full-precision tables as well as the aggregate; the selection and its '
                         'count are recomputed from the three payloads and checked against the numeric audit’s own '
                         'count; every printed figure is formatted here by the half-away rule and by the site’s '
                         'toFixed, and the two must agree.'),
        'figures_compared': len(E),
        'printed_strings_checked': printed,
        'ties': [{'value': v, 'fmt': f, 'prints': p} for v, f, p in sorted(ties)],
        'withheld_values_checked_absent': len(held - approved),
        'checks': [
            'the two served copies are byte-identical, and the served file names the manifest it was built from',
            'the six quoted owner decisions are the current values of the neutral copy at their keys',
            'every record is read from its read-only copy, whose hash equals the pin and the original',
            'every number, flag and null in the served file has an expected value derived here, type included, and '
            'every expected value is in the file',
            'the comparator cells and the P1 and S1 contrasts equal the aggregate and the results handoff’s '
            'full-precision tables',
            'the comparison row of each protocol is the maximum over the rows the selection rule names, and the count '
            'equals the numeric audit’s; BETA carries no count and no ordering word',
            'SingLEM (mi-rest), REVE Large (arithmetic-rest) and ST-EEGFormer Large (sleep-scalp) are stored equal to '
            'their served leaves of foundation-models-update.json',
            'readings follow the intervals and chance flags the core rule',
            'every printed figure prints its exact value rounded half away from zero, and rounding.ties holds every '
            'half of this payload with its printed string',
            'the label, definition, approved methods lines, caveat placement, licences and not-published list are '
            'the approved strings',
            'no arm B or C value, internal contrast value, validity-gate fraction or bridge figure is in the file',
            'no refused key, word, identity token, private root, private name, version label, update marker, '
            'ordering word or unsupported claim is in the file',
        ],
    }


def write_audit():
    result = audit()
    AUDIT.write_text(json.dumps(result, indent=2, ensure_ascii=False) + '\n')
    return result


if __name__ == '__main__':
    print(json.dumps(write_audit(), indent=2, ensure_ascii=False))
