"""Release the NSP component study, aggregate-only, as one panel of its own on the pilot-studies page.

Three blocks, read from records the release manifest pins by SHA-256 (owner decisions D36, D41, D45, D46, D63):
- block 1 (c): a model of 1,378,105 parameters trained here on EEGMAT with each of the two target components of Neural
  State Prediction (target residualisation, ResID; topology-separated context) on or off: four cells, five
  participant-disjoint folds, three paired seeds, sixty jobs; the three contrasts fixed in advance, the channel and
  time probe means over the fifteen jobs of each cell, and the within-model content-dependence drops of mean cosine;
- block 2 (supplement): the four trained cells against the same model never trained, with ridge heads fitted on 10,
  25 or 100 percent of the outer-training windows, analysed after the main results were known; the sampled forward
  replay;
- block 3 (a): channels zeroed at the input of two published eeg-fm-masking encoders and of a log band-power ridge on
  EEGMAT and ds003810, read by the head trained on clean windows (kept) or by a head refitted on zeroed windows.

Every input is a read-only copy under research/publication_review_20261106/inputs/nsp-components/ (owner decision D59,
plan M33), named neutrally and checked against the manifest pin before it is read; when the local label map is
present, the original record is checked against the same pin and a missing copy is made from it. No research record
is edited or deleted. The copies carry private storage paths and host names, so they are pinned and checked, never
published.

What this export refuses (plan areas/nsp.md §1.6, M7, M31, M43):
- per-person, per-fold, per-seed and per-window values, seed-by-fold results and their direction counts, each job's
  diagnostics and their spread, absolute cosines, features, heads, predictions, checkpoints, by key and by value
  (every long float of the never-written fields; the two values that equal an approved figure by coincidence are the
  approved figures);
- a release without the PASS chains of the three parts, a first block-1 audit that is no longer the incomplete one, a
  research record that claims publication authority, a figure that differs from its second record, an A cell on all
  channels that is not the published frozen-probe cell, a JEPA revision already resolved in the released file;
- the tokens of nsp_guard (SITEWIDE and NSP_SCOPE digests, CHECKPOINT_CLAIM, the NSP plain-word list) on every key
  and string of the payload, the manifest and the export audit; private paths and the user, host and volume names
  read at run time from the pinned records; the authors and their affiliation, read at run time from the pinned arXiv
  page; distributed-training words, the seed-by-fold sign count, the article platform, venue status words, the thread
  figure, version labels, update words and month names in prose, and unsupported claims unless negated.

    python3 pipeline/publication/export_nsp_components_update.py
"""
from __future__ import annotations

import html as _html
import json
import math
import os
import re
import shutil
from decimal import Decimal
from fractions import Fraction
from pathlib import Path

import nsp_guard
import site_rounding
from export_evidence_update import require, sha
from export_snapshot import validate_public
from ssvep_followups.blocks_cca import REFUSED_TEXT

PROJECT = Path(__file__).resolve().parents[2]
REVIEW = PROJECT / 'research/publication_review_20261106'
MANIFEST = REVIEW / 'nsp-components-release-manifest.json'
EXPORT_AUDIT = REVIEW / 'nsp-components-export-audit.json'
INPUTS = REVIEW / 'inputs/nsp-components'
LABEL_MAP = INPUTS / 'label-map.json'
OUTPUTS = (PROJECT / 'site/src/data/nsp-components-update.json',
           PROJECT / 'site/public/data/nsp-components-update.json')
RELEASE_ID = 'nsp-components-update-20261106'
SCHEMA = 'bci-report-nsp-components-update-v1'
FILE = 'nsp-components-update.json'
NEUTRAL_OWNER = 'research/publication_review_20261106/owner-decisions.json'
LOCAL_OWNER = 'research/site_round_20261105/owner-decisions.json'
QUOTED = ('D36', 'D41', 'D45', 'D46', 'D63')
LOCAL_KEYS = {'D36': ('D36',), 'D41': ('defaults_stated_to_owner', 'D41 (Q3)'),
              'D45': ('defaults_stated_to_owner', 'D45 (Q14)'), 'D46': ('defaults_stated_to_owner', 'D46 (seed rule)'),
              'D63': ('D63',)}
# Phrases each neutral sentence and the owner's own text must both state (case-insensitive), so the neutral copy
# still restates the decision; the owner's text is read in memory only and never written.
RESTATES = {
    'D36': ('2609.31167', 'behind a release switch', 'per-seed or per-fold'),
    'D41': ('log band-power ridge (5 bands, visible channels)', 'step 3', 'foundation-models-update.json'),
    'D45': ('cohorts of 10 or more', 'independent audit'),
    'D46': ('per-seed', 'seed range', 'seed-averaged'),
    'D63': ('MIT-licensed reference code', 'MIT (reference code, not linked)'),
}

LABELS = ('nsp.protocol', 'nsp.aggregateA', 'nsp.auditA', 'nsp.interpretationA', 'nsp.gateA', 'nsp.aggregateC',
          'nsp.auditC1', 'nsp.auditorCorrection', 'nsp.auditC', 'nsp.interpretationC', 'nsp.finalCheck',
          'nsp.supplementProtocol', 'nsp.supplementAggregate', 'nsp.supplementAudit', 'nsp.supplementCrosscheck',
          'nsp.supplementInterpretation', 'nsp.supplementFinal', 'nsp.replay', 'nsp.replayCheck', 'nsp.replayCodeCheck',
          'nsp.studyState', 'nsp.delivery', 'nsp.supplementDelivery', 'nsp.handoff', 'nsp.addendum',
          'nsp.codeInventory', 'nsp.codeReceipt', 'nsp.arxiv', 'nsp.prepMetadata', 'nsp.comparatorCode')
PUBLISHED = ('foundationModels', 'neurolmEegmat', 'neurorvq', 'coreMatrix', 'pilotStudies', 'tenSecond')
# Research decision codes: checked here, in memory; the manifest records decision_ok, the payload records nothing.
DECISION_CODES = {
    'nsp.interpretationA': ('PASS_INTERPRETATION_WITH_BOUNDED_CLAIMS', 'prefix'),
    'nsp.interpretationC': ('PASS_QUALIFIED_LOCAL_RESULT_INTERPRETATION_AND_HANDOFF_REVIEW', 'exact'),
    'nsp.supplementInterpretation': ('PASS_QUALIFIED_POSTHOC_SUPPLEMENT_INTERPRETATION_AND_ADDENDUM_HANDOFF', 'exact'),
}
RESEARCH_STATUS_LABELS = tuple(DECISION_CODES)

CELLS = ('ResID0_Random', 'ResID1_Random', 'ResID0_Topology', 'ResID1_Topology')
RANDOM_INIT = 'RandomInit'
C_CONTRASTS = (('ResID1_Topology-minus-ResID1_Random', 'primary', 'With ResID on: topology minus random'),
               ('ResID1_Topology-minus-ResID0_Topology', 'secondary', 'With topology: ResID on minus off'),
               ('ResID-by-geometry-interaction', 'secondary', 'ResID × geometry interaction'))
PROBES = (('targets_channel', 'target_channel_pct'), ('context_channel', 'context_channel_pct'),
          ('targets_time', 'target_time_pct'), ('context_time', 'context_time_pct'))
DROPS = (('native_minus_zero_signal', 'zero_signal', 'native_minus_zero_signal'),
         ('native_minus_different_subject_mismatch', 'different_subject_mismatch', 'native_minus_different_subject'))
A_TASKS = (('eegmat', 'EEGMAT', 'arithmetic-rest', 'primary', 'EEGMAT'),
           ('mi', 'ds003810', 'mi-rest', 'external_diagnostic', 'ds003810'))
A_MODELS = ('mae', 'jepa', 'bandpower')
A_COLUMNS = (('clean', None), ('near', 'fixed'), ('near', 'matched'), ('random', 'fixed'), ('random', 'matched'))
HEAD = {'clean': 'fixed', 'matched': 'matched'}
CHECKPOINTS = (('mae', 'mae-r9cm-L2', 'eeg-fm-masking/mae-r9cm-L2', 'eeg-fm-masking MAE (r = 9 cm, L = 2)'),
               ('jepa', 'jepa-r9cm-L2', 'eeg-fm-masking/jepa-r9cm-L2', 'eeg-fm-masking JEPA (r = 9 cm, L = 2)'))

ARXIV_ID = '2609.31167'
ARXIV_URL = 'https://arxiv.org/abs/2609.31167v1'
ARXIV_CITE = 'arXiv:2609.31167v1'
PAPER_NAME = 'Neural State Prediction (NSP)'
PAPER_LICENCE = 'CC BY-NC-ND 4.0'
PAPER_LICENCE_URL = 'https://creativecommons.org/licenses/by-nc-nd/4.0/'
PAPER_PHRASES = ('The 42.83M-parameter Large model', 'from TUEG', '30 downstream datasets')
CODE_SENTENCE = 'The local model follows the paper’s MIT-licensed reference code.'
CODE_TERMS = 'MIT (reference code, not linked)'
WEIGHTS_TERMS = 'none found in the sources checked'
PLACEMENT_PHRASE = 'a panel of its own on the pilot studies page, after the counted pilots'
COMPARATOR_LABEL = 'log band-power ridge (5 bands, visible channels)'
FM_REPO = 'https://github.com/PierreGtch/eeg-fm-masking'
HF = 'https://huggingface.co/'

TITLE = 'A separate panel: the components of Neural State Prediction, tested locally'
QUESTION = ('Do the target components Neural State Prediction proposes change decoding in a small model trained here, '
            'and how much of a frozen encoder’s drop under zeroed channels returns when its head is refitted?')
PLACEMENT_TEXT = ('A panel of its own on the pilot studies page, after the counted pilots, in three blocks: the local '
                  'component model, the trained model against the same model never trained, and channels zeroed on two '
                  'published encoders and a log band-power ridge; the pointers from three pages carry no figures.')
METRIC_UNITS = ('balanced accuracy and probe accuracy are in percent; paired differences and their interval bounds are '
                'in percentage points; content-dependence drops are differences of mean cosine similarity between a '
                'model’s predictions and its own fixed Target, without a unit; counts of people, windows, channels, '
                'jobs, steps, heads, predictions and draws are whole numbers')
SCOPE = ('One small model trained here on EEGMAT with each of the two NSP target components on or off, the same model '
         'never trained, and two published frozen eeg-fm-masking encoders with a log band-power ridge under zeroed '
         'channels. Every score is an equal-person mean on people held out whole; each difference carries a '
         'descriptive paired-participant bootstrap interval.')
COMPONENTS = (('resid', 'Target residualisation (ResID)',
               'Subtracts the additive channel and time means from the prediction target; every cell keeps the same '
               'feature standardisation.'),
              ('topology', 'Topology-separated context',
               'Hides the target’s nearest channels and neighbouring time steps from the visible context.'))
TOPOLOGY_RULE = ('Topology follows the reference code’s rule: a spatial expansion to each target channel and its two '
                 'nearest neighbours, then a temporal expansion of one step either side, cross terms included; the '
                 'random control hides as many other positions chosen at random.')
