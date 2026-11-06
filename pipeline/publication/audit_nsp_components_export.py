"""Independent audit of nsp-components-update.json: every figure in the served file against the pinned records.

A separate program from export_nsp_components_update.py. It imports nothing from that export and nothing from
site_rounding.py: it reads the served bytes, the release manifest, the read-only record copies the manifest pins and the
released site files it pins, builds its own table of what every number, flag and null in the served file must be, and
compares the two one for one (type included):

- block 3's cells and contrasts from the stage A audit record (the export reads the stage A aggregate); block 1's cells
  and contrasts from the corrected C audit (the export reads the C aggregate); block 2's curves and contrasts from the
  supplement audit (the export reads the supplement aggregate);
- the probe means are the C interpretation's, recomputed here from the corrected C audit's diagnostics; the
  content-dependence drops are the C interpretation's, recomputed here from the corrected audit's test-split context
  diagnostics as one people-weighted mean over all jobs of a cell;
- counts from the audits' verification blocks, the seed-by-fold tables (read, never printed) and the comparator code;
- every printed leaf is stored as the rounding rule requires: this audit finds the halves with its own Fraction code,
  emulates the site's toFixed on the stored double, and checks both print the exact value rounded half away from zero,
  and that the payload's ties are exactly the halves found here;
- every figure written inside a sentence is the printed form of a leaf of the file;
- labels, limitation ids, the not-published list, the rights records, the NSP terms, the hashes and the checkpoints as
  run are checked as strings; the two served copies are one, and the served file names the manifest it was built from;
- nothing withheld (seed-by-fold, per-fold and per-job values, absolute cosines, spreads) and nothing private (paths,
  user, host and volume names, the authors) is in it; the forbidden lists of the plan are applied again here, the
  venue tokens through the digests of nsp_guard and the NSP plain-word list.

    python3 pipeline/publication/audit_nsp_components_export.py
"""
from __future__ import annotations

import hashlib
import html as _html
import json
import math
import re
from decimal import ROUND_HALF_EVEN, ROUND_HALF_UP, Decimal, localcontext
from fractions import Fraction
from pathlib import Path

import nsp_guard
from ssvep_followups.blocks_cca import REFUSED_TEXT

PROJECT = Path(__file__).resolve().parents[2]
REVIEW = PROJECT / 'research/publication_review_20261106'
MANIFEST = REVIEW / 'nsp-components-release-manifest.json'
AUDIT = REVIEW / 'nsp-components-export-audit.json'
INPUTS = REVIEW / 'inputs/nsp-components'
SERVED = (PROJECT / 'site/src/data/nsp-components-update.json',
          PROJECT / 'site/public/data/nsp-components-update.json')
ROUNDING_HELPER = PROJECT / 'pipeline/publication/site_rounding.py'
NULL = object()
MINUS = '−'

CELL_IDS = ['ResID0_Random', 'ResID1_Random', 'ResID0_Topology', 'ResID1_Topology']
CONTRAST_LABELS = {'ResID1_Topology-minus-ResID1_Random': ('primary', 'With ResID on: topology minus random'),
                   'ResID1_Topology-minus-ResID0_Topology': ('secondary', 'With topology: ResID on minus off'),
                   'ResID-by-geometry-interaction': ('secondary', 'ResID × geometry interaction')}
LIMITS = {'c': ['scale', 'intervals', 'convention', 'topology-rule', 'channel-identity', 'within-model'],
          'supplement': ['after-main-results', 'baseline', 'budgets', 'replay-scope'],
          'a': ['not-a-montage', 'refit-competing', 'directions-differ', 'mi-small', 'comparator-recipe',
                'not-nsp-weights']}
SHARED = ['eegmat-order', 'audit-scope']
NOT_RUN = ['stage-b', 'controls']
TOP_KEYS = ['schema_version', 'release_id', 'generated_at', 'status', 'publication', 'title', 'question', 'placement',
            'metric_units', 'scope', 'paper', 'c', 'supplement', 'a', 'not_run', 'shared_limitations', 'rights',
            'release_record', 'not_published', 'provenance', 'rounding']
CODE_SENTENCE = 'The local model follows the paper’s MIT-licensed reference code.'
RESEARCH_RELEASE = ('The study’s records mark it complete, independently audited and checked for interpretation; they '
                    'do not themselves authorise publication. Publication on the site rests on the site owner’s '
                    'decision of 2026-11-05.')
AUDIT_SENTENCE = ('A corrected auditor, checked independently, then passed all 60 jobs in double precision with the '
                  'same tolerances; the producer and the aggregate are unchanged.')
ARXIV_URL = 'https://arxiv.org/abs/2609.31167v1'
RULE = 'exact value rounded half away from zero at the printed precision'
# The printed format of each leaf, by path (this audit's own table; the site prints with entities.ts formatFig).
FORMATS = (
    (re.compile(r'\.balanced_accuracy_pct$'), 'pct2raw'),
    (re.compile(r'\.difference_pp$'), 'ppr2'),
    (re.compile(r'\.interval_95_pp\[[01]\]$'), 'sgr2'),
    (re.compile(r'^\$\.c\.probes\.cells\[\d+\]\.\w+_pct$'), 'pct1raw'),
    (re.compile(r'^\$\.c\.probes\.chance_pct\.channel$'), 'pct2raw'),
    (re.compile(r'^\$\.c\.probes\.chance_pct\.time$'), 'pct1raw'),
    (re.compile(r'^\$\.c\.content_dependence\.cells\[\d+\]\.native_minus_\w+$'), 'num3'),
    (re.compile(r'^\$\.paper\.setting_as_stated\.parameters$'), 'm2'),
)
PLACES = {'pct2raw': 2, 'pct1raw': 1, 'ppr2': 2, 'sgr2': 2, 'num3': 3, 'm2': 2, 'count': 0}
FORBIDDEN = {
    'distributed-training words': re.compile(r'DDP|DistributedDataParallel|\bwrapper\b|\bdispatch|\bgloo\b|\.module\b',
                                             re.I),
    'a seed-by-fold sign count': re.compile(r'\b9\s*(?:positive|of\s*15)|\b5\s*negative'
                                            r'|floating[- ]?(?:point\s*)?(?:zero|tie)|9/5/1', re.I),
    'the article platform': re.compile(r'\bmedium\b', re.I),
    'venue status words': re.compile(r'\bsubmi(?:ssions?|tted|t)\b|under review|review status|\baccepted\b|\brejected\b', re.I),
    'the thread figure': re.compile(r'\b55\s*%|\b0\.55\b'),
    'a placement stated by exclusion': re.compile(r'outside the pilot count|every leaderboard', re.I),
    'a private path': re.compile(r'/(?:Volumes|Users|home|mnt|media|private|tmp|srv|root|opt|var)/', re.I),
    'Han characters': re.compile(r'[　-〿㐀-鿿＀-￯]'),
}
VERSION = re.compile(r'(?<![./\w-])v\d+\b')
MONTH = re.compile(r'\b(?:January|February|March|April|May|June|July|August|September|October|November|December)\b')
VERBATIM = re.compile(r'^\$\.rights\.datasets\.(?:eegmat|ds003810)\.(?!published_here)')
REFUSED_KEYS = re.compile(r'^(?:fold|seed|folds_.*|seed_fold.*|all_seed.*|min.*|max(?!imum_scaled_error$).*|seal.*'
                          r'|resource.*|wall.*|cpu.*|rss.*|path|host|remote_root|owner_thread_id|positive_jobs|tokens'
                          r'|cosine_sum|mse|target_only_reference|.*_predictor|source_batch_vs_fixed_training_marginals'
                          r'|diagnostic_aggregates|equal_person_context_diagnostics|fold_mean_difference_pp'
                          r'|research_release_status|review_sha256|predictions|.*_unix.*|.*cosine.*)$', re.I)


