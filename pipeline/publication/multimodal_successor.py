"""Verify and reproduce the Brain Treebank correction to the November 29 export."""

from __future__ import annotations

import argparse
import hashlib
import json
from runpy import run_path
import subprocess
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[2]
OLD_RELEASE = "real-world-multimodal-20261129"
RELEASE = "real-world-multimodal-20261201"
RELEASE_DATE = "2026-12-01"
OLD_FILE = f"{OLD_RELEASE}.json"
FILE = f"{RELEASE}.json"
OLD_COMMIT = "b6ddef21942147b6025b8b065a47f496723dbb44"
OLD_SHA256 = "ddcf02d83f99e682dde627f5c1c41e249c9d2d9b441f03a55ebf833742e7baf0"
MANIFEST = PROJECT / "research/publication_review_20261201/real-world-multimodal-correction-manifest.json"
WITHDRAWAL_SCANNER = PROJECT / "research/deep_research_20261201/privacy/check_braintreebank_release.py"
PUBLIC = PROJECT / "site/public/data"
IMPORT = PROJECT / "site/src/data"
WITHDRAWN_FIELDS = ("dual_movie_patient_transfer", "shared_movie_isc_range_r")
CORRECTION = {
    "supersedes": {
        "release_id": OLD_RELEASE,
        "file": OLD_FILE,
        "sha256": OLD_SHA256,
        "status": "withdrawn_from_site",
    },
    "scope": "brain_treebank_seeg",
    "reason": "The prior export included a single-participant comparison and single-pair correlation extrema.",
    "retained": "Temporal-split results across recordings and the shared-movie mean correlation and pair count.",
}


def sha256(body: bytes) -> str:
    return hashlib.sha256(body).hexdigest()


def historical_bytes(input_path: Path | None = None) -> bytes:
    body = input_path.read_bytes() if input_path else subprocess.check_output(
        ["git", "show", f"{OLD_COMMIT}:site/public/data/{OLD_FILE}"], cwd=PROJECT
    )
    if sha256(body) != OLD_SHA256:
        raise ValueError("The historical multimodal input does not match the pinned SHA-256")
    return body


def corrected_bytes(original: bytes) -> bytes:
    if sha256(original) != OLD_SHA256:
        raise ValueError("The historical multimodal input does not match the pinned SHA-256")
    result = json.loads(original)
    for field in WITHDRAWN_FIELDS:
        del result["brain_treebank_seeg"][field]
    result.update(release_id=RELEASE, release_date=RELEASE_DATE, correction=CORRECTION)
    return (json.dumps(result, indent=2, ensure_ascii=False, allow_nan=False) + "\n").encode("utf-8")


def manifest_for(body: bytes) -> dict:
    return {
        "schema_version": "1.0.0",
        "release_id": RELEASE,
        "release_date": RELEASE_DATE,
        "artifact": FILE,
        "sha256": sha256(body),
        "bytes": len(body),
        "historical_input": {**CORRECTION["supersedes"], "git_commit": OLD_COMMIT},
    }


def verify_successor(path: Path) -> bytes:
    body = path.read_bytes()
    manifest = json.loads(MANIFEST.read_text())
    if manifest != manifest_for(body):
        raise ValueError("The multimodal correction does not match its manifest")
    document = json.loads(body)
    if (document["release_id"], document["release_date"], document["correction"]) != (
        RELEASE, RELEASE_DATE, CORRECTION
    ):
        raise ValueError("The multimodal correction does not record the expected withdrawal")
    if any(field in document["brain_treebank_seeg"] for field in WITHDRAWN_FIELDS):
        raise ValueError("The multimodal correction contains a withdrawn Brain Treebank field")
    return body


def verify_public_tree(root: Path) -> None:
    scan = run_path(str(WITHDRAWAL_SCANNER))["Scan"]()
    scan.scan_tree(root)
    if scan.findings:
        raise ValueError(f"Brain Treebank withdrawal scan failed: {dict(scan.findings)}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--historical-input", type=Path, help="Isolated local copy of the pinned original")
    parser.add_argument("--write-correction", action="store_true", help="Write only the new version and its manifest")
    args = parser.parse_args()
    expected = corrected_bytes(historical_bytes(args.historical_input))
    if args.write_correction:
        MANIFEST.parent.mkdir(parents=True, exist_ok=True)
        MANIFEST.write_text(json.dumps(manifest_for(expected), indent=2) + "\n")
        for folder in (PUBLIC, IMPORT):
            (folder / FILE).write_bytes(expected)
    for folder in (PUBLIC, IMPORT):
        if verify_successor(folder / FILE) != expected:
            raise ValueError("A multimodal correction copy differs from the exact pinned transformation")
    print(f"Verified correction {RELEASE}: {sha256(expected)}")


if __name__ == "__main__":
    main()
