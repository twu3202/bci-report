"""Inspect the built site, including invisible downloadable assets.

Run before every deploy. With a previous audit record present this also fails on
drift: the record used to be overwritten with whatever was on disk, so a hand-
edited `dist/` re-recorded itself as a pass. Pass `--accept` to adopt a new build.
"""
import argparse
import hashlib
from html import unescape
import json
from pathlib import Path
import re
from zipfile import ZipFile

import build_beta_benchmark_bundle as beta_bundle
import build_eegmat_benchmark_bundle as eegmat_bundle
from export_snapshot import validate_public
from export_deployment_topics import serialized_export, EXPORT_AUDIT, OUTPUTS
import export_evidence_update as evidence
import export_clinical_update as clinical
import export_context_update as context
import export_adaptation_update as adaptation
import export_extension_update as extension
import export_large_source_update as large_source
import export_reliable_decisions_update as reliable_decisions
import export_foundation_models_update as foundation_models
import export_shared_representation_update as shared_representation
import export_later_sessions_update as later_sessions
import audit_later_sessions_export as later_sessions_audit
import export_questions_in_language_update as questions_in_language
import audit_questions_in_language_export as questions_in_language_audit
import export_beyond_scalp_update as beyond_scalp
import audit_beyond_scalp_export as beyond_scalp_audit
import export_pilot_studies_update as pilot_studies
import audit_pilot_studies_export as pilot_studies_audit
import export_eegpt_core_update as eegpt_core
import audit_eegpt_core_export as eegpt_core_audit
from ssvep_followups import blocks_cca
import nsp_guard
import multimodal_successor as multimodal
import export_cog_bci_audit as cog_bci
import export_source_intake_20261212 as source_intake
import export_external_benchmarks_20261212 as external_benchmarks
import export_pursue_ke_wang_20261212 as three_studies
import cohort_guard

PROJECT = Path(__file__).resolve().parents[2]
AUDIT = PROJECT/'research/publication_review_20260920/build-release-audit.json'

# The 2026-10-28 release (owner decisions D14-D29): four result exports and the open register's second dated version,
# five releases on one day. Each served file is held to its own audit and manifest in this review folder.
REVIEW_1028 = PROJECT/'research/publication_review_20261028'
RELEASE_1028 = (
    ('ssvep-followups-update.json', 'ssvep-followups-export-audit.json', 'ssvep-followups-release-manifest.json'),
    ('neurorvq-update.json', 'neurorvq-export-audit.json', 'neurorvq-release-manifest.json'),
    ('eegmat-ten-second-update.json', 'eegmat-ten-second-export-audit.json', 'eegmat-ten-second-release-manifest.json'),
    ('dataset-checks-update.json', 'dataset-checks-export-audit.json', 'dataset-checks-release-manifest.json'),
    ('open-register-20261028.json', 'register/open-register-export-audit.json', 'register/open-register-release-manifest.json'))
# blocks_cca.REFUSED_TEXT (private path roots, host and volume words, the thread commenter's name and figure; no literal
# of the name here) also matches ordinary words and decimal figures that end in 55. Those are allowed site-wide, where
# released tables legitimately carry them (an AUROC floor of 0.55, a level of 30.55%); on the files and the page of the
# 2026-10-28 SSVEP follow-ups a 55 is allowed only as the tail of a decimal or signed figure (+0.55 pp, 30.55%).
ORDINARY_WORDS = {'pending', 'superseded'}
ORDINARY_FIGURES = {'0.55', '55%'}


def thread_hits(text, strict):
    """REFUSED_TEXT's matches in `text` (web addresses removed) that are not ordinary."""
    # A web address is not a path, and a built asset's hashed file name is not prose (a hash may spell any word).
    text = re.sub(r'https?://[^\s"\'<>)]+|/?_astro/[\w.-]+', ' ', text)
    out = set()
    for m in blocks_cca.REFUSED_TEXT.finditer(text):
        hit, before = m.group(0).lower(), text[max(m.start() - 1, 0):m.start()]
        if hit in ORDINARY_WORDS:
            continue
        if hit in ORDINARY_FIGURES and (not strict or (before and (before in '.+-−' or before.isdigit()))):
            continue
        out.add(hit)
    return out


def release_1028_pages(root):
    """The pages the 2026-10-28 release adds or extends, in English and Chinese, each with its Markdown copy, read from
    the served payloads' placements: every card, panel and section anchor, the figure-free pointers from the protocol
    pages, the Kim beta-range dataset page, the release archive, and the register pages linking the newest dated file.
    The SSVEP page and the day's files carry no unqualified 55 and nothing else of the thread rule."""
    data = lambda name: json.loads((root/'data'/name).read_text())
    ss, nr, ts, dc = (data(n) for n, _, _ in RELEASE_1028[:4])
    anchors = {}
    anchors.setdefault(ss['placement']['page'], []).extend(c['anchor'] for c in ss['placement']['cards'])
    for p in (nr, ts):
        anchors.setdefault(p['placement']['page'], []).append(p['placement']['anchor'])
    anchors.setdefault(dc['placement']['page'], []).extend(dc['placement']['sections'])
    pointers = {}
    for page in nr['placement']['pointers_from']:
        pointers.setdefault(page, []).append(f"{nr['placement']['page']}#{nr['placement']['anchor']}")
    pointers.setdefault(ts['placement']['pointer_from'], []).append(f"{ts['placement']['page']}#{ts['placement']['anchor']}")
    registers = ('/datasets/register/', '/methods/register/')
    pages = set(anchors) | set(pointers) | set(dc['placement']['dataset_pages'].values()) | {'/releases/archive/', *registers}
    # The register pages link the newest dated file; since 2026-12-10 that is open-register-20261210.json.
    newest = NEWEST_REGISTER_FILE
    checked = []
    for lang in ('', '/zh'):
        for page in sorted(pages):
            html = root/(lang + page).lstrip('/')/'index.html'
            assert html.is_file() and html.with_suffix('.md').is_file(), f'release 20261028: no page {lang}{page}'
            text = html.read_text()
            for anchor in anchors.get(page, ()):
                assert f'id="{anchor}"' in text, f'{lang}{page}: no #{anchor}'
            for target in pointers.get(page, ()):
                assert f'href="{lang}{target}"' in text, f'{lang}{page}: no pointer to {target}'
            if page in registers:
                assert f'href="/data/{newest}"' in text, f'{lang}{page}: does not link /data/{newest}'
            checked.append(f'{lang}{page}')
    strict = [root/'data'/n for n, _, _ in RELEASE_1028] + [root/'data/open-register-20261028.csv']
    strict += [root/(lang + ss['placement']['page']).lstrip('/')/f'index.{ext}' for lang in ('', '/zh') for ext in ('html', 'md')]
    for path in strict:
        assert not thread_hits(path.read_text(), strict=True), (path, thread_hits(path.read_text(), strict=True))
    return checked

# The 2026-11-06 release (owner decisions D36-D64): nine result exports and the open register's third dated version,
# ten releases on one day. Each served file is held to its own audit and manifest in this review folder; the core
# matrix's per-protocol CSVs to its audit's csv_sha256. Signal-JEPA/EEGSimpleConv and NSP sit behind release switches
# and are checked when served; the random-initialization controls' audit has its own shape (payload sha256, pass).
REVIEW_1106 = PROJECT/'research/publication_review_20261106'
RELEASE_1106 = (
    ('core-matrix-20261106.json', 'core-matrix-export-audit.json', 'core-matrix-release-manifest.json'),
    ('logpower-ridge-update.json', 'logpower-ridge-export-audit.json', 'logpower-ridge-release-manifest.json'),
    ('signal-jepa-eegsimpleconv-update.json', 'signal-jepa-eegsimpleconv-export-audit.json',
     'signal-jepa-eegsimpleconv-release-manifest.json'),
    ('foundation-checkpoints-update.json', 'foundation-checkpoints-export-audit.json',
     'foundation-checkpoints-release-manifest.json'),
    ('random-init-controls-update.json', 'random-init-controls-export-audit.json', 'random-init-controls-release-manifest.json'),
    ('nsp-components-update.json', 'nsp-components-export-audit.json', 'nsp-components-release-manifest.json'),
    ('electrode-shift-update.json', 'electrode-shift-export-audit.json', 'electrode-shift-release-manifest.json'),
    ('eldbeta-cohort-update.json', 'eldbeta-cohort-export-audit.json', 'eldbeta-cohort-release-manifest.json'),
    ('clinical-aseeg-update.json', 'clinical-aseeg-export-audit.json', 'clinical-aseeg-release-manifest.json'),
    ('open-register-20261106.json', 'register/open-register-export-audit.json', 'register/open-register-release-manifest.json'))