class AuditFailure(Exception):
    pass


def check(ok, message):
    if not ok:
        raise AuditFailure(message)


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def leaves(value, trail='$'):
    if isinstance(value, dict):
        for k, v in value.items():
            yield from leaves(v, f'{trail}.{k}')
    elif isinstance(value, list):
        for i, v in enumerate(value):
            yield from leaves(v, f'{trail}[{i}]')
    else:
        yield trail, value


def all_strings(value, trail='$'):
    if isinstance(value, dict):
        for k, v in value.items():
            yield f'{trail}.<key>', k
            yield from all_strings(v, f'{trail}.{k}')
    elif isinstance(value, list):
        for i, v in enumerate(value):
            yield from all_strings(v, f'{trail}[{i}]')
    elif isinstance(value, str):
        yield trail, value


def all_keys(value):
    if isinstance(value, dict):
        for k, v in value.items():
            yield k
            yield from all_keys(v)
    elif isinstance(value, list):
        for v in value:
            yield from all_keys(v)


def is_num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def pick(rows, **match):
    found = [r for r in rows if all(r.get(k) == v for k, v in match.items())]
    check(len(found) == 1, f'{len(found)} source rows match {match}')
    return found[0]


# ---------------------------------------------------------------------------- printing, this audit's own code
def exact(x) -> Fraction:
    """A double at its exact binary value, snapped to twelve decimals; an int as it is."""
    if isinstance(x, int):
        return Fraction(x)
    with localcontext() as ctx:
        ctx.prec = 80
        return Fraction(Decimal(x).quantize(Decimal('1e-12'), rounding=ROUND_HALF_EVEN))


def half_away(q: Fraction, places: int) -> Fraction:
    scaled = abs(q) * 10 ** places
    n = math.floor(scaled + Fraction(1, 2))
    return Fraction(n, 10 ** places) * (1 if q >= 0 else -1)


def decimal_text(q: Fraction, places: int) -> str:
    n = abs(q) * 10 ** places
    check(n.denominator == 1, 'not a rounded value')
    s = str(n.numerator).rjust(places + 1, '0')
    return f'{s[:-places]}.{s[-places:]}' if places else s


def to_fixed(x: float, places: int) -> str:
    """Number.prototype.toFixed: the stored double's exact binary value, half up on its magnitude."""
    with localcontext() as ctx:
        ctx.prec = 80
        d = Decimal(abs(x)).quantize(Decimal(1).scaleb(-places), rounding=ROUND_HALF_UP)
    return ('-' if x < 0 else '') + format(d, 'f')


def dress(f, negative, zero, digits):
    if f in ('pct2raw', 'pct1raw'):
        return ('-' if negative else '') + digits + '%'
    if f in ('ppr2', 'sgr2'):
        sign = '' if zero else (MINUS if negative else '+')
        return sign + digits + (' pp' if f == 'ppr2' else '')
    if f == 'num3':
        return (MINUS if negative else '') + digits
    if f == 'm2':
        return digits + 'M'
    if f == 'count':
        return ('-' if negative else '') + f'{int(digits):,}'
    raise AuditFailure(f'no printed form for {f}')


def rule_text(value, f):
    """The exact value rounded half away from zero at the printed precision."""
    q = exact(value) / (10 ** 6 if f == 'm2' else 1)
    r = half_away(q, PLACES[f])
    return dress(f, q < 0, q == 0, decimal_text(r, PLACES[f]))


def site_text(value, f):
    """What formatFig prints for the stored double (toFixed on the IEEE value; toLocaleString for whole counts)."""
    if f == 'count':
        check(isinstance(value, int), 'a count is not a whole number')
        return f'{value:,}'
    x = float(value) / 1e6 if f == 'm2' else float(value)
    s = to_fixed(abs(x) if f in ('ppr2', 'sgr2', 'num3') else x, PLACES[f])
    return dress(f, value < 0, value == 0, s.lstrip('-'))


def snapped(raw, f):
    """The leaf the rounding rule stores: the half of the printed precision when the record's double lies within
    1e-9 of it and the half is exact in binary; else the record's double."""
    if isinstance(raw, int) or f in ('count', 'm2'):
        return raw, None
    step = Fraction(1, 10 ** PLACES[f])
    q = Fraction(raw)
    k = math.floor(q / step - Fraction(1, 2))
    lo, hi = (k + Fraction(1, 2)) * step, (k + Fraction(3, 2)) * step
    h = lo if abs(q - lo) <= abs(q - hi) else hi
    dyadic = h.denominator & (h.denominator - 1) == 0
    if abs(q - h) <= Fraction(1, 10 ** 9) and dyadic:
        value = float(h)
        tie = {'value': value, 'fmt': f, 'prints': rule_text(value, f)}
        if value != raw:
            tie['unsnapped'] = raw
        return value, tie
    return raw, None


def format_of(trail, value):
    for pattern, f in FORMATS:
        if pattern.search(trail):
            return f
    check(isinstance(value, int), f'{trail}: a measured figure with no printed format')
    return 'count'


