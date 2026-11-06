"""Release LaBraM at Scale's encoders and REVE Small as frozen probes on the eight core protocols, with the Quark
ladder's paired differences and the Quark-G step, aggregate-only, beside the core matrix.

Two studies, one file. E4 ran five LaBraM at Scale encoders (Quark-B, Quark-L and Quark-H, and the Large encoders of the
Atom and Molecule collections) and REVE Small's early checkpoint through the published frozen recipe on the CPU route,
with the ladder's two prespecified dataset-weighted steps (Quark-L minus Quark-B, Quark-H minus Quark-L) and their
per-protocol detail. Its follow-up (e4g) ran Quark-G and a re-run of Quark-H on the same GPU and read the third step,
Quark-G minus Quark-H, with E4's weights and resampling. The owner's decisions D54 and D60 publish the follow-up with the
E4 rows; D58 prints the idle cohort size, four people, as a protocol fact.

Its own publication boundary. Every figure is read from a record the release manifest pins by SHA-256, and only from a
read-only copy of that record in the review folder's git-ignored inputs (D59): the exporter copies each pinned record
there once, makes the copy read-only and refuses it unless the original and the copy both hash to the pin. The records
carry private storage paths and host names; they are pinned, never published, and no label of theirs is copied: every
string in the file is composed here.

What this export refuses:
- either study unless its numeric audit passes every check (E4 38 of 38, the follow-up 41 of 41) and its interpretation
  record passes with no holds; the follow-up unless its aggregate has the schema e4g-quark-giant/aggregate/v1, eight
  Quark-G cells, seven Quark-G minus Quark-H rows and their dataset-weighted average, nothing not run or not computed, and
  an attention-kernel check that passed on all eight protocols with every minimum cosine at or above 0.999;
- REVE Small unless the export-stage re-extraction receipt is pinned with the result 'matched' (otherwise every REVE
  Small item is left out and the manifest records why);
- the re-run Quark-H cells as cells, the bridge and re-run values, the attention-kernel values, any Quark-G minus Quark-B
  or Quark-L value, any sum of ladder steps, the unweighted mean, context intervals, run facts, guard records and the
  kill log;
- per-person, per-fold, per-window and per-seed values, counts of people meeting a criterion, private paths, host,
  machine and user names, a version label or update marker, ranking, trend or scaling words, and any figure that does
  not print its exact value rounded half away from zero (pipeline/publication/site_rounding.py).

    python3 pipeline/publication/export_foundation_checkpoints_update.py           # write both served copies
    python3 pipeline/publication/export_foundation_checkpoints_update.py --check   # rebuild and compare the bytes
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
import stat
import sys
from fractions import Fraction
from pathlib import Path

from export_snapshot import validate_public
import site_rounding
from ssvep_followups import blocks_cca

PROJECT = Path(__file__).resolve().parents[2]
REVIEW = PROJECT / 'research/publication_review_20261106'
MANIFEST = REVIEW / 'foundation-checkpoints-release-manifest.json'
EXPORT_AUDIT = REVIEW / 'foundation-checkpoints-export-audit.json'
INPUTS = REVIEW / 'inputs/foundation-checkpoints'
OUTPUTS = (PROJECT / 'site/src/data/foundation-checkpoints-update.json',
           PROJECT / 'site/public/data/foundation-checkpoints-update.json')
RELEASE_ID = 'foundation-checkpoints-update-20261106'
SCHEMA = 'bci-report-foundation-checkpoints-update-v1'
FREEZE_DATE = '2026-11-06'
SERVED_NAME = 'foundation-checkpoints-update.json'
E4_SCHEMA_PREFIX = 'e4-new-checkpoints/aggregate/v2'
E4G_SCHEMA = 'e4g-quark-giant/aggregate/v1'
E4_CHECKS, E4G_CHECKS = 38, 41
N1_MIN_COSINE = 0.999

E4_DIR = 'research/site_round_20261105/experiments/e4-new-checkpoints/'
E4G_DIR = 'research/site_round_20261105/experiments/e4g-quark-giant/'
E4_RECORDS = {
    'protocol': 'protocol.json', 'amendments': 'amendments.json', 'freeze': 'freeze.json', 'inputs': 'inputs.json',
    'adapter_receipts': 'adapter-receipts.json', 'smoke_test': 'smoke-test.json', 'smoke_test_a1': 'smoke-test-A1.json',
    'aggregate': 'aggregate.json', 'seal': 'seal.json', 'run_log': 'run-log.json', 'run_receipt': 'run-receipt.json',
    'audit': 'audit.json', 'pre_execution_review': 'review/pre-execution-review.json',
    'interpretation_review': 'review/interpretation-review.json',
    'handoff': 'LaBraM at Scale Ladder and REVE Small Results Handoff.md'}
E4G_RECORDS = {
    'protocol': 'protocol.json', 'amendments': 'amendments.json', 'freeze': 'freeze.json', 'inputs': 'inputs.json',
    'smoke_test': 'smoke-test.json', 'smoke_test_a1': 'smoke-test-A1.json', 'audit_brief_n1': 'audit-brief-n1.json',
    'aggregate': 'aggregate.json', 'seal': 'seal.json', 'run_log': 'run-log.json', 'run_receipt': 'run-receipt.json',
    'pre_execution_review': 'review/pre-execution-review.json', 'audit': 'audit.json',
    'interpretation_review': 'review/interpretation-review.json', 'handoff': 'Quark-G Follow-up Results Handoff.md'}
STUDIES = {'e4': (E4_DIR, E4_RECORDS), 'e4g': (E4G_DIR, E4G_RECORDS)}
PROVENANCE_KEYS = ('protocol', 'amendments', 'freeze', 'aggregate', 'audit', 'seal', 'interpretation_review', 'handoff')
QUOTED_DECISIONS = ('D37', 'D45', 'D46', 'D47', 'D54', 'D58', 'D60')
NEUTRAL_OWNER_COPY = 'research/publication_review_20261106/owner-decisions.json'
RECEIPT_PATH = 'research/publication_review_20261106/evidence/reve-small-reextract-receipt.json'
RECEIPT_SCRIPT = 'research/publication_review_20261106/evidence/reve_small_reextract.py'
RELEASED_UNCHANGED = (
    'site/src/data/foundation-models-update.json', 'site/public/data/foundation-models-update.json',
    'site/src/data/mvp.json', 'site/src/data/eegpt-core-update.json', 'site/public/data/eegpt-core-update.json',
    'site/src/data/deployment-topics.json', 'site/public/data/deployment-topics.json',
    *(f'site/public/data/foundation-models-{p}.csv' for p in (
        'mi-rest', 'idle', 'beta-8ch', 'beta-4ch', 'arithmetic-rest', 'p300-target', 'semantic-target', 'sleep-scalp')))
RELEASED_PIN_PREFIX = {'foundation-models-update.json': 'eaaaaccb', 'mvp.json': '113de335',
                       'eegpt-core-update.json': '8563862b', 'deployment-topics.json': '708e6daa'}

# ---------------------------------------------------------------------------------------------- the editorial table
PROTOCOLS = ('mi-rest', 'idle', 'beta-8ch', 'beta-4ch', 'arithmetic-rest', 'p300-target', 'semantic-target', 'sleep-scalp')
SCORED = tuple(p for p in PROTOCOLS if p != 'idle')
TITLES = {'mi-rest': 'Motor imagery & rest', 'idle': 'Idle & command', 'beta-8ch': 'SSVEP · 8 channels',
          'beta-4ch': 'SSVEP · 4 channels', 'arithmetic-rest': 'Arithmetic & rest', 'p300-target': 'P300 target ERP',
          'semantic-target': 'Semantic target ERP', 'sleep-scalp': 'Sleep staging'}
DATASETS = {'mi-rest': 'ds003810', 'idle': 'ds005342', 'beta-8ch': 'BETA', 'beta-4ch': 'BETA', 'arithmetic-rest': 'EEGMAT',
            'p300-target': 'ds006593', 'semantic-target': 'ds005383', 'sleep-scalp': 'EESM19'}
# The licence each protocol's record states, and the term printed (the stricter one where the sources differ, D47).
LICENCES = {'ds003810': ('CC0-1.0', 'CC0-1.0'), 'ds005342': ('CC0-1.0', 'CC0-1.0'), 'BETA': ('CC BY 4.0', 'CC BY 4.0'),
            'EEGMAT': ('ODC-By 1.0', 'ODC-By 1.0'), 'ds006593': ('CC0-1.0', 'CC0-1.0'),
            'ds005383': ('CC BY 4.0', 'CC BY 4.0, the stricter of the two stated terms'), 'EESM19': ('CC0-1.0', 'CC0-1.0')}
# (id, name, family, collection, size, role) in the order the study ran them, grouped by family and size, never by score.
E4_MODELS = (
    ('quark-base', 'LaBraM at Scale Quark-B', 'labram-at-scale', 'quark', 'B', 'ladder'),
    ('quark-large', 'LaBraM at Scale Quark-L', 'labram-at-scale', 'quark', 'L', 'ladder'),
    ('quark-huge', 'LaBraM at Scale Quark-H', 'labram-at-scale', 'quark', 'H', 'ladder'),
    ('atom-large', 'LaBraM at Scale Atom-L', 'labram-at-scale', 'atom', 'L', 'exposed-flagged'),
    ('molecule-large', 'LaBraM at Scale Molecule-L', 'labram-at-scale', 'molecule', 'L', 'exposed-flagged'),
    ('reve-small', 'REVE Small', 'reve', None, None, 'early-checkpoint'))
REVE_SMALL = 'reve-small'
GIANT = ('quark-giant', 'LaBraM at Scale Quark-G', 'quark', 'G', 'ladder')
COLLECTION_NAME = {'quark': 'Quark', 'atom': 'Atom', 'molecule': 'Molecule'}
# Backend labels in the released style (M32), keyed by the record's device; prose never names the machine.
BACKEND = {'cpu': 'Local Ubuntu / CPU', 'cuda': 'Local Ubuntu / CUDA'}
NORMALISATION = {'scale100': ('uV/100', 'divided by 100'),
                 'zscore15': ('z-score', 'a per-channel z-score over each segment, clipped at ±15'),
                 'reve': ('mean removal', "each segment's per-channel mean removed, then divided by 100")}
POOLING = {'labram-at-scale': ('mean over all patch tokens after the pretrained final LayerNorm',
                               'the mean of the patch tokens after the pretrained final LayerNorm'),
           'reve': ('attention_pooling', "attention pooling with the pretrained query token")}
FLAG = "its pretraining corpus includes this protocol's dataset"
LABEL = 'early checkpoint (epoch 15 of 200)'
LAS_CODE = ('AlbertMentat/LaBraM-at-Scale', 'faa387d9')
LAS_WEIGHTS = ('Pan-Junyu/LaBraM-at-Scale', 'a0b0ce27')
REVE_POSITIONS = 'brain-bzh/reve-positions @ befa5b57'
LAS_PAPER, LAS_CITE_ALSO = 'https://arxiv.org/abs/2611.03165', 'https://arxiv.org/abs/2405.18765'
REVE_PAPER = 'https://arxiv.org/abs/2510.21585'
LAS_CITATION = ('Pan J-Y, Yin R, Lu B-L, Li D, Zheng W-L, Wang Y. LaBraM at Scale: Scaling Data and Models for EEG '
                'Pretraining. arXiv 2611.03165, 2026.')
REVE_LICENCE = 'REVE Responsible Use License v1.0'
EXPOSURE_FILE = 'data_manifests/pretraining/datasets.csv'
REVE_CORPUS_CHECKED = '2026-10-04'

# The Quark-G templates (plan §11.3), English, with {slot} placeholders; the site, the release entry and the
# dataset-card builder fill them from `slots`. Every template holding a figure of the Quark-G step, or a list read from
# its rows, carries the probe-width clause in the same sentence.
WIDTH_CLAUSE = '800 to 1600'
TEMPLATES = {
    'T-LADDER-H3': 'The Quark ladder: B, L, H and G',
    'T-READ': ('Under this probe, among Quark-B, Quark-L and Quark-H, the larger released encoders did not reach a higher '
               'average balanced accuracy on these protocols.'),
    'T-C4AVG': ('Quark-G minus Quark-H, with both encoders run on the same GPU, averaged {c4} over the six datasets, '
                'dataset-weighted (95% interval {lo} to {hi}); the probe\'s input width doubles from 800 to 1600 under '
                'one fixed penalty, so this step includes that change.'),
    'T-W': ('One fixed ridge probe (α = 100 on standardised training-fold features) reads every encoder; the feature '
            'width grows from 200 to 400 to 800 to 1600, so each step, the Quark-G step included, includes the probe\'s '
            'width under one penalty.'),
    'T-REL': ('Each Quark size, Quark-G included, comes with its own pretraining recipe; the ladder compares the encoders '
              'as released.'),
    'T-AVG': ('Each of the six datasets weighs one sixth; the two BETA montages, the same 70 people, one twelfth each. '
              'The values are balanced-accuracy points across 2-, 5- and 40-class protocols, not normalised effects. '
              'The intervals resample people within these datasets, not the choice of datasets, and the three step '
              'summaries, prespecified in two protocols, carry no multiplicity correction.'),
    'T-C4CAP': ('Quark-G minus Quark-H, both on the same GPU: paired participant bootstrap, 10,000 draws; the probe\'s '
                'input width doubles from 800 to 1600 under one fixed penalty.'),
    'T-C4PP': ('Per protocol, Quark-G was lower than Quark-H on {lower_list} and higher on {higher_list}, each step '
               'including the probe\'s input width doubling from 800 to 1600 under one fixed penalty; the other {k} '
               'intervals include zero. If no true difference existed, about {expected} of the {intervals} intervals '
               'would exclude zero by chance; {top_two} carry most of the average, and the two BETA montages are the '
               'same people.'),
    # The records: the re-run reproduces the CPU Quark-H cells on six scored protocols and idle; on beta-4ch two
    # window predictions differ (a net change of one window's weight), so the text names the two predictions.
    'T-DEV': ('Quark-G and the Quark-H baseline of its step ran on Local Ubuntu / CUDA; the Quark-H cells shown ran on '
              'Local Ubuntu / CPU. The GPU re-run reproduces them except two window predictions on beta-4ch, where the '
              'step reads {b4step} against the GPU baseline ({b4disp} against the cell shown) and, like every Quark-G '
              'step, includes the probe\'s input width doubling from 800 to 1600 under one fixed penalty.'),
    'T-DEV-SHORT': ('Run on Local Ubuntu / CUDA; its step is read against a GPU re-run of Quark-H and includes the '
                    'probe\'s input width doubling from 800 to 1600 under one fixed penalty (see the topic page).'),
    'T-METH': ('On the GPU path, one published cell (LaBraM, arithmetic and rest) was re-extracted and matched its '
               'published value.'),
    'T-R4': ('Quark-G minus Quark-H, with both encoders on the same GPU: {c4} averaged over six datasets, '
             'dataset-weighted (95% interval {lo} to {hi}); the probe\'s input width doubles from 800 to 1600 under one '
             'fixed penalty, so the step includes that change.'),
}
# Slot -> leaf path in this payload (dot-separated; a list index is a number). The four computed slots of T-C4PP point at
# the rows they are read from: lower_list and higher_list are the protocols whose interval excludes zero, by sign, in
# protocol order; k is the number of rows whose interval includes zero; top_two are the two rows with the largest
# |weight × difference|. Every other slot is one figure.
SLOTS = {
    'c4': 'quark_giant.step.difference', 'lo': 'quark_giant.step.interval_95.0', 'hi': 'quark_giant.step.interval_95.1',
    'b4step': 'quark_giant.device_note.beta4ch_step', 'b4disp': 'quark_giant.device_note.beta4ch_against_displayed',
    'expected': 'quark_giant.multiplicity.expected_excluding_zero_by_chance',
    'intervals': 'quark_giant.multiplicity.intervals',
    'lower_list': 'quark_giant.per_protocol', 'higher_list': 'quark_giant.per_protocol', 'k': 'quark_giant.per_protocol',
    'top_two': 'quark_giant.per_protocol'}
C4_PREFIXES = ('quark_giant.per_protocol', 'quark_giant.step', 'quark_giant.device_note')

# Printed leaves and their formats (entities.ts formatFig): every one goes through site_rounding.store.
FMT = {'percent': 'pct1raw', 'macro_f1': 'num3', 'auroc': 'auc3', 'count': 'count', 'parameters': 'm2',
       'difference': 'pp2', 'bound': 'sgn2', 'multiplicity': 'count', 'device_note': 'pp2'}

# ------------------------------------------------------------------------------------------------- refusals
REFUSED_KEYS = {'host', 'device', 'wall_seconds', 'completed_at', 'features_sha256', 'run_facts', 'bootstrap_seed',
                'seed', 'seeds', 'kills', 'guard', 'repeat_probe', 'sdp', 'memory', 'interval_kind', 'display_name',
                'publication_role', 'synthetic', 'abstain', 'always_abstain_people', 'bridges', 'n1'}
REFUSED_KEY_FRAGMENTS = ('per_person', 'per_participant', 'per_subject', 'per_fold', 'per_trial', 'per_window',
                         'per_seed', 'threshold', 'seconds', 'timing', 'elapsed', 'rss', 'host', 'cuda', 'kill',
                         'guard', 'gpu_busy', 'participant_id', 'subject', 'private', 'unweighted', 'meeting')
HOSTS = re.compile(r'/(?:Users|home|Volumes|mnt|root|private|tmp|srv|media|var|opt)\b|(?:^|[\s(])~/|trx|gal4|bci_arena'
                   r'|\btwu\b|hy-trx50|\bworkstation', re.IGNORECASE)
REFUSED_WORDS = re.compile(
    r'\bkill(?:s|ed|ing)?\b|\bpid\b|foreign process|gpu_busy|mps daemon|\bguards?\b|\blater\b|\bpending\b|\bwill\b'
    r'|in this release|\btrends?\b|\bscaling\b|\bbest\b|\btop\b|\bworst\b|\bweakest\b|\bstrongest\b|\bwinners?\b'
    r'|\bbeats?\b|\bleads\b|\branks?\b|\branked\b|\branking\b|\boutperform|\bsuperior\b|\bsignifican'
    r'|eeg-fm-masking|\biclr\b|openreview|\bsubmission|\banonymous\b|\bnot run\b|(?<![\w-])(?:new|added|updated?)(?![\w-])'
    r'|\bnew in\b|\bsince 20\d\d|\bsoon\b|\bdiminish|\bdeclines?\b|state[- ]of[- ]the[- ]art', re.IGNORECASE)
VERSION_LABEL = re.compile(r'(?<![./\w-])v\d+\b')
REVE_SMALL_TEXT = re.compile(r'reve[ _-]?small|early checkpoint|3565bdcb|reve-positions|2510\.21585', re.IGNORECASE)
# The paper title is a bibliographic fact; it is the one string where the word "Scaling" stands.
TITLE_EXEMPT = {'rights.labram_at_scale.citation'}
# Every key the file may hold; the containers below hold data keys (protocol ids, template ids, slot names, records).
ALLOWED_KEYS = {
    'schema_version', 'release_id', 'generated_at', 'status', 'title', 'placement', 'metric_units', 'design', 'protocols',
    'models', 'cells', 'ladder', 'quark_giant', 'exposure', 'methods_note', 'rights', 'release_record',
    'required_limitations', 'audits', 'not_published', 'rounding', 'provenance',
    # placement
    'topic', 'topic_anchor', 'protocol_anchor', 'protocol_pages', 'methods', 'page', 'anchor', 'step_anchor', 'data_use',
    'matrix', 'leaderboard',
    # design
    'frozen_probe', 'head', 'folds', 'intervals', 'determinism', 'backend',
    # protocols, models, cells
    'id', 'dataset', 'type', 'people', 'windows', 'chance_level', 'name', 'family', 'collection', 'size', 'role', 'label',
    'encoder_parameters', 'pooled_width', 'checkpoint', 'repository', 'revision', 'file', 'sha256', 'licence', 'code',
    'file_sha256', 'positions', 'input_normalisation', 'pooling', 'weights_licence', 'code_licence', 'paper', 'cite_also',
    'model', 'protocol', 'feature_width', 'balanced_accuracy', 'interval_95', 'macro_f1', 'interval_includes_chance',
    'percent', 'idle_false_trigger_trials', 'idle_trials', 'mi_detected_trials', 'mi_trials',
    'mean_window_balanced_accuracy', 'mean_window_auroc', 'statement', 'flag',
    # ladder and the Quark-G step
    'primary', 'per_protocol', 'multiplicity', 'reading', 'not_computed', 'a', 'b', 'b_note', 'weights', 'difference',
    'excludes_zero', 'expected_excluding_zero_by_chance', 'excluding_zero', 'note', 'holds', 'sentence', 'contrast',
    'reason', 'cohort_size', 'step', 'averaging', 'device_note', 'beta4ch_step', 'beta4ch_against_displayed',
    'methods_clause', 'gpu_path', 'quark_h_rerun', 'templates', 'slots', 'publication_decision', 'ids', 'records_sha256',
    # exposure, methods note, rights
    'checked_on', 'labram_at_scale', 'reve', 'source', 'paper_table', 'flag_text', 'flagged', 'quark_sources', 'reve_small',
    'reextraction', 'published_cell', 'result', 'adapter_check', 'reve_small_check', 'gpu_check', 'weights_repository',
    'code_repository', 'licence_sha256', 'access', 'citation', 'naming', 'version', 'conditions', 'approval', 'datasets',
    'weights_distributed', 'date', 'decision', 'text', 'numeric', 'quark_giant_numeric', 'export', 'passed', 'of',
    # rounding, provenance
    'rule', 'helper_sha256', 'ties', 'value', 'fmt', 'prints', 'unsnapped', 'path', 'manifest_sha256',
    'reve_small_receipt_sha256', 'released_files_unchanged'}
DATA_KEY_CONTAINERS = ('weights', 'templates', 'slots', 'records_sha256', 'checked_on')

NUMBER_WORDS = {1: 'one', 2: 'two', 3: 'three', 4: 'four', 5: 'five', 6: 'six', 7: 'seven', 8: 'eight', 9: 'nine'}


# ------------------------------------------------------------------------------------------------- helpers
def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def number(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)


def count(x):
    return isinstance(x, int) and not isinstance(x, bool)


def percent(v):
    """A proportion in percent: 100 × v snapped to 12 decimals, so a decimal half prints as its rounding."""
    return round(100 * v, 12)


def words(n):
    require(n in NUMBER_WORDS, f'no word for {n}')
    return NUMBER_WORDS[n]


def series(items):
    items = list(items)
    return items[0] if len(items) == 1 else ', '.join(items[:-1]) + ' and ' + items[-1]


class Figures:
    """Every printed leaf passes through site_rounding.store; the ties it reports are the payload's rounding.ties."""

    def __init__(self):
        self.ties = []
        self.leaves = []

    def fig(self, value, fmt, path):
        require(number(value), f'{path}: not a figure ({value!r})')
        stored, tie = site_rounding.store(value, fmt)
        self.leaves.append((path, fmt))
        if tie:
            self.ties.append({'path': path, **tie})
        if count(value):
            require(stored == value and tie is None, f'{path}: a count that is not printed exactly')
            return value
        return stored

    def same(self, value, fmt, path):
        """A leaf that must stay the record's double (a paired difference printed as recorded)."""
        stored = self.fig(value, fmt, path)
        require(stored == value, f'{path}: rounding would change the recorded value {value!r} to {stored!r}')
        return value