REVIEW_1122 = PROJECT/'research/publication_review_20261122'
RELEASE_1122 = (
    ('core-matrix-20261122.json', 'core-matrix-export-audit.json', 'core-matrix-release-manifest.json'),
    ('foundation-probes-20261122.json', 'foundation-probes-export-audit.json', 'foundation-probes-release-manifest.json'),
    ('beta-curves-20261122.json', 'beta-curves-export-audit.json', 'beta-curves-release-manifest.json'),
    ('online-streaming-20261122.json', 'online-streaming-export-audit.json', 'online-streaming-release-manifest.json'),
    ('cvep-thielen2021-20261122.json', 'cvep-thielen2021-export-audit.json', 'cvep-thielen2021-release-manifest.json'),
    ('deployment-checks-20261122.json', 'deployment-checks-export-audit.json', 'deployment-checks-release-manifest.json'),
    ('open-register-20261122.json', 'register/open-register-export-audit.json', 'register/open-register-release-manifest.json'))

REVIEW_1129 = PROJECT/'research/publication_review_20261129'
RELEASE_1129 = (
    ('model-scaling-20261129.json', 'model-scaling-export-audit.json', 'model-scaling-release-manifest.json'),
    ('auditory-attention-20261129.json', 'auditory-attention-export-audit.json', 'auditory-attention-release-manifest.json'),
    ('neural-or-artifact-20261129.json', 'neural-or-artifact-export-audit.json', 'neural-or-artifact-release-manifest.json'),
    ('online-adaptation-20261129.json', 'online-adaptation-export-audit.json', 'online-adaptation-release-manifest.json'),
    ('who-does-not-respond-20261129.json', 'who-does-not-respond-export-audit.json', 'who-does-not-respond-release-manifest.json'),
    ('open-register-20261129.json', 'register/open-register-export-audit.json', 'register/open-register-release-manifest.json'))

REVIEW_1210 = PROJECT/'research/publication_review_20261210'
RELEASE_1210_RESULTS = (
    'foundation-probes-20261210.json',
    'foundation-increment-20261210.json',
    'identity-shortcut-20261210.json',
    'online-adaptation-20261210.json',
    'eeg-ecg-fusion-20261210.json',
    'pediatric-ssvep-20261210.json',
)
REVIEW_1219 = PROJECT/'research/publication_review_20261219'
RELEASE_1219_RESULTS = (
    'causal-deid-20261219.json',
    'foundation-probes-20261219.json',
    'cross-dataset-transfer-20261219.json',
    'electrode-failure-20261219.json',
    'readout-finetune-20261219.json',
    'clinical-wearable-20261219.json',
    'hmc-sleep-order-20261219.json',
    'eeg-decoder-tests-20261219.json',
    'errata-20261219.json',
)
NEWEST_REGISTER_FILE = 'open-register-20261219.json'
WITHDRAWN_MULTIMODAL_LINK = re.compile(
    rf"(?<![\w./-])(?:https?://bci\.report)?/data/{re.escape(multimodal.OLD_FILE)}\b", re.I
)
WITHDRAWN_MULTIMODAL_FIELD = re.compile(
    r"\b(?:" + "|".join(multimodal.WITHDRAWN_FIELDS) + r")\b"
)
SWITCHED_1106 = {'signal-jepa-eegsimpleconv-update.json', 'nsp-components-update.json'}
# The one measured value of the day that the thread rule's figure pattern also matches (orchestrator's decision): the
# random-initialization mean of ST-EEGFormer Large on motor imagery and rest. Exactly that leaf, nothing else.
RI_EXEMPT_LEAF = ('random-init-controls-update.json', ('contrasts', 2, 'random_mean'), 0.55,
                  {'encoder': 'steegformer-large', 'protocol': 'mi-rest', 'readout': 'fixed'})


def served_1106(root):
    """The day's triples whose payload is served (the switched ones only when their release is on)."""
    return [t for t in RELEASE_1106 if t[0] not in SWITCHED_1106 or (root/'data'/t[0]).is_file()]


def leaf_values(obj, trail=()):
    if isinstance(obj, dict):
        for k, v in obj.items():
            yield from leaf_values(v, trail + (k,))
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            yield from leaf_values(v, trail + (i,))
    else:
        yield trail, obj


def strict_1106_hits(path):
    """thread_hits(strict) on one of the day's files; in the random-initialization file the exempt leaf is checked to be
    the only 0.55 and is then set aside."""
    text = path.read_text()
    if path.name == RI_EXEMPT_LEAF[0]:
        doc = json.loads(text)
        at = [t for t, v in leaf_values(doc) if isinstance(v, float) and v == RI_EXEMPT_LEAF[2]]
        assert at == [RI_EXEMPT_LEAF[1]], f'{path.name}: the exempt value sits at {at}'
        node = doc
        for k in RI_EXEMPT_LEAF[1][:-1]:
            node = node[k]
        assert all(node[k] == v for k, v in RI_EXEMPT_LEAF[3].items()), f'{path.name}: the exempt leaf moved'
        assert text.count(': 0.55,') + text.count(': 0.55\n') == 1, f'{path.name}: the exempt value is not one leaf'
        text = text.replace(': 0.55,', ': 0,', 1)
    return thread_hits(text, strict=True)


def md_table_rows(paragraph):
    """A Markdown table is one paragraph of rows; each row that names NSP is its own string in scope (M34: the
    r-model-nsp row), never the whole register table."""
    lines = paragraph.split('\n')
    if lines and all(l.lstrip().startswith('|') for l in lines if l.strip()):
        return [l for l in lines if nsp_guard.LLMS_NSP_NAMES.search(l)]
    return [paragraph]


def nsp_guard_scan(root, files):
    """SITEWIDE digests on every built text file; NSP scope (digests, the checkpoint claim, the NSP plain-word list) on
    the M34 surfaces, string by string; the released EEGPT link unchanged, once, on each pilot-studies copy."""
    findings, surfaces = [], 0
    for path in files:
        if path.suffix in BINARY_SUFFIXES:
            continue
        text = path.read_text()
        rel = str(path.relative_to(root))
        if path.suffix == '.html':
            findings += [f'{rel} {f}' for f in nsp_guard.scan_html(text)]
            surfaces += len(nsp_guard.html_surfaces(text))
        else:
            findings += [f'{rel} token:{h}' for h in sorted(nsp_guard.refused(text))]
    for html_rel, md_rel, sid in (('topics/pilot-studies/index.html', 'topics/pilot-studies/index.md', 'nsp-components'),
                                  ('zh/topics/pilot-studies/index.html', 'zh/topics/pilot-studies/index.md', 'nsp-components'),
                                  ('data-use/index.html', 'data-use/index.md', 'sources-nsp-components')):
        heading = nsp_guard.section_heading((root/html_rel).read_text(), sid)
        if heading is None:
            continue
        stretch = nsp_guard.md_stretch((root/md_rel).read_text(), heading)
        assert stretch is not None, f'{md_rel}: no Markdown heading for section#{sid}'
        findings += nsp_guard.scan_text(f'{md_rel} #{sid}', stretch)
        surfaces += 1
    for md_rel in ('methods/register/index.md', 'zh/methods/register/index.md'):
        for line in (root/md_rel).read_text().split('\n'):
            if re.search(rf'{nsp_guard.NSP_REGISTER_ROW}(?![\w-])', line):
                findings += nsp_guard.scan_text(f'{md_rel} {nsp_guard.NSP_REGISTER_ROW}', line)
                surfaces += 1
    xml = (root/'releases.xml').read_text()
    for rid in nsp_guard.NSP_RELEASE_IDS:
        for i, t in enumerate(nsp_guard.feed_entry_texts(xml, rid)):
            findings += nsp_guard.scan_text(f'releases.xml {rid} [{i}]', t)
            surfaces += 1
    if (root/'data'/nsp_guard.NSP_PAYLOAD).is_file():
        findings += nsp_guard.scan_json(json.loads((root/'data'/nsp_guard.NSP_PAYLOAD).read_text()), nsp_file=True)
        surfaces += 1
    register = json.loads((root/'data/open-register-20261106.json').read_text())
    for row in (e for e in register['entries'] if e['id'] == nsp_guard.NSP_REGISTER_ROW):
        findings += nsp_guard.scan_json(row, nsp_file=True)
        surfaces += 1
    for llms in sorted(root.glob('llms*.txt')):
        for i, para in enumerate(nsp_guard.llms_paragraphs(llms.read_text())):
            for j, part in enumerate(md_table_rows(para)):
                findings += nsp_guard.scan_text(f'{llms.name} NSP paragraph {i + 1}.{j}', part)
                surfaces += 1
    for rel in ('topics/pilot-studies/index.html', 'zh/topics/pilot-studies/index.html',
                'topics/pilot-studies/index.md', 'zh/topics/pilot-studies/index.md'):
        n = (root/rel).read_text().count(nsp_guard.EEGPT_LINK)
        assert n == 1, f'{rel}: the released EEGPT link appears {n} times, not once'
    assert not findings, 'NSP guard: ' + nsp_guard.first_findings(findings)
    return surfaces


