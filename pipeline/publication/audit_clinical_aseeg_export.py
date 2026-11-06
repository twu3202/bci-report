"""Independent audit of clinical-aseeg-update.json: every figure in the served file against the pinned records.

A separate program from export_clinical_aseeg_update.py. It imports nothing from that export and nothing from
site_rounding.py: it reads the served bytes, the release manifest and the read-only copies of the records the manifest
pins, builds its own table of what every number, flag and null in the served file must be, and compares the two one for
one:

- every number, boolean and null in the served file has an expected value here, type included, and every expected value
  is in the file: nothing unaudited, nothing missing;
- the seven arms and six contrasts from the study audit's recomputed cohort values; each contrast's difference from its
  arms, its zero flag and its reading from its interval; each arm's chance flag from its interval; the cohort counts from
  the audit's own recount (D45), each 10 or more; every method figure from the protocol's runner contract, read here
  with its own arithmetic; the internal arm and its contrast are absent by name, and the aggregate that holds them was
  neither copied nor opened;
- the quotes, each under 25 words, found verbatim in the read-only copy of the descriptor capture, with the sentence
  naming the approving body; the attribution rebuilt here from the Zenodo capture; the descriptor's per-group demographic
  figures absent from the served file;
- rounding: every printed string of every figure leaf is recomputed twice with this file's own Fraction arithmetic (what
  formatFig's toFixed prints for the stored double, and the exact value rounded half away from zero) and the two must
  agree; rounding.ties must be exactly the halves found here (none); the plan's pinned string for P1 ("−0.05 pp") holds;
- the two served copies are one; the served file names the manifest and the records' hashes; no private path, host name,
  conference word, version label, update word, internal-arm name or wording, or count of people under 10 is in it.

    python3 pipeline/publication/audit_clinical_aseeg_export.py
"""
from __future__ import annotations

import hashlib
import html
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
MANIFEST = REVIEW / 'clinical-aseeg-release-manifest.json'
AUDIT = REVIEW / 'clinical-aseeg-export-audit.json'
SERVED = (PROJECT / 'site/src/data/clinical-aseeg-update.json', PROJECT / 'site/public/data/clinical-aseeg-update.json')
HELPER = PROJECT / 'pipeline/publication/site_rounding.py'
INPUTS = PROJECT / 'research/publication_review_20261106/inputs/clinical-aseeg'
MINUS = '−'
NEAR = Fraction(1, 10 ** 9)

ARMS = ['C_AGE_SEX', 'E_SPECTRAL', 'E_SPECTRAL_PLUS_AGE_SEX', 'E_SPECTRAL_RESID', 'F_CBRAMOD', 'C_AGE_SEX_EO',
        'E_SPECTRAL_EO']
CONTRASTS = ['P1', 'S1', 'S2', 'S3', 'S4', 'S5']
NO_EEG = {'C_AGE_SEX', 'C_AGE_SEX_EO'}
# formatFig, as this audit reads entities.ts: (places, scale, sign style, suffix). Only the formats this file prints.
FORMAT = {'pct2': (2, 100, 'js', '%'), 'auc3': (3, 1, 'js', ''), 'pp2': (2, 100, 'signed', ' pp'),
          'sgn2': (2, 100, 'signed', '')}
PRINTED = {'balanced_accuracy': ['pct2'], 'balanced_accuracy_interval_95': ['pct2'], 'macro_f1': ['pct2'],
           'auroc': ['auc3'], 'auroc_interval_95': ['auc3'], 'difference': ['pp2', 'sgn2'],
           'interval_95': ['sgn2', 'pp2'], 'chance_level': ['pct2']}
