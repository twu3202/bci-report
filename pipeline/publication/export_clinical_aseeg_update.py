"""Release ASEEG (schizophrenia and controls from resting EEG, beside age and sex), aggregate-only, as the #aseeg section
of the clinical-groups page.

The study: ASEEG (Zenodo 18029536, CC BY 4.0), eyes-closed recordings of 101 people (51 with schizophrenia, 50
controls) and eyes-open recordings of 97 of the same people; seven arms read by one fixed person-level probe, out of fold
on five stratified participant folds under ten split seeds, every value averaged over the ten: an age-and-sex
comparator with no EEG, the 95 log relative band-power features alone, with age and sex, and with age and sex regressed
out inside each training fold, frozen CBraMod features, and the comparator and the spectral arm again on the eyes-open
recordings. Owner decision D38 tests ASEEG; D52 places it on /topics/clinical-groups/ after #iesseeg, outside every
leaderboard, with no dataset page and the page's pinned question unchanged; D45 and D46 bound the counts and the seeds.

Every figure is read from a record the release manifest pins by SHA-256 (D59, plan M33). The exporter copies each record
it reads into research/publication_review_20261106/inputs/clinical-aseeg/ (gitignored), makes the copy read-only,
checks it against the original and the pin, and reads only the copies:
- the seven arms and six contrasts as the independent audit recomputed them (its recomputed cohort values, equal to the
  study aggregate within 3.4e-16), with the cohort counts it recounted from the released files; the status from the
  audit's verdict and the interpretation check's pass, never from the aggregate's status field;
- every method fact from the frozen protocol, which also defines the arms and contrasts; the two internal arms, C_SEX
  and D1, are dropped there by name, and the aggregate that holds their values is pinned by hash only: never copied,
  never parsed;
- the readings, the caveats and the frozen-encoder line from the interpretation check, which approves them;
- the order of work from the seal and the pre-execution check;
- licence fields and short quotes (each under 25 words) from the rights record, each found verbatim in the read-only copy
  of the descriptor capture, which also gives the sentence naming the body that approved the study (P3) and the
  per-group demographic figures this export refuses; the attribution from the Zenodo capture;
- the medical disclaimer by reference to clinical-update.json, and CBraMod's arXiv record and terms from the released
  register row, both unchanged.

Rounding (plan M1, §12.1): every printed leaf passes through site_rounding.store() at each format it prints in
(balanced accuracy pct2, AUROC auc3, contrast differences pp2 and sgn2, their bounds sgn2 and pp2, chance pct2). No leaf
is a half, so rounding.ties is empty; the plan's KNOWN_TIES entry for this payload (P1 prints "−0.05 pp") is confirmed.

What this export refuses, by key and by text: the internal arms by name and any wording for a one-input sex arm,
participant rows, per-fold and per-seed values, seed ids and ranges, per-group demographics (the descriptor's own figures
included), confusion counts, recording lengths, counts of people under 10, private paths and host names, conference or
submission words (CBraMod is cited by its arXiv record only), version labels, update words, months as labels, "X, not
Y" hedges, ranking words, the wording the interpretation check forbids, and a claim these results do not support unless
it is negated.

    python3 pipeline/publication/export_clinical_aseeg_update.py
"""
from __future__ import annotations

import hashlib
import html
import json
import math
import re
import shutil
import stat
from pathlib import Path

import site_rounding as sr
from export_snapshot import validate_public
from nsp_guard import scan_json
from ssvep_followups.blocks_cca import REFUSED_TEXT

PROJECT = Path(__file__).resolve().parents[2]
REVIEW = PROJECT / 'research/publication_review_20261106'
MANIFEST = REVIEW / 'clinical-aseeg-release-manifest.json'
EXPORT_AUDIT = REVIEW / 'clinical-aseeg-export-audit.json'
FILE = 'clinical-aseeg-update.json'
OUTPUTS = (PROJECT / 'site/src/data' / FILE, PROJECT / 'site/public/data' / FILE)
RELEASE_ID = 'clinical-aseeg-update-20261106'
SCHEMA = 'bci-report-clinical-aseeg-update-v1'
RECORDS = ('audit', 'interpretationCheck', 'preExecutionCheck', 'protocol', 'seal', 'evidence', 'inputs',
           'descriptorCapture', 'zenodoCapture')
TEXT_RECORDS = ('descriptorCapture',)
QUOTED_DECISIONS = ('D38', 'D45', 'D46', 'D52')
DEED = 'https://creativecommons.org/licenses/by/4.0/'
TOL = 1e-12

ARM_IDS = ('C_AGE_SEX', 'E_SPECTRAL', 'E_SPECTRAL_PLUS_AGE_SEX', 'E_SPECTRAL_RESID', 'F_CBRAMOD', 'C_AGE_SEX_EO',
           'E_SPECTRAL_EO')
CONTRAST_IDS = ('P1', 'S1', 'S2', 'S3', 'S4', 'S5')
INTERNAL = ('C_SEX', 'D1')          # the internal arm and its contrast (amendment A1): dropped by name, never read
COHORT_OF = {'EC': 'eyes_closed', 'EO': 'eyes_open'}
WORDS = {2: 'two', 4: 'four', 5: 'five', 10: 'ten'}

# The page's printed formats for each kind of leaf (areas/topics.md §5.4); every leaf passes store() at each of them.
PRINTED = {'balanced_accuracy': ('pct2',), 'balanced_accuracy_interval_95': ('pct2',), 'macro_f1': ('pct2',),
           'auroc': ('auc3',), 'auroc_interval_95': ('auc3',), 'difference': ('pp2', 'sgn2'),
           'interval_95': ('sgn2', 'pp2'), 'chance_level': ('pct2',)}

TITLE = 'ASEEG: resting EEG in schizophrenia and controls, beside age and sex'
QUESTION = 'Does resting EEG separate schizophrenia from controls better than age and sex do?'
AUDIT_LINE = ('An independent program re-derived every spectral feature from the raw files, refitted every arm and '
              're-extracted every CBraMod embedding, with zero difference.')

# Arm labels and inputs: the plan's copy (areas/topics.md §5.4), with "Only age and sex" for its "Age and sex only",
# which the internal-arm wording rule refuses. {n} is the feature count, read from the protocol.
ARM_COPY = {
    'C_AGE_SEX': ('Only age and sex', 'No EEG: age in years and sex'),
    'E_SPECTRAL': ('EEG spectra', 'The {n} log relative band-power features'),
    'E_SPECTRAL_PLUS_AGE_SEX': ('EEG spectra + age and sex', 'The {n} spectral features, age and sex'),
    'E_SPECTRAL_RESID': ('EEG spectra after age-and-sex residualisation',
                         'The {n} spectral features with age and sex regressed out inside each training fold'),
    'F_CBRAMOD': ('Frozen CBraMod', 'The person-mean of CBraMod’s frozen embeddings, read by the same probe'),
    'C_AGE_SEX_EO': ('Only age and sex, eyes open', 'No EEG: age in years and sex'),
    'E_SPECTRAL_EO': ('EEG spectra, eyes open', 'The {n} features of the eyes-open recording'),
}
# What each arm's protocol definition must state (methods.arms), so the copy above describes the arm that ran.
ARM_DEFINITION = {
    'C_AGE_SEX': ('age (years) and sex, no EEG',), 'E_SPECTRAL': ('the {n} EC log relative band-power features',),
    'E_SPECTRAL_PLUS_AGE_SEX': ('the {n} features plus age and sex',),
    'E_SPECTRAL_RESID': ('the {n} features with age and sex regressed out inside each training fold',),
    'F_CBRAMOD': ('frozen CBraMod', 'read by the same head'), 'C_AGE_SEX_EO': ('age and sex, EO cohort',),
    'E_SPECTRAL_EO': ('the {n} EO features',),
}
BLOCK = {'C_AGE_SEX': 'eyes_closed', 'E_SPECTRAL': 'eyes_closed', 'E_SPECTRAL_PLUS_AGE_SEX': 'eyes_closed',
         'E_SPECTRAL_RESID': 'eyes_closed', 'F_CBRAMOD': 'cbramod', 'C_AGE_SEX_EO': 'eyes_open',
         'E_SPECTRAL_EO': 'eyes_open'}

# Contrast readings (areas/topics.md §5.4), each checked against its interval and the interpretation check.
READINGS = {
    'P1': 'The interval includes zero; the difference is not an equivalence test.',
    'S1': 'The interval includes zero.',
    'S2': ('The interval lies above zero; regressing out linear effects inside training folds does not show that '
           'confounding is gone.'),
    'S3': 'The interval includes zero.',
    'S4': 'The interval includes zero; the encoder has no age or sex input.',
    'S5': 'Descriptive; the interval includes zero.',
}
CHECK_READINGS = {   # what the interpretation check's reading of each contrast states
    'P1': ('The interval includes 0.', 'P1 is not an equivalence test'),
    'S1': ('The interval includes 0.',), 'S2': ('The interval lies above 0.', 'does not show that confounding is gone'),
    'S3': ('The interval includes 0.', 'not an independent replication'),
    'S4': ('The interval includes 0.', 'F_CBRAMOD has no age or sex input'),
    'S5': ('Descriptive only.', 'The interval includes 0.'),
}

