"""Independent audit of signal-jepa-eegsimpleconv-update.json (release signal-jepa-eegsimpleconv-update-20261106).

A separate program from the export: it imports nothing from export_signal_jepa_eegsimpleconv_update.py or from
site_rounding.py. It reads the two served copies, the release manifest, the read-only record copies the manifest
names (each checked against its original and its pin), mvp.json, and the sealed per-window predictions:

- the Signal-JEPA predictions of the original-device arm, hash-checked against seal.json, and the comparator
  predictions that carry the labels and participant grouping, hash-checked against inputs.json;
- from them it recomputes, with its own re-implementation of the core matrix's interval code (run_suite.py metrics():
  equal-weight participant balanced accuracy, 10,000 participant bootstrap draws, numpy default_rng, 2.5 and 97.5
  percent quantiles), Signal-JEPA's balanced accuracy, macro F1 and descriptive interval, the EEGNet cell and its
  published interval (the bridge that shows the code is the matrix's), and the paired difference and its interval;
- every printed leaf's string, with its own Fraction code (exact value, half away from zero) against its own emulation
  of the site's formatFig on the stored double, at the printed format and at the one-decimal sibling of each
  two-decimal leaf; the ties the payload lists follow from that;
- the refusals: per-seed and owner-request keys and values, the audit's other-device values, seed numbers in strings,
  private paths, host and device words, venue and reading words, Han characters.

It writes pass or fail per check and SHA-256 digests only: no figure, no path, no participant value.

    cd pipeline/publication && python3 audit_signal_jepa_eegsimpleconv_export.py
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import re
import sys
from decimal import ROUND_HALF_EVEN, ROUND_HALF_UP, Decimal, localcontext
from fractions import Fraction
from pathlib import Path

import numpy as np

import nsp_guard
from ssvep_followups import blocks_cca

PROJECT = Path(__file__).resolve().parents[2]
NAME = 'signal-jepa-eegsimpleconv-update.json'
SERVED = (PROJECT / 'site/src/data' / NAME, PROJECT / 'site/public/data' / NAME)
REVIEW = PROJECT / 'research/publication_review_20261106'
MANIFEST = REVIEW / 'signal-jepa-eegsimpleconv-release-manifest.json'
EXPORT_AUDIT = REVIEW / 'signal-jepa-eegsimpleconv-export-audit.json'
COPIES = REVIEW / 'inputs/signal-jepa-eegsimpleconv'
RELEASE_ID = 'signal-jepa-eegsimpleconv-update-20261106'
EXP = 'research/site_round_20261105/experiments/signaljepa-eegsimpleconv/'
GATE = EXP + 'review/independent-interpretation-review.json'
OWNER_COPY = 'research/publication_review_20261106/owner-decisions.json'
MVP = 'site/src/data/mvp.json'
SEALED = PROJECT / 'experiments/site_round_20261105/signaljepa-eegsimpleconv/private'
DATASET = {'mi-rest': 'ds003810', 'arithmetic-rest': 'physionet-eegmat-1.0.0'}
TITLE = {'mi-rest': 'motor imagery & rest', 'arithmetic-rest': 'arithmetic & rest'}
PROTOCOLS = tuple(DATASET)
BOOT_SEED, DRAWS = 20260919, 10_000          # run_suite.py SEED and its draw count
LABELS = {'aggregate.json': 'aggregate', 'audit.json': 'audit', 'protocol.json': 'protocol',
          'amendments.json': 'amendments', 'seal.json': 'seal', 'inputs.json': 'inputs',
          'review/interpretation-review.json': 'first interpretation check',
          'review/independent-interpretation-review.json': 'independent interpretation check',
          'Signal-JEPA and EEGSimpleConv Results Handoff.md': 'results handoff',
          'aggregate-handoff.json': 'study aggregate', 'orchestrator-independent-replay.json': 'study replay'}
MINUS = '−'
D57_LABEL_RE = re.compile(r'"([^"]*)"\.$')
SEED_TEXT = re.compile(r'(?<!\d)2026(?:0919|0920|0921)(?!\d)')
LOCAL_ROOTS = re.compile(r'/(?:Volumes|Users|home|mnt|media|private|tmp|srv|root|opt|var)/|(?:^|[\s(])~/', re.IGNORECASE)
HOSTS = re.compile(r'\btrx\w*|gal4|bci_arena|\btwu\b|threadripper|ryzen|epyc|xeon|ubuntu|darwin|macos|\bmac\b|apple'
                   r'|\bmps\b|\bcuda\b|workstation|bigdata', re.IGNORECASE)
VENUE = re.compile(r'iclr|openreview|\bsubmission|\banonymous\b|\bnsp\b|stage a|zuna|eeg-fm-masking', re.IGNORECASE)
READINGS = re.compile(r'\babove\b|\bbelow\b|\bhigher\b|\blower\b|\bbetter\b|\bworse\b|outperform|\bbeats?\b|\btrails?\b'
                      r'|\bexceeds?\b|falls? short|significan|\bclearly\b|\bbarely\b|close to zero|close to chance'
                      r'|near chance|at chance|\buseful|modest seed variation|\bbest\b|highest|\bmatches\b|\bequals\b'
                      r'|as good as|no difference|\branks?\b|\branking\b|\bwinner', re.IGNORECASE)
LABEL_WORDS = re.compile(r'(?<![./\w-])v\d+\b|(?<![\w-])(?:updated?|added|newly)(?![\w.-])|\bnew in\b|\bsince \d',
                         re.IGNORECASE)
COMMENTER = re.compile(r'(?<![\d.,])55(?:\.0+)?\s*(?:%|per ?cent|percent)|\b0\.55\b', re.IGNORECASE)
HAN = re.compile(r'[㐀-鿿豈-﫿]')
REFUSED_KEYS = {'seed_balanced_accuracy', 'three_seed_balanced_accuracy_sample_std',
                'three_seed_balanced_accuracy_range_percentage_points',
                'seed_matched_paired_delta_bootstrap_95_percentage_points',
                'measured_training_runtime_seconds_all_three_seeds', 'per_subject', 'subjects',
                'partial_finetuning_feasibility', 'available_on_owner_request_not_recommended_now', 'local_copy',
                'prepared_inputs', 'seed', 'features', 'predictions', 'y_true', 'y_pred', 'folds_assignment'}


class Audit:
    def __init__(self):
        self.checks: dict[str, bool] = {}

    def check(self, name, ok):
        self.checks[name] = self.checks.get(name, True) and bool(ok)
        return bool(ok)

    @property
    def passed(self):
        return bool(self.checks) and all(self.checks.values())


def sha(path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


# ------------------------------------------------------------------------------------------- the printed strings
def exact_of(x) -> Fraction:
    """A record double taken to 12 decimals (half even); a Fraction or int as it is."""
    if isinstance(x, Fraction):
        return x
    if isinstance(x, int):
        return Fraction(x)
    with localcontext() as ctx:
        ctx.prec = 60
        return Fraction(Decimal(x).quantize(Decimal('1e-12'), rounding=ROUND_HALF_EVEN))


def away(v: Fraction, places: int) -> str:
    """|v| rounded half away from zero at `places` decimals, as digits."""
    q = abs(v) * 10 ** places
    n = q.numerator // q.denominator
    if q - n >= Fraction(1, 2):
        n += 1
    s = str(n).rjust(places + 1, '0')
    return f'{s[:-places]}.{s[-places:]}' if places else s


def to_fixed(x: float, places: int) -> str:
    """Number.prototype.toFixed on the exact binary value of x (half up on the magnitude)."""
    with localcontext() as ctx:
        ctx.prec = 80
        d = Decimal(abs(x)).quantize(Decimal(1).scaleb(-places), rounding=ROUND_HALF_UP)
    return ('-' if x < 0 else '') + format(d, 'f')


PLACES = {'pct2raw': 2, 'pct1raw': 1, 'ppr2': 2, 'ppr1': 1, 'sgr2': 2, 'sgr1': 1, 'num3': 3}
SUFFIX = {'pct2raw': '%', 'pct1raw': '%', 'ppr2': ' pp', 'ppr1': ' pp', 'sgr2': '', 'sgr1': '', 'num3': ''}
SIGNED = {'ppr2', 'ppr1', 'sgr2', 'sgr1'}
ONE_DECIMAL = {'pct2raw': 'pct1raw', 'ppr2': 'ppr1', 'sgr2': 'sgr1'}


def by_rule(v: Fraction, fmt: str) -> str:
    if fmt == 'count':
        require_int = v.denominator == 1
        return f'{int(v):,}' if require_int else 'not a count'
    p = PLACES[fmt]
    digits = away(v, p)
    if fmt in SIGNED:
        sign = '' if v == 0 else ('+' if v > 0 else MINUS)
    else:
        sign = MINUS if v < 0 else ''
    return sign + digits + SUFFIX[fmt]


def by_site(x, fmt: str) -> str:
    """entities.ts formatFig for the stored value (values in their printed unit; no scaled format here)."""
    if fmt == 'count':
        return f'{x:,}' if isinstance(x, int) else 'not a count'
    p = PLACES[fmt]
    if fmt in SIGNED:
        sign = '' if x == 0 else ('+' if x > 0 else MINUS)
        return sign + to_fixed(abs(x), p) + SUFFIX[fmt]
    s = to_fixed(x, p)
    if fmt == 'num3' and s.startswith('-'):
        s = MINUS + s[1:]
    return s + SUFFIX[fmt]


def is_one_decimal_half(v: Fraction) -> bool:
    q = v * 10
    return q.denominator == 2


# --------------------------------------------------------------------------- the matrix's interval code, again
def per_person(y, pred, groups):
    """Equal-weight balanced accuracy and macro F1 per person, as floats (run_suite order: sorted groups) and as exact
    fractions from the confusion counts."""
    people = np.unique(groups)
    ba_f, f1_f, ba_x, f1_x = [], [], [], []
    for g in people:
        m = groups == g
        yt, yp = y[m], pred[m]
        cm = [[int(((yt == a) & (yp == b)).sum()) for b in (0, 1)] for a in (0, 1)]
        rec = [cm[c][c] / (cm[c][0] + cm[c][1]) for c in (0, 1)]
        ba_f.append(np.mean(rec))
        ba_x.append(sum(Fraction(cm[c][c], cm[c][0] + cm[c][1]) for c in (0, 1)) / 2)
        f1 = []
        for c in (0, 1):
            tp, fp, fn = cm[c][c], cm[1 - c][c], cm[c][1 - c]
            f1.append(Fraction(2 * tp, 2 * tp + fp + fn) if (2 * tp + fp + fn) else Fraction(0))
        f1_x.append(sum(f1) / 2)
        f1_f.append(float(np.mean([float(v) for v in f1])))
    return people, np.array(ba_f), np.array(f1_f), ba_x, f1_x


def bootstrap(values: np.ndarray):
    rng = np.random.default_rng(BOOT_SEED)
    boot = values[rng.integers(0, len(values), (DRAWS, len(values)))].mean(1)
    return np.quantile(boot, [0.025, 0.975]).tolist()


def mean_x(xs):
    return sum(xs, Fraction(0)) / len(xs)


# --------------------------------------------------------------------------------------------------- walkers
def walk_numbers(obj, trail='$'):
    if isinstance(obj, bool):
        return
    if isinstance(obj, (int, float)):
        yield trail, obj
    elif isinstance(obj, dict):
        for k, v in obj.items():
            yield from walk_numbers(v, f'{trail}.{k}')
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            yield from walk_numbers(v, f'{trail}[{i}]')


def walk_strings(obj):
    if isinstance(obj, dict):
        for k, v in obj.items():
            yield str(k)
            yield from walk_strings(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from walk_strings(v)
    elif isinstance(obj, str):
        yield obj


def walk_keys(obj):
    if isinstance(obj, dict):
        for k, v in obj.items():
            yield k
            yield from walk_keys(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from walk_keys(v)


def leaf(obj, path):
    """Read a printed_formats path such as protocols[0].signal_jepa.percent.interval_95[1]."""
    cur = obj
    for part in re.findall(r'[^.\[\]]+|\[\d+\]', path):
        cur = cur[int(part[1:-1])] if part.startswith('[') else cur[part]
    return cur


# ------------------------------------------------------------------------------------------------------ audit
def run() -> tuple[Audit, dict]:
    A = Audit()
    hashes: dict = {'inputs_sha256': {}, 'sealed_files_sha256': {}}

    # Served bytes and the manifest.
    data = SERVED[0].read_bytes()
    A.check('served copies byte-identical', all(p.read_bytes() == data for p in SERVED))
    payload = json.loads(data)
    manifest_bytes = MANIFEST.read_bytes()
    manifest = json.loads(manifest_bytes)
    A.check('payload names its release and schema', payload['release_id'] == RELEASE_ID == manifest['release_id']
            and payload['schema_version'] == manifest['schema_version'] == 'bci-report-signal-jepa-eegsimpleconv-update-v1')
    A.check('payload names the manifest it was built from',
            payload['provenance']['manifest_sha256'] == hashlib.sha256(manifest_bytes).hexdigest())
    A.check('manifest holds nothing', manifest['holds'] == [])

    # Records: original, copy and pin agree; the copy is read-only; only the copy is read below.
    copies = {}
    for r in manifest['inputs']['records']:
        src, dst = PROJECT / r['path'], PROJECT / r['copy']
        ok = (src.is_file() and dst.is_file() and dst.resolve().is_relative_to(COPIES.resolve())
              and sha(src) == sha(dst) == r['sha256'] and not os.access(dst, os.W_OK))
        A.check('record copies read-only and equal to original and pin', ok)
        rel = r['copy'].split('inputs/signal-jepa-eegsimpleconv/', 1)[1]
        label = LABELS[rel.split('study/', 1)[-1]]
        hashes['inputs_sha256'][label] = r['sha256']
        copies[label] = dst
    A.check('every record the export reads is pinned', set(copies) == set(LABELS.values()))
    jl = lambda label: json.loads(copies[label].read_text())
    agg, audit, seal, inputs = jl('aggregate'), jl('audit'), jl('seal'), jl('inputs')
    ind, amendments, study = jl('independent interpretation check'), jl('amendments'), jl('study aggregate')
    for s in manifest['inputs']['served_files']:
        A.check('released files unchanged', sha(PROJECT / s['path']) == s['sha256'])
        hashes['inputs_sha256'][Path(s['path']).name + (' (served)' if 'public' in s['path'] else '')] = s['sha256']
    A.check('payload lists the four released files', payload['provenance']['released_files_unchanged']
            == ['mvp.json', 'experiments.json', 'foundation-models-update.json', 'eegpt-core-update.json'])
    mvp = json.loads((PROJECT / MVP).read_text())
    A.check('mvp.json is the pinned one', sha(PROJECT / MVP) == payload['provenance']['mvp_sha256']
            == next(s['sha256'] for s in manifest['inputs']['served_files'] if s['path'] == MVP))
    prov = payload['provenance']
    for key, label in (('aggregate_sha256', 'aggregate'), ('audit_sha256', 'audit'), ('protocol_sha256', 'protocol'),
                       ('amendments_sha256', 'amendments'), ('inputs_sha256', 'inputs'), ('seal_sha256', 'seal'),
                       ('interpretation_review_sha256', 'first interpretation check'),
                       ('independent_interpretation_review_sha256', 'independent interpretation check'),
                       ('results_handoff_sha256', 'results handoff'), ('study_aggregate_sha256', 'study aggregate'),
                       ('study_replay_sha256', 'study replay')):
        A.check('payload provenance equals the pins', prov[key] == hashes['inputs_sha256'][label])

    # The gate and the owner decisions.
    A.check('independent interpretation check passes with no holds',
            ind.get('pass') is True and ind.get('holds') == [] and ind.get('independent_of_audit') is True)
    neutral = json.loads((PROJECT / OWNER_COPY).read_text())
    od = manifest['approval']['ownerDecisions']
    A.check('owner decisions quoted from the neutral copy and current',
            od['path'] == OWNER_COPY and sorted(od['quoted']) == ['D38', 'D45', 'D46', 'D51', 'D57']
            and all(neutral['decisions'][k] == v for k, v in od['quoted'].items()))
    A.check('local round file informational only', od['local_round_file'] == neutral['source']
            and od['local_round_file'].get('kept_local') is True and od['local_round_file'].get('informational') is True)
    d57 = D57_LABEL_RE.search(neutral['decisions']['D57']).group(1)
    caveats = {c['id']: c['en'] for c in ind['caveats_to_print_once_each'] if 'en' in c}
    A.check('the D57 label is the independent check’s label', caveats['d57-comparator-label'] == d57)
    A.check('round audit passed with an exact original-device arm',
            audit['verdict'] == 'PASS'
            and audit['checks']['D_signal_jepa_rederivation']['mps_arm_original_device']['verdict'] == 'exact'
            and audit['checks']['E_eegsimpleconv_replication']['verdict'] == 'exact')
    A.check('the amendment changes nothing that prints',
            [a['effect_on_what_may_print'][:4] for a in amendments['amendments']] == ['None'])
    A.check('seal, amendments and audit name the pinned protocol',
            seal['protocol_sha256'] == amendments['protocol_sha256'] == audit['protocol_sha256']
            == hashes['inputs_sha256']['protocol'])

    # Recompute from the sealed predictions.
    rows = {r['protocol']: r for r in agg['rows']}
    recomputed = {}
    for i, pid in enumerate(PROTOCOLS):
        ds = DATASET[pid]
        sj_file = SEALED / f'signal-mps/{ds}/predictions.npz'
        cmp_file = SEALED / f'inputs/{ds}-mps-v1/eegnet/predictions.npz'
        sj_digest, cmp_digest = sha(sj_file), sha(cmp_file)
        A.check('sealed Signal-JEPA predictions match seal.json',
                sj_digest == seal['private_output_sha256'][f'signal-mps/{ds}/predictions.npz'])
        A.check('comparator predictions match inputs.json',
                cmp_digest == inputs['data'][pid]['eegnet_seed20260919_predictions_sha256'])
        hashes['sealed_files_sha256'][f'Signal-JEPA predictions, {TITLE[pid]}'] = sj_digest
        hashes['sealed_files_sha256'][f'comparator predictions, {TITLE[pid]}'] = cmp_digest
        with np.load(sj_file, allow_pickle=False) as z:
            scores, y_pred = z['scores'].astype(np.float64), z['y_pred'].astype(np.int64)
        with np.load(cmp_file, allow_pickle=False) as z:
            y = z['y_true'].astype(np.int64)
            groups = z['subjects'].astype(str)
            folds = z['folds'].astype(np.int64)
            cmp_scores = z['scores'].astype(np.float64)
        pred = scores.argmax(1)
        A.check('sealed predictions complete and consistent', scores.shape == (len(y), 2)
                and np.isfinite(scores).all() and np.array_equal(pred, y_pred))
        people, ba, f1, ba_x, f1_x = per_person(y, pred, groups)
        people_c, ba_c, _, ba_cx, _ = per_person(y, cmp_scores.argmax(1), groups)
        A.check('same people on both sides', np.array_equal(people, people_c))
        for f in np.unique(folds):
            A.check('folds participant-disjoint', not set(groups[folds == f]) & set(groups[folds != f]))
        p = payload['protocols'][i]
        t = next(t for t in mvp['tracks'] if t['id'] == pid)
        eegnet = next(r for r in t['rows'] if r['id'] == 'eegnet')
        A.check('cohort counts recounted', p['id'] == pid and p['people'] == len(people) == t['subjects'] >= 10
                and p['windows'] == len(y) and p['folds'] == len(np.unique(folds)) == 5
                and p['channels'] == eegnet['channels'] and p['window_seconds'] == 2 and p['chance_level'] == 0.5)
        # The bridge: the same code reproduces the published EEGNet cell and its interval.
        A.check('interval code reproduces the published EEGNet cell',
                abs(ba_c.mean() * 100 - eegnet['y']) <= 1e-9
                and all(abs(a * 100 - b) <= 1e-9 for a, b in zip(bootstrap(ba_c), eegnet['interval'])))
        sj = p['signal_jepa']
        iv = bootstrap(ba)
        delta = ba - ba_c
        div = [100 * v for v in bootstrap(delta)]
        ba_exact, f1_exact = mean_x(ba_x), mean_x(f1_x)
        d_exact = 100 * (ba_exact - mean_x(ba_cx))
        A.check('Signal-JEPA balanced accuracy recomputed', abs(sj['balanced_accuracy'] - ba.mean()) <= 1e-12
                and abs(Fraction(sj['percent']['balanced_accuracy']) - 100 * ba_exact) <= Fraction(1, 10 ** 9))
        A.check('Signal-JEPA macro F1 recomputed', abs(sj['macro_f1'] - f1.mean()) <= 1e-12
                and abs(Fraction(sj['macro_f1']) - f1_exact) <= Fraction(1, 10 ** 12))
        A.check('Signal-JEPA descriptive interval recomputed and equal',
                all(abs(a - b) <= 1e-12 for a, b in zip(sj['interval_95'], iv))
                and all(abs(a - 100 * b) <= 1e-9 for a, b in zip(sj['percent']['interval_95'], iv)))
        A.check('chance flag from the recomputed interval', sj['interval_includes_chance'] is (iv[0] <= 0.5 <= iv[1]))
        c = sj['comparison']
        A.check('paired difference and interval recomputed',
                abs(c['difference_pp'] - 100 * delta.mean()) <= 1e-9 and abs(Fraction(c['difference_pp']) - d_exact)
                <= Fraction(1, 10 ** 9) and all(abs(a - b) <= 1e-9 for a, b in zip(c['interval_pp'], div)))
        A.check('Signal-JEPA anchor is the EEGNet cell', c['comparator_percent'] == eegnet['y']
                and c['comparator_row'] == 'eegnet' and c['comparator_file'] == f'{pid}-results.csv'
                and c['eegnet_three_seed_mean_percent'] == t['seedSensitivity']['meanPercent']
                and c['eegnet_mean_file'] == f'{pid}-protocol.json')
        A.check('D57 label on the Signal-JEPA difference', c['comparator_label'] == d57)
        A.check('bootstrap facts', c['bootstrap'] == {'draws': DRAWS, 'unit': 'participant'}
                and c['multiplicity'] == 'none' and c['paired_on_same_people'] is True)
        # EEGSimpleConv: seed means from the aggregate, the three-seed mean from mvp.json.
        e, ae = p['eegsimpleconv'], rows[pid]['eegsimpleconv']
        ec = e['comparison']
        A.check('EEGSimpleConv seed means equal the aggregate',
                e['seed_mean_balanced_accuracy'] == ae['seed_mean_balanced_accuracy']
                and e['percent']['seed_mean_balanced_accuracy'] == ae['seed_mean_balanced_accuracy_percent']
                and e['seed_mean_macro_f1'] == ae['seed_mean_macro_f1'] and e['parameters'] == ae['parameters']
                and ec['mean_of_seed_matched_differences_pp'] == ae['comparison']['mean_of_seed_matched_deltas_percentage_points'])
        A.check('EEGSimpleConv anchor is the published three-seed mean',
                ec['comparator_percent'] == t['seedSensitivity']['meanPercent']
                and abs(ae['comparison']['comparator_percent'] - ec['comparator_percent']) <= 1e-12
                and abs(e['percent']['seed_mean_balanced_accuracy'] - ec['comparator_percent']
                        - ec['mean_of_seed_matched_differences_pp']) <= 1e-9
                and ec['comparator_file'] == f'{pid}-protocol.json')
        A.check('EEGSimpleConv carries no interval and no label', ec['interval'] is None
                and not any('label' in k for k in ec) and not any('interval' in k for k in e if k != 'comparison'))
        recomputed[pid] = {
            f'protocols[{i}].people': Fraction(len(people)), f'protocols[{i}].windows': Fraction(len(y)),
            f'protocols[{i}].channels': Fraction(eegnet['channels']), f'protocols[{i}].folds': Fraction(5),
            f'protocols[{i}].signal_jepa.macro_f1': f1_exact,
            f'protocols[{i}].signal_jepa.percent.balanced_accuracy': 100 * ba_exact,
            f'protocols[{i}].signal_jepa.percent.interval_95[0]': 100 * exact_of(iv[0]),
            f'protocols[{i}].signal_jepa.percent.interval_95[1]': 100 * exact_of(iv[1]),
            f'protocols[{i}].signal_jepa.comparison.comparator_percent': exact_of(eegnet['y']),
            f'protocols[{i}].signal_jepa.comparison.eegnet_three_seed_mean_percent': exact_of(t['seedSensitivity']['meanPercent']),
            f'protocols[{i}].signal_jepa.comparison.difference_pp': d_exact,
            f'protocols[{i}].signal_jepa.comparison.interval_pp[0]': exact_of(div[0]),
            f'protocols[{i}].signal_jepa.comparison.interval_pp[1]': exact_of(div[1]),
            f'protocols[{i}].signal_jepa.comparison.bootstrap.draws': Fraction(DRAWS),
            f'protocols[{i}].eegsimpleconv.seed_mean_macro_f1': exact_of(ae['seed_mean_macro_f1']),
            f'protocols[{i}].eegsimpleconv.percent.seed_mean_balanced_accuracy': exact_of(ae['seed_mean_balanced_accuracy_percent']),
            f'protocols[{i}].eegsimpleconv.parameters': Fraction(ae['parameters']),
            f'protocols[{i}].eegsimpleconv.comparison.comparator_percent': exact_of(t['seedSensitivity']['meanPercent']),
            f'protocols[{i}].eegsimpleconv.comparison.mean_of_seed_matched_differences_pp':
                exact_of(ae['comparison']['mean_of_seed_matched_deltas_percentage_points']),
        }

    # Every printed string, by the rule and by the site, at the printed format and the one-decimal sibling.
    expected = {}
    for pid in PROTOCOLS:
        expected.update(recomputed[pid])
    expected['models.signal_jepa.parameters'] = Fraction(3456852)
    fmts = {}
    for path in expected:
        if path.endswith(('people', 'windows', 'channels', 'folds', 'draws', 'parameters')):
            fmts[path] = 'count'
        elif path.endswith('macro_f1'):
            fmts[path] = 'num3'
        elif path.endswith('signal_jepa.comparison.comparator_percent'):
            fmts[path] = 'pct1raw'
        elif path.endswith(('difference_pp', 'differences_pp')):
            fmts[path] = 'ppr2'
        elif '.interval_pp[' in path:
            fmts[path] = 'sgr2'
        else:
            fmts[path] = 'pct2raw'
    A.check('printed formats are the audit’s own list', payload['printed_formats'] == fmts)
    want_ties = []
    for path, fmt in fmts.items():
        stored = leaf(payload, path)
        A.check('every printed leaf prints its exact value rounded half away from zero',
                by_site(stored, fmt) == by_rule(expected[path], fmt))
        sib = ONE_DECIMAL.get(fmt)
        if sib:
            A.check('every two-decimal leaf also prints its exact value at one decimal',
                    by_site(stored, sib) == by_rule(expected[path], sib))
            if is_one_decimal_half(expected[path]):
                A.check('a one-decimal half is stored as that half', Fraction(stored) == expected[path])
                for f in (fmt, sib):
                    want_ties.append((path, float(expected[path]), f, by_rule(expected[path], f)))
    got_ties = [(t['leaf'], t['value'], t['fmt'], t['prints']) for t in payload['rounding']['ties']]
    A.check('rounding ties are exactly the leaves at a one-decimal half', sorted(got_ties) == sorted(want_ties))
    record_raw = {}
    for i, pid in enumerate(PROTOCOLS):
        s = rows[pid]['signal_jepa']
        record_raw[f'protocols[{i}].signal_jepa.percent.balanced_accuracy'] = s['balanced_accuracy_percent']
        record_raw[f'protocols[{i}].signal_jepa.comparison.difference_pp'] = s['comparison']['paired_delta_percentage_points']
        for j in (0, 1):
            record_raw[f'protocols[{i}].signal_jepa.comparison.interval_pp[{j}]'] = \
                s['comparison']['paired_participant_bootstrap_95_percentage_points'][j]
            record_raw[f'protocols[{i}].signal_jepa.percent.interval_95[{j}]'] = s['descriptive_participant_interval_95_percent'][j]
    A.check('each tie names the record’s double it replaced',
            all(t.get('unsnapped', t['value']) == record_raw[t['leaf']] for t in payload['rounding']['ties']))
    A.check('rounding rule named', payload['rounding']['rule'] == 'exact value rounded half away from zero at the printed precision'
            and re.fullmatch(r'[0-9a-f]{64}', payload['rounding']['helper_sha256']) is not None)
    A.check('untied printed leaves keep the record’s double',
            all(leaf(payload, k) == v for k, v in record_raw.items() if k not in {t['leaf'] for t in payload['rounding']['ties']}))

    # Texts the independent check approved, the correction and the directory.
    notes = {n['id']: n for n in payload['notes']}
    A.check('notes are the independent check’s caveats',
            list(notes) == ['input', 'sj-comparator', 'esc-seeds', 'pretraining-data']
            and notes['input']['text'] == caveats['input-contract']
            and notes['esc-seeds']['text'] == caveats['esc-seeds']
            and notes['pretraining-data']['text'] == caveats['pretraining-data']
            and notes['sj-comparator']['text'] == re.sub(r'\{[^}]*\}', '{eegnet_three_seed_mean}', caveats['sj-comparator'])
            and payload['comparison_rule'] == caveats['comparison-rule'])
    slot = notes['sj-comparator']['slots']['eegnet_three_seed_mean']
    A.check('the comparator note’s slot reads the published three-seed mean',
            slot == {'leaf': 'protocols[].signal_jepa.comparison.eegnet_three_seed_mean_percent', 'fmt': 'pct2raw',
                     'file': '<id>-protocol.json', 'field': 'seedSensitivity.meanPercent'}
            and re.search(r'\{(\d+\.\d\d) % \| (\d+\.\d\d) %\}', caveats['sj-comparator']).groups()
            == tuple(by_rule(exact_of(p['signal_jepa']['comparison']['eegnet_three_seed_mean_percent']), 'pct2raw')[:-1]
                     for p in payload['protocols']))
    A.check('not_published is the independent check’s list', payload['not_published'] == ind['not_published']
            and len(payload['not_published']) == 6)
    corr = payload['correction']
    for name, fragment in corr['released_notes'].items():
        model = next(m for m in mvp['models'] if m['name'] == name)
        A.check('correction fragments are verbatim substrings of the released notes',
                fragment in model['note'] and model['status'] == corr['released_status'][name] == 'Research candidate')
    A.check('correction covers both models and only experiments.json',
            sorted(corr['released_notes']) == ['EEGSimpleConv', 'Signal-JEPA'] and corr['files'] == ['experiments.json']
            and corr['href'] == '/protocols/mi-rest/#signal-jepa-eegsimpleconv')
    A.check('directory status', payload['directory_status']['released_status'] == 'Research candidate'
            and payload['directory_status']['suggested_status'] == 'Evaluated (two protocols, beside the matrix)'
            and sorted(payload['directory_status']['notes']) == ['EEGSimpleConv', 'Signal-JEPA'])
    A.check('placement beside the matrix', payload['placement']['pages'] == ['/protocols/mi-rest/', '/protocols/arithmetic-rest/']
            and payload['placement']['anchor'] == 'signal-jepa-eegsimpleconv'
            and all(payload['placement'][k] is False for k in ('core_matrix_row', 'foundation_encoder_table', 'matrix_plot', 'leaderboard')))
    sjm, escm = payload['models']['signal_jepa'], payload['models']['eegsimpleconv']
    w = inputs['models']['Signal-JEPA weights']
    A.check('Signal-JEPA identity and terms from the inputs record',
            sjm['checkpoint']['revision'] == w['revision'] and sjm['checkpoint']['sha256'] == w['sha256']
            and sjm['checkpoint']['file'] == w['file'] and sjm['model_card'] == w['url'] and sjm['paper'] == w['paper']
            and sjm['weights_licence'] == 'MIT' and sjm['weights_distributed'] is False and sjm['code_licence'] == 'BSD-3-Clause'
            and sjm['parameters'] == 3456852 and sjm['input_contract'] in agg['rows'][0]['signal_jepa']['input_contract'])
    A.check('EEGSimpleConv identity and terms', escm['weights'] is None and escm['weights_distributed'] is False
            and escm['seeds'] == 3 and escm['paper'] == inputs['models']['EEGSimpleConv weights']['paper']
            and escm['author_repository_licence'] == 'unclear' and escm['code_licence'] == 'BSD-3-Clause')

    # Refusals: keys, values, texts.
    A.check('no refused key', not (set(walk_keys(payload)) & REFUSED_KEYS))
    withheld = []
    for pair in agg['available_on_owner_request_not_recommended_now'][
            'eegsimpleconv_seed_averaged_descriptive_interval_95_percent'].values():
        withheld += pair
    for dset in study['datasets']:
        for r in dset['results']:
            withheld += list((r.get('seed_balanced_accuracy') or {}).values())
            for pair in (r.get('seed_matched_paired_delta_bootstrap_95_percentage_points') or {}).values():
                withheld += pair
            withheld += [r[k] for k in ('three_seed_balanced_accuracy_sample_std',
                                        'three_seed_balanced_accuracy_range_percentage_points',
                                        'measured_training_runtime_seconds_all_three_seeds') if k in r]
    for v in audit['checks']['D_signal_jepa_rederivation']['cpu_arm']['cpu_values_for_reference'].values():
        withheld += [v['balanced_accuracy'], v['paired_delta_percentage_points'], *v['paired_bootstrap_95_percentage_points']]
    A.check('the withheld values were found', len(withheld) >= 30)
    forms = set()
    for x in withheld:
        forms |= {float(x), float(x) * 100, float(x) / 100}
    nums = [x for _, x in walk_numbers(payload)]
    A.check('no withheld value and no seed id in the payload', not any(isinstance(x, float) and x in forms for x in nums)
            and not any(x in (20260919, 20260920, 20260921) for x in nums))
    texts = list(walk_strings(payload))
    for s in texts:
        blank = re.sub(r'https?://\S+', ' ', s)
        A.check('no seed number in a string', not SEED_TEXT.search(s))
        A.check('no private path or device word', not LOCAL_ROOTS.search(s) and not HOSTS.search(blank))
        A.check('no NSP word and no paper-status word', not VENUE.search(blank) and not nsp_guard.refused(s, 'site'))
        A.check('no refused text', not blocks_cca.REFUSED_TEXT.search(blank) and not COMMENTER.search(s))
        A.check('no reading or ranking word', not READINGS.search(s.replace('The note above is the released one.', ' ')))
        A.check('no version label or update marker', not LABEL_WORDS.search(blank))
        A.check('no Han character', not HAN.search(s))
    A.check('the payload names no participant', not any(re.search(r'\bsub[-_]?\d+|\bsubj\d+', s, re.I) for s in texts))
    return A, hashes


def gate_open() -> bool:
    path = PROJECT / GATE
    if not path.is_file():
        return False
    record = json.loads(path.read_text())
    return record.get('pass') is True and record.get('holds') == []


def main():
    if not gate_open():
        if not any(p.exists() for p in SERVED):
            print('not exported: the gate is closed and no payload is served; nothing to audit, nothing written')
            return 0
        print('FAIL: a payload is served although the gate is closed')
        return 1
    try:
        A, hashes = run()
    except (KeyError, IndexError, TypeError, ValueError, StopIteration, FileNotFoundError) as e:
        A, hashes = Audit(), {'inputs_sha256': {}, 'sealed_files_sha256': {}}
        A.check(f'audit ran to the end ({type(e).__name__})', False)
    data = SERVED[0].read_bytes() if SERVED[0].exists() else b''
    record = {
        'status': 'pass' if A.passed else 'fail',
        'release_id': RELEASE_ID,
        'export_sha256': hashlib.sha256(data).hexdigest(),
        'manifest_sha256': sha(MANIFEST),
        'auditor': 'pipeline/publication/audit_signal_jepa_eegsimpleconv_export.py',
        'independence': 'A separate program from the export: it imports nothing from the exporter or from the shared '
                        'rounding helper, and recomputes from the sealed predictions with its own code.',
        **hashes,
        'checks': A.checks,
    }
    EXPORT_AUDIT.write_text(json.dumps(record, indent=2, ensure_ascii=False) + '\n')
    failed = [k for k, v in A.checks.items() if not v]
    print(f'{record["status"].upper()}: {sum(A.checks.values())}/{len(A.checks)} checks; '
          f'export {record["export_sha256"][:12]}, manifest {record["manifest_sha256"][:12]}'
          + (f'; failed: {failed}' if failed else ''))
    return 0 if A.passed else 1


if __name__ == '__main__':
    sys.exit(main())
