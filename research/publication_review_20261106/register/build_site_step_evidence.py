"""Build the step-evidence census of the 20261106 register round: ASEEG, the dataset row this round adds as this site's
row; eldBETA's row, which its cohort result publishes (it supersedes the 20261020 census's entry); the model rows this
round scores or records (LaBraM at Scale, Signal-JEPA and EEGSimpleConv while their study is served, NSP while it is
released); and the dataset rows the further checkpoints' pretraining lists name.

    python3 research/publication_review_20261106/register/build_site_step_evidence.py          # write the census
    python3 research/publication_review_20261106/register/build_site_step_evidence.py --check  # rebuild and compare

It follows the 20261028 census (A3), which follows the 20261020 one (A5): every item is pass, gap or not-applicable with
the file and field it rests on, and every value recorded is read here from that field, never typed. The census only
reads; the register's site-row exporter (site/scripts/export-site-register-rows.mjs) re-reads every value against the
live files at the freeze, and export_open_register.py builds the external model rows from it.

Sources: the round's payloads (served), the consent record of this round (research/publication_review_20261106/
evidence/consent-statements.json), the owner decisions' neutral copy, and the records the payloads pin (research files,
cited by record hash once served).
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import re
import sys
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(PROJECT / 'pipeline/publication'))
import nsp_guard  # noqa: E402

D = '20261106'
OUT = PROJECT / f'research/publication_review_{D}/register/site-step-evidence-{D}.json'
A5 = 'research/publication_review_20261020/notes/site-step-evidence.json'
A3 = 'research/publication_review_20261028/register/site-step-evidence-20261028.json'

ASG = 'site/src/data/clinical-aseeg-update.json'
EBC = 'site/src/data/eldbeta-cohort-update.json'
FC = 'site/src/data/foundation-checkpoints-update.json'
SJX = 'site/src/data/signal-jepa-eegsimpleconv-update.json'
NSPX = 'site/src/data/nsp-components-update.json'
A2 = f'research/publication_review_{D}/evidence/consent-statements.json'
OWNER = f'research/publication_review_{D}/owner-decisions.json'
REL = 'site/src/data/releases.ts'
E7 = 'research/site_round_20261105/experiments/e7-aseeg/evidence/aseeg-rights-ethics-consent.json'
SJ_AUDIT = 'research/site_round_20261105/experiments/signaljepa-eegsimpleconv/audit.json'
E4_INPUTS = 'research/site_round_20261105/experiments/e4-new-checkpoints/inputs.json'
NSP_CODE = 'research/nsp_mechanism_20261026/evidence/NSP代码资源清单.json'

ITEM_STEP = {'host_record': 1, 'licence_as_stated': 1, 'files_opened': 2, 'rights_reviewed': 3, 'derivation': 3,
             'original_terms': 3, 'consent_ethics': 3, 'pinned_version': 3, 'fixed_protocol_baseline': 4,
             'chance_stated': 4, 'share_above_chance': 4, 'result_or_hold_on_page': 4, 'comparable_on_protocol_page': 5}
ANCHOR = {1: 'host_record', 2: 'files_opened', 3: 'original_terms', 4: 'fixed_protocol_baseline',
          5: 'comparable_on_protocol_page'}
MODEL_ITEM_STEP = {'official_record': 1, 'code_terms': 2, 'weights_terms': 2, 'data_terms': 2, 'file_listing': 2,
                   'files_checked': 3, 'scored_here': 4, 'in_matrix': 5}
MODEL_ANCHOR = {1: 'official_record', 2: 'weights_terms', 3: 'files_checked', 4: 'scored_here', 5: 'in_matrix'}
PRIVATE = re.compile(r'/(?:Users|home|Volumes|mnt|root|private)/|\btrx50\b|\btrx\b|\bGal4\b|BCI_Arena|\btwu\b|workstation', re.I)
# The core datasets' census ids (A5) by the protocol their pretraining-exposure flag names.
CORE_SOURCE = {'mi-rest': 'site-ds003810', 'idle': 'site-ds005342', 'arithmetic-rest': 'site-eegmat',
               'p300-target': 'site-ds006593', 'semantic-target': 'site-tmnred', 'beta-8ch': 'site-beta',
               'beta-4ch': 'site-beta', 'sleep-scalp': 'site-eesm19'}

_json: dict[str, object] = {}


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def read_json(f: str):
    if f not in _json:
        _json[f] = json.loads((PROJECT / f).read_text())
    return _json[f]


def served(f: str) -> bool:
    return (PROJECT / f).exists()


def select(root, selector: str):
    """The census's selector grammar (A5): dotted keys, [key=value] filters, [n] indices."""
    cur = root
    for m in re.finditer(r'([^.\[\]]+)|\[([^\]]+)\]', selector):
        if cur is None:
            return None
        if m.group(1) is not None:
            cur = cur.get(m.group(1)) if isinstance(cur, dict) else None
            continue
        inner = m.group(2)
        if inner.isdigit():
            cur = cur[int(inner)] if isinstance(cur, list) and int(inner) < len(cur) else None
            continue
        k, eq, v = inner.partition('=')
        if not eq:
            return None
        cur = next((x for x in cur if isinstance(x, dict) and str(x.get(k)) == v), None) if isinstance(cur, list) else None
    return cur


