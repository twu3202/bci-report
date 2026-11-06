"""Tokens the NSP release never prints (owner decisions D36 and D63), held as SHA-256 digests of their lower-case form
so that this public file does not spell them; plus the two NSP-scope patterns and the scoped scans of plan M34/M35.

Twin: site/scripts/checks/nsp-guard.mjs carries the same digests and the same token rule and scans a built site.

Token rule (tokens): every lower-case run of [a-z0-9.]+ in the text, the run without leading or trailing dots, its
dot-split parts and every join of up to six consecutive parts (so a host is found inside a longer host name). A run
that is a decimal number (digits, one dot, digits) is not split: "3.1076" is one token, as a hex hash is one token.

Scopes:
- SITEWIDE: refused everywhere (every built file, every tracked file, code included): the NSP paper's forum id on its
  review site, the host of the author-withheld code mirror, and the copyright handle in the reference code's LICENSE.
- NSP_SCOPE: SITEWIDE plus the venue acronym, the review site's name, the paper's number there and two status words.
  Applied only where NSP scope reaches (plan M34): a surface that is about NSP, never a whole page or file. The
  released EEGPT link on the pilot-studies page names the review site and stays byte-identical outside NSP scope.
- CHECKPOINT_CLAIM and NSP_PLAIN_WORDS: NSP scope only, per string (each string value, text run or paragraph that is
  itself in scope), never per enclosing object, page or file.

refused() and every scan return digest prefixes and rule ids, never a matched token.
"""
from __future__ import annotations

import hashlib
import html as _html
import re
from typing import Iterable, Iterator

SITEWIDE = frozenset({
    '32aac70199032f104f313ce9e01523294e840900b8f3cf635b30c86de7792401',  # forum id of the NSP paper (10 characters)
    '02c0c9f90093e9e52ebf0c56709b7b4c81a32a20d8e87c7b112eb2cf3ec7effc',  # host of the author-withheld code mirror
    'e939243d637de11be619f508a174f3f5df6d137ec6d2aa795e5bd00ca870df41',  # copyright handle in the code's LICENSE
})
NSP_SCOPE = SITEWIDE | frozenset({
    '0811138fc65a7023081b236f43e84f0b848be57d64d83041bf449263b0cf1d80',  # venue acronym
    'fae434f1e0feed2aa0383dfe47e7d32ad62b3b9a6780e086d997c8038d4e85b3',  # review site's name
    '61dbec1d67afe651537e012d2327f6b469780e41565e50e39498f8336fd38cc8',  # the paper's number at the venue
    '293f1d2ee206a7cbebe633764a26ea455bd39f494a774a7289f8663da31916a2',  # status word: entered for consideration
    '2f183a4e64493af3f377f745eda502363cd3e7ef6e4d266d444758de0a85fcc8',  # status word: authors withheld
})
PREFIX = 12   # digest characters a finding shows

CHECKPOINT_CLAIM = re.compile(r'no released checkpoint|never released|没有发布的检查点|从未发布', re.IGNORECASE)
# Case-insensitive, ASCII word boundaries (as JavaScript's \b): "Review" is a word; review_sha256 is one identifier.
NSP_PLAIN_WORDS = re.compile(r'\breview(?:s|ed|er|ers)?\b|评审|审稿', re.IGNORECASE | re.ASCII)
# A string, paragraph or line that names NSP is in NSP scope where the scan is per string (plan M35).
NSP_NAMES = re.compile(r'\bNSP\b|(?i:neural state prediction|\bnsp-components\b|2609\.31167|\br-model-nsp(?![\w-]))', re.ASCII)
# The llms*.txt paragraphs in NSP scope (plan M34).
LLMS_NSP_NAMES = re.compile(r'Neural State Prediction|nsp-components|2609\.31167')

# M34 surfaces: the release entries, the register row, and the released EEGPT link that stays outside NSP scope.
NSP_RELEASE_IDS = ('open-register-update-20261106', 'nsp-components-update-20261106')
NSP_REGISTER_ROW = 'r-model-nsp'
NSP_PAYLOAD = 'nsp-components-update.json'
EEGPT_LINK = 'https://openreview.net/forum?id=XNiFuoqTuD'
NOTES_LABELS = ('Notes', '说明')   # archive.astro copy.notes, EN and ZH

_RUN = re.compile(r'[a-z0-9.]+')
_DECIMAL = re.compile(r'\d+\.\d+')
_JOIN = 6


def digest(token: str) -> str:
    return hashlib.sha256(token.encode('utf-8')).hexdigest()


def tokens(text: str) -> set[str]:
    out: set[str] = set()
    for run in _RUN.findall(text.lower()):
        out.add(run)
        core = run.strip('.')
        if not core:
            continue
        out.add(core)
        if _DECIMAL.fullmatch(core):
            continue
        parts = core.split('.')
        for i in range(len(parts)):
            for j in range(i + 1, min(len(parts), i + _JOIN) + 1):
                window = parts[i:j]
                if all(window):
                    out.add('.'.join(window))
    return out