INTERVAL_KIND = 'descriptive paired participant bootstrap'
CONDITIONAL_ON = 'the fixed out-of-fold predictions, the overlapping training folds and the paired seeds'
WEIGHTING = ('Held-out test people only: within each seed the folds are weighted by their test people, then the paired '
             'seeds are averaged.')
FIRST_AUDIT_CAUSE = 'The auditor’s own reference rounded a training-only statistic in single precision.'
RANDOM_INIT_DEFINITION = ('The same architecture from the same initial states as the four trained cells, never trained, '
                          'read by the same ridge head.')
BUDGET_RULE = ('Each fold fixes one subset of its outer-training windows for each budget, stratified by person and '
               'class, nested across budgets and shared by every seed and model; the scaler and the ridge head are '
               'fitted on that subset alone.')
COMPARATOR_DEFINITION = ('five log band powers per visible channel (1–4, 4–8, 8–13, 13–30 and 30–45 Hz, from a Hann '
                         'periodogram of each two-second window at 200 Hz) with an indicator for each zeroed channel, '
                         'read by the same ridge head (alpha 100)')
A_HEADS_FIXED = 'The scaler and ridge head trained on clean windows, kept fixed for the zeroed windows.'
NOT_RUN = (
    ('stage-b', 'The paper’s own encoder: no author checkpoint was found in the sources checked (the paper, its '
                'reference code, and model and code searches).'),
    ('controls', 'The discriminating controls the design names: shuffled coordinates and distance-matched random '
                 'context; normalisation-only, channel-only and time-only ResID; batch-partner and global-statistics '
                 'controls; spectrum- and power-matched mismatch; regulariser controls; a subject-identity probe; longer '
                 'or larger training and other cohorts.'),
)
SHARED_LIMITATIONS = (
    ('eegmat-order', 'EEGMAT’s recording order (rest before arithmetic), the source’s prior ICA cleaning and EEGMAT’s '
                     'use as a development cohort are stated in the NeuroLM panel and bind all three blocks.'),
    ('audit-scope', 'The numeric audits replayed heads, predictions and summaries from sealed features; they did not '
                    'rerun the encoders or the training, and the historical raw recordings were not re-hashed.'),
)
RESEARCH_RELEASE = ('The study’s records mark it complete, independently audited and checked for interpretation; they '
                    'do not themselves authorise publication. Publication on the site rests on the site owner’s '
                    'decision of 2026-11-05.')
RIGHTS_SUMMARY = ('EEGMAT keeps its released record: Open Data Commons Attribution License 1.0, aggregate results only. '
                  'ds003810 keeps its released record: CC0-1.0, aggregate results only. eeg-fm-masking’s weights are CC '
                  'BY 4.0 (cite arXiv:2609.33487) and its code is MIT. The NSP paper, arXiv:2609.31167v1, is CC BY-NC-ND '
                  '4.0 and is cited only; nothing from it is reproduced. ' + CODE_SENTENCE + ' No weights are '
                  'distributed, and no endorsement by the authors of either paper is implied.')
PUBLISHED_HERE = {
    'eegmat': ('Reused unchanged from the released record of the same recordings. Published here for the NSP component '
               'panel: equal-person balanced accuracies, paired differences with their participant-bootstrap '
               'intervals, probe and cosine-drop means over jobs, and cohort counts; no per-person, per-fold, per-seed '
               'or per-window value.'),
    'ds003810': ('Reused unchanged from the released record of the same recordings. Published here for block 3 of the '
                 'NSP component panel: equal-person balanced accuracies, paired differences with their '
                 'participant-bootstrap intervals, and cohort counts; no per-person, per-fold or per-window value.'),
}
DATASET_FIELDS = ('name', 'source', 'version', 'license', 'licenseUrl', 'attribution', 'privacyReview', 'reviewedAt',
                  'reviewBasis', 'rightsScope')
NOT_PUBLISHED_PHRASES = ('Per-person, per-fold, per-seed and per-window values', 'seed-by-fold results',
                         'participant identifiers', 'the selected label rows', 'fitted heads, predictions, checkpoints',
                         'Any figure or text of the NSP paper, which is cited only.',
                         'Compute, hosts, storage, paths, run times and memory.')
RELEASED_FILES_UNCHANGED = ('mvp.json', 'foundation-models-update.json', 'pilot-studies-update.json',
                            'neurolm-eegmat-update.json', 'neurorvq-update.json', 'eegmat-ten-second-update.json')

# ---------------------------------------------------------------------------- refusals (plan §1.6.8, M7, M43)
REFUSED_KEYS = {'fold', 'seed', 'fold_mean_difference_pp', 'all_seed_fold_cell_summaries', 'all_seed_fold_contrasts',
                'all_seed_fold_curves', 'diagnostic_aggregates', 'equal_person_context_diagnostics', 'positive_jobs',
                'seed_fold_direction_summary', 'tokens', 'cosine_sum', 'mse', 'target_only_reference',
                'local_signal_predictor', 'position_only_predictor', 'source_batch_vs_fixed_training_marginals',
                'path', 'host', 'remote_root', 'owner_thread_id', 'research_release_status', 'review_sha256',
                'mean_cosine', 'per_seed_equal_person_contrasts'}
REFUSED_KEY_PREFIXES = ('folds_', 'min', 'max', 'seal', 'resource', 'wall', 'cpu', 'rss', 'seed_fold', 'all_seed')
REFUSED_KEY_PARTS = ('_unix', 'cosine', 'per_person', 'per_fold', 'per_seed', 'per_window', 'prediction_', 'feature')
ALLOWED_KEYS = {'maximum_scaled_error', 'draws_per_window'}
DISTRIBUTED = re.compile(r'DDP|DistributedDataParallel|\bwrapper\b|\bdispatch|\bgloo\b|\.module\b', re.IGNORECASE)
SIGN_COUNT = re.compile(r'\b9\s*(?:positive|of\s*15)|\b5\s*negative|floating[- ]?(?:point\s*)?(?:zero|tie)|9/5/1',
                        re.IGNORECASE)
PLATFORM = re.compile(r'\bmedium\b', re.IGNORECASE)
VENUE_STATUS = re.compile(r'\bsubmi(?:ssions?|tted|t)\b|under review|review status|\baccepted\b|\brejected\b', re.IGNORECASE)
COMMENTER = re.compile(r'\b55\s*%|\b0\.55\b', re.IGNORECASE)
VERSION_LABEL = re.compile(r'(?<![./\w-])v\d+\b')
UPDATE_MARKER = re.compile(r'(?<![\w-])(?:updated?|added|newly)(?![\w.-])|\bsince \d|\brun on \d|\bsnapshot \d'
                           r'|\bgenerated \d', re.IGNORECASE)
MONTH_LABEL = re.compile(r'\b(?:January|February|March|April|May|June|July|August|September|October|November|'
                         r'December)\b')
CLAIMS = re.compile(r'reproduc|replicat|disprov|falsif|refut|significan|equivalen|de-identif|identity-invariant'
                    r'|shortcut|never released|label cost|acquisition cost|state[- ]of[- ]the[- ]art|\bbest\b|\brank'
                    r'|outperform|\bbeat|superior|\bbetter\b', re.IGNORECASE)
NEGATION = re.compile(r"\b(?:not|no|never|nor|neither|without|cannot|none|nothing|outside)\b|n't\b", re.IGNORECASE)
NEGATIVE_PLACEMENT = re.compile(r'outside the pilot count|every leaderboard', re.IGNORECASE)
DECISION_ID = re.compile(r'(?<![\w-])D\d{1,2}(?![\w-])')
LOCAL_ROOTS = re.compile(r'/(?:Volumes|Users|home|mnt|media|private|tmp|srv|root|opt|var)/|(?:^|[\s(])~/', re.IGNORECASE)
HAN = re.compile(r'[　-〿㐀-鿿＀-￯]')
URL = re.compile(r'https?://[^\s"<>)]+')
# The released dataset records are copied as they are (they carry dates, a month name and a snapshot number).
VERBATIM = re.compile(r'^\$\.rights\.datasets\.(?:eegmat|ds003810)\.(?:name|source|version|license|licenseUrl'
                      r'|attribution|privacyReview|reviewedAt|reviewBasis|rightsScope)\b')
# Fields that are names or identifiers, not prose: the paper's title (the paper's own words), its version tag.
NOT_PROSE = re.compile(r'^\$\.(?:paper\.(?:title|version|url|licence_url|arxiv_id)|schema_version|release_id'
                       r'|provenance\.|rounding\.)')
TRIVIAL = {0.0, 0.5, 1.0, 2.0, 100.0}


# ---------------------------------------------------------------------------- helpers
def number(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)


def walk(value, trail='$'):
    """(trail, leaf) for every leaf; keys are not leaves."""
    if isinstance(value, dict):
        for k, v in value.items():
            yield from walk(v, f'{trail}.{k}')
    elif isinstance(value, list):
        for i, v in enumerate(value):
            yield from walk(v, f'{trail}[{i}]')
    else:
        yield trail, value


def keys(value, trail='$'):
    if isinstance(value, dict):
        for k, v in value.items():
            yield trail, k
            yield from keys(v, f'{trail}.{k}')
    elif isinstance(value, list):
        for i, v in enumerate(value):
            yield from keys(v, f'{trail}[{i}]')


def strings(value):
    """Every string of a JSON value, keys included, with its trail."""
    for trail, k in keys(value):
        yield f'{trail}.<key>', str(k)
    for trail, v in walk(value):
        if isinstance(v, str):
            yield trail, v


def numbers(value):
    return [v for _, v in walk(value) if number(v)]


def long_float(v):
    return isinstance(v, float) and math.isfinite(v) and v != round(v, 4)


def flat(text):
    return re.sub(r'\s+', ' ', text).strip()


def fmt(value, f):
    """A figure as the site prints it (entities.ts formatFig, emulated by the one rounding helper)."""
    return site_rounding.site(value, f)


def same(a, b, tol, label):
    require(abs(a - b) <= tol, f'{label}: {a!r} and {b!r} differ by more than {tol}')


def one(rows, label, **match):
    found = [r for r in rows if all(r.get(k) == v for k, v in match.items())]
    require(len(found) == 1, f'{label}: {len(found)} rows match {match}')
    return found[0]


# ---------------------------------------------------------------------------- inputs (D59, M33)
def record_pins(manifest):
    pins = manifest['records']['pins']
    require(tuple(pins) == LABELS, 'the manifest pins another set of records')
    require(manifest['records']['folder'] == INPUTS.relative_to(PROJECT).as_posix() + '/',
            'the manifest names another copy folder')
    for label, ref in pins.items():
        require(set(ref) == {'copy', 'sha256'} and re.fullmatch(r'[a-z0-9-]+\.(?:json|md|html|py)', ref['copy']),
                f'{label}: a pin is a neutral copy name and its sha256')
        require(not nsp_guard.NSP_PLAIN_WORDS.search(label) and not nsp_guard.NSP_PLAIN_WORDS.search(ref['copy']),
                f'{label}: a record label or copy name uses a word of the NSP plain-word list')
    return pins


