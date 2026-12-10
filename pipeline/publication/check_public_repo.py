"""The commit gate: what a staged file list and its commit message would make public (plan M35, sitewide §11.3).

The GitHub repository is archived on Zenodo at every release, so committed records, code and the commit message are
public. This scans values and prose, not code:

1. Paths git ignores (`git check-ignore --stdin`) are skipped: they are never committed.
2. Values and prose — JSON string values, CSV cells that are not purely numeric, Markdown prose outside fenced code, plain
   text — are read for blocks_cca.REFUSED_TEXT with every web address blanked first (its /home, /private, /media …
   roots are local-path roots; a register URL such as …/home/seed/… is a public address), while the host tokens are
   read in the whole value, web addresses included, spelled as REFUSED_TEXT spells them (trx, gal4, bci_arena, twu
   with its word boundaries) together with host-name and private-address forms; plus nsp_guard.SITEWIDE digests and
   ICLR 2027.
3. Carried strings: a file with a previous-release counterpart (the dated register files, the register folder's dated
   files, its release manifest and export audit) skips any string equal to a string of the counterpart, which is
   already public; the value 'pending' under a key named recheck_signoff is the register's own status field. Nothing
   else is exempt.
4. BIDS labels: new files under research/publication_review_20261106/ refuse a sub- label that holds a digit (sub-01,
   sub-P001), never sub-band or sub-bands.
5. NSP: the NSP-scope digests and the NSP plain-word list on every value of an NSP-only file (nsp-components-*) and,
   elsewhere, on each single string value, Markdown paragraph or added VALIDATION.md line that names NSP — per string,
   never per enclosing object.
6. Code (.py, .mjs, .js, .ts, .astro, .sh): SITEWIDE digests only (code defines the other patterns).
7. site/VALIDATION.md: only the lines added since the base commit.
8. Release manifests: the local owner-decision file appears only as {file, sha256_when_quoted, kept_local: true,
   informational: true}; every other owner-decision reference names a neutral copy under research/publication_review_*.
9. The commit message: REFUSED_TEXT and SITEWIDE.

The report names the file, the JSON path or line, and the rule id, never the matched text.

    python3 pipeline/publication/check_public_repo.py --report research/publication_review_20261106/public-repo-scan-20261106.json \
        --message-file MSG path/one path/two ...
"""
from __future__ import annotations

import argparse
import csv
import io
import json
import re
import subprocess
import sys
from pathlib import Path

import nsp_guard
from ssvep_followups import blocks_cca

PROJECT = Path(__file__).resolve().parents[2]
BASE = '39ebb1e'
REVIEW_NEW = 'research/publication_review_20261106/'
REVIEW_DIR_RE = re.compile(r'^research/publication_review_\d{8}/')
VALIDATION = 'site/VALIDATION.md'

URL = re.compile(r'https?://[^\s"\'<>)\]]+')
HOST = re.compile(r'trx|gal4|bci_arena|\btwu\b'
                  r'|(?<![\w.-])[a-z0-9-]+\.local\b(?![.\w-])'
                  r'|\b100\.(?:6[4-9]|[7-9]\d|1[01]\d|12[0-7])(?:\.\d{1,3}){2}\b|\b192\.168(?:\.\d{1,3}){2}\b', re.I)
ICLR = re.compile(r'ICLR\s*2027', re.I)
BIDS = re.compile(r'\bsub-(?!bands?\b)[A-Za-z]*\d[A-Za-z0-9]*\b')
NSP_NAMES = re.compile(r'Neural State Prediction|nsp-components|r-model-nsp(?![\w-])|2609\.31167', re.I)
NUMERIC = re.compile(r'^\s*[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?\s*$')
CODE = {'.py', '.mjs', '.js', '.ts', '.astro', '.sh'}
BINARY = {'.png', '.jpg', '.jpeg', '.webp', '.ico', '.woff2', '.pdf', '.gif'}
OWNER_LOCAL = 'research/site_round_20261105/owner-decisions.json'
OWNER_LOCAL_KEYS = {'file', 'sha256_when_quoted', 'kept_local', 'informational'}
OWNER_NEUTRAL = re.compile(r'^research/publication_review_\d{8}/owner-decisions(?:-after-exports)?\.json$')
KNOWN = {('recheck_signoff', 'pending')}