# ---------------------------------------------------------------------------- sources
def sources(manifest):
    pins = manifest['records']['pins']
    check(manifest['records']['folder'] == 'research/publication_review_20261106/inputs/nsp-components/',
          'the manifest names another copy folder')
    s = {}
    for label, ref in pins.items():
        data = (INPUTS / ref['copy']).read_bytes()
        check(digest(data) == ref['sha256'], f'{label}: the copy is not the pinned bytes')
        s[label] = json.loads(data) if ref['copy'].endswith('.json') else data.decode('utf-8')
    s['published'] = {}
    for k, ref in manifest['published'].items():
        data = (PROJECT / ref['path']).read_bytes()
        check(digest(data) == ref['sha256'], f'{k}: the released file changed')
        s['published'][k] = json.loads(data)
    s['pins'] = {k: v['sha256'] for k, v in pins.items()}
    return s


def private_names(s):
    text = '\n'.join(v if isinstance(v, str) else json.dumps(v, ensure_ascii=False)
                     for k, v in s.items() if k.startswith('nsp.'))
    names = set()
    for m in re.finditer(r'/(?:home|mnt|Volumes|Users|media)/([^/\s"`\\]+)/([^/\s"`\\]+)', text):
        names |= set(m.groups())
    conn = s['nsp.studyState']['connectivity']
    for h in [a['host'] for a in conn['attempts_this_check']] + [conn['preferred_alias'], conn['resolved_hostname'],
                                                                 conn['remote_hostname_verified']]:
        names.add(h)
        names |= {p for p in h.split('.') if not p.isdigit()}
    return {n for n in names if len(n) >= 3 and n.lower() not in {'local', 'projects'}}


def author_words(s):
    block = re.search(r'<div class="ltx_authors">([\s\S]*?)</div>', s['nsp.arxiv']).group(1)
    words = set()
    for p in re.findall(r'ltx_personname">([^<]+)<', block):
        words |= {w for w in _html.unescape(p).split() if len(w) >= 2}
    for a in re.findall(r'ltx_role_affiliation"><span class="ltx_contact_name">Affiliation: </span>([^<]+)<', block):
        words.add(re.sub(r'\s*\(.*', '', a).strip())
        words.add(''.join(w[0] for w in a.split() if w[0].isupper() and w[0] != '('))
    check(len(words) >= 6, 'the authors were not read from the arXiv page')
    return words


