"""Independent audit of the served foundation-checkpoints-update.json (release foundation-checkpoints-update-20261106).

A separate program from the export: it imports nothing from export_foundation_checkpoints_update.py or
site_rounding.py. It reads the two served copies, the release manifest and the records the manifest pins, each from its
read-only copy in the review folder's git-ignored inputs, with its own readers of the two aggregates written from their
schemas (e4-new-checkpoints/aggregate/v2 and e4g-quark-giant/aggregate/v1), and derives every figure again:

- every cell value equals the record; every percent block is 100 × the record's exact value; the two primary averages
  and the Quark-G step are recomputed from the per-protocol rows with the 1/6 and 1/12 weights; every excludes-zero and
  chance flag follows from its interval; the Quark-G rows equal the recorded rows exactly; the device note is the
  recorded beta-4ch step and the Quark-G beta-4ch cell minus the CPU Quark-H cell;
- every printed figure: the string the site's formatFig prints for the stored double (its own emulation of toFixed and
  toLocaleString on the exact binary value) equals the record's exact value rounded half away from zero, in its own
  Fraction arithmetic; the leaves on an exact half are the payload's rounding.ties;
- the ten flagged cells, the early-checkpoint label on every REVE Small record, the idle cohort size as the protocol's,
  no key outside the shapes below, no withheld value (re-run Quark-H values, bridge, re-run and attention-kernel values,
  run facts, Quark-G minus Quark-B or Quark-L, sums of steps, the unweighted mean), no re-run Quark-H cell and the
  re-run beta-4ch value nowhere;
- the templates: the width clause wherever a step figure or a list of the step's rows stands, the typed numbers equal to
  the records, the reading sentence free of any step figure;
- the gates (both numeric audits, both interpretation records, the follow-up's schema and attention-kernel check), the
  owner decisions as the neutral copy states them, the REVE Small receipt, and the released files' bytes.

    python3 pipeline/publication/audit_foundation_checkpoints_export.py
"""
from __future__ import annotations

import hashlib
import json
import math
import re
import stat
import sys
from decimal import ROUND_HALF_EVEN, ROUND_HALF_UP, Decimal, localcontext
from fractions import Fraction
from pathlib import Path

from ssvep_followups import blocks_cca

PROJECT = Path(__file__).resolve().parents[2]
REVIEW = PROJECT / 'research/publication_review_20261106'
MANIFEST = REVIEW / 'foundation-checkpoints-release-manifest.json'
EXPORT_AUDIT = REVIEW / 'foundation-checkpoints-export-audit.json'
SERVED = (PROJECT / 'site/src/data/foundation-checkpoints-update.json',
          PROJECT / 'site/public/data/foundation-checkpoints-update.json')
HELPER = PROJECT / 'pipeline/publication/site_rounding.py'
RELEASE = 'foundation-checkpoints-update-20261106'
SCHEMA = 'bci-report-foundation-checkpoints-update-v1'
AUDITOR = 'pipeline/publication/audit_foundation_checkpoints_export.py'

ORDER = ['mi-rest', 'idle', 'beta-8ch', 'beta-4ch', 'arithmetic-rest', 'p300-target', 'semantic-target', 'sleep-scalp']
SCORED = [p for p in ORDER if p != 'idle']
E4_MODEL_ORDER = ['quark-base', 'quark-large', 'quark-huge', 'atom-large', 'molecule-large', 'reve-small']
FLAG_TEXT = "its pretraining corpus includes this protocol's dataset"
REVE_LABEL = 'early checkpoint (epoch 15 of 200)'
WIDTH = '800 to 1600'
RERUN_B4 = 0.26232142857142865          # the re-run Quark-H beta-4ch value (X9): nowhere in the file
MINUS = '−'
TEMPLATE_IDS = ['T-LADDER-H3', 'T-READ', 'T-C4AVG', 'T-W', 'T-REL', 'T-AVG', 'T-C4CAP', 'T-C4PP', 'T-DEV', 'T-DEV-SHORT',
                'T-METH', 'T-R4']
C4_LEAVES = ('quark_giant.per_protocol', 'quark_giant.step', 'quark_giant.device_note')

PRIVATE = re.compile(r'/(?:Users|home|Volumes|mnt|root|private|tmp|srv|media|var|opt)\b|(?:^|[\s(])~/|trx|gal4'
                     r'|bci_arena|\btwu\b|hy-trx50|workstation|\.local\b|192\.168\.|100\.\d+\.\d+\.\d+', re.IGNORECASE)
VENUE = re.compile(r'\biclr\b|openreview|neurips|\bsubmission|\banonymous\b|under review|\breviewers?\b', re.IGNORECASE)
REVIEW_WORD = re.compile(r'\breview(?:s|ed|er|ers)?\b', re.IGNORECASE)
REFUSED = re.compile(
    r'\bkill(?:s|ed|ing)?\b|\bpid\b|foreign process|gpu_busy|mps daemon|\bguards?\b|\blater\b|\bpending\b|\bwill\b'
    r'|in this release|\btrends?\b|\bscaling\b|\bbest\b|\btop\b|\bworst\b|\bweakest\b|\bstrongest\b|\bwinners?\b'
    r'|\bbeats?\b|\bleads\b|\branks?\b|\branked\b|\branking\b|\boutperform|\bsuperior\b|\bsignifican|eeg-fm-masking'
    r'|\bnot run\b|(?<![\w-])(?:new|added|updated?)(?![\w-])|\bsoon\b|\bv9\b|55\s*%', re.IGNORECASE)
VERSION = re.compile(r'(?<![./\w-])v\d+\b')


class AuditFailure(ValueError):
    pass


def need(cond, message):
    if not cond:
        raise AuditFailure(message)


