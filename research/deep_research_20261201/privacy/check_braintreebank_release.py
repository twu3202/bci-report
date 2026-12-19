#!/usr/bin/env python3
"""Check staged public artifacts for known Brain Treebank withdrawal surfaces."""

from __future__ import annotations

import argparse
import bz2
import gzip
import html
import io
import json
import lzma
import re
import tarfile
import unicodedata
import zipfile
from collections import Counter
from pathlib import Path, PurePosixPath
from urllib.parse import unquote, urlsplit

OLD_FILE = "real-world-multimodal-20261129.json"
FIELDS = {
    "dual_movie_patient_transfer",
    "shared_movie_isc_range_r",
    "movie_a_to_b_auc",
    "movie_b_to_a_auc",
    "movie_a_to_b_bal_acc_pct",
    "movie_b_to_a_bal_acc_pct",
}
OLD_PHRASES = re.compile(
    r"cross-movie threshold drift|why does roc-auc transfer while thresholds fail"
    r"|cross-movie transfer without retraining|subspace transfers almost intact across movies"
    r"|uncalibrated .*?threshold collapses balanced accuracy"
    r"|跨电影阈值漂移|表征跨电影稳定|跨电影免重训迁移|判别线性子空间跨电影几乎无损"
)
OLD_FIELDS = re.compile(r"\b(?:" + "|".join(sorted(FIELDS)) + r")\b")
CHAR_ESCAPE = re.compile(r"\\(?:u\{([\da-f]{1,6})\}|u([\da-f]{4})|x([\da-f]{2}))", re.I)
MARKDOWN_DEST = re.compile(
    r"\]\(\s*<?([^\s>'\")]+)|^\s*\[[^\]\n]+\]:\s*<?([^\s>]+)"
    r"|<((?:https?:)?//[^\s>]+)>",
    re.M | re.I,
)
URL_ATTR = re.compile(
    r"""\b(?:href|src|data|poster|cite|action|content|srcset|data-href|data-src)\s*=\s*(?:"([^"]+)"|'([^']+)'|([^\s>]+))""",
    re.I,
)
DECLARED_URL = re.compile(
    r"""url\(\s*['"]?([^\s)'"]+)|\bLink:\s*<([^>]+)>""",
    re.I,
)
QUOTED = re.compile(r"""["'`]([^"'\u0060\r\n]+)["'`]""")
BODY_ONLY = re.compile(r"<[^>]+>")
SPACES = re.compile(r"\s+")
DASHES = str.maketrans({mark: "-" for mark in "‐‑‒–—−"})
KNOWN_LINK_KEYS = {"url", "href", "src", "contenturl", "download", "downloadurl", "distribution"}
DOCUMENTS = {".html", ".md", ".json", ".jsonld", ".xml", ".csv", ".tsv", ".txt", ".js", ".mjs", ".py",
             ".css", ".svg", ".map", ".yaml", ".yml", ".cff", ".ndjson", ".jsonl"}
INERT_SUFFIXES = {".png", ".jpg", ".jpeg", ".ico", ".webp", ".avif", ".woff", ".woff2"}
SPECIAL_TEXT = {"_headers", "_redirects", "license", "license-data", "fbcca-license", "sha256sums"}
COMPRESSED = {".gz": gzip.open, ".bz2": bz2.open, ".xz": lzma.open}
FORMATS = DOCUMENTS | INERT_SUFFIXES | set(COMPRESSED) | {".zip", ".tar", ".tgz"}
MAX_MEMBER_BYTES = 64 * 1024 * 1024
MAX_TOTAL_BYTES = 512 * 1024 * 1024
MAX_DEPTH = 6


def normalized(text: str) -> str:
    def escaped(match: re.Match[str]) -> str:
        value = int(next(part for part in match.groups() if part), 16)
        return chr(value) if value <= 0x10FFFF else match[0]

    for _ in range(3):
        decoded = html.unescape(unquote(text))
        decoded = CHAR_ESCAPE.sub(escaped, decoded).replace(r"\/", "/")
        if decoded == text:
            break
        text = decoded
    return unicodedata.normalize("NFKC", text).translate(DASHES)


def active_old_destination(value: str, *, bare_filename: bool = False) -> bool:
    value = normalized(value.strip()).replace("\\", "/")
    if not value or any(c.isspace() for c in value):
        return False
    if "/" not in value and not bare_filename:
        return False
    try:
        parsed = urlsplit(value)
    except ValueError:
        return False
    if parsed.scheme not in {"", "https", "http"}:
        return False
    path = parsed.path.lower().rstrip("/")
    if path.rsplit("/", 1)[-1] == OLD_FILE:
        return True
    if parsed.hostname in {"github.com", "api.github.com", "codeload.github.com"}:
        in_repo = path.startswith(("/twu3202/bci-report/", "/repos/twu3202/bci-report/"))
        return in_repo and (
            "/releases/download/errata-20261130/" in path
            or bool(re.search(r"/(?:archive/|zip/|tar\.gz/|zipball/|tarball/).*errata-20261130", path))
        )
    return parsed.hostname == "zenodo.org" and path.startswith("/records/24678710/files/")


def json_has_old_destination(document: object) -> bool:
    pending = [(document, "")]
    while pending:
        value, key = pending.pop()
        if isinstance(value, dict):
            pending.extend((child, name.lower()) for name, child in value.items())
        elif isinstance(value, list):
            pending.extend((child, key) for child in value)
        elif isinstance(value, str):
            declared = key in KNOWN_LINK_KEYS
            use = declared or normalized(value).startswith(("https://", "http://", "//"))
            if use and active_old_destination(value, bare_filename=declared):
                return True
    return False