# Caveats (areas/topics.md §5.4), each with what the interpretation check's caveat to print once must state.
# {…} are filled from the protocol. The frozen-encoder caveat ends its unit clause positively (the plan's ", not from a
# unit stored in the files" is an "X, not Y" hedge this export refuses).
CAVEATS = (
    ('setting', 'One clinic and one device; the recordings were taken retrospectively from the clinic’s records, and the '
                'controls were people having routine EEG there for reasons unrelated to mental health. A group-level '
                'research comparison.',
     ('One clinic, one device.', 'taken retrospectively from clinical records',
      'routine EEG at the same clinic for reasons unrelated to mental health', 'group-level research comparison')),
    ('sex-imbalance', 'The data descriptor reports that the groups differ in sex; the age-and-sex comparators and the '
                      'residualised arm are shown, and residualising removes linear effects inside training folds only.',
     ('The groups differ in sex', 'Age-and-sex comparators and a residualised arm are shown.',
      'Residualisation removes linear effects inside training folds only.')),
    ('medication', 'Medication and clinical scores are not released, so the patients’ treatment travels with the label.',
     ("Medication and clinical scores are not released, so the patients' treatment travels with the label.",)),
    ('curation', 'The curators band-passed the signals to {band} Hz, notched them, downsampled them to {fs} Hz and removed '
                 'recordings with severe artefacts or incomplete sessions; transient artefacts remain by design.',
     ('The curators band-passed the signals', 'downsampled them to {fs} Hz',
      'removed recordings with severe artefacts or incomplete sessions', 'Transient artefacts remain by design.')),
    ('sheet', 'The released demographic sheet differs slightly from the descriptor’s summary and is used as released; '
              'ages and sexes pair with recordings by the shared subject number, which the arms combining EEG with age '
              'and sex rely on.',
     ("differs slightly from the descriptor's summary and is used as released",
      'Ages and sexes pair with recordings by the shared subject number.')),
    ('channels', 'The channel order is undocumented, so no channel-specific reading is possible.',
     ('The channel order is undocumented, so no channel-specific reading is possible.',)),
    ('uncertainty', 'Every value is the mean over {seeds_w} split seeds of {folds_w}-fold participant-held-out '
                    'cross-validation; intervals are descriptive paired participant-bootstrap ranges that ignore the '
                    'overlap of training folds and carry no multiplicity correction.',
     ('Every value is the mean over {seeds_w} split seeds of {folds_w}-fold participant-held-out cross-validation.',
      'They ignore the overlap of training folds and carry no multiplicity correction.')),
    ('frozen-encoder', 'CBraMod is read as a frozen encoder by the same person-level probe. Its contract differs from the '
                       'foundation-model panels: the curators’ {fs} Hz recordings are resampled to {fm_hz} Hz; each '
                       'channel’s mean is removed in every {fm_win_w}-second window; the channels are in the released, '
                       'undocumented order; the probe reads the mean of {fm_windows} window embeddings per person; and '
                       'the microvolt scale comes from the descriptor’s Figure 2 caption, checked by a label-free '
                       'plausibility test set in advance; the files store no unit. The checkpoint predates the dataset’s '
                       'release and its stated pretraining corpus is TUEG; a difference between CBraMod and the spectral '
                       'probe mixes preprocessing with architecture.',
     ()),
)
# The approved frozen-encoder line's five items: the clause each caveat item restates, and what the line states.
CONTRACT_ITEMS = (
    ('signals', 'the curators’ {fs} Hz recordings are resampled to {fm_hz} Hz',
     ("(1) The source signals are the curators' {fs} Hz recordings", 'and then to {fm_hz} Hz')),
    ('demeaning', 'each channel’s mean is removed in every {fm_win_w}-second window',
     ("(2) Each channel's mean is removed within every {fm_win}-s window.",)),
    ('channel-order', 'the channels are in the released, undocumented order',
     ('(3) The channels are in the released order, which the release does not document.',)),
    ('person-mean', 'the probe reads the mean of {fm_windows} window embeddings per person',
     ('(4) The probe reads the mean of {fm_windows} window embeddings per person',)),
    ('unit', 'the microvolt scale comes from the descriptor’s Figure 2 caption, checked by a label-free plausibility test '
             'set in advance; the files store no unit',
     ("(5) The microvolt scale comes from the data descriptor's Figure 2 caption",
      'checked by a label-free plausibility test set in advance', 'No unit is stored in the files.')),
)
CONTRACT_TAIL = ("The checkpoint predates the dataset's release, and its stated pretraining corpus is TUEG.",
                 'A difference between CBraMod and the spectral probe mixes preprocessing with architecture.')

NOT_PUBLISHED = [
    'Participant rows of any kind: file codes, ages, sexes, diagnoses, fold assignments, features, out-of-fold '
    'probabilities and fitted heads.',
    'Per-fold and per-split-seed values, the split seeds themselves, and seed ranges.',
    'Per-group demographics: age means, medians and ranges, sex counts, and any figure derived from them, the data '
    'descriptor’s own included.',
    'Confusion counts: seed-averaged values are not whole people.',
    'Recording lengths of individual files.',
    'Bridge numbers beyond pass or fail and their largest differences, and smoke-test numbers.',
    'EEG signals, the descriptor’s figures or text beyond short quotes, and model weights.',
    'Runtimes, hosts and storage locations; the research records themselves are pinned by SHA-256 in the release '
    'manifest.',
]

# ---------------------------------------------------------------------------- refusals
DEMOGRAPHIC_KEYS = {'age', 'ages', 'sex', 'sexes', 'gender', 'age_mean', 'mean_age', 'age_summary', 'sex_counts',
                    'gender_counts', 'median_years', 'mean_years', 'age_range'}
REFUSED_KEYS = DEMOGRAPHIC_KEYS | {
    'per_fold', 'per_seed', 'split_seed_ids', 'seed_values', 'seed_range', 'predictions', 'probabilities',
    'features_private', 'confusion', 'confusion_tn_fp_fn_tp', 'participant_id', 'participants_rows', 'file_codes',
    'shortest_recording_s', 'recording_lengths', 'elapsed_seconds', 'wall_seconds', 'host', 'private_root',
    'interval_includes_chance'}
REFUSED_KEY_FRAGMENTS = ('per_fold', 'per_seed', 'per_person', 'per_participant', 'per_subject', 'participant_id',
                         'subject', 'confusion', 'median', 'quartile', 'gender', 'private', 'host', 'path', 'elapsed',
                         'wall', 'runtime', 'memory', 'device', 'smoke', 'seed_id', 'seed_range')
DESIGN_KEYS = {'features_per_person'}    # a fact of the design (the feature count each person has), no person's value
SEX_WORDS = re.compile(r'sex[\s_-]*(?:only|alone)|one-input sex|sex-only', re.IGNORECASE)
INTERNAL_NAMES = re.compile(r'C_SEX|\bD1\b', re.IGNORECASE)
LOCAL_ROOTS = re.compile(r'/(?:Volumes|Users|home|mnt|media|private|tmp|srv|root)/|(?:^|[\s(])~/', re.IGNORECASE)
SOURCE_IDS = re.compile(r'\bsub[-_]\d+|\bsub-[A-Z]{2,}|\bsubj\d+|\b(?:sz|n)\d+\.mat\b|\.(?:npz|npy|edf|mat|tsv)\b',
                        re.IGNORECASE)
SUBMISSION = re.compile(r'ICLR|OpenReview|NeurIPS|submission|conference|anonymous|double-blind', re.IGNORECASE)
VERSION_LABEL = re.compile(r'(?<![./\w-])v\d+\b')
UPDATE_MARKER = re.compile(r'(?<![\w-])(?:updated?|added|newly)(?![\w.-])|\bsince \d|\brun on \d|\bsnapshot \d'
                           r'|\bgenerated \d', re.IGNORECASE)
MONTH_LABEL = re.compile(r'\b(?:January|February|March|April|May|June|July|August|September|October|November|December)\b')
HEDGE = re.compile(r'[,;]\s+not\s', re.IGNORECASE)
CLAIMS = re.compile(r'\bclinical\b|\bmedical\b|diagnos|\bscreening\b|\bdetect|biomarker|zero-shot|\bcausal|\bcaused\b'
                    r'|significan|superior|outperform|\bbeats?\b|\bbest\b|\btop\b|\bleads?\b|\bwinner|\branks?\b'
                    r'|\branked\b|\branking\b|state[- ]of[- ]the[- ]art|\bunseen\b|deconfound|age[- ]matched',
                    re.IGNORECASE)
NEGATION = re.compile(r"\b(?:not|no|never|nor|neither|without|cannot|none)\b|n't\b", re.IGNORECASE)
CHECK_FORBIDDEN = re.compile(r'demographically matched|minimal medication|medication-free|drug-naive|replicated'
                             r'|independent confirmation|beyond age and sex|confounding is removed|controlled for'
                             r'|never saw|\b259\b|fewer than ten', re.IGNORECASE)