# ------------------------------------------------------------------------------------------------- records (D59)
def manifest_records(manifest):
    out = {}
    for study, (folder, names) in STUDIES.items():
        pins = manifest['records'][study]
        require(set(pins) == set(names), f'manifest {study}: the pinned records are {sorted(pins)}, not {sorted(names)}')
        for key, name in names.items():
            pin = pins[key]
            require(pin['path'] == folder + name, f'manifest {study}.{key}: path {pin["path"]!r}')
            require(pin['copy'] == f'research/publication_review_20261106/inputs/foundation-checkpoints/{study}/{name}',
                    f'manifest {study}.{key}: copy {pin["copy"]!r}')
            require(re.fullmatch(r'[0-9a-f]{64}', pin['sha256']), f'manifest {study}.{key}: no full sha256')
            out[(study, key)] = pin
    return out


def stage_copies(manifest):
    """Copy each pinned record to its read-only copy once; check the original, the copy and the pin agree."""
    for (study, key), pin in manifest_records(manifest).items():
        original, target = PROJECT / pin['path'], PROJECT / pin['copy']
        raw = original.read_bytes()
        require(sha(raw) == pin['sha256'], f'{study}.{key}: the record is {sha(raw)[:12]}, pinned {pin["sha256"][:12]}')
        if not target.exists():
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(raw)
            target.chmod(stat.S_IRUSR | stat.S_IRGRP | stat.S_IROTH)
        require(sha(target.read_bytes()) == pin['sha256'], f'{study}.{key}: the read-only copy does not match its pin')
        require(not (target.stat().st_mode & (stat.S_IWUSR | stat.S_IWGRP | stat.S_IWOTH)),
                f'{study}.{key}: the copy is writable')


