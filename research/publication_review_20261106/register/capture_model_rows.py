#!/usr/bin/env python3
"""Capture the public metadata behind the survey's model rows for the 20261106 open register.

The survey (research/site_round_20261105/New EEG Models and Checkpoints.md, shortlist rows 3-10) is Markdown; the
register needs file#field sources. This script re-reads, from public read-only endpoints only, what each of the ten
models' rows would rest on and writes one record per model:

    {id, name, record{url, retrieved_at, sha256}, code{url, revision, licence, licence_sha256},
     weights{repo, revision, licence_tag, licence_sha256, files[]}, data{state, by, source},
     d4{ledger_sha256, matched: false}}

plus the checks that compare each capture with the survey. A model goes into `models` only when every captured
revision (weights and, where the survey gives one, code), every licence and every named file matches the survey,
the weights are ungated, and no name, alias or paper title matches the D4 ledger (owner decision D4: rows tied to a
review submission wait). Every other model goes into `excluded` with its reasons. The release does not depend on any
of these rows (plan, sitewide section 4.6).

Endpoints (metadata only; no weight file is downloaded, no login, no form, no account):
  - https://huggingface.co/api/models/<repo>?blobs=true, and the repo's README.md / LICENSE at the captured revision;
  - https://raw.githubusercontent.com/<repo>/<commit>/<file> for licence files, READMEs and one config file;
  - git ls-remote https://github.com/<repo>.git;
  - https://api.github.com/repos/<repo>/releases/tags/<tag> (the asset list of the two models whose weights are
    GitHub release assets: names, sizes and the published SHA-256 digests);
  - https://export.arxiv.org/api/query (one paper per call, three seconds apart).

Every fetched body is stored, content-addressed, under research/publication_review_20261106/evidence/model-rows/
(gitignored; the index there maps each URL to its body, status and retrieval time). The capture JSON names inputs by
label and SHA-256 and evidence by URL and SHA-256, never by a local path outside the repository.

Usage (from the repository root):
    python3 -I research/publication_review_20261106/register/capture_model_rows.py                  # fetch, write
    python3 -I research/publication_review_20261106/register/capture_model_rows.py --reuse          # fetch only what
                                                                                                    # the index lacks
    python3 -I research/publication_review_20261106/register/capture_model_rows.py --from-evidence  # no network
    python3 -I research/publication_review_20261106/register/capture_model_rows.py --check          # rebuild from the
                                                                       # evidence; exit 1 if the written file differs
"""
from __future__ import annotations

import argparse
import hashlib
import http.client
import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[2]
D = '20261106'
OUT = HERE / f'model-rows-capture-{D}.json'
EVIDENCE = PROJECT / f'research/publication_review_{D}/evidence/model-rows'
INDEX = EVIDENCE / 'index.json'
BODIES = EVIDENCE / 'bodies'

SURVEY = PROJECT / 'research/site_round_20261105/New EEG Models and Checkpoints.md'
# The D4 ledger (the 74 verified candidates) and the title search it reconciles, plus the model-evidence review the
# 20261028 register pins as `model_evidence_review`. Named in the output by label and SHA-256 only.
_ICLR = PROJECT / 'research/iclr_bci_expansion_20261016'
D4_INPUTS = {
    'd4_ledger': _ICLR / 'evidence/OpenReview Verified 74 Candidate Ledger.json',
    'model_evidence_review': _ICLR / 'Additional ICLR BCI Opportunities.json',
    'd4_title_search': _ICLR / 'evidence/OpenReview Expanded Title Search.json',
}

UA = 'bci-report-register-capture/1 (read-only public metadata)'
WEIGHT_EXT = ('.safetensors', '.pt', '.pth', '.ckpt', '.bin')
HF_TAG = {'apache-2.0': 'Apache-2.0', 'mit': 'MIT', 'cc-by-nc-4.0': 'CC BY-NC 4.0', 'cc-by-nd-4.0': 'CC BY-ND 4.0'}
# Phrases in a card, README or paper record that would tie a row to a review venue. The register exporter's
# VENUE_REFS also refuses a bare 'submission'; in README prose that word is common ('Slurm submission template'), so
# the body scan looks for the venue phrases themselves. Only the count is written (the words never reach the output).
VENUE_REFS = re.compile(r'ICLR\s*2027|openreview|under review|double[- ]blind|anonymous (?:review|author)'
                        r'|conference submission|submitted to (?:the )?ICLR', re.I)
# Words no capture string may hold: venue words, and a machine word the release keeps out of new strings. Private
# paths, host and user tokens are refused through the shared rule (blocks_cca.REFUSED_TEXT, in scan()).
OUTPUT_REFUSED = re.compile('iclr|open' + 'review|\\bsub' + 'mission\\b|under review|anonymous|work' + 'station', re.I)