def counterpart_of(rel: str, root: Path = PROJECT) -> str | None:
    """The previous release's copy of a dated register file, or None.

    Automatically resolves any dated open-register-YYYYMMDD.{json,csv} or
    research/publication_review_YYYYMMDD/register/... file to its immediately
    preceding dated counterpart on disk (falling back to 20261106 -> 20261028).
    """
    m = re.fullmatch(r'site/(src|public)/data/open-register-(\d{8})\.(json|csv)', rel)
    if m:
        scope, date, ext = m.groups()
        folder = root / f'site/{scope}/data'
        earlier = sorted(
            d.group(1)
            for p in folder.glob(f'open-register-*.{ext}')
            if (d := re.fullmatch(rf'open-register-(\d{{8}})\.{ext}', p.name)) and d.group(1) < date
        )
        if earlier:
            return f'site/{scope}/data/open-register-{earlier[-1]}.{ext}'
        return None
    m = re.fullmatch(r'research/publication_review_(\d{8})/register/([\w.-]+)-(\d{8})\.json', rel)
    if m and m.group(1) == m.group(3):
        date, stem = m.group(1), m.group(2)
        earlier = sorted(
            d.group(1)
            for p in (root / 'research').glob('publication_review_*')
            if (d := re.fullmatch(r'publication_review_(\d{8})', p.name))
            and d.group(1) < date
            and (p / f'register/{stem}-{d.group(1)}.json').is_file()
        )
        if earlier:
            return f'research/publication_review_{earlier[-1]}/register/{stem}-{earlier[-1]}.json'
        return None
    m = re.fullmatch(r'research/publication_review_(\d{8})/register/(open-register-(?:release-manifest|export-audit)\.json)', rel)
    if m:
        date, fname = m.groups()
        earlier = sorted(
            d.group(1)
            for p in (root / 'research').glob('publication_review_*')
            if (d := re.fullmatch(r'publication_review_(\d{8})', p.name))
            and d.group(1) < date
            and (p / f'register/{fname}').is_file()
        )
        if earlier:
            return f'research/publication_review_{earlier[-1]}/register/{fname}'
        return None
    return None


# ------------------------------------------------------------------------------------------------- one string
def value_rules(s: str) -> list[str]:
    """Rule ids for one value or line of prose (never the matched text)."""
    out = []
    if blocks_cca.REFUSED_TEXT.search(URL.sub(' ', s)):
        out.append('refused-text')
    if HOST.search(s):
        out.append('host-token')
    out += [f'sitewide-digest:{p}' for p in sorted(nsp_guard.refused(s, 'site'))]
    if ICLR.search(s):
        out.append('iclr-2027')
    return out


def nsp_rules(s: str) -> list[str]:
    out = [f'nsp-digest:{p}' for p in sorted(nsp_guard.refused(s, 'nsp') - nsp_guard.refused(s, 'site'))]
    if nsp_guard.NSP_PLAIN_WORDS.search(s):
        out.append('nsp-plain-word')
    return out


# ------------------------------------------------------------------------------------------------- one file
def json_strings(obj, trail='$', key=None):
    if isinstance(obj, dict):
        for k, v in obj.items():
            yield from json_strings(v, f'{trail}.{k}', k)
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            yield from json_strings(v, f'{trail}[{i}]', key)
    elif isinstance(obj, str):
        yield trail, key, obj


def csv_strings(text):
    for r, row in enumerate(csv.reader(io.StringIO(text)), start=1):
        for c, cell in enumerate(row, start=1):
            if cell.strip() and not NUMERIC.match(cell):
                yield f'row {r} col {c}', None, cell