def inspect_text(source: str, suffix: str) -> set[str]:
    text = normalized(source)
    result = set()
    if OLD_FIELDS.search(text.lower()):
        result.add("restricted field")
    visible = SPACES.sub(" ", BODY_ONLY.sub(" ", text)).lower()
    if OLD_PHRASES.search(visible):
        result.add("withdrawn comparison text")
    if suffix in {".json", ".jsonld", ".map"}:
        if json_has_old_destination(json.loads(source)):
            result.add("stale direct link")
    if suffix in {".ndjson", ".jsonl"} and any(
        json_has_old_destination(json.loads(line)) for line in source.splitlines() if line.strip()
    ):
        result.add("stale direct link")
    if suffix in {".html", ".svg", ".xml", ".md", ".txt", ".css", ""}:
        for pattern in (URL_ATTR, MARKDOWN_DEST, DECLARED_URL):
            for match in pattern.finditer(text):
                value = next(part for part in match.groups() if part is not None)
                if active_old_destination(value, bare_filename=True):
                    result.add("stale direct link")
    if suffix in {".js", ".mjs", ".css", ".py", ""} and any(
        active_old_destination(match[1]) for match in QUOTED.finditer(text)
    ):
        result.add("stale direct link")
    # Absolute URL literals in machine-readable source can remain fetchable even
    # where the format has no hyperlink type. Keep plain archive paths in prose legal.
    if suffix in {".csv", ".tsv", ".ndjson", ".jsonl", ".yaml", ".yml"}:
        if any(active_old_destination(value) for value in re.findall(r'https?://[^\s",]+', text)):
            result.add("stale direct link")
    return result


class Scan:
    def __init__(self) -> None:
        self.artifacts = Counter()
        self.findings = Counter()
        self.findings_by_format = {}
        self.bytes_read = 0

    def record(self, finding: str, suffix: str = "") -> None:
        self.findings[finding] += 1
        file_format = suffix if suffix in FORMATS else "unknown" if suffix else "extensionless"
        self.findings_by_format.setdefault(file_format, Counter())[finding] += 1

    def read(self, stream) -> bytes:
        budget = min(MAX_MEMBER_BYTES, MAX_TOTAL_BYTES - self.bytes_read)
        if budget <= 0:
            raise ValueError("scan size limit")
        body = stream.read(budget + 1)
        self.bytes_read += len(body)
        if len(body) > budget:
            raise ValueError("scan size limit")
        return body

    def inspect(self, name: str, body: bytes, depth: int = 0) -> None:
        name = normalized(name).lower()
        suffix = PurePosixPath(name).suffix
        self.artifacts["archive members" if depth else "files"] += 1
        if PurePosixPath(name).name == OLD_FILE:
            self.record("old asset filename", suffix)
        if depth > MAX_DEPTH:
            self.record("uninspected artifact", suffix)
            return
        try:
            stream = io.BytesIO(body)
            is_zip = zipfile.is_zipfile(stream)
            stream.seek(0)
            if is_zip:
                with zipfile.ZipFile(stream) as archive:
                    for member in archive.infolist():
                        if not member.is_dir():
                            if (member.external_attr >> 16) & 0o170000 == 0o120000:
                                self.record("uninspected artifact", PurePosixPath(member.filename).suffix)
                                continue
                            with archive.open(member) as item:
                                self.inspect(member.filename, self.read(item), depth + 1)
            elif suffix in COMPRESSED or suffix == ".tgz":
                name = name[:-len(suffix)] + (".tar" if suffix == ".tgz" else "")
                with COMPRESSED.get(suffix, gzip.open)(stream, "rb") as archive:
                    self.inspect(name, self.read(archive), depth + 1)
            elif suffix == ".tar" or body[257:262] == b"ustar":
                with tarfile.open(fileobj=stream, mode="r:") as archive:
                    for member in archive:
                        if member.isfile():
                            with archive.extractfile(member) as item:
                                self.inspect(member.name, self.read(item), depth + 1)
                        elif not member.isdir():
                            self.record("uninspected artifact", PurePosixPath(member.name).suffix)
            elif suffix in DOCUMENTS or PurePosixPath(name).name in SPECIAL_TEXT:
                for finding in inspect_text(body.decode("utf-8-sig"), suffix):
                    self.record(finding, suffix)
            elif suffix not in INERT_SUFFIXES:
                self.record("uninspected artifact", suffix)
        except (UnicodeError, OSError, RuntimeError, ValueError, EOFError, tarfile.TarError,
                zipfile.BadZipFile, lzma.LZMAError, NotImplementedError):
            self.record("uninspected artifact", suffix)

    def scan_tree(self, root: Path) -> None:
        for path in sorted(root.rglob("*")) if root.is_dir() else (root,):
            if path.is_symlink():
                self.record("uninspected artifact", path.suffix)
            elif path.is_file():
                try:
                    with path.open("rb") as stream:
                        self.inspect(path.name, self.read(stream))
                except (OSError, ValueError):
                    self.record("uninspected artifact", path.suffix)
        if not self.artifacts["files"]:
            self.record("uninspected artifact")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path, help="Staged public directory or package")
    args = parser.parse_args()
    scan = Scan()
    scan.scan_tree(args.root)
    print(json.dumps({
        "artifacts": scan.artifacts,
        "findings": scan.findings,
        "findings_by_format": scan.findings_by_format,
    }, sort_keys=True))
    return int(bool(scan.findings))


if __name__ == "__main__":
    raise SystemExit(main())
