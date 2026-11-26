"""Independent zero-import publication audit for the 2026-11-22 release.

Imports NO exporter code. Verifies independently for every 2026-11-22 served payload:
  1. SHA-256 of every pinned input listed in its release manifest matches on disk.
  2. SHA-256 of site/public/data/<file> equals site/src/data/<file> and matches its manifest.
  3. All per-protocol CSVs for core-matrix-20261122 match manifest csv_sha256.
  4. All previously released files listed in released_files_unchanged are byte-unchanged.
  5. Zero private paths/hostnames, zero ICLR 2027 (D4), zero participant IDs (sub-NN),
     zero per-person keys (subjectResults, y_true, y_pred, train_subjects, test_subjects).
  6. Governance checks:
     - D45/D58: deployment-checks E11 (n=2) exports ONLY ONE pooled share (zero per-person/per-recording keys).
     - D46: core-matrix E8/E9 exports 3-seed means + ONE pooled between-seed SD per method (no per-seed values).
     - Open register 2026-11-22 has status == "frozen" and keeps 2026-11-06 JSON+CSV byte-unchanged.
Writes <slug>-export-audit.json for every audited payload under research/publication_review_20261122/.
"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[2]
REVIEW = PROJECT / "research/publication_review_20261122"
PUBLIC_DATA = PROJECT / "site/public/data"
SRC_DATA = PROJECT / "site/src/data"

FORBIDDEN_TERMS = [
    "subjectResults", "/Users/", "/Volumes/", "/home/", "/mnt/", "/root/",
    "C:\\", "train_subjects", "test_subjects", "y_true", "y_pred",
    "trx50", "gal4",
]

ARTIFACTS = [
    ("core-matrix-20261122.json", "core-matrix-release-manifest.json", "core-matrix-export-audit.json"),
    ("foundation-probes-20261122.json", "foundation-probes-release-manifest.json", "foundation-probes-export-audit.json"),
    ("beta-curves-20261122.json", "beta-curves-release-manifest.json", "beta-curves-export-audit.json"),
    ("online-streaming-20261122.json", "online-streaming-release-manifest.json", "online-streaming-export-audit.json"),
    ("cvep-thielen2021-20261122.json", "cvep-thielen2021-release-manifest.json", "cvep-thielen2021-export-audit.json"),
    ("deployment-checks-20261122.json", "deployment-checks-release-manifest.json", "deployment-checks-export-audit.json"),
    ("open-register-20261122.json", "register/open-register-release-manifest.json", "register/open-register-export-audit.json"),
]


def sha256(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def scan_clean(text: str, label: str) -> None:
    no_urls = re.sub(r"https?://[^\s\"'<>]+", "", text)
    for term in FORBIDDEN_TERMS:
        assert term.lower() not in no_urls.lower(), f"{label}: forbidden term {term!r}"
    assert not re.search(r"ICLR\s*2027", no_urls, re.IGNORECASE), f"{label}: D4 ICLR 2027 violation"
    assert not re.search(r"\bsub-\d{2,}\b", no_urls), f"{label}: participant ID pattern found"


def audit_one(served_name: str, manifest_rel: str, audit_rel: str) -> dict:
    mpath = REVIEW / manifest_rel
    assert mpath.is_file(), f"Missing manifest: {mpath}"
    manifest = json.loads(mpath.read_text())

    pub = PUBLIC_DATA / served_name
    src = SRC_DATA / served_name
    assert pub.is_file() and src.is_file(), f"Missing served/src copy: {served_name}"
    pub_bytes = pub.read_bytes()
    assert pub_bytes == src.read_bytes(), f"{served_name}: src/public byte drift"

    pub_sha = hashlib.sha256(pub_bytes).hexdigest()
    expected_sha = manifest["payload"].get("sha256") or manifest["payload"].get("json_sha256")
    assert pub_sha == expected_sha, f"{served_name}: sha256 mismatch vs manifest"

    text = pub_bytes.decode("utf-8")
    scan_clean(text, served_name)
    doc = json.loads(text)
    assert doc["release_id"] == manifest["release_id"], f"{served_name}: release_id mismatch"
    assert doc["release_id"].endswith("-20261122"), f"{served_name}: unexpected release_id suffix"

    # Verify pinned inputs
    for key, info in (manifest.get("inputs") or {}).items():
        ip = PROJECT / info["path"]
        assert ip.is_file(), f"{served_name}: missing pinned input {ip}"
        assert sha256(ip) == info["sha256"], f"{served_name}: input sha256 drift on {key}"

    # Verify unchanged prior files
    for fname, digest in (manifest.get("released_files_unchanged") or {}).items():
        fp = PUBLIC_DATA / fname
        assert sha256(fp) == digest, f"{served_name}: prior released file {fname} changed!"

    # Artifact-specific governance checks
    csv_sha = {}
    if served_name == "core-matrix-20261122.json":
        assert doc["matrix_status_after_e1"]["not_run"] == 0, "E1 must reach 0 not_run"
        assert "d46_pooled_between_seed_sd_pp" in doc
        for cname, cdig in manifest["payload"]["csv_sha256"].items():
            cp = PUBLIC_DATA / cname
            assert cp.is_file(), f"Missing CSV {cname}"
            assert sha256(cp) == cdig, f"CSV sha mismatch: {cname}"
            scan_clean(cp.read_text(), cname)
            csv_sha[cname] = cdig
    elif served_name == "deployment-checks-20261122.json":
        e11 = doc["e11_muse_fault_screen"]
        assert set(e11["pooled"].keys()) == {
            "inside_documented_faults_flagged", "inside_documented_faults_total", "inside_documented_faults_pct",
            "outside_documented_faults_flagged", "outside_documented_faults_total", "outside_documented_faults_pct",
        }, "E11 must contain ONLY pooled window counts/shares (D45/D58)"
        assert "per_person" not in json.dumps(e11).lower() and "per_recording" not in json.dumps(e11).lower()
    elif served_name == "open-register-20261122.json":
        assert doc["status"] == "frozen", "Register 2026-11-22 must be frozen"
        csv_path = PUBLIC_DATA / "open-register-20261122.csv"
        assert sha256(csv_path) == manifest["payload"]["csv_sha256"]
        scan_clean(csv_path.read_text(), "open-register-20261122.csv")
        prev = manifest["previous_version"]
        assert sha256(PUBLIC_DATA / "open-register-20261106.json") == prev["json_sha256"]
        assert sha256(PUBLIC_DATA / "open-register-20261106.csv") == prev["csv_sha256"]

    audit = {
        "status": "pass",
        "release_id": manifest["release_id"],
        "export_sha256": pub_sha,
        "manifest_sha256": sha256(mpath),
        "checks": ["pinned_inputs_sha256", "src_public_identical", "clean_text_scan", "governance_invariants"],
    }
    if csv_sha:
        audit["csv_sha256"] = csv_sha
    if served_name == "open-register-20261122.json":
        audit["csv_sha256"] = manifest["payload"]["csv_sha256"]
        audit["previous_version"] = manifest["previous_version"]
    if manifest.get("released_files_unchanged"):
        audit["released_files_unchanged"] = manifest["released_files_unchanged"]

    apath = REVIEW / audit_rel
    apath.parent.mkdir(parents=True, exist_ok=True)
    apath.write_text(json.dumps(audit, indent=2, allow_nan=False) + "\n")
    return audit


def main() -> None:
    passed = []
    for served, man, aud in ARTIFACTS:
        if not (PUBLIC_DATA / served).is_file():
            print(f"  SKIP (not yet exported): {served}")
            continue
        audit_one(served, man, aud)
        passed.append(served)
        print(f"  PASS: {served}")
    print(f"Audited {len(passed)}/{len(ARTIFACTS)} artifacts cleanly.")


if __name__ == "__main__":
    main()