def prose_lines(text, markdown):
    """(line number, line) outside fenced code, and the paragraphs as (first line, text)."""
    lines, paras, fence, para, start = [], [], False, [], 0
    for n, line in enumerate(text.split('\n'), start=1):
        if markdown and re.match(r'\s*(```|~~~)', line):
            fence = not fence
            continue
        if fence:
            continue
        lines.append((n, line))
        if line.strip():
            if not para:
                start = n
            para.append(line)
        elif para:
            paras.append((start, '\n'.join(para)))
            para = []
    if para:
        paras.append((start, '\n'.join(para)))
    return lines, paras


def strings_of(rel: str, text: str):
    suffix = Path(rel).suffix
    if suffix == '.json':
        return list(json_strings(json.loads(text)))
    if suffix == '.csv':
        return list(csv_strings(text))
    return None


def owner_shape(doc) -> list[tuple[str, str]]:
    """Rule 8 on a release manifest: (path, rule) for each owner-decision reference out of shape."""
    out = []

    def walk(o, trail):
        if isinstance(o, dict):
            refs = [k for k, v in o.items() if isinstance(v, str) and v.endswith('owner-decisions.json')
                    or isinstance(v, str) and v.endswith('owner-decisions-after-exports.json')]
            for k in refs:
                v = o[k]
                if v == OWNER_LOCAL:
                    if set(o) != OWNER_LOCAL_KEYS or o.get('kept_local') is not True or o.get('informational') is not True:
                        out.append((f'{trail}.{k}', 'owner-local-file-shape'))
                elif not OWNER_NEUTRAL.match(v):
                    out.append((f'{trail}.{k}', 'owner-quote-source'))
            for k, v in o.items():
                walk(v, f'{trail}.{k}')
        elif isinstance(o, list):
            for i, v in enumerate(o):
                walk(v, f'{trail}[{i}]')
    walk(doc, '$')
    return out


def scan_file(rel: str, text: str, *, new: bool, counterpart: str | None, added_lines=None, review_dir: str | None = None):
    """Findings [(where, rule)] and the number of carried strings skipped, for one staged file."""
    findings, carried = [], 0
    suffix = Path(rel).suffix
    nsp_only = Path(rel).name.startswith('nsp-components-')
    in_review = rel.startswith(review_dir) if review_dir else bool(REVIEW_DIR_RE.match(rel))
    bids = new and in_review and suffix not in CODE
    if suffix in CODE:
        for n, line in enumerate(text.split('\n'), start=1):
            findings += [(f'line {n}', f'sitewide-digest:{p}') for p in sorted(nsp_guard.refused(line, 'site'))]
        return findings, carried
    values = strings_of(rel, text)
    if values is not None:
        before = set()
        if counterpart is not None:
            prev = strings_of(rel, counterpart) or []
            before = {s for _, _, s in prev}
        for where, key, s in values:
            if (key, s) in KNOWN:
                continue
            if s in before:
                carried += 1
                continue
            rules = value_rules(s)
            if bids and BIDS.search(s):
                rules.append('bids-label')
            if nsp_only or NSP_NAMES.search(s):
                rules += nsp_rules(s)
            findings += [(where, r) for r in rules]
        if suffix == '.json' and Path(rel).name.endswith('release-manifest.json'):
            findings += owner_shape(json.loads(text))
        return findings, carried
    markdown = suffix in ('.md', '.markdown')
    if added_lines is not None:                    # VALIDATION.md: the lines added since the base commit
        lines, paras = added_lines, added_lines
    else:
        lines, paras = prose_lines(text, markdown)
    for n, line in lines:
        rules = value_rules(line)
        if bids and BIDS.search(line):
            rules.append('bids-label')
        if nsp_only:
            rules += nsp_rules(line)
        findings += [(f'line {n}', r) for r in rules]
    if not nsp_only:
        for n, para in paras:
            if NSP_NAMES.search(para):
                findings += [(f'line {n}', r) for r in nsp_rules(para)]
    return findings, carried


# ------------------------------------------------------------------------------------------------- git
def git(root: Path, *args, stdin: str | None = None) -> str:
    return subprocess.run(['git', *args], cwd=root, input=stdin, capture_output=True, text=True).stdout