# ------------------------------------------------------------------------------------------------- the survey
# One entry per register row. `survey_tokens` must all appear verbatim in the survey's shortlist row `survey_row`
# (so this transcription cannot drift from the survey); `source_tokens` must appear somewhere in the survey (the
# Sources list holds the full repository names the table abbreviates). The capture is then compared with
# `weights[].survey_revision`, `weights[].survey_licence`, `weights[].survey_files`, `code.survey_revision` and
# `code.survey_licence`; None means the survey states nothing to compare (the value is recorded as captured).
MODELS = [
    {'id': 'manas-2', 'name': 'MANAS-2', 'survey_row': 3, 'signal': ['human_scalp_eeg'],
     'survey_tokens': ['MannasAI/MANAS-2', 'c61906f43cf7ba4204cf1e0a7627f82509a5b07d', 'Apache-2.0 / Apache-2.0'],
     'source_tokens': ['https://arxiv.org/abs/2609.13717'],
     'paper': '2609.13717', 'aliases': [],
     'weights': [{'host': 'hf', 'repo': 'MannasAI/MANAS-2',
                  'survey_revision': 'c61906f43cf7ba4204cf1e0a7627f82509a5b07d', 'survey_licence': 'Apache-2.0',
                  'survey_files': None}],
     # The model code is the repository's own remote-code module (loaded with trust_remote_code).
     'code': {'host': 'hf', 'repo': 'MannasAI/MANAS-2', 'licence_file': 'LICENSE', 'code_files': ['model.py'],
              'survey_revision': 'c61906f43cf7ba4204cf1e0a7627f82509a5b07d', 'survey_licence': 'Apache-2.0'},
     'data': {'state': 'per_source', 'by': 'paper', 'confirm': ('weights_readme', [r'TUH EEG', r'I-CARE'])},
     'exposure': 'unknown'},
    {'id': 'nomad-eeg-large', 'name': 'NOMAD-EEG-Large', 'survey_row': 4, 'signal': ['human_scalp_eeg'],
     'survey_tokens': ['AbdulkaderHelwan/DecisionEEG-1', 'v1.0', 'backbone_large_ema.pt', '6d4a002d',
                       'Apache-2.0 (DecisionEEG-1 LICENSE)'],
     'source_tokens': ['https://github.com/AbdulkaderHelwan/DecisionEEG-1', 'https://github.com/AbdulkaderHelwan/NOMAD-EEG'],
     'paper': None, 'aliases': ['NOMAD-EEG', 'DecisionEEG-1'],
     'weights': [{'host': 'gh_release', 'repo': 'AbdulkaderHelwan/DecisionEEG-1', 'tag': 'v1.0',
                  'survey_revision': 'v1.0', 'survey_licence': 'Apache-2.0',
                  'survey_files': ['backbone_large_ema.pt']}],
     'code': {'host': 'gh', 'repo': 'AbdulkaderHelwan/DecisionEEG-1', 'licence_file': 'LICENSE',
              'survey_revision': '6d4a002d', 'survey_licence': 'Apache-2.0',
              # The README says installing the repository installs the base NOMAD-EEG code; recorded as captured.
              'depends_on': {'repo': 'AbdulkaderHelwan/NOMAD-EEG', 'licence_file': 'LICENSE',
                             'named_by': r'installs NOMAD-EEG'}},
     'data': {'state': 'per_source', 'by': 'project_page',
              'confirm': ('code_readme', [r'TUSZ, TUAB, TUEV, TUEP, CHB-MIT, SEED-V', r'not yet described'])}},
    {'id': 'brain-of', 'name': 'Brain-OF', 'survey_row': 5,
     'signal': ['human_scalp_eeg', 'human_fmri', 'human_meg'],
     'survey_tokens': ['han-ning/Brain-OF-Base', '4ad20e72', 'Brain-OF-Large', '09001ef3', 'HanningGuo/BrainOF',
                       '4b6f4e11', 'Code Apache-2.0', 'CC BY-NC 4.0'],
     'source_tokens': ['https://huggingface.co/han-ning/Brain-OF-Base/tree/4ad20e7259e80e01bb921a1d4bc3ed035fa17e5e',
                       'https://huggingface.co/han-ning/Brain-OF-Large/tree/09001ef3bdcd64b138419db62bacb2ded914155b'],
     'paper': '2602.23410', 'aliases': ['Brain-OF Base', 'Brain-OF Large', 'BrainOF'],
     'weights': [{'host': 'hf', 'repo': 'han-ning/Brain-OF-Base', 'alias': 'Brain-OF Base',
                  'survey_revision': '4ad20e7259e80e01bb921a1d4bc3ed035fa17e5e', 'survey_licence': 'CC BY-NC 4.0',
                  'survey_files': None},
                 {'host': 'hf', 'repo': 'han-ning/Brain-OF-Large', 'alias': 'Brain-OF Large',
                  'survey_revision': '09001ef3bdcd64b138419db62bacb2ded914155b', 'survey_licence': 'CC BY-NC 4.0',
                  'survey_files': None}],
     'code': {'host': 'gh', 'repo': 'HanningGuo/BrainOF', 'licence_file': 'LICENSE',
              'survey_revision': '4b6f4e11', 'survey_licence': 'Apache-2.0'},
     'data': {'state': 'per_source', 'by': 'paper', 'confirm': ('weights_readme', [r'37 public datasets'])}},
    {'id': 'mendr', 'name': 'MENDR', 'survey_row': 6, 'signal': ['human_scalp_eeg'],
     'survey_tokens': ['MatthewChen37/MENDR-', 'a2b0599b442b647f991ec43f0ff5458261b81345', 'encoder_ep29.pth',
                       '17be5e44', '6470d48b', 'MIT / MIT'],
     'source_tokens': ['https://huggingface.co/MatthewChen37/MENDR-Manifold-Embedded-Neural-Data-Representations/tree/'
                       'a2b0599b442b647f991ec43f0ff5458261b81345',
                       'https://github.com/MatthewChen37/MENDR-Manifold-Embedded-Neural-Data-Representations'],
     'paper': None, 'aliases': ['Manifold-Embedded Neural Data Representations'],
     'title_from': ('weights_readme', r'\*\*"([^"\n]+)"\*\*'),
     'weights': [{'host': 'hf', 'repo': 'MatthewChen37/MENDR-Manifold-Embedded-Neural-Data-Representations',
                  'survey_revision': 'a2b0599b442b647f991ec43f0ff5458261b81345', 'survey_licence': 'MIT',
                  # The survey names the pretrained encoder only (the repo also holds fine-tuned task heads).
                  'survey_files': ['encoder_ep29.pth'], 'survey_sha256': {'encoder_ep29.pth': '17be5e44'}}],
     'code': {'host': 'gh', 'repo': 'MatthewChen37/MENDR-Manifold-Embedded-Neural-Data-Representations',
              'licence_file': 'LICENSE', 'survey_revision': '6470d48b', 'survey_licence': 'MIT'},
     'data': {'state': 'per_source', 'by': 'project_page', 'confirm': ('code_readme', [r'TUH EEG Corpus'])}},
    {'id': 'legend', 'name': 'LEGEND', 'survey_row': 7, 'signal': ['human_scalp_eeg'],
     'survey_tokens': ['5gyyyyy/LEGEND', '879d8d4d', 'LEGEND.pt', '5GYYYYY/LEGEND', '2c9c9ef9', 'MIT / MIT'],
     'source_tokens': ['https://huggingface.co/5gyyyyy/LEGEND/tree/879d8d4d5a12332ee1e78b3cefe42f7d46e81c67'],
     'paper': None, 'aliases': [], 'title_from': ('code_readme', r'^# (.+)$'),
     'weights': [{'host': 'hf', 'repo': '5gyyyyy/LEGEND',
                  'survey_revision': '879d8d4d5a12332ee1e78b3cefe42f7d46e81c67', 'survey_licence': 'MIT',
                  'survey_files': ['LEGEND.pt']}],
     'code': {'host': 'gh', 'repo': '5GYYYYY/LEGEND', 'licence_file': 'LICENSE',
              'survey_revision': '2c9c9ef9', 'survey_licence': 'MIT'},
     # The README gives the number of pretraining datasets but not their names (survey: names not found).
     'data': {'state': 'not_found', 'by': 'none', 'confirm': None},
     'exposure': 'unknown'},
    {'id': 'brainpro', 'name': 'BrainPro', 'survey_row': 8, 'signal': ['human_scalp_eeg'],
     'survey_tokens': ['dycs/BrainPro-V1', '660a9c69', 'yi-ding-cs/BrainPro', '16288ada', 'CBCR License 1.0'],
     'source_tokens': ['https://huggingface.co/dycs/BrainPro-V1/tree/660a9c690f986526691d092cd7b8dae690952d05'],
     'paper': '2509.22050', 'aliases': ['BrainPro-base', 'BrainPro-V1'],
     'weights': [{'host': 'hf', 'repo': 'dycs/BrainPro-V1', 'alias': 'BrainPro-base',
                  'survey_revision': '660a9c690f986526691d092cd7b8dae690952d05', 'survey_licence': 'CBCR License 1.0',
                  'survey_files': None}],
     'code': {'host': 'gh', 'repo': 'yi-ding-cs/BrainPro', 'licence_file': 'LICENSE-CBCR',
              'survey_revision': '16288ada', 'survey_licence': 'CBCR License 1.0',
              'extra_files': ['configs/pretraining_data.json']},
     'data': {'state': 'per_source', 'by': 'paper', 'confirm': ('code_file:configs/pretraining_data.json', [r'tuh'])}},
    {'id': 'leaf', 'name': 'LEAF', 'survey_row': 9, 'signal': ['human_scalp_eeg'],
     'survey_tokens': ['Jiang-Muyun/LEAF', 'v1.0', 'leaf-v1.0-pretrain.ckpt', 'leaf-v1.0-instruct-mpnet-base.ckpt',
                       '1e03d69a', 'CBCR License 1.0'],
     'source_tokens': ['https://github.com/Jiang-Muyun/LEAF'],
     'paper': '2509.24302', 'aliases': ['Language-EEG Aligned Foundation Model'],
     'weights': [{'host': 'gh_release', 'repo': 'Jiang-Muyun/LEAF', 'tag': 'v1.0',
                  'survey_revision': 'v1.0', 'survey_licence': 'CBCR License 1.0',
                  'survey_files': ['leaf-v1.0-pretrain.ckpt', 'leaf-v1.0-instruct-mpnet-base.ckpt']}],
     'code': {'host': 'gh', 'repo': 'Jiang-Muyun/LEAF', 'licence_file': 'LICENSE',
              'survey_revision': '1e03d69a', 'survey_licence': 'CBCR License 1.0'},
     # Survey: the pretraining corpus is not enumerated in the documents read.
     'data': {'state': 'not_found', 'by': 'none', 'confirm': None}},
    {'id': 's-cerebro', 'name': 'S-CEReBrO', 'survey_row': 10, 'signal': ['human_scalp_eeg'],
     'survey_tokens': ['PulpBio/S-CEReBrO', '3126060b', 'CC BY-ND 4.0'],
     'source_tokens': ['https://huggingface.co/PulpBio/S-CEReBrO'],
     'paper': '2607.27913', 'aliases': ['CEReBrO'],
     'weights': [{'host': 'hf', 'repo': 'PulpBio/S-CEReBrO', 'survey_revision': '3126060b',
                  'survey_licence': 'CC BY-ND 4.0', 'survey_files': None}],
     # "Code as their repository states" (plan, sitewide 4.6): the survey gives no code repository or revision.
     'code': {'host': 'gh', 'repo': 'pulp-bio/BioFoundation', 'licence_file': 'LICENSE',
              'survey_revision': None, 'survey_licence': None},
     'data': {'state': 'per_source', 'by': 'paper', 'confirm': ('weights_readme', [r'Pre-training data:'])}},
    {'id': 'lumamba', 'name': 'LuMamba', 'survey_row': 10, 'signal': ['human_scalp_eeg'],
     'survey_tokens': ['PulpBio/LuMamba', 'fd3da57e', 'CC BY-ND 4.0'],
     'source_tokens': ['https://huggingface.co/PulpBio/LuMamba'],
     'paper': '2603.19100', 'aliases': ['Latent Unified Mamba'],
     'weights': [{'host': 'hf', 'repo': 'PulpBio/LuMamba', 'survey_revision': 'fd3da57e',
                  'survey_licence': 'CC BY-ND 4.0', 'survey_files': None}],
     'code': {'host': 'gh', 'repo': 'pulp-bio/BioFoundation', 'licence_file': 'LICENSE',
              'survey_revision': None, 'survey_licence': None},
     'data': {'state': 'per_source', 'by': 'paper', 'confirm': ('weights_readme', [r'Pre-training data:'])}},
    {'id': 'panluna', 'name': 'PanLUNA', 'survey_row': 10, 'signal': ['human_scalp_eeg', 'ecg', 'ppg'],
     'survey_tokens': ['PulpBio/PanLUNA', '25d4c3cf', 'CC BY-ND 4.0'],
     'source_tokens': ['https://huggingface.co/PulpBio/PanLUNA'],
     'paper': '2604.04297', 'aliases': [],
     'weights': [{'host': 'hf', 'repo': 'PulpBio/PanLUNA', 'survey_revision': '25d4c3cf',
                  'survey_licence': 'CC BY-ND 4.0', 'survey_files': None}],
     'code': {'host': 'gh', 'repo': 'pulp-bio/BioFoundation', 'licence_file': 'LICENSE',
              'survey_revision': None, 'survey_licence': None},
     'data': {'state': 'per_source', 'by': 'paper', 'confirm': ('weights_readme', [r'Pre-training data:'])}},
]