# ---------------------------------------------------------------------------- the expected table
def expected_table(s, served):
    E = {}
    P = s['published']
    aA, aC, sA, ic = s['nsp.auditA'], s['nsp.auditC'], s['nsp.supplementAudit'], s['nsp.interpretationC']
    proto, code, html = s['nsp.protocol'], s['nsp.comparatorCode'], s['nsp.arxiv']

    def put(path, value):
        E[path] = NULL if value is None else value

    # placement
    for k, v in (('pointers_carry_figures', False), ('counted_in_pilots', False), ('leaderboard', False),
                 ('core_matrix_row', False), ('new_dataset_count', 0), ('new_model_count', 0)):
        put(f'$.placement.{k}', v)
    # paper: the setting as the pinned arXiv page states it
    m = re.search(r'The (\d+\.\d+)M-parameter Large model', html)
    put('$.paper.setting_as_stated.parameters', int(Fraction(m.group(1)) * 10 ** 6))
    put('$.paper.setting_as_stated.downstream_datasets', int(re.search(r'\b(\d+) downstream datasets', html).group(1)))
    for k, v in (('cited_only', True), ('reproduced', False), ('author_checkpoint_found', False)):
        put(f'$.paper.{k}', v)
    put('$.paper.reference_code.linked', False)
    # block 1: counts from the corrected audit's tables (read, never printed)
    seeds = {r['seed'] for r in aC['all_seed_fold_cell_summaries']}
    folds = {r['fold'] for r in aC['all_seed_fold_cell_summaries']}
    jobs = aC['sealed_jobs']
    arch = proto['stage_C']['architecture_proposal']
    v = aC['verification']
    model = {'layers': arch['n_layers'], 'width': arch['d_model'],
             'parameters': int(re.search(r'(?<!\d)(\d{7})(?!\d)',
                                         s['nsp.finalCheck']['numerical_content_review']['model_scope']).group(1)),
             'steps_per_job': v['training_manifest_steps_audited'] // jobs, 'cells': len(aC['all_cell_summaries']),
             'folds': len(folds), 'seeds': len(seeds), 'jobs': jobs}
    check(model['cells'] * model['folds'] * model['seeds'] == jobs, 'jobs are not cells × folds × seeds')
    for k, val in model.items():
        put(f'$.c.model.{k}', val)
    put('$.c.model.readout.alpha', int(re.search(r'ridge\(alpha=(\d+)\)',
                                                 proto['stage_A']['head_columns']['clean_to_intervention']).group(1)))
    ss = ic['study_scope']
    native, rate = map(int, re.search(r'native(\d+)→(\d+)Hz', s['nsp.handoff']).groups())
    cohort = {'people': aC['all_cell_summaries'][0]['people'], 'windows': ss['canonical_windows'],
              'window_seconds': ss['window_seconds'], 'channels': ss['channels'], 'native_hz': native,
              'sampling_hz': rate}
    for k, val in cohort.items():
        put(f'$.c.cohort.{k}', val)
    for i, cid in enumerate(CELL_IDS):
        r = pick(aC['all_cell_summaries'], condition=cid)
        put(f'$.c.cells[{i}].resid', cid.startswith('ResID1'))
        put(f'$.c.cells[{i}].balanced_accuracy_pct', r['equal_person_bac_pct'])
        put(f'$.c.cells[{i}].people', r['people'])
    margin = None
    for i, cid in enumerate(CONTRAST_LABELS):
        r = pick(aC['contrasts'], contrast=cid)
        lo, hi = r['descriptive_paired_subject_bootstrap_95ci_pp']
        put(f'$.c.contrasts[{i}].difference_pp', r['mean_difference_pp'])
        put(f'$.c.contrasts[{i}].interval_95_pp[0]', lo)
        put(f'$.c.contrasts[{i}].interval_95_pp[1]', hi)
        put(f'$.c.contrasts[{i}].interval_includes_zero', lo <= 0 <= hi)
        put(f'$.c.contrasts[{i}].reaches_practical_margin', abs(r['mean_difference_pp']) >= r['practical_margin_pp'])
        margin = r['practical_margin_pp']
    check(margin == 2.0, 'the practical convention changed')
    put('$.c.practical_margin_pp', int(margin))
    put('$.c.interval.draws', aC['bootstrap_draws'])
    put('$.c.interval.p_values', not ('No population-significance p-values' in proto['statistics']['uncertainty']))
    put('$.c.interval.multiplicity_correction', False)
    check('One predeclared C primary, two descriptive secondary' in proto['statistics']['multiple_comparisons'],
          'the protocol now corrects for multiplicity')
    # probes: the interpretation's means, recomputed from the corrected audit's diagnostics
    per_cell = {cid: [d for d in aC['diagnostic_aggregates'] if d['condition'] == cid] for cid in CELL_IDS}
    check({len(x) for x in per_cell.values()} == {15}, 'a cell does not hold fifteen jobs')
    put('$.c.probes.jobs_per_cell', 15)
    mech = {m['condition']: m for m in ic['mechanism_summary_by_cell']}
    put('$.c.probes.chance_pct.channel', mech[CELL_IDS[0]]['position_probe_15job_descriptive_summary']
        ['targets_channel']['chance_pct'])
    put('$.c.probes.chance_pct.time', mech[CELL_IDS[0]]['position_probe_15job_descriptive_summary']
        ['targets_time']['chance_pct'])
    check(abs(E['$.c.probes.chance_pct.channel'] * cohort['channels'] - 100) < 1e-9, 'the channel chance level')
    probe_keys = {'target_channel_pct': 'targets_channel', 'context_channel_pct': 'context_channel',
                  'target_time_pct': 'targets_time', 'context_time_pct': 'context_time'}
    for i, cid in enumerate(CELL_IDS):
        for out, src in probe_keys.items():
            want = mech[cid]['position_probe_15job_descriptive_summary'][src]['mean_pct']
            mine = sum(Fraction(j['position_probes'][src]['accuracy']) for j in per_cell[cid]) * 100 / 15
            check(abs(float(mine) - want) <= 1e-9, f'{cid} {src}: the probe mean does not recompute')
            put(f'$.c.probes.cells[{i}].{out}', want)
    put('$.c.content_dependence.within_model_only', True)
    for i, cid in enumerate(CELL_IDS):
        rows = [d for d in aC['equal_person_context_diagnostics'] if d['condition'] == cid]
        for out, key, other in (('native_minus_zero_signal', 'native_minus_zero_signal', 'zero_signal'),
                                ('native_minus_different_subject', 'native_minus_different_subject_mismatch',
                                 'different_subject_mismatch')):
            num = den = Fraction(0)
            for r in rows:
                t = {x['condition']: x for x in r['context_interventions'] if x['split'] == 'test'}
                n = t['native_guard']['people']
                num += n * (Fraction(t['native_guard']['equal_person_cosine']) - Fraction(t[other]['equal_person_cosine']))
                den += n
            want = mech[cid]['within_model_fixed_target_intervention_drops'][key]['equal_person_weighted_mean']
            check(abs(float(num / den) - want) <= 1e-6, f'{cid} {key}: the drop does not recompute')
            put(f'$.c.content_dependence.cells[{i}].{out}', want)
    first = s['nsp.auditC1']
    corr = s['nsp.auditorCorrection']
    put('$.c.audit.first_audit.kept', first['status'] == 'INCOMPLETE'
        and corr['final_code_bindings']['preserved_first_failed_audit']['sha256'] == s['pins']['nsp.auditC1'])
    unchanged = corr['source_diff_review']['unchanged']
    for k, val in (('jobs', jobs), ('task_heads', v['clean_heads_audited']),
                   ('diagnostic_heads', v['diagnostic_heads_audited']),
                   ('predictions_replayed', v['predictions_replayed']),
                   ('training_steps', v['training_manifest_steps_audited']),
                   ('encoder_recomputed', v['encoder_recomputed']),
                   ('optimizer_recomputed', v['optimizer_updates_recomputed']),
                   ('tolerance_relaxed', not any(x.startswith('all original rtol/atol') for x in unchanged)),
                   ('producer_unchanged', any(x.startswith('producer/') for x in unchanged)),
                   ('aggregate_unchanged', corr['final_code_bindings']['unchanged_C_aggregate']['sha256']
                    == s['pins']['nsp.aggregateC'] == aC['aggregate_sha256'])):
        put(f'$.c.audit.corrected_audit.{k}', val)
    # block 2: the supplement audit
    put('$.supplement.posthoc', sA['posthoc'])
    for i, b in enumerate(sA['fractions_percent']):
        put(f'$.supplement.budgets_pct[{i}]', b)
    put('$.supplement.comparisons_after_main_results', len(sA['contrasts']))
    put('$.supplement.random_init.optimizer', False)
    models = CELL_IDS + ['RandomInit']
    i = 0
    for model_ in models:
        for b in sA['fractions_percent']:
            r = pick(sA['curves'], model_type=model_, fraction_percent=b)
            put(f'$.supplement.curves[{i}].budget_pct', b)
            put(f'$.supplement.curves[{i}].balanced_accuracy_pct', r['equal_person_bac_pct'])
            i += 1
    i = 0
    for model_ in CELL_IDS:
        for b in sA['fractions_percent']:
            r = pick(sA['contrasts'], contrast=f'{model_}-minus-RandomInit', fraction_percent=b)
            lo, hi = r['descriptive_paired_subject_bootstrap_95ci_pp']
            put(f'$.supplement.trained_minus_random_init[{i}].budget_pct', b)
            put(f'$.supplement.trained_minus_random_init[{i}].difference_pp', r['mean_difference_pp'])
            put(f'$.supplement.trained_minus_random_init[{i}].interval_95_pp[0]', lo)
            put(f'$.supplement.trained_minus_random_init[{i}].interval_95_pp[1]', hi)
            put(f'$.supplement.trained_minus_random_init[{i}].interval_includes_zero', lo <= 0 <= hi)
            i += 1
    i = 0
    for b in sA['fractions_percent'][:-1]:
        for cid in CONTRAST_LABELS:
            r = pick(sA['contrasts'], contrast=cid, fraction_percent=b)
            lo, hi = r['descriptive_paired_subject_bootstrap_95ci_pp']
            put(f'$.supplement.mechanism[{i}].budget_pct', b)
            put(f'$.supplement.mechanism[{i}].difference_pp', r['mean_difference_pp'])
            put(f'$.supplement.mechanism[{i}].interval_95_pp[0]', lo)
            put(f'$.supplement.mechanism[{i}].interval_95_pp[1]', hi)
            put(f'$.supplement.mechanism[{i}].interval_includes_zero', lo <= 0 <= hi)
            i += 1
    rp = s['nsp.replay']
    check(rp['maximum_scaled_error'] == 0 and rp['status'] == 'PASS', 'the replay did not pass at zero error')
    for k, val in (('checkpoints', len(rp['cells'])), ('of_checkpoints', jobs), ('comparisons', rp['comparison_count']),
                   ('maximum_scaled_error', int(rp['maximum_scaled_error'])),
                   ('optimizer_replayed', 'no optimizer replay' not in sA['encoder_replay_scope']),
                   ('task_labels_read', rp['task_labels_read'])):
        put(f'$.supplement.replay.{k}', val)
    for k, val in (('new_heads', sA['new_heads_audited']), ('reused_heads', sA['reused_parent_heads_audited']),
                   ('predictions_replayed', sA['predictions_replayed'])):
        put(f'$.supplement.audit.{k}', val)
    # block 3: the stage A audit record
    draws = int(re.search(r'^DRAWS = (\d+)$', code, re.M).group(1))
    sets = dict(re.findall(r'"(\w+)": \((\d+, \d+, \d+)\)', re.search(r'^DATASETS = .*$', code, re.M).group(0)))
    for i, (task, key) in enumerate((('eegmat', 'primary'), ('mi', 'external_diagnostic'))):
        d = proto['data'][key]
        windows, channels, zeroed = map(int, sets[task].split(', '))
        check((windows, channels) == (d['windows'], d['channels']), f'{task}: the comparator code and the protocol')
        for k, val in (('people', d['people']), ('windows', windows), ('channels', channels), ('zeroed', zeroed)):
            put(f'$.a.cohorts[{i}].{k}', val)
    put('$.a.draws_per_window', draws)
    fp = P['foundationModels']['results']['foundation-models-v9']['frozen_probe']
    chance = {x['chance_level'] for x in fp if x['model'].startswith('eeg-fm-masking/')
              and x['protocol'] in ('arithmetic-rest', 'mi-rest')}
    check(chance == {0.5}, 'the two-class chance level')
    put('$.a.chance_pct', 50)
    i = 0
    for task in ('eegmat', 'mi'):
        for model_ in ('mae', 'jepa', 'bandpower'):
            for condition, column in (('clean', 'clean'), ('near', 'clean'), ('near', 'matched'), ('random', 'clean'),
                                      ('random', 'matched')):
                r = pick(aA['all_condition_summaries'], task=task, model=model_, condition=condition,
                         train_column=column)
                if condition == 'clean':
                    put(f'$.a.cells[{i}].head', None)
                put(f'$.a.cells[{i}].balanced_accuracy_pct', r['equal_person_bac_pct'])
                i += 1
    for i, r in enumerate(aA['contrasts']):
        lo, hi = r['descriptive_paired_subject_bootstrap_95ci_pp']
        put(f'$.a.contrasts[{i}].difference_pp', r['mean_difference_pp'])
        put(f'$.a.contrasts[{i}].interval_95_pp[0]', lo)
        put(f'$.a.contrasts[{i}].interval_95_pp[1]', hi)
        put(f'$.a.contrasts[{i}].interval_includes_zero', lo <= 0 <= hi)
    va = aA['verification']
    for k, val in (('heads', va['heads_audited']), ('predictions_replayed', va['predictions_replayed']),
                   ('encoder_recomputed', va['encoder_recomputed'])):
        put(f'$.a.audit.{k}', val)
    # rights
    put('$.rights.models.eeg-fm-masking.weights_distributed', False)
    return E