WORKSTATION = re.compile(r'workstation', re.IGNORECASE)
FEW_PEOPLE = re.compile(r'(?<![\d.,])[1-9] (?:people|persons|participants|patients|cases|controls|recordings|subjects)\b'
                        r'|\b(?:one|two|three|four|five|six|seven|eight|nine) (?:people|persons|participants|patients'
                        r'|cases|controls|recordings|subjects)\b', re.IGNORECASE)
LINKS = re.compile(r'(?:https?://|/)[\w./#%-]+|\b[\w-]+\.json\b')   # links and file names, not prose
COUNT_KEYS = ('people', 'cases', 'controls')
# Quoted from the data descriptor, each under 25 words, found verbatim in the capture: checked for paths, names, labels
# and submissions, never reworded. The attribution is the licence's, with its standard endorsement line.
QUOTED = ('$.dataset.source_quote', '$.dataset.retrospective_quote', '$.dataset.controls_quote',
          '$.dataset.sex_imbalance_quote', '$.dataset.ethics_as_stated.quote', '$.dataset.ethics_as_stated.consent_quote',
          '$.dataset.ethics_as_stated.minors_quote', '$.dataset.ethics_as_stated.body_quote')
ATTRIBUTION = ('$.rights.attribution',)


# ---------------------------------------------------------------------------- helpers
def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def number(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)


def whole(x):
    return isinstance(x, int) and not isinstance(x, bool)


def close(a, b, label, tol=TOL):
    require(number(a) and number(b) and abs(a - b) <= tol, f'{label}: {a!r} does not equal {b!r}')


def flat(text):
    return re.sub(r'\s+', ' ', text).strip()


def stated(text, phrase, label):
    require(flat(phrase) in flat(text), f'{label}: the pinned record does not state {phrase!r}')


def words(text):
    return len(text.split())


def strings(value, trail='$'):
    if isinstance(value, dict):
        for k, v in value.items():
            yield from strings(v, f'{trail}.{k}')
    elif isinstance(value, list):
        for i, v in enumerate(value):
            yield from strings(v, f'{trail}[{i}]')
    elif isinstance(value, str):
        yield trail, value


def keys(value, trail='$'):
    if isinstance(value, dict):
        for k, v in value.items():
            yield f'{trail}.{k}', k
            yield from keys(v, f'{trail}.{k}')
    elif isinstance(value, list):
        for i, v in enumerate(value):
            yield from keys(v, f'{trail}[{i}]')


def leaves(value, trail='$'):
    if isinstance(value, dict):
        for k, v in value.items():
            yield from leaves(v, f'{trail}.{k}')
    elif isinstance(value, list):
        for i, v in enumerate(value):
            yield from leaves(v, f'{trail}[{i}]')
    else:
        yield trail, value


def capture_text(raw: str) -> str:
    """The descriptor capture as plain text: scripts and styles dropped, block boundaries kept as ' | ', other tags
    removed, entities decoded, spaces folded. A quote never crosses a block boundary."""
    text = re.sub(r'<script.*?</script>|<style.*?</style>', ' ', raw, flags=re.S | re.I)
    text = re.sub(r'</?(?:p|h[1-6]|div|li|ul|ol|section|figcaption|figure|td|th|tr|table|br)\b[^>]*>', ' | ', text,
                  flags=re.I)
    return flat(html.unescape(re.sub(r'<[^>]+>', ' ', text)))


# ---------------------------------------------------------------------------- records (D59, M33)
def ensure_copy(ref, label):
    """The read-only copy of one pinned record: made from the original when absent, never overwritten or deleted.
    The original (when this machine has it), the copy and the manifest's pin must be the same bytes."""
    original, copy = PROJECT / ref['path'], PROJECT / ref['copy']
    require(ref['copy'].startswith('research/publication_review_20261106/inputs/clinical-aseeg/'),
            f'{label}: the copy is outside this release’s inputs folder')
    require('aggregate' not in Path(ref['copy']).name and 'aggregate' not in Path(ref['path']).name,
            f'{label}: the aggregate is never copied')
    if original.exists():
        require(sha(original.read_bytes()) == ref['sha256'], f'{label}: {ref["path"]} is not the pinned record')
    if not copy.exists():
        require(original.exists(), f'{label}: neither the record nor its copy is on this machine')
        copy.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(original, copy)
        copy.chmod(stat.S_IRUSR | stat.S_IRGRP | stat.S_IROTH)
    data = copy.read_bytes()
    require(sha(data) == ref['sha256'], f'{label}: the copy {ref["copy"]} is not the pinned record')
    require(not copy.stat().st_mode & (stat.S_IWUSR | stat.S_IWGRP | stat.S_IWOTH), f'{label}: the copy is writable')
    return data


def pinned_only(manifest):
    """The aggregate is pinned by hash and never copied or parsed: only its bytes are hashed where this machine has it."""
    agg = manifest['pinned_only']['aggregate']
    require(set(manifest['pinned_only']) == {'aggregate'} and 'copy' not in agg, 'the aggregate is never copied')
    original = PROJECT / agg['path']
    if original.exists():
        require(sha(original.read_bytes()) == agg['sha256'], 'the aggregate is not the pinned record')
    return agg['sha256']


def load(manifest):
    """Every pinned input, read from its read-only copy; the published files from their pinned bytes."""
    require(set(manifest['records']) == set(RECORDS), 'the manifest pins another set of records')
    docs = {}
    for k in RECORDS:
        data = ensure_copy(manifest['records'][k], k)
        docs[k] = capture_text(data.decode('utf-8')) if k in TEXT_RECORDS else json.loads(data)
    for k, ref in manifest['published'].items():
        raw = (PROJECT / ref['path']).read_bytes()
        require(sha(raw) == ref['sha256'] and ref['unchanged'] is True, f'{ref["path"]} is not the pinned released file')
        docs[k] = json.loads(raw)
    docs['ownerDecisions'] = json.loads((PROJECT / manifest['owner_decisions']['path']).read_bytes())
    return docs


def owner_decisions(manifest, docs):
    """The quoted decisions are still the owner's, by key and text in the neutral copy (M17); the local round file is
    listed for information only and no hash of it is compared."""
    od = manifest['owner_decisions']
    require(tuple(sorted(od['quoted'])) == QUOTED_DECISIONS, 'the manifest quotes another set of decisions')
    current = docs['ownerDecisions']['decisions']
    for k, text in od['quoted'].items():
        require(current.get(k) == text, f'owner decision {k} changed; the release must be checked again')
    require('ASEEG is tested as one new dataset' in current['D38'], 'D38 does not test ASEEG')
    require('10 or more' in current['D45'] and 'independent audit' in current['D45'], 'D45 changed its rule')
    require('no per-seed value and no seed range' in current['D46'], 'D46 changed its rule')
    d52 = current['D52']
    require('#aseeg' in d52 and 'after #iesseeg' in d52 and 'outside every leaderboard' in d52
            and 'no dataset page' in d52 and 'pinned question unchanged' in d52, 'D52 does not place the section')
    lf = od['local_file']
    require(set(lf) == {'file', 'sha256_when_quoted', 'kept_local', 'informational'}
            and lf['kept_local'] is True and lf['informational'] is True, 'the local decisions file is not informational')


# ---------------------------------------------------------------------------- status and order of work
def status_of(manifest, docs, aggregate_sha):
    """The release status from the audit and the interpretation check, never from the aggregate's status field."""
    au, chk, pre, seal = docs['audit'], docs['interpretationCheck'], docs['preExecutionCheck'], docs['seal']
    rec = manifest['records']
    require(au['verdict'] == 'PASS' and au['pass'] is True and au['failed_checks'] == []
            and all(c['result'] in ('PASS', 'NOTE') for c in au['checks']), 'the audit did not pass')
    notes = {c['id'] for c in au['checks'] if c['result'] == 'NOTE'}
    require(notes <= {'G3-n1-internal-note', 'H3-cbramod-end-to-end-informational'}, 'an unexpected audit note')
    b = au['binding']
    require(b['aggregate_json_sha256_as_audited'] == aggregate_sha and b['protocol_sha256'] == rec['protocol']['sha256']
            and b['seal_json_sha256_as_audited'] == rec['seal']['sha256'], 'the audit binds other records')
    require(chk['pass'] is True and chk['verdict'].startswith('Pass.') and chk['holds_publication']['on_results'] == 'none',
            'the interpretation check did not pass')
    br = chk['bound_records']
    for name, key in (('protocol.json', 'protocol'), ('seal.json', 'seal'), ('audit.json', 'audit'),
                      ('inputs.json', 'inputs'), ('evidence/aseeg-rights-ethics-consent.json', 'evidence'),
                      ('review/pre-execution-review.json', 'preExecutionCheck')):
        require(br[name] == rec[key]['sha256'], f'the interpretation check binds another {name}')
    require(br['aggregate.json'] == aggregate_sha, 'the interpretation check binds another aggregate')
    require(pre['pass'] is True and pre['verdict'].startswith('Pass'), 'the pre-execution check did not pass')
    require(seal['protocol_sha256'] == rec['protocol']['sha256'], 'the seal binds another protocol')
    sr_ = seal['execute_stage_supplement']['records_sha256']
    for name, key in (('protocol.json', 'protocol'), ('inputs.json', 'inputs'),
                      ('evidence/aseeg-rights-ethics-consent.json', 'evidence'),
                      ('review/pre-execution-review.json', 'preExecutionCheck')):
        require(sr_[name] == rec[key]['sha256'], f'the seal binds another {name}')
    order = [pre['reviewed_at'].replace('Z', '+00:00'), seal['created_at'], au['audited_at'],
             chk['reviewed_at'].replace('Z', '+00:00')]
    require(order == sorted(order), 'the order of work is not pre-execution check, sealed run, audit, interpretation check')
    return 'aggregate_preview'


