"""Tests for nsp_guard.py (owner decisions D36 and D63; Release Layout Plan M34, M35, M43).

    cd pipeline/publication && python3 -m unittest test_nsp_guard -v

The refused tokens are never spelled here: the inventory tests read them from the local NSP inventory at test time
(skipped when it is absent), and the number test finds the paper's number by its digest.
"""
from __future__ import annotations

import hashlib
import json
import re
import shutil
import subprocess
import unittest
from pathlib import Path

import nsp_guard as g

ROOT = Path(__file__).resolve().parents[2]
INVENTORY = ROOT / 'research/site_round_20261105/NSP Inventory.md'
JS = ROOT / 'site/scripts/checks/nsp-guard.mjs'
EEGPT = 'https://openreview.net/forum?id=XNiFuoqTuD'

PROSE = [
    'The local model follows the paper’s MIT-licensed reference code.',
    '本地模型依照论文附带的 MIT 许可参考代码实现。',
    'NSP is at step 3, with no checkpoint found in the sources checked.',
    'NSP 位于第 3 步，在核查过的来源中没有找到检查点',
    'Neural State Prediction (arXiv:2609.31167v1): a panel of its own after the counted pilots.',
    'The study’s records mark it complete, independently audited and checked for interpretation; they do not '
    'themselves authorise publication.',
    'A corrected auditor, checked independently, then passed all 60 jobs in double precision with the same tolerances.',
    'Code: MIT (reference code, not linked). Weights: not found.',
    'A preview of the panel; the payload key interpretation_sha256 and the legacy key review_sha256.',
    'Balanced accuracy 63.94 on 14 datasets; 2.2 M segments; 30 downstream datasets.',
]


def section(sid: str, body: str) -> str:
    return f'<section class="topic-section" id="{sid}" aria-labelledby="{sid}-heading"><h2 id="{sid}-heading">Heading</h2>{body}</section>'


def archive_entry(rid: str, summary: str, note: str = 'Not published: per-seed values.') -> str:
    return (f'<article class="release-entry" id="{rid}"><header><time datetime="2026-11-06">6 November 2026</time>'
            f'<code>{rid}</code></header><p class="release-summary">{summary}</p>'
            '<p class="release-meta"><strong>Pages</strong> <a href="/topics/pilot-studies/">Pilot studies</a></p>'
            f'<p class="release-meta"><strong>Notes</strong> {note}</p>'
            '<p class="release-meta"><strong>Review manifest SHA-256</strong> <code class="hash">' + 'ab' * 32 + '</code></p>'
            '<div class="topic-table scroll release-files"><table><thead><tr><th scope="col">File</th></tr></thead>'
            '<tbody><tr><th scope="row">nsp-components-update.json</th></tr></tbody></table></div></article>')


def inventory_tokens() -> dict[str, str]:
    """Digest → token for every guard digest whose token occurs in the inventory (read here, never written)."""
    text = INVENTORY.read_text(encoding='utf-8')
    return {g.digest(t): t for t in g.tokens(text) if g.digest(t) in g.NSP_SCOPE}


class Digests(unittest.TestCase):
    def test_shape(self):
        self.assertEqual(len(g.SITEWIDE), 3)
        self.assertEqual(len(g.NSP_SCOPE), 8)
        self.assertTrue(g.SITEWIDE < g.NSP_SCOPE)
        for d in g.NSP_SCOPE:
            self.assertRegex(d, r'^[0-9a-f]{64}$')

    def test_js_twin_has_the_same_digests(self):
        js = JS.read_text(encoding='utf-8')
        site = js[js.index('export const SITEWIDE'):js.index('export const NSP_SCOPE')]
        scope = js[js.index('export const NSP_SCOPE'):js.index('const PREFIX')]
        self.assertEqual(set(re.findall(r"'([0-9a-f]{64})'", site)), set(g.SITEWIDE))
        self.assertEqual(set(re.findall(r"'([0-9a-f]{64})'", site + scope)), set(g.NSP_SCOPE))

    def test_no_plain_token_in_this_tree(self):
        # The guard, its twin and this test spell no refused token (the EEGPT link aside, which names the review site).
        for p in (Path(g.__file__), JS, Path(__file__)):
            text = p.read_text(encoding='utf-8').replace(EEGPT, '')
            self.assertEqual(g.refused(text, 'nsp'), set(), p.name)