def src(file: str, field: str, value: bool = True) -> dict:
    """One source, its value read from the file (value=False: the field is only required to be there)."""
    out = {'file': file, 'field': field, 'served': file.startswith('site/')}
    if file.endswith('.ts'):
        m = re.match(r'^holds\[id=([^\]]+)\]$', field)
        if not m or f"id: '{m.group(1)}'" not in (PROJECT / file).read_text():
            raise ValueError(f'{file}: no hold {field}')
        return out
    v = select(read_json(file), field)
    if v is None:
        raise ValueError(f'{file}#{field}: not in the file')
    if value:
        out['value'] = v
    return out


def item(name: str, state: str, sources: list[dict], note: str | None = None, **extra) -> dict:
    it = {'item': name, 'state': state}
    it.update(extra)
    it['sources'] = sources
    if note:
        it['note'] = note
    return it


def level_of(steps: dict, anchor: dict) -> tuple[int, int]:
    passed = lambda k: any(i['item'] == anchor[k] and i['state'] == 'pass' for i in steps.get(str(k), []))
    plan = max([k for k in range(1, 6) if passed(k)], default=0)
    contiguous = 0
    for k in range(1, 6):
        if not passed(k):
            break
        contiguous = k
    return plan, contiguous


def gap_list(steps: dict, defs: dict, level: int, which: str) -> list[dict]:
    out = []
    for k in sorted(steps, key=int):
        for it in steps[k]:
            if it['state'] != 'gap':
                continue
            if (which == 'gaps' and int(k) <= level) or (which == 'next' and int(k) == level + 1):
                g = {'step': int(k), 'item': it['item'], 'label_en': defs[it['item']]['label_en'],
                     'label_zh': defs[it['item']]['label_zh']}
                if it.get('note'):
                    g['note'] = it['note']
                if g not in out:
                    out.append(g)
    return out


def reread(it: dict) -> dict:
    """An item carried from an earlier census, every value it records read again from its file."""
    out = dict(it)
    out['sources'] = [src(s['file'], s['field'], 'value' in s) if not s['file'].endswith('.ts') else s for s in it['sources']]
    for a, b in zip(it['sources'], out['sources']):
        if 'value' in a and a['value'] != b.get('value'):
            raise ValueError(f'{a["file"]}#{a["field"]}: changed since the earlier census')
    return out