def release_1106_pages(root):
    """The pages the 2026-11-06 release adds or extends, in English and Chinese, each with its Markdown copy, read from
    the served payloads' placements: every section, block, step and method anchor, the figure-free pointers, the S7
    article lines, and the register pages linking the newest dated file. The day's files and pages carry nothing of the
    thread rule, strictly (the one exempt measured leaf aside)."""
    served = {t[0] for t in served_1106(root)}
    data = lambda name: json.loads((root/'data'/name).read_text())
    anchors, pointers = {}, {}
    add = lambda page, *ids: anchors.setdefault(page, []).extend(ids)
    cm = data('core-matrix-20261106.json')['placement']
    for page in cm['pages']:
        add(page)
    lp = data('logpower-ridge-update.json')['placement']
    for page in lp['pages']:
        add(page, lp['anchor'])
    entry, entry_anchor = lp['methods_entry'].split('#')
    add(entry, entry_anchor)
    for page in lp['pointer_from']:
        pointers.setdefault(page, []).append(lp['methods_entry'])
    if 'signal-jepa-eegsimpleconv-update.json' in served:
        sj = data('signal-jepa-eegsimpleconv-update.json')['placement']
        for page in sj['pages']:
            add(page, sj['anchor'])
        add('/methods/', *sj['methods_anchors'])
    fc_doc = data('foundation-checkpoints-update.json')
    fc = fc_doc['placement']
    assert fc_doc['quark_giant'] and len(fc_doc['quark_giant']['cells']) == 8 and len(fc_doc['quark_giant']['per_protocol']) == 7, \
        'foundation checkpoints: the Quark-G block'
    add(fc['topic'], fc['topic_anchor'], fc['step_anchor'])
    for page in fc['protocol_pages']:
        add(page, fc['protocol_anchor'])
    reve_small = any(m['id'] == 'reve-small' for m in fc_doc['models'])
    for m in fc['methods']:
        if m['anchor'] != 'reve-small' or reve_small:
            add(m['page'], m['anchor'])
    add(fc['data_use']['page'], fc['data_use']['anchor'])
    ri = data('random-init-controls-update.json')['placement']
    add(ri['page'], ri['anchor'])
    if 'nsp-components-update.json' in served:
        nsp = data('nsp-components-update.json')['placement']
        add(nsp['page'], nsp['anchor'], *(b['anchor'] for b in nsp['blocks']))
        block = {b['id']: b['anchor'] for b in nsp['blocks']}
        for p in nsp['pointers_from']:
            pointers.setdefault(p['page'], []).append(f"{nsp['page']}#{block[p['block']]}")
    es = data('electrode-shift-update.json')['placement']
    add(es['page'], es['section'])
    eld = data('eldbeta-cohort-update.json')['placement']
    add(eld['page'], eld['section'])
    ae = data('clinical-aseeg-update.json')['placement']
    add(ae['page'], ae['section'], *ae['subsections'])
    articles = {'/topics/new-ssvep-frequencies/': 'nsf-article', '/datasets/register/': 'register-article'}
    for page, aid in articles.items():
        add(page, aid)
    registers = ('/datasets/register/', '/methods/register/')
    pages = set(anchors) | set(pointers) | {'/releases/archive/', '/data-use/', *registers}
    newest = NEWEST_REGISTER_FILE
    checked = []
    english_only = {'/data-use/'}   # src/pages/data-use.astro has no Chinese route
    for lang in ('', '/zh'):
        for page in sorted(pages - (english_only if lang else set())):
            html = root/(lang + page).lstrip('/')/'index.html'
            assert html.is_file() and html.with_suffix('.md').is_file(), f'release 20261106: no page {lang}{page}'
            text = html.read_text()
            for anchor in anchors.get(page, ()):
                assert f'id="{anchor}"' in text, f'{lang}{page}: no #{anchor}'
            for target in pointers.get(page, ()):
                assert f'href="{lang}{target}"' in text, f'{lang}{page}: no pointer to {target}'
            if page in registers:
                assert f'href="/data/{newest}"' in text, f'{lang}{page}: does not link /data/{newest}'
            checked.append(f'{lang}{page}')
        archive = (root/(lang + '/releases/archive/').lstrip('/')/'index.html').read_text()
        for name in served:
            rid = data(name)['release_id']
            assert f'id="{rid}"' in archive, f'{lang}/releases/archive/: no entry {rid}'
    strict = [root/'data'/n for n in served] + [root/'data/open-register-20261106.csv']
    strict += [root/'data'/n for n in json.loads((REVIEW_1106/'core-matrix-export-audit.json').read_text())['csv_sha256']]
    for path in strict:
        hits = strict_1106_hits(path)
        assert not hits, (path.name, hits)
    return checked


def check_register_status(root):
    """Refuse a register whose status is 'provisional': the committed checks always refuse the placeholder."""
    for path in sorted((root/'data').glob('open-register-*.json')):
        assert json.loads(path.read_text()).get('status') != 'provisional', f'{path.name}: a provisional register'

# Text is scanned for leaks; binary is inventoried and hashed only.
# .md: the Markdown copy of every page (site/scripts/build-agent-files.mjs), scanned like the page.
TEXT_SUFFIXES = {'.html', '.css', '.js', '.json', '.csv', '.svg', '.txt', '.xml', '.md', '.cff'}
BINARY_SUFFIXES = {'.ico', '.png', '.jpg', '.webp', '.woff2'}
# Host control files. They carry no extension, are parsed by Cloudflare rather
# than served, and still go through the same text scan as everything else —
# a header or redirect rule can leak a hostname just as easily as a page can.
CONTROL_FILES = {'_headers', '_redirects'}