def stage_records(manifest, inputs=INPUTS, label_map=LABEL_MAP):
    """Copy each pinned record into the read-only input folder when its copy is missing, and check every copy (and,
    where the local label map names it, its original) against the pin. Nothing is edited or deleted."""
    pins = record_pins(manifest)
    originals = {}
    if label_map.exists():
        lm = json.loads(label_map.read_bytes())['records']
        require(set(lm) == set(pins), 'the local label map names another set of records')
        originals = {k: (PROJECT / v['original'], v['copy']) for k, v in lm.items()}
    for label, ref in pins.items():
        copy = inputs / ref['copy']
        if label in originals:
            original, name = originals[label]
            require(name == ref['copy'], f'{label}: the label map names another copy')
            if original.exists():
                require(sha(original.read_bytes()) == ref['sha256'], f'{label}: the original record changed')
                if not copy.exists():
                    inputs.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(original, copy)
                    os.chmod(copy, 0o444)
        require(copy.exists(), f'{label}: no read-only copy')
        require(not os.stat(copy).st_mode & 0o222, f'{label}: the copy is writable')
        require(sha(copy.read_bytes()) == ref['sha256'], f'{label}: the copy is not the pinned bytes')


def load(manifest, inputs=INPUTS):
    """Every pinned record, read from its read-only copy and refused unless it is byte for byte the pinned one."""
    docs = {}
    for label, ref in record_pins(manifest).items():
        raw = (inputs / ref['copy']).read_bytes()
        require(sha(raw) == ref['sha256'], f'{label}: {ref["copy"]} is {sha(raw)[:12]}, pinned {ref["sha256"][:12]}')
        docs[label] = json.loads(raw) if ref['copy'].endswith('.json') else raw.decode('utf-8')
    pub = manifest['published']
    require(tuple(pub) == PUBLISHED, 'the manifest pins another set of released files')
    docs['published'] = {}
    for k, ref in pub.items():
        raw = (PROJECT / ref['path']).read_bytes()
        require(sha(raw) == ref['sha256'], f'{k}: {Path(ref["path"]).name} changed since it was pinned')
        docs['published'][k] = json.loads(raw)
    return docs


def inputs_available(manifest_path=MANIFEST):
    """The copies are local-only (gitignored), so a clone checks the served file against the committed export audit;
    only the maintainer's checkout re-derives it."""
    manifest = json.loads(manifest_path.read_bytes())
    return (PROJECT / NEUTRAL_OWNER).exists() and all(
        (INPUTS / r['copy']).exists() for r in manifest['records']['pins'].values())


# ---------------------------------------------------------------------------- owner decisions (M17)
def owner_decisions(manifest):
    """D36, D41, D45, D46 and D63 as the manifest quotes them from the neutral copy, while each is the current value
    at its key; the owner's own file, when present, is read in memory only to confirm the neutral sentences still
    restate it."""
    od = manifest['approval']['ownerDecisions']
    require(od['path'] == NEUTRAL_OWNER, 'the manifest quotes another decision file')
    require(tuple(od['quoted']) == QUOTED, 'the manifest quotes another set of decisions')
    neutral = json.loads((PROJECT / NEUTRAL_OWNER).read_bytes())
    for k in QUOTED:
        require(neutral['decisions'][k] == od['quoted'][k], f'owner decision {k} changed in the neutral copy')
    require(manifest['approval']['basis'] == od['quoted']['D36'], 'the approval basis is not D36 as quoted')
    d36 = od['quoted']['D36']
    for phrase in ('behind a release switch', 'arXiv v1 record (2609.31167) only'):
        require(phrase in d36, f'D36 no longer says {phrase!r}')
    require(od['quoted']['D63'].startswith('The NSP panel credits the paper’s MIT-licensed reference code without a '
                                           'link'), 'D63 no longer credits the reference code without a link')
    local = od['local']
    require(local == {'file': LOCAL_OWNER, 'sha256_when_quoted': local['sha256_when_quoted'], 'kept_local': True,
                      'informational': True} and re.fullmatch(r'[0-9a-f]{64}', local['sha256_when_quoted']),
            'the local decision file is recorded as {file, sha256_when_quoted, kept_local, informational}')
    require(neutral['source']['file'] == LOCAL_OWNER, 'the neutral copy names another source file')
    path = PROJECT / LOCAL_OWNER
    if path.exists():
        own = json.loads(path.read_bytes())['decisions']
        for k in QUOTED:
            node = own
            for part in LOCAL_KEYS[k]:
                node = node[part]
            text = node['answer'] if isinstance(node, dict) else node
            for phrase in RESTATES[k]:
                require(phrase.lower() in text.lower() and phrase.lower() in od['quoted'][k].lower(),
                        f'{k}: the neutral sentence and the owner’s text no longer share {phrase!r}')
    return od


# ---------------------------------------------------------------------------- private names
def private_names(docs):
    """User, project, host and volume names the records use, read from them and never spelled in this file."""
    text = '\n'.join(json.dumps(docs[k], ensure_ascii=False) if not isinstance(docs[k], str) else docs[k]
                     for k in LABELS)
    names = set()
    for root in ('home', 'mnt', 'Volumes', 'Users', 'media'):
        for a, b in re.findall(rf'/{root}/([^/\s"`\\]+)/([^/\s"`\\]+)', text):
            names |= {a, b}
    conn = docs['nsp.studyState']['connectivity']
    hosts = {a['host'] for a in conn['attempts_this_check']} | {conn['preferred_alias'], conn['resolved_hostname'],
                                                                   conn['remote_hostname_verified']}
    for h in hosts:
        names.add(h)
        names |= {p for p in re.split(r'[.]', h) if not p.isdigit()}
    require(len(hosts) >= 3, 'the study state no longer names the hosts it used')
    return {n for n in names if len(n) >= 3 and n.lower() not in {'local', 'projects'}}


def people_names(html):
    """The paper's authors and their affiliation, read from the pinned arXiv page; never spelled in this file."""
    block = re.search(r'<div class="ltx_authors">([\s\S]*?)</div>', html)
    require(block is not None, 'the arXiv page has no author block')
    persons = [_html.unescape(p).strip() for p in re.findall(r'<span class="ltx_personname">([^<]+)</span>',
                                                               block.group(1))]
    require(len(persons) == 5, 'the arXiv page no longer lists five authors')
    words = {w for p in persons for w in p.split() if len(w) >= 2}
    affiliations = {flat(_html.unescape(re.sub(r'<[^>]+>', '', a))).replace('Affiliation:', '').strip()
                    for a in re.findall(r'<span class="ltx_contact ltx_role_affiliation">([\s\S]*?)</span>\s*</span>',
                                        block.group(1))}
    require(affiliations, 'the arXiv page has no affiliation')
    for a in affiliations:
        words.add(re.sub(r'\s*\(.*?\)\s*', '', a))
        words.add(''.join(w[0] for w in re.findall(r'[A-Z][a-z]+', a) if w not in {'Of', 'And'}))
    return words


# ---------------------------------------------------------------------------- gates (plan §1.6 items 3–7)
def statuses(docs, manifest):
    pins = manifest['records']['pins']
    pin = lambda label: pins[label]['sha256']
    gate, aA, aC1, corr, aC = (docs[k] for k in ('nsp.gateA', 'nsp.auditA', 'nsp.auditC1', 'nsp.auditorCorrection',
                                                 'nsp.auditC'))
    require(docs['nsp.aggregateA']['status'] == 'COMPLETE' and docs['nsp.aggregateC']['status'] == 'COMPLETE'
            and docs['nsp.supplementAggregate']['status'] == 'COMPLETE', 'an aggregate is not complete')
    # Stage A: gate, audit and interpretation bind the pinned aggregate.
    require(gate['status'] == 'PASS' and gate['aggregate']['sha256'] == pin('nsp.aggregateA')
            and gate['numerical_audit']['sha256'] == pin('nsp.auditA')
            and gate['interpretation_review']['sha256'] == pin('nsp.interpretationA')
            and gate['protocol_sha256'] == pin('nsp.protocol'), 'the stage A gate binds other records')
    require(aA['status'] == 'PASS' and aA['aggregate_sha256'] == pin('nsp.aggregateA'), 'the A audit did not pass')
    # Stage C: the first audit stays incomplete and is kept; the corrected auditor binds both; the audit passes.
    require(aC1 == {'contrasts': [], 'reason': 'training-only marginal statistic differs', 'stage': 'C',
                    'status': 'INCOMPLETE'}, 'the first C audit is no longer the incomplete one')
    require(corr['decision'] == 'PASS_AUDITOR_V2_CORRECTION_ONLY_FULL60_REAUDIT_REQUIRED'
            and corr['blocking_findings_for_this_numerical_correction'] == [], 'the auditor correction did not pass')
    fb = corr['final_code_bindings']
    require(fb['preserved_first_failed_audit']['sha256'] == pin('nsp.auditC1')
            and fb['preserved_first_failed_audit']['status'] == 'INCOMPLETE'
            and fb['unchanged_C_aggregate']['sha256'] == pin('nsp.aggregateC'),
            'the auditor correction binds other records')
    require(aC['status'] == 'PASS' and aC['aggregate_sha256'] == pin('nsp.aggregateC'), 'the C audit did not pass')
    ic = docs['nsp.interpretationC']
    sb = ic['source_bindings']
    require(sb['aggregate']['sha256'] == pin('nsp.aggregateC') and sb['numeric_audit_v2']['sha256'] == pin('nsp.auditC')
            and sb['numeric_correction_review']['sha256'] == pin('nsp.auditorCorrection')
            and sb['original_failed_numeric_audit']['sha256'] == pin('nsp.auditC1')
            and sb['protocol']['sha256'] == pin('nsp.protocol'), 'the C interpretation binds other records')
    fc = docs['nsp.finalCheck']
    require(fc['decision'].startswith('PASS_FINAL_') and fc['blocking_findings_remaining'] == []
            and fc['numerical_content_review']['decision'] == 'PASS', 'the final check did not pass')
    # Supplement: protocol, aggregate, audit, cross-check, interpretation, final, replay and its two checks.
    sp, sa, sau, sx = (docs[k] for k in ('nsp.supplementProtocol', 'nsp.supplementAggregate', 'nsp.supplementAudit',
                                         'nsp.supplementCrosscheck'))
    require(sp['parent']['aggregate']['sha256'] == pin('nsp.aggregateC')
            and sp['parent']['audit']['sha256'] == pin('nsp.auditC')
            and sp['parent']['protocol']['sha256'] == pin('nsp.protocol'), 'the supplement protocol binds other parents')
    require(sa['protocol_sha256'] == pin('nsp.supplementProtocol') and sa['posthoc'] is True,
            'the supplement aggregate binds another protocol')
    require(sau['status'] == 'PASS' and sau['aggregate_sha256'] == pin('nsp.supplementAggregate')
            and sau['protocol_sha256'] == pin('nsp.supplementProtocol')
            and sau['original_full_label_reference_verified'] is True, 'the supplement audit did not pass')
    require(sx['status'].startswith('PASS') and sx['audit_sha256'] == pin('nsp.supplementAudit'),
            'the supplement cross-check did not pass')
    si = docs['nsp.supplementInterpretation']
    require(si['source_bindings']['aggregate']['sha256'] == pin('nsp.supplementAggregate')
            and si['source_bindings']['numeric_audit']['sha256'] == pin('nsp.supplementAudit')
            and si['mechanism_review']['decision']
            == 'NO_CLEAR_COMPONENT_GAIN_ESTABLISHED_AT_ANY_MEASURED_FITTING_LABEL_BUDGET',
            'the supplement interpretation binds other records')
    require(docs['nsp.supplementFinal']['status'] == 'PASS' and docs['nsp.supplementFinal']['blockers'] == [],
            'the supplement final check did not pass')
    rp = docs['nsp.replay']
    require(rp['status'] == 'PASS' and rp['protocol_sha256'] == pin('nsp.supplementProtocol')
            and rp['task_labels_read'] is False and rp['maximum_scaled_error'] == 0, 'the replay did not pass')
    require(docs['nsp.replayCheck']['status'] == 'PASS' and docs['nsp.replayCheck']['blockers'] == []
            and any(b['sha256'] == pin('nsp.replay') for b in docs['nsp.replayCheck']['bindings']),
            'the replay check did not pass')
    require(docs['nsp.replayCodeCheck']['status'] == 'PASS' and docs['nsp.replayCodeCheck']['blockers'] == [],
            'the replay code check did not pass')
    st = docs['nsp.studyState']
    require(st['status'] == 'COMPLETE_AUDITED_STUDY_AND_SEPARATE_MEDIUM_HANDOFF'
            and 'publication require a new user instruction' in st['next_action'],
            'the study state no longer waits for an instruction to publish')
    require(docs['nsp.delivery']['status'] == 'COMPLETE_AUDITED_INTERNAL_HANDOFF_READY'
            and docs['nsp.supplementDelivery']['status'] == 'COMPLETE_ALL_THREE_TESTS_AUDITED_AND_ADDENDUM_READY',
            'a delivery record is not complete')
    # Decision codes, in memory; the manifest records only decision_ok.
    rs = manifest['researchStatus']
    require([r['label'] for r in rs] == list(RESEARCH_STATUS_LABELS), 'the manifest records other research statuses')
    for r in rs:
        code, how = DECISION_CODES[r['label']]
        got = docs[r['label']]['decision']
        ok = got == code if how == 'exact' else got.startswith(code)
        require(ok and r == {'label': r['label'], 'sha256': pin(r['label']), 'decision_ok': True},
                f'{r["label"]}: the research decision is not the one this release reads')