# ---------------------------------------------------------------------------- method facts from the protocol
def method_facts(p):
    rc, w = p['runner_contract'], p['windows_channels_preprocessing']
    sp = rc['spectral']
    fs, channels = rc['fs'], rc['channels']
    require(whole(fs) and whole(channels), 'the sampling rate and channel count are whole numbers')
    require(rc['analysis_samples'] % fs == 0 and sp['window_samples'] % fs == 0 and sp['nperseg'] % fs == 0,
            'the analysed span, windows and segments are whole seconds')
    seconds, window_s, segment_s = rc['analysis_samples'] // fs, sp['window_samples'] // fs, sp['nperseg'] // fs
    require(sp['windows'] * sp['window_samples'] == rc['analysis_samples'], 'the windows tile the analysed span')
    bands = [[b[0], b[1]] for b in rc['bands_hz']]
    require(bands == [[1, 4], [4, 8], [8, 13], [13, 30], [30, 45]] and sp['denominator_hz'] == [1, 45]
            and sp['log'] == 'natural' and sp['window'] == 'hann', 'another spectral recipe')
    n_features = channels * len(bands)
    stated(w['spectral_features']['value'], f'{n_features} features per window', 'feature count')
    stated(w['spectral_features']['rule_source'], 'identical to the published ds004584 feature function', 'spectral rule')
    stated(w['analysis_span'], f'the first {rc["analysis_samples"]:,} samples ({seconds} s) of every recording', 'span')
    stated(w['channels'], f'all {channels} released channels in their released order', 'channels')
    stated(w['channels'], 'no re-referencing', 'reference')
    rs = p['data']['released_signal']
    stated(rs, f'{channels} channels at {fs} Hz', 'released signal')
    stated(rs, 'the curators band-passed 1-45 Hz', 'curation')
    stated(rs, 'notched 50 Hz and downsampled from 500 Hz', 'curation')
    stated(rs, 'ear reference (A1) per the descriptor; no channel labels in the files', 'reference')
    lr = rc['logistic_regression']
    require(lr['penalty'] == 'l2' and lr['class_weight'] == 'balanced' and rc['threshold'] == 0.5, 'another probe')
    stated(p['methods']['head'], 'training-fold-only StandardScaler', 'scaler')
    stated(p['methods']['head'], 'fixed in advance with no tuning', 'tuning')
    stated(p['methods']['threshold'], 'probability >= 0.5 is called a case', 'threshold')
    fsd = p['folds_and_seeds']
    require(len(rc['split_seeds']) == len(set(rc['split_seeds'])) == len(fsd['split_seeds']) == 10
            and rc['folds'] == 5, 'another split design')
    stated(fsd['splitter'], f'StratifiedKFold(n_splits={rc["folds"]}, shuffle=True)', 'splitter')
    stated(fsd['unit'], 'participant', 'split unit')
    stated(p['methods']['repetition'], 'every reported value is the mean over the ten', 'seed mean')
    un = p['uncertainty']
    require(un['draws'] == rc['bootstrap_draws'] == 10000, 'another bootstrap')
    stated(un['kind'], 'paired participant bootstrap, stratified by group', 'bootstrap kind')
    stated(un['interval'], '2.5th and 97.5th percentiles', 'interval')
    stated(un['caveat'], 'it ignores the dependence cross-validation training folds share', 'fold overlap')
    stated(un['caveat'], 'carries no multiplicity correction', 'multiplicity')
    stated(p['metrics']['primary'], 'chance 0.5', 'chance')
    stated(p['metrics']['primary'], 'averaged over the ten split seeds', 'seed mean')
    stated(p['metrics']['reported_without_interval'], 'macro F1', 'macro F1')
    fe = p['methods']['frozen_encoder']
    fm = rc['fm']
    require(fm['slug'] == 'cbramod' and fe['enabled'] is True and fm['window_samples_native'] % fs == 0,
            'another frozen encoder')
    m = re.search(r'make_features\(\) resamples (\d+) -> (\d+) Hz', w['frozen_encoder_inputs']['resampling'])
    require(m and int(m[1]) == 250, 'the encoder resampling is not stated')
    fm_hz = int(m[2])
    stated(w['frozen_encoder_inputs']['windows'], f'{fm["windows"]} disjoint {fm["window_samples_native"] // fs}-s '
                                                  'windows', 'encoder windows')
    stated(w['frozen_encoder_inputs']['windows'], "each channel's window mean removed", 'demeaning')
    stated(w['frozen_encoder_inputs']['person_vector'], f'mean of the {fm["windows"]} window embeddings', 'person mean')
    pm = re.search(r'([\d,]+) parameters', fe['model'])
    require(pm, 'the parameter count is not stated')
    stated(fe['model'], 'code MIT; weights Apache-2.0 per the official model card', 'CBraMod terms')
    stated(fe['model'], 'frozen, no gradient', 'frozen')
    stated(fe['exposure'], "the checkpoint predates the dataset's release", 'exposure')
    stated(fe['exposure'], 'pretraining corpus TUEG', 'corpus')
    m = re.match(r'CBraMod, published checkpoint sha256 ([0-9a-f]{8})\.\.\.', fe['model'])
    require(m, 'the checkpoint prefix is not stated')
    return {'fs': fs, 'channels': channels, 'seconds': seconds, 'windows': sp['windows'], 'window_s': window_s,
            'segment_s': segment_s, 'overlap': sp['noverlap'] / sp['nperseg'], 'resolution_hz': fs / sp['nfft'],
            'bands': bands, 'band_hz': f'{sp["denominator_hz"][0]}–{sp["denominator_hz"][1]}', 'n_features': n_features,
            'C': lr['C'], 'threshold': rc['threshold'], 'folds': rc['folds'], 'seeds': len(rc['split_seeds']),
            'draws': un['draws'], 'fm_hz': fm_hz, 'fm_windows': fm['windows'],
            'fm_win': fm['window_samples_native'] // fs, 'parameters': int(pm[1].replace(',', '')),
            'checkpoint_prefix': m[1]}


def method_differences(p, f):
    """Protocol deviations a–h, as positive statements of what this section does; item i names an internal arm and is
    dropped by name."""
    items = {i['id']: i for i in p['deviations_from_neighbouring_rows']['items']}
    require(sorted(items) == list('abcdefghi'), 'another set of method differences')
    require(any(n in items['i']['e7'] for n in INTERNAL), 'item i is no longer the internal arm')
    e = {k: items[k]['e7'] for k in 'abcdefgh'}
    stated(e['a'], f'ten StratifiedKFold({f["folds"]}) split seeds', 'a')
    stated(e['a'], 'every value the mean over the ten', 'a')
    stated(e['b'], f'{f["draws"]:,} stratified paired participant draws', 'b')
    stated(e['c'], f'first {f["seconds"]} s of every recording, {f["windows"]} disjoint {f["window_s"]}-s windows', 'c')
    stated(e['d'], f'{f["fs"]} Hz as released; {f["segment_s"]}-s Hann segments', 'd')
    stated(e['d'], f'({f["resolution_hz"]} Hz bins)', 'd')
    stated(e['e'], f"the {f['channels']} released channels on the curators' ear reference (A1), in their released order, "
                   'which is undocumented', 'e')
    stated(e['f'], f'five log relative bands per channel only ({f["n_features"]} features), no log total power', 'f')
    stated(e['g'], 'age in years and sex', 'g')
    stated(e['g'], 'no recording-setting variable', 'g')
    stated(e['h'], f"each channel's {f['fm_win']}-s window mean removed", 'h')
    stated(e['h'], 'no residualised CBraMod arm', 'h')
    return [
        {'id': 'a', 'topic': items['a']['topic'], 'text': f'{WORDS[f["seeds"]]} split seeds averaged'},
        {'id': 'b', 'topic': items['b']['topic'], 'text': f'{f["draws"]:,} bootstrap draws'},
        {'id': 'c', 'topic': items['c']['topic'],
         'text': f'the first {f["seconds"]} s in {f["windows"]} {WORDS[f["window_s"]]}-second windows'},
        {'id': 'd', 'topic': items['d']['topic'],
         'text': f'{f["fs"]} Hz as released, with {f["segment_s"]}-second Welch segments and '
                 f'{f["resolution_hz"]} Hz bins'},
        {'id': 'e', 'topic': items['e']['topic'],
         'text': f'{f["channels"]} channels on the curators’ ear reference, in an undocumented order'},
        {'id': 'f', 'topic': items['f']['topic'],
         'text': f'{WORDS[len(f["bands"])]} relative bands, no log total power'},
        {'id': 'g', 'topic': items['g']['topic'],
         'text': 'age in years and sex as the confounds, with no recording-setting arm'},
        {'id': 'h', 'topic': items['h']['topic'],
         'text': f'each channel’s mean removed in every {f["fm_win"]}-second CBraMod window, and no '
                 'age-and-sex-residualised CBraMod arm'},
    ]