# ------------------------------------------------------------------------------------------- dataset rows
def dataset_sources(defs: dict) -> list[dict]:
    a5 = json.loads((PROJECT / A5).read_text())
    asg, ebc = read_json(ASG), read_json(EBC)
    owner = 'decisions.{}'
    rows = []

    # ASEEG (owner decision D52): a section of its own on clinical-groups, a register row as IESSEEG has, no dataset page.
    k = 'aseeg'
    sec = asg['placement']['section']
    rows.append({
        'id': f'site-{k}',
        'name': asg['rights']['name'],
        'census_group': 'clinical_sections',
        'site': {'page': None, 'status': 'published at freeze', 'register_status': 'published',
                 'section_at_freeze': f'{asg["placement"]["page"]}#{sec}',
                 'no_dataset_page': 'Owner decision D52: a section on clinical-groups, no dataset page and no count growth.'},
        'identity': {'record': asg['dataset']['url']},
        'steps': {
            '1': [item('host_record', 'pass', [src(ASG, 'dataset.url'), src(ASG, 'dataset.record'),
                                               src(A2, f'sources.{k}.licence.data.capture_sha256')]),
                  item('licence_as_stated', 'pass', [src(ASG, 'rights.license'), src(A2, f'sources.{k}.licence.data.record_field')])],
            '2': [item('files_opened', 'pass', [src(ASG, 'dataset.files'), src(ASG, 'audit.status')],
                       'Both released archives matched their hashes and were read; an independent program re-derived every '
                       'feature from the raw files.')],
            '3': [item('rights_reviewed', 'pass', [src(OWNER, owner.format('D52')), src(ASG, 'rights.reviewedAt')]),
                  item('derivation', 'pass', [src(ASG, 'rights.version'), src(ASG, 'dataset.redistributed')],
                       'The authors\' Zenodo deposit, read as released; nothing is redistributed.'),
                  item('original_terms', 'pass', [src(A2, f'sources.{k}.licence.data.value'),
                                                  src(A2, f'sources.{k}.licence.data.quote')],
                       'The Zenodo record\'s licence field and the data descriptor\'s data-availability statement agree.'),
                  item('consent_ethics', 'pass', [src(A2, f'sources.{k}.consent_quote'), src(A2, f'sources.{k}.ethics_quote'),
                                                  src(A2, f'sources.{k}.capture_sha256')],
                       'Informed consent for the recording and for sharing de-identified data, and an ethics code, quoted '
                       'from the data descriptor.', parts={'consent': 'pass', 'ethics': 'pass'}),
                  item('pinned_version', 'pass', [src(ASG, 'dataset.version'), src(A2, f'sources.{k}.pinned_version')])],
            '4': [item('fixed_protocol_baseline', 'pass', [src(ASG, 'provenance.manifest_sha256'), src(ASG, 'split')],
                       'Fixed arms on stratified participant folds, averaged over ten split seeds, independently audited.'),
                  item('chance_stated', 'pass', [src(ASG, 'chance_level')]),
                  item('share_above_chance', 'gap', [],
                       'Not computed: no export carries a count of participants above chance (owner default D12).'),
                  item('result_or_hold_on_page', 'gap', [], 'The section is read from the live site at the freeze.')],
            '5': [item('comparable_on_protocol_page', 'gap', [], 'A section outside the core matrix and every leaderboard.')],
        },
    })

    # eldBETA (owner decisions D38, D53): every published participant scored; the one-person hold closes. Steps 1 and 3
    # are the 20261020 census's items, re-read; files opened, the baseline, chance and the share come from the cohort file.
    old = next(s for s in a5['sources'] if s['id'] == 'site-eldbeta')
    keep = {k: [reread(it) for it in its] for k, its in old['steps'].items() if k in ('1', '3')}
    rows.append({
        'id': 'site-eldbeta',
        'name': old['name'],
        'census_group': old['census_group'],
        'supersedes': {'file': A5, 'id': 'site-eldbeta'},
        'site': {'page': None, 'status': 'published at freeze', 'register_status': 'published',
                 'case': f'{ebc["placement"]["page"]}#{ebc["placement"]["section"]}'},
        'identity': old['identity'],
        'corpus_mentions': old.get('corpus_mentions', []),
        'steps': {
            '1': keep['1'],
            '2': [item('files_opened', 'pass', [src(EBC, 'intake.archives'), src(EBC, 'intake.trials_64ch'),
                                                src(EBC, 'cohort.participants_scored')],
                       'Every participant\'s archive matched its MD5 and was read in its original format; every trial '
                       'passed the file checks.')],
            '3': keep['3'],
            '4': [item('fixed_protocol_baseline', 'pass', [src(EBC, 'provenance.manifest_sha256'), src(EBC, 'method.training_free')],
                       'Training-free CCA and filter-bank CCA on every participant, independently audited.'),
                  item('chance_stated', 'pass', [src(EBC, 'result.chance_pct'), src(EBC, 'result.chance_basis')]),
                  item('share_above_chance', 'pass', [src(EBC, 'secondary.people_at_or_above_threshold'),
                                                      src(EBC, 'secondary.audited')],
                       'Both person counts print for the cohort of 100, recounted by the independent audit (owner '
                       'decision D53).'),
                  item('result_or_hold_on_page', 'gap', [], 'The section and the closed hold are read from the live site at the freeze.')],
            '5': [item('comparable_on_protocol_page', 'gap', [], 'Different cohort, candidate set and windows from BETA; no protocol page.')],
        },
    })
    if not (ebc['cohort']['participants_scored'] == ebc['cohort']['participants_published'] and ebc['secondary']['audited'] is True
            and ebc['supersedes']['hold_closed'] == 'eldbeta-one-participant-score'):
        raise ValueError(f'{EBC}: the cohort is no longer complete, audited and closing the one-person hold')

    for r in rows:
        for k, its in r['steps'].items():
            for it in its:
                if ITEM_STEP[it['item']] != int(k):
                    raise ValueError(f'{r["id"]}: {it["item"]} is not a step-{k} item')
        # Level before the freeze reads the page; at the freeze the section (and eldBETA's closed hold) passes step 4's
        # page item, which the site-row exporter sets from the live site.
        plan, contiguous = level_of(r['steps'], ANCHOR)
        r['level'] = plan
        r['level_name'] = {'en': {4: 'Run'}[plan], 'zh': {4: '已运行'}[plan]}
        r['level_contiguous'] = contiguous
        r['level_recommended'] = plan
        r['gaps'] = gap_list(r['steps'], defs, plan, 'gaps')
        r['next_step_gaps'] = gap_list(r['steps'], defs, plan, 'next')
        r['open_above_level'] = ['comparable_on_protocol_page']
        at = json.loads(json.dumps(r['steps']))
        for it in at['4']:
            if it['item'] == 'result_or_hold_on_page':
                it['state'] = 'pass'
        r['at_freeze'] = {'level': plan, 'level_contiguous': contiguous, 'gaps': gap_list(at, defs, plan, 'gaps'),
                          'basis': 'items whose at_freeze state the page packages of this release change'}
    return rows