def load_docs(manifest):
    """The records, read only from their read-only copies, each checked against its pin."""
    stage_copies(manifest)
    docs = {'e4': {}, 'e4g': {}, 'sha': {'e4': {}, 'e4g': {}}}
    for (study, key), pin in manifest_records(manifest).items():
        raw = (PROJECT / pin['copy']).read_bytes()
        require(sha(raw) == pin['sha256'], f'{study}.{key}: copy changed')
        docs['sha'][study][key] = pin['sha256']
        docs[study][key] = raw.decode('utf-8') if pin['copy'].endswith('.md') else json.loads(raw)
    owner = manifest['owner_decisions']
    require(owner['neutral_copy'] == NEUTRAL_OWNER_COPY, 'owner decisions: not the neutral copy')
    docs['owner'] = json.loads((PROJECT / owner['neutral_copy']).read_bytes())
    docs['receipt'] = None
    ref = manifest.get('reve_small_receipt')
    if ref is not None:
        require(ref['path'] == RECEIPT_PATH and ref['script']['path'] == RECEIPT_SCRIPT, 'receipt: unexpected path')
        raw = (PROJECT / ref['path']).read_bytes()
        require(sha(raw) == ref['sha256'], f'receipt: {sha(raw)[:12]}, pinned {ref["sha256"][:12]}')
        script = (PROJECT / ref['script']['path']).read_bytes()
        require(sha(script) == ref['script']['sha256'], 'receipt: the re-extraction script does not match its pin')
        docs['receipt'] = json.loads(raw)
        docs['receipt_sha256'] = ref['sha256']
        docs['receipt_script_sha256'] = ref['script']['sha256']
    docs['released'] = {}
    for rel in RELEASED_UNCHANGED:
        docs['released'][rel] = sha((PROJECT / rel).read_bytes())
    docs['released_titles'] = {p['id']: p['title'] for p in
                               json.loads((PROJECT / 'site/src/data/eegpt-core-update.json').read_bytes())['protocols']}
    return docs


# ------------------------------------------------------------------------------------------------- readers
def read_e4(agg):
    """E4's aggregate (schema e4-new-checkpoints/aggregate/v2): cells keyed (model, protocol), the bridges apart."""
    require(isinstance(agg.get('schema'), str) and agg['schema'].startswith(E4_SCHEMA_PREFIX),
            f'E4 aggregate schema {agg.get("schema")!r}')
    cells, bridges = {}, {}
    for c in agg['cells']:
        require(c['status'] == 'complete' and c['synthetic'] is False, f'E4 cell {c["model"]}/{c["protocol"]} not complete')
        require(c['device'] == 'cpu', f'E4 cell {c["model"]}/{c["protocol"]}: device {c["device"]!r}')
        (bridges if c['role'] == 'bridge' else cells)[(c['model'], c['protocol'])] = c
    require(len(cells) == 48 and len(bridges) == 2, f'E4: {len(cells)} cells and {len(bridges)} bridges')
    require({m for m, _ in cells} == {m[0] for m in E4_MODELS}, 'E4: models')
    require({p for _, p in cells} == set(PROTOCOLS), 'E4: protocols')
    primary = {s['id']: s for s in agg['primary_summaries']}
    require(set(primary) == {'C1-avg', 'C2-avg'}, f'E4 primary summaries {sorted(primary)}')
    contrasts = agg['contrasts']
    require([c['id'] for c in contrasts] == ['C1'] * 7 + ['C2'] * 7 + ['C3'] * 7, 'E4 contrasts: C1, C2, C3 × 7')
    for cid in ('C1', 'C2', 'C3'):
        require([c['protocol'] for c in contrasts if c['id'] == cid] == list(SCORED), f'E4 {cid}: protocol order')
    require(all(n['model'] == 'quark-giant' for n in agg['not_run']), 'E4 not_run: only Quark-G')
    require(all(n['contrast'] == 'C4' for n in agg['contrasts_not_computed']), 'E4 not computed: only C4')
    return {'cells': cells, 'bridges': bridges, 'primary': primary, 'contrasts': contrasts}


def read_e4g(agg):
    """The Quark-G follow-up's aggregate; any other schema is refused."""
    require(agg.get('schema') == E4G_SCHEMA, f'e4g aggregate schema {agg.get("schema")!r}, not {E4G_SCHEMA}')
    cells = {}
    for c in agg['cells']:
        for k in ('model', 'protocol', 'device'):
            require(k in c, f'e4g cell without {k}')
        if c['protocol'] != 'idle':
            for k in ('people', 'trials', 'balanced_accuracy', 'interval95'):
                require(k in c, f'e4g cell {c["model"]}/{c["protocol"]} without {k}')
        cells[(c['model'], c['protocol'], c['device'])] = c
    giant = {p: c for (m, p, d), c in cells.items() if m == 'quark-giant'}
    require(set(giant) == set(PROTOCOLS) and len(giant) == 8, f'e4g: {len(giant)} Quark-G cells')
    require(all(c['device'] == 'cuda' and c['status'] == 'complete' and c['synthetic'] is False for c in giant.values()),
            'e4g: a Quark-G cell is not a complete CUDA cell')
    c4 = [c for c in agg['contrasts'] if c['id'] == 'C4']
    require(len(c4) == 7 and len(agg['contrasts']) == 7, f'e4g: {len(c4)} C4 rows')
    require([c['protocol'] for c in c4] == list(SCORED), 'e4g C4: protocol order')
    for c in c4:
        for k in ('mean_difference', 'interval95', 'excludes_zero', 'cohort_size'):
            require(k in c, f'e4g C4 {c["protocol"]} without {k}')
        require(c['a'] == 'quark-giant' and c['b'] == 'quark-huge' and c['device'] == 'cuda', f'e4g C4 {c["protocol"]} arms')
    prim = [s for s in agg['primary_summaries'] if s['id'] == 'C4-avg']
    require(len(prim) == 1 and len(agg['primary_summaries']) == 1, 'e4g: no single C4-avg')
    step = prim[0]
    for k in ('weights', 'dataset_weighted_mean_difference', 'interval95', 'excludes_zero'):
        require(k in step, f'e4g C4-avg without {k}')
    require(agg['not_run'] == [], 'e4g: something was not run')
    require(agg['contrasts_not_computed'] == [], 'e4g: a contrast was not computed')
    huge = {p: c for (m, p, d), c in cells.items() if m == 'quark-huge'}
    return {'giant': giant, 'huge_rerun': huge, 'c4': c4, 'step': step, 'bridges': agg.get('bridges') or {}}