# ---------------------------------------------------------------------------- arms and contrasts
def definitions(p):
    """The protocol's arms and contrasts with the internal ones dropped by name."""
    arms = {k: v for k, v in p['runner_contract']['arms'].items() if k not in INTERNAL}
    require(set(p['runner_contract']['arms']) - set(arms) == set(INTERNAL[:1]), 'the protocol names another internal arm')
    require(tuple(arms) == ARM_IDS, 'another set or order of arms')
    contrasts = [c for c in p['contrasts'] if c['id'] not in INTERNAL]
    require([c['id'] for c in p['contrasts'] if c['id'] in INTERNAL] == list(INTERNAL[1:]), 'another internal contrast')
    require(tuple(c['id'] for c in contrasts) == CONTRAST_IDS, 'another set or order of contrasts')
    rcc = {c[0]: c for c in p['runner_contract']['contrasts']}
    for c in contrasts:
        r = rcc[c['id']]
        require((r[1], r[2]) == (c['role'], c['a']) and (r[3] == c['b'] or (r[3] is None and c['b'] == 'chance 0.5')),
                f'{c["id"]}: the protocol defines it twice, differently')
        require(c['a'] in arms and (c['b'] in arms or c['b'] == 'chance 0.5'), f'{c["id"]}: an arm outside the export')
    return arms, contrasts


class Ties:
    """Every printed leaf through site_rounding.store() at each of its formats; halves are recorded."""

    def __init__(self):
        self.ties, self.leaves = [], 0

    def settle(self, raw, kind, leaf):
        require(number(raw) and isinstance(raw, float), f'{leaf}: not a recorded double: {raw!r}')
        x = raw
        for fmt in PRINTED[kind]:
            try:
                x, _ = sr.store(x, fmt)
            except sr.TieError as e:
                raise ValueError(f'{leaf}: {e}; store this leaf in percent with pct2raw and report it') from None
        for fmt in PRINTED[kind]:
            y, tie = sr.store(x, fmt)
            require(y == x, f'{leaf}: store() moves the stored double again under {fmt}')
            if tie:
                rec = {'leaf': leaf, 'value': x, 'fmt': fmt, 'prints': tie['prints']}
                if x != raw:
                    rec['unsnapped'] = raw
                self.ties.append(rec)
        require(abs(x - raw) <= 1e-9, f'{leaf}: snapped by more than 1e-9')
        self.leaves += 1
        return x

    def pair(self, values, kind, leaf):
        require(isinstance(values, list) and len(values) == 2 and values[0] <= values[1], f'{leaf}: not an interval')
        return [self.settle(values[0], kind, f'{leaf}[0]'), self.settle(values[1], kind, f'{leaf}[1]')]

    @staticmethod
    def count(n, leaf):
        require(whole(n) and n >= 10, f'{leaf}: a count of people must be a whole number of 10 or more (D45)')
        require(sr.store(n, 'count') == (n, None) and sr.site(n, 'count') == sr.rule(n, 'count'), f'{leaf}: count')
        return n


def cohorts_of(au, p):
    """The cohort counts the independent audit recounted from the released files, equal to the protocol's."""
    c1 = next(c for c in au['checks'] if c['id'] == 'C1-cohorts')
    require(c1['result'] == 'PASS', 'the audit did not recount the cohorts')
    counts = c1['counts']
    ci = p['cohort_and_inclusions']
    for cond, key in (('EC', 'primary_cohort'), ('EO', 'second_condition')):
        require((counts[cond]['people'], counts[cond]['cases'], counts[cond]['controls'])
                == (ci[key]['people'], ci[key]['cases'], ci[key]['controls']), f'{cond}: the protocol names another cohort')
        require(counts[cond]['people'] == counts[cond]['cases'] + counts[cond]['controls'], f'{cond}: counts do not add up')
    b2 = next(c for c in au['checks'] if c['id'] == 'B2-id-to-file')
    require(b2['result'] == 'PASS' and 'the EO files are a subset of the EC people' in b2['what'],
            'the eyes-open people are not shown to be a subset of the eyes-closed people')
    stated(ci['primary_cohort']['why_primary'], 'EC is the only condition every released participant has', 'primary')
    return counts


def arms_block(defs, au, counts, ties, f):
    rcv = au['recomputed_cohort_values']['arms']
    require(tuple(rcv) == ARM_IDS and not set(rcv) & set(INTERNAL), 'the audit holds another set of arms')
    out = []
    for arm in ARM_IDS:
        d, v = defs[arm], rcv[arm]
        cond = d['condition']
        require((v['people'], v['cases'], v['controls']) == (counts[cond]['people'], counts[cond]['cases'],
                                                            counts[cond]['controls']), f'{arm}: another cohort')
        require(d['eeg'] is (arm not in ('C_AGE_SEX', 'C_AGE_SEX_EO')), f'{arm}: the EEG flag')
        require(BLOCK[arm] == ('cbramod' if arm == 'F_CBRAMOD' else COHORT_OF[cond]), f'{arm}: block')
        label, inputs = ARM_COPY[arm]
        ba = ties.settle(v['balanced_accuracy'], 'balanced_accuracy', f'arms[{arm}].balanced_accuracy')
        bai = ties.pair(v['balanced_accuracy_interval_95'], 'balanced_accuracy_interval_95',
                        f'arms[{arm}].balanced_accuracy_interval_95')
        auc = ties.settle(v['auroc'], 'auroc', f'arms[{arm}].auroc')
        auci = ties.pair(v['auroc_interval_95'], 'auroc_interval_95', f'arms[{arm}].auroc_interval_95')
        require(bai[0] <= ba <= bai[1] and auci[0] <= auc <= auci[1], f'{arm}: a value outside its interval')
        out.append({
            'id': arm, 'block': BLOCK[arm], 'label': label, 'inputs': inputs.format(n=f['n_features']),
            'role': d['role'], 'eeg_input': d['eeg'], 'excluded_from_model_comparisons': not d['eeg'],
            'people': ties.count(v['people'], f'arms[{arm}].people'), 'cases': ties.count(v['cases'], f'arms[{arm}].cases'),
            'controls': ties.count(v['controls'], f'arms[{arm}].controls'),
            'balanced_accuracy': ba, 'balanced_accuracy_interval_95': bai,
            'balanced_accuracy_interval_above_chance': bai[0] > 0.5,
            'auroc': auc, 'auroc_interval_95': auci,
            'macro_f1': ties.settle(v['macro_f1'], 'macro_f1', f'arms[{arm}].macro_f1'),
        })
    return out


def check_arm_definitions(p, f):
    text = p['methods']['arms']
    for arm, phrases in ARM_DEFINITION.items():
        for ph in phrases:
            stated(text[arm], ph.format(n=f['n_features']), f'arm {arm}')


def contrasts_block(contrasts, au, chk, arms, ties):
    rcv = au['recomputed_cohort_values']['contrasts']
    require(tuple(rcv) == CONTRAST_IDS and not set(rcv) & set(INTERNAL), 'the audit holds another set of contrasts')
    value = {a['id']: a['balanced_accuracy'] for a in arms}
    readings = chk['readings']
    require(not set(readings) - set(CONTRAST_IDS) - set(INTERNAL) - {'arms_above_chance', 'auroc'},
            'the interpretation check reads another contrast')
    require(readings[INTERNAL[1]]['exported'] is False, 'the interpretation check exports the internal contrast')
    out = []
    for c in contrasts:
        cid, v = c['id'], rcv[c['id']]
        b = 0.5 if c['b'] == 'chance 0.5' else value[c['b']]
        close(v['difference'], value[c['a']] - b, f'{cid}: the difference of its arms', 1e-12)
        lo, hi = v['interval_95']
        require(lo <= v['difference'] <= hi, f'{cid}: the difference lies outside its interval')
        excludes = lo > 0 or hi < 0
        r = readings[cid]
        require(r['confirmed'] is True and r['role'] == c['role'], f'{cid}: the interpretation check does not confirm it')
        for ph in CHECK_READINGS[cid]:
            stated(r['reading'], ph, f'{cid} reading')
        reading = READINGS[cid]
        require(('lies above zero' in reading) == excludes == (lo > 0), f'{cid}: the reading does not follow its interval')
        require(excludes or 'includes zero' in reading, f'{cid}: the reading does not follow its interval')
        out.append({
            'id': cid, 'role': c['role'], 'a': c['a'], 'b': 'chance' if c['b'] == 'chance 0.5' else c['b'],
            'metric': 'balanced_accuracy',
            'difference': ties.settle(v['difference'], 'difference', f'contrasts[{cid}].difference'),
            'interval_95': ties.pair(v['interval_95'], 'interval_95', f'contrasts[{cid}].interval_95'),
            'interval_excludes_zero': excludes, 'reading': reading,
        })
    require([c['id'] for c in out if c['interval_excludes_zero']] == ['S2'], 'only S2’s interval excludes zero')
    stated(readings['arms_above_chance'], 'the two age-and-sex comparators included', 'arms above chance')
    return out


