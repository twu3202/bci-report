"""Independent export audit of core-matrix-20261106.json and its eight per-protocol CSVs
(release core-matrix-update-20261106).

It imports nothing from export_core_matrix_update.py or site_rounding.py. It reads the served bytes, the release
manifest, the read-only record copies under research/publication_review_20261106/inputs/core-matrix/ (each checked
against its pin), the neutral owner-decision copy and the released mvp.json / results CSVs, and re-derives:
- every row value, contrast, sensitivity line and idle count difference from the aggregates;
- the 112-cell map from mvp.json and an applicability table typed here again;
- every printed string, with its own Fraction rounding (exact value, half away from zero) against its own emulation
  of the site's formatFig on the stored double;
- every CSV cell from the JSON (a numeric cell parses to the JSON leaf);
- the caveat texts from the pinned handoffs and review, the D57 and D58 wording from the neutral owner copy;
and checks the released files keep their bytes and the absence rules (withheld values, engineering keys, private
names and paths, venue, update and ranking words). It writes core-matrix-export-audit.json.

    cd pipeline/publication && python3 audit_core_matrix_export.py
"""
from __future__ import annotations

import csv
import hashlib
import io
import json
import math
import re
import stat
import sys
from decimal import ROUND_HALF_EVEN, ROUND_HALF_UP, Decimal, localcontext
from fractions import Fraction
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from ssvep_followups.blocks_cca import REFUSED_TEXT  # noqa: E402  (the thread rule and private names, not spelled here)

PROJECT = HERE.parents[1]
REVIEW = PROJECT / 'research/publication_review_20261106'
MANIFEST = REVIEW / 'core-matrix-release-manifest.json'
EXPORT_AUDIT = REVIEW / 'core-matrix-export-audit.json'
SRC_JSON = PROJECT / 'site/src/data/core-matrix-20261106.json'
PUB_JSON = PROJECT / 'site/public/data/core-matrix-20261106.json'
PUB = PROJECT / 'site/public/data'
TRACKS = ['mi-rest', 'idle', 'beta-8ch', 'beta-4ch', 'arithmetic-rest', 'p300-target', 'semantic-target', 'sleep-scalp']
MINUS = '−'

# Typed again here: not applicable by reason (freq, erp, csp40); D64 keeps the three ERP methods on BETA not run.
NA = {}
for _t in ('mi-rest', 'idle', 'arithmetic-rest', 'p300-target', 'semantic-target', 'sleep-scalp'):
    NA[('Standard CCA', _t)] = 'freq'
    NA[('FBCCA', _t)] = 'freq'
for _m in ('Temporal ridge', 'xDAWN+LDA', 'XDAWNCov+TS+LR'):
    for _t in ('mi-rest', 'idle', 'arithmetic-rest', 'sleep-scalp'):
        NA[(_m, _t)] = 'erp'
NA[('CSP+LDA', 'beta-8ch')] = NA[('CSP+LDA', 'beta-4ch')] = 'csp40'
NAMES = {'fbcca': 'FBCCA', 'ts-lr': 'TS+LR', 'mdm': 'MDM', 'xdawn-lda': 'xDAWN+LDA', 'xdawncov-ts-lr': 'XDAWNCov+TS+LR',
         'shallowfbcspnet': 'ShallowFBCSPNet', 'deep4net': 'Deep4Net', 'csp-lda': 'CSP+LDA', 'csp-lda-ovr': 'CSP+LDA'}
BACKENDS = {'Local Ubuntu / CPU, training-free', 'Local Ubuntu / CPU', 'Apple M5 / CPU', 'Apple M5 / MPS',
            'Local Ubuntu / CUDA'}
REFUSED_KEYS = {'wall_seconds', 'near_tie_trials', 'total_seconds', 'peak_rss_bytes', 'people_bitwise_equal', 'run_facts',
                'environment', 'machines', 'executable', 'venv', 'bridges_audit_record', 'device'}
REFUSED_FRAGMENTS = ('per_fold', 'per_person', 'per_seed', 'seed_range', 'prediction', 'probab', 'auroc')
ROOTS = re.compile(r'/(?:Volumes|Users|home|mnt|media|private|tmp|srv|root|opt)/|(?:^|[\s(])~/', re.I)
STATION = re.compile(r'work\s*-?\s*station', re.I)
VENUE = re.compile(r'ICLR|OpenReview|NeurIPS|submission|double-blind|anonymous', re.I)
RANKED = re.compile(r'\bbest\b|\bstrongest\b|\bleading\b|\bwinners?\b|\bwins?\b|state[- ]of[- ]the[- ]art|outperform'
                    r'|significan|\bbeats?\b|\bhighest\b', re.I)
UPDATE = re.compile(r'(?<![\w-])(?:updated?|added|newly)(?![\w.-])', re.I)
DECISION_ID = re.compile(r'\bD\d{1,2}\b')
FIG = re.compile(r'(?<![\w.])\d[\d,]*(?:\.\d+)?')


class Audit:
    def __init__(self):
        self.checks = []

    def __call__(self, cid, what, ok, detail=None):
        if not ok:
            raise AssertionError(f'{cid}: {what}' + (f' ({detail})' if detail else ''))
        self.checks.append({'id': cid, 'check': what, 'result': 'pass'})


def h(data):
    return hashlib.sha256(data).hexdigest()


# ---------------------------------------------------------------------------- the rule, with Fractions
def exact_of(x):
    """A record double taken as its value at 12 decimals (half even), as a Fraction."""
    with localcontext() as ctx:
        ctx.prec = 60
        return Fraction(Decimal(x).quantize(Decimal('1e-12'), rounding=ROUND_HALF_EVEN))


def half_away(q: Fraction, places: int) -> str:
    n = abs(q) * 10 ** places
    whole = n.numerator // n.denominator
    if n - whole >= Fraction(1, 2):
        whole += 1
    s = str(whole).rjust(places + 1, '0')
    return f'{s[:-places]}.{s[-places:]}' if places else s