# --------------------------------------------------------------------------------------------- model rows
def model_entries() -> list[dict]:
    fc = read_json(FC)
    defs = {
        'official_record': ('official record', '官方记录'), 'code_terms': ('code licence', '代码许可'),
        'weights_terms': ('weights licence', '权重许可'), 'data_terms': ('data terms', '数据条款'),
        'file_listing': ('file listing', '文件列表'), 'files_checked': ('files checked', '文件核验'),
        'scored_here': ('scored here', '本站评分'), 'in_matrix': ('core matrix', '核心矩阵'),
    }
    rows = []
    # LaBraM at Scale (owner decisions D37, D47): every checkpoint scored, Quark-G's included; the authors' terms.
    las = [m for m in fc['models'] if m.get('family') == 'labram-at-scale']
    r = fc['rights']['labram_at_scale']
    if not (r['code'] == r['weights'] == 'MIT' and fc['rights']['weights_distributed'] is False and las
            and fc['quark_giant']['model']['checkpoint']['licence'] == 'MIT'):
        raise ValueError(f'{FC}: LaBraM at Scale is no longer MIT code and weights, undistributed')
    rows.append({'key': 'labram-at-scale', 'row': 'r-model-labram-at-scale', 'name': 'LaBraM at Scale',
                 'cases': [f'{fc["placement"]["topic"]}#{fc["placement"]["topic_anchor"]}']
                          + [f'{m["page"]}#{m["anchor"]}' for m in fc['placement']['methods'] if m['page'] == '/methods/labram/'],
                 'steps': {
        '1': [item('official_record', 'pass', [src(FC, 'rights.labram_at_scale.paper'), src(FC, 'rights.labram_at_scale.weights_repository')])],
        '2': [item('code_terms', 'pass', [src(FC, 'rights.labram_at_scale.code'), src(FC, 'rights.labram_at_scale.licence_sha256')]),
              item('weights_terms', 'pass', [src(FC, 'rights.labram_at_scale.weights'), src(FC, 'rights.labram_at_scale.access')]),
              item('data_terms', 'pass', [src(FC, 'exposure.source')],
                   'The pretraining lists of the three collections, as the authors\' manifest gives them; each source has its own terms.'),
              item('file_listing', 'pass', [src(FC, f'models[id={m["id"]}].checkpoint.file') for m in las]
                   + [src(FC, 'quark_giant.model.checkpoint.file')])],
        '3': [item('files_checked', 'pass', [src(FC, f'models[id={m["id"]}].checkpoint.sha256') for m in las]
                   + [src(FC, 'quark_giant.model.checkpoint.sha256'), src(E4_INPUTS, 'experiment', value=False)],
                   'Every checkpoint matched its SHA-256 before it was loaded.')],
        '4': [item('scored_here', 'pass', [src(FC, 'cells', value=False), src(FC, 'quark_giant.cells', value=False)])],
        '5': [item('in_matrix', 'gap', [], 'Beside the core matrix, outside it.')],
    }})
    if served(SJX):
        sj = read_json(SJX)
        cases = [f'{p}#{sj["placement"]["anchor"]}' for p in sj['placement']['pages']]
        rows.append({'key': 'signal-jepa', 'row': 'r-model-signal-jepa', 'name': 'Signal-JEPA', 'cases': cases, 'steps': {
            '1': [item('official_record', 'pass', [src(SJX, 'models.signal_jepa.paper'), src(SJX, 'models.signal_jepa.model_card')])],
            '2': [item('code_terms', 'pass', [src(SJX, 'models.signal_jepa.code_licence'), src(SJX, 'models.signal_jepa.code_basis')]),
                  item('weights_terms', 'pass', [src(SJX, 'models.signal_jepa.weights_licence'),
                                                 src(SJX, 'models.signal_jepa.weights_licence_basis')]),
                  item('data_terms', 'gap', [src(SJX, 'models.signal_jepa.pretraining_data_terms')],
                       'The pretraining dataset is named; its terms were not checked.'),
                  item('file_listing', 'pass', [src(SJX, 'models.signal_jepa.checkpoint.file'), src(SJX, 'models.signal_jepa.checkpoint.revision')])],
            '3': [item('files_checked', 'pass', [src(SJX, 'models.signal_jepa.checkpoint.sha256'), src(SJ_AUDIT, 'verdict')],
                       'The checkpoint matched its SHA-256; the run was independently audited.')],
            '4': [item('scored_here', 'pass', [src(SJX, 'protocols', value=False)])],
            '5': [item('in_matrix', 'gap', [], 'Beside the core matrix on two protocol pages, outside it.')],
        }})
        rows.append({'key': 'eegsimpleconv', 'row': 'r-model-eegsimpleconv', 'name': 'EEGSimpleConv', 'cases': cases, 'steps': {
            '1': [item('official_record', 'pass', [src(SJX, 'models.eegsimpleconv.paper'), src(SJX, 'models.eegsimpleconv.docs')])],
            '2': [item('code_terms', 'pass', [src(SJX, 'models.eegsimpleconv.code_licence'), src(SJX, 'models.eegsimpleconv.code_basis')]),
                  item('weights_terms', 'not-applicable', [src(SJX, 'models.eegsimpleconv.weights_distributed')],
                       'Trained from scratch on each protocol; no pretrained weights.'),
                  item('data_terms', 'pass', [src(SJX, 'rights', value=False)],
                       'Trained on each protocol\'s own dataset, whose terms are on its row.'),
                  item('file_listing', 'not-applicable', [], 'No pretrained weights.')],
            '3': [item('files_checked', 'pass', [src(SJ_AUDIT, 'verdict')],
                       'Trained from scratch: the independently audited run is the file check.')],
            '4': [item('scored_here', 'pass', [src(SJX, 'protocols', value=False)])],
            '5': [item('in_matrix', 'gap', [], 'Beside the core matrix on two protocol pages, outside it.')],
        }})
    nsp = read_json(NSPX)
    if nsp.get('publication') == 'released':
        t = nsp['rights']['terms']
        if not (t['code'] == 'MIT (reference code, not linked)' and nsp['paper']['author_checkpoint_found'] is False
                and nsp['paper']['reference_code']['linked'] is False):
            raise ValueError(f'{NSPX}: the code terms or the checkpoint search are not as the row states them')
        rows.append({'key': 'nsp', 'row': 'r-model-nsp', 'name': 'NSP',
                     'cases': [f'{nsp["placement"]["page"]}#{nsp["placement"]["anchor"]}'], 'steps': {
            '1': [item('official_record', 'pass', [src(NSPX, 'paper.url'), src(NSPX, 'paper.arxiv_id')])],
            '2': [item('code_terms', 'pass', [src(NSPX, 'rights.terms.code'), src(NSPX, 'paper.reference_code')]),
                  # One source on a gap: the page lists a gap once per item.
                  item('weights_terms', 'gap', [src(NSPX, 'rights.terms.weights')],
                       'No checkpoint was found in the sources checked.'),
                  item('data_terms', 'pass', [src(NSPX, 'paper.setting_as_stated.pretraining_corpus')]),
                  item('file_listing', 'gap', [], 'No checkpoint was found in the sources checked.')],
            '3': [item('files_checked', 'pass', [src(NSP_CODE, 'source.receipt_sha256'), src(NSP_CODE, 'source.all_listing_sizes_match')],
                       'The reference code\'s files were pinned by SHA-256 and their sizes matched the listing.')],
            '4': [item('scored_here', 'gap', [], 'The paper\'s own encoder was not run: no checkpoint was found.')],
            '5': [item('in_matrix', 'gap', [], 'A panel of its own after the counted pilots, outside the core matrix.')],
        }})
    for r in rows:
        for k, its in r['steps'].items():
            for it in its:
                if MODEL_ITEM_STEP[it['item']] != int(k):
                    raise ValueError(f'{r["row"]}: {it["item"]} is not a step-{k} item')
        plan, contiguous = level_of(r['steps'], MODEL_ANCHOR)
        r['level'] = plan
        r['level_contiguous'] = contiguous
        d = {k: {'label_en': v[0], 'label_zh': v[1]} for k, v in defs.items()}
        r['gaps'] = gap_list(r['steps'], d, plan, 'gaps')
        r['next_step_gaps'] = gap_list(r['steps'], d, plan, 'next')
    return rows