# ------------------------------------------------------------------------------------------------- gates
def audit_passes(audit, n, label):
    checks = audit['checks']
    require(audit['pass'] is True and len(checks) == n and all(c['result'] == 'PASS' for c in checks),
            f'{label} numeric audit: not {n} of {n}')
    require(audit['summary'].startswith(f'{n} of {n} checks pass'), f'{label} numeric audit summary {audit["summary"]!r}')


def record_key(name):
    """The manifest key of a record file name as the records list them."""
    if name.endswith('.md'):
        return 'handoff'
    if name.startswith('review/'):
        return name[len('review/'):].replace('.json', '').replace('-', '_').lower()
    return name.replace('.json', '').replace('-', '_').lower()


def interpretation_passes(record, label, pins):
    require(record['pass'] is True and record['holds'] == [], f'{label} interpretation: pass {record["pass"]!r}, '
                                                              f'holds {record["holds"]!r}')
    for name, digest in record['records_reviewed'].items():
        if name == 'note':
            continue
        require(pins.get(record_key(name)) == digest, f'{label} interpretation: {name} is not the pinned record')


def gates(docs):
    e4, e4g = docs['e4'], docs['e4g']
    audit_passes(e4['audit'], E4_CHECKS, 'E4')
    audit_passes(e4g['audit'], E4G_CHECKS, 'e4g')
    interpretation_passes(e4['interpretation_review'], 'E4', docs['sha']['e4'])
    interpretation_passes(e4g['interpretation_review'], 'e4g', docs['sha']['e4g'])
    for study in ('e4', 'e4g'):
        for name, digest in docs[study]['audit']['audited_records'].items():
            require(docs['sha'][study].get(record_key(name)) == digest, f'{study} audit: {name} is not the pinned record')
    # The follow-up read E4's records unchanged.
    for name, digest in e4g['interpretation_review']['e4_records_read_unchanged'].items():
        if name != 'note':
            require(docs['sha']['e4'].get(record_key(name)) == digest, f'e4g read E4 {name} at another hash')
    n1 = e4g['audit']['n1_attention_kernel_check']
    require(isinstance(n1.get('result'), str) and n1['result'].startswith('PASS'), 'e4g attention-kernel check: no PASS')
    per = n1['per_protocol']
    require(set(per) == set(PROTOCOLS) and all(per[p]['min_cosine'] >= N1_MIN_COSINE for p in PROTOCOLS),
            'e4g attention-kernel check: a protocol below the 0.999 cosine criterion; stop and report')
    require(e4g['audit']['gpu_use_by_the_audit_D55']['kills'] == [], 'e4g: a kill entry')


# ------------------------------------------------------------------------------------------------- composition
def exposure_record(model, collection, protocol, e):
    dataset = DATASETS[protocol]
    if model == REVE_SMALL:
        require(e['status'] == 'not_exposed_inferred' and e['flag'] is None, f'{model}/{protocol}: exposure')
        require(REVE_CORPUS_CHECKED in e['note'], f'{model}/{protocol}: the REVE corpus check date')
        return {'status': 'not_exposed_inferred', 'flag': None,
                'statement': f'inferred from the REVE corpus list (checked {REVE_CORPUS_CHECKED}), which includes none '
                             'of the core datasets; the REVE Small card does not restate its corpus'}
    coll = COLLECTION_NAME[collection]
    require('datasets.csv @ faa387d9' in e['note'] or 'not in any collection' in e['note'], f'{model}/{protocol}: source')
    if e['status'] == 'exposed':
        require(e['flag'] == FLAG, f'{model}/{protocol}: flag {e["flag"]!r}')
        require(dataset in e['note'] and coll in e['note'], f'{model}/{protocol}: exposure note')
        return {'status': 'exposed', 'flag': FLAG,
                'statement': f"the {coll} collection's pretraining list ({EXPOSURE_FILE} at faa387d9) includes {dataset}"}
    require(e['status'] == 'not_exposed' and e['flag'] is None, f'{model}/{protocol}: exposure {e["status"]!r}')
    return {'status': 'not_exposed', 'flag': None,
            'statement': f"outside the {coll} collection's pretraining list ({EXPOSURE_FILE} at faa387d9)"}


def cell_record(c, model, collection, backend_key, idle_people, figs, base, label=None):
    protocol = c['protocol']
    require(c['device'] == backend_key, f'{model}/{protocol}: device {c["device"]!r}')
    out = {'model': model, 'protocol': protocol, 'status': 'complete', 'backend': BACKEND[backend_key]}
    if protocol == 'idle':
        require(c.get('people', idle_people) == idle_people, f'{model}/idle: people {c.get("people")!r}')
        out['people'] = figs.fig(idle_people, FMT['count'], f'{base}.people')
        out['feature_width'] = figs.fig(c['feature_dim'], FMT['count'], f'{base}.feature_width')
        for k in ('idle_false_trigger_trials', 'idle_trials', 'mi_detected_trials', 'mi_trials'):
            require(count(c[k]) and 0 <= c[k] <= 60, f'{model}/idle: {k}')
            out[k] = figs.fig(c[k], FMT['count'], f'{base}.{k}')
        require(c['idle_trials'] == 60 and c['mi_trials'] == 60, f'{model}/idle: trials')
        mwba, auc = c['mean_window_balanced_accuracy'], c['mean_window_auroc']
        require(0 <= mwba <= 1 and 0 <= auc <= 1, f'{model}/idle: window metrics')
        out['mean_window_balanced_accuracy'] = mwba
        out['mean_window_auroc'] = figs.fig(auc, FMT['auroc'], f'{base}.mean_window_auroc')
        out['percent'] = {'mean_window_balanced_accuracy': figs.fig(
            percent(mwba), FMT['percent'], f'{base}.percent.mean_window_balanced_accuracy')}
    else:
        ba, (lo, hi), chance = c['balanced_accuracy'], c['interval95'], c['chance']
        require(0 <= lo <= ba <= hi <= 1, f'{model}/{protocol}: the interval does not hold its point')
        includes = lo <= chance <= hi
        require(c['interval_includes_chance'] is includes, f'{model}/{protocol}: chance flag')
        out['people'] = figs.fig(c['people'], FMT['count'], f'{base}.people')
        out['windows'] = figs.fig(c['trials'], FMT['count'], f'{base}.windows')
        out['feature_width'] = figs.fig(c['feature_dim'], FMT['count'], f'{base}.feature_width')
        out['balanced_accuracy'] = ba
        out['interval_95'] = [lo, hi]
        out['macro_f1'] = figs.fig(c['macro_f1'], FMT['macro_f1'], f'{base}.macro_f1')
        out['chance_level'] = chance
        out['interval_includes_chance'] = includes
        out['percent'] = {
            'balanced_accuracy': figs.fig(percent(ba), FMT['percent'], f'{base}.percent.balanced_accuracy'),
            'interval_95': [figs.fig(percent(lo), FMT['percent'], f'{base}.percent.interval_95.0'),
                            figs.fig(percent(hi), FMT['percent'], f'{base}.percent.interval_95.1')],
            'chance_level': figs.fig(percent(chance), FMT['percent'], f'{base}.percent.chance_level')}
    out['exposure'] = exposure_record(model, collection, protocol, c['exposure'])
    if label:
        out['label'] = label
    return out


def model_record(spec, proto_model, adapter_cells, figs, base):
    mid, name, family, collection, size, role = spec
    adapters = [c['adapter'] for c in adapter_cells]
    require(all(a == adapters[0] for a in adapters), f'{mid}: the cells disagree on the adapter')
    a = adapters[0]
    widths = {c['feature_dim'] for c in adapter_cells}
    require(widths == {proto_model['embed_dim']}, f'{mid}: pooled width')
    require(proto_model['family'] == family and proto_model['role'] == role, f'{mid}: family or role')
    out = {'id': mid, 'name': name, 'family': family, 'collection': collection, 'size': size, 'role': role}
    if mid == REVE_SMALL:
        require(proto_model['display'].startswith('REVE Small (early checkpoint, epoch 15 of 200)'), f'{mid}: label')
        out['label'] = LABEL
        params = a['parameters']
        ckpt = {'repository': 'brain-bzh/reve-small', 'revision': proto_model['revision'][:8], 'file': 'model.safetensors',
                'sha256': a['weights_sha256']}
        require(proto_model['sha256'] == a['weights_sha256'] and a['hf_revision'] == proto_model['revision'], f'{mid}: pins')
        norm = NORMALISATION['reve']
    else:
        require(proto_model['collection'] == collection and proto_model['size'] == size, f'{mid}: collection or size')
        require(proto_model['display'] == name, f'{mid}: display name')
        params = a['encoder_parameters_from_checkpoint']
        require(a['hf_repo'] == LAS_WEIGHTS[0] and a['hf_revision'].startswith(LAS_WEIGHTS[1]), f'{mid}: weights pin')
        require(a['code_commit'].startswith(LAS_CODE[1]), f'{mid}: code pin')
        require(a['hf_file'] == proto_model['file'] and a['checkpoint_sha256'] == proto_model['sha256'], f'{mid}: file')
        ckpt = {'repository': LAS_WEIGHTS[0], 'revision': LAS_WEIGHTS[1], 'file': a['hf_file'],
                'sha256': a['checkpoint_sha256']}
        norm = NORMALISATION[proto_model['norm']]
    require(norm[0] in a['input_view'], f'{mid}: input view {a["input_view"]!r}')
    pool = POOLING[family]
    require(pool[0] in a['pooling'], f'{mid}: pooling {a["pooling"]!r}')
    out['encoder_parameters'] = figs.fig(params, FMT['parameters'], f'{base}.encoder_parameters')
    out['pooled_width'] = figs.fig(proto_model['embed_dim'], FMT['count'], f'{base}.pooled_width')
    out['backend'] = BACKEND['cpu']
    out['checkpoint'] = ckpt
    if family == 'labram-at-scale':
        out['code'] = {'repository': LAS_CODE[0], 'revision': LAS_CODE[1], 'file_sha256': a['code_file_sha256']}
    else:
        out['positions'] = REVE_POSITIONS
    out['input_normalisation'] = norm[1]
    out['pooling'] = pool[1]
    if family == 'labram-at-scale':
        out.update({'weights_licence': 'MIT', 'code_licence': 'MIT', 'paper': LAS_PAPER, 'cite_also': [LAS_CITE_ALSO]})
    else:
        out.update({'weights_licence': REVE_LICENCE, 'code_licence': None, 'paper': REVE_PAPER, 'cite_also': []})
    return out