def authority(docs):
    """No research record claims publication authority (D36 is the authority)."""
    require(docs['nsp.gateA']['publication']['website_edit'] is False, 'the stage A gate claims a website edit')
    require(docs['nsp.delivery']['publications_web_edits_or_external_messages'] is False
            and docs['nsp.supplementDelivery']['external_publication_messages_or_site_edits'] is False,
            'a delivery record claims a publication or site edit')
    require(docs['nsp.protocol']['publication']['no_website_mutation'] is True, 'the protocol allows a site edit')
    require(docs['nsp.interpretationC']['Medium_handoff_editorial_review']['publish_or_send_authorization'] is False,
            'the C interpretation claims publication authority')


def paper_facts(docs):
    """Title from <title>; the setting by exact phrase from the pinned arXiv page; nothing else."""
    html = docs['nsp.arxiv']
    m = re.search(r'<title>([\s\S]*?)</title>', html)
    require(m is not None, 'the arXiv page has no title')
    title = flat(_html.unescape(m.group(1)))
    for phrase in PAPER_PHRASES:
        require(phrase in html, f'the arXiv page no longer states {phrase!r}')
    params = int(Decimal(re.search(r'The (\d+\.\d+)M-parameter Large model', html).group(1)) * 10 ** 6)
    corpus = re.search(r'from (TUEG)', html).group(1)
    downstream = int(re.search(r'(\d+) downstream datasets', html).group(1))
    inv = docs['nsp.codeInventory']
    require(inv['licenses']['code']['spdx'] == 'MIT', 'the reference code is no longer MIT')
    require(PAPER_LICENCE in inv['licenses']['arxiv_v1'], 'the arXiv v1 licence changed')
    ck = [a for a in inv['assets'] if a['kind'] == 'pretrained_checkpoint']
    require(len(ck) == 1 and ck[0]['status'].startswith('not_found'), 'an author checkpoint is recorded as found')
    require(docs['nsp.protocol']['stage_B']['status'] == 'held_no_author_checkpoint_obtained',
            'stage B is no longer held for want of an author checkpoint')
    return {'title': title, 'parameters': params, 'corpus': corpus, 'downstream': downstream}


def checkpoint_pins(docs):
    """eeg-fm-masking's two checkpoints as run (prep metadata); MAE equals the released record; JEPA's released
    revision and SHA-256 must still be empty (foundation-models-update.json keeps its bytes, D41)."""
    mc = docs['nsp.prepMetadata']['masking_contract']
    models = {m['id']: m for m in docs['published']['foundationModels']['results']['foundation-models-v9']['models']}
    out = {}
    for _, key, run, _ in CHECKPOINTS:
        c = mc['checkpoints'][key]
        require(c['run_key'] == run and re.fullmatch(r'[0-9a-f]{40}', c['hf_revision'])
                and re.fullmatch(r'[0-9a-f]{64}', c['weights_sha256']), f'{run}: the pin is not a revision and SHA-256')
        out[run] = {'repository': HF + c['hf_repo'], 'revision': c['hf_revision'], 'weights_sha256': c['weights_sha256']}
    mae, jepa = models['eeg-fm-masking/mae-r9cm-L2'], models['eeg-fm-masking/jepa-r9cm-L2']
    m = out['eeg-fm-masking/mae-r9cm-L2']
    require(mae['checkpoint_sha256'] == m['weights_sha256']
            and mae['revision'] == f'{m["repository"][len(HF):]} @ {m["revision"][:8]}',
            'the MAE checkpoint as run is not the released one')
    require(jepa['revision'] is None and jepa['checkpoint_sha256'] is None,
            'the JEPA revision is resolved in foundation-models-update.json, whose bytes this release keeps')
    require(mc['paper'] == 'arXiv:2609.33487' and mc['code']['url'] == FM_REPO
            and re.fullmatch(r'[0-9a-f]{40}', mc['code']['commit']) and 'MIT' in mc['code']['vendored']
            and mc['weights_licence'].startswith('CC-BY-4.0'), 'the eeg-fm-masking record changed')
    for x in (mae, jepa):
        require(x['weights_licence'] == 'CC-BY-4.0 (cite arXiv:2609.33487)'
                and x['paper'] == 'https://arxiv.org/abs/2609.33487', 'the released eeg-fm-masking licence changed')
    return out, mc['code']['commit']