def confirm_known_ties(manifest, payload, ties):
    """The plan's KNOWN_TIES entries for this payload print their strings here; the manifest lists each."""
    known = sr.known_ties(payload=FILE)
    listed = manifest['rounding']['known_ties']
    require(len(known) == len(listed) == 1, 'the plan lists another set of known ties for this payload')
    kt, m = known[0], listed[0]
    p1 = next(c for c in payload['contrasts'] if c['id'] == 'P1')
    require(m['leaf'] == 'contrasts[P1].difference' and p1['difference'] == kt.value == m['value']
            and kt.fmt == m['fmt'] == 'pp2' and kt.expected == m['prints'] and kt.unsnapped is None,
            'the known tie is not the P1 difference')
    stored, tie = sr.store(p1['difference'], kt.fmt)
    require(stored == kt.value and sr.site(stored, kt.fmt) == sr.rule(stored, kt.fmt) == kt.expected,
            f'P1 prints {sr.site(stored, kt.fmt)!r}, the plan pins {kt.expected!r}')
    require(tie is None and m['half'] is False and not any(t['value'] == kt.value for t in ties),
            'the P1 difference is listed as a half')


# ---------------------------------------------------------------------------- the dataset, its quotes and its rights
def quotes(ev, capture):
    q = {x['id']: x for x in ev['quotes']}
    for x in ev['quotes']:
        require(x['source'] == 'paper' and words(x['quote']) == x['words'] < 25, f'quote {x["id"]}: 25 words or more')
        require(flat(x['quote']) in capture, f'quote {x["id"]}: not found verbatim in the descriptor capture')
    return q


def ethics_body(p, ev, capture):
    """P3: the body that approved the study is named only if a sentence of the capture under 25 words names it."""
    m = re.match(r'(.+?), ethics code (IR\.[A-Z.]+\.\d+\.\d+);', p['data']['ethics_and_consent'])
    require(m, 'the protocol does not state the ethics code')
    body, code = m[1], m[2]
    q = next(x['quote'] for x in ev['quotes'] if x['id'] == 'ethics')
    require(f'ethics code number {code} ' in q, 'the ethics quote does not give the protocol’s code')
    s = re.search(rf'(?<=[.!?|] )([A-Z][^.!?|]*?\b{re.escape(body)}\b[^.!?|]*?\bapproved this study)\b[^.!?|]*\.',
                  capture)
    if s is None or words(s[0]) >= 25 or words(s[1]) >= 25:
        return {'code': code, 'body_named': False}
    return {'code': code, 'body_named': True, 'body': body, 'body_quote': s[1]}


def withheld_demographics(capture):
    """The descriptor's per-group demographic figures, as it prints them: read here so the export refuses them, and
    spelled nowhere in this file."""
    out = set()
    for m in re.finditer(r'\((\d+\.\d+) ± (\d+\.\d+) years\)', capture):
        out |= {m[1], m[2]}
    for m in re.finditer(r'average age: (\d+\.?\d*) ± (\d+\.?\d*) years; age range: (\d+)–(\d+) years; (\d+) females, '
                         r'representing (\d+\.?\d*)%', capture):
        out |= {m[1], m[2], f'{m[3]}–{m[4]}', m[6]}
    for m in re.finditer(r'χ²\(1\) = (\d+\.\d+)', capture):
        out.add(m[1])
    require(len(out) >= 8, 'the descriptor’s demographic figures were not read')
    return {s for s in out if '.' in s or '–' in s}


def attribution_of(zen, f, descriptor):
    md = zen['metadata']
    names = []
    for c in md['creators']:
        surname, given = [s.strip() for s in c['name'].split(',', 1)]
        names.append(f'{surname} {given[0]}')
    title = md['title'].split(',', 1)[0]
    require(title == 'ASEEG: Atieh Schizophrenia EEG', 'another dataset title')
    return (f'{", ".join(names)}. {title}. Zenodo, doi:{zen["doi"]} ({md["version"]}, {md["publication_date"]}), '
            f'CC BY 4.0. Data descriptor: {descriptor["citation"]}, doi:{descriptor["doi"]}. Modifications: the first '
            f'{f["seconds"]} s of each released recording read as released; log relative band power and frozen CBraMod '
            'features; cohort-level scores only. Derived analysis by BCI Report; not endorsed by the authors.'), title


def dataset_block(docs, f):
    p, ev, zen, inp, capture = (docs['protocol'], docs['evidence'], docs['zenodoCapture'], docs['inputs'],
                                docs['descriptorCapture'])
    q = quotes(ev, capture)
    md = zen['metadata']
    require(zen['doi'] == '10.5281/zenodo.18029536' and str(zen['id']) == '18029536' and md['license']['id'] == 'cc-by-4.0'
            and md['access_right'] == 'open', 'another Zenodo record or licence')
    lic = {x['id']: x for x in ev['record_fields']}
    require(lic['zenodo_licence']['field'] == 'metadata.license.id' and lic['zenodo_licence']['value'] == 'cc-by-4.0',
            'the rights record states another licence field')
    require('Creative Commons Attribution 4.0 International (CC-BY) license' in q['dataset_licence']['quote']
            and q['dataset_licence']['section'] == 'Data availability', 'the descriptor states another data licence')
    require('Attribution-NonCommercial-NoDerivatives 4.0' in q['article_licence']['quote'], 'another article licence')
    stated(p['data']['licence'], 'the descriptor article itself is CC BY-NC-ND 4.0, so only short quotes are used',
           'article licence')
    m = re.fullmatch(r'(Scientific Data \d+:\d+ \(\d{4}\)), doi:(10\.1038/s\d+-\d+-\d+-\d+)', p['data']['descriptor'])
    require(m, 'the protocol does not cite the descriptor')
    caps = ev['captures']
    require(caps['paper']['doi'] == m[2] and caps['paper']['capture_sha256'] == docs['_pins']['descriptorCapture']
            and caps['zenodo']['capture_sha256'] == docs['_pins']['zenodoCapture'], 'the rights record names other captures')
    descriptor = {'citation': m[1], 'doi': m[2], 'url': f'https://doi.org/{m[2]}', 'licence': 'CC BY-NC-ND 4.0',
                  'use': 'short quotes only, each under 25 words; no figures',
                  'capture_sha256': caps['paper']['capture_sha256']}
    version = f'{md["version"]}, {md["publication_date"]}, record revision {zen["revision"]}'
    stated(p['data']['version'], version, 'version')
    dl = inp['approved_downloads_used']
    require(len(dl) == 1, 'another set of downloads')
    files = []
    zfiles = {x['key']: x for x in zen['files']}
    for name in ('EC.rar', 'EO.rar'):
        rec = dl[0]['files'][name]
        require(rec['md5_verified'] is True and zfiles[name]['checksum'] == f'md5:{rec["zenodo_md5"]}'
                and zfiles[name]['size'] == rec['bytes'] and p['data']['download_sha256'][name] == rec['sha256'],
                f'{name}: the download is not the record’s file')
        files.append({'name': name, 'sha256': rec['sha256']})
    eb = ethics_body(p, ev, capture)
    ethics = {'code': eb['code'], 'quote': q['ethics']['quote'], 'consent_quote': q['consent_sharing']['quote'],
              'minors_quote': q['consent_minors']['quote'], 'body_named': eb['body_named']}
    if eb['body_named']:
        ethics |= {'body': eb['body'], 'body_quote': eb['body_quote']}
    ethics['source'] = descriptor['url']
    attribution, title = attribution_of(zen, f, descriptor)
    require(dl[0]['attribution'].startswith(attribution.split(' Zenodo, ', 1)[0]), 'the attribution names other authors')
    dataset = {
        'name': title, 'record': f'Zenodo {zen["id"]}', 'doi': zen['doi'], 'url': zen['doi_url'], 'version': version,
        'licence': 'CC BY 4.0', 'licence_url': DEED,
        'licence_stated_by': [f'Zenodo {lic["zenodo_licence"]["field"]} ({lic["zenodo_licence"]["value"]})',
                              f'data descriptor, {q["dataset_licence"]["section"]}'],
        'zenodo_capture_sha256': caps['zenodo']['capture_sha256'], 'files': files, 'redistributed': False,
        'descriptor': descriptor,
        'source_quote': q['site']['quote'], 'retrospective_quote': q['retrospective']['quote'],
        'controls_quote': q['controls_source']['quote'], 'sex_imbalance_quote': q['sex_imbalance']['quote'],
        'ethics_as_stated': ethics,
    }
    return dataset, attribution, eb