def _digests(scope: str) -> frozenset[str]:
    if scope == 'site':
        return SITEWIDE
    if scope == 'nsp':
        return NSP_SCOPE
    raise ValueError(f"scope is 'site' or 'nsp', not {scope!r}")


def refused(text: str, scope: str = 'site') -> set[str]:
    """Digest prefixes of the refused tokens in `text` (never the tokens)."""
    want = _digests(scope)
    return {d[:PREFIX] for d in map(digest, tokens(text)) if d in want}


def string_findings(s: str, scope: str = 'nsp') -> list[str]:
    """Rule ids for one string: 'token:<prefix>' per refused token; in NSP scope also 'checkpoint-claim', 'plain-word'."""
    found = [f'token:{p}' for p in sorted(refused(s, scope))]
    if scope == 'nsp':
        if CHECKPOINT_CLAIM.search(s):
            found.append('checkpoint-claim')
        if NSP_PLAIN_WORDS.search(s):
            found.append('plain-word')
    return found


def names_nsp(s: str) -> bool:
    return bool(NSP_NAMES.search(s))


# ------------------------------------------------------------------------------------------------ JSON, per string
def _strings(obj, trail: str = '$') -> Iterator[tuple[str, str]]:
    if isinstance(obj, dict):
        for k, v in obj.items():
            yield f'{trail}.<key>', str(k)
            yield from _strings(v, f'{trail}.{k}')
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            yield from _strings(v, f'{trail}[{i}]')
    elif isinstance(obj, str):
        yield trail, obj


def scan_json(obj, nsp_file: bool = False) -> list[str]:
    """SITEWIDE on every key and string value; NSP scope on each string that names NSP (or on every string of an
    NSP-only file). Per string: an object whose one string names NSP and whose other string holds a plain word passes."""
    out = []
    for trail, s in _strings(obj):
        scope = 'nsp' if nsp_file or names_nsp(s) else 'site'
        out += [f'{trail}: {f}' for f in string_findings(s, scope)]
    return out


# --------------------------------------------------------------------------------------------------- HTML, scoped
_INLINE = re.compile(r'</?(?:span|strong|em|b|i|code|a|wbr|q|abbr|sup|sub|small|cite|time|mark|data)\b[^>]*>', re.I)
_ATTR_TEXT = re.compile(r'\s(?:title|aria-label|alt|content|placeholder)="([^"]*)"', re.I)


def visible(fragment: str) -> str:
    """The text a reader sees: scripts dropped, inline tags joined, every other tag a space, entities decoded."""
    s = re.sub(r'<(script|style)\b[\s\S]*?</\1>', ' ', fragment, flags=re.I)
    s = _INLINE.sub('', s)
    s = re.sub(r'<[^>]+>', ' ', s)
    return re.sub(r'\s+', ' ', _html.unescape(s)).strip()


def element_at(page: str, start: int) -> str:
    """The element whose start tag begins at `start`, through its matching end tag (same-name nesting counted)."""
    m = re.compile(r'<([A-Za-z][A-Za-z0-9-]*)\b[^>]*>').match(page, start)
    if not m:
        raise ValueError(f'no start tag at {start}')
    tag = m.group(1).lower()
    if m.group(0).endswith('/>') or tag in {'br', 'hr', 'img', 'input', 'meta', 'link', 'wbr', 'source'}:
        return m.group(0)
    depth, pat = 1, re.compile(rf'<(/?){tag}\b[^>]*>', re.I)
    pos = m.end()
    while True:
        x = pat.search(page, pos)
        if not x:
            raise ValueError(f'<{tag}> at {start} is not closed')
        depth += -1 if x.group(1) else (0 if x.group(0).endswith('/>') else 1)
        pos = x.end()
        if depth == 0:
            return page[start:pos]


def elements(page: str, start_tag: str) -> list[str]:
    """Every element whose start tag matches the regex `start_tag` (anchored at '<')."""
    return [element_at(page, m.start()) for m in re.finditer(start_tag, page)]


def split_text(fragment: str) -> str:
    """The fragment's text with every tag a space, so a word that starts a text node keeps its boundary."""
    s = re.sub(r'<(script|style)\b[\s\S]*?</\1>', ' ', fragment, flags=re.I)
    return re.sub(r'\s+', ' ', _html.unescape(re.sub(r'<[^>]+>', ' ', s))).strip()


def _scoped_html(label: str, fragment: str) -> list[str]:
    """NSP_SCOPE on the fragment's markup (attributes such as href included) and on its decoded text; the two patterns
    on its text (read with inline tags joined, and with every tag a space) and on each attribute text, each as one
    string."""
    found = refused(fragment, 'nsp') | refused(_html.unescape(fragment), 'nsp')
    out = [f'{label}: token:{p}' for p in sorted(found)]
    seen = set()
    for s in [visible(fragment), split_text(fragment)] + [_html.unescape(a) for a in _ATTR_TEXT.findall(fragment)]:
        for f in string_findings(s, 'nsp'):
            if not f.startswith('token:') and f not in seen:
                seen.add(f)
                out.append(f'{label}: {f}')
    return out