def clean_cells(s):
    """Which all-channel cells of the two encoders equal the released frozen-probe cells, recomputed here."""
    fp = s['published']['foundationModels']['results']['foundation-models-v9']['frozen_probe']
    equal, differ = [], []
    for model_ in ('mae', 'jepa'):
        for task, protocol in (('eegmat', 'arithmetic-rest'), ('mi', 'mi-rest')):
            here = pick(s['nsp.auditA']['all_condition_summaries'], task=task, model=model_, condition='clean',
                        train_column='clean')['equal_person_bac_pct']
            run = f'eeg-fm-masking/{model_}-r9cm-L2'
            pub = pick(fp, model=run, protocol=protocol)['balanced_accuracy']
            entry = {'checkpoint': run, 'protocol': protocol, 'file': 'foundation-models-update.json'}
            (equal if abs(Fraction(here) / 100 - Fraction(pub)) <= Fraction(1, 10 ** 9) else differ).append(entry)
    return equal, differ


# ---------------------------------------------------------------------------- strings
def string_checks(s, served, manifest):
    p = served
    check(list(p) == TOP_KEYS, 'the served file’s fields or their order')
    check((p['schema_version'], p['release_id'], p['generated_at'], p['status'], p['publication'])
          == ('bci-report-nsp-components-update-v1', 'nsp-components-update-20261106', '2026-11-06',
              'aggregate_preview', manifest['publication']), 'the identity of the served file')
    pl = p['placement']
    check((pl['page'], pl['anchor'], pl['after_anchor']) == ('/topics/pilot-studies/', 'nsp-components',
                                                             'eegmat-ten-second'), 'the placement')
    check(pl['blocks'] == [{'id': 'c', 'anchor': 'nsp-components-c'}, {'id': 'supplement',
                                                                      'anchor': 'nsp-components-supplement'},
                           {'id': 'a', 'anchor': 'nsp-components-a'}], 'the block order')
    check(pl['pointers_from'] == [{'page': '/topics/does-pretraining-help/', 'block': 'supplement'},
                                  {'page': '/methods/eeg-fm-masking/', 'block': 'a'},
                                  {'page': '/topics/fewer-electrodes/', 'block': 'a'}], 'the pointers')
    check('a panel of its own on the pilot studies page, after the counted pilots' in pl['text'].lower()
          and 'after the counted pilots' in p['release_record']['decision'], 'the placement is not stated positively')
    pa = p['paper']
    check((pa['name'], pa['arxiv_id'], pa['version'], pa['url'], pa['licence'], pa['licence_url'])
          == ('Neural State Prediction (NSP)', '2609.31167', 'v1', ARXIV_URL, 'CC BY-NC-ND 4.0',
              'https://creativecommons.org/licenses/by-nc-nd/4.0/'), 'the paper record')
    title = re.search(r'<title>([\s\S]*?)</title>', s['nsp.arxiv']).group(1)
    check(pa['title'] == re.sub(r'\s+', ' ', _html.unescape(title)).strip(), 'the paper title is not the arXiv title')
    check(pa['setting_as_stated']['pretraining_corpus'] == 'TUEG' and 'from TUEG' in s['nsp.arxiv'], 'the corpus')
    check([c['id'] for c in pa['components']] == ['resid', 'topology'] and pa['reference_code']['licence'] == 'MIT',
          'the components and the reference code')
    check([c['id'] for c in p['c']['cells']] == CELL_IDS
          and [c['geometry'] for c in p['c']['cells']] == ['random', 'random', 'topology', 'topology'], 'the cells')
    check([(c['id'], c['role'], c['label']) for c in p['c']['contrasts']]
          == [(k, *v) for k, v in CONTRAST_LABELS.items()], 'the contrast labels')
    check([c['id'] for c in p['c']['probes']['cells']] == CELL_IDS
          and [c['id'] for c in p['c']['content_dependence']['cells']] == CELL_IDS, 'the mechanism rows')
    check(p['c']['audit']['first_audit']['status'] == 'incomplete' and p['c']['audit']['corrected_audit']['status']
          == 'passed' and p['c']['audit']['text'].endswith(AUDIT_SENTENCE), 'the block 1 audit sentence')
    for block, ids in LIMITS.items():
        check([x['id'] for x in p[block]['limitations']] == ids, f'the {block} limitation ids')
    check([x['id'] for x in p['shared_limitations']] == SHARED and [x['id'] for x in p['not_run']] == NOT_RUN,
          'the shared limitations and the not-run list')
    check(p['not_run'][0]['text'].startswith('The paper’s own encoder: no author checkpoint was found'),
          'not run: the paper’s own encoder')
    models = CELL_IDS + ['RandomInit']
    check([(c['model'], c['budget_pct']) for c in p['supplement']['curves']]
          == [(m, b) for m in models for b in (10, 25, 100)], 'the curve order')
    check([c['model'] for c in p['supplement']['trained_minus_random_init']] == [m for m in CELL_IDS for _ in range(3)]
          and [c['id'] for c in p['supplement']['mechanism']] == list(CONTRAST_LABELS) * 2, 'the supplement rows')
    a = p['a']
    check([(e['id'], e['checkpoint']) for e in a['encoders']] == [('mae', 'eeg-fm-masking/mae-r9cm-L2'),
                                                                  ('jepa', 'eeg-fm-masking/jepa-r9cm-L2')]
          and a['comparator']['label'] == 'log band-power ridge (5 bands, visible channels)', 'the encoders and label')
    bands = re.search(r'^BANDS = (.*)$', s['nsp.comparatorCode'], re.M).group(1)
    edges = [tuple(map(int, x)) for x in re.findall(r'\((\d+), (\d+)\)', bands)]
    written = re.findall(r'(\d+)–(\d+)', a['comparator']['definition'])
    check([tuple(map(int, x)) for x in written] == edges and 'Hann' in a['comparator']['definition']
          and 'np.cos' in s['nsp.comparatorCode'] and 'ridge head (alpha 100)' in a['comparator']['definition'],
          'the comparator definition is not the pinned comparator code')
    check([(c['task'], c['model'], c['condition'], c['head']) for c in a['cells']]
          == [(t, m, c, h) for t in ('eegmat', 'mi') for m in ('mae', 'jepa', 'bandpower')
              for c, h in (('clean', None), ('near', 'fixed'), ('near', 'matched'), ('random', 'fixed'),
                           ('random', 'matched'))], 'the A table order')
    check([(c['task'], c['model'], c['contrast'], c['head'], c['role']) for c in a['contrasts']]
          == [(r['task'], r['model'], r['contrast'], 'fixed' if r['train_column'] == 'clean' else 'matched',
               r['role'].split('_')[0]) for r in s['nsp.auditA']['contrasts']], 'the A contrast rows')
    check([(c['task'], c['dataset'], c['protocol']) for c in a['cohorts']]
          == [('eegmat', 'EEGMAT', 'arithmetic-rest'), ('mi', 'ds003810', 'mi-rest')], 'the A cohorts')
    equal, differ = clean_cells(s)
    check(a['clean_equals_published'] == equal and a['clean_differs_from_published'] == differ,
          'the all-channel cells against the released frozen-probe cells')
    # rights
    r = p['rights']
    lm = s['published']['neurolmEegmat']['rights']['dataset']
    rv = s['published']['neurorvq']['rights']['datasets']['mi-rest']
    for key, rec in (('eegmat', lm), ('ds003810', rv)):
        mine = {k: v for k, v in r['datasets'][key].items() if k != 'published_here'}
        check(mine == {k: rec[k] for k in mine} and list(mine) == ['name', 'source', 'version', 'license', 'licenseUrl',
                                                                  'attribution', 'privacyReview', 'reviewedAt',
                                                                  'reviewBasis', 'rightsScope'],
              f'the {key} rights record is not the released one, word for word')
    fm = r['models']['eeg-fm-masking']
    mc = s['nsp.prepMetadata']['masking_contract']
    check((fm['paper'], fm['code_repository'], fm['code_revision'], fm['weights_licence'], fm['code_licence'])
          == ('https://arxiv.org/abs/2609.33487', mc['code']['url'], mc['code']['commit'], 'CC-BY-4.0', 'MIT'),
          'the eeg-fm-masking rights')
    check(r['terms'] == {'record': ARXIV_URL, 'paper': 'CC BY-NC-ND 4.0', 'code': 'MIT (reference code, not linked)',
                         'weights': 'none found in the sources checked'}, 'the NSP terms')
    check(r['summary'].count(CODE_SENTENCE) == 1 and not re.search(r'https?://', r['summary']), 'the rights summary')
    for _, u in leaves(r):
        if isinstance(u, str):
            for url in re.findall(r'https?://[^\s"<>)]+', u):
                check(not nsp_guard.refused(url, 'nsp') and not url.startswith('https://github.com/')
                      or url == mc['code']['url'], 'a code link other than eeg-fm-masking’s')
    # release record, not-published list and provenance
    rr = manifest['releaseRecord']
    check(p['release_record'] == {'date': rr['date'], 'decided': manifest['approval']['date'],
                                  'decision': rr['decision'], 'rights': rr['rights'],
                                  'research_release': rr['researchRelease'], 'binding': rr['binding']}
          and rr['researchRelease'] == RESEARCH_RELEASE and rr['rights'] == r['summary'], 'the release record')
    check(p['not_published'] == manifest['notPublished'] and p['not_published'][3]
          in s['published']['tenSecond']['not_published'], 'the not-published list')
    pins = s['pins']
    pv = p['provenance']
    check(pv['source_sha256'] == {'a': pins['nsp.aggregateA'], 'c': pins['nsp.aggregateC'],
                                  'supplement': pins['nsp.supplementAggregate']}
          and pv['audit_sha256'] == {'a': pins['nsp.auditA'], 'c_first': pins['nsp.auditC1'], 'c': pins['nsp.auditC'],
                                     'supplement': pins['nsp.supplementAudit'], 'replay': pins['nsp.replay']}
          and pv['interpretation_sha256'] == {'a': pins['nsp.interpretationA'], 'c': pins['nsp.interpretationC'],
                                              'c_auditor_correction': pins['nsp.auditorCorrection'],
                                              'final': pins['nsp.finalCheck'],
                                              'supplement': pins['nsp.supplementInterpretation'],
                                              'supplement_final': pins['nsp.supplementFinal'],
                                              'replay': pins['nsp.replayCheck']}
          and pv['protocol_sha256'] == {'main': pins['nsp.protocol'], 'supplement': pins['nsp.supplementProtocol']},
          'the provenance hashes')
    for run, key in (('eeg-fm-masking/mae-r9cm-L2', 'mae-r9cm-L2'), ('eeg-fm-masking/jepa-r9cm-L2', 'jepa-r9cm-L2')):
        c = mc['checkpoints'][key]
        check(pv['checkpoints_as_run'][run] == {'repository': 'https://huggingface.co/' + c['hf_repo'],
                                                'revision': c['hf_revision'], 'weights_sha256': c['weights_sha256']},
              f'{run}: the checkpoint as run')
    jepa = pick(s['published']['foundationModels']['results']['foundation-models-v9']['models'],
                id='eeg-fm-masking/jepa-r9cm-L2')
    check(jepa['revision'] is None and jepa['checkpoint_sha256'] is None, 'the released JEPA revision is resolved')
    check(pv['released_files_unchanged'] == ['mvp.json', 'foundation-models-update.json', 'pilot-studies-update.json',
                                             'neurolm-eegmat-update.json', 'neurorvq-update.json',
                                             'eegmat-ten-second-update.json'], 'the unchanged released files')
    check(sorted(pv['released_files_unchanged']) == sorted(Path(x['path']).name for x in manifest['published'].values()),
          'the unchanged released files are not the pinned ones')


