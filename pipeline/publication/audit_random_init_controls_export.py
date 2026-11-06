"""Independent export audit of random-init-controls-update.json (release random-init-controls-update-20261106).

Its own code throughout: it imports nothing from export_random_init_controls_update.py or from site_rounding.py. From
the release manifest and the read-only record copies it names, it re-derives what the payload must hold and compares:

- the manifest: every pin against the original record and the copy (copies read-only, inside the inputs directory),
  the released files that keep their bytes, the comparator file, the C5 receipt, the quoted owner decisions against
  the neutral copy (the local round file's hash is informational and compared with nothing);
- the gates: numeric audit 48 of 48, the interpretation record a pass with no holds, the aggregate complete;
- the rows: values equal the aggregate (the one lower bound the numeric audit found to be exactly zero is 0), each
  pretrained value equal to the served foundation-models-update.json leaf and within 1e-9 of the CSV cell (G4), the
  difference equal to pretrained minus random and inside its interval, cohort sizes 10, 36 and 20;
- the readings (C1): its own exact-interval rule (bounds snapped to 12 decimals, the audited zero kept as zero), equal
  to the payload and to the interpretation record; 10 / 1 / 4 and 9 / 1 / 5; the readout-dependent cells; and the
  reading words of the results handoff's tables;
- every printed figure: the exact value rounded half away from zero at the print format (Fraction arithmetic),
  equal to what the site's formatFig prints (IEEE scaling, then toFixed on the exact binary value); the tie list is
  exactly the set of printed leaves that sit on a half; the fixed-readout strings at two decimals equal the results
  handoff's rounded reading copy;
- the strings and keys: no private path, host or user name, conference wording, Han characters, version label,
  update marker, ranking word, per-seed or per-person key, the aggregate's mechanical reading strings, or the role
  clause condition C2 drops; the thread rule (blocks_cca.REFUSED_TEXT) on every string.

    cd pipeline/publication && python3 audit_random_init_controls_export.py
"""
from __future__ import annotations

import csv
import hashlib
import json
import re
import stat
import sys
from decimal import ROUND_HALF_EVEN, ROUND_HALF_UP, Decimal, localcontext
from fractions import Fraction
from pathlib import Path

from ssvep_followups import blocks_cca

PROJECT = Path(__file__).resolve().parents[2]
REVIEW = PROJECT / 'research/publication_review_20261106'
MANIFEST = REVIEW / 'random-init-controls-release-manifest.json'
EXPORT_AUDIT = REVIEW / 'random-init-controls-export-audit.json'
PAYLOAD_NAME = 'random-init-controls-update.json'
OUTPUTS = (PROJECT / 'site/src/data' / PAYLOAD_NAME, PROJECT / 'site/public/data' / PAYLOAD_NAME)
ROUNDING_HELPER = PROJECT / 'pipeline/publication/site_rounding.py'
RELEASE_ID = 'random-init-controls-update-20261106'
SCHEMA = 'bci-report-random-init-controls-update-v1'
COMPARATOR_SHA256 = 'eaaaaccb2e8b70cacc85db71726d63de036c83c3d60b7b4a9097f9aafafad13a'
COPY_DIR = 'research/publication_review_20261106/inputs/random-init-controls/'
EXPECTED_PINS = {
    'protocol': '9ca83641', 'aggregate': 'd778e00d', 'numeric audit': 'c6f20d2f', 'interpretation record': 'ee9c59b1',
    'results handoff': '6a3e4155', 'seal': 'e9a47ddd', 'freeze': 'a5aa0f8f', 'inputs': '9ed199b8',
    'inputs run addendum': '48995305', 'smoke': '65b21682', 'pre-run protocol check': '4095215a',
    'run handoff': '54c22821',
}
ORDER_ENC = ['reve-large', 'steegformer-base', 'steegformer-large', 'singlem', 'eegmamba']
ORDER_PROTO = ['mi-rest', 'arithmetic-rest', 'sleep-scalp']
DISPLAY = {'reve-large': 'REVE Large', 'steegformer-base': 'ST-EEGFormer Base', 'steegformer-large': 'ST-EEGFormer Large',
           'singlem': 'SingLEM', 'eegmamba': 'EEGMamba'}