def licence_hashes(inputs):
    found = {}
    for d in inputs['downloads']:
        m = re.search(r'LICENSE sha256 ([0-9a-f]{64})', d.get('licence', ''))
        if m:
            found[d['id']] = m.group(1)
    require(found.get('labram-at-scale-code') == found.get('labram-at-scale-weights'), 'LaBraM at Scale: two licence files')
    require('reve-small' in found and 'labram-at-scale-weights' in found, 'licence hashes')
    return {'labram_at_scale': found['labram-at-scale-weights'], 'reve_small': found['reve-small']}


def receipt_matched(receipt, e4_aggregate_sha, manifest):
    if receipt is None:
        return False
    require(receipt.get('aggregate_sha256') == e4_aggregate_sha, 'receipt: another E4 aggregate')
    require(receipt.get('script_sha256') == manifest['reve_small_receipt']['script']['sha256'], 'receipt: another script')
    if receipt.get('result') != 'matched':
        return False
    tol = receipt['tolerance']
    require(receipt['windows'] >= 1 and receipt['max_abs_difference'] <= tol['abs'] and receipt['min_cosine'] >= tol['cosine'],
            'receipt: matched outside its tolerance')
    require(receipt['extraction']['device'] == 'CPU' and receipt['extraction']['gpu_visible'] is False, 'receipt: device')
    require(receipt['sealed_features_hash_check']['cells'] == 8 ==
            receipt['sealed_features_hash_check']['equal_to_aggregate_features_sha256'], 'receipt: sealed features')
    return True


def weights_check(weights, label):
    require(set(weights) == set(SCORED), f'{label}: weights over {sorted(weights)}')
    exact = {p: Fraction(1, 12) if p.startswith('beta-') else Fraction(1, 6) for p in SCORED}
    require(all(weights[p] == float(exact[p]) for p in SCORED), f'{label}: not the A1 weights (1/6, 1/12)')
    return dict(weights)


def weighted(rows, weights):
    return sum(Fraction(weights[r['protocol']]) * Fraction(r['mean_difference']) for r in rows)


