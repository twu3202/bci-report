"""The commit gate (check_public_repo.py, plan M35): fixtures for each rule it applies and each exemption it allows.

The refused words are built from parts here, so this file does not spell what the gate refuses in prose.
"""
import json
import subprocess
import tempfile
import unittest
from pathlib import Path

import check_public_repo as G

HOST = 'trx' + '50'
PENDING = 'pend' + 'ing'
ICLR = 'IC' + 'LR 2027'
REVIEWED = 'review' + 'ed'


def rules(found):
    return {r for _, r in found}


def scan_value(rel, value, **kw):
    """One JSON file holding one string value."""
    kw.setdefault('new', False)
    kw.setdefault('counterpart', None)
    return G.scan_file(rel, json.dumps({'v': value}), **kw)[0]


class Repo:
    """A throwaway git repository with the main tree's ignore rule for review evidence."""

    def __init__(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        run = lambda *a: subprocess.run(['git', *a], cwd=self.root, check=True, capture_output=True)
        run('init', '-q')
        run('config', 'user.email', 'gate@example.org')
        run('config', 'user.name', 'gate')
        (self.root/'.gitignore').write_text('research/publication_review_*/evidence/\n')
        (self.root/'site').mkdir()
        (self.root/'site/VALIDATION.md').write_text(f'# Validation\n\nAn old line that names {ICLR}.\n')
        run('add', '.gitignore', 'site/VALIDATION.md')
        run('commit', '-q', '-m', 'base')
        self.base = subprocess.run(['git', 'rev-parse', 'HEAD'], cwd=self.root, capture_output=True,
                                   text=True).stdout.strip()

    def write(self, rel, text):
        path = self.root/rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
        return rel

    def close(self):
        self.tmp.cleanup()


class ValidationAddedLines(unittest.TestCase):
    """(a) In site/VALIDATION.md only the lines added since the base commit are read."""

    def test_old_line_passes_and_added_line_fails(self):
        repo = Repo()
        try:
            r = G.scan(['site/VALIDATION.md'], root=repo.root, base=repo.base)
            self.assertEqual(r['findings'], [])
            repo.write('site/VALIDATION.md', (repo.root/'site/VALIDATION.md').read_text() + f'\nA new line on {ICLR}.\n')
            r = G.scan(['site/VALIDATION.md'], root=repo.root, base=repo.base)
            self.assertEqual([f['rule'] for f in r['findings']], ['iclr-2027'])
            self.assertEqual(r['findings'][0]['where'], 'line 5')
        finally:
            repo.close()


class CodeAgainstValues(unittest.TestCase):
    """(b) Code defines the patterns, so it is read only for the sitewide digests; values and prose are read in full."""

    def test_code_passes(self):
        code = f"HOST = re.compile(r'{HOST}|\\b{PENDING}\\b')\n"
        self.assertEqual(G.scan_file('pipeline/publication/x.py', code, new=True, counterpart=None)[0], [])
        self.assertEqual(G.scan_file('site/scripts/checks/x.mjs', code, new=True, counterpart=None)[0], [])

    def test_values_and_prose_fail(self):
        self.assertIn('host-token', rules(scan_value('research/x.json', f'{HOST} CPU')))
        found = G.scan_file('docs-notes.md', f'# Notes\n\nThe sign-off is {PENDING}.\n', new=False, counterpart=None)[0]
        self.assertEqual(found, [('line 3', 'refused-text')])

    def test_fenced_code_in_markdown_is_not_prose(self):
        md = f'Text.\n\n```python\nHOST = "{HOST}"\n```\n'
        self.assertEqual(G.scan_file('notes.md', md, new=False, counterpart=None)[0], [])


class IgnoredPaths(unittest.TestCase):
    """(c) A git-ignored path is never committed, so it is skipped; the same content at a tracked path fails."""

    def test_evidence_skipped_tracked_fails(self):
        repo = Repo()
        try:
            body = json.dumps({'note': f'run on {HOST}'})
            a = repo.write('research/publication_review_20261106/evidence/capture.json', body)
            b = repo.write('research/publication_review_20261106/capture.json', body)
            r = G.scan([a, b], root=repo.root, base=repo.base)
            self.assertEqual(r['skipped_ignored'], [a])
            self.assertEqual({f['file'] for f in r['findings']}, {b})
        finally:
            repo.close()


class WebAddresses(unittest.TestCase):
    """(d) A web address is not a local path; a host token is refused even inside one."""

    def test_register_urls_pass(self):
        for url in ('https://bcmi.sjtu.edu.cn/home/seed/downloads.html', 'https://openvibe.inria.fr/private/datasets/dataset-1/',
                    'https://mahnob-db.eu/hci-tagging/media/doc/eula.pdf'):
            self.assertEqual(scan_value('site/src/data/x.json', url), [], url)

    def test_local_path_and_host_in_url_fail(self):
        self.assertIn('refused-text', rules(scan_value('site/src/data/x.json', '/home/someone/data')))
        self.assertIn('host-token', rules(scan_value('site/src/data/x.json', f'https://{HOST}.example.org/files/')))
        self.assertIn('host-token', rules(scan_value('site/src/data/x.json', 'ssh to hy-box.local first')))
        self.assertEqual(scan_value('site/src/data/x.json', '.claude/settings.local.json'), [])


class CarriedAndKnown(unittest.TestCase):
    """(e) The register's status field is known; a string carried byte-equal from the previous release's counterpart is
    already public, but only in that counterpart's successor file."""

    def test_recheck_signoff(self):
        doc = {'counts': {'hf': {'recheck_signoff': PENDING}}}
        self.assertEqual(G.scan_file('site/src/data/open-register-20261106.json', json.dumps(doc), new=True,
                                     counterpart=None)[0], [])
        self.assertIn('refused-text', rules(scan_value('site/src/data/open-register-20261106.json', f'a new {PENDING} note')))

    def test_carried_string_only_in_its_successor(self):
        note = f'Survey rows wait for a second check ({PENDING}).'
        prev = json.dumps({'population': {'note': note}, 'checks': [{'what': f'check text, {PENDING}'}]})
        now = json.dumps({'population': {'note': note}, 'checks': [{'what': f'check text, {PENDING}'}]})
        manifest = 'research/publication_review_20261106/register/open-register-release-manifest.json'
        audit = 'research/publication_review_20261106/register/open-register-export-audit.json'
        self.assertEqual(G.counterpart_of(manifest), manifest.replace('20261106', '20261028'))
        self.assertEqual(G.counterpart_of(audit), audit.replace('20261106', '20261028'))
        found, carried = G.scan_file(manifest, now, new=False, counterpart=prev)
        self.assertEqual((found, carried), ([], 2))
        self.assertEqual(G.scan_file(audit, now, new=False, counterpart=prev), ([], 2))
        # The same strings in a file with no counterpart are new prose and fail.
        self.assertIsNone(G.counterpart_of('research/publication_review_20261106/core-matrix-release-manifest.json'))
        found, carried = G.scan_file('research/publication_review_20261106/core-matrix-release-manifest.json', now,
                                     new=True, counterpart=None)
        self.assertEqual(carried, 0)
        self.assertEqual(rules(found), {'refused-text'})

    def test_counterparts(self):
        self.assertEqual(G.counterpart_of('site/public/data/open-register-20261106.csv'),
                         'site/public/data/open-register-20261028.csv')
        self.assertEqual(G.counterpart_of('research/publication_review_20261106/register/site-step-evidence-20261106.json'),
                         'research/publication_review_20261028/register/site-step-evidence-20261028.json')
        self.assertIsNone(G.counterpart_of('site/public/data/core-matrix-20261106.json'))


class BidsLabels(unittest.TestCase):
    """(f) In new files under the 20261106 review folder, a sub- label holding a digit fails; sub-band never does."""

    REL = 'research/publication_review_20261106/notes.json'

    def test_sub_bands_pass(self):
        for text in ('seven Chebyshev sub-bands', 'sub-band values', 'one sub-band'):
            self.assertEqual(scan_value(self.REL, text, new=True), [], text)

    def test_labels_with_a_digit_fail(self):
        for text in ('sub-01', 'from sub-P001 only'):
            self.assertIn('bids-label', rules(scan_value(self.REL, text, new=True)), text)

    def test_only_new_files_in_that_folder(self):
        self.assertEqual(scan_value(self.REL, 'sub-01', new=False), [])
        self.assertEqual(scan_value('research/publication_review_20261028/notes.json', 'sub-01', new=True), [])


class NspPerString(unittest.TestCase):
    """(g) The NSP plain-word list applies per string that names NSP, never per enclosing object; on an NSP-only file
    it applies to every value."""

    def test_per_string_not_per_object(self):
        doc = {'D36': 'NSP is cited by its arXiv v1 record (2609.31167) only.', 'D40': f'Rows were {REVIEWED} before.'}
        self.assertEqual(G.scan_file('research/publication_review_20261106/owner-decisions.json', json.dumps(doc),
                                     new=True, counterpart=None)[0], [])
        doc = {'x': f'The nsp-components panel was {REVIEWED}.'}
        found = G.scan_file('research/publication_review_20261106/x.json', json.dumps(doc), new=True, counterpart=None)[0]
        self.assertEqual(found, [('$.x', 'nsp-plain-word')])

    def test_nsp_only_file(self):
        doc = {'a': f'A block, {REVIEWED} twice.', 'b': 'Plain text.'}
        found = G.scan_file('research/publication_review_20261106/nsp-components-release-manifest.json', json.dumps(doc),
                            new=True, counterpart=None)[0]
        self.assertEqual(found, [('$.a', 'nsp-plain-word')])

    def test_markdown_paragraph_scope(self):
        md = (f'Neural State Prediction sits in its own panel.\nIt was {REVIEWED} here.\n\n'
              f'Another paragraph, {REVIEWED}, about EEGPT.\n')
        found = G.scan_file('notes.md', md, new=False, counterpart=None)[0]
        self.assertEqual(found, [('line 1', 'nsp-plain-word')])


class CitationRepository(unittest.TestCase):
    """(h) The repository address passes; a home path or an address naming the user fails."""

    def test_citation_values(self):
        user = 't' + 'wu'
        ok = f'repository-code: "https://github.com/{user}3202/bci-report"\n'
        self.assertEqual(G.scan_file('CITATION.cff', ok, new=False, counterpart=None)[0], [])
        bad = G.scan_file('CITATION.cff', f'path: /home/{user}/x\nmail: {user}@host\n', new=False, counterpart=None)[0]
        self.assertEqual(sorted(bad), [('line 1', 'host-token'), ('line 1', 'refused-text'),
                                       ('line 2', 'host-token'), ('line 2', 'refused-text')])


class NumericCsv(unittest.TestCase):
    """A purely numeric CSV cell is a measurement, not prose: the figure pattern does not apply to it."""

    def test_numeric_cells_skipped_text_cells_read(self):
        text = 'model,value,note\nA,0.55,ok\nB,55,fine\n'
        self.assertEqual(G.scan_file('site/public/data/x.csv', text, new=True, counterpart=None)[0], [])
        bad = G.scan_file('site/public/data/x.csv', f'model,note\nA,{PENDING}\n', new=True, counterpart=None)[0]
        self.assertEqual(bad, [('row 2 col 2', 'refused-text')])


class OwnerFileShape(unittest.TestCase):
    """Manifests quote the neutral copy; the local owner file appears only as an informational hash."""

    REL = 'research/publication_review_20261106/x-release-manifest.json'

    def test_shapes(self):
        good = {'approval': {'ownerDecisions': {'file': 'research/publication_review_20261106/owner-decisions.json',
                                                'quoted': {'D36': 'text'}},
                             'local': {'file': G.OWNER_LOCAL, 'sha256_when_quoted': '0' * 64, 'kept_local': True,
                                       'informational': True}}}
        self.assertEqual(G.scan_file(self.REL, json.dumps(good), new=True, counterpart=None)[0], [])
        bad = {'approval': {'source': G.OWNER_LOCAL, 'sha256': '0' * 64}}
        self.assertEqual(rules(G.scan_file(self.REL, json.dumps(bad), new=True, counterpart=None)[0]),
                         {'owner-local-file-shape'})


class CommitMessageAndReport(unittest.TestCase):
    """(9) The commit message is read; (10) the report names rule ids, never the matched text."""

    def test_message_and_report(self):
        repo = Repo()
        try:
            rel = repo.write('site/src/data/x.json', json.dumps({'v': f'on {HOST}'}))
            r = G.scan([rel], f'Release notes, run on {HOST}', root=repo.root, base=repo.base)
            self.assertIn({'file': '<commit message>', 'where': '-', 'rule': 'refused-text'}, r['findings'])
            self.assertEqual(r['status'], 'fail')
            self.assertNotIn(HOST, json.dumps(r))
        finally:
            repo.close()


if __name__ == '__main__':
    unittest.main()