COHORT = {'mi-rest': 10, 'arithmetic-rest': 36, 'sleep-scalp': 20}
COMPARATOR_CELLS = [('singlem', 'mi-rest'), ('reve-large', 'arithmetic-rest'), ('steegformer-large', 'sleep-scalp')]
HANDOFF_WORD = {'above': 'pretrained higher', 'below': 'random higher', 'overlap': 'no difference shown'}
MINUS = '−'

# Formats the payload declares: (scale, decimals, sign style, suffix). Sign styles: 'js' toFixed's own '-';
# 'blank0' nothing for an exact zero, '+' above, '−' below, magnitude printed.
FMT = {
    'pct1': (100, 1, 'js', '%'), 'pct1raw': (1, 1, 'js', '%'),
    'pp2': (100, 2, 'blank0', ' pp'), 'ppr2': (1, 2, 'blank0', ' pp'),
    'sgn2': (100, 2, 'blank0', ''), 'sgr2': (1, 2, 'blank0', ''),
}

LOCAL_ROOTS = re.compile(r'/(?:Volumes|Users|home|mnt|media|private|tmp|srv|root|var|opt)/|(?:^|[\s(])~/', re.I)
HOST = re.compile(r'\btrx\w*|TRX50|hy-TRX|\bGal4\b|BCI_Arena|\btwu\b', re.I)
MACHINE_WORDS = re.compile(r'workstation|threadripper|\bRTX\b|ubuntu|\bmac\b|macbook|\bM5\b', re.I)
VENUE = re.compile(r'\bICLR\b|openreview|\bsubmission|\banonymous|\bunder review\b', re.I)
REVIEW_WORD = re.compile(r'\breview(?:s|ed|er|ers)?\b', re.I | re.ASCII)
HAN = re.compile(r'[㐀-鿿豈-﫿]')
UPDATE = re.compile(r'(?<![\w-])(?:updated?|added|newly)(?![\w.-])|\bsince \d', re.I)
RANKING = re.compile(r'\b(?:best|top|highest|lowest|winner|beats?|leads?|strongest|weakest|outperform\w*|largest|'
                     r'smallest|ranks?|ranked|ranking|superior)\b', re.I)
FORBIDDEN_TEXT = re.compile(r'\bv9\b|\bZUNA\b|eeg-fm-masking|the other eleven checkpoints|already carry random-init|'
                            r'random at or above|\(interval (?:above|below) zero\)|1\.5227|e-17', re.I)
FORBIDDEN_KEY = re.compile(r'seed_|_seed|^seeds$|^sd$|^std|^min|^max|range|median|(?:^|_)per_|prediction|feature|'
                           r'private|path|host|timing|(?<!window_)seconds|alpha|helped|harmed|subject|_utc|'
                           r'reading_flag|run_facts', re.I)
CONTRACT = ('schema_version', 'release_id', 'generated_at', 'status', 'release_record', 'not_published', 'provenance',
            'placement', 'rights', 'rounding')


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def load(path: Path):
    return json.loads(path.read_text())


# ------------------------------------------------------------------------------------------------ own rounding
def snapped(x) -> Fraction:
    """The exact value of a stored double: snapped to 12 decimals, half even."""
    if isinstance(x, int):
        return Fraction(x)
    with localcontext() as c:
        c.prec = 90
        return Fraction(Decimal(x).quantize(Decimal('1e-12'), rounding=ROUND_HALF_EVEN))


def rule_string(x, fmt: str) -> str:
    scale, places, sign, suffix = FMT[fmt]
    v = snapped(x) * scale
    q = abs(v) * 10 ** places
    n = q.numerator // q.denominator
    if q - n >= Fraction(1, 2):
        n += 1
    digits = str(n).rjust(places + 1, '0')
    body = f'{digits[:-places]}.{digits[-places:]}'
    if sign == 'js':
        return ('-' if v < 0 else '') + body + suffix
    return ('' if v == 0 else ('+' if v > 0 else MINUS)) + body + suffix


def site_string(x, fmt: str) -> str:
    scale, places, sign, suffix = FMT[fmt]
    y = float(x) * 100.0 if scale == 100 else float(x)
    with localcontext() as c:
        c.prec = 90
        mag = format(Decimal(abs(y)).quantize(Decimal(1).scaleb(-places), rounding=ROUND_HALF_UP), 'f')
    if sign == 'js':
        return ('-' if y < 0 else '') + mag + suffix
    return ('' if float(x) == 0 else ('+' if float(x) > 0 else MINUS)) + mag + suffix