def digest(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def is_num(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)


def leaves(value, path=''):
    if isinstance(value, dict):
        for k, v in value.items():
            yield from leaves(v, f'{path}.{k}' if path else k)
    elif isinstance(value, list):
        for i, v in enumerate(value):
            yield from leaves(v, f'{path}.{i}')
    else:
        yield path, value


def at(doc, path):
    for part in path.split('.'):
        doc = doc[int(part)] if isinstance(doc, list) else doc[part]
    return doc


# ------------------------------------------------------------------------------------- its own number printing
def exact(x) -> Fraction:
    """A record's double snapped to 12 decimals (its exact value); an int as it is."""
    if isinstance(x, int):
        return Fraction(x)
    with localcontext() as c:
        c.prec = 90
        return Fraction(Decimal(x).quantize(Decimal('1e-12'), rounding=ROUND_HALF_EVEN))


def away(q: Fraction, places: int) -> str:
    """|q| rounded half away from zero at `places`, as digits."""
    m = abs(q) * 10 ** places
    n = m.numerator // m.denominator
    if m - n >= Fraction(1, 2):
        n += 1
    s = str(n).rjust(places + 1, '0')
    return f'{s[:-places]}.{s[-places:]}' if places else s


def to_fixed(x: float, places: int) -> str:
    """Number.prototype.toFixed on the double's exact binary value (half up on the magnitude)."""
    with localcontext() as c:
        c.prec = 90
        d = Decimal(abs(x)).quantize(Decimal(1).scaleb(-places), rounding=ROUND_HALF_UP)
    return ('-' if x < 0 else '') + format(d, 'f')


def grouped(int_digits: str) -> str:
    return f'{int(int_digits):,}'


def locale(x) -> str:
    """toLocaleString('en-US') of a count or a short fraction: the shortest decimal, up to three fraction digits."""
    mag = Fraction(Decimal(repr(abs(x)))) if isinstance(x, float) else Fraction(abs(x))
    digits = away(mag, 3)
    whole, frac = digits.split('.')
    frac = frac.rstrip('0')
    return ('-' if x < 0 else '') + grouped(whole) + ('.' + frac if frac else '')


def rule_locale(q: Fraction) -> str:
    digits = away(q, 3)
    whole, frac = digits.split('.')
    frac = frac.rstrip('0')
    return grouped(whole) + ('.' + frac if frac else '')


def signed(neg_or_zero, digits, style):
    neg, zero = neg_or_zero
    if style == 'blank0':
        return ('' if zero else (MINUS if neg else '+')) + digits
    if style == 'minus':
        return (MINUS if neg else '') + digits
    return ('-' if neg else '') + digits


# fmt: (scale, places, sign style, suffix, kind)
FORMATS = {'pct1raw': (1, 1, 'js', '%', 'fixed'), 'num3': (1, 3, 'minus', '', 'fixed'), 'auc3': (1, 3, 'js', '', 'fixed'),
           'pp2': (100, 2, 'blank0', ' pp', 'fixed'), 'sgn2': (100, 2, 'blank0', '', 'fixed'),
           'm2': (Fraction(1, 10 ** 6), 2, 'js', 'M', 'fixed'), 'count': (1, 3, 'js', '', 'locale')}


def site_string(stored, fmt):
    scale, places, style, suffix, kind = FORMATS[fmt]
    if kind == 'locale':
        return locale(stored) + suffix
    x = float(stored)
    y = x * 100.0 if scale == 100 else (x / 1e6 if scale != 1 else x)
    if style == 'blank0':
        return signed((x < 0, x == 0), to_fixed(abs(y), places), style) + suffix
    s = to_fixed(y, places)
    if style == 'minus' and s.startswith('-'):
        s = MINUS + s[1:]
    return s + suffix


def rule_string(q: Fraction, fmt):
    scale, places, style, suffix, kind = FORMATS[fmt]
    v = q * scale
    if kind == 'locale':
        return ('-' if v < 0 else '') + rule_locale(abs(v)) + suffix
    return signed((v < 0, v == 0), away(v, places), style) + suffix


def on_half(q: Fraction, fmt) -> bool:
    scale, places, *_ = FORMATS[fmt]
    m = abs(q * scale) * 10 ** places * 2
    return m.denominator == 1 and m.numerator % 2 == 1


# ------------------------------------------------------------------------------------- its own readers
def load(manifest):
    """Each pinned record from its read-only copy; the copy, the original and the pin agree."""
    recs, shas = {}, {}
    for study in ('e4', 'e4g'):
        recs[study], shas[study] = {}, {}
        for key, pin in manifest['records'][study].items():
            copy_path, original = PROJECT / pin['copy'], PROJECT / pin['path']
            raw = copy_path.read_bytes()
            need(digest(raw) == pin['sha256'], f'{study}/{key}: the copy is not the pinned record')
            need(digest(original.read_bytes()) == pin['sha256'], f'{study}/{key}: the record changed since it was pinned')
            need(not copy_path.stat().st_mode & (stat.S_IWUSR | stat.S_IWGRP | stat.S_IWOTH), f'{study}/{key}: writable copy')
            recs[study][key] = raw.decode() if pin['copy'].endswith('.md') else json.loads(raw)
            shas[study][key] = pin['sha256']
    return recs, shas


def e4_view(agg):
    need(str(agg.get('schema', '')).startswith('e4-new-checkpoints/aggregate/v2'), 'E4: aggregate schema')
    cells = {(c['model'], c['protocol']): c for c in agg['cells'] if c['role'] != 'bridge'}
    need(len(cells) == 48, 'E4: 48 cells')
    rows = {(c['id'], c['protocol']): c for c in agg['contrasts']}
    need(len(rows) == 21, 'E4: 21 rows')
    avg = {s['id']: s for s in agg['primary_summaries']}
    return cells, rows, avg


def e4g_view(agg):
    need(agg.get('schema') == 'e4g-quark-giant/aggregate/v1', 'e4g: aggregate schema')
    g = {c['protocol']: c for c in agg['cells'] if c['model'] == 'quark-giant'}
    h = {c['protocol']: c for c in agg['cells'] if c['model'] == 'quark-huge'}
    need(len(g) == 8 and all(c['device'] == 'cuda' for c in g.values()), 'e4g: eight Quark-G cells on CUDA')
    rows = {c['protocol']: c for c in agg['contrasts'] if c['id'] == 'C4'}
    need(len(rows) == 7 and len(agg['contrasts']) == 7, 'e4g: seven C4 rows')
    avg = [s for s in agg['primary_summaries'] if s['id'] == 'C4-avg']
    need(len(avg) == 1, 'e4g: C4-avg')
    need(agg['not_run'] == [] and agg['contrasts_not_computed'] == [], 'e4g: not run or not computed entries')
    return g, h, rows, avg[0]


# ------------------------------------------------------------------------------------- shapes
SCORED_CELL = {'model', 'protocol', 'status', 'backend', 'people', 'windows', 'feature_width', 'balanced_accuracy',
               'interval_95', 'macro_f1', 'chance_level', 'interval_includes_chance', 'percent', 'exposure'}
IDLE_CELL = {'model', 'protocol', 'status', 'backend', 'people', 'feature_width', 'idle_false_trigger_trials', 'idle_trials',
             'mi_detected_trials', 'mi_trials', 'mean_window_balanced_accuracy', 'mean_window_auroc', 'percent', 'exposure'}
TOP = {'schema_version', 'release_id', 'generated_at', 'status', 'title', 'placement', 'metric_units', 'design', 'protocols',
       'models', 'cells', 'ladder', 'quark_giant', 'exposure', 'methods_note', 'rights', 'release_record',
       'required_limitations', 'audits', 'not_published', 'rounding', 'provenance'}
GIANT_KEYS = {'model', 'cells', 'per_protocol', 'step', 'multiplicity', 'device_note', 'methods_clause', 'templates', 'slots',
              'publication_decision', 'records_sha256'}
LAS_MODEL = {'id', 'name', 'family', 'collection', 'size', 'role', 'encoder_parameters', 'pooled_width', 'backend',
             'checkpoint', 'code', 'input_normalisation', 'pooling', 'weights_licence', 'code_licence', 'paper', 'cite_also'}
REVE_MODEL = (LAS_MODEL - {'code'}) | {'label', 'positions'}


def printed_leaves(p):
    """(path, fmt) of every figure the site prints, from this audit's own table of the file's shape."""
    out = []
    for i, _ in enumerate(p['protocols']):
        out += [(f'protocols.{i}.people', 'count'), (f'protocols.{i}.windows', 'count')]
    for i, _ in enumerate(p['models']):
        out += [(f'models.{i}.encoder_parameters', 'm2'), (f'models.{i}.pooled_width', 'count')]
    for base, cells in (('cells', p['cells']), ('quark_giant.cells', p['quark_giant']['cells'])):
        for i, c in enumerate(cells):
            b = f'{base}.{i}'
            out += [(f'{b}.people', 'count'), (f'{b}.feature_width', 'count')]
            if c['protocol'] == 'idle':
                out += [(f'{b}.{k}', 'count') for k in ('idle_false_trigger_trials', 'idle_trials', 'mi_detected_trials',
                                                        'mi_trials')]
                out += [(f'{b}.mean_window_auroc', 'auc3'), (f'{b}.percent.mean_window_balanced_accuracy', 'pct1raw')]
            else:
                out += [(f'{b}.windows', 'count'), (f'{b}.macro_f1', 'num3'), (f'{b}.percent.balanced_accuracy', 'pct1raw'),
                        (f'{b}.percent.interval_95.0', 'pct1raw'), (f'{b}.percent.interval_95.1', 'pct1raw'),
                        (f'{b}.percent.chance_level', 'pct1raw')]
    for base, rows, people in (('ladder.primary', p['ladder']['primary'], None),
                               ('ladder.per_protocol', p['ladder']['per_protocol'], 'people'),
                               ('quark_giant.per_protocol', p['quark_giant']['per_protocol'], 'cohort_size')):
        for i, _ in enumerate(rows):
            out += [(f'{base}.{i}.difference', 'pp2'), (f'{base}.{i}.interval_95.0', 'sgn2'),
                    (f'{base}.{i}.interval_95.1', 'sgn2')]
            if people:
                out.append((f'{base}.{i}.{people}', 'count'))
    out += [('ladder.multiplicity.intervals', 'count'), ('ladder.multiplicity.expected_excluding_zero_by_chance', 'count'),
            ('quark_giant.model.encoder_parameters', 'm2'), ('quark_giant.model.pooled_width', 'count'),
            ('quark_giant.step.difference', 'pp2'), ('quark_giant.step.interval_95.0', 'sgn2'),
            ('quark_giant.step.interval_95.1', 'sgn2'), ('quark_giant.multiplicity.intervals', 'count'),
            ('quark_giant.multiplicity.expected_excluding_zero_by_chance', 'count'),
            ('quark_giant.multiplicity.excluding_zero', 'count'), ('quark_giant.device_note.beta4ch_step', 'pp2'),
            ('quark_giant.device_note.beta4ch_against_displayed', 'pp2')]
    return out


RAW_LEAF = re.compile(r'(?:quark_giant\.)?cells\.\d+\.(?:balanced_accuracy|interval_95\.[01]|chance_level'
                      r'|mean_window_balanced_accuracy)$|protocols\.\d+\.chance_level$|(?:ladder\.primary\.\d+|quark_giant\.step)'
                      r'\.weights\.[a-z0-9-]+$|rounding\.ties\.\d+\.(?:value|unsnapped)$|audits\.\w+\.(?:passed|of)$')


# ------------------------------------------------------------------------------------- the audit
def audit(served: bytes, public: bytes, manifest_raw: bytes, recs=None, shas=None, receipt_raw=None, owner_raw=None,
          released=None, helper_raw=None):
    """Every check; returns the audit record or raises AuditFailure. Inputs default to the files on disk."""
    checks = []
    need(served == public, 'the two served copies differ')
    checks.append('the two served copies are byte-identical')
    p = json.loads(served)
    manifest = json.loads(manifest_raw)
    if recs is None:
        recs, shas = load(manifest)
    need(p['schema_version'] == SCHEMA and p['release_id'] == RELEASE == manifest['release_id'], 'schema or release')
    need(p['generated_at'] == manifest['freeze_date'] == '2026-11-06', 'date')
    need(p['provenance']['manifest_sha256'] == digest(manifest_raw), 'the file names another manifest')
    checks.append('the served file names the manifest it was built from by SHA-256')

    # Gates, read again.
    for study, n in (('e4', 38), ('e4g', 41)):
        a = recs[study]['audit']
        need(a['pass'] is True and len(a['checks']) == n and all(c['result'] == 'PASS' for c in a['checks']),
             f'{study}: numeric audit not {n} of {n}')
        r = recs[study]['interpretation_review']
        need(r['pass'] is True and r['holds'] == [], f'{study}: interpretation record')
    n1 = recs['e4g']['audit']['n1_attention_kernel_check']
    need(n1['result'].startswith('PASS') and sorted(n1['per_protocol']) == sorted(ORDER)
         and min(v['min_cosine'] for v in n1['per_protocol'].values()) >= 0.999, 'e4g: attention-kernel check')
    need(p['audits']['numeric'] == {'passed': 38, 'of': 38} and p['audits']['quark_giant_numeric'] == {'passed': 41, 'of': 41},
         'audit counts')
    checks.append('E4 passes its numeric audit 38 of 38 and the follow-up 41 of 41; both interpretation records pass '
                  'with no holds; the attention-kernel check passed on all eight protocols with every minimum cosine at '
                  'or above 0.999')

    cells4, rows4, avg4 = e4_view(recs['e4']['aggregate'])
    gcells, hcells, rows4g, avg4g = e4g_view(recs['e4g']['aggregate'])
    proto4 = recs['e4']['protocol']

    # REVE Small and its receipt.
    reve = any(m['id'] == 'reve-small' for m in p['models'])
    receipt_ref = manifest.get('reve_small_receipt')
    receipt_sha = None
    if reve:
        need(receipt_ref is not None and 'reve_small_excluded' not in manifest, 'REVE Small without its receipt pin')
        raw = receipt_raw if receipt_raw is not None else (PROJECT / receipt_ref['path']).read_bytes()
        receipt_sha = digest(raw)
        need(receipt_sha == receipt_ref['sha256'] == p['provenance']['reve_small_receipt_sha256'], 'receipt hash')
        rc = json.loads(raw)
        need(rc['result'] == 'matched' and rc['aggregate_sha256'] == shas['e4']['aggregate'], 'receipt result')
        need(rc['windows'] >= 1 and rc['max_abs_difference'] <= rc['tolerance']['abs']
             and rc['min_cosine'] >= rc['tolerance']['cosine'], 'receipt tolerance')
        need(not PRIVATE.search(json.dumps(rc).replace('the Linux machine', '')), 'receipt: a private token')
        checks.append(f'REVE Small is in with its pinned re-extraction receipt: {rc["windows"]} windows on CPU, result '
                      f'matched, against the pinned E4 aggregate')
    else:
        need(isinstance(manifest.get('reve_small_excluded', {}).get('reason'), str), 'REVE Small out without a reason')
        need(not re.search(r'reve[ _-]?small|early checkpoint|3565bdcb|reve-positions|2510\.21585', served.decode(),
                           re.IGNORECASE), 'a REVE Small item while it is left out')
        checks.append('REVE Small is left out: the manifest records why, and no REVE Small item is in the file')

    # Shapes.
    need(set(p) == TOP, f'top-level keys {sorted(set(p) ^ TOP)}')
    need(set(p['quark_giant']) == GIANT_KEYS, 'quark_giant keys')
    models = [m['id'] for m in p['models']]
    need(models == [m for m in E4_MODEL_ORDER if reve or m != 'reve-small'], f'models {models}')
    for m in p['models']:
        need(set(m) == (REVE_MODEL if m['id'] == 'reve-small' else LAS_MODEL), f'{m["id"]}: keys')
    for c in p['cells'] + p['quark_giant']['cells']:
        want = (IDLE_CELL if c['protocol'] == 'idle' else SCORED_CELL) | ({'label'} if c['model'] == 'reve-small' else set())
        need(set(c) == want, f'{c["model"]}/{c["protocol"]}: keys {sorted(set(c) ^ want)}')
    checks.append('every model, cell and block has exactly the keys of its shape')

    # Cells against the records.
    idle_n = proto4['data']['per_protocol']['idle']['people']
    need(idle_n == 4, 'the idle cohort size')
    expect_cells = [(m, q) for m in models for q in ORDER]
    need([(c['model'], c['protocol']) for c in p['cells']] == expect_cells, 'cell order')
    figures = 0
    for c in p['cells'] + p['quark_giant']['cells']:
        g = c['model'] == 'quark-giant'
        r = gcells[c['protocol']] if g else cells4[(c['model'], c['protocol'])]
        need(c['backend'] == ('Local Ubuntu / CUDA' if r['device'] == 'cuda' else 'Local Ubuntu / CPU'), 'backend')
        need(c['feature_width'] == r['feature_dim'], 'feature width')
        if c['protocol'] == 'idle':
            need(c['people'] == idle_n and r.get('people', idle_n) == idle_n, 'idle: the cohort size')
            for k in ('idle_false_trigger_trials', 'idle_trials', 'mi_detected_trials', 'mi_trials',
                      'mean_window_balanced_accuracy', 'mean_window_auroc'):
                need(c[k] == r[k], f'{c["model"]}/idle: {k}')
            need(abs(Fraction(c['percent']['mean_window_balanced_accuracy']) - exact(r['mean_window_balanced_accuracy']) * 100)
                 <= Fraction(1, 10 ** 9), 'idle percent')
            figures += 7
        else:
            for k, rk in (('people', 'people'), ('windows', 'trials'), ('balanced_accuracy', 'balanced_accuracy'),
                          ('interval_95', 'interval95'), ('macro_f1', 'macro_f1'), ('chance_level', 'chance')):
                need(c[k] == r[rk], f'{c["model"]}/{c["protocol"]}: {k}')
            lo, hi = r['interval95']
            need(c['interval_includes_chance'] is (lo <= r['chance'] <= hi), 'chance flag')
            for got, want in ((c['percent']['balanced_accuracy'], r['balanced_accuracy']),
                              (c['percent']['interval_95'][0], lo), (c['percent']['interval_95'][1], hi),
                              (c['percent']['chance_level'], r['chance'])):
                need(abs(Fraction(got) - exact(want) * 100) <= Fraction(1, 10 ** 9), f'{c["model"]}/{c["protocol"]}: percent')
            figures += 10
        flagged = proto4['exposure_flags'][c['model']][c['protocol']]
        need(c['exposure']['status'] == flagged['status'] and c['exposure']['flag'] == flagged['flag'], 'exposure')
        need(c.get('label') == (REVE_LABEL if c['model'] == 'reve-small' else None), 'label')
    flagged_cells = sorted((c['model'], c['protocol']) for c in p['cells'] if c['exposure']['flag'] == FLAG_TEXT)
    want_flags = sorted((m, q) for m, rows in proto4['exposure_flags'].items() if isinstance(rows, dict)
                        for q, e in rows.items() if isinstance(e, dict) and e.get('flag') == FLAG_TEXT)
    need(flagged_cells == want_flags and len(flagged_cells) == 10, 'the ten flagged cells')
    need(sorted((f['model'], f['protocol']) for f in p['exposure']['flagged']) == want_flags, 'exposure.flagged')
    need(all((m.get('label') == REVE_LABEL) is (m['id'] == 'reve-small') for m in p['models']), 'model labels')
    checks.append(f'{len(p["cells"]) + len(p["quark_giant"]["cells"])} cells equal the records field by field; each '
                  f'percent block is 100 times the exact value; the flag stands on exactly the ten exposed cells; the '
                  f'early-checkpoint label on every REVE Small record; idle cells give the cohort size four')

    # The ladder.
    w = {q: Fraction(1, 12) if q.startswith('beta-') else Fraction(1, 6) for q in SCORED}
    lad = p['ladder']
    need([r['id'] for r in lad['per_protocol']] == ['C1'] * 7 + ['C2'] * 7 + ['C3'] * 7, 'ladder rows')
    for r in lad['per_protocol']:
        rec = rows4[(r['id'], r['protocol'])]
        need(r['difference'] == rec['mean_difference'] and r['interval_95'] == rec['interval95'], f'{r["id"]}/{r["protocol"]}')
        need(r['people'] == rec['cohort_size'] and r['excludes_zero'] is (rec['interval95'][0] > 0 or rec['interval95'][1] < 0),
             f'{r["id"]}/{r["protocol"]}: excludes zero')
        cell_diff = cells4[(rec['a'], r['protocol'])]['balanced_accuracy'] - cells4[(rec['b'], r['protocol'])]['balanced_accuracy']
        need(abs(cell_diff - r['difference']) <= 1e-12, f'{r["id"]}/{r["protocol"]}: not the cells\' difference')
    for s in lad['primary']:
        rec = avg4[s['id']]
        rows = [r for r in lad['per_protocol'] if r['id'] == s['id'][:2]]
        mine = sum(w[r['protocol']] * Fraction(r['difference']) for r in rows)
        need(abs(float(mine) - s['difference']) <= 1e-12 and s['difference'] == rec['dataset_weighted_mean_difference'],
             f'{s["id"]}: recomputed')
        need(s['interval_95'] == rec['interval95'] and s['excludes_zero'] is (s['interval_95'][0] > 0 or s['interval_95'][1] < 0),
             s['id'])
        need({k: Fraction(v) for k, v in s['weights'].items()} == {k: Fraction(float(v)) for k, v in w.items()}, 'weights')
    holds = not any(s['interval_95'][0] > 0 for s in lad['primary'])
    need(lad['reading']['holds'] is holds and lad['reading']['sentence'] == p['quark_giant']['templates']['T-READ'],
         'the reading')
    need(lad['multiplicity']['intervals'] == 14 and Fraction(lad['multiplicity']['expected_excluding_zero_by_chance'])
         == Fraction(float(Fraction(14, 20))), 'ladder multiplicity')
    need(all(n['contrast'] != 'C4' for n in lad['not_computed']), 'a C4 entry in not_computed')
    checks.append('C1-avg and C2-avg recomputed from the per-protocol rows with the 1/6 and 1/12 weights; every row equals '
                  'its record and the difference of its two cells; the reading is computed from C1-avg and C2-avg only')

    # The Quark-G step.
    qg = p['quark_giant']
    need([r['protocol'] for r in qg['per_protocol']] == SCORED, 'C4 order')
    for r in qg['per_protocol']:
        rec = rows4g[r['protocol']]
        need(r['difference'] == rec['mean_difference'] and r['interval_95'] == rec['interval95']
             and r['excludes_zero'] == rec['excludes_zero'] and r['cohort_size'] == rec['cohort_size'],
             f'C4/{r["protocol"]}: not the recorded row (X1)')
        need(r['a'] == 'quark-giant' and r['b'] == 'quark-huge', 'C4 arms')
    step = qg['step']
    need(step['difference'] == avg4g['dataset_weighted_mean_difference'] and step['interval_95'] == avg4g['interval95']
         and step['excludes_zero'] == avg4g['excludes_zero'] and step['averaging'] == 'dataset-weighted', 'C4-avg')
    mine = sum(w[r['protocol']] * Fraction(r['difference']) for r in qg['per_protocol'])
    need(abs(float(mine) - step['difference']) <= 1e-12, 'C4-avg recomputed')
    exz = sum(1 for r in qg['per_protocol'] if r['excludes_zero'])
    need(qg['multiplicity'] == {'intervals': 7, 'expected_excluding_zero_by_chance': float(Fraction(7, 20)),
                                'excluding_zero': exz} and exz == 3, 'Quark-G multiplicity')
    b4 = rows4g['beta-4ch']['mean_difference']
    disp = gcells['beta-4ch']['balanced_accuracy'] - cells4[('quark-huge', 'beta-4ch')]['balanced_accuracy']
    need(qg['device_note'] == {'beta4ch_step': b4, 'beta4ch_against_displayed': disp} and b4 != disp, 'device note')
    need(rule_string(exact(b4), 'pp2') == '+0.61 pp' and rule_string(exact(disp), 'pp2') == '+0.60 pp', 'device strings')
    need(rule_string(exact(step['difference']), 'pp2') == '−2.33 pp'
         and [rule_string(exact(v), 'sgn2') for v in step['interval_95']] == ['−3.30', '−1.32'], 'C4-avg strings')
    gm = qg['model']
    handoff_sha = set(re.findall(r'quark/quark-giant\.safetensors`, sha256 `([0-9a-f]{64})`', recs['e4g']['handoff']))
    need(handoff_sha == {gm['checkpoint']['sha256']} == {proto4['models']['quark-giant']['sha256']}, 'Quark-G checkpoint')
    need(gm['pooled_width'] == 1600 and gm['backend'] == 'Local Ubuntu / CUDA' and gm['exposure'] == 'not_exposed'
         and gm['encoder_parameters'] == recs['e4g']['protocol']['methods']['encoder_parameters']['quark-giant'], 'Quark-G')
    need(qg['records_sha256'] == shas['e4g'], 'the follow-up records pinned')
    need(qg['publication_decision'] == {'ids': ['D54', 'D60']}, 'publication decision')
    # The lists of T-C4PP, from the rows: the audit records them for the pages.
    names = {r['protocol']: r for r in qg['per_protocol']}
    lower = [q for q in SCORED if names[q]['excludes_zero'] and names[q]['difference'] < 0]
    higher = [q for q in SCORED if names[q]['excludes_zero'] and names[q]['difference'] > 0]
    k = sum(1 for q in SCORED if not names[q]['excludes_zero'])
    top_two = sorted(SCORED, key=lambda q: -abs(w[q] * Fraction(names[q]['difference'])))[:2]
    need(lower == ['arithmetic-rest', 'sleep-scalp'] and higher == ['beta-8ch'] and k == 4
         and top_two == ['sleep-scalp', 'arithmetic-rest'], 'the T-C4PP lists')
    checks.append('the seven Quark-G minus Quark-H rows and C4-avg equal the recorded values exactly; C4-avg is recomputed '
                  'from the rows with the same weights; the device note is the recorded beta-4ch step (+0.61 pp) and the '
                  'Quark-G cell minus the CPU Quark-H cell (+0.60 pp)')

    # X9 and the withheld values.
    text = served.decode()
    need(repr(RERUN_B4) not in text and hcells['beta-4ch']['balanced_accuracy'] == RERUN_B4, 'X9: the re-run beta-4ch value')
    need(not any(c['model'] == 'quark-huge' and 'CUDA' in c['backend'] for c in p['cells'] + qg['cells']), 'X9: a re-run cell')
    floats = {v for _, v in leaves(p) if isinstance(v, float)}
    shown = set()
    for c in list(cells4.values()) + list(gcells.values()):
        for kk in ('balanced_accuracy', 'macro_f1', 'mean_window_balanced_accuracy', 'mean_window_auroc', 'chance'):
            if kk in c:
                shown.add(c[kk])
        shown |= set(c.get('interval95') or [])
    withheld = set()
    for c in hcells.values():
        for kk in ('balanced_accuracy', 'macro_f1', 'mean_window_balanced_accuracy', 'mean_window_auroc'):
            if kk in c:
                withheld.add(c[kk])
        withheld |= set(c.get('interval95') or [])
    agg4g = recs['e4g']['aggregate']
    for source in (agg4g['bridges'], agg4g['run_facts'], recs['e4']['aggregate']['run_facts'], n1):
        withheld |= {v for _, v in leaves(source) if isinstance(v, float)}
    c1, c2, c4 = (avg4['C1-avg']['dataset_weighted_mean_difference'], avg4['C2-avg']['dataset_weighted_mean_difference'],
                  avg4g['dataset_weighted_mean_difference'])
    sums = {c1 + c2, c1 + c2 + c4, c2 + c4, c1 + c4, sum(r['mean_difference'] for r in rows4g.values()) / 7}
    for q in SCORED:
        for m in ('quark-base', 'quark-large'):
            sums.add(gcells[q]['balanced_accuracy'] - cells4[(m, q)]['balanced_accuracy'])
        sums.add(rows4[('C1', q)]['mean_difference'] + rows4[('C2', q)]['mean_difference'] + rows4g[q]['mean_difference'])
        sums.add(rows4[('C2', q)]['mean_difference'] + rows4g[q]['mean_difference'])
    withheld = (withheld | sums) - shown - {0.0, 1.0, 0.5, 0.2, 0.025}
    # The rows and averages the file prints by design: a withheld value that coincides with one of them (to 1e-15) is
    # a coincidence of two quantities, not a leak; every leaf is also held to its own record above.
    legit = shown | {r['mean_difference'] for r in rows4.values()} | {v for r in rows4.values() for v in r['interval95']}
    legit |= {s['dataset_weighted_mean_difference'] for s in avg4.values()} | {v for s in avg4.values() for v in s['interval95']}
    legit |= {r['mean_difference'] for r in rows4g.values()} | {v for r in rows4g.values() for v in r['interval95']}
    legit |= {avg4g['dataset_weighted_mean_difference'], *avg4g['interval95'], disp}

    def close(v, pool):
        return any(abs(v - f) <= 1e-15 for f in pool)
    coincide = [v for v in withheld if close(v, floats) and close(v, legit)]
    near = [v for v in withheld if close(v, floats) and not close(v, legit)]
    need(not near, f'a withheld value is in the file: {sorted(near)[:3]}')
    checks.append(f'{len(withheld)} withheld values are absent: re-run Quark-H values, bridge and re-run values, '
                  f'attention-kernel values, run facts, Quark-G minus Quark-B or Quark-L, sums of steps and the '
                  f'unweighted mean ({len(coincide)} of them equal, to 1e-15, a printed row of another contrast, which '
                  f'is held to its own record); the re-run beta-4ch value appears nowhere and no re-run Quark-H cell exists')

    # Printed figures and ties.
    table = printed_leaves(p)
    paths = {path for path, _ in table}
    for path, v in leaves(p):
        if is_num(v) and not isinstance(v, bool):
            need(path in paths or RAW_LEAF.search(path), f'{path}: a number with no format and no raw role')
    record_value = {}
    for i, c in enumerate(p['cells']):
        r = cells4[(c['model'], c['protocol'])]
        record_value.update(source_values(f'cells.{i}', c, r))
    for i, c in enumerate(qg['cells']):
        record_value.update(source_values(f'quark_giant.cells.{i}', c, gcells[c['protocol']]))
    ties, strings = [], 0
    for path, fmt in table:
        stored = at(p, path)
        q = record_value.get(path, exact(stored))
        want, got = rule_string(q, fmt), site_string(stored, fmt)
        need(want == got, f'{path}: formatFig prints {got!r}, the exact value rounds to {want!r}')
        strings += 1
        if on_half(q, fmt):
            ties.append({'path': path, 'value': stored, 'fmt': fmt, 'prints': got})
    rounding = p['rounding']
    need(rounding['rule'] == 'exact value rounded half away from zero at the printed precision', 'rounding rule')
    helper = helper_raw if helper_raw is not None else HELPER.read_bytes()
    need(rounding['helper_sha256'] == digest(helper), 'rounding helper hash')
    got_ties = [{k: t[k] for k in ('path', 'value', 'fmt', 'prints')} for t in rounding['ties']]
    need(sorted(map(json.dumps, got_ties)) == sorted(map(json.dumps, ties)), f'ties {got_ties} != {ties}')
    checks.append(f'{strings} printed figures: the string formatFig prints for the stored double equals the exact value '
                  f'rounded half away from zero; the {len(ties)} leaves on an exact half are the file\'s rounding.ties')

    # Templates.
    tpl, slots = qg['templates'], qg['slots']
    need(list(tpl) == TEMPLATE_IDS, 'template ids')
    for tid, t in tpl.items():
        used = re.findall(r'\{(\w+)\}', t)
        need(all(s in slots for s in used), f'{tid}: a slot without a leaf')
        for s in used:
            target = at(p, slots[s])
            need(isinstance(target, list) if slots[s] == 'quark_giant.per_protocol' else is_num(target), f'{tid}: {s}')
        c4 = any(slots[s].startswith(C4_LEAVES) for s in used)
        if c4:
            need(WIDTH in t, f'{tid}: a step figure or list without the width clause')
    holders = {tid for tid, t in tpl.items() if any(slots[s].startswith(C4_LEAVES) for s in re.findall(r'\{(\w+)\}', t))}
    need(holders == {'T-C4AVG', 'T-C4PP', 'T-DEV', 'T-R4'}, f'templates holding step figures {sorted(holders)}')
    need(all(WIDTH in tpl[t] for t in ('T-C4AVG', 'T-W', 'T-C4CAP', 'T-C4PP', 'T-DEV', 'T-R4', 'T-DEV-SHORT')), 'width clause')
    need(not re.findall(r'\{', tpl['T-DEV-SHORT'] + tpl['T-METH'] + tpl['T-READ']), 'slots in T-DEV-SHORT, T-METH or T-READ')
    need('dataset-weighted' in tpl['T-C4AVG'] and 'dataset-weighted' in tpl['T-R4'], 'dataset-weighted')
    need(not re.search(r'\d', tpl['T-READ']) and 'Quark-G' not in tpl['T-READ'] and
         all(f'Quark-{s}' in tpl['T-READ'] for s in 'BLH'), 'T-READ scope')
    # Typed numbers in the templates, from the records.
    beta_people = {c['people'] for c in p['cells'] if c['protocol'].startswith('beta-')}
    widths = [m['pooled_width'] for m in p['models'] if m.get('collection') == 'quark'] + [gm['pooled_width']]
    classes = sorted({len(v['classes']) if isinstance(v['classes'], list) else v['classes']
                      for q, v in proto4['data']['per_protocol'].items() if q != 'idle'})
    datasets = {c['dataset'] for c in recs['e4']['aggregate']['contrasts']}
    need(beta_people == {70} and '70 people' in tpl['T-AVG'], 'T-AVG: 70 people')
    need(widths == [200, 400, 800, 1600] and 'from 200 to 400 to 800 to 1600' in tpl['T-W'], 'T-W: widths')
    need(classes == [2, 5, 40] and '2-, 5- and 40-class' in tpl['T-AVG'], 'T-AVG: classes')
    need(len(datasets) == 6 and len(avg4g['datasets']) == 6 and 'six datasets' in tpl['T-C4AVG'], 'six datasets')
    need('10,000-draw' in cells4[('quark-base', 'mi-rest')]['interval_kind'] and '10,000 draws' in tpl['T-C4CAP'], 'draws')
    need("'alpha': 100" in json.dumps(proto4['methods']).replace('"', "'") or 'alpha 100' in json.dumps(proto4['methods'])
         or 'alpha=100' in json.dumps(proto4['methods']).replace(' ', ''), 'ridge alpha 100')
    checks.append('every template holding a figure of the Quark-G step or a list of its rows carries "800 to 1600"; '
                  'C4-avg is called dataset-weighted; the reading names Quark-B, Quark-L and Quark-H and holds no figure; '
                  'the typed numbers (70 people, widths 200 to 1600, 2-, 5- and 40-class, six datasets, 10,000 draws, '
                  'alpha 100) equal the records')

    # Strings.
    for path, v in leaves(p):
        if isinstance(v, str):
            need(not PRIVATE.search(v), f'{path}: a private token')
            if path != 'rights.labram_at_scale.citation':
                need(not REFUSED.search(v), f'{path}: a refused word')
            need(not VENUE.search(v), f'{path}: a venue word')
            need(not VERSION.search(v.replace('REVE Responsible Use License v1.0', '')), f'{path}: a version label')
            need(not blocks_cca.REFUSED_TEXT.search(v), f'{path}: a refused text')
    need('eeg-fm-masking' not in text.lower() and 'workstation' not in text.lower(), 'refused text in the file')
    checks.append('no private path, host, machine or user token, no venue, ranking, trend, scaling, update or version word '
                  'and no eeg-fm-masking anywhere in the file')

    # Owner decisions, released files.
    owner = json.loads(owner_raw if owner_raw is not None else (PROJECT / manifest['owner_decisions']['neutral_copy']).read_bytes())
    need(manifest['owner_decisions']['quoted'] == {k: owner['decisions'][k] for k in manifest['owner_decisions']['quoted']},
         'owner decisions: not the neutral text')
    need(sorted(manifest['owner_decisions']['quoted']) == ['D37', 'D45', 'D46', 'D47', 'D54', 'D58', 'D60'], 'quoted keys')
    need(manifest['owner_decisions']['local_round_file'] == owner['source'], 'local file entry')
    unchanged = {}
    for rel, pin in manifest['released_files_unchanged'].items():
        now = released[rel] if released is not None else digest((PROJECT / rel).read_bytes())
        need(now == pin, f'{rel} changed')
        unchanged[rel] = now
    need(sorted({r.rsplit('/', 1)[-1] for r in unchanged}) == p['provenance']['released_files_unchanged'], 'released list')
    need(len([r for r in unchanged if r.endswith('.csv')]) == 8, 'the eight foundation-model CSVs')
    checks.append('the owner decisions are quoted from the neutral copy key by key; foundation-models-update.json, mvp.json, '
                  'eegpt-core-update.json, deployment-topics.json and the eight foundation-model CSVs keep their bytes')

    # The manifest itself: no private token, no venue word, and the review word only inside a record's file name.
    scrub_text = json.dumps(manifest, ensure_ascii=False)
    for _, v in leaves(manifest):
        if isinstance(v, str):
            need(not PRIVATE.search(v) and not VENUE.search(v), 'manifest: a private token or venue word')
    for path, v in leaves(manifest):
        if isinstance(v, str) and not path.endswith(('.path', '.copy')):
            need(not REVIEW_WORD.search(v), f'manifest {path}: a review word')
    need('workstation' not in scrub_text.lower(), 'manifest: workstation')

    return {
        'status': 'pass',
        'release_id': RELEASE,
        'export_sha256': digest(served),
        'manifest_sha256': digest(manifest_raw),
        'auditor': AUDITOR,
        'independence': ('A separate program from the export, importing nothing from it or from the rounding helper. It '
                         'reads the served bytes, the release manifest and the pinned records from their read-only '
                         'copies with its own readers of the two aggregates, recomputes every value, average and printed '
                         'string with its own Fraction arithmetic and its own emulation of the site\'s number '
                         'formatting, and checks the rounding helper only by its SHA-256.'),
        'reve_small': {'included': reve, **({'receipt_sha256': receipt_sha} if reve else
                                            {'reason': manifest['reve_small_excluded']['reason']})},
        'quark_giant': {'cells': len(qg['cells']), 'per_protocol': len(qg['per_protocol']), 'step': step['id'],
                        'c4pp_lists': {'lower': lower, 'higher': higher, 'include_zero': k, 'largest_two': top_two}},
        'figures_compared': figures + len(lad['per_protocol']) * 4 + len(qg['per_protocol']) * 4 + 6,
        'strings_recomputed': strings,
        'ties': ties,
        'withheld_values_checked_absent': len(withheld),
        'released_files_unchanged': unchanged,
        'checks': checks,
    }


def source_values(base, c, r):
    """The record's exact value behind each printed percent leaf (computed from the record, never from the file)."""
    out = {}
    if c['protocol'] == 'idle':
        out[f'{base}.percent.mean_window_balanced_accuracy'] = exact(r['mean_window_balanced_accuracy']) * 100
        out[f'{base}.mean_window_auroc'] = exact(r['mean_window_auroc'])
    else:
        out[f'{base}.percent.balanced_accuracy'] = exact(r['balanced_accuracy']) * 100
        out[f'{base}.percent.interval_95.0'] = exact(r['interval95'][0]) * 100
        out[f'{base}.percent.interval_95.1'] = exact(r['interval95'][1]) * 100
        out[f'{base}.percent.chance_level'] = exact(r['chance']) * 100
        out[f'{base}.macro_f1'] = exact(r['macro_f1'])
    return out


def write_audit():
    served, public = (p.read_bytes() for p in SERVED)
    record = audit(served, public, MANIFEST.read_bytes())
    text = json.dumps(record, indent=1, ensure_ascii=False) + '\n'
    need(not PRIVATE.search(text) and not VENUE.search(text) and not REVIEW_WORD.search(text), 'the audit text itself')
    EXPORT_AUDIT.write_text(text)
    return {'status': record['status'], 'export_sha256': record['export_sha256'], 'checks': len(record['checks']),
            'strings_recomputed': record['strings_recomputed'], 'ties': len(record['ties'])}


if __name__ == '__main__':
    try:
        print(json.dumps(write_audit(), indent=1, ensure_ascii=False))
    except AuditFailure as e:
        print(f'AUDIT FAILED: {e}', file=sys.stderr)
        sys.exit(1)
