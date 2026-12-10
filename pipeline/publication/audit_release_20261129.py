"""Independent verification audit for all 2026-11-29 release artifacts."""
from __future__ import annotations

import hashlib
import argparse
import json
import re
from pathlib import Path
import multimodal_successor as multimodal

PROJECT = Path(__file__).resolve().parents[2]
SRC = PROJECT / "site/src/data"
PUB = PROJECT / "site/public/data"
REVIEW = PROJECT / "research/publication_review_20261129"
PRIVACY_RE = re.compile(r"\b(?:sub|subject)[-_ ]?\d+\b|trx50|/mnt/bigdata|/Users/|iclr\s*2027", re.I)

ARTIFACTS = [
    ("model-scaling", "model-scaling-20261129.json"),
    ("auditory-attention", "auditory-attention-20261129.json"),
    ("neural-or-artifact", "neural-or-artifact-20261129.json"),
    ("online-adaptation", "online-adaptation-20261129.json"),
    ("who-does-not-respond", "who-does-not-respond-20261129.json"),
]


def sha256(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--historical-input", type=Path, help="Isolated local copy of the pinned original")
    args = parser.parse_args()
    for slug, fname in ARTIFACTS:
        sp, pp = SRC / fname, PUB / fname
        assert sp.exists() and pp.exists(), f"Missing {fname}"
        assert sp.read_bytes() == pp.read_bytes(), f"src != public for {fname}"
        m = json.loads((REVIEW / f"{slug}-release-manifest.json").read_text())
        assert sha256(pp) == m["sha256"], f"SHA mismatch for {fname}"
        txt = pp.read_text(encoding="utf-8")
        hit = PRIVACY_RE.search(txt)
        assert not hit, f"Privacy hit in {fname}: {hit.group(0)}"
        print(f"  PASS: {fname}")

    original = multimodal.historical_bytes(args.historical_input)
    manifest = json.loads((REVIEW / "real-world-multimodal-release-manifest.json").read_text())
    assert manifest["sha256"] == multimodal.sha256(original)
    assert not (SRC / multimodal.OLD_FILE).exists() and not (PUB / multimodal.OLD_FILE).exists()
    assert (SRC / multimodal.FILE).read_bytes() == multimodal.verify_successor(PUB / multimodal.FILE)
    assert (PUB / multimodal.FILE).read_bytes() == multimodal.corrected_bytes(original)
    print("  PASS: Withdrawn multimodal original and corrected successor")

    # Open register check
    rj_s, rj_p = SRC / "open-register-20261129.json", PUB / "open-register-20261129.json"
    rc_p = PUB / "open-register-20261129.csv"
    assert rj_s.read_bytes() == rj_p.read_bytes(), "register src != public"
    reg = json.loads(rj_p.read_text())
    assert reg["status"] == "frozen", "register must be frozen"
    rows_c = reg["counts"]["rows"]
    assert rows_c["total"] == len(reg["entries"])
    assert rows_c["dataset"] + rows_c["model"] == rows_c["total"]
    rm = json.loads((REVIEW / "register/open-register-release-manifest.json").read_text())
    assert sha256(rj_p) == rm["payload"]["json_sha256"]
    assert sha256(rc_p) == rm["payload"]["csv_sha256"]
    assert not PRIVACY_RE.search(rj_p.read_text()), "Privacy hit in register JSON"
    print(f"  PASS: open-register-20261129.json ({rows_c['total']} rows: {rows_c['dataset']} datasets, {rows_c['model']} models)")
    print("Audited 7/7 2026-11-29 artifacts cleanly.")


if __name__ == "__main__":
    main()