# ------------------------------------------------------------------------------------------------- helpers
def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def sha256_file(p: Path) -> str:
    return sha256_bytes(p.read_bytes())


def now() -> str:
    return datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


def rel(p: Path) -> str:
    return p.resolve().relative_to(PROJECT).as_posix()


def norm(s: str) -> str:
    return re.sub(r'[^a-z0-9]+', ' ', s.lower()).strip()


class Fail(Exception):
    pass


def require(cond, msg):
    if not cond:
        raise Fail(msg)


# ------------------------------------------------------------------------------------------------- evidence store
class Evidence:
    """Content-addressed bodies plus an index {key: {url, method, status, retrieved_at, sha256, bytes, body}}."""

    def __init__(self, mode: str):
        self.mode = mode          # 'fetch' | 'reuse' | 'offline'
        self.index = json.loads(INDEX.read_text()) if INDEX.exists() else {'schema_version': 'bci-report-model-rows-evidence-v1', 'entries': {}}
        self.used: set[str] = set()
        self.last_arxiv = 0.0

    def _store(self, key, url, method, status, body: bytes, ext):
        sha = sha256_bytes(body)
        BODIES.mkdir(parents=True, exist_ok=True)
        path = BODIES / f'{sha}{ext}'
        if not path.exists():
            path.write_bytes(body)
        self.index['entries'][key] = {'url': url, 'method': method, 'status': status, 'retrieved_at': now(),
                                      'sha256': sha, 'bytes': len(body), 'body': f'bodies/{sha}{ext}'}

    def _cached(self, key):
        e = self.index['entries'].get(key)
        if self.mode == 'offline':
            require(e is not None, f'--from-evidence: no stored body for {key}')
        if e is None or (self.mode == 'fetch' and key not in self.used and not e.get('_this_run')):
            return None
        if self.mode == 'reuse' and e['status'] not in (200, 404):
            return None
        return e

    def get(self, url: str, ext: str = '.txt', accept: str | None = None) -> dict:
        key = url
        e = self._cached(key)
        if e is None:
            if 'export.arxiv.org' in url:
                wait = 3.1 - (time.time() - self.last_arxiv)
                if wait > 0:
                    time.sleep(wait)
            status, body = 0, b''
            for attempt in range(4):
                req = urllib.request.Request(url, headers={'User-Agent': UA, **({'Accept': accept} if accept else {})})
                try:
                    with urllib.request.urlopen(req, timeout=90) as r:
                        status, body = r.status, r.read()
                    break
                except urllib.error.HTTPError as err:
                    status, body = err.code, err.read() or b''
                    if err.code in (404, 410, 401, 403) and not (err.code == 403 and 'api.github.com' in url
                                                                    and b'rate limit' in body):
                        break
                except (urllib.error.URLError, http.client.HTTPException, OSError) as err:
                    status, body = 0, str(err).encode()
                time.sleep(2 + 3 * attempt)
            if 'export.arxiv.org' in url:
                self.last_arxiv = time.time()
            if status == 403 and 'api.github.com' in url and self.index['entries'].get(key, {}).get('status') == 200:
                e = self.index['entries'][key]           # rate-limited: keep the earlier stored body, say so
                e['reused_after_rate_limit'] = True
                e['_this_run'] = True
            else:
                self._store(key, url, 'GET', status, body, ext)
                e = self.index['entries'][key]
                e['_this_run'] = True
        self.used.add(key)
        return e

    def ls_remote(self, repo: str) -> dict:
        url = f'https://github.com/{repo}.git'
        key = f'git ls-remote {url}'
        e = self._cached(key)
        if e is None:
            env = dict(os.environ, GIT_TERMINAL_PROMPT='0')
            try:
                r = subprocess.run(['git', '-c', 'http.lowSpeedLimit=1000', '-c', 'http.lowSpeedTime=30',
                                    'ls-remote', url], capture_output=True, timeout=120, env=env)
                status, body = (200 if r.returncode == 0 else 0), r.stdout if r.returncode == 0 else r.stderr
            except subprocess.TimeoutExpired:
                status, body = 0, b'timeout'
            self._store(key, url, 'git ls-remote', status, body, '.txt')
            e = self.index['entries'][key]
            e['_this_run'] = True
        self.used.add(key)
        return e

    def body(self, e: dict) -> bytes:
        b = (EVIDENCE / e['body']).read_bytes()
        require(sha256_bytes(b) == e['sha256'], f'stored body {e["body"]} no longer matches its hash')
        return b

    def text(self, e: dict) -> str:
        return self.body(e).decode('utf-8', 'replace')

    def json(self, e: dict):
        return json.loads(self.body(e))

    def save(self):
        entries = {k: {kk: vv for kk, vv in v.items() if kk != '_this_run'} for k, v in sorted(self.index['entries'].items())}
        self.index = {'schema_version': 'bci-report-model-rows-evidence-v1', 'entries': entries}
        INDEX.write_text(json.dumps(self.index, indent=1, ensure_ascii=False, sort_keys=True) + '\n')