def privacy_review(eb):
    lead = (f'The data descriptor states that the ethics review board at {eb["body"]} approved the study, under ethics '
            f'code {eb["code"]}, and that' if eb['body_named']
            else f'The data descriptor gives the ethics code {eb["code"]} and states that')
    return (f'{lead} specific informed consent covered the recording and the sharing of de-identified data, with written '
            'authorization from a parent, guardian or responsible adult where needed. The publication boundary is the one '
            'the Parkinson’s and IESSEEG sections use: aggregate scores only, with no participant rows or predictions and '
            'no per-group age or sex composition.')


def cbramod_block(docs, f):
    inp, reg, chk = docs['inputs'], docs['openRegister20261028'], docs['interpretationCheck']
    w = [x for x in inp['reference_code_read_only'] if x['path'].endswith('cbramod-pretrained_weights.pth')]
    require(len(w) == 1 and w[0]['sha256'].startswith(f['checkpoint_prefix']), 'the checkpoint hash is not the protocol’s')
    stated(w[0]['use'], 'not redistributed', 'weights')
    row = next(e for e in reg['entries'] if e['id'] == 'r-model-cbramod')
    t = row['terms_by_part']
    require(t['code']['value'] == 'MIT' and t['weights']['value'] == 'Apache-2.0'
            and t['weights']['by'] == 'model_card_metadata', 'the released CBraMod terms changed')
    m = re.fullmatch(r'https://arxiv\.org/abs/(\d{4}\.\d{5})', row['urls']['paper'])
    require(m, 'the released CBraMod row has no arXiv record')
    h1 = next(c for c in docs['audit']['checks'] if c['id'] == 'H1-cbramod-checkpoint')
    require(h1['result'] == 'PASS' and f'{f["parameters"]:,}' in h1['what'], 'the audit did not check the checkpoint')
    fl = chk['frozen_encoder_line']
    require(fl['decision'] == 'approved', 'the frozen-encoder line is not approved')
    fill = fill_of(f)
    items = []
    for cid, clause, phrases in CONTRACT_ITEMS:
        for ph in phrases:
            stated(fl['line_en'], ph.format(**fill), f'frozen-encoder item {cid}')
        items.append({'id': cid, 'text': clause.format(**fill)})
    for ph in CONTRACT_TAIL:
        stated(fl['line_en'], ph, 'frozen-encoder line')
    require(re.search(r'\(5\)', fl['line_en']) and not re.search(r'\(6\)', fl['line_en']), 'the line has five items')
    return {'name': 'CBraMod', 'frozen': True, 'checkpoint_sha256': w[0]['sha256'], 'parameters': f['parameters'],
            'code_licence': t['code']['value'], 'weights_licence': f'{t["weights"]["value"]} (official model card)',
            'redistributed': False, 'paper': f'Wang et al., arXiv {m[1]}', 'paper_url': row['urls']['paper'],
            'pretraining_corpus_stated': 'TUEG', 'checkpoint_predates_dataset': True,
            'contract_line': {'approved': True, 'items': items}}


def fill_of(f):
    return {'fs': f['fs'], 'fm_hz': f['fm_hz'], 'fm_win': f['fm_win'], 'fm_win_w': f['fm_win'],
            'fm_windows': f['fm_windows'], 'band': f['band_hz'], 'seeds_w': WORDS[f['seeds']],
            'folds_w': WORDS[f['folds']]}


def caveats_block(chk, f):
    fill = fill_of(f)
    once = chk['caveats_to_print_once']
    out = []
    for cid, text, phrases in CAVEATS:
        for ph in phrases:
            require(any(flat(ph.format(**fill)) in flat(c) for c in once), f'caveat {cid}: the check does not state {ph!r}')
        out.append({'id': cid, 'text': text.format(**fill)})
    require(any('frozen-encoder line' in c for c in once), 'the frozen-encoder line is not among the caveats')
    return out


def bridges_block(p, au):
    cp, em = p['bridges']['code_parity_ds004584']['result'], p['bridges']['eegmat_cbramod']['result']
    diffs = [cp[k] for k in ('feature_max_abs_difference', 'probability_max_abs_difference', 'metric_max_abs_difference',
                             'bootstrap_interval_max_abs_difference')]
    require(cp['pass'] is True and em['pass'] is True and em['absolute_difference'] == 0.0
            and em['reproduced_balanced_accuracy'] == em['published_balanced_accuracy'], 'a bridge did not pass')
    a12 = next(c for c in au['checks'] if c['id'] == 'A12-bridge-recheck')
    require(a12['result'] == 'PASS', 'the audit did not recheck the bridges')
    return {'spectral_rule_code_parity_max_difference': max(diffs), 'published_eegmat_cbramod_cell_reproduced': True}


def audit_block(au):
    def check(cid):
        c = next(c for c in au['checks'] if c['id'] == cid)
        require(c['result'] == 'PASS', f'audit check {cid} did not pass')
        return c
    c3, d4, h2 = check('C3-spectral-features'), check('D4-refit-probabilities'), check('H2-cbramod-embeddings')
    require(set(c3['max_abs_difference_hand_welch'].values()) == set(c3['max_abs_difference_scipy_welch'].values()) == {0.0}
            and set(d4['max_abs_difference_by_arm'].values()) == {0.0} and h2['max_abs_difference_all_101'] == 0.0
            and tuple(d4['max_abs_difference_by_arm']) == ARM_IDS, 'a re-derivation differs: the audit line says zero')
    e1, f1, f2 = check('E1-point-metrics'), check('F1-arm-intervals'), check('F2-contrasts')
    biggest = max(e1['max_abs_difference_sealed_oof'], e1['max_abs_difference_refit'], f1['max_abs_difference'],
                  f2['max_abs_difference_point'], f2['max_abs_difference_interval'])
    require(0 < biggest < 3.4e-16 and f'{biggest:.1e}' == '3.3e-16', 'the largest metric difference is not the 3.3e-16 bound')
    require('3.3e-16' in au['observations'][0], 'the audit does not state its bound')
    return {'status': 'pass', 'what': AUDIT_LINE, 'max_metric_difference': biggest}


# ---------------------------------------------------------------------------- the build
def build(manifest_bytes):
    manifest = json.loads(manifest_bytes)
    docs = load(manifest)
    return assemble(manifest, docs, manifest_bytes)