def ignored_paths(root: Path, rels) -> set[str]:
    return set(git(root, 'check-ignore', '--stdin', stdin='\n'.join(rels) + '\n').split('\n')) - {''}


def tracked_at_head(root: Path, rel: str) -> bool:
    return subprocess.run(['git', 'cat-file', '-e', f'HEAD:{rel}'], cwd=root, capture_output=True).returncode == 0


def added_since(root: Path, rel: str, base: str):
    """(new line number, text) of each line `git diff base -- rel` adds."""
    out, n = [], 0
    for line in git(root, 'diff', '--no-color', '-U0', base, '--', rel).split('\n'):
        m = re.match(r'@@ -\d+(?:,\d+)? \+(\d+)(?:,\d+)? @@', line)
        if m:
            n = int(m.group(1))
            continue
        if line.startswith('+') and not line.startswith('+++'):
            out.append((n, line[1:]))
            n += 1
    return out


def scan(rels, message: str | None = None, *, root: Path = PROJECT, base: str = BASE, review_dir: str | None = None) -> dict:
    rels = list(dict.fromkeys(rels))
    skipped = sorted(ignored_paths(root, rels))
    findings, carried, scanned = [], {}, []
    for rel in rels:
        if rel in skipped:
            continue
        path = root/rel
        if not path.is_file():
            findings.append({'file': rel, 'where': '-', 'rule': 'not-a-file'})
            continue
        if path.suffix in BINARY:
            continue
        text = path.read_text()
        cp = counterpart_of(rel, root)
        cp_text = (root/cp).read_text() if cp and (root/cp).is_file() else None
        added = added_since(root, rel, base) if rel == VALIDATION else None
        found, n = scan_file(rel, text, new=not tracked_at_head(root, rel), counterpart=cp_text,
                             added_lines=added, review_dir=review_dir)
        scanned.append(rel)
        if n:
            carried[rel] = n
        findings += [{'file': rel, 'where': w, 'rule': r} for w, r in found]
    if message is not None:
        rules = (['refused-text'] if blocks_cca.REFUSED_TEXT.search(URL.sub(' ', message)) else [])
        rules += [f'sitewide-digest:{p}' for p in sorted(nsp_guard.refused(message, 'site'))]
        findings += [{'file': '<commit message>', 'where': '-', 'rule': r} for r in rules]
    return {'status': 'fail' if findings else 'pass', 'base': base, 'files_scanned': len(scanned),
            'skipped_ignored': skipped, 'carried_strings_skipped': carried, 'message_checked': message is not None,
            'findings': findings}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    ap.add_argument('paths', nargs='*', help='staged paths, relative to the repository root')
    ap.add_argument('--files-from', type=Path, help='a file listing staged paths, one per line')
    ap.add_argument('--message', help='the commit message')
    ap.add_argument('--message-file', type=Path, help='a file holding the commit message')
    ap.add_argument('--report', type=Path, required=True, help='where to write the JSON report')
    ap.add_argument('--base', default=BASE, help='the commit VALIDATION.md is compared with (default %(default)s)')
    ap.add_argument('--review-dir', default=None, help='optional publication_review folder prefix for BIDS scanning (defaults to any research/publication_review_YYYYMMDD/)')
    a = ap.parse_args(argv)
    rels = list(a.paths)
    if a.files_from:
        rels += [l.strip() for l in a.files_from.read_text().split('\n') if l.strip()]
    message = a.message_file.read_text() if a.message_file else a.message
    report = scan(rels, message, base=a.base, review_dir=a.review_dir)
    a.report.parent.mkdir(parents=True, exist_ok=True)
    a.report.write_text(json.dumps(report, indent=2, ensure_ascii=False) + '\n')
    print(json.dumps({k: v for k, v in report.items() if k != 'findings'} | {'findings': len(report['findings'])}))
    for f in report['findings'][:40]:
        print(f"  {f['file']} {f['where']}: {f['rule']}")
    return 1 if report['findings'] else 0


if __name__ == '__main__':
    sys.exit(main())