# ---------------------------------------------------------------------------- blocks
def c_block(docs):
    p, C, aC, ic = docs['nsp.protocol'], docs['nsp.aggregateC'], docs['nsp.auditC'], docs['nsp.interpretationC']
    sc, sa = p['stage_C'], docs['nsp.supplementAggregate']
    arch, train = sc['architecture_proposal'], sc['training_proposal']
    require(tuple(sc['cells']) == CELLS, 'stage C names other cells')
    m = re.search(r'(?<!\d)(\d{7})(?!\d)', docs['nsp.finalCheck']['numerical_content_review']['model_scope'])
    require(m is not None, 'the final check no longer states the parameter count')
    params = int(m.group(1))
    alpha = int(re.search(r'ridge\(alpha=(\d+)\)', sc['readout']).group(1))
    native, sampling = map(int, re.search(r'native (\d+) Hz to (\d+) Hz', sc['preprocessing']).groups())
    prim = p['data']['primary']
    require(native == prim['native_hz'], 'the native rate is not the cohort’s')
    model = {'layers': arch['n_layers'], 'width': arch['d_model'], 'parameters': params,
             'steps_per_job': train['steps_per_job'], 'cells': len(sc['cells']), 'folds': train['outer_folds'],
             'seeds': len(train['paired_seeds']), 'jobs': train['jobs'],
             'readout': {'head': 'ridge', 'alpha': alpha, 'read_at': 'final step'}}
    require(model['cells'] * model['folds'] * model['seeds'] == model['jobs'] == C['sealed_jobs'] == C['planned_cells'],
            'the job count is not cells × folds × seeds')
    require(train['checkpoint'].startswith('fixed final step'), 'the readout is no longer the final step')
    ss = ic['study_scope']
    require(ss['people'] == prim['people'] and ss['canonical_windows'] == prim['windows']
            and ss['steps_per_job'] == model['steps_per_job'] and ss['training_jobs'] == model['jobs'],
            'the interpretation states another cohort or design')
    cohort = {'dataset': 'EEGMAT', 'people': prim['people'], 'windows': prim['windows'],
              'window_seconds': prim['seconds'], 'channels': prim['channels'], 'native_hz': native,
              'sampling_hz': sampling}
    cells = []
    for cid in CELLS:
        r = one(C['all_cell_summaries'], 'C cell', condition=cid)
        require(r['people'] == cohort['people'], 'a C cell has another cohort')
        cells.append({'id': cid, 'resid': cid.startswith('ResID1'), 'geometry': cid.split('_')[1].lower(),
                      'balanced_accuracy_pct': r['equal_person_bac_pct'], 'people': r['people']})
    margin = p['statistics']['practical_margin_pp']
    require(isinstance(margin, int) and margin == 2, 'the practical convention is not 2 points')
    contrasts = []
    for cid, role, label in C_CONTRASTS:
        r = one(C['contrasts'], 'C contrast', contrast=cid)
        lo, hi = r['descriptive_paired_subject_bootstrap_95ci_pp']
        d = r['mean_difference_pp']
        require(r['role'] == role and lo <= d <= hi and r['practical_margin_pp'] == margin
                and r['interval_covers_zero'] is (lo <= 0 <= hi)
                and r['point_estimate_reaches_practical_margin'] is (abs(d) >= margin), f'{cid}: inconsistent')
        contrasts.append({'id': cid, 'role': role, 'label': label, 'difference_pp': d, 'interval_95_pp': [lo, hi],
                          'interval_includes_zero': r['interval_covers_zero'],
                          'reaches_practical_margin': r['point_estimate_reaches_practical_margin']})
    unc = C['uncertainty']
    interval = {'kind': INTERVAL_KIND, 'draws': unc['draws'], 'p_values': unc['p_values'],
                'multiplicity_correction': unc['holm'], 'conditional_on': CONDITIONAL_ON}
    require(unc['p_values'] is False and unc['holm'] is False and aC['bootstrap_draws'] == unc['draws'],
            'the interval is not the descriptive bootstrap')
    # Probe means: the interpretation's values, equal to the plain mean of each cell's 15 jobs (aggregate record).
    by_cell = {m['condition']: m for m in ic['mechanism_summary_by_cell']}
    jobs = {cid: [d for d in C['diagnostic_aggregates'] if d['condition'] == cid] for cid in CELLS}
    per_cell = {len(v) for v in jobs.values()} | {by_cell[c]['models'] for c in CELLS}
    require(per_cell == {model['folds'] * model['seeds']}, 'a cell does not hold one job per fold and seed')
    first = C['diagnostic_aggregates'][0]['position_probes']
    chance = {'channel': first['targets_channel']['chance'] * 100, 'time': first['targets_time']['chance'] * 100}
    require(abs(chance['channel'] - 100 / prim['channels']) < 1e-12 and chance['time'] == 10.0,
            'the probe chance levels changed')
    probe_cells = []
    for cid in CELLS:
        row = {'id': cid}
        summary = by_cell[cid]['position_probe_15job_descriptive_summary']
        for src, key in PROBES:
            mean = math.fsum(j['position_probes'][src]['accuracy'] * 100 for j in jobs[cid]) / len(jobs[cid])
            same(mean, summary[src]['mean_pct'], 1e-9, f'{cid} {src} probe mean')
            want = chance['channel'] if src.endswith('channel') else chance['time']
            require(abs(summary[src]['chance_pct'] - want) < 1e-12, f'{cid} {src}: another chance level')
            row[key] = summary[src]['mean_pct']
        probe_cells.append(row)
    probes = {'jobs_per_cell': model['folds'] * model['seeds'],
              'chance_pct': {'channel': summary['targets_channel']['chance_pct'],
                             'time': summary['targets_time']['chance_pct']},
              'cells': probe_cells}
    # Drops: the interpretation's equal-person weighted means, recomputed from the audit's test-split diagnostics.
    drops = []
    for cid in CELLS:
        rows = [d for d in aC['equal_person_context_diagnostics'] if d['condition'] == cid]
        row = {'id': cid}
        for key, other, out in DROPS:
            per_seed = []
            for seed in sorted({r['seed'] for r in rows}):
                num = den = 0.0
                for r in (x for x in rows if x['seed'] == seed):
                    t = {ci['condition']: ci for ci in r['context_interventions'] if ci['split'] == 'test'}
                    n = t['native_guard']['people']
                    require(t[other]['people'] == n, f'{cid}: the drop compares other people')
                    num += n * (t['native_guard']['equal_person_cosine'] - t[other]['equal_person_cosine'])
                    den += n
                require(den == cohort['people'], f'{cid}: the test people of the folds are not the cohort')
                per_seed.append(num / den)
            require(len(per_seed) == model['seeds'], f'{cid}: not one mean per seed')
            reviewed = by_cell[cid]['within_model_fixed_target_intervention_drops'][key]['equal_person_weighted_mean']
            same(sum(per_seed) / len(per_seed), reviewed, 1e-6, f'{cid} {key}')
            row[out] = reviewed
        drops.append(row)
    require(all(r[k] > 0 for r in drops for _, _, k in DROPS), 'a content-dependence drop is not positive')
    v = aC['verification']
    corr = docs['nsp.auditorCorrection']
    unchanged = ' '.join(corr['source_diff_review']['unchanged'])
    require('all original rtol/atol' in unchanged and 'producer/model/checkpoints/data/raw diagnostics/aggregate'
            in unchanged and corr['source_diff_review']['decision'] == 'PASS_EXACT_TWO_DTYPE_SUBSTITUTIONS',
            'the auditor correction changed more than the auditor')
    require(v['clean_heads_audited'] == model['jobs'] and v['training_manifest_steps_audited']
            == model['jobs'] * model['steps_per_job'] == train['optimizer_updates_total'], 'the C audit counts')
    corrected = {'status': 'passed', 'jobs': C['sealed_jobs'], 'task_heads': v['clean_heads_audited'],
                 'diagnostic_heads': v['diagnostic_heads_audited'], 'predictions_replayed': v['predictions_replayed'],
                 'training_steps': v['training_manifest_steps_audited'], 'encoder_recomputed': v['encoder_recomputed'],
                 'optimizer_recomputed': v['optimizer_updates_recomputed'], 'tolerance_relaxed': False,
                 'producer_unchanged': True, 'aggregate_unchanged': True}
    require(v['encoder_recomputed'] is False and v['optimizer_updates_recomputed'] is False, 'the C audit scope')
    audit_text = (f'The independent numeric audit replayed {fmt(corrected["task_heads"], "count")} task heads, '
                  f'{fmt(corrected["diagnostic_heads"], "count")} diagnostic heads, '
                  f'{fmt(corrected["predictions_replayed"], "count")} predictions and '
                  f'{fmt(corrected["training_steps"], "count")} training steps; it did not recompute encoder outputs or '
                  'optimizer updates. The first audit of this block stopped as incomplete because the auditor’s own '
                  'reference rounded a training-only statistic in single precision; it is kept. A corrected auditor, '
                  f'checked independently, then passed all {fmt(corrected["jobs"], "count")} jobs in double precision '
                  'with the same tolerances; the producer and the aggregate are unchanged.')
    setting = paper_facts(docs)
    limitations = [
        {'id': 'scale', 'text': (f'A local model of {fmt(params, "count")} parameters, trained on one cohort for '
                                 f'{fmt(model["steps_per_job"], "count")} steps per job: not the authors’ model, weights '
                                 f'or setting (about {fmt(setting["parameters"], "m2")} parameters pretrained on '
                                 f'{setting["corpus"]} and evaluated on {fmt(setting["downstream"], "count")} downstream '
                                 'datasets), so it neither replicates nor refutes NSP.')},
        {'id': 'intervals', 'text': (f'Intervals are descriptive paired-participant bootstraps '
                                     f'({fmt(interval["draws"], "count")} draws) over overlapping training folds and '
                                     f'{fmt(model["seeds"], "count")} seeds, with no p-value; the '
                                     f'{fmt(model["jobs"], "count")} jobs are not {fmt(model["jobs"], "count")} '
                                     'independent samples.')},
        {'id': 'convention', 'text': (f'The {fmt(margin, "count")}-point line is a convention fixed before the runs, not '
                                      'an equivalence bound.')},
        {'id': 'topology-rule', 'text': ('Topology follows the reference code’s rule (a spatial expansion, then a '
                                         'temporal one, cross terms included), not the paper’s simpler union '
                                         'formula.')},
        {'id': 'channel-identity', 'text': ('The position probes read channel and time position, not participant '
                                            'identity, and a lower probe of the Target’s channel does not by itself '
                                            'establish a purer neural state.')},
        {'id': 'within-model', 'text': ('Each drop compares one model with its own fixed Target, so it is read within a '
                                        'cell, not across cells; the absolute cosines are not comparable between cells '
                                        'and are not published.')},
    ]
    require('simple union formula' in sc['geometry'] and 'self+2 nearest neighbors' in sc['geometry']
            and 'temporal radius 1' in sc['geometry'], 'the protocol’s topology rule changed')
    return {
        'model': model, 'cohort': cohort, 'topology_rule': TOPOLOGY_RULE, 'cells': cells, 'contrasts': contrasts,
        'practical_margin_pp': margin, 'interval': interval, 'probes': probes,
        'content_dependence': {'within_model_only': True, 'weighting': WEIGHTING, 'cells': drops},
        'audit': {'first_audit': {'status': 'incomplete', 'kept': True, 'cause': FIRST_AUDIT_CAUSE},
                  'corrected_audit': corrected, 'text': audit_text},
        'limitations': limitations,
    }


def supplement_block(docs, c):
    S, SA, sp = docs['nsp.supplementAggregate'], docs['nsp.supplementAudit'], docs['nsp.supplementProtocol']
    budgets = list(S['fractions_percent'])
    require(budgets == [10, 25, 100] == list(SA['fractions_percent']), 'the fitting-label budgets changed')
    models = CELLS + (RANDOM_INIT,)
    curves = []
    for model in models:
        for b in budgets:
            r = one(S['curves'], 'curve', model_type=model, fraction_percent=b)
            require(r['people'] == c['cohort']['people'], 'a curve has another cohort')
            curves.append({'model': model, 'budget_pct': b, 'balanced_accuracy_pct': r['equal_person_bac_pct']})
    # The 100 % curves of the trained cells are block 1's cells.
    for cell in c['cells']:
        r = one(curves, '100 % curve', model=cell['id'], budget_pct=100)
        same(r['balanced_accuracy_pct'], cell['balanced_accuracy_pct'], 1e-10, f'{cell["id"]} at 100 %')
    trained, mechanism = [], []
    for r in S['contrasts']:
        lo, hi = r['descriptive_paired_subject_bootstrap_95ci_pp']
        require(lo <= r['mean_difference_pp'] <= hi and r['interval_covers_zero'] is (lo <= 0 <= hi)
                and r['people'] == c['cohort']['people'], f'{r["contrast"]}: inconsistent')
    for model in CELLS:
        for b in budgets:
            r = one(S['contrasts'], 'trained − untrained', contrast=f'{model}-minus-{RANDOM_INIT}', fraction_percent=b)
            require(r['role'] == 'posthoc_trained_minus_random_init', 'a trained − untrained contrast changed role')
            left = one(curves, 'left', model=model, budget_pct=b)['balanced_accuracy_pct']
            right = one(curves, 'right', model=RANDOM_INIT, budget_pct=b)['balanced_accuracy_pct']
            same(left - right, r['mean_difference_pp'], 1e-10, f'{model} − untrained at {b} %')
            trained.append({'model': model, 'budget_pct': b, 'difference_pp': r['mean_difference_pp'],
                            'interval_95_pp': list(r['descriptive_paired_subject_bootstrap_95ci_pp']),
                            'interval_includes_zero': r['interval_covers_zero']})
    for b in budgets[:-1]:
        for cid, _, _ in C_CONTRASTS:
            r = one(S['contrasts'], 'mechanism', contrast=cid, fraction_percent=b)
            require(r['role'] == 'posthoc_mechanism', 'a mechanism contrast changed role')
            mechanism.append({'id': cid, 'budget_pct': b, 'difference_pp': r['mean_difference_pp'],
                              'interval_95_pp': list(r['descriptive_paired_subject_bootstrap_95ci_pp']),
                              'interval_includes_zero': r['interval_covers_zero']})
    require(len(S['contrasts']) == len(trained) + len(mechanism) == 18, 'the supplement holds other contrasts')
    require(S['posthoc'] is True and S['uncertainty']['posthoc'] is True and S['uncertainty']['p_values'] is False,
            'the supplement is no longer marked as analysed after the main results')
    ri = sp['random_initialization']
    require('no optimizer constructed or updated' in ri['recipe'] and ri['model_type'] == RANDOM_INIT,
            'the never-trained model is no longer optimizer-free')
    rp, ier = docs['nsp.replay'], S['independent_encoder_replay']
    require(rp['comparison_count'] == ier['comparison_count'] and len(rp['cells']) == ier['checkpoints']
            and rp['maximum_scaled_error'] == ier['maximum_scaled_error'] == 0 and ier['status'] == 'PASS',
            'the replay records disagree')
    require('no optimizer replay' in S['encoder_replay_scope'], 'the replay scope changed')
    replay = {'checkpoints': ier['checkpoints'], 'of_checkpoints': c['model']['jobs'],
              'comparisons': ier['comparison_count'], 'maximum_scaled_error': 0, 'optimizer_replayed': False,
              'task_labels_read': rp['task_labels_read']}
    audit = {'status': 'passed', 'new_heads': SA['new_heads_audited'], 'reused_heads': SA['reused_parent_heads_audited'],
             'predictions_replayed': SA['predictions_replayed']}
    require(audit['new_heads'] == sp['low_label']['new_heads_total'] and audit['reused_heads'] == c['model']['jobs'],
            'the supplement audit counts')
    untrained_full = one(curves, 'untrained at 100 %', model=RANDOM_INIT, budget_pct=100)['balanced_accuracy_pct']
    n = len(S['contrasts'])
    limitations = [
        {'id': 'after-main-results', 'text': (f'These {fmt(n, "count")} comparisons were made after the main results; '
                                              'their intervals are descriptive, conditional on fixed label subsets, '
                                              'overlapping folds and three seeds.')},
        {'id': 'baseline', 'text': (f'The baseline is the untrained model at {fmt(untrained_full, "pct2raw")} with every '
                                    f'label, not the {fmt(50, "count")}% chance level.')},
        {'id': 'budgets', 'text': ('A fitting-label budget is the share of outer-training windows that fit the scaler and '
                                   'the head; every training person is kept and the full labels set the '
                                   'stratification, so it is not a label-acquisition cost.')},
        {'id': 'replay-scope', 'text': (f'An independent forward replay of {fmt(replay["checkpoints"], "count")} final '
                                        f'checkpoints, one per cell, matched all {fmt(replay["comparisons"], "count")} '
                                        'array comparisons with a maximum scaled error of '
                                        f'{fmt(replay["maximum_scaled_error"], "count")}; it covers '
                                        f'{fmt(replay["checkpoints"], "count")} of the '
                                        f'{fmt(replay["of_checkpoints"], "count")} checkpoints and no optimizer step, '
                                        'and read no task label.')},
    ]
    require(len(rp['cells']) == len(CELLS), 'the replay does not take one checkpoint per cell')
    return {'posthoc': True, 'budgets_pct': budgets, 'comparisons_after_main_results': n,
            'random_init': {'definition': RANDOM_INIT_DEFINITION, 'optimizer': False},
            'curves': curves, 'trained_minus_random_init': trained, 'mechanism': mechanism, 'budget_rule': BUDGET_RULE,
            'replay': replay, 'audit': audit, 'limitations': limitations}