@unittest.skipUnless(INVENTORY.exists(), 'the local NSP inventory is not present')
class FromInventory(unittest.TestCase):
    """Synthetic strings built at test time from the inventory's own tokens."""

    @classmethod
    def setUpClass(cls):
        cls.found = inventory_tokens()

    def test_every_digest_is_a_token_of_the_inventory(self):
        self.assertEqual(set(self.found), set(g.NSP_SCOPE))

    def test_synthetic_strings_are_refused(self):
        for d, tok in self.found.items():
            for s in (f'See {tok} for the details.', f'({tok.upper()})', f'https://{tok}/x?y=1', f'"{tok}",',
                      f'mirror.{tok}.org/path'):
                self.assertIn(d[:g.PREFIX], g.refused(s, 'nsp'), d[:8])
                if d in g.SITEWIDE:
                    self.assertIn(d[:g.PREFIX], g.refused(s, 'site'), d[:8])
                else:
                    self.assertEqual(g.refused(s, 'site'), set(), d[:8])

    def test_findings_never_hold_the_token(self):
        for tok in self.found.values():
            out = ' '.join(g.scan_json({'a': f'NSP {tok}'}) + g.string_findings(tok))
            self.assertNotIn(tok, out.lower())

    def test_repository_url_with_the_host(self):
        host = next(t for d, t in self.found.items() if d in g.SITEWIDE and t.count('.') >= 2)
        self.assertTrue(g.refused(f'https://{host}/api/repo/Some-Name-1234/files/'))


class Prose(unittest.TestCase):
    def test_ordinary_prose_passes(self):
        for s in PROSE:
            self.assertEqual(g.string_findings(s, 'nsp'), [], s)
            self.assertEqual(g.refused(s, 'site'), set(), s)

    def test_hex_hash_with_the_number_does_not_trip(self):
        number = next(n for n in (f'{i}' for i in range(100000)) if g.digest(n) in g.NSP_SCOPE)
        self.assertTrue(g.refused(f'the paper number {number} here', 'nsp'))
        self.assertTrue(g.refused(f'{number}.pdf', 'nsp'))
        h = hashlib.sha256(b'x').hexdigest()[:20] + number + 'e' * 20
        self.assertEqual(g.refused(h, 'nsp'), set())
        self.assertEqual(g.refused(f'sha256 {h}; prefix {number}abc', 'nsp'), set())
        self.assertEqual(g.refused(f'a decimal 3.{number} and 12.{number}5', 'nsp'), set())

    def test_checkpoint_claim_forms(self):
        for s in ('There is no released checkpoint.', 'No released checkpoint exists', 'the weights were never released',
                  '没有发布的检查点', '权重从未发布'):
            self.assertTrue(g.CHECKPOINT_CLAIM.search(s), s)
            self.assertIn('checkpoint-claim', g.string_findings(s, 'nsp'))
            self.assertNotIn('checkpoint-claim', g.string_findings(s, 'site'))
        self.assertIsNone(g.CHECKPOINT_CLAIM.search('with no checkpoint found in the sources checked'))

    def test_plain_words(self):
        for s in ('Review of the panel.', 'reviewed', 'two reviewers', 'interpretation-reviewed', 'REVIEWS', '经评审',
                  '审稿意见', 'the 中文review word'):
            self.assertTrue(g.NSP_PLAIN_WORDS.search(s), s)
        for s in ('review_sha256', 'preview', 'reviewing', 'independently audited and checked for interpretation',
                  'A corrected auditor, checked independently', '审核清单 SHA-256'):
            self.assertIsNone(g.NSP_PLAIN_WORDS.search(s), s)

    def test_names_nsp(self):
        for s in ('NSP panel', 'Neural State Prediction', 'nsp-components-update.json', 'arXiv 2609.31167', 'r-model-nsp'):
            self.assertTrue(g.names_nsp(s), s)
        for s in ('nsp_guard', 'transparency', 'the NSPX code', 'r-model-nsp-x'):
            self.assertFalse(g.names_nsp(s), s)