def rule_string(exact: Fraction, fmt: str) -> str:
    places = {'pct1raw': 1, 'pct2raw': 2, 'num3': 3, 'ppr1': 1, 'ppr2': 2, 'bnd1': 1}[fmt]
    mag = half_away(exact, places)
    zero = set(mag) <= {'0', '.'}
    if fmt in ('pct1raw', 'pct2raw'):
        return ('-' if exact < 0 else '') + mag + '%'
    if fmt == 'num3':
        return (MINUS if exact < 0 else '') + mag
    if fmt in ('ppr1', 'ppr2'):
        return ('' if exact == 0 else '+' if exact > 0 else MINUS) + mag + ' pp'
    if fmt == 'bnd1':
        return (MINUS if exact < 0 and not zero else '') + mag
    raise KeyError(fmt)


def to_fixed(x: float, places: int) -> str:
    """Number.prototype.toFixed on the exact binary value of x."""
    with localcontext() as ctx:
        ctx.prec = 80
        d = Decimal(abs(x)).quantize(Decimal(1).scaleb(-places), rounding=ROUND_HALF_UP)
    return ('-' if x < 0 else '') + format(d, 'f')


def site_string(x: float, fmt: str) -> str:
    if fmt == 'pct1raw':
        return to_fixed(x, 1) + '%'
    if fmt == 'num3':
        s = to_fixed(x, 3)
        return (MINUS + s[1:]) if s.startswith('-') else s
    if fmt == 'ppr1':
        return ('' if x == 0 else '+' if x > 0 else MINUS) + to_fixed(abs(x), 1) + ' pp'
    if fmt == 'bnd1':
        m = to_fixed(abs(x), 1)
        return (MINUS if x < 0 and m != '0.0' else '') + m
    raise KeyError(fmt)


def stored_ok(stored, raw):
    """The stored leaf is the record double, or the exact half within 1e-9 of it."""
    if stored == raw:
        return True
    return abs(stored - raw) <= 1e-9 and (Fraction(stored) * 2000).denominator == 1


# ---------------------------------------------------------------------------- inputs
def read_copies(manifest, a):
    root = PROJECT / manifest['copies']['dir']
    docs = {}
    for exp, block in manifest['sources'].items():
        docs[exp] = {}
        for key, ref in block['records'].items():
            copy = PROJECT / ref['copy']
            a(f'copy:{exp}.{key}', f'{exp} {key}: the read-only copy has the pinned SHA-256',
              copy.exists() and copy.resolve().is_relative_to(root.resolve())
              and not (copy.stat().st_mode & (stat.S_IWUSR | stat.S_IWGRP | stat.S_IWOTH))
              and h(copy.read_bytes()) == ref['sha256'])
            orig = PROJECT / ref['path']
            if orig.exists():
                a(f'record:{exp}.{key}', f'{exp} {key}: the record still has the pinned bytes',
                  h(orig.read_bytes()) == ref['sha256'])
            raw = copy.read_bytes()
            docs[exp][key] = raw.decode('utf-8') if key.endswith('handoff') else json.loads(raw)
    return docs


def quotes(text, heading):
    sec = text.split(heading, 1)[1].split('\n## ', 1)[0]
    out = {}
    for part in re.split(r'\n(?=\d+\. )', '\n' + sec):
        m = re.match(r'(\d+)\. ', part.strip())
        if m:
            out[int(m.group(1))] = re.findall(r'"([^"]+)"', part)
    return out


def released_rows(mvp):
    return {t['id']: {r['id']: r for r in t['rows']} for t in mvp['tracks']}


# ---------------------------------------------------------------------------- expected values, from the records
def expected_rows(docs, mvp):
    """{(track, method_id, label): (ba, [lo, hi], f1, people)} and idle {(method): (...)}"""
    rows = {}
    e1 = docs['e1']['aggregate']
    for t in ('beta-8ch', 'beta-4ch'):
        f = e1['protocols'][t]['fbcca']
        rows[(t, 'fbcca')] = (f['mean_balanced_accuracy_pct'], f['matrix_interval95_pct'], f['mean_macro_f1'], e1['people'])
    for c in docs['e5']['aggregate']['core']['cells']:
        if c['role'] in ('primary row', 'secondary row'):
            rows[(c['protocol'], c['method'])] = (c['subject_mean_balanced_accuracy_pct'],
                                                  c['descriptive_participant_interval_95_pct'],
                                                  c['subject_mean_macro_f1'], c['participants'])
    for c in docs['e2']['aggregate']['cells']:
        rows[(c['track'], 'csp-lda' if c['method'] == 'csp-lda-ovr' else c['method'])] = (
            c['mean_balanced_accuracy_pct'], c['interval_95_pct'], c['mean_macro_f1'], c['participants'])
    return rows


def expected_contrasts(docs, mvp):
    """{id: (mean, {level: (lo, hi)}, reading, against_eegnet, pages)}"""
    rel = released_rows(mvp)
    out = {}
    v = docs['e1']['aggregate']['contrasts']['values']
    for cid, t, right in (('C1', 'beta-8ch', 'CCA'), ('C2', 'beta-8ch', 'EEGNet'), ('C3', 'beta-4ch', 'CCA'),
                          ('C4', 'beta-4ch', 'EEGNet')):
        x = v[f'{t}: FBCCA - {right}']
        out[f'E1/{cid}'] = (x['mean'], {0.9875: x['interval_bonferroni'], 0.95: x['interval95']},
                            0.9875, right == 'EEGNet', [f'/protocols/{t}/'])
    page = {'ts-lr': '/methods/riemannian/', 'mdm': '/methods/riemannian/', 'xdawn-lda': '/methods/xdawn/',
            'xdawncov-ts-lr': '/methods/xdawn/'}
    for c in docs['e5']['aggregate']['core']['contrasts']:
        ivs = {0.95: c['interval_0.95000']}
        if c['role'] == 'primary':
            ivs[0.9875] = c['interval_0.98750']
        on_protocol = c['role'] == 'primary' or c['id'] in ('S19', 'S21')
        pages = ([f'/protocols/{c["protocol"]}/'] if on_protocol else []) + [page[c['a']['method']]]
        out[f'E5/{c["id"]}'] = (c['mean_difference_pp'], ivs, 0.9875 if c['role'] == 'primary' else 0.95,
                                c['b'].get('model') == 'eegnet', pages)
    for c in docs['e2']['aggregate']['contrasts']:
        ivs = {0.95: c['ci95_pp']}
        if c['role'] == 'primary':
            ivs[1 - 0.05 / 18] = c['ci_bonferroni_pp']
        out[f'E2/{c["id"]}'] = (c['delta_pp'], ivs, 0.95, c['right'] == 'EEGNet',
                                [f'/protocols/{c["track"]}/'] if c['role'] == 'primary' else [])
    # every mean equals the difference of its two sides' means (equal-person design)
    return out