def on_half(x, fmt: str) -> bool:
    scale, places, _, _ = FMT[fmt]
    q = abs(snapped(x) * scale) * 10 ** places
    return q - (q.numerator // q.denominator) == Fraction(1, 2)


def percent_of(x: float) -> float:
    """100 times the stored double, exactly, then 12 decimals half even: the percent blocks' definition."""
    with localcontext() as c:
        c.prec = 90
        return float((Decimal(x) * 100).quantize(Decimal('1e-12'), rounding=ROUND_HALF_EVEN))


def case_of(lo: Fraction, hi: Fraction) -> str:
    return 'above' if lo > 0 else ('below' if hi < 0 else 'overlap')


def two_dp(v: Fraction, signed: bool) -> str:
    """v (already in its printed unit) at two decimals, half away from zero, with '+' or '−' when signed."""
    q = abs(v) * 100
    n = q.numerator // q.denominator
    if q - n >= Fraction(1, 2):
        n += 1
    body = f'{n // 100}.{n % 100:02d}'
    if not signed:
        return body
    return ('+' if v > 0 else (MINUS if v < 0 else '')) + body


# ------------------------------------------------------------------------------------------------ helpers
def strings(obj, trail='$'):
    if isinstance(obj, dict):
        for k, v in obj.items():
            yield f'{trail}.<key>', str(k)
            yield from strings(v, f'{trail}.{k}')
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            yield from strings(v, f'{trail}[{i}]')
    elif isinstance(obj, str):
        yield trail, obj


def key_names(obj):
    if isinstance(obj, dict):
        for k, v in obj.items():
            yield k
            yield from key_names(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from key_names(v)


def handoff_tables(md: str) -> dict:
    """{('R1'|'R2'|'copy', encoder name, protocol id): cells} from the handoff's §3.1, §3.2 and §3.4 tables."""
    out, section = {}, None
    for line in md.splitlines():
        if line.startswith('### 3.1'):
            section = 'R1'
        elif line.startswith('### 3.2'):
            section = 'R2'
        elif line.startswith('### 3.4'):
            section = 'copy'
        elif line.startswith('## ') or line.startswith('### 3.3'):
            section = None
        if section and line.startswith('| ') and not line.startswith('| Encoder') and not line.startswith('|---'):
            cells = [c.strip() for c in line.strip().strip('|').split('|')]
            out[(section, cells[0], cells[1].split(' ')[0])] = cells
    return out


# ------------------------------------------------------------------------------------------------ the audit
def run() -> dict:
    checks = []

    def check(cid, what, ok, detail=''):
        checks.append({'id': cid, 'what': what, 'result': 'pass' if ok else 'fail', **({'detail': detail} if detail else {})})

    manifest_bytes = MANIFEST.read_bytes()
    man = json.loads(manifest_bytes)
    datas = [p.read_bytes() for p in OUTPUTS]
    pay = json.loads(datas[0])

    # A01 manifest pins, copies and originals
    problems = []
    if man.get('release_id') != RELEASE_ID or man.get('schema_version') != SCHEMA or man.get('freeze_date') != '2026-11-06':
        problems.append('release, schema or date')
    labels = {r['label']: r for r in man['records']}
    for label, prefix in EXPECTED_PINS.items():
        if label not in labels or not labels[label]['sha256'].startswith(prefix):
            problems.append(f'{label} pin')
    copies = {}
    entries = [(r['label'], r['path'], r['sha256'], r['copy']) for r in man['records']]
    entries += [(k, e['path'], e['sha256'], e['copy']) for k, e in man['evidence'].items()]
    for label, path, pin, copy in entries:
        if sha((PROJECT / path).read_bytes()) != pin:
            problems.append(f'{label}: original')
        if copy:
            c = PROJECT / copy
            if not copy.startswith(COPY_DIR) or not c.is_file():
                problems.append(f'{label}: copy location')
                continue
            if c.stat().st_mode & (stat.S_IWUSR | stat.S_IWGRP | stat.S_IWOTH):
                problems.append(f'{label}: copy writable')
            if sha(c.read_bytes()) != pin:
                problems.append(f'{label}: copy hash')
            copies[label] = c
    read = {r['label'] for r in man['records'] if r['copy']}
    if read != {'protocol', 'aggregate', 'numeric audit', 'interpretation record', 'results handoff'}:
        problems.append(f'records read: {sorted(read)}')
    check('A01', 'every record pin equals its original; each record read has a read-only copy inside the inputs '
                 'directory with the same hash; pinned-only records are hashed in place', not problems, '; '.join(problems))

    proto = load(copies['protocol'])
    agg = load(copies['aggregate'])
    num = load(copies['numeric audit'])
    interp = load(copies['interpretation record'])
    handoff = copies['results handoff'].read_text()
    receipt = load(copies['c5_receipt'])

    # A02 the payload files
    ok = datas[0] == datas[1] and all(k in pay for k in CONTRACT) and pay['schema_version'] == SCHEMA \
        and pay['release_id'] == RELEASE_ID and pay['generated_at'] == '2026-11-06' \
        and datas[0].endswith(b'\n') and json.dumps(pay, indent=2, ensure_ascii=False).encode() + b'\n' == datas[0]
    check('A02', 'the two served copies are byte-identical, carry the contract fields and the release ids', ok)

    # A03 provenance
    prov = pay['provenance']
    pins = {r['label']: r['sha256'] for r in man['records']}
    ok = prov['manifest_sha256'] == sha(manifest_bytes) and prov['records_sha256'] == {
        'protocol': pins['protocol'], 'freeze': pins['freeze'], 'aggregate': pins['aggregate'],
        'numeric_audit': pins['numeric audit'], 'interpretation': pins['interpretation record'],
        'results_handoff': pins['results handoff'], 'seal': pins['seal']} \
        and prov['c5_receipt_sha256'] == man['evidence']['c5_receipt']['sha256'] \
        and prov['comparator'] == {'file': 'foundation-models-update.json', 'sha256': COMPARATOR_SHA256} \
        and set(prov['released_files_unchanged']) == {Path(p).name for p in man['released_files_unchanged']}
    check('A03', 'provenance names the manifest, the record pins, the C5 receipt and the comparator by hash', ok)

    # A04 gates
    g = agg['gates']
    ok = num['pass'] is True and num['counts'] == {'checks': 48, 'passed': 48, 'failed': 0, 'failed_ids': []} \
        and num['audited_records']['aggregate.json'] == pins['aggregate'] \
        and interp['pass'] is True and interp['holds'] == [] and agg['status'] == 'complete' and agg['not_run'] == [] \
        and g['B0']['pass'] and g['B3']['pass'] and g['B4']['pass'] and len(g['B1_B2']) == 15 \
        and all(x['pass'] for x in g['B1_B2'].values()) and pay['gates'] == {
            'B0': 'pass', 'B1_B2': '15 of 15 pass', 'B3': 'pass', 'B4': 'pass'} \
        and pay['audits']['numeric'] == {'checks': 48, 'passed': 48}
    check('A04', 'numeric audit 48 of 48, the interpretation record a pass with no holds, the aggregate complete and '
                 'every gate passed', ok)

    # A05 rows against the aggregate and the published cells
    fm_path = PROJECT / man['comparator']['file']
    fm_bytes = fm_path.read_bytes()
    v9 = json.loads(fm_bytes)['results']['foundation-models-v9']
    leaf = {(c['model'], c['protocol']): c for c in v9['frozen_probe']}
    csvcell = {}
    for p in v9['protocols']:
        if p['id'] in ORDER_PROTO:
            for row in csv.DictReader((PROJECT / 'site/public/data' / p['file']).read_text().splitlines()):
                csvcell[(row['model_id'], p['id'])] = float(row['primary_percent'])
    problems = []
    order = [(e, p) for p in ORDER_PROTO for e in ORDER_ENC]
    zero_decided = 'exactly 0' in num['decisions']['flag_1_R2_boundary_eegmamba_arithmetic_rest']['finding']
    for key, ro, agg_key in (('contrasts', 'fixed', 'contrasts_R1'), ('sensitivity', 'selected', 'contrasts_R2_sensitivity')):
        rows, src = pay[key], agg[agg_key]
        if [(r['encoder'], r['protocol']) for r in rows] != order or len(src) != 15:
            problems.append(f'{key}: order')
            continue
        for i, (r, a) in enumerate(zip(rows, src)):
            lo, hi = a['paired_participant_bootstrap_95']
            zero = ro == 'selected' and (r['encoder'], r['protocol']) == ('eegmamba', 'arithmetic-rest')
            want_lo = 0.0 if zero else lo
            if zero and not (zero_decided and abs(lo) < 1e-15 and r['interval_95'][0] == 0.0):
                problems.append(f'{key}[{i}]: the audited zero bound')
            if (r['readout'], r['people'], r['pretrained'], r['random_mean'], r['difference'], r['interval_95']) != \
                    (ro, a['people'], a['pretrained_balanced_accuracy'], a['random_seed_averaged_balanced_accuracy'],
                     a['difference'], [want_lo, hi]):
                problems.append(f'{key}[{i}]: values')
            if r['people'] != COHORT[r['protocol']]:
                problems.append(f'{key}[{i}]: cohort')
            if abs(r['pretrained'] - r['random_mean'] - r['difference']) > 1e-12 or not want_lo <= r['difference'] <= hi:
                problems.append(f'{key}[{i}]: difference')
            if ro == 'fixed':
                c = leaf[(r['encoder'], r['protocol'])]
                if not (r['pretrained'] == c['balanced_accuracy'] and abs(100 * r['pretrained'] - csvcell[(r['encoder'], r['protocol'])]) < 1e-9):
                    problems.append(f'{key}[{i}]: published cell')
            pc = r['percent']
            for name, v in (('pretrained', r['pretrained']), ('random_mean', r['random_mean']), ('difference', r['difference'])):
                if pc[name] != percent_of(v):
                    problems.append(f'{key}[{i}]: percent {name}')
            if pc['interval_95'] != [percent_of(x) for x in r['interval_95']]:
                problems.append(f'{key}[{i}]: percent interval')
    check('A05', 'thirty rows in the fixed protocol and family order equal the aggregate; fixed-readout pretrained '
                 'values equal the served frozen-probe leaves and the CSV cells; differences equal pretrained minus '
                 'random and lie inside their intervals; percent blocks are 100 times the value', not problems,
          '; '.join(problems))

    # A06 G4 comparator cells
    by = {(r['encoder'], r['protocol']): r for r in pay['contrasts']}
    ok = sha(fm_bytes) == COMPARATOR_SHA256 and all(by[c]['pretrained'] == leaf[c]['balanced_accuracy'] for c in COMPARATOR_CELLS) \
        and [(c['model'], c['protocol']) for c in man['comparator']['cells']] == COMPARATOR_CELLS
    check('A06', 'the three comparator cells (SingLEM motor imagery, REVE Large arithmetic, ST-EEGFormer Large sleep) '
                 'equal the served foundation-models-update.json leaves exactly', ok)

    # A07 readings
    problems = []
    rr = {c: re.search(r'"([^"]+)"', proto['reading_rules'][c]).group(1).replace('initialisation', 'initialization')
          for c in ('above', 'below', 'overlap')}
    tally = {}
    for key, ro, ikey in (('contrasts', 'fixed', 'R1'), ('sensitivity', 'selected', 'R2_sensitivity')):
        irows = interp['results_full_precision'][ikey]
        t = {'above': 0, 'below': 0, 'overlap': 0}
        for i, (r, ir) in enumerate(zip(pay[key], irows)):
            own = case_of(snapped(r['interval_95'][0]), snapped(r['interval_95'][1]))
            if not (own == r['reading_case'] == ir['reading_rule_case']) or r['reading'] != rr[own]:
                problems.append(f'{key}[{i}]: reading')
            word = handoff_tables(handoff).get((ro == 'fixed' and 'R1' or 'R2', DISPLAY[r['encoder']], r['protocol']))
            if not word or word[-2 if ro == 'fixed' else -1] != HANDOFF_WORD[own]:
                problems.append(f'{key}[{i}]: handoff reading word')
            t[own] += 1
        tally[ro] = t
    if tally != {'fixed': {'above': 10, 'below': 1, 'overlap': 4}, 'selected': {'above': 9, 'below': 1, 'overlap': 5}} \
            or pay['readings']['tally'] != tally:
        problems.append(f'tally {tally}')
    dep = [(a['encoder'], a['protocol'], a['reading_case'], b['reading_case'])
           for a, b in zip(pay['contrasts'], pay['sensitivity']) if a['reading_case'] != b['reading_case']]
    if [tuple(d.values()) for d in pay['readings']['readout_dependent']] != dep or len(dep) != 3:
        problems.append('readout-dependent cells')
    if {c: pay['design']['reading_rules'][c]['phrase'] for c in rr} != rr:
        problems.append('reading rules')
    check('A07', 'each reading follows its exact interval (the audited zero bound included), equals the '
                 'interpretation record and the results handoff; fixed readout 10 / 1 / 4, train-selected 9 / 1 / 5; '
                 'three readout-dependent cells', not problems, '; '.join(problems))

    # A08 roles (C2)
    roles = {(c['encoder'], c['protocol']): c['role'] for c in proto['contrasts']['cells']}
    rule = pay['design']['roles']['rule']
    ok = all(r['role'] == roles[(r['encoder'], r['protocol'])] for r in pay['contrasts']) \
        and [r['role'] for r in pay['contrasts']].count('primary') == 7 \
        and all(r['role'] == 'sensitivity' for r in pay['sensitivity']) \
        and 'already carry' not in rule and 'reporting priority only' in rule \
        and 'already carry' in proto['contrasts']['role_rule']
    check('A08', 'roles equal the protocol (7 primary, 8 secondary) and the rule drops the clause about encoders that '
                 'already carry random-initialization evidence', ok)

    # A09 printed figures and ties
    problems, leaves, halves = [], 0, []
    fm = pay['print_formats']
    for key in ('contrasts', 'sensitivity'):
        for i, r in enumerate(pay[key]):
            items = [('pretrained', r['pretrained'], fm['balanced_accuracy']),
                     ('random_mean', r['random_mean'], fm['balanced_accuracy']),
                     ('difference', r['difference'], fm['difference']),
                     ('interval_95[0]', r['interval_95'][0], fm['interval_95']),
                     ('interval_95[1]', r['interval_95'][1], fm['interval_95']),
                     ('percent.pretrained', r['percent']['pretrained'], fm['percent']['balanced_accuracy']),
                     ('percent.random_mean', r['percent']['random_mean'], fm['percent']['balanced_accuracy']),
                     ('percent.difference', r['percent']['difference'], fm['percent']['difference']),
                     ('percent.interval_95[0]', r['percent']['interval_95'][0], fm['percent']['interval_95']),
                     ('percent.interval_95[1]', r['percent']['interval_95'][1], fm['percent']['interval_95'])]
            for name, v, f in items:
                leaves += 1
                if rule_string(v, f) != site_string(v, f):
                    problems.append(f'{key}[{i}].{name}: {site_string(v, f)} vs {rule_string(v, f)}')
                if on_half(v, f):
                    halves.append({'value': v, 'fmt': f, 'prints': rule_string(v, f), 'leaf': f'{key}[{i}].{name}'})
    for p in pay['protocols']:
        leaves += 1
        if rule_string(p['chance'], 'pct1') != site_string(p['chance'], 'pct1'):
            problems.append(f'{p["id"]}: chance level')
    rnd = pay['rounding']
    ok = not problems and rnd['ties'] == halves and rnd['helper_sha256'] == sha(ROUNDING_HELPER.read_bytes()) \
        and rnd['rule'] == 'exact value rounded half away from zero at the printed precision' \
        and fm == {'balanced_accuracy': 'pct1', 'difference': 'pp2', 'interval_95': 'sgn2',
                   'percent': {'balanced_accuracy': 'pct1raw', 'difference': 'ppr2', 'interval_95': 'sgr2'},
                   'counts': 'count'}
    check('A09', f'all {leaves} printed figures print their exact value rounded half away from zero under formatFig; '
                 f'the tie list is exactly the {len(halves)} leaves that sit on a half; the helper hash is the file’s',
          ok, '; '.join(problems))

    # A10 the results handoff's rounded copy
    tables = handoff_tables(handoff)
    problems = []
    for key, sec in (('contrasts', 'R1'), ('sensitivity', 'R2')):
        for i, r in enumerate(pay[key]):
            row = tables.get((sec, DISPLAY[r['encoder']], r['protocol']))
            lo, hi = (snapped(x) * 100 for x in r['interval_95'])
            want = f'{two_dp(snapped(r["difference"]) * 100, True)} [{two_dp(lo, True)}, {two_dp(hi, True)}]'
            got = row[7] if row else None
            if got is None or got.replace('+0.00', '0.00') != want:
                problems.append(f'{key}[{i}]: {got} vs {want}')
            if sec == 'R1':
                c = tables.get(('copy', DISPLAY[r['encoder']], r['protocol']))
                if not c or (c[2], c[3]) != (two_dp_percent(r['pretrained']), two_dp_percent(r['random_mean'])):
                    problems.append(f'{key}[{i}]: reading copy {c[2:4] if c else None}')
    check('A10', 'every row’s difference and interval at two decimals, and the fixed-readout scores in percent at '
                 'two decimals, equal the results handoff’s tables', not problems, '; '.join(problems))

    # A11 strings
    problems = []
    for trail, s in strings(pay):
        bare = re.sub(r'https?://\S+', ' ', s)
        for name, rx, text in (('private path', LOCAL_ROOTS, s), ('host', HOST, s), ('venue', VENUE, bare),
                               ('Han', HAN, s), ('update marker', UPDATE, s), ('ranking', RANKING, s),
                               ('forbidden text', FORBIDDEN_TEXT, s), ('thread rule', blocks_cca.REFUSED_TEXT, bare)):
            if rx.search(text):
                problems.append(f'{trail}: {name}')
        if re.search(r'workstation', s, re.I):
            problems.append(f'{trail}: workstation')
    venue_links = {s for _, s in strings(pay) if 'openreview' in s.lower()}
    if venue_links - {'https://openreview.net/forum?id=5Xwm8e6vbh'}:
        problems.append('a venue link other than the published rows’ ST-EEGFormer citation')
    machine = [s for _, s in strings(pay) if MACHINE_WORDS.search(s)]
    if any('Local Ubuntu / CUDA' not in s for s in machine):
        problems.append('a machine named otherwise than the approved methods wording')
    check('A11', 'no private path, host or user name, conference wording, Han characters, update marker, ranking '
                 'word, release label, excluded checkpoint, mechanical reading, dropped role clause or thread-rule '
                 'text in any string; a machine only in the approved methods wording', not problems,
          '; '.join(problems))

    # A12 keys and cohorts (D45, D46)
    bad = sorted({k for k in key_names(pay) if FORBIDDEN_KEY.search(k)})
    people = {r['people'] for r in pay['contrasts'] + pay['sensitivity']} | {p['people'] for p in pay['protocols']}
    def numbers(o):
        if isinstance(o, dict):
            for v in o.values():
                yield from numbers(v)
        elif isinstance(o, list):
            for v in o:
                yield from numbers(v)
        elif isinstance(o, int) and not isinstance(o, bool):
            yield o
    seed_like = sorted({n for n in numbers(pay) if 20_000_000 <= n < 30_000_000})
    text = json.dumps(pay, ensure_ascii=False)
    ok = not bad and people == {10, 36, 20} and pay['design']['random_init']['only_mean_published'] is True \
        and seed_like == [pay['design']['interval']['seed']] == [20260920] \
        and not re.search(r'2026091[0-9]|2026092[1-9]', text)
    check('A12', 'no per-seed, per-person, per-fold, per-window, prediction, feature, timing or selected-alpha key; '
                 'cohort sizes 10, 36 and 20 only; no initialization seed, only the bootstrap seed', ok,
          ', '.join(bad + [str(n) for n in seed_like]))

    # A13 C5 receipt
    pins_ev = man['evidence']
    ok = receipt['result'] == 'matched' and receipt['freeze_sha256'] == pins['freeze'] \
        and receipt['seal_sha256'] == pins['seal'] and receipt['script_sha256'] == pins_ev['c5_script']['sha256'] \
        and receipt['state_sha256_equals_frozen_digest'] is True and receipt['encoder'].startswith('REVE Large') \
        and receipt['protocol'] == 'mi-rest' and man['conditions']['C5']['result'] == 'matched' \
        and [m for m in pay['methods_note'] if m['id'] == 'export-sample'][0]['windows'] == receipt['windows']
    check('A13', 'the C5 receipt matched, binds the pinned freeze, seal and script, and its sample is the one the '
                 'methods note states', ok)

    # A14 owner decisions
    od = man['owner_decisions']
    neutral = load(PROJECT / od['file'])['decisions']
    ok = set(od['quoted']) == {'D37', 'D45', 'D46'} and all(neutral.get(k) == v for k, v in od['quoted'].items()) \
        and od['local_source'].get('informational') is True and od['local_source'].get('kept_local') is True
    check('A14', 'the quoted owner decisions D37, D45 and D46 equal the neutral copy; the local round file is listed '
                 'as informational only', ok)

    # A15 released files keep their bytes
    changed = [p for p, h in man['released_files_unchanged'].items() if sha((PROJECT / p).read_bytes()) != h]
    ok = not changed and man['released_files_unchanged'][man['comparator']['file']] == COMPARATOR_SHA256
    check('A15', 'every released file the manifest lists keeps its bytes', ok, ', '.join(changed))

    # A16 manifest strings
    problems = []
    record_paths = {r['path'] for r in man['records']}
    for trail, s in strings(man):
        if LOCAL_ROOTS.search(s) or HOST.search(s) or MACHINE_WORDS.search(s) or VENUE.search(s) or HAN.search(s):
            problems.append(trail)
        if REVIEW_WORD.search(s) and s not in record_paths:
            problems.append(f'{trail}: plain word')
    check('A16', 'the manifest holds no private path, host, machine or user token, no conference word and no word of '
                 'the plain-word list outside the original record paths', not problems, '; '.join(problems))

    # A17 names and checkpoints (C6)
    enc = pay['encoders']
    single = [m for m in pay['methods_note'] if m['id'] == 'checkpoints'][0]['text']
    ok = [e['id'] for e in enc] == ORDER_ENC and [e['name'] for e in enc] == [DISPLAY[e] for e in ORDER_ENC] \
        and all(e['name'] == next(m['name'] for m in v9['models'] if m['id'] == e['id']) for e in enc) \
        and enc[3]['checkpoint_file'] == 'singlem_downstream_excluded.pt' and 'downstream-excluded' in single \
        and 'singlem_downstream_excluded.pt' in single
    check('A17', 'the five display names are the published rows’; SingLEM’s downstream-excluded checkpoint is '
                 'named in a methods line', ok)

    # A18 exposure
    ok = all(leaf[(e, p)]['exposure']['status'] == 'not_exposed' for e in ORDER_ENC for p in ORDER_PROTO) \
        and pay['exposure']['status'] == 'not_exposed' and pay['exposure']['cells'] == 15 \
        and pay['exposure']['checked_on'] == v9['pretraining_exposure']['checked_on']
    check('A18', 'all fifteen cells are not exposed in the published exposure table', ok)

    # A19 per-row caveats
    notes = {(k, r['encoder'], r['protocol']): r.get('note') for k in ('contrasts', 'sensitivity') for r in pay[k]}
    chance = [k for k, v in notes.items() if v and 'includes chance' in v]
    five = [k for k, v in notes.items() if v and 'five-class' in v]
    zero = [k for k, v in notes.items() if v and 'exactly zero' in v]
    ok = chance == [('contrasts', 'singlem', 'arithmetic-rest')] and leaf[('singlem', 'arithmetic-rest')]['interval_includes_chance'] \
        and five == [('sensitivity', e, 'sleep-scalp') for e in ORDER_ENC] \
        and zero == [('sensitivity', 'eegmamba', 'arithmetic-rest')] and sum(v is not None for v in notes.values()) == 7
    check('A19', 'row caveats sit on their rows: SingLEM arithmetic (published interval includes chance), the five '
                 'sleep train-selected rows (five-class extension), the audited zero bound', ok)

    passed = sum(c['result'] == 'pass' for c in checks)
    return {
        'release_id': RELEASE_ID,
        'checked_at': '2026-11-06',
        'checked_by': 'independent export audit: its own code, importing nothing from the exporter or the rounding helper',
        'payload': {'file': PAYLOAD_NAME, 'sha256': sha(datas[0]), 'copies_identical': datas[0] == datas[1]},
        'manifest_sha256': sha(manifest_bytes),
        'checks': checks,
        'counts': {'checks': len(checks), 'passed': passed, 'failed': len(checks) - passed},
        'pass': passed == len(checks),
    }


def two_dp_percent(v: float) -> str:
    """A proportion in percent at two decimals, half away from zero (the handoff's reading copy)."""
    q = abs(snapped(v)) * 100 * 100
    n = q.numerator // q.denominator
    if q - n >= Fraction(1, 2):
        n += 1
    return ('-' if v < 0 else '') + f'{n // 100}.{n % 100:02d}'


def main() -> None:
    result = run()
    EXPORT_AUDIT.write_text(json.dumps(result, indent=2, ensure_ascii=False) + '\n')
    for c in result['checks']:
        print(f"{c['id']} {c['result'].upper()} {c['what'][:100]}" + (f" [{c['detail'][:300]}]" if c.get('detail') else ''))
    print(f"export audit: {result['counts']['passed']} of {result['counts']['checks']} checks pass; wrote {EXPORT_AUDIT.name}")
    if not result['pass']:
        sys.exit(1)


if __name__ == '__main__':
    main()