FORBIDDEN_TEXT = (
    ('a private path', re.compile(r'/(?:Volumes|Users|home|mnt|media|private|tmp|srv|root)/|(?:^|[\s(])~/', re.I)),
    ('a host or refused name', REFUSED_TEXT),
    ('a conference or submission word', re.compile(r'ICLR|OpenReview|NeurIPS|submission|conference|anonymous', re.I)),
    ('an internal arm', re.compile(r'C_SEX|\bD1\b', re.I)),
    ('wording for a one-input sex arm', re.compile(r'sex[\s_-]*(?:only|alone)', re.I)),
    ('wording the interpretation check forbids', re.compile(
        r'demographically matched|minimal medication|medication-free|drug-naive|replicated|independent confirmation'
        r'|beyond age and sex|confounding is removed|controlled for|never saw|\b259\b', re.I)),
    ('a ranking word', re.compile(r'\b(?:best|top|winners?|beats?|leads?|strongest|weakest|ranks?|ranked|ranking)\b'
                                  r'|outperform|superior', re.I)),
    ('a count of people under 10', re.compile(
        r'(?<![\d.,])[1-9] (?:people|persons|participants|patients|cases|controls|recordings)\b'
        r'|\b(?:one|two|three|four|five|six|seven|eight|nine) (?:people|persons|participants|patients|cases|controls'
        r'|recordings)\b', re.I)),
    ('workstation', re.compile(r'workstation', re.I)),
    ('a version label', re.compile(r'(?<![./\w-])v\d+\b')),
    ('an update word', re.compile(r'(?<![\w-])(?:updated?|added|newly)(?![\w.-])', re.I)),
    ('a month as a label', re.compile(r'\b(?:January|February|March|April|May|June|July|August|September|October'
                                      r'|November|December)\b')),
)


class AuditFailure(Exception):
    pass


def check(ok, message):
    if not ok:
        raise AuditFailure(message)


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def squash(text: str) -> str:
    return ' '.join(text.split())


# ---------------------------------------------------------------------------- the records, from their copies
def copy_bytes(ref, label):
    copy = PROJECT / ref['copy']
    check(copy.exists(), f'{label}: no read-only copy')
    check(copy.parent == INPUTS, f'{label}: the copy is outside this release’s inputs folder')
    check(not copy.stat().st_mode & (stat.S_IWUSR | stat.S_IWGRP | stat.S_IWOTH), f'{label}: the copy is writable')
    data = copy.read_bytes()
    check(digest(data) == ref['sha256'], f'{label}: the copy is not the pinned record')
    original = PROJECT / ref['path']
    if original.exists():
        check(digest(original.read_bytes()) == ref['sha256'], f'{label}: the record changed since it was pinned')
    return data


def page_text(raw: str) -> str:
    """The capture as text, read here: block elements become ' | ', every other tag a space, entities decoded."""
    raw = re.sub(r'(?is)<(script|style)\b.*?</\1>', ' ', raw)
    raw = re.sub(r'(?i)</?(?:p|h[1-6]|div|li|ul|ol|section|figcaption|figure|td|th|tr|table|br)\b[^>]*>', ' | ', raw)
    return squash(html.unescape(re.sub(r'<[^>]*>', ' ', raw)))


def records(manifest):
    r = manifest['records']
    docs = {}
    for k in ('audit', 'interpretationCheck', 'preExecutionCheck', 'protocol', 'seal', 'evidence', 'inputs',
              'zenodoCapture'):
        docs[k] = json.loads(copy_bytes(r[k], k))
    docs['capture'] = page_text(copy_bytes(r['descriptorCapture'], 'descriptorCapture').decode('utf-8'))
    check(set(r) == set(docs) - {'capture'} | {'descriptorCapture'}, 'the manifest pins another set of records')
    agg = manifest['pinned_only']['aggregate']
    check('copy' not in agg, 'the aggregate has a copy')
    for f in INPUTS.iterdir():
        check('aggregate' not in f.name and digest(f.read_bytes()) != agg['sha256'], 'a copy of the aggregate exists')
    original = PROJECT / agg['path']
    if original.exists():
        check(digest(original.read_bytes()) == agg['sha256'], 'the aggregate changed since it was pinned')
    for k, ref in manifest['published'].items():
        data = (PROJECT / ref['path']).read_bytes()
        check(digest(data) == ref['sha256'], f'{ref["path"]} is not the pinned released file')
        docs[k] = json.loads(data)
    neutral = json.loads((PROJECT / manifest['owner_decisions']['path']).read_bytes())['decisions']
    check(sorted(manifest['owner_decisions']['quoted']) == ['D38', 'D45', 'D46', 'D52'], 'quoted decisions')
    for k, text in manifest['owner_decisions']['quoted'].items():
        check(neutral.get(k) == text, f'owner decision {k} is not the neutral copy’s text')
    check('after #iesseeg' in neutral['D52'] and 'outside every leaderboard' in neutral['D52'], 'D52 placement')
    return docs


# ---------------------------------------------------------------------------- printed strings, in Fractions
def exact12(x: float) -> Fraction:
    with localcontext() as ctx:
        ctx.prec = 80
        return Fraction(Decimal(x).quantize(Decimal('1e-12'), rounding=ROUND_HALF_EVEN))