def build(manifest, docs):
    """The payload, from the manifest and the records read from their copies."""
    require(manifest['release_id'] == RELEASE_ID and manifest['freeze_date'] == FREEZE_DATE, 'manifest: release or date')
    require(manifest['schema_version'] == SCHEMA, 'manifest: schema')
    gates(docs)
    e4p, e4gp = docs['e4']['protocol'], docs['e4g']['protocol']
    E = read_e4(docs['e4']['aggregate'])
    G = read_e4g(docs['e4g']['aggregate'])
    figs = Figures()

    # Owner decisions: the manifest quotes the neutral copy by key and text; the local file is informational.
    owner = manifest['owner_decisions']
    require(set(owner['quoted']) == set(QUOTED_DECISIONS), 'owner decisions: quoted keys')
    for key, text in owner['quoted'].items():
        require(docs['owner']['decisions'].get(key) == text, f'owner decision {key}: not the neutral text')
    require(owner['local_round_file'] == docs['owner']['source'], 'owner decisions: local file entry')
    require(owner['local_round_file']['kept_local'] is True and owner['local_round_file']['informational'] is True,
            'owner decisions: the local file is informational')
    require('n = 4' in docs['owner']['decisions']['D58'], 'D58: the idle cohort size')

    # Released files keep their bytes.
    require(set(manifest['released_files_unchanged']) == set(RELEASED_UNCHANGED), 'released files: list')
    for rel, digest in manifest['released_files_unchanged'].items():
        require(docs['released'][rel] == digest, f'released file {rel} changed')
        prefix = RELEASED_PIN_PREFIX.get(rel.rsplit('/', 1)[-1])
        require(prefix is None or digest.startswith(prefix), f'released file {rel}: not the released bytes')
    require(docs['released_titles'] == TITLES, 'protocol titles differ from the released ones')

    # REVE Small (E4 condition E2): in only with a pinned receipt that matched.
    reve_in = receipt_matched(docs['receipt'], docs['sha']['e4']['aggregate'], manifest)
    if reve_in:
        require('reve_small_excluded' not in manifest, 'manifest: REVE Small both pinned and excluded')
    else:
        require(isinstance(manifest.get('reve_small_excluded', {}).get('reason'), str),
                'manifest: REVE Small is left out without a recorded reason')
    models = [m for m in E4_MODELS if reve_in or m[0] != REVE_SMALL]
    lic = licence_hashes(docs['e4']['inputs'])

    # Protocols (D58: the idle cohort size is a protocol fact).
    per = e4p['data']['per_protocol']
    idle_people = per['idle']['people']
    require(idle_people == 4 and all(E['cells'][(m[0], 'idle')]['people'] == 4 for m in E4_MODELS), 'idle cohort size')
    protocols = []
    for i, p in enumerate(PROTOCOLS):
        d = per[p]
        require(d['dataset'].replace('TMNRED / ', '').startswith(DATASETS[p].split(' ')[0]) or DATASETS[p] in d['dataset'],
                f'{p}: dataset {d["dataset"]!r}')
        require(LICENCES[DATASETS[p]][0] in d['licence'], f'{p}: licence {d["licence"]!r}')
        base = f'protocols.{i}'
        row = {'id': p, 'title': TITLES[p], 'dataset': DATASETS[p], 'type': 'tradeoff' if p == 'idle' else 'accuracy',
               'people': figs.fig(d['people'], FMT['count'], f'{base}.people'),
               'windows': figs.fig(d['windows'], FMT['count'], f'{base}.windows')}
        if p != 'idle':
            row['chance_level'] = d['chance']
        protocols.append(row)

    # Models and cells.
    model_rows, cells = [], []
    for spec in models:
        mid = spec[0]
        mine = [E['cells'][(mid, p)] for p in PROTOCOLS]
        model_rows.append(model_record(spec, e4p['models'][mid], mine, figs, f'models.{len(model_rows)}'))
        for c in mine:
            cells.append(cell_record(c, mid, spec[3], 'cpu', idle_people, figs, f'cells.{len(cells)}',
                                     LABEL if mid == REVE_SMALL else None))

    # The flagged cells are exactly the protocol's exposure flags.
    flagged = [{'model': c['model'], 'protocol': c['protocol']} for c in cells if c['exposure']['flag']]
    expected_flags = [{'model': m, 'protocol': p} for m, rows in e4p['exposure_flags'].items() if isinstance(rows, dict)
                      for p, e in rows.items() if isinstance(e, dict) and e.get('flag') == FLAG]
    require(sorted(map(json.dumps, flagged)) == sorted(map(json.dumps, expected_flags)) and len(flagged) == 10,
            f'flagged cells: {len(flagged)}')

    # The ladder: C1-avg and C2-avg as E4's, their per-protocol detail, and the reading from those two only.
    weights = weights_check(E['primary']['C1-avg']['weights'], 'C1-avg')
    require(weights_check(E['primary']['C2-avg']['weights'], 'C2-avg') == weights, 'C2-avg weights')
    names = {m[0]: m[1].replace('LaBraM at Scale ', '') for m in E4_MODELS}
    primary = []
    for sid, cid in (('C1-avg', 'C1'), ('C2-avg', 'C2')):
        s = E['primary'][sid]
        rows = [c for c in E['contrasts'] if c['id'] == cid]
        require(abs(float(weighted(rows, weights)) - s['dataset_weighted_mean_difference']) <= 1e-15, f'{sid}: weights')
        lo, hi = s['interval95']
        require(lo <= s['dataset_weighted_mean_difference'] <= hi and s['excludes_zero'] is (lo > 0 or hi < 0), sid)
        a, b = rows[0]['a'], rows[0]['b']
        base = f'ladder.primary.{len(primary)}'
        primary.append({'id': sid, 'a': a, 'b': b, 'label': f'{names[a]} minus {names[b]}, dataset-weighted',
                        'weights': weights,
                        'difference': figs.same(s['dataset_weighted_mean_difference'], FMT['difference'], f'{base}.difference'),
                        'interval_95': [figs.same(lo, FMT['bound'], f'{base}.interval_95.0'),
                                        figs.same(hi, FMT['bound'], f'{base}.interval_95.1')],
                        'excludes_zero': s['excludes_zero']})
    per_protocol = []
    for c in E['contrasts']:
        lo, hi = c['interval95']
        require(c['excludes_zero'] is (lo > 0 or hi < 0), f'{c["id"]}/{c["protocol"]}: excludes_zero')
        diff = E['cells'][(c['a'], c['protocol'])]['balanced_accuracy'] - E['cells'][(c['b'], c['protocol'])]['balanced_accuracy']
        require(abs(diff - c['mean_difference']) <= 1e-12, f'{c["id"]}/{c["protocol"]}: not the cells\' difference')
        require(c['dataset'] == DATASETS[c['protocol']], f'{c["id"]}/{c["protocol"]}: dataset')
        base = f'ladder.per_protocol.{len(per_protocol)}'
        per_protocol.append({'id': c['id'], 'role': 'secondary', 'a': c['a'], 'b': c['b'], 'protocol': c['protocol'],
                             'dataset': c['dataset'],
                             'people': figs.fig(c['cohort_size'], FMT['count'], f'{base}.people'),
                             'difference': figs.same(c['mean_difference'], FMT['difference'], f'{base}.difference'),
                             'interval_95': [figs.same(lo, FMT['bound'], f'{base}.interval_95.0'),
                                             figs.same(hi, FMT['bound'], f'{base}.interval_95.1')],
                             'excludes_zero': c['excludes_zero']})
    ladder_rows = [r for r in per_protocol if r['id'] in ('C1', 'C2')]
    holds = not any(p['interval_95'][0] > 0 for p in primary)
    ladder = {
        'primary': primary,
        'per_protocol': per_protocol,
        'multiplicity': {'intervals': figs.fig(len(ladder_rows), FMT['multiplicity'], 'ladder.multiplicity.intervals'),
                         'expected_excluding_zero_by_chance': figs.fig(float(Fraction(len(ladder_rows), 20)),
                                                                       FMT['multiplicity'],
                                                                       'ladder.multiplicity.expected_excluding_zero_by_chance'),
                         'note': ('The near-zero average of Quark-H minus Quark-L is made of differences in both '
                                  'directions; the two BETA montages are the same people.')},
        'reading': {'holds': holds, 'sentence': TEMPLATES['T-READ']},
        'not_computed': [
            {'contrast': 'exposure', 'reason': 'Atom-L and Molecule-L differ from Quark in corpus size, composition and '
                                               'input normalisation, so their rows stand on their own.'},
            *([{'contrast': 'REVE Small against REVE Base or Large',
                'reason': 'depth and training stage differ at once, so the REVE Small rows stand on their own.'}]
              if reve_in else []),
            {'contrast': 'an average of Quark-H minus Quark-B',
             'reason': 'the two prespecified averages are the Quark-L and Quark-H steps; the Quark-H minus Quark-B rows '
                       'are per-protocol detail.'},
            {'contrast': 'Quark-G against Quark-B or Quark-L, and sums of steps',
             'reason': 'each step is its own prespecified contrast between neighbouring sizes.'}]}
    require(holds and TEMPLATES['T-READ'] == ladder['reading']['sentence'], 'ladder reading')

    # The Quark-G step (plan §11.1).
    quark_giant = build_quark_giant(docs, E, G, e4p, e4gp, weights, idle_people, figs)

    # Exposure, methods note, rights.
    quark_note = E['cells'][('quark-base', 'mi-rest')]['exposure']['note']
    sources = re.search(r'\(9 sources: ([^)]+)\)', quark_note)
    require(sources, 'Quark sources')
    las_checked = docs['e4']['inputs']['recorded']
    require(las_checked == '2026-11-05', f'LaBraM at Scale manifest checked {las_checked!r}')
    exposure = {
        'checked_on': {'labram_at_scale': las_checked, **({'reve': REVE_CORPUS_CHECKED} if reve_in else {})},
        'source': {'file': EXPOSURE_FILE, 'repository': LAS_CODE[0], 'revision': LAS_CODE[1], 'paper_table': 'Table 5'},
        'flag_text': FLAG,
        'flagged': flagged,
        'quark_sources': [s.strip() for s in sources.group(1).split(',')]}
    require(len(exposure['quark_sources']) == 9, 'Quark sources: nine')
    if reve_in:
        exposure['reve_small'] = {'status': 'not_exposed_inferred',
                                  'statement': f'its card does not restate its corpus; the REVE corpus list (checked '
                                               f'{REVE_CORPUS_CHECKED}) includes none of the core datasets'}
    bridges = E['bridges']
    require(set(bridges) == {('reve-base', 'arithmetic-rest'), ('labram-base-published', 'arithmetic-rest')}, 'bridges')
    run_receipt = docs['e4']['run_receipt']
    methods_note = {
        'reextraction': [{'published_cell': 'REVE Base, arithmetic and rest', 'result': 'matched'},
                         {'published_cell': 'LaBraM, arithmetic and rest', 'result': 'matched'}],
        'adapter_check': ('The audit re-extracted sample windows of two LaBraM at Scale encoders, Quark-B and '
                          'Molecule-L, with its own code and matched them.'),
        **({'reve_small_check': 'An export-stage check re-extracted sample windows of REVE Small on CPU and matched '
                                'them.'} if reve_in else {}),
        'gpu_check': TEMPLATES['T-METH']}
    checks = {c['id']: c for c in docs['e4']['audit']['checks']}
    require(checks['bridges.B1_B2']['result'] == 'PASS', 'E4 bridges B1 and B2')
    reext = checks['refit.features_reextracted_from_inputs']
    require(reext['result'] == 'PASS' and 'quark-base' in reext['detail'] and 'molecule-large' in reext['detail'],
            'E4 adapter re-extraction: Quark-B and Molecule-L')
    require(run_receipt is not None, 'E4 run receipt')
    rights = {
        'labram_at_scale': {
            'code': 'MIT', 'weights': 'MIT', 'licence_sha256': lic['labram_at_scale'], 'access': 'ungated',
            'code_repository': f'{LAS_CODE[0]} @ {LAS_CODE[1]}', 'weights_repository': f'{LAS_WEIGHTS[0]} @ {LAS_WEIGHTS[1]}',
            'paper': LAS_PAPER, 'citation': LAS_CITATION, 'cite_also': LAS_CITE_ALSO,
            'naming': 'collection, size and revision'},
        **({'reve_small': {
            'licence': REVE_LICENCE, 'licence_sha256': lic['reve_small'], 'version': 'reve-small @ 3565bdcb',
            'paper': REVE_PAPER,
            'conditions': ['aggregate scientific results only',
                           'no re-identification, inversion, membership inference or profiling',
                           'cite the REVE paper and name the model version', 'no adapted weights'],
            'approval': 'owner decision D37'}} if reve_in else {}),
        'datasets': [{'protocol': p, 'dataset': DATASETS[p], 'licence': LICENCES[DATASETS[p]][1]} for p in PROTOCOLS],
        'weights_distributed': False}
    require(lic['labram_at_scale'].startswith('d5a942b3') and lic['reve_small'].startswith('cda77c38'), 'licence files')

    e4_names = series([m[1].replace('LaBraM at Scale ', '') for m in models if m[2] == 'labram-at-scale'][:3]
                      + ['Quark-G'])
    n_las = sum(1 for m in models if m[2] == 'labram-at-scale') + 1
    payload = {
        'schema_version': SCHEMA,
        'release_id': RELEASE_ID,
        'generated_at': FREEZE_DATE,
        'status': 'reviewed aggregate',
        'title': ('LaBraM at Scale and REVE Small as frozen probes on the core protocols' if reve_in
                  else 'LaBraM at Scale as frozen probes on the core protocols'),
        'placement': {
            'topic': '/topics/does-pretraining-help/', 'topic_anchor': 'more-checkpoints',
            'step_anchor': 'fc-quark-g-step', 'protocol_anchor': 'more-checkpoints',
            'protocol_pages': [f'/protocols/{p}/' for p in PROTOCOLS],
            'methods': [{'page': '/methods/labram/', 'anchor': 'labram-at-scale'},
                        *([{'page': '/methods/reve/', 'anchor': 'reve-small'}] if reve_in else [])],
            'data_use': {'page': '/data-use/', 'anchor': 'sources-foundation-checkpoints'},
            'matrix': False, 'leaderboard': False},
        'metric_units': ('balanced accuracy and macro F1 are equal-person means of per-person values, proportions in '
                         '[0, 1]; each percent block gives the same figures × 100, rounded to 12 decimals; paired '
                         'differences and their intervals are proportions, printed in percentage points; idle trial '
                         'counts are whole trials out of 60; the mean window AUROC is a proportion'),
        'design': {
            'frozen_probe': ('The published 250 Hz microvolt windows, resampled from 250 to 200 Hz (resample_poly 4, 5); '
                             '1 s and 2 s windows are one or two patches; sleep is the mean of the pooled features of 15 '
                             'two-second segments; recorded channels only, with no padding or interpolation.'),
            'head': ('Ridge, α = 100 (Cholesky), on train-fold-standardised features, class-balanced except on BETA; '
                     'idle: a per-person logistic head with a calibration-only threshold and a trigger after two '
                     'consecutive decisions.'),
            'folds': 'Participant-held-out: 5 folds, 7 on BETA.',
            'intervals': ('Cells: a descriptive participant bootstrap of the equal-person mean, 10,000 draws. Paired '
                          'differences: a paired participant bootstrap, 10,000 draws, one draw matrix per dataset, with '
                          "BETA's two montages resampled jointly."),
            'determinism': 'Extraction and heads are deterministic: each cell has one value.',
            'backend': (f'The cells of {series([m[1].replace("LaBraM at Scale ", "") for m in models])} ran on '
                        f'{BACKEND["cpu"]} with 4 threads; Quark-G and the Quark-H baseline of its step ran on '
                        f'{BACKEND["cuda"]}.')},
        'protocols': protocols,
        'models': model_rows,
        'cells': cells,
        'ladder': ladder,
        'quark_giant': quark_giant,
        'exposure': exposure,
        'methods_note': methods_note,
        'rights': rights,
        'release_record': {
            'date': FREEZE_DATE,
            'decision': (f'Publish the frozen-probe cells of {words(n_las)} LaBraM at Scale encoders ({e4_names}, and '
                         f'the Large encoders of Atom and Molecule){" and of REVE Small" if reve_in else ""}, the Quark '
                         'ladder\'s paired differences and the Quark-G step beside the core matrix, as aggregates only '
                         '(owner decisions D37, D45, D46, D47, D54, D58 and D60).'),
            'rights': ('LaBraM at Scale code and weights are MIT and ungated'
                       + ('; REVE Small is under the REVE Responsible Use License v1.0, aggregate scientific results only'
                          if reve_in else '') + '; no weights are distributed.')},
        'required_limitations': required_limitations(reve_in),
        'audits': {'numeric': {'passed': E4_CHECKS, 'of': E4_CHECKS},
                   'quark_giant_numeric': {'passed': E4G_CHECKS, 'of': E4G_CHECKS},
                   'export': {'file': EXPORT_AUDIT.name}},
        'not_published': not_published(reve_in),
        'rounding': None,
        'provenance': {
            'manifest_sha256': manifest_sha256(manifest),
            'records_sha256': {k: docs['sha']['e4'][k] for k in PROVENANCE_KEYS},
            **({'reve_small_receipt_sha256': docs['receipt_sha256']} if reve_in else {}),
            'released_files_unchanged': sorted({r.rsplit('/', 1)[-1] for r in RELEASED_UNCHANGED})},
    }
    payload['rounding'] = site_rounding.rounding_block(figs.ties)
    refuse(payload, docs, G, E)
    return payload