def assemble(manifest, docs, manifest_bytes):
    require(manifest['release_id'] == RELEASE_ID and manifest['payload']['schema_version'] == SCHEMA
            and manifest['payload']['file'] == FILE, 'the manifest names another release')
    require(manifest['internal_arms']['dropped_by_name'] == list(INTERNAL), 'the manifest drops other arms')
    owner_decisions(manifest, docs)
    rec = manifest['records']
    docs = {**docs, '_pins': {k: v['sha256'] for k, v in rec.items()}}
    aggregate_sha = pinned_only(manifest)
    status = status_of(manifest, docs, aggregate_sha)
    p, au, chk = docs['protocol'], docs['audit'], docs['interpretationCheck']
    f = method_facts(p)
    check_arm_definitions(p, f)
    defs, contrast_defs = definitions(p)
    counts = cohorts_of(au, p)
    ties = Ties()
    arms = arms_block(defs, au, counts, ties, f)
    contrasts = contrasts_block(contrast_defs, au, chk, arms, ties)
    e3 = next(c for c in au['checks'] if c['id'] == 'E3-chance')
    require(e3['result'] == 'PASS' and 'is 0.5 in both cohorts' in e3['what'], 'chance is not 0.5 in both cohorts')
    chance = ties.settle(0.5, 'chance_level', 'chance_level')
    require(all(a['balanced_accuracy_interval_above_chance'] for a in arms), 'an arm’s interval reaches chance')
    dataset, attribution, eb = dataset_block(docs, f)
    require(eb['body_named'] == manifest['ethics_body']['named'], 'the manifest records another ethics-body finding')
    clinical = docs['clinicalUpdate']
    require(isinstance(clinical['medical_disclaimer'], str) and 'Not a diagnosis' in clinical['medical_disclaimer']
            and any('age means and sex counts' in x for x in clinical['not_published']),
            'the clinical page’s disclaimer or its demographic rule changed')
    ec, eo = counts['EC'], counts['EO']

    payload = {
        'schema_version': SCHEMA,
        'release_id': manifest['release_id'],
        'generated_at': manifest['release_date'],
        'status': status,
        'title': TITLE,
        'question': QUESTION,
        'placement': {'page': '/topics/clinical-groups/', 'section': 'aseeg', 'after': 'iesseeg',
                      'subsections': ['aseeg-eyes-closed', 'aseeg-cbramod', 'aseeg-eyes-open'],
                      'leaderboard': False, 'dataset_page': False},
        'counts': {'new_canonical_datasets': 0, 'new_dataset_pages': 0, 'new_model_identity': False},
        'medical_disclaimer': True,
        'medical_disclaimer_wording': {'file': 'clinical-update.json', 'field': 'medical_disclaimer'},
        'metric_units': ('balanced accuracy, AUROC, macro F1, chance and every interval are proportions in [0,1]; a '
                         'contrast is a difference of seed-averaged balanced accuracies, also a proportion; people, '
                         'cases and controls are whole numbers of people'),
        'display': {'primary_metric': 'balanced_accuracy', 'formats': {k: list(v) for k, v in PRINTED.items()},
                    'auroc_interval_printed': False,
                    'reading_rule': ('Balanced accuracy is the primary metric and AUROC is shown beside it for every '
                                     'arm; no AUROC contrast was specified, and the two metrics order the comparator and '
                                     'the spectral arm differently.')},
        'dataset': dataset,
        'cohorts': {
            'eyes_closed': {'condition': 'eyes closed', 'people': ties.count(ec['people'], 'cohorts.eyes_closed.people'),
                            'cases': ties.count(ec['cases'], 'cohorts.eyes_closed.cases'),
                            'controls': ties.count(ec['controls'], 'cohorts.eyes_closed.controls'), 'primary': True},
            'eyes_open': {'condition': 'eyes open', 'people': ties.count(eo['people'], 'cohorts.eyes_open.people'),
                          'cases': ties.count(eo['cases'], 'cohorts.eyes_open.cases'),
                          'controls': ties.count(eo['controls'], 'cohorts.eyes_open.controls'),
                          'same_people_as_eyes_closed': True},
            'counted_by': 'the independent audit, from the released files',
        },
        'signals': {'channels': f['channels'], 'channel_labels': False, 'sampling_hz': f['fs'],
                    'seconds_analysed': f['seconds'], 'reference': 'ear reference, as released',
                    'curators_processing': f'band-passed to {f["band_hz"]} Hz, notched and downsampled to {f["fs"]} Hz '
                                           'by the curators'},
        'features': {'windows': f['windows'], 'window_s': f['window_s'], 'welch_segment_s': f['segment_s'],
                     'overlap': f['overlap'], 'resolution_hz': f['resolution_hz'], 'bands_hz': f['bands'],
                     'kind': f'natural log of relative band power over {f["band_hz"]} Hz',
                     'features_per_person': f['n_features'], 'rule': 'the Parkinson’s comparison’s spectral rule'},
        'probe': {'scaler': 'fitted on the training fold only', 'classifier': 'L2 logistic regression', 'C': f['C'],
                  'class_weight': 'balanced', 'threshold': f['threshold'], 'tuning': False},
        'split': {'folds': f['folds'], 'kind': 'stratified participant folds', 'split_seeds': f['seeds'],
                  'values': f'mean over the {WORDS[f["seeds"]]} split seeds'},
        'uncertainty': {'kind': 'paired participant bootstrap, stratified by group', 'draws': f['draws'], 'level': 0.95,
                        'descriptive': True, 'ignores_fold_overlap': True, 'multiplicity_correction': False,
                        'monte_carlo_note': ('An independent bootstrap with another generator seed changed no reading; '
                                             'the third decimal of an interval, as a proportion, is Monte Carlo '
                                             'precision.')},
        'chance_level': chance,
        'arms': arms,
        'contrasts': contrasts,
        'cbramod': cbramod_block(docs, f),
        'method_differences': method_differences(p, f),
        'audit': audit_block(au),
        'bridges': bridges_block(p, au),
        'how_checked': [
            {'id': 'prespecified', 'state': 'pass',
             'text': ('The arms, contrasts, folds, split seeds and bootstrap were fixed in a protocol that an independent '
                      'check passed before any score using the real labels existed.')},
            {'id': 'sealed', 'state': 'pass',
             'text': 'The out-of-fold predictions were sealed by SHA-256 before the independent audit read them.'},
            {'id': 'audit', 'state': 'pass', 'text': AUDIT_LINE},
            {'id': 'interpretation', 'state': 'pass',
             'text': 'An independent reader checked every reading printed here against the frozen reading rules.'},
        ],
        'caveats': caveats_block(chk, f),
        'rights': {
            'name': 'ASEEG · Atieh Schizophrenia EEG',
            'task': 'Case/control discrimination from resting EEG, beside age and sex',
            'source': dataset['url'], 'version': f'Zenodo {dataset["record"].split()[1]}, {dataset["version"]}',
            'license': 'CC BY 4.0', 'licenseUrl': DEED, 'attribution': attribution,
            'privacyReview': privacy_review(eb), 'reviewedAt': manifest['release_date'],
            'reviewBasis': [dataset['url'], dataset['descriptor']['url']], 'redistributed': False,
        },
        'not_published': NOT_PUBLISHED,
        'release_record': {'date': manifest['release_date'], 'decision': 'D52'},
        'rounding': sr.rounding_block(ties.ties),
        'provenance': {
            'manifest_sha256': sha(manifest_bytes),
            'sources': {'audit': rec['audit']['sha256'], 'interpretation_check': rec['interpretationCheck']['sha256'],
                        'pre_execution_check': rec['preExecutionCheck']['sha256'], 'protocol': rec['protocol']['sha256'],
                        'seal': rec['seal']['sha256'], 'rights_record': rec['evidence']['sha256'],
                        'inputs': rec['inputs']['sha256'], 'descriptor_capture': rec['descriptorCapture']['sha256'],
                        'zenodo_capture': rec['zenodoCapture']['sha256'], 'aggregate': aggregate_sha},
            'released_files_unchanged': ['clinical-update.json', 'open-register-20261028.json'],
        },
    }
    confirm_known_ties(manifest, payload, ties.ties)
    refuse(payload, withheld_demographics(docs['descriptorCapture']), eb)
    return payload


# ---------------------------------------------------------------------------- the boundary
def refuse(payload, withheld=frozenset(), eb=None):
    """Keys, values and text that never leave the records."""
    for trail, k in keys(payload):
        require(k not in REFUSED_KEYS and (k in DESIGN_KEYS or not any(fr in k.lower() for fr in REFUSED_KEY_FRAGMENTS)),
                f'refused key {trail}')
        require(not INTERNAL_NAMES.search(k) and not SEX_WORDS.search(k), f'{trail}: an internal arm’s key')
    proper = [eb['body']] if eb and eb.get('body_named') else []
    for trail, s in strings(payload):
        for name, rx in (('private path', LOCAL_ROOTS), ('host or refused text', REFUSED_TEXT),
                         ('source file or participant identifier', SOURCE_IDS),
                         ('conference or submission', SUBMISSION), ('an internal arm', INTERNAL_NAMES),
                         ('wording for a one-input sex arm', SEX_WORDS), ('wording the interpretation check forbids',
                                                                          CHECK_FORBIDDEN),
                         ('a count of people under 10', FEW_PEOPLE), ('workstation', WORKSTATION)):
            require(not rx.search(s), f'{trail}: {name}')
        require(not re.search(r'[㐀-鿿]', s), f'{trail}: Han characters belong to the site’s Chinese map')
        if trail in ('$.schema_version', '$.release_id') or s.startswith('http'):
            continue
        require(not VERSION_LABEL.search(s), f'{trail}: a version label')
        require(not MONTH_LABEL.search(s), f'{trail}: a month as a label')
        if not trail.startswith('$.release_record'):
            require(not UPDATE_MARKER.search(s), f'{trail}: an update marker')
        if trail in QUOTED or trail.startswith('$.provenance'):
            continue
        if trail not in ATTRIBUTION:       # the licence's endorsement line ends "; not endorsed by the authors"
            require(not HEDGE.search(s), f'{trail}: an “X, not Y” hedge: {s!r}')
        if trail.startswith('$.not_published'):   # the list of what stays out names it
            continue
        for sentence in re.split(r'(?<=[.;])\s+', s):
            bare = LINKS.sub('', sentence)
            for name in proper:
                bare = bare.replace(name, '')
            if CLAIMS.search(bare):
                require(NEGATION.search(bare), f'{trail}: an unsupported claim without a negation: {sentence!r}')
    for trail, v in leaves(payload):
        if isinstance(v, float):
            require(math.isfinite(v), f'{trail}: not finite')
        if whole(v) and trail.rsplit('.', 1)[-1] in COUNT_KEYS:
            require(v >= 10, f'{trail}: a count of people under 10 (D45)')
    body = json.dumps(payload, ensure_ascii=False)
    for s in withheld:
        require(not re.search(rf'(?<![\d.]){re.escape(s)}(?![\d])', body), 'a per-group demographic figure reached the export')
    require(not scan_json(payload), f'refused token: {scan_json(payload)[:3]}')
    validate_public(payload)


# ---------------------------------------------------------------------------- outputs
def inputs_available():
    """Whether the pinned records (or their read-only copies) are on this machine. They are local: a clone checks the
    served file against the committed export audit's hash; only the maintainer's checkout re-derives it."""
    manifest = json.loads(MANIFEST.read_bytes())
    return all((PROJECT / r['path']).exists() or (PROJECT / r['copy']).exists() for r in manifest['records'].values()) \
        and (PROJECT / manifest['owner_decisions']['path']).exists()


def serialized_export():
    return (json.dumps(build(MANIFEST.read_bytes()), indent=2, ensure_ascii=False) + '\n').encode()


def export():
    data = serialized_export()
    for out in OUTPUTS:
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(data)
    return {'release_id': RELEASE_ID, 'export_sha256': sha(data), 'files': [str(o.relative_to(PROJECT)) for o in OUTPUTS]}


if __name__ == '__main__':
    print(json.dumps(export(), indent=2, ensure_ascii=False))