class Scopes(unittest.TestCase):
    def test_m34_eegpt_link_outside_passes_inside_fails(self):
        eegpt = f'<p>EEGPT: <a href="{EEGPT}" target="_blank" rel="noreferrer">paper ↗</a></p>'
        nsp = '<p>The local model follows the paper’s MIT-licensed reference code.</p>'
        page = section('orthosis', eegpt) + section('nsp-components', nsp)
        self.assertEqual(g.scan_html(page), [])
        page = section('orthosis', '<p>EEGPT.</p>') + section('nsp-components', nsp + eegpt)
        out = g.scan_html(page)
        self.assertTrue(out and all(f.startswith('section#nsp-components: token:') for f in out), out)

    def test_nested_sections_and_pointers(self):
        page = (section('nsp-components', '<section id="inner"><p>ok</p></section><p>Review of the panel.</p>')
                + '<p>Review elsewhere is out of scope.</p>'
                + '<p data-nsp-pointer="electrodes">See the <a href="/topics/pilot-studies/#nsp-components">NSP panel</a>.</p>'
                + '<p class="protocol-note" data-lp-caveat="reproduction">It reproduces the NSP panel’s comparator; reviewed.</p>')
        out = g.scan_html(page)
        self.assertIn('section#nsp-components: plain-word', out)
        self.assertIn('[data-lp-caveat="reproduction"]: plain-word', out)
        self.assertFalse(any(f.startswith('[data-nsp-pointer]') for f in out), out)
        self.assertEqual(len(out), 2, out)

    def test_word_split_by_inline_markup(self):
        page = section('nsp-components', '<p><a href="/x">Paper</a><small>Review status</small> and <b>re</b>viewed</p>')
        self.assertIn('section#nsp-components: plain-word', g.scan_html(page))

    def test_m43_archive_labels_out_of_scope(self):
        rid = 'nsp-components-update-20261106'
        ok = archive_entry(rid, 'NSP components: a panel of its own after the counted pilots, independently audited and '
                                'checked for interpretation.')
        self.assertEqual(g.scan_html(ok), [])
        zh = ok.replace('<strong>Review manifest SHA-256</strong>', '<strong>审核清单 SHA-256</strong>').replace(
            '<strong>Notes</strong>', '<strong>说明</strong>')
        self.assertEqual(g.scan_html(zh), [])
        bad = archive_entry(rid, 'NSP components, audited and interpretation-reviewed.')
        self.assertEqual(g.scan_html(bad), [f'#{rid} p.release-summary: plain-word'])
        bad_note = archive_entry(rid, 'NSP components.', note='Reviewed twice.')
        self.assertEqual(g.scan_html(bad_note), [f'#{rid} Notes: plain-word'])
        other = archive_entry('ssvep-followups-update-20261028', 'Reviewed, as every entry is.')
        self.assertEqual(g.scan_html(other), [])

    def test_release_index_line_and_register_row(self):
        rid = 'open-register-update-20261106'
        li = f'<ul class="release-ids"><li id="{rid}"><a href="/releases/archive/#{rid}"><code>{rid}</code></a></li></ul>'
        self.assertEqual(g.scan_html(li), [])
        self.assertEqual(g.scan_html(li.replace('</a></li>', '</a> never released</li>')), [f'li#{rid}: checkpoint-claim'])
        row = ('<table><thead><tr><th>Model</th></tr></thead><tbody><tr id="r-model-nsp"><th scope="row">NSP</th>'
               '<td>Code: <code>MIT (reference code, not linked)</code></td></tr>'
               '<tr id="r-model-eeg-fm-masking"><td>reviewed</td></tr></tbody></table>')
        self.assertEqual(g.scan_html(row), [])
        self.assertEqual(g.scan_html(row.replace('not linked)', 'not linked) Review')), ['tr#r-model-nsp: plain-word'])

    def test_per_string_json(self):
        passes = {'decisions': {'D36': 'NSP is cited by its arXiv v1 record (2609.31167) only.',
                                'D99': 'Every export was reviewed.'}}
        self.assertEqual(g.scan_json(passes), [])
        fails = {'decisions': {'D36': 'NSP (2609.31167) was reviewed.'}}
        self.assertEqual(g.scan_json(fails), ['$.decisions.D36: plain-word'])
        self.assertEqual(g.scan_json({'a': 'reviewed'}, nsp_file=True), ['$.a: plain-word'])
        self.assertEqual(g.scan_json({'review_sha256': 'NSP'}), [])

    def test_markdown_stretch(self):
        md = '# Page\n\n## Before\nReview here is out of scope.\n\n## NSP heading\nText.\n\n### Sub\nMore.\n\n## After\nReview.\n'
        stretch = g.md_stretch(md, 'NSP heading')
        self.assertEqual(stretch, '## NSP heading\nText.\n\n### Sub\nMore.\n')
        self.assertEqual(g.scan_text('md', stretch), [])
        self.assertIsNone(g.md_stretch(md, 'Missing'))
        page = section('nsp-components', '<p>x</p>').replace('>Heading<', '>NSP heading<')
        self.assertEqual(g.section_heading(page, 'nsp-components'), 'NSP heading')

    def test_llms_paragraphs(self):
        text = (f'EEGPT on the orthosis pilot: {EEGPT}\n\nNeural State Prediction (arXiv 2609.31167): a panel of its own.'
                '\n\nOther paragraph, reviewed.\n')
        paras = g.llms_paragraphs(text)
        self.assertEqual(len(paras), 1)
        self.assertEqual(g.scan_text('llms', paras[0]), [])
        both = f'Neural State Prediction beside EEGPT ({EEGPT}).'
        self.assertTrue(g.scan_text('llms', g.llms_paragraphs(both)[0]))

    def test_feed_entry(self):
        rid = 'nsp-components-update-20261106'
        content = ('&lt;p&gt;NSP summary.&lt;/p&gt;&lt;p&gt;Not published: per-seed values.&lt;/p&gt;'
                   '&lt;p&gt;Pages: &lt;a href=&quot;https://bci.report/topics/pilot-studies/&quot;&gt;Pilot studies'
                   '&lt;/a&gt;&lt;/p&gt;&lt;ul&gt;&lt;li&gt;nsp-components-update.json&lt;/li&gt;&lt;/ul&gt;')
        xml = (f'<feed>\n  <entry>\n    <title>{rid} (2026-11-06)</title>\n    <summary>NSP summary.</summary>\n'
               f'    <content type="html">{content}</content>\n  </entry>\n</feed>\n')
        self.assertEqual(g.feed_entry_texts(xml, rid),
                         [f'{rid} (2026-11-06)', 'NSP summary.', 'NSP summary.', 'Not published: per-seed values.'])
        self.assertEqual(g.feed_entry_texts(xml, 'other-20261106'), [])