def forbidden_checks(s, served):
    """The plan's forbidden lists, applied again here."""
    found = []
    for trail, text in all_strings(served):
        joined = re.sub(r'(?<=\d),(?=\d{3}(?!\d))', '', text)
        if nsp_guard.refused(text, 'nsp') or nsp_guard.refused(joined, 'nsp'):
            found.append(f'{trail}: a token of the NSP scope digests')
        if nsp_guard.CHECKPOINT_CLAIM.search(text):
            found.append(f'{trail}: a checkpoint claim')
        if nsp_guard.NSP_PLAIN_WORDS.search(text):
            found.append(f'{trail}: a word of the NSP plain-word list')
        if REFUSED_TEXT.search(text):
            found.append(f'{trail}: a refused host, path or thread token')
        for what, rx in FORBIDDEN.items():
            if rx.search(text):
                found.append(f'{trail}: {what}')
        if not VERBATIM.match(trail) and trail != '$.paper.version':
            if VERSION.search(text):
                found.append(f'{trail}: a version label')
            if MONTH.search(text):
                found.append(f'{trail}: a month name')
    for n in private_names(s):
        if re.search(rf'(?<![A-Za-z0-9]){re.escape(n)}(?![A-Za-z0-9])', json.dumps(served, ensure_ascii=False), re.I):
            found.append('a private user, host or volume name')
    for w in author_words(s):
        if re.search(rf'\b{re.escape(w)}\b', json.dumps(served, ensure_ascii=False), re.I):
            found.append('an author or affiliation')
    for k in all_keys(served):
        if REFUSED_KEYS.match(k) and k != 'maximum_scaled_error':
            found.append(f'a refused key {k}')
    for _, v in leaves(served):
        if isinstance(v, float) and v == 0.55:
            found.append('the thread figure as a value')
    people = [v for t, v in leaves(served) if t.endswith('.people')]
    if set(people) != {36, 10}:
        found.append('a count of people other than the two cohorts')
    check(not found, f'forbidden content: {found[:5]}')