def comparator_facts(docs):
    """The band-power recipe from the pinned comparator code: five bands, a periodic Hann window over two seconds at
    200 Hz, missingness indicators, ridge alpha 100, eight draws, the zeroed counts per cohort."""
    code = docs['nsp.comparatorCode']
    bands = re.search(r'^BANDS = \(\((.*)\)\)$', code, re.M).group(1)
    require([tuple(map(int, b.split(', '))) for b in bands.split('), (')]
            == [(1, 4), (4, 8), (8, 13), (13, 30), (30, 45)], 'the comparator bands changed')
    require('window = 0.5 - 0.5 * np.cos(2 * np.pi * np.arange(400) / 400)' in code
            and 'np.fft.rfftfreq(400, 1 / 200)' in code, 'the comparator periodogram changed')
    require('mask.astype(np.float64)' in code and 'alpha=100' in code, 'the comparator features or head changed')
    draws = int(re.search(r'^DRAWS = (\d+)$', code, re.M).group(1))
    ds = re.search(r'^DATASETS = \{"eegmat": \((\d+), (\d+), (\d+)\), "mi": \((\d+), (\d+), (\d+)\)\}$', code, re.M)
    return draws, {'eegmat': tuple(map(int, ds.groups()[:3])), 'mi': tuple(map(int, ds.groups()[3:]))}


def a_block(docs):
    p, A, gate = docs['nsp.protocol'], docs['nsp.aggregateA'], docs['nsp.gateA']
    sa, aA = p['stage_A'], docs['nsp.auditA']
    draws, code_sets = comparator_facts(docs)
    require(sa['randomization'].startswith('Eight fixed label-independent draws per window') and draws == 8,
            'the draws per window changed')
    cohorts = []
    for task, dataset, protocol, key, removed in A_TASKS:
        d = p['data'][key]
        require(code_sets[task] == (d['windows'], d['channels'], sa['removed_channels'][removed]),
                f'{task}: the comparator code and the protocol disagree on the cohort')
        cohorts.append({'task': task, 'dataset': dataset, 'protocol': protocol, 'people': d['people'],
                        'windows': d['windows'], 'channels': d['channels'], 'zeroed': sa['removed_channels'][removed]})
    require(sorted(c['people'] for c in cohorts) == [10, 36], 'block 3 cohorts are not the 36 and the 10')
    rows = A['all_condition_summaries']
    require(len(rows) == 36 and len(A['contrasts']) == 36, 'stage A holds another number of rows')
    cells = []
    for task, *_ in A_TASKS:
        people = one(cohorts, 'cohort', task=task)['people']
        for model in A_MODELS:
            clean = one(rows, 'clean', task=task, model=model, condition='clean', train_column='clean')
            ref = one(rows, 'clean reference', task=task, model=model, condition='clean', train_column='matched')
            require(ref['equal_person_bac_pct'] == clean['equal_person_bac_pct'], f'{task}/{model}: clean references')
            for condition, head in A_COLUMNS:
                column = 'clean' if head in (None, 'fixed') else 'matched'
                r = one(rows, 'A cell', task=task, model=model, condition=condition, train_column=column)
                require(r['people'] == people, 'an A cell has another cohort')
                cells.append({'task': task, 'model': model, 'condition': condition, 'head': head,
                              'balanced_accuracy_pct': r['equal_person_bac_pct']})
    require(len(cells) == 30, 'the A table is not 6 × 5')
    contrasts = []
    for r in A['contrasts']:
        lo, hi = r['descriptive_paired_subject_bootstrap_95ci_pp']
        role = {'primary_diagnostic': 'primary', 'secondary_diagnostic': 'secondary'}[r['role']]
        require(lo <= r['mean_difference_pp'] <= hi and r['interval_covers_zero'] is (lo <= 0 <= hi),
                f'{r["task"]}/{r["model"]}/{r["contrast"]}: inconsistent')
        contrasts.append({'task': r['task'], 'model': r['model'], 'head': HEAD[r['train_column']],
                          'contrast': r['contrast'], 'role': role, 'difference_pp': r['mean_difference_pp'],
                          'interval_95_pp': [lo, hi], 'interval_includes_zero': r['interval_covers_zero']})
    prim = [x for x in contrasts if x['role'] == 'primary']
    require([(x['task'], x['model'], x['head'], x['contrast']) for x in prim]
            == [('eegmat', 'mae', 'fixed', 'near-minus-random'), ('eegmat', 'jepa', 'fixed', 'near-minus-random')]
            and prim[0]['difference_pp'] < 0 < prim[1]['difference_pp'], 'the two primaries are not MAE and JEPA')
    # All-channel cells of the two encoders against the released frozen-probe cells. MAE's checkpoint as run is the
    # released one, so both its cells must equal theirs; JEPA's released revision is unstated, so a JEPA cell may
    # differ, and the payload says which cells equal and which differ (plan §1.6.5 expected four equal; the records
    # give three: JEPA on EEGMAT differs).
    fp = docs['published']['foundationModels']['results']['foundation-models-v9']['frozen_probe']
    equals, differs = [], []
    for (mid, _, run, _) in CHECKPOINTS:
        for task, _, protocol, _, _ in A_TASKS:
            pub = one(fp, 'frozen probe', model=run, protocol=protocol)
            here = one(cells, 'clean', task=task, model=mid, condition='clean')['balanced_accuracy_pct']
            require(pub['people'] == one(cohorts, 'cohort', task=task)['people'], 'another cohort')
            entry = {'checkpoint': run, 'protocol': protocol, 'file': 'foundation-models-update.json'}
            (equals if abs(here / 100 - pub['balanced_accuracy']) <= 1e-9 else differs).append(entry)
    require(all(e['checkpoint'].endswith('/mae-r9cm-L2') for e in equals[:2]) and len(equals) + len(differs) == 4
            and not any(e['checkpoint'].endswith('/mae-r9cm-L2') for e in differs),
            'an MAE cell on all channels differs from the released cell of the same checkpoint')
    require([(e['checkpoint'], e['protocol']) for e in differs] == [('eeg-fm-masking/jepa-r9cm-L2', 'arithmetic-rest')],
            'the cells that differ from the released frozen-probe cells changed; rewrite the not-nsp-weights text')
    v = aA['verification']
    require(v['encoder_recomputed'] is False and aA['independent_aggregate_summaries_verified'] == 36
            and aA['independent_contrasts_verified'] == 36, 'the A audit scope')
    require(gate['scope'].startswith('Input-sensitivity diagnostics only'), 'the stage A scope changed')
    heads = sa['head_columns']
    require('ridge(alpha=100)' in heads['clean_to_intervention'] and 'ridge(alpha=100)'
            in heads['intervention_to_intervention'] and '1/8' in heads['intervention_to_intervention'],
            'the two readouts changed')
    require('per-channel log bandpower' in sa['signal_controls'] and 'visible' in sa['signal_controls']
            and 'missingness indicators' in sa['signal_controls'], 'the comparator is no longer the visible band power')
    mi = one(cells, 'mi bandpower clean', task='mi', model='bandpower', condition='clean')['balanced_accuracy_pct']
    limitations = [
        {'id': 'not-a-montage', 'text': ('Channels are zeroed after preprocessing, at each model’s input: not a physical '
                                         'montage.')},
        {'id': 'refit-competing', 'text': ('Readout mismatch is a competing explanation for the fixed head’s drop, not a '
                                           'unique causal decomposition; the recovery does not show that the zeroed '
                                           'channels carried no task signal.')},
        {'id': 'directions-differ', 'text': 'Near-minus-random directions differ between MAE and JEPA.'},
        {'id': 'mi-small', 'text': (f'Motor imagery against rest has {fmt(cohorts[1]["people"], "count")} people, and '
                                    f'its band-power ridge starts at {fmt(mi, "pct2raw")}, near the '
                                    f'{fmt(50, "count")}% chance level.')},
        {'id': 'comparator-recipe', 'text': ('The log band-power ridge is a different recipe from the core Spectral '
                                             'ridge row.')},
        {'id': 'not-nsp-weights', 'text': ('MAE and JEPA here are eeg-fm-masking’s published weights, not NSP weights. '
                                           'On all channels, MAE’s two scores and JEPA’s motor-imagery score equal the '
                                           'published frozen-probe cells of these checkpoints; JEPA’s EEGMAT score '
                                           'differs from its published cell.')},
    ]
    return {
        'encoders': [{'id': mid, 'label': label, 'checkpoint': run} for mid, _, run, label in CHECKPOINTS],
        'comparator': {'id': 'bandpower', 'label': COMPARATOR_LABEL, 'definition': COMPARATOR_DEFINITION},
        'cohorts': cohorts, 'draws_per_window': draws, 'chance_pct': 50,
        'heads': {'fixed': A_HEADS_FIXED,
                  'matched': ('A scaler and ridge head refitted on the zeroed training windows of the outer-training '
                              f'people only, each original window’s {fmt(draws, "count")} views weighted equally.')},
        'cells': cells, 'contrasts': contrasts, 'clean_equals_published': equals, 'clean_differs_from_published': differs,
        'audit': {'status': 'passed', 'heads': v['heads_audited'], 'predictions_replayed': v['predictions_replayed'],
                  'encoder_recomputed': v['encoder_recomputed']},
        'limitations': limitations,
    }