def digits(n: int, places: int) -> str:
    s = str(n).rjust(places + 1, '0')
    return s[:-places] + '.' + s[-places:] if places else s


def site_string(x: float, fmt: str) -> str:
    """What formatFig prints: IEEE scaling of the stored double, then toFixed on its exact binary value (half up on the
    magnitude); the signed formats print '+' or '−' from the raw value and nothing at zero."""
    places, scale, style, suffix = FORMAT[fmt]
    y = x * 100.0 if scale == 100 else x
    n = math.floor(abs(Fraction(y)) * 10 ** places + Fraction(1, 2))
    if style == 'js':
        return ('-' if y < 0 else '') + digits(n, places) + suffix
    return ('' if x == 0 else '+' if x > 0 else MINUS) + digits(n, places) + suffix


def rule_string(x: float, fmt: str) -> str:
    """The exact value (the double snapped to 12 decimals) rounded half away from zero."""
    places, scale, style, suffix = FORMAT[fmt]
    v = exact12(x) * scale
    q = abs(v) * 10 ** places
    n = math.floor(q)
    if q - n >= Fraction(1, 2):
        n += 1
    if style == 'js':
        return ('-' if v < 0 else '') + digits(n, places) + suffix
    return ('' if v == 0 else '+' if v > 0 else MINUS) + digits(n, places) + suffix


def is_half(x: float, fmt: str) -> bool:
    places, scale = FORMAT[fmt][0], FORMAT[fmt][1]
    v = Fraction(x) * scale * 10 ** places
    near = v - math.floor(v)
    return abs(near - Fraction(1, 2)) <= NEAR * scale * 10 ** places


class Strings:
    def __init__(self):
        self.count, self.halves = 0, []

    def leaf(self, x, kind, where):
        check(isinstance(x, float) and math.isfinite(x), f'{where}: not a stored double')
        for fmt in PRINTED[kind]:
            a, b = site_string(x, fmt), rule_string(x, fmt)
            check(a == b, f'{where} {fmt}: formatFig prints {a!r}, the rule gives {b!r}')
            self.count += 1
            if is_half(x, fmt):
                self.halves.append({'value': x, 'fmt': fmt, 'prints': a})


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