# ------------------------------------------------------------------------------------------------- licences
def identify_licence(text: str) -> str | None:
    """The licence a licence file states, by its own wording (ordered: custom and CC notices before full texts)."""
    t = ' '.join(text.split())
    if re.search(r'\bCBCR License 1\.0\b', t):
        return 'CBCR License 1.0'
    if re.search(r'Attribution-NonCommercial 4\.0', t) and not re.search(r'NoDerivatives|ShareAlike', t):
        return 'CC BY-NC 4.0'
    if re.search(r'Attribution-NoDerivatives 4\.0', t) and not re.search(r'NonCommercial', t):
        return 'CC BY-ND 4.0'
    if re.search(r'Apache License', t) and re.search(r'Version 2\.0, January 2004', t):
        return 'Apache-2.0'
    if re.match(r'MIT License\b', t) or 'Permission is hereby granted, free of charge' in t:
        return 'MIT'
    return None


def hf_tag(api: dict) -> str | None:
    tag = (api.get('cardData') or {}).get('license')
    if not tag:
        tags = [t.split(':', 1)[1] for t in api.get('tags', []) if t.startswith('license:')]
        tag = tags[0] if tags else None
    return tag


# ------------------------------------------------------------------------------------------------- capture
class Capture:
    def __init__(self, ev: Evidence):
        self.ev = ev
        self.survey_text = SURVEY.read_text()
        self.survey_rows = {}
        for line in self.survey_text.splitlines():
            m = re.match(r'\|\s*(\d+)\s*\|', line)
            if m:
                self.survey_rows.setdefault(int(m.group(1)), line)
        self.d4 = {k: json.loads(p.read_text()) for k, p in D4_INPUTS.items()}
        self.d4_sha = {k: sha256_file(p) for k, p in D4_INPUTS.items()}
        self.d4_titles = self._d4_titles()

    # --- D4
    def _d4_titles(self) -> dict[str, list[str]]:
        led = self.d4['d4_ledger']
        out = {'d4_ledger': sorted({t for e in led['entries'] for t in (e.get('official_title'), e.get('pdf_title')) if t})}
        rev = self.d4['model_evidence_review']
        out['model_evidence_review'] = sorted({f"{o.get('id', '')} {o.get('name', '')} {o.get('title', '')}"
                                               for o in rev['opportunities']})
        ts = set()
        for q in self.d4['d4_title_search']['queries']:
            for n in ((q.get('response') or {}).get('notes') or []):
                t = (n.get('content') or {}).get('title')
                t = t.get('value') if isinstance(t, dict) else t
                if t:
                    ts.add(t)
        out['d4_title_search'] = sorted(ts)
        require(len(out['d4_ledger']) >= 74 and len(led['entries']) == 74, 'the D4 ledger no longer holds 74 entries')
        return out

    def d4_check(self, names: list[str]) -> dict:
        res = {}
        for label, titles in self.d4_titles.items():
            nt = [norm(t) for t in titles]
            hits = []
            for nm in names:
                n = norm(nm)
                if not n:
                    continue
                p = re.compile(r'(?<![a-z0-9])' + re.escape(n) + r'(?![a-z0-9])')
                hits += [titles[i] for i, t in enumerate(nt) if p.search(t) or t == n]
            res[label] = sorted(set(hits))
        return res

    # --- survey rows
    def survey_check(self, m: dict):
        row = self.survey_rows.get(m['survey_row'])
        require(row is not None, f'survey row {m["survey_row"]} not found')
        miss = [t for t in m['survey_tokens'] if t not in row]
        require(not miss, f'{m["id"]}: survey row {m["survey_row"]} lacks {miss} (transcription drift)')
        miss = [t for t in m.get('source_tokens', []) if t not in self.survey_text]
        require(not miss, f'{m["id"]}: survey lacks {miss}')

    # --- parts
    def hf_weights(self, w: dict, checks: list, reasons: list) -> dict:
        repo = w['repo']
        api_e = self.ev.get(f'https://huggingface.co/api/models/{repo}?blobs=true', '.json')
        if api_e['status'] != 200:
            reasons.append(f'weights metadata for {repo} returned HTTP {api_e["status"]}')
            return {'repo': repo, 'host': 'huggingface', 'metadata_sha256': api_e['sha256']}
        api = self.ev.json(api_e)
        rev = api.get('sha')
        sib = {s['rfilename']: s for s in api.get('siblings', [])}
        tag = hf_tag(api)
        tag_l = HF_TAG.get(tag)
        lic_file = next((n for n in ('LICENSE', 'LICENSE.md', 'LICENSE.txt') if n in sib), None)
        file_l, lic_sha, lic_e = None, None, None
        if lic_file:
            lic_e = self.ev.get(f'https://huggingface.co/{repo}/raw/{rev}/{lic_file}')
            if lic_e['status'] == 200:
                file_l, lic_sha = identify_licence(self.ev.text(lic_e)), lic_e['sha256']
        readme_e = self.ev.get(f'https://huggingface.co/{repo}/raw/{rev}/README.md', '.md') if 'README.md' in sib else None
        if tag_l and file_l and tag_l != file_l:
            licence, by = None, None
            reasons.append(f'{repo}: licence tag {tag!r} and licence file ({file_l}) disagree')
        elif tag_l:
            licence, by = tag_l, 'hf_licence_tag'
        else:
            licence, by = file_l, ('repository_licence_file' if file_l else None)
        weight_names = sorted(n for n in sib if n.lower().endswith(WEIGHT_EXT))
        named = w['survey_files'] if w['survey_files'] is not None else [n for n in weight_names if '/' not in n]
        files = []
        for n in named:
            s = sib.get(n)
            if s is None:
                files.append({'name': n, 'size': None, 'sha256': None})
                continue
            files.append({'name': n, 'size': s.get('size'), 'sha256': (s.get('lfs') or {}).get('sha256')})
        out = {'repo': repo, 'host': 'huggingface', 'url': f'https://huggingface.co/{repo}', 'revision': rev,
               'licence_tag': tag, 'licence': licence, 'by': by, 'licence_file': lic_file if file_l else None,
               'licence_sha256': lic_sha if file_l else api_e['sha256'],
               'gated': api.get('gated', False), 'private': api.get('private', False),
               'files': files, 'other_weight_files': len([n for n in weight_names if n not in named]),
               'last_modified': api.get('lastModified'),
               'metadata_url': f'https://huggingface.co/api/models/{repo}?blobs=true',
               'metadata_sha256': api_e['sha256'], 'retrieved_at': api_e['retrieved_at']}
        if 'alias' in w:
            out['alias'] = w['alias']
        if file_l and tag_l is None:
            out['licence_tag_note'] = f'tag {tag!r}; the licence file names the terms'
        # checks against the survey
        checks.append(self._chk(f'weights_revision:{repo}', w['survey_revision'], rev,
                                bool(rev) and rev.startswith(w['survey_revision'])))
        checks.append(self._chk(f'weights_licence:{repo}', w['survey_licence'], licence, licence == w['survey_licence']))
        checks.append(self._chk(f'weights_ungated:{repo}', False, out['gated'], out['gated'] in (False, None)
                                and not out['private'] and not api.get('disabled', False)))
        for f in files:
            checks.append(self._chk(f'weights_file:{repo}/{f["name"]}', 'present', 'present' if f['sha256'] else 'absent',
                                    bool(f['sha256'])))
        for n, prefix in (w.get('survey_sha256') or {}).items():
            got = next((f['sha256'] for f in files if f['name'] == n), None)
            checks.append(self._chk(f'weights_sha256:{repo}/{n}', prefix, got, bool(got) and got.startswith(prefix)))
        self._readme[repo] = readme_e
        return out

    def gh_release_weights(self, w: dict, code_lic: dict, checks: list, reasons: list) -> dict:
        repo, tag = w['repo'], w['tag']
        rel_e = self.ev.get(f'https://api.github.com/repos/{repo}/releases/tags/{tag}', '.json',
                            accept='application/vnd.github+json')
        lsr = self.ev.ls_remote(repo)
        tag_commit = None
        for line in self.ev.text(lsr).splitlines():
            parts = line.split('\t')
            if len(parts) == 2 and parts[1] in (f'refs/tags/{tag}^{{}}', f'refs/tags/{tag}'):
                if tag_commit is None or parts[1].endswith('^{}'):
                    tag_commit = parts[0]
        if rel_e['status'] != 200:
            reasons.append(f'release {repo}@{tag} metadata returned HTTP {rel_e["status"]}')
            return {'repo': repo, 'host': 'github_release', 'release': tag, 'metadata_sha256': rel_e['sha256']}
        rel_j = self.ev.json(rel_e)
        assets = {a['name']: a for a in rel_j.get('assets', [])}
        files = []
        for n in w['survey_files']:
            a = assets.get(n)
            dg = (a or {}).get('digest') or ''
            files.append({'name': n, 'size': a.get('size') if a else None,
                          'sha256': dg.split(':', 1)[1] if dg.startswith('sha256:') else None})
        # The licence file at the tagged commit (the release's own tree), beside the one at the code revision.
        at_tag = None
        if tag_commit:
            t_e = self.ev.get(f'https://raw.githubusercontent.com/{repo}/{tag_commit}/{code_lic["file"]}')
            at_tag = {'commit': tag_commit, 'status': t_e['status'],
                      'same_as_code_revision': t_e['status'] == 200 and t_e['sha256'] == code_lic['sha256'],
                      'sha256': t_e['sha256'] if t_e['status'] == 200 else None}
        out = {'repo': repo, 'host': 'github_release', 'url': rel_j.get('html_url'), 'release': tag,
               'revision': tag_commit, 'licence_tag': None, 'licence': code_lic['licence'],
               'by': 'repository_licence_file', 'licence_file': code_lic['file'], 'licence_sha256': code_lic['sha256'],
               'licence_file_at_release_commit': at_tag, 'gated': False,
               'files': files, 'other_weight_files': len([n for n in assets if n not in w['survey_files']
                                                          and n.lower().endswith(WEIGHT_EXT)]),
               'published_at': rel_j.get('published_at'),
               'metadata_url': f'https://api.github.com/repos/{repo}/releases/tags/{tag}',
               'metadata_sha256': rel_e['sha256'], 'retrieved_at': rel_e['retrieved_at']}
        checks.append(self._chk(f'weights_revision:{repo}@{tag}', tag, rel_j.get('tag_name'),
                                rel_j.get('tag_name') == tag and bool(tag_commit) and not rel_j.get('draft')
                                and not rel_j.get('prerelease')))
        checks.append(self._chk(f'weights_licence:{repo}@{tag}', w['survey_licence'], code_lic['licence'],
                                code_lic['licence'] == w['survey_licence']))
        for f in files:
            checks.append(self._chk(f'weights_file:{repo}@{tag}/{f["name"]}', 'present',
                                    'present' if f['sha256'] else 'absent', bool(f['sha256'])))
        return out

    def code(self, c: dict, hf_weights_parts: dict, checks: list, reasons: list) -> dict:
        repo = c['repo']
        if c['host'] == 'hf':
            w = hf_weights_parts[repo]
            if not w.get('revision'):
                reasons.append(f'no revision captured for {repo}')
                return {'url': f'https://huggingface.co/{repo}', 'host': 'huggingface', 'revision': None}
            api_e = self.ev.get(f'https://huggingface.co/api/models/{repo}?blobs=true', '.json')
            sib = {s['rfilename'] for s in self.ev.json(api_e).get('siblings', [])}
            missing = [f for f in c.get('code_files', []) if f not in sib]
            lic_e = self.ev.get(f'https://huggingface.co/{repo}/raw/{w["revision"]}/{c["licence_file"]}')
            licence = identify_licence(self.ev.text(lic_e)) if lic_e['status'] == 200 else None
            out = {'url': f'https://huggingface.co/{repo}', 'host': 'huggingface', 'revision': w['revision'],
                   'licence': licence, 'by': 'repository_licence_file', 'licence_file': c['licence_file'],
                   'licence_sha256': lic_e['sha256'] if lic_e['status'] == 200 else None,
                   'code_files': sorted(c.get('code_files', [])),
                   'revision_source_sha256': api_e['sha256'], 'retrieved_at': lic_e['retrieved_at']}
            checks.append(self._chk(f'code_files:{repo}', 'present', 'absent' if missing else 'present', not missing))
        else:
            lsr = self.ev.ls_remote(repo)
            head = None
            for line in self.ev.text(lsr).splitlines():
                parts = line.split('\t')
                if len(parts) == 2 and parts[1] == 'HEAD':
                    head = parts[0]
            if lsr['status'] != 200 or not head:
                reasons.append(f'git ls-remote {repo} gave no HEAD')
                return {'url': f'https://github.com/{repo}', 'host': 'github', 'revision': None}
            lic_e = self.ev.get(f'https://raw.githubusercontent.com/{repo}/{head}/{c["licence_file"]}')
            licence = identify_licence(self.ev.text(lic_e)) if lic_e['status'] == 200 else None
            readme_e = self.ev.get(f'https://raw.githubusercontent.com/{repo}/{head}/README.md', '.md')
            self._code_readme = readme_e if readme_e['status'] == 200 else None
            out = {'url': f'https://github.com/{repo}', 'host': 'github', 'revision': head,
                   'licence': licence, 'by': 'repository_licence_file', 'licence_file': c['licence_file'],
                   'licence_sha256': lic_e['sha256'] if lic_e['status'] == 200 else None,
                   'revision_source_sha256': lsr['sha256'], 'retrieved_at': lsr['retrieved_at']}
            for extra in c.get('extra_files', []):
                x = self.ev.get(f'https://raw.githubusercontent.com/{repo}/{head}/{extra}',
                                Path(extra).suffix or '.txt')
                self._code_files[extra] = x if x['status'] == 200 else None
            dep = c.get('depends_on')
            if dep:
                dl = self.ev.ls_remote(dep['repo'])
                dhead = next((ln.split('\t')[0] for ln in self.ev.text(dl).splitlines() if ln.endswith('\tHEAD')), None)
                dlic = self.ev.get(f'https://raw.githubusercontent.com/{dep["repo"]}/{dhead}/{dep["licence_file"]}') \
                    if dhead else None
                named = bool(self._code_readme) and re.search(dep['named_by'], self.ev.text(self._code_readme)) is not None
                out['depends_on'] = {
                    'url': f'https://github.com/{dep["repo"]}', 'revision': dhead,
                    'named_in_readme': named,
                    'licence_file_found': bool(dlic) and dlic['status'] == 200,
                    'licence_file_status': dlic['status'] if dlic else None,
                    'licence': identify_licence(self.ev.text(dlic)) if dlic and dlic['status'] == 200 else None,
                    'evidence_sha256': dlic['sha256'] if dlic else dl['sha256']}
        if c['survey_revision'] is not None:
            checks.append(self._chk(f'code_revision:{repo}', c['survey_revision'], out['revision'],
                                    bool(out['revision']) and out['revision'].startswith(c['survey_revision'])))
        else:
            checks.append(self._chk(f'code_revision:{repo}', None, out['revision'], bool(out['revision']),
                                    note='the survey gives no code revision; recorded as captured'))
        if c['survey_licence'] is not None:
            checks.append(self._chk(f'code_licence:{repo}', c['survey_licence'], out['licence'],
                                    out['licence'] == c['survey_licence']))
        else:
            checks.append(self._chk(f'code_licence:{repo}', None, out['licence'], bool(out['licence']),
                                    note='code terms as the repository states them'))
        return out

    def paper(self, arxiv_id: str, checks: list, reasons: list) -> dict | None:
        url = f'https://export.arxiv.org/api/query?id_list={arxiv_id}'
        e = self.ev.get(url, '.xml')
        if e['status'] != 200:
            reasons.append(f'arXiv export API for {arxiv_id} returned HTTP {e["status"]}')
            return None
        import xml.etree.ElementTree as ET
        ns = {'a': 'http://www.w3.org/2005/Atom'}
        root = ET.fromstring(self.ev.body(e))
        ent = root.find('a:entry', ns)
        abs_id = ent.findtext('a:id', namespaces=ns) if ent is not None else None
        ok = bool(abs_id) and re.search(rf'/abs/{re.escape(arxiv_id)}v\d+$', abs_id or '') is not None
        title = ' '.join((ent.findtext('a:title', namespaces=ns) or '').split()) if ok else None
        checks.append(self._chk(f'paper_record:{arxiv_id}', arxiv_id, (abs_id or '').rsplit('/', 1)[-1] or None, ok))
        if not ok:
            reasons.append(f'arXiv {arxiv_id} not found through the export API')
            return None
        return {'kind': 'paper', 'url': f'https://arxiv.org/abs/{arxiv_id}', 'version': 'v' + abs_id.rsplit('v', 1)[-1],
                'title': title, 'fetched': url, 'retrieved_at': e['retrieved_at'], 'sha256': e['sha256'],
                '_body': self.ev.text(e)}

    @staticmethod
    def _chk(name, survey, captured, ok, note=None):
        c = {'check': name, 'survey': survey, 'captured': captured, 'ok': bool(ok)}
        if note:
            c['note'] = note
        return c

    # --- one model
    def model(self, m: dict) -> tuple[dict, list[str]]:
        self.survey_check(m)
        self._readme: dict[str, dict | None] = {}
        self._code_readme = None
        self._code_files: dict[str, dict | None] = {}
        checks, reasons = [], []
        # code first for GitHub-release weights (their terms are the repository's licence file)
        hf_parts = {}
        weights = []
        for w in m['weights']:
            if w['host'] == 'hf':
                part = self.hf_weights(w, checks, reasons)
                hf_parts[w['repo']] = part
                weights.append(part)
        code = self.code(m['code'], hf_parts, checks, reasons)
        for w in m['weights']:
            if w['host'] == 'gh_release':
                require(w['repo'] == m['code']['repo'], f'{m["id"]}: release weights outside the code repository')
                weights.append(self.gh_release_weights(
                    w, {'licence': code.get('licence'), 'file': m['code']['licence_file'],
                        'sha256': code.get('licence_sha256')}, checks, reasons))
        paper = self.paper(m['paper'], checks, reasons) if m['paper'] else None

        # identity links: the weights card names the code repository, or the code README names the weights repository
        bodies = []
        w_readmes = [self._readme.get(w['repo']) for w in m['weights'] if w['host'] == 'hf']
        w_texts = [self.ev.text(e) for e in w_readmes if e and e['status'] == 200]
        c_text = self.ev.text(self._code_readme) if self._code_readme else ''
        code_repo, hf_repos = m['code']['repo'], [w['repo'] for w in m['weights'] if w['host'] == 'hf']
        if m['code']['host'] == 'hf' or all(w['host'] == 'gh_release' for w in m['weights']):
            card_names_code = code_names_weights = True          # one repository holds both
        else:
            card_names_code = any(re.search(re.escape(f'github.com/{code_repo}'), t, re.I) for t in w_texts) or any(
                re.search(re.escape(f'github.com/{code_repo}'), self.ev.text(self.ev.get(
                    f'https://huggingface.co/{r}/raw/{hf_parts[r]["revision"]}/LICENSE')), re.I)
                for r in hf_repos if hf_parts[r].get('licence_file') == 'LICENSE')
            code_names_weights = bool(c_text) and all(re.search(re.escape(f'huggingface.co/{r}'), c_text, re.I)
                                                      for r in hf_repos)
        checks.append(self._chk('identity_link:weights_and_code', 'linked',
                                'linked' if (card_names_code or code_names_weights) else 'not linked',
                                card_names_code or code_names_weights))
        paper_named_by = []
        if paper:
            if any(m['paper'] in t for t in w_texts):
                paper_named_by.append('weights_card')
            if m['paper'] in c_text:
                paper_named_by.append('code_readme')
            checks.append(self._chk('identity_link:paper', 'named by the weights card or the code README',
                                    paper_named_by or None, bool(paper_named_by)))
        bodies += w_texts + ([c_text] if c_text else []) + ([paper.pop('_body')] if paper else [])

        # record: the paper when one is named, else the weights page (or the release page); without a paper, the
        # work's title as its card or README heading states it (read from the body, for the D4 check)
        w0 = weights[0]
        work_title = None
        if m.get('title_from'):
            where, pat = m['title_from']
            src = next((x for x in w_readmes if x and x['status'] == 200), None) if where == 'weights_readme' \
                else self._code_readme
            hit = re.search(pat, self.ev.text(src), re.M) if src else None
            work_title = ' '.join(hit.group(1).split()) if hit else None
            checks.append(self._chk('work_title_read', 'read', 'read' if work_title else 'not found', bool(work_title)))
        if paper:
            record = paper
        else:
            record = {'kind': 'weights_page' if w0.get('host') == 'huggingface' else 'release_page',
                      'url': w0.get('url'), 'fetched': w0.get('metadata_url'),
                      'retrieved_at': w0.get('retrieved_at'), 'sha256': w0.get('metadata_sha256')}
            if work_title:
                record['title'] = work_title

        # data terms
        dspec = m['data']
        data = {'state': dspec['state'], 'by': dspec['by'], 'source': None, 'confirmed_in': None}
        if dspec['state'] != 'not_found':
            data['source'] = record['url'] if dspec['by'] == 'paper' else code.get('url')
            where, pats = dspec['confirm']
            e = None
            if where == 'weights_readme':
                e = next((x for x in w_readmes if x and x['status'] == 200), None)
            elif where == 'code_readme':
                e = self._code_readme
            elif where.startswith('code_file:'):
                e = self._code_files.get(where.split(':', 1)[1])
            if e is not None and all(re.search(p, self.ev.text(e), re.I) for p in pats):
                data['confirmed_in'] = {'url': e['url'], 'sha256': e['sha256'],
                                        'statement': 'names the pretraining sources'}
            checks.append(self._chk('data_sources_named', 'named', 'named' if data['confirmed_in'] else 'not found',
                                    True, note='recorded, not a gate'))

        # D4: every name, alias, repository name and paper title against the ledger and the pinned review
        names = [m['name'], *m['aliases'], *[r.split('/', 1)[1] for r in hf_repos],
                 *[w['repo'].split('/', 1)[1] for w in m['weights'] if w['host'] == 'gh_release'],
                 code_repo.split('/', 1)[1]]
        if paper and paper.get('title'):
            names.append(paper['title'])
        if work_title:
            names.append(work_title)
        names = list(dict.fromkeys(names))
        hits = self.d4_check(names)
        venue = sum(1 for t in bodies for _ in VENUE_REFS.finditer(t))
        matched = bool(hits['d4_ledger'])
        d4 = {'ledger_sha256': self.d4_sha['d4_ledger'], 'matched': matched, 'names_checked': names,
              'also_checked': [{'label': k, 'sha256': self.d4_sha[k], 'matched': bool(hits[k])}
                               for k in ('model_evidence_review', 'd4_title_search')],
              'venue_phrases_in_captured_bodies': venue}
        checks.append(self._chk('d4_no_match', 'no match', 'match' if any(hits.values()) else 'no match',
                                not any(hits.values())))
        checks.append(self._chk('no_venue_phrase_in_cards_readmes_or_paper_record', 0, venue, venue == 0))

        rec = {'id': m['id'], 'name': m['name'], 'survey_row': m['survey_row'], 'model_kind': 'foundation_model',
               'signal': m['signal'], 'aliases': m['aliases'], 'record': record, 'code': code,
               'weights': weights[0], 'weights_more': weights[1:], 'data': data}
        if m.get('exposure'):
            rec['exposure'] = m['exposure']
        rec['d4'] = d4
        rec['links'] = {'weights_card_names_code': card_names_code, 'code_readme_names_weights': code_names_weights,
                        'paper_named_by': paper_named_by}
        rec['checks'] = checks
        reasons += [f'{c["check"]}: survey {c["survey"]!r}, captured {c["captured"]!r}' for c in checks if not c['ok']]
        return rec, reasons