def paper_block(docs):
    f = paper_facts(docs)
    return {'name': PAPER_NAME, 'title': f['title'], 'arxiv_id': ARXIV_ID, 'version': 'v1', 'url': ARXIV_URL,
            'licence': PAPER_LICENCE, 'licence_url': PAPER_LICENCE_URL, 'cited_only': True, 'reproduced': False,
            'setting_as_stated': {'parameters': f['parameters'], 'pretraining_corpus': f['corpus'],
                                  'downstream_datasets': f['downstream']},
            'components': [{'id': i, 'label': l, 'definition': d} for i, l, d in COMPONENTS],
            'author_checkpoint_found': False, 'reference_code': {'licence': 'MIT', 'linked': False}}


def rights_block(docs, code_revision):
    pub = docs['published']
    eegmat = pub['neurolmEegmat']['rights']['dataset']
    mi = pub['neurorvq']['rights']['datasets']['mi-rest']
    datasets = {}
    for key, rec in (('eegmat', eegmat), ('ds003810', mi)):
        out = {k: rec[k] for k in DATASET_FIELDS}
        out['published_here'] = PUBLISHED_HERE[key]
        datasets[key] = out
    require(datasets['eegmat']['license'] == 'Open Data Commons Attribution License 1.0'
            and datasets['eegmat']['rightsScope'] == 'Personal noncommercial research; aggregate results only'
            and datasets['ds003810']['license'] == 'CC0-1.0', 'a released dataset record changed')
    return {
        'datasets': datasets,
        'models': {'eeg-fm-masking': {'paper': 'https://arxiv.org/abs/2609.33487', 'arxiv_id': '2609.33487',
                                      'weights_licence': 'CC-BY-4.0', 'weights_note': 'cite arXiv:2609.33487',
                                      'code_licence': 'MIT', 'code_repository': FM_REPO,
                                      'code_revision': code_revision, 'weights_distributed': False}},
        'terms': {'record': ARXIV_URL, 'paper': PAPER_LICENCE, 'code': CODE_TERMS, 'weights': WEIGHTS_TERMS},
        'summary': RIGHTS_SUMMARY,
    }


# ---------------------------------------------------------------------------- rounding (M1)
FORMAT_RULES = (
    (re.compile(r'\.balanced_accuracy_pct$'), 'pct2raw'),
    (re.compile(r'\.difference_pp$'), 'ppr2'),
    (re.compile(r'\.interval_95_pp\[[01]\]$'), 'sgr2'),
    (re.compile(r'^\$\.c\.probes\.cells\[\d+\]\.(?:target|context)_(?:channel|time)_pct$'), 'pct1raw'),
    (re.compile(r'^\$\.c\.probes\.chance_pct\.channel$'), 'pct2raw'),
    (re.compile(r'^\$\.c\.probes\.chance_pct\.time$'), 'pct1raw'),
    (re.compile(r'^\$\.c\.content_dependence\.cells\[\d+\]\.native_minus_\w+$'), 'num3'),
    (re.compile(r'^\$\.paper\.setting_as_stated\.parameters$'), 'm2'),
)


def leaf_format(trail, value):
    for pattern, f in FORMAT_RULES:
        if pattern.search(trail):
            return f
    require(isinstance(value, int), f'{trail}: a measured figure with no printed format')
    return 'count'


def set_leaf(payload, trail, value):
    parts = re.findall(r'\.([^.\[\]]+)|\[(\d+)\]', trail[1:])
    node = payload
    for name, idx in parts[:-1]:
        node = node[name] if name else node[int(idx)]
    name, idx = parts[-1]
    node[name if name else int(idx)] = value


def round_payload(payload):
    """Every printed leaf through site_rounding.store: a leaf within 1e-9 of a dyadic half is stored as the half, every
    other leaf keeps its raw value; TieError stops the export."""
    ties = []
    for trail, value in list(walk(payload)):
        if not number(value):
            continue
        f = leaf_format(trail, value)
        stored, tie = site_rounding.store(value, f)
        if isinstance(value, int):
            require(stored == value and tie is None, f'{trail}: a count is not printed as itself')
            continue
        if tie:
            ties.append({'leaf': trail, **tie})
        if stored != value:
            set_leaf(payload, trail, stored)
    return ties


# ---------------------------------------------------------------------------- the boundary
def key_check(value):
    for trail, k in keys(value):
        here = f'{trail}.{k}'
        lk = k.lower()
        require(k in ALLOWED_KEYS or (lk not in REFUSED_KEYS and not lk.startswith(REFUSED_KEY_PREFIXES)
                                      and not any(p in lk for p in REFUSED_KEY_PARTS)), f'refused field: {here}')


def guard_findings(value, scope='nsp'):
    """nsp_guard on every key and string: the NSP_SCOPE digests (a number written with a thousands comma is joined
    first, so the paper's number at the venue is caught in either spelling), CHECKPOINT_CLAIM and the NSP plain-word
    list; and blocks_cca.REFUSED_TEXT."""
    out = []
    for trail, s in strings(value):
        joined = re.sub(r'(?<=\d),(?=\d{3}(?!\d))', '', s)
        found = nsp_guard.string_findings(s, scope) + [f for f in nsp_guard.string_findings(joined, scope)
                                                        if f.startswith('token:')]
        if REFUSED_TEXT.search(s):
            found.append('refused-text')
        out += [f'{trail}: {f}' for f in dict.fromkeys(found)]
    return out


def prose_check(payload, private, people, forbidden_sentences):
    for trail, text in strings(payload):
        require(not LOCAL_ROOTS.search(text), f'private path in export: {trail}')
        require(not HAN.search(text), f'Han characters in export: {trail}')
        for n in private:
            require(not re.search(rf'(?<![A-Za-z0-9]){re.escape(n)}(?![A-Za-z0-9])', text, re.IGNORECASE),
                    f'a private host, user or volume name in export: {trail}')
        for n in people:
            require(not re.search(rf'\b{re.escape(n)}\b', text, re.IGNORECASE), f'an author or affiliation: {trail}')
        for s in forbidden_sentences:
            require(s.lower() not in text.lower(), f'{trail}: a sentence the handoff forbids')
        require(not DISTRIBUTED.search(text), f'{trail}: a distributed-training finding')
        require(not SIGN_COUNT.search(text), f'{trail}: a seed-by-fold sign count')
        require(not PLATFORM.search(text), f'{trail}: the article platform')
        require(not VENUE_STATUS.search(text), f'{trail}: a venue status word')
        require(not COMMENTER.search(text), f'{trail}: the thread figure')
        require(not DECISION_ID.search(text), f'{trail}: an internal decision id')
        require(not NEGATIVE_PLACEMENT.search(text), f'{trail}: the placement is stated by what it is outside')
        if VERBATIM.match(trail):
            continue
        if trail != '$.paper.version':
            require(not VERSION_LABEL.search(text), f'a version label in export text: {trail}')
        require(not MONTH_LABEL.search(text), f'a month name in export text: {trail}')
        if not trail.startswith('$.release_record'):
            require(not UPDATE_MARKER.search(text), f'an update word in export text: {trail}')
        if NOT_PROSE.match(trail) or trail.endswith('.<key>') or URL.fullmatch(text):
            continue
        for sentence in re.split(r'(?<=[.;:])\s+', text):
            if sentence.rstrip().endswith('?'):
                continue
            if CLAIMS.search(sentence):
                require(NEGATION.search(sentence), f'{trail}: an unsupported claim without a negation: {sentence!r}')
    for trail, v in walk(payload):
        require(not (isinstance(v, float) and v == 0.55), f'{trail}: the thread figure')


def rights_check(payload):
    """D63 and M7: the code sentence exactly, no link for the reference code, and no URL in the NSP terms or the
    summary other than the arXiv record; every URL elsewhere in rights is one the released records already carry."""
    r = payload['rights']
    require(r['summary'].count(CODE_SENTENCE) == 1 and not URL.search(r['summary']), 'the rights summary')
    require(r['terms'] == {'record': ARXIV_URL, 'paper': PAPER_LICENCE, 'code': CODE_TERMS, 'weights': WEIGHTS_TERMS},
            'the NSP terms')
    require(payload['release_record']['rights'] == r['summary'], 'the release record states other rights')
    allowed = {ARXIV_URL, 'https://arxiv.org/abs/2609.33487', FM_REPO}
    for key in ('eegmat', 'ds003810'):
        allowed |= set(URL.findall(json.dumps({k: v for k, v in r['datasets'][key].items() if k != 'published_here'})))
    for trail, s in walk(r, '$.rights'):
        if isinstance(s, str):
            for u in URL.findall(s):
                require(u in allowed, f'{trail}: a URL the released records do not carry')
    for trail, s in walk(payload):
        if isinstance(s, str):
            require(not re.search(r'github\.com/(?!PierreGtch/eeg-fm-masking\b)', s), f'{trail}: another code link')
            for sentence in re.split(r'(?<=[.;])\s+', s):
                if re.search(r'\bMIT\b', sentence) and not trail.startswith(('$.rights.models', '$.paper.reference_code',
                                                                             '$.rights.terms')):
                    require(re.search(r'\bcode\b', sentence), f'{trail}: MIT beside something other than code')


def withheld_values(docs):
    """Long floats of the never-written fields: seed-by-fold and per-fold values, each job's diagnostics, absolute
    cosines, predictor and marginal statistics, the interpretations' spreads and direction summaries, the audit
    residuals and the resource figures."""
    out = set()

    def take(v):
        for trail, x in walk(v):
            if long_float(x) and not re.search(r'\.chance(?:_pct)?$', trail):
                out.update({x, x * 100})
    A, C, aC, S = (docs[k] for k in ('nsp.aggregateA', 'nsp.aggregateC', 'nsp.auditC', 'nsp.supplementAggregate'))
    for r in A['contrasts'] + C['contrasts'] + S['contrasts']:
        take(r.get('fold_mean_difference_pp'))
    for doc in (C, aC):
        take(doc['all_seed_fold_cell_summaries'])
        take(doc['all_seed_fold_contrasts'])
        take(doc['diagnostic_aggregates'])
    take(aC['equal_person_context_diagnostics'])
    take(S['all_seed_fold_curves'])
    take(docs['nsp.supplementAudit']['all_seed_fold_curves'])
    ic = docs['nsp.interpretationC']
    for m in ic['mechanism_summary_by_cell']:
        take(m['target_predictor_and_marginal_15job_summary'])
        take(m['test_context_equal_person_weighted_cosine'])
        for k in m['position_probe_15job_descriptive_summary'].values():
            take({x: y for x, y in k.items() if x != 'mean_pct' and x != 'chance_pct'})
        for k in m['within_model_fixed_target_intervention_drops'].values():
            take({x: y for x, y in k.items() if x != 'equal_person_weighted_mean'})
    for k in ('all15_seed_fold_contrasts', 'seed_fold_direction_summary', 'per_seed_equal_person_contrasts',
              'all60_mechanism_diagnostic_compact_rows', 'complete_factorial_descriptive_arithmetic'):
        take(ic[k])
    si = docs['nsp.supplementInterpretation']
    take(si['all12_trained_minus_init_seedfold_direction_summaries'])
    take([{k: v for k, v in r.items() if '_minus_' in k}
          for r in docs['nsp.interpretationA']['all_six_task_model_readout_adaptation']])
    take(docs['nsp.replay']['comparisons'])
    for k in ('nsp.auditA', 'nsp.auditC'):
        take(docs[k]['verification'])
    take(S['maximum_independent_normal_residual'])
    take(docs['nsp.supplementProtocol']['resources'])
    take(docs['nsp.studyState'].get('resource'))
    seeds = set(docs['nsp.protocol']['stage_C']['training_proposal']['paired_seeds'])
    seeds.add(C['uncertainty']['seed'])
    return {v for v in out if v not in TRIVIAL}, seeds