def expected(payload, manifest, manifest_bytes, docs, rnd):
    au, chk, pre, p, seal, ev, inp, zen = (docs['audit'], docs['interpretationCheck'], docs['preExecutionCheck'],
                                           docs['protocol'], docs['seal'], docs['evidence'], docs['inputs'],
                                           docs['zenodoCapture'])
    rec, agg_sha = manifest['records'], manifest['pinned_only']['aggregate']['sha256']
    E, how = {}, {}

    def put(path, value, kind='copied'):
        E[path] = value
        how[path] = kind

    # ---- identity, status and order of work
    check((payload['schema_version'], payload['release_id'], payload['generated_at'])
          == ('bci-report-clinical-aseeg-update-v1', 'clinical-aseeg-update-20261106', manifest['release_date']),
          'identity')
    by_id = {c['id']: c for c in au['checks']}
    check(au['verdict'] == 'PASS' and not au['failed_checks']
          and all(c['result'] in ('PASS', 'NOTE') for c in au['checks']), 'the study audit did not pass')
    check(au['binding']['aggregate_json_sha256_as_audited'] == agg_sha
          and chk['bound_records']['aggregate.json'] == agg_sha, 'the audit and the check bind another aggregate')
    check(chk['bound_records']['audit.json'] == rec['audit']['sha256'] and chk['pass'] is True
          and chk['holds_publication']['on_results'] == 'none' and pre['pass'] is True, 'the checks did not pass')
    check(payload['status'] == 'aggregate_preview', 'status')
    t = lambda s: s.replace('Z', '+00:00')
    check(t(pre['reviewed_at']) < seal['created_at'] < au['audited_at'] < t(chk['reviewed_at']), 'order of work')
    prov = payload['provenance']
    check(prov['manifest_sha256'] == digest(manifest_bytes), 'the served file names another manifest')
    want = {'audit': 'audit', 'interpretation_check': 'interpretationCheck', 'pre_execution_check': 'preExecutionCheck',
            'protocol': 'protocol', 'seal': 'seal', 'rights_record': 'evidence', 'inputs': 'inputs',
            'descriptor_capture': 'descriptorCapture', 'zenodo_capture': 'zenodoCapture'}
    check(prov['sources'] == {**{k: rec[v]['sha256'] for k, v in want.items()}, 'aggregate': agg_sha}, 'record hashes')
    check(prov['released_files_unchanged'] == ['clinical-update.json', 'open-register-20261028.json'], 'released files')

    # ---- placement (D52) and counts
    pl = payload['placement']
    check((pl['page'], pl['section'], pl['after'], pl['subsections']) == (
        '/topics/clinical-groups/', 'aseeg', 'iesseeg', ['aseeg-eyes-closed', 'aseeg-cbramod', 'aseeg-eyes-open']),
          'placement')
    for k in ('leaderboard', 'dataset_page'):
        put(f'$.placement.{k}', False, 'decision')
    put('$.counts.new_canonical_datasets', 0, 'decision')
    put('$.counts.new_dataset_pages', 0, 'decision')
    put('$.counts.new_model_identity', False, 'decision')
    put('$.medical_disclaimer', True, 'decision')
    check(payload['medical_disclaimer_wording'] == {'file': 'clinical-update.json', 'field': 'medical_disclaimer'}
          and 'Not a diagnosis' in docs['clinicalUpdate']['medical_disclaimer'], 'the disclaimer by reference')
    put('$.display.auroc_interval_printed', False, 'decision')
    check(payload['display']['formats'] == PRINTED, 'the printed formats')

    # ---- cohorts: the audit's own recount
    counts = by_id['C1-cohorts']['counts']
    for cond, key in (('EC', 'eyes_closed'), ('EO', 'eyes_open')):
        for k in ('people', 'cases', 'controls'):
            n = counts[cond][k]
            check(isinstance(n, int) and n >= 10, f'{cond} {k}: a count under 10')
            put(f'$.cohorts.{key}.{k}', n)
        check(counts[cond]['people'] == counts[cond]['cases'] + counts[cond]['controls'], f'{cond}: counts')
    put('$.cohorts.eyes_closed.primary', True, 'decision')
    check('subset of the EC people' in by_id['B2-id-to-file']['what'], 'eyes-open people')
    put('$.cohorts.eyes_open.same_people_as_eyes_closed', True, 'recomputed')

    # ---- method figures from the runner contract, with this audit's own arithmetic
    rc = p['runner_contract']
    fs, sp = rc['fs'], rc['spectral']
    put('$.signals.channels', rc['channels'])
    check('no channel labels in the files' in p['data']['released_signal'], 'channel labels')
    put('$.signals.channel_labels', False, 'recomputed')
    put('$.signals.sampling_hz', fs)
    put('$.signals.seconds_analysed', rc['analysis_samples'] // fs, 'recomputed')
    put('$.features.windows', sp['windows'])
    put('$.features.window_s', sp['window_samples'] // fs, 'recomputed')
    put('$.features.welch_segment_s', sp['nperseg'] // fs, 'recomputed')
    put('$.features.overlap', sp['noverlap'] / sp['nperseg'], 'recomputed')
    put('$.features.resolution_hz', fs / sp['nfft'], 'recomputed')
    for i, b in enumerate(rc['bands_hz']):
        put(f'$.features.bands_hz[{i}][0]', b[0])
        put(f'$.features.bands_hz[{i}][1]', b[1])
    put('$.features.features_per_person', rc['channels'] * len(rc['bands_hz']), 'recomputed')
    put('$.probe.C', rc['logistic_regression']['C'])
    put('$.probe.threshold', rc['threshold'])
    check('no tuning' in p['methods']['head'], 'tuning')
    put('$.probe.tuning', False, 'recomputed')
    put('$.split.folds', rc['folds'])
    put('$.split.split_seeds', len(rc['split_seeds']), 'recomputed')
    put('$.uncertainty.draws', rc['bootstrap_draws'])
    check(p['uncertainty']['interval'] == '2.5th and 97.5th percentiles', 'interval level')
    put('$.uncertainty.level', 0.95, 'recomputed')
    cav = p['uncertainty']['caveat']
    check(cav.startswith('descriptive') and 'ignores the dependence' in cav and 'no multiplicity correction' in cav,
          'uncertainty caveat')
    put('$.uncertainty.descriptive', True, 'recomputed')
    put('$.uncertainty.ignores_fold_overlap', True, 'recomputed')
    put('$.uncertainty.multiplicity_correction', False, 'recomputed')
    check(re.search(r'\bchance 0\.5\b', p['metrics']['primary']) and by_id['E3-chance']['result'] == 'PASS', 'chance')
    put('$.chance_level', 0.5, 'recomputed')
    rnd.leaf(payload['chance_level'], 'chance_level', 'chance_level')

    # ---- arms (the audit's recomputed values; the internal arm absent by name)
    contract_arms = [a for a in rc['arms'] if a != 'C_SEX']
    check(contract_arms == ARMS and 'C_SEX' in rc['arms'], 'arm set')
    rcv = au['recomputed_cohort_values']
    check(list(rcv['arms']) == ARMS and list(rcv['contrasts']) == CONTRASTS, 'the audit’s arm and contrast sets')
    check([a['id'] for a in payload['arms']] == ARMS, 'arm order')
    for i, (a, arm) in enumerate(zip(payload['arms'], ARMS)):
        v, d = rcv['arms'][arm], rc['arms'][arm]
        base = f'$.arms[{i}]'
        check(a['role'] == d['role'] and a['block'] == ('cbramod' if arm == 'F_CBRAMOD' else
                                                         {'EC': 'eyes_closed', 'EO': 'eyes_open'}[d['condition']]),
              f'{arm}: role or block')
        put(f'{base}.eeg_input', arm not in NO_EEG, 'recomputed')
        check(d['eeg'] is (arm not in NO_EEG), f'{arm}: eeg flag')
        put(f'{base}.excluded_from_model_comparisons', arm in NO_EEG, 'recomputed')
        cond = d['condition']
        for k in ('people', 'cases', 'controls'):
            check(v[k] == counts[cond][k], f'{arm}: {k}')
            put(f'{base}.{k}', v[k])
        for k in ('balanced_accuracy', 'auroc', 'macro_f1'):
            put(f'{base}.{k}', v[k])
            rnd.leaf(a[k], k, f'{arm}.{k}')
        for k in ('balanced_accuracy_interval_95', 'auroc_interval_95'):
            lo, hi = v[k]
            check(lo <= v[k.replace('_interval_95', '')] <= hi, f'{arm}: value outside its interval')
            put(f'{base}.{k}[0]', lo)
            put(f'{base}.{k}[1]', hi)
            rnd.leaf(a[k][0], k, f'{arm}.{k}[0]')
            rnd.leaf(a[k][1], k, f'{arm}.{k}[1]')
        put(f'{base}.balanced_accuracy_interval_above_chance', v['balanced_accuracy_interval_95'][0] > 0.5, 'recomputed')
        check(a['label'] and a['inputs'] and 'sex only' not in a['label'].lower(), f'{arm}: label')

    # ---- contrasts
    defs = {c['id']: c for c in p['contrasts']}
    check(list(defs) == CONTRASTS + ['D1'], 'contrast set')
    check([c['id'] for c in payload['contrasts']] == CONTRASTS, 'contrast order')
    ba = {arm: rcv['arms'][arm]['balanced_accuracy'] for arm in ARMS}
    for i, (c, cid) in enumerate(zip(payload['contrasts'], CONTRASTS)):
        v, d = rcv['contrasts'][cid], defs[cid]
        base = f'$.contrasts[{i}]'
        b = 'chance' if d['b'] == 'chance 0.5' else d['b']
        check((c['role'], c['a'], c['b'], c['metric']) == (d['role'], d['a'], b, 'balanced_accuracy'), f'{cid}: definition')
        check(abs(v['difference'] - (ba[d['a']] - (0.5 if b == 'chance' else ba[b]))) <= 1e-12, f'{cid}: difference')
        put(f'{base}.difference', v['difference'])
        lo, hi = v['interval_95']
        put(f'{base}.interval_95[0]', lo)
        put(f'{base}.interval_95[1]', hi)
        excl = lo > 0 or hi < 0
        put(f'{base}.interval_excludes_zero', excl, 'recomputed')
        check(('lies above zero' in c['reading']) == (lo > 0) and (excl or 'includes zero' in c['reading']),
              f'{cid}: reading against its interval')
        check(chk['readings'][cid]['confirmed'] is True, f'{cid}: not confirmed')
        rnd.leaf(c['difference'], 'difference', f'{cid}.difference')
        rnd.leaf(c['interval_95'][0], 'interval_95', f'{cid}.interval_95[0]')
        rnd.leaf(c['interval_95'][1], 'interval_95', f'{cid}.interval_95[1]')
    check([c['id'] for c in payload['contrasts'] if c['interval_excludes_zero']] == ['S2'], 'only S2 excludes zero')
    p1 = payload['contrasts'][0]
    check(p1['role'] == 'primary' and site_string(p1['difference'], 'pp2') == '−0.05 pp', 'P1 prints −0.05 pp')
    kt = manifest['rounding']['known_ties']
    check(len(kt) == 1 and kt[0]['value'] == p1['difference'] and kt[0]['prints'] == '−0.05 pp' and kt[0]['half'] is False,
          'the manifest’s known tie')

    # ---- CBraMod
    w = [x for x in inp['reference_code_read_only'] if x['path'].endswith('cbramod-pretrained_weights.pth')]
    check(len(w) == 1 and payload['cbramod']['checkpoint_sha256'] == w[0]['sha256'], 'checkpoint')
    m = re.search(r'; ([\d,]+) parameters;', p['methods']['frozen_encoder']['model'])
    put('$.cbramod.parameters', int(m[1].replace(',', '')), 'recomputed')
    put('$.cbramod.frozen', True, 'recomputed')
    put('$.cbramod.redistributed', False, 'decision')
    check('predates' in p['methods']['frozen_encoder']['exposure'] and 'TUEG' in p['methods']['frozen_encoder']['exposure'],
          'exposure')
    put('$.cbramod.checkpoint_predates_dataset', True, 'recomputed')
    check(chk['frozen_encoder_line']['decision'] == 'approved', 'frozen-encoder line')
    put('$.cbramod.contract_line.approved', True, 'recomputed')
    row = next(e for e in docs['openRegister20261028']['entries'] if e['id'] == 'r-model-cbramod')
    arxiv = row['urls']['paper'].rsplit('/', 1)[1]
    cb = payload['cbramod']
    check((cb['paper'], cb['paper_url'], cb['code_licence'], cb['weights_licence'], cb['pretraining_corpus_stated'])
          == (f'Wang et al., arXiv {arxiv}', row['urls']['paper'], row['terms_by_part']['code']['value'],
              f'{row["terms_by_part"]["weights"]["value"]} (official model card)', 'TUEG'), 'CBraMod terms and paper')
    check(len(cb['contract_line']['items']) == 5, 'five contract items')

    # ---- audit and bridges
    diffs = [by_id['E1-point-metrics']['max_abs_difference_sealed_oof'], by_id['E1-point-metrics']['max_abs_difference_refit'],
             by_id['F1-arm-intervals']['max_abs_difference'], by_id['F2-contrasts']['max_abs_difference_point'],
             by_id['F2-contrasts']['max_abs_difference_interval']]
    put('$.audit.max_metric_difference', max(diffs), 'recomputed')
    check(max(diffs) < 3.4e-16, 'the 3.3e-16 bound')
    check(payload['audit']['status'] == 'pass' and payload['audit']['what'].endswith('with zero difference.')
          and by_id['C3-spectral-features']['max_abs_difference_hand_welch'] == {'EC': 0.0, 'EO': 0.0}
          and by_id['H2-cbramod-embeddings']['max_abs_difference_all_101'] == 0.0
          and set(by_id['D4-refit-probabilities']['max_abs_difference_by_arm'].values()) == {0.0}, 'zero difference')
    cp = p['bridges']['code_parity_ds004584']['result']
    put('$.bridges.spectral_rule_code_parity_max_difference',
        max(cp[k] for k in cp if k.endswith('max_abs_difference')), 'recomputed')
    em = p['bridges']['eegmat_cbramod']['result']
    put('$.bridges.published_eegmat_cbramod_cell_reproduced',
        em['pass'] is True and em['published_balanced_accuracy'] == em['reproduced_balanced_accuracy'], 'recomputed')

    # ---- dataset, quotes, ethics, rights
    ds = payload['dataset']
    put('$.dataset.redistributed', False, 'decision')
    put('$.rights.redistributed', False, 'decision')
    md = zen['metadata']
    check((ds['doi'], ds['url'], ds['record'], ds['version'], ds['licence'])
          == (zen['doi'], zen['doi_url'], f'Zenodo {zen["recid"]}',
              f'{md["version"]}, {md["publication_date"]}, record revision {zen["revision"]}', 'CC BY 4.0')
          and md['license']['id'] == 'cc-by-4.0', 'the Zenodo record')
    files = inp['approved_downloads_used'][0]['files']
    check(ds['files'] == [{'name': n, 'sha256': files[n]['sha256']} for n in ('EC.rar', 'EO.rar')], 'archive hashes')
    caps = ev['captures']
    check(ds['zenodo_capture_sha256'] == caps['zenodo']['capture_sha256'] == rec['zenodoCapture']['sha256']
          and ds['descriptor']['capture_sha256'] == caps['paper']['capture_sha256'] == rec['descriptorCapture']['sha256']
          and ds['descriptor']['doi'] == caps['paper']['doi'], 'capture hashes')
    quotes = {q['id']: q['quote'] for q in ev['quotes']}
    pairs = {'source_quote': quotes['site'], 'retrospective_quote': quotes['retrospective'],
             'controls_quote': quotes['controls_source'], 'sex_imbalance_quote': quotes['sex_imbalance']}
    es = ds['ethics_as_stated']
    for k, q in pairs.items():
        check(ds[k] == q, f'{k}: not the captured quote')
    check((es['quote'], es['consent_quote'], es['minors_quote']) == (quotes['ethics'], quotes['consent_sharing'],
                                                                     quotes['consent_minors']), 'ethics quotes')
    cap = docs['capture']
    for q in list(pairs.values()) + [es['quote'], es['consent_quote'], es['minors_quote'], es.get('body_quote', '')]:
        if q:
            check(len(q.split()) < 25 and squash(q) in cap, f'a quote is 25 words or more, or not in the capture: {q[:40]}')
    check(f'ethics code number {es["code"]} ' in es['quote'] and es['code'] in p['data']['ethics_and_consent'],
          'the ethics code')
    body = p['data']['ethics_and_consent'].split(', ethics code', 1)[0]
    sentence = re.search(r'(?<=[.!?|] )[A-Z][^.!?|]*' + re.escape(body) + r'[^.!?|]*\.', cap)
    named = bool(sentence and len(sentence[0].split()) < 25 and 'approved' in sentence[0])
    put('$.dataset.ethics_as_stated.body_named', named, 'recomputed')
    check(manifest['ethics_body']['named'] is named, 'the manifest records another ethics-body finding')
    if named:
        check(es['body'] == body and sentence[0].startswith(es['body_quote']) and body in es['body_quote'], 'the body')
        check(body in payload['rights']['privacyReview'] and es['code'] in payload['rights']['privacyReview'], 'privacy')
    names = []
    for c in md['creators']:
        surname, given = c['name'].split(', ', 1)
        names.append(f'{surname} {given[0]}')
    dm = re.fullmatch(r'(.+), doi:(.+)', p['data']['descriptor'])
    att = (', '.join(names) + f'. {md["title"].split(",")[0]}. Zenodo, doi:{zen["doi"]} ({md["version"]}, '
           f'{md["publication_date"]}), CC BY 4.0. Data descriptor: {dm[1]}, doi:{dm[2]}. Modifications: the first '
           f'{rc["analysis_samples"] // fs} s of each released recording read as released; log relative band power and '
           'frozen CBraMod features; cohort-level scores only. Derived analysis by BCI Report; not endorsed by the authors.')
    check(payload['rights']['attribution'] == att, 'the attribution, rebuilt here')
    check((payload['rights']['license'], payload['rights']['licenseUrl'], payload['rights']['source'])
          == ('CC BY 4.0', 'https://creativecommons.org/licenses/by/4.0/', zen['doi_url']), 'rights')

    # ---- what stays out
    text = json.dumps(payload, ensure_ascii=False)
    for s in strings(payload):
        for name, rx in FORBIDDEN_TEXT:
            if name == 'a ranking word' and s in pairs.values():
                continue
            check(not rx.search(s), f'{name} in the served file: {s[:60]!r}')
        check(not re.search(r'[㐀-鿿]', s), 'Han characters')
    for n in payload['not_published']:
        check(not re.search(r'C_SEX|\bD1\b|sex[\s_-]*(?:only|alone)', n, re.I), 'not_published names an internal arm')
    withheld = set()
    for m in re.finditer(r'\((\d+\.\d+) ± (\d+\.\d+) years\)', cap):
        withheld |= {m[1], m[2]}
    for m in re.finditer(r'average age: ([\d.]+) ± ([\d.]+) years; age range: (\d+)–(\d+) years; \d+ females, '
                         r'representing ([\d.]+)%', cap):
        withheld |= {m[1], m[2], f'{m[3]}–{m[4]}', m[5]}
    check(len(withheld) >= 8, 'the descriptor’s demographic figures were not found')
    for s in withheld:
        if '.' in s or '–' in s:
            check(not re.search(r'(?<![\d.])' + re.escape(s) + r'(?!\d)', text), 'a per-group demographic figure')
    for path, v in flatten(payload).items():
        if path.rsplit('.', 1)[-1] in ('people', 'cases', 'controls'):
            check(isinstance(v, int) and v >= 10, f'{path}: a count of people under 10')
    return E, how


def audit():
    data = SERVED[0].read_bytes()
    for other in SERVED[1:]:
        check(other.read_bytes() == data, 'the two served copies differ')
    payload = json.loads(data)
    manifest_bytes = MANIFEST.read_bytes()
    manifest = json.loads(manifest_bytes)
    check(manifest['release_id'] == payload['release_id'], 'the manifest names another release')
    docs = records(manifest)
    rnd = Strings()
    E, how = expected(payload, manifest, manifest_bytes, docs, rnd)
    got = flatten(payload)
    missing, extra = sorted(set(E) - set(got)), sorted(set(got) - set(E))
    check(not missing, f'expected figures missing from the served file: {missing[:5]}')
    check(not extra, f'figures in the served file with no expected value: {extra[:5]}')
    for k in E:
        check(same(E[k], got[k]), f'{k}: {got[k]!r} where {E[k]!r} is expected')
    r = payload['rounding']
    check(set(r) == {'rule', 'helper_sha256', 'ties'}
          and r['rule'] == 'exact value rounded half away from zero at the printed precision'
          and r['helper_sha256'] == digest(HELPER.read_bytes()), 'the rounding block')
    check(r['ties'] == rnd.halves == [], 'rounding.ties are not exactly the halves found here (none)')
    copied = sum(1 for k in E if how[k] == 'copied')
    return {
        'status': 'pass',
        'release_id': payload['release_id'],
        'export_sha256': digest(data),
        'manifest_sha256': digest(manifest_bytes),
        'auditor': 'pipeline/publication/audit_clinical_aseeg_export.py',
        'independence': ('A separate program from the export, importing nothing from it or from the rounding helper. It '
                         'reads the served bytes, the release manifest and the read-only copies of the pinned records, '
                         'takes the arms and contrasts from the study audit’s recomputed values and the cohort counts '
                         'from its own recount, derives the method figures from the protocol’s runner contract with its '
                         'own arithmetic, rebuilds the attribution, finds every quote in the descriptor capture, and '
                         'recomputes every printed string with its own Fraction arithmetic.'),
        'figures_compared': len(E),
        'copied_from_records': copied,
        'recomputed': sum(1 for k in E if how[k] == 'recomputed'),
        'set_by_decision': sum(1 for k in E if how[k] == 'decision'),
        'printed_strings_recomputed': rnd.count,
        'ties': len(r['ties']),
        'arms': len(payload['arms']),
        'contrasts': len(payload['contrasts']),
        'internal_arms_checked_absent': ['C_SEX', 'D1'],
        'checks': [
            'the two served copies are byte-identical, and the served file names the manifest and the record hashes it was built from',
            'every record copy is read-only and is the pinned record; the aggregate has no copy and is only hashed; the published files are their pinned bytes',
            'the quoted owner decisions D38, D45, D46 and D52 are the neutral copy’s texts',
            'the status rests on the study audit’s verdict and the interpretation check’s pass, in the order of work the seal records',
            'every number, flag and null in the served file has an expected value derived here, type included, and every expected value is in the file',
            'the seven arms and six contrasts equal the study audit’s recomputed values; each difference follows from its arms, each zero flag and reading from its interval',
            'the cohort counts are the study audit’s own recount, each 10 or more',
            'every quote is under 25 words and found verbatim in the descriptor capture; the approving body is named because a sentence under 25 words there names it',
            'the attribution is rebuilt from the Zenodo capture and the protocol',
            'every printed string is recomputed by toFixed emulation and by the half-away rule, and they agree; no leaf is a half; P1 prints −0.05 pp',
            'no internal-arm name or wording, per-group demographic figure, count of people under 10, private path, host name, conference word, version label, update word or ranking word in the served file',
        ],
    }


def write_audit():
    result = audit()
    AUDIT.write_text(json.dumps(result, indent=2, ensure_ascii=False) + '\n')
    return result


if __name__ == '__main__':
    print(json.dumps(write_audit(), indent=2, ensure_ascii=False))