def withheld(s):
    """Long floats of the fields never written: seed-by-fold and per-fold values, each job's diagnostics, absolute
    cosines and spreads (this audit's own reading)."""
    out = set()

    def take(v):
        for t, x in leaves(v):
            if isinstance(x, float) and math.isfinite(x) and x != round(x, 4) and not t.endswith(('.chance',
                                                                                                   '.chance_pct')):
                out.update({x, x * 100})
    aA, aC, sA, ic = s['nsp.auditA'], s['nsp.auditC'], s['nsp.supplementAudit'], s['nsp.interpretationC']
    for r in aA['contrasts'] + aC['contrasts'] + sA['contrasts']:
        take(r['fold_mean_difference_pp'] if 'fold_mean_difference_pp' in r else None)
    take(aC['all_seed_fold_cell_summaries'])
    take(aC['all_seed_fold_contrasts'])
    take(aC['diagnostic_aggregates'])
    take(aC['equal_person_context_diagnostics'])
    take(sA['all_seed_fold_curves'])
    take(ic['seed_fold_direction_summary'])
    take(ic['per_seed_equal_person_contrasts'])
    for m in ic['mechanism_summary_by_cell']:
        take(m['test_context_equal_person_weighted_cosine'])
        take(m['target_predictor_and_marginal_15job_summary'])
        for v in m['position_probe_15job_descriptive_summary'].values():
            take([v['min_pct'], v['max_pct']])
        for v in m['within_model_fixed_target_intervention_drops'].values():
            take([v['min_job'], v['max_job']])
    take(s['nsp.supplementInterpretation']['all12_trained_minus_init_seedfold_direction_summaries'])
    return out