def coincidences(docs):
    """Withheld long floats that equal approved figures by coincidence, read at the approved figures' keys: the 100 %
    trained − untrained difference of ResID0 · topology (equal to a per-fold mean of stage A) and the EEGMAT JEPA
    near-zeroed cell under the fixed head (equal to seed-by-fold cells), as plan §1.4 lists them, and the 25 %
    trained − untrained difference of ResID1 · topology (equal to one seed's interaction contrast)."""
    S, A = docs['nsp.supplementAggregate'], docs['nsp.aggregateA']
    return {one(S['contrasts'], 'coincidence', contrast='ResID0_Topology-minus-RandomInit',
                fraction_percent=100)['mean_difference_pp'],
            one(S['contrasts'], 'coincidence', contrast='ResID1_Topology-minus-RandomInit',
                fraction_percent=25)['mean_difference_pp'],
            one(A['all_condition_summaries'], 'coincidence', task='eegmat', model='jepa', condition='near',
                train_column='clean')['equal_person_bac_pct']}


def forbidden_handoff_sentences(docs):
    """The English sentences the handoff forbids, read from it (string checks only)."""
    m = re.search(r'英文禁用句：(.+)', docs['nsp.handoff'])
    require(m is not None, 'the handoff no longer lists its forbidden English sentences')
    return [s.strip().rstrip('。') for s in m.group(1).split(' / ') if s.strip()]


def manifest_check(manifest):
    """The manifest's own words: no venue token, no word of the NSP plain-word list, no host or path (M17, M43)."""
    found = guard_findings(manifest)
    require(not found, f'the manifest: {nsp_guard.first_findings(found)}')
    for k in ('checked_at', 'checked_by'):
        require(k in manifest, f'the manifest has no {k}')
    require('decisionsOfThisRelease' in manifest['approval'], 'the manifest has no decisionsOfThisRelease')
    for trail, s in strings(manifest):
        require(not LOCAL_ROOTS.search(s) and not HAN.search(s), f'the manifest: {trail}')
        require(not re.search(r'\bworkstation\b', s, re.I), f'the manifest: {trail}')
        quoted = trail.startswith(('$.approval.ownerDecisions.quoted', '$.approval.basis'))
        require(quoted or not DECISION_ID.search(s), f'the manifest names a decision id outside its quotes: {trail}')


# ---------------------------------------------------------------------------- build
def held_stub(manifest):
    return {'schema_version': SCHEMA, 'release_id': manifest['release_id'], 'generated_at': manifest['freeze_date'],
            'publication': 'held'}


def build(manifest_bytes, inputs=INPUTS):
    manifest = json.loads(manifest_bytes)
    require(manifest['release_id'] == RELEASE_ID, 'another release id')
    require(manifest['freeze_date'] == '2026-11-06' == manifest['releaseRecord']['date'], 'another freeze date')
    require(manifest['approval']['decision'] == 'aggregate_preview', 'the manifest does not approve an aggregate')
    require(manifest['holds'] == [], 'this release has no hold')
    require(manifest['publication'] in ('released', 'held'), 'the release switch is released or held')
    manifest_check(manifest)
    owner_decisions(manifest)
    docs = load(manifest, inputs)
    if manifest['publication'] == 'held':
        return held_stub(manifest)
    statuses(docs, manifest)
    authority(docs)
    pins = manifest['records']['pins']
    rr = manifest['releaseRecord']
    require(rr['researchRelease'] == RESEARCH_RELEASE, 'the research-release sentence')
    require(rr['rights'] == RIGHTS_SUMMARY, 'the release record states other rights')
    require(PLACEMENT_PHRASE in rr['decision'] and ARXIV_CITE + ' only' in rr['decision'], 'the release decision')
    require(rr['binding'] == 'This record approves the served file the export audit names.', 'the binding sentence')
    np_ = manifest['notPublished']
    listed = flat(' '.join(np_))
    require(len(np_) == 4 and all(p in listed for p in NOT_PUBLISHED_PHRASES), 'the not-published list')
    ten = docs['published']['tenSecond']['not_published']
    require(np_[3] in ten and np_[3].startswith('Checkpoints and weights: '), 'the weights sentence is not the '
                                                                              'ten-second panel’s')
    c = c_block(docs)
    supplement = supplement_block(docs, c)
    a = a_block(docs)
    checkpoints, code_revision = checkpoint_pins(docs)
    pin = lambda label: pins[label]['sha256']
    payload = {
        'schema_version': SCHEMA,
        'release_id': manifest['release_id'],
        'generated_at': manifest['freeze_date'],
        'status': 'aggregate_preview',
        'publication': manifest['publication'],
        'title': TITLE,
        'question': QUESTION,
        'placement': {
            'page': '/topics/pilot-studies/', 'anchor': 'nsp-components', 'after_anchor': 'eegmat-ten-second',
            'blocks': [{'id': 'c', 'anchor': 'nsp-components-c'}, {'id': 'supplement',
                                                                   'anchor': 'nsp-components-supplement'},
                       {'id': 'a', 'anchor': 'nsp-components-a'}],
            'pointers_from': [{'page': '/topics/does-pretraining-help/', 'block': 'supplement'},
                              {'page': '/methods/eeg-fm-masking/', 'block': 'a'},
                              {'page': '/topics/fewer-electrodes/', 'block': 'a'}],
            'pointers_carry_figures': False, 'counted_in_pilots': False, 'leaderboard': False,
            'core_matrix_row': False, 'new_dataset_count': 0, 'new_model_count': 0, 'text': PLACEMENT_TEXT,
        },
        'metric_units': METRIC_UNITS,
        'scope': SCOPE,
        'paper': paper_block(docs),
        'c': c,
        'supplement': supplement,
        'a': a,
        'not_run': [{'id': i, 'text': t} for i, t in NOT_RUN],
        'shared_limitations': [{'id': i, 'text': t} for i, t in SHARED_LIMITATIONS],
        'rights': rights_block(docs, code_revision),
        'release_record': {'date': rr['date'], 'decided': manifest['approval']['date'], 'decision': rr['decision'],
                           'rights': rr['rights'], 'research_release': rr['researchRelease'],
                           'binding': rr['binding']},
        'not_published': np_,
        'provenance': {
            'manifest_sha256': sha(manifest_bytes),
            'source_sha256': {'a': pin('nsp.aggregateA'), 'c': pin('nsp.aggregateC'),
                              'supplement': pin('nsp.supplementAggregate')},
            'audit_sha256': {'a': pin('nsp.auditA'), 'c_first': pin('nsp.auditC1'), 'c': pin('nsp.auditC'),
                             'supplement': pin('nsp.supplementAudit'), 'replay': pin('nsp.replay')},
            'interpretation_sha256': {'a': pin('nsp.interpretationA'), 'c': pin('nsp.interpretationC'),
                                      'c_auditor_correction': pin('nsp.auditorCorrection'),
                                      'final': pin('nsp.finalCheck'), 'supplement': pin('nsp.supplementInterpretation'),
                                      'supplement_final': pin('nsp.supplementFinal'), 'replay': pin('nsp.replayCheck')},
            'protocol_sha256': {'main': pin('nsp.protocol'), 'supplement': pin('nsp.supplementProtocol')},
            'checkpoints_as_run': checkpoints,
            'released_files_unchanged': list(RELEASED_FILES_UNCHANGED),
        },
    }
    require(sorted(RELEASED_FILES_UNCHANGED) == sorted(Path(p['path']).name for p in manifest['published'].values()),
            'the unchanged-file list is not the pinned released files')
    ties = round_payload(payload)
    payload['rounding'] = site_rounding.rounding_block(ties)
    boundary(payload, docs)
    return payload


def boundary(payload, docs):
    """Everything the served file must not hold (plan §1.6 items 8–10, D45, D46, D63, M7, M31, M43)."""
    key_check(payload)
    found = guard_findings(payload)
    require(not found, f'nsp_guard: {nsp_guard.first_findings(found)}')
    private = private_names(docs)
    require(len(private) >= 5, 'the private names were not read from the pinned records')
    prose_check(payload, private, people_names(docs['nsp.arxiv']), forbidden_handoff_sentences(docs))
    rights_check(payload)
    validate_public(payload)
    require(payload['paper']['url'] == ARXIV_URL and payload['paper']['arxiv_id'] == ARXIV_ID
            and payload['paper']['version'] == 'v1' and payload['rights']['terms']['record'] == ARXIV_URL,
            'the paper is cited by its arXiv v1 record only')
    for trail, s in walk(payload):
        if isinstance(s, str) and ARXIV_ID in s:
            require(trail in ('$.paper.arxiv_id', '$.paper.url', '$.rights.terms.record')
                    or s.count(ARXIV_ID) == s.count(ARXIV_CITE), f'{trail}: the paper cited otherwise than {ARXIV_CITE}')
    people = [v for t, v in walk(payload) if t.endswith('.people')]
    require(set(people) == {36, 10}, 'a count of people other than the cohorts of 36 and 10 (D45)')
    published = set(numbers(payload))
    secret, seeds = withheld_values(docs)
    require(not (seeds & published), 'a seed reached the export')
    leaked = secret & published
    require(leaked <= coincidences(docs) and coincidences(docs) <= published,
            f'a withheld value reached the export: {sorted(leaked - coincidences(docs))[:3]}')


def serialized(payload):
    return (json.dumps(payload, indent=2, ensure_ascii=False) + '\n').encode()


def serialized_export(manifest_path=MANIFEST):
    return serialized(build(manifest_path.read_bytes()))


def export(manifest_path=MANIFEST, outputs=OUTPUTS, run_audit=True):
    manifest_bytes = manifest_path.read_bytes()
    manifest = json.loads(manifest_bytes)
    stage_records(manifest)
    payload = build(manifest_bytes)
    data = serialized(payload)
    if payload['publication'] == 'held':
        # Held: a stub in site/src/data only; the served public copy goes; no hold is written anywhere.
        outputs[0].parent.mkdir(parents=True, exist_ok=True)
        outputs[0].write_bytes(data)
        if outputs[1].exists():
            outputs[1].unlink()
        return {'publication': 'held', 'written': outputs[0].name}
    for out in outputs:
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(data)
    if not run_audit:
        return {'publication': 'released'}
    # The audit is a separate program: it reads these bytes and the pinned sources, and nothing of build().
    import audit_nsp_components_export
    return audit_nsp_components_export.write_audit()


if __name__ == '__main__':
    print(json.dumps(export(), indent=2, ensure_ascii=False))