def build_quark_giant(docs, E, G, e4p, e4gp, weights, idle_people, figs):
    handoff = docs['e4g']['handoff']
    sha_full = re.findall(r'quark/quark-giant\.safetensors`, sha256 `([0-9a-f]{64})`', handoff)
    require(len(set(sha_full)) == 1, 'e4g handoff: the Quark-G checkpoint sha256')
    giant_pin = e4p['models']['quark-giant']
    adapters = [c['adapter'] for c in G['giant'].values()]
    require(all(a == adapters[0] for a in adapters), 'Quark-G: the cells disagree on the adapter')
    a = adapters[0]
    require(sha_full[0] == giant_pin['sha256'] == a['checkpoint_sha256'], 'Quark-G checkpoint sha256')
    require(a['hf_file'] == giant_pin['file'] == 'quark/quark-giant.safetensors', 'Quark-G file')
    require(a['hf_revision'].startswith(LAS_WEIGHTS[1]) and a['hf_repo'] == LAS_WEIGHTS[0], 'Quark-G revision')
    params = e4gp['methods']['encoder_parameters']['quark-giant']
    require(params == a['encoder_parameters_from_checkpoint'], 'Quark-G parameters')
    require({c['feature_dim'] for c in G['giant'].values()} == {giant_pin['embed_dim']} == {1600}, 'Quark-G width')
    require(NORMALISATION[giant_pin['norm']][0] in a['input_view'], 'Quark-G input view')
    lic = licence_hashes(docs['e4']['inputs'])['labram_at_scale']
    require('MIT' in docs['e4g']['handoff'] and lic[:8] in docs['e4g']['handoff'], 'Quark-G licence')
    model = {'id': GIANT[0], 'name': GIANT[1], 'collection': GIANT[2], 'size': GIANT[3], 'role': GIANT[4],
             'encoder_parameters': figs.fig(params, FMT['parameters'], 'quark_giant.model.encoder_parameters'),
             'pooled_width': figs.fig(giant_pin['embed_dim'], FMT['count'], 'quark_giant.model.pooled_width'),
             'backend': BACKEND['cuda'],
             'checkpoint': {'repository': LAS_WEIGHTS[0], 'revision': LAS_WEIGHTS[1], 'file': a['hf_file'],
                            'sha256': a['checkpoint_sha256'], 'licence': 'MIT'},
             'exposure': 'not_exposed'}
    cells = []
    for p in PROTOCOLS:
        c = G['giant'][p]
        require(c['exposure']['status'] == 'not_exposed' and c['exposure']['flag'] is None, f'Quark-G/{p}: exposure')
        require(e4p['exposure_flags']['quark-giant'][p]['status'] == 'not_exposed', f'Quark-G/{p}: E4 exposure table')
        cells.append(cell_record(c, GIANT[0], 'quark', 'cuda', idle_people, figs, f'quark_giant.cells.{len(cells)}'))

    # The seven rows, exactly as recorded (X1): never recomputed from the displayed cells.
    per_protocol = []
    for c in G['c4']:
        lo, hi = c['interval95']
        require(c['excludes_zero'] is (lo > 0 or hi < 0), f'C4/{c["protocol"]}: excludes_zero')
        require(c['dataset'] == DATASETS[c['protocol']], f'C4/{c["protocol"]}: dataset')
        rerun = G['huge_rerun'][c['protocol']]['balanced_accuracy']
        require(abs(G['giant'][c['protocol']]['balanced_accuracy'] - rerun - c['mean_difference']) <= 1e-12,
                f'C4/{c["protocol"]}: not Quark-G minus the re-run Quark-H')
        base = f'quark_giant.per_protocol.{len(per_protocol)}'
        per_protocol.append({'id': 'C4', 'a': 'quark-giant', 'b': 'quark-huge', 'b_note': 're-run on the same GPU',
                             'protocol': c['protocol'], 'dataset': c['dataset'],
                             'difference': figs.same(c['mean_difference'], FMT['difference'], f'{base}.difference'),
                             'interval_95': [figs.same(lo, FMT['bound'], f'{base}.interval_95.0'),
                                             figs.same(hi, FMT['bound'], f'{base}.interval_95.1')],
                             'excludes_zero': c['excludes_zero'],
                             'cohort_size': figs.fig(c['cohort_size'], FMT['count'], f'{base}.cohort_size')})
    s = G['step']
    require(weights_check(s['weights'], 'C4-avg') == weights, 'C4-avg: not E4\'s A1 weights')
    require(abs(float(weighted(G['c4'], weights)) - s['dataset_weighted_mean_difference']) <= 1e-15, 'C4-avg: weights')
    require('dataset-weighted' in s['averaging'] and len(s['datasets']) == 6, 'C4-avg: dataset-weighted over six datasets')
    lo, hi = s['interval95']
    require(lo <= s['dataset_weighted_mean_difference'] <= hi and s['excludes_zero'] is (lo > 0 or hi < 0), 'C4-avg')
    step = {'id': 'C4-avg', 'averaging': 'dataset-weighted', 'weights': weights,
            'difference': figs.same(s['dataset_weighted_mean_difference'], FMT['difference'], 'quark_giant.step.difference'),
            'interval_95': [figs.same(lo, FMT['bound'], 'quark_giant.step.interval_95.0'),
                            figs.same(hi, FMT['bound'], 'quark_giant.step.interval_95.1')],
            'excludes_zero': s['excludes_zero']}
    excluding = sum(1 for r in per_protocol if r['excludes_zero'])
    multiplicity = {
        'intervals': figs.fig(len(per_protocol), FMT['multiplicity'], 'quark_giant.multiplicity.intervals'),
        'expected_excluding_zero_by_chance': figs.fig(float(Fraction(len(per_protocol), 20)), FMT['multiplicity'],
                                                      'quark_giant.multiplicity.expected_excluding_zero_by_chance'),
        'excluding_zero': figs.fig(excluding, FMT['multiplicity'], 'quark_giant.multiplicity.excluding_zero')}
    require(multiplicity == {'intervals': 7, 'expected_excluding_zero_by_chance': 0.35, 'excluding_zero': 3},
            f'Quark-G multiplicity {multiplicity}')
    b4 = next(r for r in G['c4'] if r['protocol'] == 'beta-4ch')
    displayed = G['giant']['beta-4ch']['balanced_accuracy'] - E['cells'][('quark-huge', 'beta-4ch')]['balanced_accuracy']
    device_note = {
        'beta4ch_step': figs.same(b4['mean_difference'], FMT['device_note'], 'quark_giant.device_note.beta4ch_step'),
        'beta4ch_against_displayed': figs.fig(displayed, FMT['device_note'],
                                              'quark_giant.device_note.beta4ch_against_displayed')}
    # The re-run reproduces the CPU cells everywhere but beta-4ch (the D1 bridge); the methods clause says so in words.
    d1 = G['bridges']['D1']
    require(all(d1[p]['pass'] for p in PROTOCOLS), 'D1: a protocol did not pass')
    require([p for p in SCORED if d1[p]['abs_difference'] != 0] == ['beta-4ch'], 'D1: the re-run differs elsewhere')
    require(d1['idle']['abs_difference_mean_window_balanced_accuracy'] == 0 and d1['idle']['cpu_trials'] == d1['idle']['cuda_trials'],
            'D1: idle differs')
    require('Two window predictions differ there' in handoff, 'e4g handoff: the two beta-4ch window predictions')
    b2 = G['bridges']['B2']
    require(b2['pass'] is True and b2['protocol'] == 'arithmetic-rest' and b2['model'] == 'labram-base-published', 'B2')
    for p in SCORED:
        if p != 'beta-4ch':
            require(G['huge_rerun'][p]['balanced_accuracy'] == E['cells'][('quark-huge', p)]['balanced_accuracy'], f'D1 {p}')
    methods_clause = {
        'gpu_path': TEMPLATES['T-METH'],
        'quark_h_rerun': ('The GPU re-run of Quark-H, the baseline of the Quark-G step, reproduces the Quark-H cells shown '
                          'except two window predictions on beta-4ch.')}
    require(set(docs['owner']['decisions']) >= {'D54', 'D60'}, 'owner decisions D54 and D60')
    return {
        'model': model, 'cells': cells, 'per_protocol': per_protocol, 'step': step, 'multiplicity': multiplicity,
        'device_note': device_note, 'methods_clause': methods_clause, 'templates': dict(TEMPLATES), 'slots': dict(SLOTS),
        'publication_decision': {'ids': ['D54', 'D60']},
        'records_sha256': dict(docs['sha']['e4g'])}


def required_limitations(reve_in):
    items = [
        ('probe-width', TEMPLATES['T-W']),
        ('released-encoders', TEMPLATES['T-REL']),
        ('averages', TEMPLATES['T-AVG']),
        ('per-protocol', 'If no true difference existed, about one in twenty of the per-protocol intervals would exclude '
                         'zero by chance; the near-zero average of Quark-H minus Quark-L is made of differences in both '
                         'directions, and the two BETA montages are the same people.'),
        ('exposure', ("The Large encoders of LaBraM at Scale's Atom and Molecule collections are read the same way. Their "
                      'pretraining lists include five of the core datasets, so their cells on motor imagery and rest, '
                      f'idle, arithmetic and rest, P300 target and semantic target carry the flag "{FLAG}". Atom and '
                      'Molecule differ from Quark in corpus size, composition and input normalisation, so these rows '
                      'stand on their own.')),
        ('idle-pooling', "LaBraM at Scale's pooled features are global on idle; the published LaBraM idle row kept the "
                         'channel axis.'),
        ('idle-trials', 'Idle is a within-person protocol: each row gives the cohort size, trial counts and window '
                        'metrics, with no contrast.')]
    if reve_in:
        items[5:5] = [
            ('reve-small-label', f"REVE Small's encoder was released at epoch 15 of a 200-epoch schedule; every REVE "
                                 f'Small value carries the label "{LABEL}".'),
            ('reve-small-exposure', f"REVE Small's card does not restate its corpus; its exposure is read from the REVE "
                                    f'corpus list (checked {REVE_CORPUS_CHECKED}), which includes none of the core '
                                    'datasets.'),
            ('reve-small-input', "REVE Small reads its input as the REVE Base and Large rows do: each segment's "
                                 'per-channel mean is removed before dividing by 100; no sensitivity run was made for '
                                 'Small.')]
    return [{'id': i, 'text': t} for i, t in items]


def not_published(reve_in):
    contrasts = ('Contrasts that were not computed: Atom-L or Molecule-L against Quark, '
                 + ('REVE Small against REVE Base or Large, ' if reve_in else '')
                 + 'and an average of Quark-H minus Quark-B.')
    return [
        'Per-person, per-fold and per-window values of any kind; features, fitted heads, idle thresholds and participant '
        'identifiers.',
        'Counts of people meeting a criterion on the idle protocol, whose cohort of four prints as a protocol fact beside '
        'the trial counts.',
        contrasts,
        'Quark-G against Quark-B or Quark-L, any sum of ladder steps, and a GPU restatement of the Quark-L and Quark-H '
        'steps, with anything derived from them.',
        'The GPU re-run of Quark-H as cells: it is the baseline of the Quark-G step, and the Quark-H cells shown are the '
        'CPU cells.',
        'The re-extraction and attention-kernel checks as results; they are a methods note.',
        'Context values of the numeric checks: an unweighted mean over protocols, intervals from an unrelated bootstrap '
        'seed, a numeric order of the BETA participants and training-fold sizes.',
        'Weights of any kind: none were adapted, and downloaded weights are never redistributed.',
        'Timings, memory, device readings, free-space values, the compute estimate and the download time from the runs.',
        'The research records themselves, pinned by hash in the release manifest because several carry private storage '
        'paths.']


def manifest_sha256(manifest):
    """The SHA-256 of the manifest file when this is the manifest on disk; of its serialised form otherwise (a fixture)."""
    raw = MANIFEST.read_bytes() if MANIFEST.exists() else b''
    if raw and json.loads(raw) == manifest:
        return sha(raw)
    return sha((json.dumps(manifest, indent=1, ensure_ascii=False) + '\n').encode())