def corpus_mentions() -> list[dict]:
    """The core datasets the further checkpoints' pretraining lists name (foundation-checkpoints-update.json exposure)."""
    fc = read_json(FC)
    names = {m['id']: m['name'] for m in fc['models']}
    by_source: dict[str, list[str]] = {}
    for f in fc['exposure']['flagged']:
        by_source.setdefault(CORE_SOURCE[f['protocol']], [])
        if names[f['model']] not in by_source[CORE_SOURCE[f['protocol']]]:
            by_source[CORE_SOURCE[f['protocol']]].append(names[f['model']])
    return [{'source_id': sid, 'models': sorted(models),
             'text': 'The dataset is in the pretraining list of these checkpoints, as the authors\' manifest names it.',
             'source': src(FC, 'exposure.flagged', value=False)} for sid, models in sorted(by_source.items())]


def build() -> dict:
    a5 = json.loads((PROJECT / A5).read_text())
    defs = a5['item_definitions']
    datasets = dataset_sources(defs)
    models = model_entries()
    mentions = corpus_mentions()
    files = sorted({s['file'] for r in datasets for its in r['steps'].values() for it in its for s in it['sources']}
                   | {s['file'] for r in models for its in r['steps'].values() for it in its for s in it['sources']}
                   | {m['source']['file'] for m in mentions} | {A5, A3})
    inputs = [{'file': f, 'sha256': sha((PROJECT / f).read_bytes()), 'bytes': (PROJECT / f).stat().st_size,
               'served': f.startswith('site/')} for f in files]
    doc = {
        'schema_version': 'bci-report-site-step-evidence-v1',
        'package': 'register',
        'release_freeze': D,
        'generated_at': dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat(),
        'purpose': ('Step evidence for the dataset rows the 20261106 round adds or publishes (ASEEG, eldBETA), for the model '
                    'rows it scores or records, and for the core dataset rows the further checkpoints\' pretraining lists '
                    'name, for the open register. Read-only census in the shape of the 20261020 census (A5) and the '
                    '20261028 census (A3), which it extends: every item is pass, gap or not-applicable with the file and '
                    'field it rests on. Its eldBETA entry supersedes A5\'s.'),
        'extends': [{'file': A5, 'sha256': sha((PROJECT / A5).read_bytes())},
                    {'file': A3, 'sha256': sha((PROJECT / A3).read_bytes())}],
        'how_to_read': a5['how_to_read'],
        'step_definitions': a5['step_definitions'],
        'item_definitions': defs,
        'census_groups': [{'id': 'clinical_sections', 'description': 'A clinical-groups section with a register row and no '
                           'dataset page (IESSEEG\'s pattern)', 'count': sum(1 for r in datasets if r['census_group'] == 'clinical_sections')},
                          {'id': 'eldbeta', 'description': 'eldBETA, published by its cohort result', 'count': 1}],
        'consent_record': {'file': A2, 'sha256': sha((PROJECT / A2).read_bytes()), 'affects': ['site-aseeg']},
        'summary': {
            'sources': len(datasets), 'models': len(models), 'corpus_mentions': len(mentions),
            'by_level': {str(k): sum(1 for r in datasets if r['level'] == k) for k in sorted({r['level'] for r in datasets})},
            'gaps_by_item': {g: sum(1 for r in datasets for x in r['at_freeze']['gaps'] if x['item'] == g)
                             for g in sorted({x['item'] for r in datasets for x in r['at_freeze']['gaps']})},
            'model_levels': {r['row']: r['level'] for r in models},
        },
        'sources': datasets,
        'models': models,
        'corpus_mentions': mentions,
        'inputs': inputs,
        'boundaries': [
            'Read-only: no site file or research folder of another session was changed; no network.',
            'No participant-level rows, identifiers, demographics or signal values are carried; values are licence '
            'strings, versions, counts the served files already print, quotes of consent and ethics statements, and hashes.',
            'No private absolute paths: every path is repo-relative. Research files reach a served file by record hash only.',
        ],
    }
    text = json.dumps(doc, ensure_ascii=False)
    if PRIVATE.search(re.sub(r'https?://[^\s"]+', ' ', text)):
        raise ValueError('the census carries a private path or host name')
    for m in models:
        if m['key'] == 'nsp':
            for _, s in nsp_guard._strings(m):
                if nsp_guard.string_findings(s, 'nsp'):
                    raise ValueError('the census\'s NSP entry carries a refused token or word')
    return doc


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    args = ap.parse_args(argv)
    doc = build()
    if args.check:
        # Every value and state as recorded; the inputs' hashes are reported, not compared (served files change between
        # packages, as the site-row exporter's re-read reports them).
        old = json.loads(OUT.read_text())
        drop = ('generated_at', 'inputs')
        same = {k: v for k, v in old.items() if k not in drop} == {k: v for k, v in doc.items() if k not in drop}
        was = {i['file']: i['sha256'] for i in old['inputs']}
        drift = [i['file'] for i in doc['inputs'] if was.get(i['file']) != i['sha256']]
        print(('census unchanged' if same else 'census differs') + (f'; inputs changed since: {drift}' if drift else ''))
        return 0 if same else 1
    OUT.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + '\n')
    s = doc['summary']
    print(f'{OUT.relative_to(PROJECT)}: {s["sources"]} dataset rows {s["by_level"]}, at-freeze gaps {s["gaps_by_item"]}; '
          f'models {s["model_levels"]}; {s["corpus_mentions"]} corpus mentions')
    return 0


if __name__ == '__main__':
    sys.exit(main())