def build(mode: str) -> tuple[dict, Evidence]:
    ev = Evidence(mode)
    cap = Capture(ev)
    kept, excluded = [], []
    for m in MODELS:
        rec, reasons = cap.model(m)
        if reasons:
            excluded.append({'id': rec['id'], 'name': rec['name'], 'survey_row': rec['survey_row'],
                             'reasons': reasons, 'capture': rec})
        else:
            kept.append(rec)
    if mode != 'offline':
        ev.save()
    # the capture's own time: the latest retrieval it rests on
    times = [ev.index['entries'][k]['retrieved_at'] for k in ev.used]
    out = {
        'schema_version': 'bci-report-model-rows-capture-v1',
        'release': D,
        'purpose': ('Public metadata re-read for the survey model rows the 20261106 open register may add at step 2 '
                    '(terms recorded): official record, code revision and licence file, weights revision, licence '
                    'and file listing, data terms, and a check of every name against the D4 ledger. Metadata only: '
                    'no weight file was downloaded; no login, form or account was used.'),
        'captured_at': max(times),
        'rule': ('A model is kept only when every captured revision, licence and named file matches the survey, the '
                 'weights are ungated, and no name, alias, repository name or paper title matches the D4 ledger, the '
                 'pinned model-evidence review or the ledger\'s title search; otherwise it is listed under excluded '
                 'with its reasons.'),
        'inputs': [
            {'label': 'survey', 'path': rel(SURVEY), 'sha256': sha256_file(SURVEY), 'rows': [3, 4, 5, 6, 7, 8, 9, 10]},
            *[{'label': k, 'sha256': cap.d4_sha[k]} for k in D4_INPUTS],
        ],
        'evidence': {'index': rel(INDEX), 'index_entries': len(ev.used),
                     'note': 'every fetched body, content-addressed by SHA-256 (gitignored)'},
        'counts': {'surveyed': len(MODELS), 'kept': len(kept), 'excluded': len(excluded)},
        'models': kept,
        'excluded': excluded,
    }
    return out, ev