def reading(lo, hi):
    return 'higher' if lo > 0 else 'lower' if hi < 0 else 'unresolved'


# ---------------------------------------------------------------------------- the audit
def run():
    a = Audit()
    manifest_bytes = MANIFEST.read_bytes()
    manifest = json.loads(manifest_bytes)
    a('manifest', 'the manifest releases core-matrix-update-20261106 with no hold',
      manifest['release_id'] == 'core-matrix-update-20261106' and manifest['approval']['decision'] == 'released'
      and manifest['holds'] == [])
    # Owner decisions: only the neutral copy, by key and text.
    od = manifest['approval']['ownerDecisions']
    neutral_raw = (PROJECT / od['file']).read_bytes()
    neutral = json.loads(neutral_raw)
    a('owner', 'the quoted decisions equal the neutral copy, key by key',
      h(neutral_raw) == od['sha256'] and sorted(od['quoted']) == ['D45', 'D46', 'D51', 'D57', 'D58', 'D61', 'D64']
      and all(neutral['decisions'][k] == v for k, v in od['quoted'].items()))
    loc = manifest['approval']['localDecisionRecord']
    a('owner-local', 'the local decision record is listed only as informational (its hash is compared with nothing)',
      set(loc) == {'file', 'sha256_when_quoted', 'kept_local', 'informational'} and loc['kept_local'] is True
      and loc['informational'] is True and loc['file'] == neutral['source']['file'])
    d57 = re.findall(r'"([^"]+)"', od['quoted']['D57'])[0]
    docs = read_copies(manifest, a)
    # Released files.
    files = manifest['released']['files']
    rel_bytes = {k: (PROJECT / k).read_bytes() for k in files}
    a('released', 'experiments.json, the 8 results CSVs and the 8 protocol files keep their bytes',
      len(files) == 18 and all(h(v) == files[k] for k, v in rel_bytes.items())
      and rel_bytes['site/src/data/mvp.json'] == rel_bytes['site/public/data/experiments.json'])
    mvp = json.loads(rel_bytes['site/src/data/mvp.json'])
    rel = released_rows(mvp)
    # Gates, read again.
    e1, e5, e2 = docs['e1'], docs['e5'], docs['e2']
    a('gate:e1', 'E1: aggregate complete, audit PASS, review pass',
      e1['aggregate']['status'] == 'complete' and e1['audit']['pass'] is True and e1['audit']['failed_checks'] == []
      and e1['interpretation_review']['pass'] is True)
    a('gate:e5', 'E5: run complete, audit 51/51, review pass',
      e5['aggregate']['run_facts']['status'].startswith('complete') and e5['audit']['pass'] is True
      and sum(c['result'] == 'PASS' for c in e5['audit']['checks']) == 51 and e5['interpretation_review']['pass'] is True)
    a('gate:e2', 'E2: aggregate final, audit 128/128, review pass with holds []',
      e2['aggregate']['final'] is True and all(e2['aggregate']['fragment_final'].values())
      and sum(c['result'] == 'PASS' for c in e2['audit']['checks']) == 128 and e2['audit']['pass'] is True
      and e2['interpretation_review']['pass'] is True and e2['interpretation_review']['holds'] == [])

    # The payload.
    data = SRC_JSON.read_bytes()
    a('copies', 'the two served copies of the payload are byte-identical', PUB_JSON.read_bytes() == data)
    p = json.loads(data)
    a('contract', 'schema, release id, status, generated date and manifest hash',
      p['schema_version'] == 'bci-report-core-matrix-v1' and p['release_id'] == 'core-matrix-update-20261106'
      and p['status'] == 'released' and p['generated_at'] == manifest['release_date']
      and p['provenance']['manifest_sha256'] == h(manifest_bytes))
    a('provenance', 'every source hash in the payload equals its manifest pin',
      p['provenance']['source_sha256'] == {e: {k: r['sha256'] for k, r in b['records'].items()}
                                           for e, b in manifest['sources'].items()})
    a('unchanged', 'the payload records the released files with their pinned hashes',
      p['placement']['released_files_unchanged'] == {Path(k).name: v for k, v in files.items()
                                                     if k.startswith('site/public/data/')})
    a('decisions', 'the payload quotes the neutral decisions verbatim',
      all(neutral['decisions'][k] == v for k, v in p['decisions'].items()))

    # Rows.
    exp_rows = expected_rows(docs, mvp)
    printed = []           # (field, fmt, record raw, stored)
    got_rows = {}
    for t in p['tracks']:
        tr = next(x for x in mvp['tracks'] if x['id'] == t['id'])
        a(f'track:{t["id"]}', f'{t["id"]}: people, chance and CSV name',
          t['subjects'] == tr['subjects'] and t['chance_pct'] == tr.get('chanceLevel')
          and t['csv'] == f'core-matrix-20261106-{t["id"]}.csv')
        if t['chance_pct'] is not None:
            printed.append((f'{t["id"]}.chance', 'pct1raw', tr['chanceLevel'], t['chance_pct']))
        for r in t['rows']:
            a(f'row:{t["id"]}/{r["method"]}', f'{t["id"]} {r["name"]}: experiment, backend, seconds, abstain, rights',
              r['experiment'] in ('e1', 'e5', 'e2') and r['backend'] in BACKENDS and r['seconds'] is None
              and r['abstain'] is None and r['name'] == NAMES[r['method']] and r['name'] not in
              {x['name'] for x in tr['rows']} and r['recipe'] and r['csv'] == t['csv'])
            if t['id'] == 'idle':
                got_rows[('idle', r['method'])] = r
                continue
            got_rows[(t['id'], r['method'])] = r
            ba, iv, f1, people = exp_rows[(t['id'], r['method'])]
            a(f'value:{t["id"]}/{r["method"]}', f'{t["id"]} {r["name"]}: values equal the aggregate',
              stored_ok(r['balanced_accuracy_pct'], ba) and stored_ok(r['interval_95_pct'][0], iv[0])
              and stored_ok(r['interval_95_pct'][1], iv[1]) and stored_ok(r['macro_f1'], f1) and r['subjects'] == people
              and r['interval_method'] == 'participant bootstrap, 10,000 draws'
              and r['at_or_below_chance'] == (ba <= tr['chanceLevel'])
              and r['interval_includes_chance'] == (iv[0] <= tr['chanceLevel'] <= iv[1]))
            printed += [(f'{t["id"]}/{r["method"]}.ba', 'pct1raw', ba, r['balanced_accuracy_pct']),
                        (f'{t["id"]}/{r["method"]}.lo', 'pct1raw', iv[0], r['interval_95_pct'][0]),
                        (f'{t["id"]}/{r["method"]}.hi', 'pct1raw', iv[1], r['interval_95_pct'][1]),
                        (f'{t["id"]}/{r["method"]}.f1', 'num3', f1, r['macro_f1'])]
    a('rows', 'the file holds exactly the 28 core rows and 2 idle rows of the three experiments',
      set(got_rows) == set(exp_rows) | {('idle', 'ts-lr'), ('idle', 'mdm')} and len(got_rows) == 30)
    # Backends: one label per experiment and device (E2 CPU cells on their protocol's machine).
    e2dev = {(c['track'], 'csp-lda' if c['method'] == 'csp-lda-ovr' else c['method']): c['device']
             for c in e2['aggregate']['cells']}
    netdev = {c['track']: c['device'] for c in e2['aggregate']['cells'] if c['method'] == 'deep4net'}
    want_backend = {}
    for (t, m) in got_rows:
        if (t, m) in e2dev:
            dv = e2dev[(t, m)]
            want_backend[(t, m)] = {'mps': 'Apple M5 / MPS', 'cuda': 'Local Ubuntu / CUDA'}.get(dv) or (
                'Apple M5 / CPU' if netdev[t] == 'mps' else 'Local Ubuntu / CPU')
        elif m == 'fbcca':
            want_backend[(t, m)] = 'Local Ubuntu / CPU, training-free'
        else:
            want_backend[(t, m)] = 'Apple M5 / CPU' if t == 'idle' else 'Local Ubuntu / CPU'
    a('backends', 'every backend label is the released-style label of its experiment and device',
      all(got_rows[k]['backend'] == v for k, v in want_backend.items()))
    # E2 parameters, notes and the one-vs-rest label.
    sig = e2['protocol']['methods']['network_signatures']['values']
    a('parameters', 'each E2 network row carries its protocol signature’s parameter count; others none',
      all(r['parameters'] == (sig[f'{t}/{m}']['parameters'] if m in ('shallowfbcspnet', 'deep4net') else None)
          for (t, m), r in got_rows.items()))
    notes = {(c['track'], 'csp-lda' if c['method'] == 'csp-lda-ovr' else c['method']): c.get('note')
             for c in e2['aggregate']['cells']}
    q2 = quotes(e2['results_handoff'], '## Caveats to print beside the numbers (once each)')
    c9 = q2[9][0]
    a('notes:e2', 'E2 row notes are the aggregate’s cell notes, with item 9 after the p300-target Deep4Net note',
      all(got_rows[k]['note'] == (f'{n} {c9}' if k == ('p300-target', 'deep4net') else n) for k, n in notes.items()))
    a('label:ovr', 'the sleep CSP+LDA row is the CSP+LDA row labelled one-vs-rest',
      got_rows[('sleep-scalp', 'csp-lda')]['label'] == 'CSP+LDA (one-vs-rest CSP)' == q2[8][0])
    idle_rows = [r for r in rel['idle'].values()]
    pub_note = idle_rows[0]['note']
    for m in ('ts-lr', 'mdm'):
        r = got_rows[('idle', m)]
        c = next(x for x in e5['aggregate']['idle']['idle'] if x['method'] == m)
        a(f'idle:{m}', f'idle {r["name"]}: n = 4, summed counts, the published four-person note, abstain empty',
          r['subjects'] == 4 and r['idle']['commands_detected'] == c['mi_detected_trials']
          and r['idle']['idle_false_activations'] == c['idle_false_trigger_trials']
          and r['idle']['command_trials'] == r['idle']['idle_trials'] == 60
          and r['note'] == f'Summed test trials. {pub_note}' and pub_note.endswith('no subgroup or population claim.')
          and all(x['note'] == pub_note for x in idle_rows) and r['abstain'] is None
          and r['balanced_accuracy_pct'] is None)
        printed += [(f'idle/{m}.cmd', 'pct1raw', c['correct_command_pct'], r['idle']['correct_command_pct']),
                    (f'idle/{m}.fa', 'pct1raw', c['idle_false_activation_pct'], r['idle']['idle_false_activation_pct'])]
        a(f'idle-rate:{m}', f'idle {r["name"]}: rates equal the counts over 60',
          Fraction(r['idle']['commands_detected'], 60) * 100 == exact_of(c['correct_command_pct'])
          or abs(r['idle']['commands_detected'] / 60 * 100 - c['correct_command_pct']) < 1e-9)

    # Contrasts.
    exp_c = expected_contrasts(docs, mvp)
    got_c = {c['id']: c for c in p['contrasts']}
    a('contrasts', 'exactly E1 C1–C4, E5’s 48 and E2’s 25 contrasts', set(got_c) == set(exp_c)
      and len(got_c) == 77)
    for cid, (mean, ivs, gov, vs_eegnet, pages) in exp_c.items():
        c = got_c[cid]
        levels = {round(i['level'], 12): i for i in c['intervals']}
        ok = stored_ok(c['mean_pp'], mean) and set(levels) == {round(k, 12) for k in ivs}
        for lv, (lo, hi) in ivs.items():
            i = levels[round(lv, 12)]
            ok = ok and stored_ok(i['bounds'][0], lo) and stored_ok(i['bounds'][1], hi) and i['reading'] == reading(lo, hi)
            printed += [(f'{cid}.{lv}.lo', 'bnd1', lo, i['bounds'][0]), (f'{cid}.{lv}.hi', 'bnd1', hi, i['bounds'][1])]
        gl, gh = ivs[gov]
        ok = ok and c['reading'] == reading(gl, gh) and abs(c['reading_level'] - gov) < 1e-12
        ok = ok and (c.get('comparator_label') == d57 if vs_eegnet else c.get('comparator_label') is None)
        ok = ok and c['pages'] == pages
        printed.append((f'{cid}.mean', 'ppr1', mean, c['mean_pp']))
        a(f'contrast:{cid}', f'{cid}: mean, intervals, reading, label and pages from the record', ok)
    # Means equal the difference of the two sides (the equal-person design), recomputed from the rows.
    rows_by = {(t, m): v for (t, m), v in exp_rows.items()}
    e1_ok = all(abs(exp_c[f'E1/{cid}'][0] - (rows_by[(t, 'fbcca')][0] - rel[t][rm]['y'])) < 1e-9
                for cid, t, rm in (('C1', 'beta-8ch', 'cca'), ('C2', 'beta-8ch', 'eegnet'),
                                   ('C3', 'beta-4ch', 'cca'), ('C4', 'beta-4ch', 'eegnet')))
    e2_ok = all(abs(c['delta_pp'] - (rows_by[(c['track'], 'csp-lda' if c['left'].startswith('CSP') else c['left'].lower())][0]
                                     - (rel[c['track']]['eegnet']['y'] if c['right'] == 'EEGNet'
                                        else rows_by[(c['track'], 'deep4net')][0]))) < 1e-9
                for c in e2['aggregate']['contrasts'])
    a('means', 'E1 and E2 contrast means equal the difference of the two cells’ means', e1_ok and e2_ok)
    eeg = [c for c in p['contrasts'] if c.get('comparator_label') == d57]
    a('d57', 'the D57 label sits on E1 C2/C4, the 18 E2 primaries and E5 S1–S8 and nowhere else',
      sorted(c['id'] for c in eeg) == sorted(['E1/C2', 'E1/C4'] + [f'E5/S{i}' for i in range(1, 9)]
                                             + [c for c in exp_c if c.startswith('E2/P/')]))
    a('tables', 'E1 tables vs-cca and vs-eegnet; E2 primaries vs-eegnet; E2 secondaries descriptive, 95 % only, no page',
      all(got_c[f'E1/{x}']['table'] == 'vs-cca' for x in ('C1', 'C3'))
      and all(got_c[f'E1/{x}']['table'] == 'vs-eegnet' for x in ('C2', 'C4'))
      and all(c['table'] == 'vs-eegnet' for k, c in got_c.items() if k.startswith('E2/P/'))
      and all(c.get('descriptive') is True and len(c['intervals']) == 1 and c['pages'] == []
              for k, c in got_c.items() if k.startswith('E2/S/')))
    a('s1-s8', 'S1–S4 on /methods/riemannian/ and S5–S8 on /methods/xdawn/ at #vs-eegnet, secondary, nominal 95 %',
      all(got_c[f'E5/S{i}']['pages'] == ['/methods/riemannian/' if i <= 4 else '/methods/xdawn/']
          and got_c[f'E5/S{i}']['anchor'] == '#vs-eegnet' and got_c[f'E5/S{i}']['role'] == 'secondary'
          and [x['level'] for x in got_c[f'E5/S{i}']['intervals']] == [0.95] for i in range(1, 9)))
    a('pairs', 'P3 sits with S19 and P4 with S21',
      got_c['E5/P3']['pair_with'] == ['E5/S19'] and got_c['E5/S19']['pair_with'] == ['E5/P3']
      and got_c['E5/P4']['pair_with'] == ['E5/S21'] and got_c['E5/S21']['pair_with'] == ['E5/P4']
      and got_c['E5/P3']['table'] == got_c['E5/S19']['table'] and got_c['E5/P4']['table'] == got_c['E5/S21']['table'])

    # Sensitivity lines.
    sens = [c for c in e5['aggregate']['core']['cells'] if c['role'] == 'sensitivity']
    got_s = {(s['protocol'], s['method'], s['arm']): s for s in p['sensitivity']}
    a('sensitivity', 'the ten sensitivity lines, on the method pages only',
      len(got_s) == 10 and set(got_s) == {(c['protocol'], c['method'], c['arm']) for c in sens}
      and all(s['pages'] == [{'ts-lr': '/methods/riemannian/', 'mdm': '/methods/riemannian/'}.get(s['method'],
                                                                                             '/methods/xdawn/')]
              for s in p['sensitivity']))
    for c in sens:
        s = got_s[(c['protocol'], c['method'], c['arm'])]
        iv = c['descriptive_participant_interval_95_pct']
        a(f'sens:{c["protocol"]}/{c["method"]}/{c["arm"]}', 'sensitivity values equal the aggregate',
          stored_ok(s['balanced_accuracy_pct'], c['subject_mean_balanced_accuracy_pct'])
          and stored_ok(s['interval_95_pct'][0], iv[0]) and stored_ok(s['interval_95_pct'][1], iv[1])
          and stored_ok(s['macro_f1'], c['subject_mean_macro_f1']))
        k = f'sens/{c["protocol"]}/{c["method"]}/{c["arm"]}'
        printed += [(k + '.ba', 'pct1raw', c['subject_mean_balanced_accuracy_pct'], s['balanced_accuracy_pct']),
                    (k + '.lo', 'pct1raw', iv[0], s['interval_95_pct'][0]),
                    (k + '.hi', 'pct1raw', iv[1], s['interval_95_pct'][1]),
                    (k + '.f1', 'num3', c['subject_mean_macro_f1'], s['macro_f1'])]

    # Idle count differences, from the published idle rows' counts.
    def counts(r):
        return int(re.match(r'(\d+) / 60', r['xDetail']).group(1)), int(re.match(r'(\d+) / 60', r['yDetail']).group(1))
    want = []
    for c in e5['aggregate']['idle']['idle']:
        for vs, label in (('eegnet', d57), ('csp-lda', 'against the published CSP+LDA idle row (deterministic)')):
            fa, cd = counts(rel['idle'][vs])
            want.append((c['method'], vs, c['idle_false_trigger_trials'] - fa, c['mi_detected_trials'] - cd, label))
    got_d = [(d['method'], d['versus']['method'], d['idle_false_trigger_trials_difference'],
              d['mi_detected_trials_difference'], d['comparator_label']) for d in p['idle_count_differences']]
    a('idle-differences', 'TS+LR and MDM against the published EEGNet and CSP+LDA idle rows, summed counts, no interval',
      got_d == want and all(d['interval'] is None and d['pages'] == ['/protocols/idle/'] for d in p['idle_count_differences']))

    # The 112 cells.
    order = []
    for t in mvp['tracks']:
        for r in t['rows']:
            if r['name'] not in order:
                order.append(r['name'])
    for t in TRACKS:
        for r in next(x for x in p['tracks'] if x['id'] == t)['rows']:
            if r['name'] not in order:
                order.append(r['name'])
    status = {}
    for t in TRACKS:
        released_names = {r['name'] for r in rel[t].values()}
        added = {r['name'] for r in next(x for x in p['tracks'] if x['id'] == t)['rows']}
        for m in order:
            status[(m, t)] = ('released' if m in released_names else 'in_this_file' if m in added
                              else 'not_applicable' if (m, t) in NA else 'not_run')
    got_cells = {(c['method'], c['track']): c for c in p['matrix']['cells']}
    tally = {s: sum(v == s for v in status.values()) for s in ('released', 'in_this_file', 'not_applicable', 'not_run')}
    a('matrix', '112 cells: 69 filled (39 released, 30 in this file), 26 not applicable, 17 not run, 14 methods',
      len(order) == 14 and len(status) == 112 and tally == {'released': 39, 'in_this_file': 30, 'not_applicable': 26,
                                                            'not_run': 17}
      and all(got_cells[k]['status'] == v and got_cells[k].get('reason') == NA.get(k) if v == 'not_applicable'
              else got_cells[k]['status'] == v for k, v in status.items())
      and [m['name'] for m in p['matrix']['methods']] == order
      and p['matrix']['counts'] == {'cells': 112, 'methods': 14, 'protocols': 8, 'released': 39, 'in_this_file': 30,
                                    'filled': 69, 'not_applicable': 26, 'not_run': 17}
      and not any((m, t) in NA for (m, t), v in status.items() if v in ('released', 'in_this_file')))
    a('d64', 'temporal ridge, xDAWN+LDA and XDAWNCov+TS+LR are not run on beta-8ch and beta-4ch',
      all(status[(m, t)] == 'not_run' for m in ('Temporal ridge', 'xDAWN+LDA', 'XDAWNCov+TS+LR')
          for t in ('beta-8ch', 'beta-4ch')))
    m2 = re.search(r'Suggested display wording, which keeps the reason narrow: "([^"]+)"', e2['results_handoff'])
    a('reasons', 'the three reasons: freq and erp as worded for the release, csp40 the E2 handoff’s display wording',
      p['matrix']['reasons']['csp40']['en'] == m2.group(1)
      and p['matrix']['reasons']['erp']['en'] == ('they model the waveform of a stimulus-locked transient potential, '
                                                  'and this protocol\'s classes are not defined by one')
      and p['matrix']['reasons']['freq']['en'] == 'they need the stimulation frequencies, and this protocol has none')

    # Printed strings: the rule on the exact value equals formatFig on the stored double.
    ties, bad = [], []
    for field, fmt, raw, stored in printed:
        ex = exact_of(raw)
        n = ex * {'pct1raw': 10, 'num3': 1000, 'ppr1': 10, 'bnd1': 10}[fmt] * 2
        if n.denominator == 1 and n.numerator % 2 == 1:
            ties.append((fmt, stored, rule_string(ex, fmt)))
        if rule_string(ex, fmt) != site_string(stored, fmt):
            bad.append(f'{field}: {rule_string(ex, fmt)} vs {site_string(stored, fmt)}')
    a('printed', f'all {len(printed)} printed leaves print the exact value rounded half away from zero', not bad,
      '; '.join(bad[:3]))
    rt = p['rounding']
    a('ties', 'every half among the printed leaves is in rounding.ties with its printed string, and no other',
      sorted((t[0], t[1], t[2]) for t in ties) == sorted((t['fmt'], t['value'], t['prints']) for t in rt['ties']))
    a('ties-pinned', 'the plan’s ties for this payload print as pinned',
      {(t['fmt'], t['value'], t['prints']) for t in rt['ties']} >= {
          ('ppr1', -8.75, '−8.8 pp'), ('pct1raw', 52.75, '52.8%'), ('bnd1', -6.75, '−6.8'),
          ('ppr1', 0.25, '+0.3 pp'), ('ppr1', 8.75, '+8.8 pp'), ('ppr1', 9.25, '+9.3 pp'), ('bnd1', 3.25, '3.3'),
          ('ppr1', 6.75, '+6.8 pp'), ('bnd1', 10.75, '10.8'), ('bnd1', 16.75, '16.8'), ('bnd1', 3.75, '3.8'),
          ('bnd1', 0.25, '0.3'), ('bnd1', 6.25, '6.3'), ('bnd1', -0.75, '−0.8'), ('bnd1', 7.75, '7.8'),
          ('bnd1', -1.25, '−1.3'), ('bnd1', 5.25, '5.3'), ('pct1raw', 50.75, '50.8%'), ('pct1raw', 62.75, '62.8%')}
      and rt['helper_sha256'] == h((HERE / 'site_rounding.py').read_bytes()))
    a('fbcca-79', 'the 8-electrode FBCCA mean is the one shared value, stored raw',
      got_rows[('beta-8ch', 'fbcca')]['balanced_accuracy_pct'] == 79.08928571428571)

    # Caveats and notes.
    q1 = quotes(e1['results_handoff'], '## Caveats to print beside the numbers')
    cav = {x['id']: {c['id']: c for c in x['caveats']} for x in p['experiments']}
    a('caveats:e1', 'E1 prints c1, c2, c4, c5 and c6 as the handoff quotes them; c3 gives way to the D57 label',
      sorted(cav['e1']) == ['c1', 'c2', 'c4', 'c5', 'c6']
      and all(cav['e1'][f'c{i}']['text'] == q1[i][0] for i in (1, 2, 4, 5, 6))
      and cav['e1']['c2']['table'] == 'vs-cca' and cav['e1']['c4']['table'] == 'vs-eegnet')
    a('caveats:e2', 'E2 prints handoff items 1, 2 and 5 as quoted, item 9 as a row note; 4 is covered by E5 C4',
      sorted(cav['e2']) == ['c1', 'c2', 'c5'] and all(cav['e2'][f'c{i}']['text'] == q2[i][0] for i in (1, 2, 5))
      and cav['e2']['c5']['pages'] == ['/protocols/p300-target/', '/protocols/semantic-target/', '/protocols/sleep-scalp/']
      and next(x for x in p['experiments'] if x['id'] == 'e2')['caveats_covered'][0]['covered_by'] == 'E5 C4')
    rc5 = {c['id']: c['text'] for c in e5['interpretation_review']['caveats_beside_the_numbers']}
    c10 = 'Left empty: counts of people meeting a criterion print only for cohorts of 10 or more.'
    a('caveats:e5', 'E5 prints C1 (two sentences), C2, C4–C9 as reviewed and C10 in the D58 wording; C3 is structure',
      sorted(cav['e5'], key=lambda s: int(s[1:])) == ['C1', 'C2', 'C4', 'C5', 'C6', 'C7', 'C8', 'C9', 'C10']
      and rc5['C1'].startswith(cav['e5']['C1']['text'])
      and all(cav['e5'][k]['text'] == rc5[k] for k in ('C2', 'C4', 'C5', 'C6', 'C7', 'C8', 'C9'))
      and cav['e5']['C10']['text'] == c10 and 'n = 4' in od['quoted']['D58']
      and sum('Ten people' in c['text'] for x in p['experiments'] for c in x['caveats']
              if '/protocols/mi-rest/' in c['pages']) == 1)
    texts = [c['text'] for x in p['experiments'] for c in x['caveats']] + [
        r['note'] for t in p['tracks'] for r in t['rows'] if r['note']]
    a('instructions', 'no printed caveat or row note holds an owner-decision id or an exporter instruction',
      not any(DECISION_ID.search(s) or re.search(r'once for|\(cell note|already flagged', s, re.I) for s in texts))
    seeds = {e1['aggregate']['contrasts']['bootstrap']['seed'], e2['aggregate']['bootstrap']['seed'], 20260912, 20260919}
    a('seeds', 'no seed number in any E1 or E2 caveat or note, nor anywhere in the payload',
      not any(re.search(rf'(?<![0-9a-f]){s}(?![0-9a-f])', data.decode('utf-8')) for s in seeds))
    # Typed figures in E2 items 5 and 9 equal their leaves.
    br = next(b for b in e2['aggregate']['bridges_audit_record'] if b['track'] == 'semantic-target')
    d4 = next(c for c in e2['aggregate']['cells'] if c['track'] == 'p300-target' and c['method'] == 'deep4net')
    lo = exact_of(d4['interval_95_pct'][0])
    figs9 = sorted(x.replace(',', '') for x in FIG.findall(c9))
    want9 = sorted([half_away(lo, 2), half_away(lo, 1), half_away(lo - 50, 2), '50'])
    figs5 = FIG.findall(cav['e2']['c5']['text'])
    a('figures', 'E2 item 9 types the interval end at two and one decimals and its distance to 50; item 5 the drift',
      figs9 == want9 and figs5 == [half_away(exact_of(br['delta_pp']), 1)])

    # CSVs.
    # The protocol line of each row, typed from the sources again: E1 handoff item 1 after its first sentence;
    # E5 C1's second sentence; the released idle protocol's first line; E2 handoff item 1's first sentence for
    # the two networks only; an E2 CSP+LDA row's own aggregate note, first sentence (no training run there).
    def first_sentences(text, start, stop):
        parts = re.split(r'(?<=\.) +(?=[A-Z])', text.strip())
        return ' '.join(parts[start:stop])

    idle_protocol = next(x for x in mvp['tracks'] if x['id'] == 'idle')['protocol'][0]

    def want_line(track, j):
        if j['experiment'] == 'e1':
            return first_sentences(q1[1][0], 1, 3)
        if j['experiment'] == 'e5':
            return idle_protocol if track == 'idle' else first_sentences(rc5['C1'], 1, 2)
        if j['method'] in ('shallowfbcspnet', 'deep4net'):
            return first_sentences(q2[1][0], 0, 1)
        return first_sentences(notes[(track, 'csp-lda')], 0, 1)

    training = re.compile(r'AdamW|epoch|seed|training run', re.I)
    csp_lines = []
    csv_sha = {}
    for t in TRACKS:
        name = f'core-matrix-20261106-{t}.csv'
        raw = (PUB / name).read_bytes()
        csv_sha[name] = h(raw)
        rows = list(csv.DictReader(io.StringIO(raw.decode('utf-8'))))
        released_csv = list(csv.DictReader(io.StringIO(rel_bytes[f'site/public/data/{t}-results.csv'].decode('utf-8'))))
        cols = list(csv.DictReader(io.StringIO(raw.decode('utf-8'))).fieldnames)
        jrows = next(x for x in p['tracks'] if x['id'] == t)['rows']
        ok = cols[:22] == list(released_csv[0].keys()) and len(cols) == 36 and len(rows) == len(jrows)
        for r, j in zip(rows, jrows):
            idle = j.get('idle')
            pairs = [('primary_percent', idle['correct_command_pct'] if idle else j['balanced_accuracy_pct']),
                     ('secondary_value', idle['idle_false_activation_pct'] if idle else j['macro_f1']),
                     ('channels', j['channels']), ('participants', j['subjects'])]
            if not idle:
                pairs += [('descriptive_interval_low_percent', j['interval_95_pct'][0]),
                          ('descriptive_interval_high_percent', j['interval_95_pct'][1])]
            else:
                pairs += [('commands_detected', idle['commands_detected']),
                          ('idle_false_activations', idle['idle_false_activations'])]
            ok = ok and all(float(r[k]) == v for k, v in pairs)
            ok = ok and r['model'] == j['name'] and r['method_id'] == j['method'] and r['backend'] == j['backend']
            ok = ok and r['scoring_seconds'] == '' and r['always_abstain_participants'] == ''
            ok = ok and r['release_id'] == 'core-matrix-update-20261106' and r['experiment'] == j['experiment']
            ok = ok and all(r[k] == released_csv[0][k] for k in ('dataset', 'dataset_version', 'protocol_id', 'source',
                                                                  'license', 'license_url', 'attribution', 'scope'))
            ok = ok and (r['descriptive_interval_low_percent'] == '' if idle else True)
            ok = ok and r['protocol_line'] == want_line(t, j) != ''
            if j['experiment'] == 'e2' and j['method'] == 'csp-lda':
                csp_lines.append(r['protocol_line'])
        a(f'csv:{t}', f'{name}: the released columns then the release columns; every cell equals the JSON', ok)
    a('csv:protocol-line', 'each E2 CSP+LDA row’s protocol line is its own CSP recipe and names no training run',
      len(csp_lines) == 4 and all('CSP' in s and not training.search(s) for s in csp_lines))
    a('csv-names', 'no CSV is named *-results.csv or foundation-models-*.csv',
      not any(n.endswith('-results.csv') or n.startswith('foundation-models-') for n in csv_sha))

    # Absence.
    withheld = [c['secondary_mean_test_window_auroc'] for c in e5['aggregate']['idle']['idle']]

    def walk(v, path='$'):
        if isinstance(v, dict):
            for k, x in v.items():
                yield ('key', path, k)
                yield from walk(x, f'{path}.{k}')
        elif isinstance(v, list):
            for i, x in enumerate(v):
                yield from walk(x, f'{path}[{i}]')
        else:
            yield ('leaf', path, v)
    items = list(walk(p))
    nums = [v for kind, _, v in items if kind == 'leaf' and isinstance(v, (int, float)) and not isinstance(v, bool)]
    for name in csv_sha:
        for r in csv.DictReader(io.StringIO((PUB / name).read_text())):
            for v in r.values():
                try:
                    nums.append(float(v))
                except ValueError:
                    pass
    a('withheld', 'the idle mean test-window AUROC is no numeric leaf of the JSON or any CSV',
      not any(abs(x - w) < 1e-12 for x in nums for w in withheld))
    a('keys', 'no engineering or per-person key',
      not any(kind == 'key' and (k in REFUSED_KEYS or any(f in k for f in REFUSED_FRAGMENTS)) for kind, _, k in items))
    strs = [v for kind, _, v in items if kind == 'leaf' and isinstance(v, str)]
    csv_text = ''.join((PUB / n).read_text() for n in csv_sha)
    a('names', 'no private path, machine name or the thread rule’s words, in the JSON or the CSVs',
      not any(REFUSED_TEXT.search(s) or ROOTS.search(s) or STATION.search(s) for s in strs)
      and not (REFUSED_TEXT.search(csv_text) or ROOTS.search(csv_text) or STATION.search(csv_text)))
    a('words', 'no venue, update or ranking word, and no Han character',
      not any(VENUE.search(s) or UPDATE.search(s) or RANKED.search(s) or re.search(r'[一-鿿]', s) for s in strs))
    a('abstain', 'no count of people meeting a criterion: every abstain is empty',
      all(r['abstain'] is None for t in p['tracks'] for r in t['rows']))
    mtext = manifest_bytes.decode('utf-8')
    a('manifest-clean', 'the manifest holds no private path, machine name, venue word or the machine word',
      not (REFUSED_TEXT.search(mtext) or ROOTS.search(mtext) or STATION.search(mtext) or VENUE.search(mtext)))

    out = {
        'release_id': 'core-matrix-update-20261106',
        'schema': 'bci-report-core-matrix-v1',
        'audited_at': manifest['release_date'],
        'status': 'pass',
        'independence': ('This audit imports nothing from export_core_matrix_update.py or site_rounding.py: it reads '
                         'the served files, the manifest, the read-only record copies and the released files, and '
                         'computes every value, cell and printed string with its own code.'),
        'manifest_sha256': h(manifest_bytes),
        'export_sha256': h(data),
        'csv_sha256': csv_sha,
        'e2_included': True,
        'released_file_unchanged': {Path(k).name: v for k, v in files.items() if k.startswith('site/public/data/')},
        'counts': p['matrix']['counts'],
        'contrasts': len(got_c),
        'printed_leaves': len(printed),
        'ties': len(rt['ties']),
        'checks': a.checks,
    }
    text = json.dumps(out, indent=1, ensure_ascii=False) + '\n'
    if REFUSED_TEXT.search(text) or ROOTS.search(text) or STATION.search(text) or VENUE.search(text):
        raise AssertionError('the audit record itself holds a refused word')
    return out, text


def write_audit():
    out, text = run()
    EXPORT_AUDIT.write_text(text)
    return {k: out[k] for k in ('status', 'export_sha256', 'printed_leaves', 'ties', 'contrasts')} | {
        'checks': len(out['checks'])}


if __name__ == '__main__':
    print(json.dumps(write_audit(), indent=2))