@unittest.skipUnless(shutil.which('node'), 'node is not installed')
class JsTwin(unittest.TestCase):
    """The same strings and fixtures through site/scripts/checks/nsp-guard.mjs give the same answers."""

    def run_js(self, payload: dict) -> dict:
        prog = ("import * as g from %s;\n"
                "let s='';process.stdin.on('data',d=>s+=d).on('end',()=>{const p=JSON.parse(s);\n"
                "process.stdout.write(JSON.stringify({tokens:p.strings.map(x=>[...g.tokens(x)].sort()),\n"
                "findings:p.strings.map(x=>g.stringFindings(x,'nsp')),site:p.strings.map(x=>[...g.refused(x)].sort()),\n"
                "html:p.pages.map(x=>g.scanHtml(x))}));});") % json.dumps(JS.as_uri())
        out = subprocess.run(['node', '--input-type=module', '-e', prog], input=json.dumps(payload), text=True,
                             capture_output=True, check=True)
        return json.loads(out.stdout)

    def test_parity(self):
        strings = PROSE + ['interpretation-reviewed', 'never released', 'a.b..c.d', '..x..', '3.25 and 1.2.3',
                           'Ünïcode İstanbul review', EEGPT, 'v1.2.3.4.5.6.7.8.9']
        if INVENTORY.exists():
            strings += [f'x {t} y' for t in inventory_tokens().values()]
        rid = 'nsp-components-update-20261106'
        pages = [section('orthosis', f'<a href="{EEGPT}">x</a>') + section('nsp-components', '<p>ok</p>'),
                 section('nsp-components', f'<a href="{EEGPT}">x</a><p><b>re</b>viewed</p>'),
                 archive_entry(rid, 'interpretation-reviewed'), archive_entry(rid, 'fine', note='never released')]
        js = self.run_js({'strings': strings, 'pages': pages})
        self.assertEqual(js['tokens'], [sorted(g.tokens(s)) for s in strings])
        self.assertEqual(js['findings'], [g.string_findings(s, 'nsp') for s in strings])
        self.assertEqual(js['site'], [sorted(g.refused(s)) for s in strings])
        self.assertEqual(js['html'], [g.scan_html(p) for p in pages])


if __name__ == '__main__':
    unittest.main()