def sentence_figures(served):
    """Every figure written inside a sentence of the limitations, the audit texts and the heads is the printed form
    of a leaf of the file."""
    printed = set()
    for t, v in leaves(served):
        if is_num(v) and not t.startswith('$.rounding'):
            f = format_of(t, v)
            printed.add(site_text(v, f))
            if isinstance(v, int):
                printed.add(f'{v:,}')
    n = 0
    texts = [x['text'] for b in ('c', 'supplement', 'a') for x in served[b]['limitations']]
    texts += [served['c']['audit']['text'], served['a']['heads']['matched']]
    for text in texts:
        for tok in re.findall(r'(?<![\w.])\d[\d,]*(?:\.\d+)?M?%?', text):
            bare = tok.rstrip('%')
            check(tok in printed or bare in printed, f'a figure in a sentence is no leaf of the file: {tok}')
            n += 1
    return n


# ---------------------------------------------------------------------------- the audit
def audit():
    manifest_bytes = MANIFEST.read_bytes()
    manifest = json.loads(manifest_bytes)
    served_bytes = [p.read_bytes() for p in SERVED]
    check(served_bytes[0] == served_bytes[1], 'the two served copies differ')
    served = json.loads(served_bytes[0])
    check(served['publication'] == manifest['publication'] == 'released', 'the switch is not released')
    check(served['provenance']['manifest_sha256'] == digest(manifest_bytes), 'the served file names another manifest')
    s = sources(manifest)
    E = expected_table(s, served)
    string_checks(s, served, manifest)
    forbidden_checks(s, served)

    found = {t: v for t, v in leaves(served) if not isinstance(v, str) and not t.startswith('$.rounding')}
    ties, strings_checked, compared = [], 0, 0
    for trail, value in found.items():
        check(trail in E, f'{trail}: a figure with no audit rule')
        want = E[trail]
        if want is NULL:
            check(value is None, f'{trail}: a null became {value!r}')
            compared += 1
            continue
        if is_num(want):
            f = format_of(trail, want)
            want, tie = snapped(want, f)
            if tie:
                ties.append({'leaf': trail, **tie})
            check(type(value) is type(want) and value == want, f'{trail}: {value!r} where the records give {want!r}')
            check(site_text(value, f) == rule_text(value, f), f'{trail}: printed {site_text(value, f)!r}, the rule '
                                                              f'gives {rule_text(value, f)!r}')
            strings_checked += 1
        else:
            check(type(value) is type(want) and value == want, f'{trail}: {value!r} where the records give {want!r}')
        compared += 1
    missing = [t for t in E if t not in found]
    check(not missing, f'expected figures missing from the served file: {missing[:3]}')
    rd = served['rounding']
    check(rd['rule'] == RULE and rd['helper_sha256'] == digest(ROUNDING_HELPER.read_bytes()), 'the rounding block')
    check(rd['ties'] == ties, 'the payload’s ties are not the halves this audit finds')
    for t in rd['ties']:
        check(site_text(t['value'], t['fmt']) == t['prints'] == rule_text(t['value'], t['fmt']), 'a tie prints wrong')

    published = {v for v in found.values() if is_num(v)}
    secret = withheld(s)
    shared = secret & published
    approved = {v for t, v in found.items() if is_num(v) and re.search(r'\.(?:balanced_accuracy_pct|difference_pp)$', t)}
    check(shared <= approved and len(shared) == 3, 'a withheld value reached the served file, or the coincidences '
                                                   'with approved figures changed')
    figures_in_text = sentence_figures(served)
    blob = served_bytes[0].decode()
    check(not re.search(r'/(?:Volumes|Users|home|mnt|media|private|root)/', blob), 'a private path')

    result = {
        'status': 'pass', 'release_id': served['release_id'],
        'export_sha256': digest(served_bytes[0]), 'manifest_sha256': digest(manifest_bytes),
        'auditor': 'pipeline/publication/audit_nsp_components_export.py',
        'independence': ('A separate program from the export, importing nothing from it or from the rounding helper. '
                         'Block 3 is read from the stage A audit record, block 1 from the corrected C audit and block 2 '
                         'from the supplement audit (the export reads the three aggregates). Probe means and '
                         'content-dependence drops are the C interpretation’s values, recomputed here from the '
                         'corrected audit’s diagnostics with exact fractions; counts come from the audits’ verification '
                         'blocks, their seed-by-fold tables (read, never printed) and the pinned comparator code.'),
        'figures_checked': compared, 'printed_strings_checked': strings_checked, 'figures_in_sentences': figures_in_text,
        'ties': len(ties), 'withheld_values_checked_absent': len(secret - shared),
        'coincidences_with_approved_figures': len(shared),
        'checks': [
            'the two served copies are byte-identical, the switch is released, and the served file names the manifest '
            'it was built from',
            'every number, flag and null in the served file has an expected value derived here from the pinned records, '
            'type included, and every expected value is in the file',
            'every printed leaf prints its exact value rounded half away from zero: halves found with exact fractions, '
            'the site’s toFixed emulated on the stored double, and the payload’s ties equal to the halves found here',
            'every figure written inside a limitation, an audit sentence or the refitted-head sentence is the printed '
            'form of a leaf of the file',
            'labels, limitation ids, the not-run list, the comparator definition against the pinned comparator code, '
            'the dataset rights records word for word, the NSP terms, the release record, the not-published list, the '
            'hashes and the checkpoints as run are checked as strings',
            'which all-channel cells equal the released frozen-probe cells is recomputed from the stage A audit record '
            'and the released file',
            'no seed-by-fold, per-fold or per-job value, absolute cosine or spread in the served file beyond the '
            'approved figures that equal one by coincidence',
            'no token of the NSP scope digests, checkpoint claim, word of the NSP plain-word list, refused host, path or '
            'thread token, private user, host or volume name, author or affiliation, distributed-training word, '
            'seed-by-fold sign count, article platform, venue status word, version label or month name',
        ],
        'audit_bindings': {
            'bound': ['every figure: equal to a pinned record leaf, or recomputed here from pinned record leaves',
                      'the released files the export compares with: pinned by SHA-256 in the manifest'],
            'not_bound': ['prose beyond the strings named above is checked by the export',
                          'the encoders, the training and the sealed features: the research audits replayed heads and '
                          'predictions from sealed features and did not rerun them'],
        },
    }
    found_words = [f for _, x in all_strings(result) for f in nsp_guard.string_findings(x, 'nsp')]
    check(not found_words and not any(REFUSED_TEXT.search(x) for _, x in all_strings(result)),
          'the audit’s own words')
    return result


def write_audit():
    result = audit()
    AUDIT.write_text(json.dumps(result, indent=2, ensure_ascii=False) + '\n')
    return result


if __name__ == '__main__':
    print(json.dumps(write_audit(), indent=2, ensure_ascii=False))