# ------------------------------------------------------------------------------------------------- refusals
def walk(value, path=''):
    if isinstance(value, dict):
        for k, v in value.items():
            yield from walk(v, f'{path}.{k}' if path else str(k))
    elif isinstance(value, list):
        for i, v in enumerate(value):
            yield from walk(v, f'{path}.{i}')
    else:
        yield path, value


def keys_check(value, path='', free=False):
    if isinstance(value, dict):
        for k, v in value.items():
            if not free:
                require(k in ALLOWED_KEYS, f'{path}: key {k!r} is outside the allowlist')
                require(k not in REFUSED_KEYS and not any(f in k for f in REFUSED_KEY_FRAGMENTS), f'{path}: refused key {k!r}')
            keys_check(v, f'{path}.{k}' if path else k, free=(k in DATA_KEY_CONTAINERS))
    elif isinstance(value, list):
        for i, v in enumerate(value):
            keys_check(v, f'{path}.{i}')


def withheld_values(docs, E, G):
    """Figures the records hold that the file never prints: re-run Quark-H values that differ from the cells shown,
    bridge, re-run and attention-kernel values, chained and unweighted values, run facts."""
    out = set()
    e4g = docs['e4g']['aggregate']
    for c in G['huge_rerun'].values():
        for k in ('balanced_accuracy', 'macro_f1', 'mean_window_balanced_accuracy', 'mean_window_auroc'):
            if k in c:
                out.add(c[k])
        out |= set(c.get('interval95') or [])
    for x in walk(e4g['bridges']):
        if number(x[1]) and not count(x[1]):
            out.add(x[1])
    for x in walk(e4g['run_facts']):
        if number(x[1]) and not count(x[1]):
            out.add(x[1])
    for x in walk(docs['e4']['aggregate']['run_facts']):
        if number(x[1]) and not count(x[1]):
            out.add(x[1])
    for x in walk(docs['e4g']['audit']['n1_attention_kernel_check']):
        if number(x[1]) and not count(x[1]):
            out.add(x[1])
    c1, c2 = (E['primary'][k]['dataset_weighted_mean_difference'] for k in ('C1-avg', 'C2-avg'))
    c4 = G['step']['dataset_weighted_mean_difference']
    out |= {c1 + c2, c1 + c2 + c4, c2 + c4, c1 + c4}
    out.add(sum(r['mean_difference'] for r in G['c4']) / len(G['c4']))
    for p in SCORED:
        g = G['giant'][p]['balanced_accuracy']
        for m in ('quark-base', 'quark-large'):
            out.add(g - E['cells'][(m, p)]['balanced_accuracy'])
    for p in SCORED:
        c1r = next(c for c in E['contrasts'] if c['id'] == 'C1' and c['protocol'] == p)['mean_difference']
        c2r = next(c for c in E['contrasts'] if c['id'] == 'C2' and c['protocol'] == p)['mean_difference']
        c4r = next(c for c in G['c4'] if c['protocol'] == p)['mean_difference']
        out |= {c1r + c2r + c4r, c2r + c4r}
    return out


def published_by_record(E, G, reve_in):
    """Values the file prints legitimately: the cells shown, the recorded differences."""
    keep = set()
    for (m, p), c in E['cells'].items():
        if m == REVE_SMALL and not reve_in:
            continue
        for k in ('balanced_accuracy', 'macro_f1', 'mean_window_balanced_accuracy', 'mean_window_auroc', 'chance'):
            if k in c:
                keep.add(c[k])
        keep |= set(c.get('interval95') or [])
    for c in G['giant'].values():
        for k in ('balanced_accuracy', 'macro_f1', 'mean_window_balanced_accuracy', 'mean_window_auroc', 'chance'):
            if k in c:
                keep.add(c[k])
        keep |= set(c.get('interval95') or [])
    return keep


def refuse(payload, docs, G, E):
    keys_check(payload)
    validate_public(payload)
    reve_in = any(m['id'] == REVE_SMALL for m in payload['models'])
    for path, v in walk(payload):
        if isinstance(v, str):
            require(not HOSTS.search(v), f'{path}: a host, machine, user or path token')
            if path not in TITLE_EXEMPT:
                require(not REFUSED_WORDS.search(v), f'{path}: refused word in {v!r}')
            # The licence's own name carries its version; it is the one version label that stands.
            require(not VERSION_LABEL.search(v.replace(REVE_LICENCE, 'REVE licence')), f'{path}: a version label in {v!r}')
            require(not blocks_cca.REFUSED_TEXT.search(v), f'{path}: refused text')
            require('55%' not in v.replace(' ', ''), f'{path}: 55%')
            require(not re.search(r'\bv9\b|(?<![\w-])updated(?![\w-])', v, re.IGNORECASE), f'{path}: version or update word')
            if not reve_in:
                require(not REVE_SMALL_TEXT.search(v), f'{path}: a REVE Small item while it is left out')
        elif isinstance(v, float):
            require(math.isfinite(v), f'{path}: not finite')
    text = json.dumps(payload, ensure_ascii=False)
    require('eeg-fm-masking' not in text.lower(), 'eeg-fm-masking')
    require(reve_in or not REVE_SMALL_TEXT.search(text), 'a REVE Small key or value while it is left out')
    # X9: no re-run Quark-H cell; the re-run beta-4ch value appears nowhere.
    rerun_b4 = G['huge_rerun']['beta-4ch']['balanced_accuracy']
    require(rerun_b4 != E['cells'][('quark-huge', 'beta-4ch')]['balanced_accuracy'], 'D1 beta-4ch')
    require(repr(rerun_b4) not in text, 'X9: the re-run beta-4ch Quark-H value is in the file')
    for c in payload['cells'] + payload['quark_giant']['cells']:
        require(not (c['model'] == 'quark-huge' and c['backend'] == BACKEND['cuda']), 'X9: a re-run Quark-H cell')
    # Withheld values, by value.
    floats = {v for _, v in walk(payload) if isinstance(v, float)}
    withheld = withheld_values(docs, E, G) - published_by_record(E, G, reve_in) - {0.0, 1.0, 0.5, 0.2, 0.025}
    leaked = sorted(v for v in withheld if v in floats)
    require(not leaked, f'a withheld value reached the export: {leaked[:3]}')
    # Idle: the cohort size only (D58).
    for c in payload['cells'] + payload['quark_giant']['cells']:
        if c['protocol'] == 'idle':
            require(c['people'] == 4, 'idle: the cohort size')
    # Labels and flags.
    for m in payload['models']:
        require((m.get('label') == LABEL) is (m['id'] == REVE_SMALL), f'{m["id"]}: label')
    for c in payload['cells']:
        require((c.get('label') == LABEL) is (c['model'] == REVE_SMALL), f'{c["model"]}/{c["protocol"]}: label')
    require(sum(1 for c in payload['cells'] if c['exposure']['flag'] == FLAG) == 10, 'flags: ten cells')
    # Templates: every template with a step figure or a list of its rows carries the width clause; C4 never enters
    # the reading; the reading names Quark-B, Quark-L and Quark-H.
    for tid, t in TEMPLATES.items():
        slots = re.findall(r'\{(\w+)\}', t)
        require(all(s in SLOTS for s in slots), f'{tid}: an unknown slot')
        if any(SLOTS[s].startswith(C4_PREFIXES) for s in slots):
            require(WIDTH_CLAUSE in t, f'{tid}: a step figure without the width clause')
    for tid in ('T-C4AVG', 'T-W', 'T-C4CAP', 'T-C4PP', 'T-DEV', 'T-R4', 'T-DEV-SHORT'):
        require(WIDTH_CLAUSE in TEMPLATES[tid], f'{tid}: no width clause')
    for tid in ('T-C4AVG', 'T-R4'):
        require('dataset-weighted' in TEMPLATES[tid], f'{tid}: C4-avg is not called dataset-weighted')
    require(not re.findall(r'\{(\w+)\}', TEMPLATES['T-READ']) and not re.search(r'\d', TEMPLATES['T-READ']), 'T-READ')
    require('Quark-G' not in TEMPLATES['T-READ'], 'T-READ names Quark-G')


# ------------------------------------------------------------------------------------------------- entry points
def serialized(payload):
    return (json.dumps(payload, indent=1, ensure_ascii=False) + '\n').encode()


def serialized_export():
    manifest = json.loads(MANIFEST.read_bytes())
    return serialized(build(manifest, load_docs(manifest)))


def export():
    data = serialized_export()
    for out in OUTPUTS:
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(data)
    return {'release_id': RELEASE_ID, 'sha256': sha(data), 'bytes': len(data), 'outputs': [str(o.relative_to(PROJECT))
                                                                                         for o in OUTPUTS]}


def fixture_without_reve_small(out):
    """The branch without REVE Small (E4 condition E2 unmet), for a site build that tests that branch: the same records,
    a manifest whose receipt pin is replaced by a recorded reason. Written only outside the repository's site and
    research folders; the served copies are never touched."""
    target = Path(out).resolve()
    for root in (PROJECT / 'site', PROJECT / 'research', PROJECT / 'pipeline'):
        require(root.resolve() not in (target, *target.parents), f'{out}: a fixture is never written inside {root.name}/')
    manifest = json.loads(MANIFEST.read_bytes())
    docs = load_docs(manifest)
    fixture = dict(manifest)
    fixture.pop('reve_small_receipt')
    fixture['reve_small_excluded'] = {'reason': 'fixture: the export-stage re-extraction receipt is not pinned'}
    docs['receipt'] = None
    data = serialized(build(fixture, docs))
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(data)
    return {'fixture': str(target), 'sha256': sha(data), 'reve_small': False}


def check():
    data = serialized_export()
    for out in OUTPUTS:
        require(out.exists() and out.read_bytes() == data, f'{out.relative_to(PROJECT)} differs from a fresh build')
    return {'release_id': RELEASE_ID, 'sha256': sha(data), 'check': 'both served copies equal a fresh build'}


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--check', action='store_true', help='rebuild and compare with both served copies')
    ap.add_argument('--fixture-without-reve-small', metavar='OUT',
                    help='write the branch without REVE Small to OUT (outside site/, research/ and pipeline/) and stop')
    args = ap.parse_args()
    try:
        if args.fixture_without_reve_small:
            result = fixture_without_reve_small(args.fixture_without_reve_small)
        else:
            result = check() if args.check else export()
        print(json.dumps(result, indent=1, ensure_ascii=False))
    except ValueError as e:
        print(f'REFUSED: {e}', file=sys.stderr)
        sys.exit(1)