def scan(out: dict):
    """No private path, host or user token, and no venue word, anywhere in the capture."""
    text = json.dumps(out, ensure_ascii=False)
    hits = sorted({x.group(0) for x in OUTPUT_REFUSED.finditer(text)})
    sys.path.insert(0, str(PROJECT / 'pipeline/publication'))
    try:
        from ssvep_followups import blocks_cca  # the shared refused-text rule (private tokens, the commenter, 55 %)
        hits += sorted({x.group(0) for x in blocks_cca.REFUSED_TEXT.finditer(text)})
    finally:
        sys.path.pop(0)
    require(not hits, f'refused text in the capture: {hits}')


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    g = ap.add_mutually_exclusive_group()
    g.add_argument('--reuse', action='store_true', help='fetch only what the evidence index lacks')
    g.add_argument('--from-evidence', action='store_true', help='rebuild from stored bodies, no network')
    g.add_argument('--check', action='store_true', help='rebuild from stored bodies and compare with the written file')
    a = ap.parse_args()
    mode = 'offline' if (a.from_evidence or a.check) else ('reuse' if a.reuse else 'fetch')
    out, _ = build(mode)
    scan(out)
    text = json.dumps(out, indent=1, ensure_ascii=False) + '\n'
    if a.check:
        same = OUT.exists() and OUT.read_text() == text
        print(f'{rel(OUT)}: {"matches the stored evidence" if same else "DIFFERS from a rebuild from the stored evidence"}')
        sys.exit(0 if same else 1)
    OUT.write_text(text)
    print(f'wrote {rel(OUT)}  sha256 {sha256_bytes(text.encode())}')
    print(f'kept {out["counts"]["kept"]}: {[r["id"] for r in out["models"]]}')
    for x in out['excluded']:
        print(f'excluded {x["id"]}: {x["reasons"]}')


if __name__ == '__main__':
    try:
        main()
    except Fail as e:
        print(f'capture_model_rows: {e}', file=sys.stderr)
        sys.exit(2)