def check(root):
    snapshot = json.loads((root/'data/experiments.json').read_text())
    expected = {'experiments.json'} | {t['id']+suffix for t in snapshot['tracks']
                                       for suffix in ('-results.csv','-protocol.json')}
    topic_payload = serialized_export()
    topic_snapshot = json.loads(topic_payload)
    topic_audit = json.loads(EXPORT_AUDIT.read_text())
    assert topic_audit['status'] == 'pass', 'Topic export review did not pass'
    assert hashlib.sha256(topic_payload).hexdigest() == topic_audit['export_sha256'], 'Stale topic export audit'
    assert (root/'data/deployment-topics.json').read_bytes() == topic_payload, 'Unreviewed topic download'
    assert all(p.read_bytes() == topic_payload for p in OUTPUTS), 'Topic source/download drift'
    expected.add('deployment-topics.json')
    # The 2026-09-22 batch has its own boundary and its own audit; it is held to
    # the same standard as the topic export, not folded into it.
    # Re-derived where the private research inputs exist; elsewhere (a clone)
    # the published bytes are held to the committed audit hash alone.
    evidence_rederived = evidence.inputs_available()
    evidence_payload = (evidence.serialized_export() if evidence_rederived
                        else (root/'data/evidence-update.json').read_bytes())
    evidence_audit = json.loads(evidence.EXPORT_AUDIT.read_text())
    assert evidence_audit['status'] == 'pass', 'Evidence export review did not pass'
    assert hashlib.sha256(evidence_payload).hexdigest() == evidence_audit['export_sha256'], 'Stale evidence export audit'
    assert (root/'data/evidence-update.json').read_bytes() == evidence_payload, 'Unreviewed evidence download'
    assert all(p.read_bytes() == evidence_payload for p in evidence.OUTPUTS), 'Evidence source/download drift'
    expected.add('evidence-update.json')

    # Same gate for the 2026-09-23 clinical export: re-derived where the pinned
    # research inputs exist, hash-checked against its own audit everywhere else.
    clinical_rederived = clinical.inputs_available()
    clinical_payload = (clinical.serialized_export() if clinical_rederived
                        else (root/'data/clinical-update.json').read_bytes())
    clinical_audit = json.loads(clinical.EXPORT_AUDIT.read_text())
    assert clinical_audit['status'] == 'pass', 'Clinical export review did not pass'
    assert hashlib.sha256(clinical_payload).hexdigest() == clinical_audit['export_sha256'], 'Stale clinical export audit'
    assert (root/'data/clinical-update.json').read_bytes() == clinical_payload, 'Unreviewed clinical download'
    assert all(p.read_bytes() == clinical_payload for p in clinical.OUTPUTS), 'Clinical source/download drift'
    expected.add('clinical-update.json')

    # And the 2026-09-27 context export.
    context_rederived = context.inputs_available()
    context_payload = (context.serialized_export() if context_rederived
                       else (root/'data/context-update.json').read_bytes())
    context_audit = json.loads(context.EXPORT_AUDIT.read_text())
    assert context_audit['status'] == 'pass', 'Context export review did not pass'
    assert hashlib.sha256(context_payload).hexdigest() == context_audit['export_sha256'], 'Stale context export audit'
    assert (root/'data/context-update.json').read_bytes() == context_payload, 'Unreviewed context download'
    assert all(p.read_bytes() == context_payload for p in context.OUTPUTS), 'Context source/download drift'
    expected.add('context-update.json')

    # And the 2026-10-01 adaptation export.
    adaptation_rederived = adaptation.inputs_available()
    adaptation_payload = (adaptation.serialized_export() if adaptation_rederived
                          else (root/'data/adaptation-update.json').read_bytes())
    adaptation_audit = json.loads(adaptation.EXPORT_AUDIT.read_text())
    assert adaptation_audit['status'] == 'pass', 'Adaptation export review did not pass'
    assert hashlib.sha256(adaptation_payload).hexdigest() == adaptation_audit['export_sha256'], 'Stale adaptation export audit'
    assert (root/'data/adaptation-update.json').read_bytes() == adaptation_payload, 'Unreviewed adaptation download'
    assert all(p.read_bytes() == adaptation_payload for p in adaptation.OUTPUTS), 'Adaptation source/download drift'
    expected.add('adaptation-update.json')

    # And the 2026-10-02 extension export (YSU twenty-person extension, LTRSVP).
    extension_rederived = extension.inputs_available()
    extension_payload = (extension.serialized_export() if extension_rederived
                         else (root/'data/extension-update.json').read_bytes())
    extension_audit = json.loads(extension.EXPORT_AUDIT.read_text())
    assert extension_audit['status'] == 'pass', 'Extension export review did not pass'
    assert hashlib.sha256(extension_payload).hexdigest() == extension_audit['export_sha256'], 'Stale extension export audit'
    assert (root/'data/extension-update.json').read_bytes() == extension_payload, 'Unreviewed extension download'
    assert all(p.read_bytes() == extension_payload for p in extension.OUTPUTS), 'Extension source/download drift'
    expected.add('extension-update.json')

    # And the 2026-10-03 large-source export (Dreem sleep baselines, OpenBMI calibration).
    large_source_rederived = large_source.inputs_available()
    large_source_payload = (large_source.serialized_export() if large_source_rederived
                            else (root/'data/large-source-update.json').read_bytes())
    large_source_audit = json.loads(large_source.EXPORT_AUDIT.read_text())
    assert large_source_audit['status'] == 'pass', 'Large-source export review did not pass'
    assert hashlib.sha256(large_source_payload).hexdigest() == large_source_audit['export_sha256'], 'Stale large-source export audit'
    assert (root/'data/large-source-update.json').read_bytes() == large_source_payload, 'Unreviewed large-source download'
    assert all(p.read_bytes() == large_source_payload for p in large_source.OUTPUTS), 'Large-source source/download drift'
    expected.add('large-source-update.json')

    # And the 2026-10-04 route-1 export (reliable decisions: rejection and probability calibration).
    reliable_rederived = reliable_decisions.inputs_available()
    reliable_payload = (reliable_decisions.serialized_export() if reliable_rederived
                        else (root/'data/reliable-decisions-update.json').read_bytes())
    reliable_audit = json.loads(reliable_decisions.EXPORT_AUDIT.read_text())
    assert reliable_audit['status'] == 'pass', 'Reliable-decisions export review did not pass'
    assert hashlib.sha256(reliable_payload).hexdigest() == reliable_audit['export_sha256'], 'Stale reliable-decisions export audit'
    assert (root/'data/reliable-decisions-update.json').read_bytes() == reliable_payload, 'Unreviewed reliable-decisions download'
    assert all(p.read_bytes() == reliable_payload for p in reliable_decisions.OUTPUTS), 'Reliable-decisions source/download drift'
    expected.add('reliable-decisions-update.json')

    # And the 2026-10-04 v9 foundation-model export: one JSON and a CSV per protocol, all held to one audit.
    foundation_rederived = foundation_models.inputs_available()
    if foundation_rederived:
        foundation_payload, foundation_csvs = foundation_models.serialized_export()
    else:
        foundation_payload = (root/'data/foundation-models-update.json').read_bytes()
        foundation_csvs = {name: (root/'data'/name).read_bytes()
                           for name in json.loads(foundation_models.EXPORT_AUDIT.read_text())['csv_sha256']}
    foundation_audit = json.loads(foundation_models.EXPORT_AUDIT.read_text())
    assert foundation_audit['status'] == 'pass', 'Foundation-model export review did not pass'
    assert hashlib.sha256(foundation_payload).hexdigest() == foundation_audit['export_sha256'], 'Stale foundation-model export audit'
    assert {n: hashlib.sha256(b).hexdigest() for n, b in foundation_csvs.items()} == foundation_audit['csv_sha256'], \
        'Stale foundation-model CSV audit'
    assert (root/'data/foundation-models-update.json').read_bytes() == foundation_payload, 'Unreviewed foundation-model download'
    assert all(p.read_bytes() == foundation_payload for p in foundation_models.OUTPUTS), 'Foundation-model source/download drift'
    for name, body in foundation_csvs.items():
        assert (root/'data'/name).read_bytes() == body, f'Unreviewed foundation-model CSV: {name}'
        assert (foundation_models.CSV_DIR/name).read_bytes() == body, f'Foundation-model CSV source/download drift: {name}'
    expected |= {'foundation-models-update.json', *foundation_csvs}

    # And the 2026-10-07 route-2 export (one representation, several questions; BOAS under its stated gaps).
    shared_rederived = shared_representation.inputs_available()
    shared_payload = (shared_representation.serialized_export() if shared_rederived
                      else (root/'data/shared-representation-update.json').read_bytes())
    shared_audit = json.loads(shared_representation.EXPORT_AUDIT.read_text())
    assert shared_audit['status'] == 'pass', 'Shared-representation export review did not pass'
    assert hashlib.sha256(shared_payload).hexdigest() == shared_audit['export_sha256'], 'Stale shared-representation export audit'
    assert (root/'data/shared-representation-update.json').read_bytes() == shared_payload, 'Unreviewed shared-representation download'
    assert all(p.read_bytes() == shared_payload for p in shared_representation.OUTPUTS), 'Shared-representation source/download drift'
    expected.add('shared-representation-update.json')

    # And the large-source batch's later-session results (WBCIC-SHU, longitudinal RSVP, Forenzo): re-derived from
    # its own manifest where the pinned inputs exist, and its independent audit re-run on the same bytes.
    later_rederived = later_sessions.inputs_available()
    later_payload = (later_sessions.serialized_export() if later_rederived
                     else (root/'data/later-sessions-update.json').read_bytes())
    later_audit = json.loads(later_sessions.EXPORT_AUDIT.read_text())
    assert later_audit['status'] == 'pass', 'Later-sessions export review did not pass'
    assert hashlib.sha256(later_payload).hexdigest() == later_audit['export_sha256'], 'Stale later-sessions export audit'
    assert (root/'data/later-sessions-update.json').read_bytes() == later_payload, 'Unreviewed later-sessions download'
    assert all(p.read_bytes() == later_payload for p in later_sessions.OUTPUTS), 'Later-sessions source/download drift'
    if later_rederived:
        assert later_sessions_audit.audit() == later_audit, 'Later-sessions independent audit no longer reproduces'
    expected.add('later-sessions-update.json')

    # And route 3 of the decision-research roadmap, questions in language: two served files (the results, and the
    # wording lists with the partition and derangements), re-derived from their own manifest where the pinned inputs
    # exist, and the independent audit re-run on the same bytes.
    qil_rederived = questions_in_language.inputs_available()
    if qil_rederived:
        qil_payload, qil_wordings = questions_in_language.serialized_export()
    else:
        qil_payload = (root/'data/questions-in-language-update.json').read_bytes()
        qil_wordings = (root/'data/questions-in-language-wordings.json').read_bytes()
    qil_audit = json.loads(questions_in_language.EXPORT_AUDIT.read_text())
    assert qil_audit['status'] == 'pass', 'Questions-in-language export review did not pass'
    assert hashlib.sha256(qil_payload).hexdigest() == qil_audit['export_sha256'], 'Stale questions-in-language export audit'
    assert hashlib.sha256(qil_wordings).hexdigest() == qil_audit['wordings_sha256'], 'Stale questions-in-language wordings audit'
    assert (root/'data/questions-in-language-update.json').read_bytes() == qil_payload, 'Unreviewed questions-in-language download'
    assert (root/'data/questions-in-language-wordings.json').read_bytes() == qil_wordings, 'Unreviewed questions-in-language wordings download'
    assert all(p.read_bytes() == qil_payload for p in questions_in_language.OUTPUTS), 'Questions-in-language source/download drift'
    assert all(p.read_bytes() == qil_wordings for p in questions_in_language.WORDING_OUTPUTS), 'Questions-in-language wordings source/download drift'
    if qil_rederived:
        assert questions_in_language_audit.audit() == qil_audit, 'Questions-in-language independent audit no longer reproduces'
    expected |= {'questions-in-language-update.json', 'questions-in-language-wordings.json'}

    # And the two batches of one site version (owner decisions, 2026-10-12): the results beyond scalp EEG (human
    # fNIRS, macaque intracortical spiking, an fNIRS coverage check) and the pilot studies (Orthosis in three
    # configurations of one cohort, BINGO, the handwriting analysis, REFED). Each is re-derived from its own
    # manifest where the pinned inputs exist, and its independent audit re-run on the same bytes.
    beyond_rederived = beyond_scalp.inputs_available()
    beyond_payload = (beyond_scalp.serialized_export() if beyond_rederived
                      else (root/'data/beyond-scalp-update.json').read_bytes())
    beyond_audit = json.loads(beyond_scalp.EXPORT_AUDIT.read_text())
    assert beyond_audit['status'] == 'pass', 'Beyond-scalp export review did not pass'
    assert hashlib.sha256(beyond_payload).hexdigest() == beyond_audit['export_sha256'], 'Stale beyond-scalp export audit'
    assert hashlib.sha256(beyond_scalp.MANIFEST.read_bytes()).hexdigest() == beyond_audit['manifest_sha256'], 'Beyond-scalp manifest is not the audited one'
    assert (root/'data/beyond-scalp-update.json').read_bytes() == beyond_payload, 'Unreviewed beyond-scalp download'
    assert all(p.read_bytes() == beyond_payload for p in beyond_scalp.OUTPUTS), 'Beyond-scalp source/download drift'
    if beyond_rederived:
        assert beyond_scalp_audit.audit() == beyond_audit, 'Beyond-scalp independent audit no longer reproduces'
    expected.add('beyond-scalp-update.json')

    pilot_rederived = pilot_studies.inputs_available()
    pilot_payload = (pilot_studies.serialized_export() if pilot_rederived
                     else (root/'data/pilot-studies-update.json').read_bytes())
    pilot_audit = json.loads(pilot_studies.EXPORT_AUDIT.read_text())
    assert pilot_audit['status'] == 'pass', 'Pilot-studies export review did not pass'
    assert hashlib.sha256(pilot_payload).hexdigest() == pilot_audit['export_sha256'], 'Stale pilot-studies export audit'
    assert hashlib.sha256(pilot_studies.MANIFEST.read_bytes()).hexdigest() == pilot_audit['manifest_sha256'], 'Pilot-studies manifest is not the audited one'
    assert (root/'data/pilot-studies-update.json').read_bytes() == pilot_payload, 'Unreviewed pilot-studies download'
    assert all(p.read_bytes() == pilot_payload for p in pilot_studies.OUTPUTS), 'Pilot-studies source/download drift'
    if pilot_rederived:
        assert pilot_studies_audit.audit() == pilot_audit, 'Pilot-studies independent audit no longer reproduces'
    expected.add('pilot-studies-update.json')

    # EEGPT's eight core-matrix cells and its pretraining-attribution rows (owner decisions, 2026-10-12 and
    # 2026-10-13): a frozen row beside the core matrix, from the same runs as the published LaBraM rows (and, except
    # on idle, CBraMod's), re-derived from its own manifest where the pinned run records exist, and its independent
    # audit re-run on the same bytes.
    eegpt_rederived = eegpt_core.inputs_available()
    eegpt_payload = (eegpt_core.serialized_export() if eegpt_rederived
                     else (root/'data/eegpt-core-update.json').read_bytes())
    eegpt_audit = json.loads(eegpt_core.EXPORT_AUDIT.read_text())
    assert eegpt_audit['status'] == 'pass', 'EEGPT core export review did not pass'
    assert hashlib.sha256(eegpt_payload).hexdigest() == eegpt_audit['export_sha256'], 'Stale EEGPT core export audit'
    assert hashlib.sha256(eegpt_core.MANIFEST.read_bytes()).hexdigest() == eegpt_audit['manifest_sha256'], 'EEGPT core manifest is not the audited one'
    assert (root/'data/eegpt-core-update.json').read_bytes() == eegpt_payload, 'Unreviewed EEGPT core download'
    assert all(p.read_bytes() == eegpt_payload for p in eegpt_core.OUTPUTS), 'EEGPT core source/download drift'
    if eegpt_rederived:
        assert eegpt_core_audit.audit() == eegpt_audit, 'EEGPT core independent audit no longer reproduces'
    expected.add('eegpt-core-update.json')
    # The 2026-10-20 release: four result exports and the open register, each served exactly as its audit bound it.
    review_0420 = PROJECT/'research/publication_review_20261020'
    for served, audit_path, manifest_path in (
            ('new-ssvep-frequencies-update.json', 'new-ssvep-frequencies-export-audit.json', 'new-ssvep-frequencies-release-manifest.json'),
            ('data-quality-update.json', 'data-quality-export-audit.json', 'data-quality-release-manifest.json'),
            ('clinical-iesseeg-update.json', 'clinical-iesseeg-export-audit.json', 'clinical-iesseeg-release-manifest.json'),
            ('neurolm-eegmat-update.json', 'neurolm-eegmat-export-audit.json', 'neurolm-eegmat-release-manifest.json'),
            ('open-register-20261020.json', 'register/open-register-export-audit.json', 'register/open-register-release-manifest.json')):
        audit = json.loads((review_0420/audit_path).read_text())
        payload = (root/'data'/served).read_bytes()
        assert audit['status'] == 'pass', f'{served}: its audit did not pass'
        assert hashlib.sha256(payload).hexdigest() == audit['export_sha256'], f'Unreviewed download {served}'
        assert hashlib.sha256((review_0420/manifest_path).read_bytes()).hexdigest() == audit['manifest_sha256'], f'{served}: manifest is not the audited one'
        assert (PROJECT/'site/src/data'/served).read_bytes() == payload, f'{served}: source/download drift'
        expected.add(served)
    reg_audit = json.loads((review_0420/'register/open-register-export-audit.json').read_text())
    assert hashlib.sha256((root/'data/open-register-20261020.csv').read_bytes()).hexdigest() == reg_audit['csv_sha256'], 'Unreviewed register CSV'
    expected.add('open-register-20261020.csv')
    # The 2026-10-28 release: four result exports and the register's second dated version, each served exactly as its
    # audit bound it, and the earlier files they rest on kept to the bytes those audits name (D28: the released SSVEP
    # file keeps its bytes; the 20261020 register files stay served unchanged; data-quality-update.json is untouched).
    sha = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()
    for served, audit_path, manifest_path in RELEASE_1028:
        audit = json.loads((REVIEW_1028/audit_path).read_text())
        payload = (root/'data'/served).read_bytes()
        assert audit['status'] == 'pass', f'{served}: its audit did not pass'
        assert hashlib.sha256(payload).hexdigest() == audit['export_sha256'], f'Unreviewed download {served}'
        assert sha(REVIEW_1028/manifest_path) == audit['manifest_sha256'], f'{served}: manifest is not the audited one'
        assert (PROJECT/'site/src/data'/served).read_bytes() == payload, f'{served}: source/download drift'
        assert audit['release_id'] == json.loads(payload)['release_id'] and audit['release_id'].endswith('-20261028'), served
        expected.add(served)
    reg_1028 = json.loads((REVIEW_1028/'register/open-register-export-audit.json').read_text())
    assert sha(root/'data/open-register-20261028.csv') == reg_1028['csv_sha256'], 'Unreviewed register CSV (20261028)'
    expected.add('open-register-20261028.csv')
    prev = reg_1028['previous_version']
    assert prev['release_id'] == reg_audit['release_id'] and prev['served_unchanged'] is True, 'Register: previous version'
    assert sha(root/'data/open-register-20261020.json') == prev['json_sha256'], 'Register JSON 20261020 changed'
    assert sha(root/'data/open-register-20261020.csv') == prev['csv_sha256'], 'Register CSV 20261020 changed'
    ssvep_audit = json.loads((REVIEW_1028/'ssvep-followups-export-audit.json').read_text())
    assert sha(root/'data/new-ssvep-frequencies-update.json') == ssvep_audit['released_file_sha256'], 'Released SSVEP file changed'
    for served, digest in json.loads((REVIEW_1028/'dataset-checks-export-audit.json').read_text())['released_file_unchanged'].items():
        assert sha(root/'data'/served) == digest, f'{served} changed under the dataset checks'
    pages_1028 = release_1028_pages(root)
    # The 2026-11-06 release: nine result exports and the register's third dated version, each served exactly as its
    # audit bound it; the core matrix's per-protocol CSVs to its audit's hashes; the released core and foundation-model
    # files kept to the bytes the core and foundation-checkpoint audits name; the 20261028 register files unchanged.
    check_register_status(root)
    for served, audit_path, manifest_path in served_1106(root):
        audit = json.loads((REVIEW_1106/audit_path).read_text())
        payload = (root/'data'/served).read_bytes()
        doc = json.loads(payload)
        if 'export_sha256' in audit:
            assert audit['status'] == 'pass', f'{served}: its audit did not pass'
            assert sha(root/'data'/served) == audit['export_sha256'], f'Unreviewed download {served}'
        else:   # the random-initialization controls' audit: {pass, payload {file, sha256, copies_identical}}
            assert audit['pass'] is True and audit['payload']['file'] == served, f'{served}: its audit did not pass'
            assert sha(root/'data'/served) == audit['payload']['sha256'], f'Unreviewed download {served}'
        assert sha(REVIEW_1106/manifest_path) == audit['manifest_sha256'], f'{served}: manifest is not the audited one'
        assert (PROJECT/'site/src/data'/served).read_bytes() == payload, f'{served}: source/download drift'
        assert audit['release_id'] == doc['release_id'] and audit['release_id'].endswith('-20261106'), served
        expected.add(served)
    core_audit = json.loads((REVIEW_1106/'core-matrix-export-audit.json').read_text())
    for name, digest in core_audit['csv_sha256'].items():
        assert sha(root/'data'/name) == digest, f'Unreviewed core-matrix CSV {name}'
        expected.add(name)
    for served, digest in core_audit['released_file_unchanged'].items():
        assert sha(root/'data'/served) == digest, f'{served} changed under the core matrix'
    fc_audit = json.loads((REVIEW_1106/'foundation-checkpoints-export-audit.json').read_text())
    for rel, digest in fc_audit['released_files_unchanged'].items():
        path = root/'data'/rel.removeprefix('site/public/data/') if rel.startswith('site/public/data/') else PROJECT/rel
        assert sha(path) == digest, f'{rel} changed under the foundation checkpoints'
    reg_1106 = json.loads((REVIEW_1106/'register/open-register-export-audit.json').read_text())
    assert sha(root/'data/open-register-20261106.csv') == reg_1106['csv_sha256'], 'Unreviewed register CSV (20261106)'
    expected.add('open-register-20261106.csv')
    prev = reg_1106['previous_version']
    assert prev['release_id'] == reg_1028['release_id'] and prev['served_unchanged'] is True, 'Register: previous version (20261028)'
    assert sha(root/'data/open-register-20261028.json') == prev['json_sha256'], 'Register JSON 20261028 changed'
    assert sha(root/'data/open-register-20261028.csv') == prev['csv_sha256'], 'Register CSV 20261028 changed'
    assert json.loads((root/'data/open-register-20261106.json').read_text())['status'] == 'frozen', 'Register 20261106: not frozen'
    pages_1106 = release_1106_pages(root)
    # The 2026-11-22 release: seven result/register exports, eight core-matrix CSVs and the 20261122 register CSV.
    for served, audit_path, manifest_path in RELEASE_1122:
        audit = json.loads((REVIEW_1122/audit_path).read_text())
        payload = (root/'data'/served).read_bytes()
        doc = json.loads(payload)
        assert audit['status'] == 'pass', f'{served}: its audit did not pass'
        assert sha(root/'data'/served) == audit['export_sha256'], f'Unreviewed download {served}'
        assert sha(REVIEW_1122/manifest_path) == audit['manifest_sha256'], f'{served}: manifest is not the audited one'
        assert (PROJECT/'site/src/data'/served).read_bytes() == payload, f'{served}: source/download drift'
        assert audit['release_id'] == doc['release_id'] and audit['release_id'].endswith('-20261122'), served
        expected.add(served)
    cm22_audit = json.loads((REVIEW_1122/'core-matrix-export-audit.json').read_text())
    for name, digest in cm22_audit['csv_sha256'].items():
        assert sha(root/'data'/name) == digest, f'Unreviewed core-matrix-20261122 CSV {name}'
        expected.add(name)
    reg_1122 = json.loads((REVIEW_1122/'register/open-register-export-audit.json').read_text())
    assert sha(root/'data/open-register-20261122.csv') == reg_1122['csv_sha256'], 'Unreviewed register CSV (20261122)'
    expected.add('open-register-20261122.csv')
    assert json.loads((root/'data/open-register-20261122.json').read_text())['status'] == 'frozen', 'Register 20261122: not frozen'
    for lang in ('', '/zh'):
        for page in ('/topics/online-streaming/', '/topics/code-modulated-vep/', '/topics/pretraining-exposure/'):
            html = root/(lang + page).lstrip('/')/'index.html'
            assert html.is_file() and html.with_suffix('.md').is_file(), f'release 20261122: no page {lang}{page}'
    # The currently served 2026-11-29 exports, register CSV, and five new bilingual topics.
    for served, audit_path, manifest_path in RELEASE_1129:
        audit = json.loads((REVIEW_1129/audit_path).read_text())
        manifest = json.loads((REVIEW_1129/manifest_path).read_text())
        payload = (root/'data'/served).read_bytes()
        doc = json.loads(payload)
        assert audit['status'] == 'pass', f'{served}: its audit did not pass'
        audit_sha = audit.get('export_sha256') or audit['sha256']
        assert sha(root/'data'/served) == audit_sha, f'Unreviewed download {served}'
        if 'manifest_sha256' in audit:
            assert sha(REVIEW_1129/manifest_path) == audit['manifest_sha256'], f'{served}: manifest is not the audited one'
        else:
            assert manifest['sha256'] == audit_sha, f'{served}: manifest sha disagrees with audit'
        assert (PROJECT/'site/src/data'/served).read_bytes() == payload, f'{served}: source/download drift'
        assert manifest['release_id'] == doc['release_id'] and doc['release_id'].endswith('-20261129'), served
        expected.add(served)
    assert not (root/'data'/multimodal.OLD_FILE).exists(), 'Withdrawn multimodal download is still served'
    corrected = multimodal.verify_successor(root/'data'/multimodal.FILE)
    assert (PROJECT/'site/src/data'/multimodal.FILE).read_bytes() == corrected, 'Multimodal correction source/download drift'
    cohort_guard.assert_valid_cohorts(
        json.loads(corrected),
        label=multimodal.FILE,
        allowed_single_paths=('$.falcon_h2_intracortical_drift',),
    )
    expected.add(multimodal.FILE)
    reg_1129 = json.loads((REVIEW_1129/'register/open-register-export-audit.json').read_text())
    assert sha(root/'data/open-register-20261129.csv') == reg_1129['csv_sha256'], 'Unreviewed register CSV (20261129)'
    expected.add('open-register-20261129.csv')
    assert json.loads((root/'data/open-register-20261129.json').read_text())['status'] == 'frozen', 'Register 20261129: not frozen'
    for lang in ('', '/zh'):
        for page in ('/topics/model-scaling/', '/topics/neural-or-artifact/', '/topics/online-adaptation/',
                     '/topics/auditory-attention/', '/topics/who-does-not-respond/'):
            html = root/(lang + page).lstrip('/')/'index.html'
            assert html.is_file() and html.with_suffix('.md').is_file(), f'release 20261129: no page {lang}{page}'
    errata_name = 'errata-20261130.json'
    errata_bytes = (root/'data'/errata_name).read_bytes()
    assert errata_bytes == (PROJECT/'site/src/data'/errata_name).read_bytes(), 'Erratum source/download drift'
    errata = json.loads(errata_bytes)
    assert errata['schema_version'] == 'bci-report-errata-v1'
    for scope in ('dataset_labels', 'beta_split'):
        assert errata[scope]['file'] in expected, f'Erratum refers to an unpublished file: {scope}'
    expected.add(errata_name)
    protocol_audit_name = 'protocol-audit-20261201.json'
    protocol_audit_bytes = (root/'data'/protocol_audit_name).read_bytes()
    assert protocol_audit_bytes == (PROJECT/'site/src/data'/protocol_audit_name).read_bytes(), 'Protocol audit source/download drift'
    assert protocol_audit_bytes == (PROJECT/'research/site_release_20261201'/protocol_audit_name).read_bytes(), 'Unreviewed protocol audit bytes'
    protocol_audit = json.loads(protocol_audit_bytes)
    assert protocol_audit['release_id'] == 'protocol-audit-20261201'
    assert set(protocol_audit['ssvep']) == {'beta', 'wearable'} and set(protocol_audit['replay']) == {'eegmat'}
    assert len(protocol_audit['ssvep']['wearable']['matched_harmonic_front_end_contrasts']['rows']) == 2
    assert len(protocol_audit['replay']['eegmat']['blocked_replay']['contrasts']) == 3
    for cohort in (protocol_audit['ssvep']['beta']['participants'], protocol_audit['ssvep']['wearable']['participants'],
                   protocol_audit['replay']['eegmat']['people']):
        assert type(cohort) is int and cohort > 1, 'Protocol audit scores require more than one participant'
    cohort_guard.assert_valid_cohorts(protocol_audit, label=protocol_audit_name)
    expected.add(protocol_audit_name)
    cog_bci_bytes = (root/'data'/cog_bci.FILENAME).read_bytes()
    assert cog_bci_bytes == cog_bci.serialized_export(), 'COG-BCI audit does not match its receipts'
    assert cog_bci_bytes == (PROJECT/'site/src/data'/cog_bci.FILENAME).read_bytes(), 'COG-BCI audit source/download drift'
    expected.add(cog_bci.FILENAME)
    intake_bytes = (root/'data'/source_intake.FILENAME).read_bytes()
    assert intake_bytes == source_intake.serialized_export(), 'Source intake differs from the metadata receipts'
    assert intake_bytes == (PROJECT/'site/src/data'/source_intake.FILENAME).read_bytes(), 'Source intake source/download drift'
    expected.add(source_intake.FILENAME)
    benchmark_bytes = (root/'data'/external_benchmarks.FILENAME).read_bytes()
    assert benchmark_bytes == external_benchmarks.serialized_export(), 'External benchmark results differ from the measured evidence'
    assert benchmark_bytes == (PROJECT/'site/src/data'/external_benchmarks.FILENAME).read_bytes(), 'External benchmark source/download drift'
    three_study_bytes = (root/'data'/three_studies.FILENAME).read_bytes()
    assert three_study_bytes == three_studies.serialized_export(), 'Three-study download differs from the pinned evidence'
    assert three_study_bytes == (PROJECT/'site/src/data'/three_studies.FILENAME).read_bytes(), 'Three-study source/download drift'
    expected.update((external_benchmarks.FILENAME, three_studies.FILENAME))
    manifest_1210 = json.loads((REVIEW_1210/'manifest.json').read_text())
    for fname in RELEASE_1210_RESULTS:
        fbytes = (root/'data'/fname).read_bytes()
        assert fbytes == (PROJECT/'site/src/data'/fname).read_bytes(), f'{fname}: source/download drift'
        assert sha(root/'data'/fname) == manifest_1210['files'][fname]['sha256'], f'Unreviewed 2026-12-10 download {fname}'
        cohort_guard.assert_valid_cohorts(json.loads(fbytes), label=fname)
        expected.add(fname)
    for reg_name in ('open-register-20261210.json', 'open-register-20261210.csv'):
        assert sha(root/'data'/reg_name) == manifest_1210['files'][reg_name]['sha256'], f'Unreviewed 2026-12-10 register {reg_name}'
        expected.add(reg_name)
    assert (PROJECT/'site/src/data/open-register-20261210.json').read_bytes() == (root/'data/open-register-20261210.json').read_bytes(), 'Register 20261210 source/download drift'
    assert json.loads((root/'data/open-register-20261210.json').read_text())['status'] == 'frozen', 'Register 20261210: not frozen'
    for lang in ('', '/zh'):
        html = root/(lang + '/topics/eeg-ecg-fusion/').lstrip('/')/'index.html'
        assert html.is_file() and html.with_suffix('.md').is_file(), f'release 20261210: no page {lang}/topics/eeg-ecg-fusion/'
    manifest_1219 = json.loads((REVIEW_1219/'manifest.json').read_text())
    for fname in RELEASE_1219_RESULTS:
        fbytes = (root/'data'/fname).read_bytes()
        assert fbytes == (PROJECT/'site/src/data'/fname).read_bytes(), f'{fname}: source/download drift'
        assert sha(root/'data'/fname) == manifest_1219['files'][fname]['sha256'], f'Unreviewed 2026-12-19 download {fname}'
        cohort_guard.assert_valid_cohorts(json.loads(fbytes), label=fname)
        expected.add(fname)
    for reg_name in ('open-register-20261219.json', 'open-register-20261219.csv'):
        assert sha(root/'data'/reg_name) == manifest_1219['files'][reg_name]['sha256'], f'Unreviewed 2026-12-19 register {reg_name}'
        expected.add(reg_name)
    assert (PROJECT/'site/src/data/open-register-20261219.json').read_bytes() == (root/'data/open-register-20261219.json').read_bytes(), 'Register 20261219 source/download drift'
    assert json.loads((root/'data/open-register-20261219.json').read_text())['status'] == 'frozen', 'Register 20261219: not frozen'
    for lang in ('', '/zh'):
        for page in ('/topics/identity-and-privacy/', '/topics/cross-dataset-transfer/',
                     '/topics/electrode-failure/', '/topics/readout-and-finetuning/',
                     '/methods/eeg-decoder-tests/'):
            html = root/(lang + page).lstrip('/')/'index.html'
            assert html.is_file() and html.with_suffix('.md').is_file(), f'release 20261219: no page {lang}{page}'
    catalog_path = root/'catalog.json'
    assert catalog_path.is_file(), 'Missing generated /catalog.json'
    catalog = json.loads(catalog_path.read_text())
    assert catalog['schema_version'] == 'bci-report-catalog-v1', 'Unexpected catalog schema'
    catalog_names = {entry['file'] for entry in catalog['files']}
    assert catalog_names == expected, f'Catalog differs from expected downloads: extra={sorted(catalog_names - expected)}, missing={sorted(expected - catalog_names)}'
    for entry in catalog['files']:
        fbytes = (root/'data'/entry['file']).read_bytes()
        assert entry['bytes'] == len(fbytes) and entry['sha256'] == hashlib.sha256(fbytes).hexdigest(), f"Catalog checksum mismatch: {entry['file']}"
    assert (root/'CITATION.cff').read_bytes() == (PROJECT/'CITATION.cff').read_bytes(), 'Root CITATION.cff mirror drift'
    assert (root/'llms-summary.txt').is_file() and (root/'llms-core.txt').is_file() and (root/'zh/llms.txt').is_file() and (root/'zh/llms-summary.txt').is_file(), 'Missing llms summary/core/zh files'
    actual = {p.name for p in (root/'data').iterdir()}
    assert actual == expected, f'Download inventory differs: extra={sorted(actual - expected)}, missing={sorted(expected - actual)}'
    cli_zip = root/'reproduce/bci-report-protocol-audit-20261201.zip'
    cli_members = {'LICENSE', 'pipeline/tests/test_protocol_audit.py'}
    cli_members.update(p.relative_to(PROJECT).as_posix() for p in (PROJECT/'pipeline/protocol_audit').rglob('*')
                       if p.is_file() and p.suffix in {'.py', '.md', '.json'})
    with ZipFile(cli_zip) as bundle:
        assert sorted(bundle.namelist()) == sorted(cli_members), 'Unexpected protocol audit bundle member'
        for member in cli_members:
            assert bundle.read(member) == (PROJECT/member).read_bytes(), f'Protocol audit bundle drift: {member}'
    checked_archives = {cli_zip}
    for protocol, builder in (('beta-8ch', beta_bundle), ('arithmetic-rest', eegmat_bundle)):
        archive = root/'reproduce'/builder.BUNDLE_NAME
        assert archive.read_bytes() == builder.bundle_bytes(), f'Scorer archive drift: {archive}'
        for prefix in ('', 'zh'):
            for route in (f'protocols/{protocol}', 'benchmark'):
                page = root/prefix/route/'index.html'
                assert f'href="/reproduce/{archive.name}"' in page.read_text(), f'Scorer download missing: {page}'
        checked_archives.add(archive)
    files = sorted((p for p in root.rglob('*') if p.is_file()), key=lambda p: str(p))
    # Path roots, not one machine's spellings. The list used to name this
    # operator's home directory and external volume, which made the check both
    # narrower than it should be and a leak of the thing it exists to catch.
    # `dist/` carries no absolute path of any kind, so the broad form has room.
    forbidden = ['subjectResults','/Users/','/Volumes/','/home/','C:\\',
                 'train_subjects','test_subjects','y_true','y_pred']
    for path in files:
        assert not path.is_symlink(), f'symlink in payload: {path}'
        if path in checked_archives:
            continue
        assert path.suffix in TEXT_SUFFIXES | BINARY_SUFFIXES or path.name in CONTROL_FILES, path
        if path.suffix in BINARY_SUFFIXES:
            continue
        content = path.read_text()
        assert not WITHDRAWN_MULTIMODAL_LINK.search(unescape(content)), (path, 'withdrawn multimodal link')
        assert not WITHDRAWN_MULTIMODAL_FIELD.search(content), (path, 'withdrawn Brain Treebank field')
        # A web address is not a filesystem path: the SEED terms page lives at bcmi.sjtu.edu.cn/home/seed/ (2026-10-20).
        assert not any(term in re.sub(r'https?://[^\s"\'<>]+', '', content) for term in forbidden), path
        # Private path roots (/mnt, /root, /private, ...), host and volume words and the thread commenter, everywhere.
        assert not thread_hits(content, strict=False), (path, thread_hits(content, strict=False))
        assert not re.search(r'ICLR\s*2027', content, re.IGNORECASE), path      # D4: nothing tied to those submissions
        assert not re.search(r'\bsub-\d{2,}\b',content), path
        if path.suffix=='.json': validate_public(json.loads(content))
    nsp_surfaces = nsp_guard_scan(root, [path for path in files if path not in checked_archives])
    multimodal.verify_public_tree(root)
    for path in root.rglob('*.html'):
        for href in re.findall(r'href="(/[^"#]*)', path.read_text()):
            target = root/href.lstrip('/')
            assert target.exists() or target.with_suffix('.html').exists() or (target/'index.html').exists(), (path,href)
    assert json.loads((PROJECT/'site/src/data/mvp.json').read_text()) == snapshot
    return {
        'status':'pass', 'releaseId':snapshot['releaseId'], 'files':len(files),
        'downloadFiles':len(expected), 'comparisons':snapshot['coverage']['displayedComparisons'],
        'protocols':len(snapshot['tracks']),
        'deploymentTopics':topic_snapshot['coverage'],
        'checks':['explicit download inventory','cohort-only JSON schema','no participant IDs or local paths in built assets',
                  'local links resolve','source snapshot equals download snapshot','no waveform or model files',
                  'topic payload reproduced from pinned reviewed inputs and matches page/download copies',
                  ('evidence-update payload reproduced from its own manifest and audit' if evidence_rederived
                   else 'evidence-update payload matched to its audit hash (private inputs not present)'),
                  ('clinical-update payload reproduced from its own manifest and audit' if clinical_rederived
                   else 'clinical-update payload matched to its audit hash (private inputs not present)'),
                  ('context-update payload reproduced from its own manifest and audit' if context_rederived
                   else 'context-update payload matched to its audit hash (private inputs not present)'),
                  ('adaptation-update payload reproduced from its own manifest and audit' if adaptation_rederived
                   else 'adaptation-update payload matched to its audit hash (private inputs not present)'),
                  ('extension-update payload reproduced from its own manifest and audit' if extension_rederived
                   else 'extension-update payload matched to its audit hash (private inputs not present)'),
                  ('large-source-update payload reproduced from its own manifest and audit' if large_source_rederived
                   else 'large-source-update payload matched to its audit hash (private inputs not present)'),
                  ('reliable-decisions-update payload reproduced from its own manifest and audit' if reliable_rederived
                   else 'reliable-decisions-update payload matched to its audit hash (private inputs not present)'),
                  ('foundation-models-update payload and CSVs reproduced from their own manifest and audit' if foundation_rederived
                   else 'foundation-models-update payload and CSVs matched to their audit hashes (private inputs not present)'),
                  ('shared-representation-update payload reproduced from its own manifest and audit' if shared_rederived
                   else 'shared-representation-update payload matched to its audit hash (private inputs not present)'),
                  ('later-sessions-update payload reproduced from its own manifest, and its independent audit re-run'
                   if later_rederived
                   else 'later-sessions-update payload matched to its audit hash (private inputs not present)'),
                  ('questions-in-language-update payload and wordings reproduced from their own manifest, and their '
                   'independent audit re-run' if qil_rederived
                   else 'questions-in-language-update payload and wordings matched to their audit hashes (private inputs not present)'),
                  ('beyond-scalp-update payload reproduced from its own manifest, and its independent audit re-run'
                   if beyond_rederived
                   else 'beyond-scalp-update payload matched to its audit hash (private inputs not present)'),
                  ('pilot-studies-update payload reproduced from its own manifest, and its independent audit re-run'
                   if pilot_rederived
                   else 'pilot-studies-update payload matched to its audit hash (private inputs not present)'),
                  ('eegpt-core-update payload reproduced from its own manifest, and its independent audit re-run'
                   if eegpt_rederived
                   else 'eegpt-core-update payload matched to its audit hash (private inputs not present)'),
                  'the 2026-10-28 release: four result payloads and the 20261028 register JSON and CSV matched to their '
                  'audits and manifests, source and download copies identical; the released SSVEP file, the 20261020 '
                  'register files and data-quality-update.json kept to the bytes those audits name',
                  f'the 2026-10-28 pages present in English and Chinese with their Markdown copies ({len(pages_1028)}), '
                  'with every anchor and pointer their payloads place and the register pages linking the newest file',
                  'the 2026-11-06 release: the served result payloads, the core-matrix CSVs and the 20261106 register '
                  'JSON and CSV matched to their audits and manifests, source and download copies identical; the released '
                  'core and foundation-model files and the 20261028 register files kept to the bytes those audits name; '
                  'the register frozen, never provisional',
                  f'the 2026-11-06 pages present in English and Chinese with their Markdown copies ({len(pages_1106)}), '
                  'with every anchor and pointer their payloads place, the S7 article lines and the register pages '
                  'linking the newest file; nothing of the thread rule in the day\'s files (one exempt measured leaf)',
                  f'the NSP guard: sitewide digests absent from every built file; the NSP-scope digests, the checkpoint '
                  f'claim and the NSP plain-word list absent from the {nsp_surfaces} NSP surfaces, string by string; '
                  'the released EEGPT link unchanged on the pilot-studies copies',
                  'no private path root, host or volume word, thread commenter or embargoed submission reference in any built '
                  'file; no unqualified 55 in the 2026-10-28 files or on the SSVEP page',
                  'no symlinks in payload','hashes compared against the previous audit record',
                  'multimodal correction matches its manifest and the withdrawn download and links are absent'],
        'built_artifact_sha256':{str(p.relative_to(root)):hashlib.sha256(p.read_bytes()).hexdigest() for p in files},
    }


def compare_with_previous(result):
    """Report how the payload differs from the recorded build, if there is one."""
    if not AUDIT.exists():
        return None
    previous = json.loads(AUDIT.read_text()).get('built_artifact_sha256', {})
    current = result['built_artifact_sha256']
    return {
        'added': sorted(set(current) - set(previous)),
        'removed': sorted(set(previous) - set(current)),
        'changed': sorted(k for k in set(current) & set(previous) if current[k] != previous[k]),
    }


if __name__=='__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--accept', action='store_true',
                    help='adopt the current build as the recorded one after an intended change')
    args = ap.parse_args()

    result = check(PROJECT/'site/dist')
    drift = compare_with_previous(result)
    if drift and any(drift.values()) and not args.accept:
        print(json.dumps({'status':'drift','drift':drift}, indent=2))
        raise SystemExit(
            'Built payload differs from the recorded build. Review the difference above, '
            'then re-run with --accept to adopt it.')
    if args.accept or drift is None:
        AUDIT.write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({k:v for k,v in result.items() if k!='built_artifact_sha256'}))