def html_surfaces(page: str) -> list[tuple[str, str]]:
    """The M34 surfaces of one built HTML page, as (label, fragment) pairs; empty when the page has none."""
    out = []
    for sid in ('nsp-components', 'sources-nsp-components'):
        out += [(f'section#{sid}', e) for e in elements(page, rf'<section\b[^>]*\bid="{sid}"[^>]*>')]
    out += [('[data-nsp-pointer]', e) for e in elements(page, r'<[A-Za-z][A-Za-z0-9-]*\b[^>]*\bdata-nsp-pointer\b[^>]*>')]
    out += [('[data-lp-caveat="reproduction"]', e)
            for e in elements(page, r'<[A-Za-z][A-Za-z0-9-]*\b[^>]*\bdata-lp-caveat="reproduction"[^>]*>')]
    out += [(f'tr#{NSP_REGISTER_ROW}', e) for e in elements(page, rf'<tr\b[^>]*\bid="{NSP_REGISTER_ROW}"[^>]*>')]
    for rid in NSP_RELEASE_IDS:
        for art in elements(page, rf'<article\b[^>]*\bclass="release-entry"[^>]*\bid="{rid}"[^>]*>'):
            out += [(f'#{rid} p.release-summary', e) for e in elements(art, r'<p\b[^>]*\bclass="release-summary"[^>]*>')]
            for p in elements(art, r'<p\b[^>]*\bclass="release-meta"[^>]*>'):
                m = re.match(r'<p\b[^>]*>\s*<strong>([^<]*)</strong>', p)
                if m and m.group(1).strip() in NOTES_LABELS:
                    out.append((f'#{rid} Notes', p[m.end():]))
        out += [(f'li#{rid}', e) for e in elements(page, rf'<li\b[^>]*\bid="{rid}"[^>]*>')]
    return out


def scan_html(page: str) -> list[str]:
    """SITEWIDE on the whole page; NSP scope on its M34 surfaces only."""
    out = [f'page: token:{p}' for p in sorted(refused(page) | refused(_html.unescape(page)))]
    for label, fragment in html_surfaces(page):
        out += _scoped_html(label, fragment)
    return out


# ----------------------------------------------------------------------------------- Markdown copies, feed, llms
def md_stretch(md: str, heading: str) -> str | None:
    """From the Markdown heading whose text is `heading` to the next heading of the same or a higher level."""
    want = re.sub(r'\s+', ' ', heading).strip()
    lines = md.split('\n')
    for i, line in enumerate(lines):
        m = re.match(r'(#{1,6})\s+(.*?)\s*#*\s*$', line)
        if m and re.sub(r'\s+', ' ', m.group(2)).strip() == want:
            level = len(m.group(1))
            j = i + 1
            while j < len(lines) and not re.match(rf'#{{1,{level}}}\s', lines[j]):
                j += 1
            return '\n'.join(lines[i:j])
    return None


def section_heading(page: str, sid: str) -> str | None:
    """The visible text of the first h2/h3 of section#sid, or None when the page has no such section."""
    secs = elements(page, rf'<section\b[^>]*\bid="{sid}"[^>]*>')
    if not secs:
        return None
    m = re.search(r'<(h[1-6])\b[^>]*>([\s\S]*?)</\1>', secs[0])
    return visible(m.group(2)) if m else None


def scan_text(label: str, text: str) -> list[str]:
    """One string in NSP scope (a Markdown stretch, a register line, a feed paragraph, an llms paragraph)."""
    return [f'{label}: {f}' for f in string_findings(text, 'nsp')]


def llms_paragraphs(text: str) -> list[str]:
    return [p for p in re.split(r'\n\s*\n', text) if LLMS_NSP_NAMES.search(p)]


def feed_entry_texts(xml: str, rid: str) -> list[str]:
    """In releases.xml, the entry's <title>, <summary> and the summary and notes paragraphs of its <content>."""
    out = []
    for m in re.finditer(r'<entry>([\s\S]*?)</entry>', xml):
        e = m.group(1)
        t = re.search(r'<title>([\s\S]*?)</title>', e)
        if not t or not _html.unescape(t.group(1)).startswith(rid + ' '):
            continue
        out.append(_html.unescape(t.group(1)))
        s = re.search(r'<summary>([\s\S]*?)</summary>', e)
        if s:
            out.append(_html.unescape(s.group(1)))
        c = re.search(r'<content type="html">([\s\S]*?)</content>', e)
        if c:
            body = _html.unescape(c.group(1))
            out += [visible(p) for p in re.findall(r'<p>([\s\S]*?)</p>', body) if not visible(p).startswith('Pages:')]
    return out


def first_findings(findings: Iterable[str], n: int = 20) -> str:
    f = list(findings)
    return '; '.join(f[:n]) + (f' (+{len(f) - n} more)' if len(f) > n else '')
