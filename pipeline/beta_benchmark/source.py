"""Fetch and read the public BETA MAT release used by the eight-channel benchmark."""

from __future__ import annotations

import argparse
from collections.abc import Iterator
from hashlib import sha256
from io import BytesIO
import json
import operator
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.request import urlopen

import numpy as np


REVISION = "d4290c0200db8a104e0f557349dc49f90ba79506"
REPOSITORY = "Bingchuan/BETA"
HUB_ENDPOINT = "https://huggingface.co"
MIRROR_ENDPOINT = "https://hf-mirror.com"
SOURCE_MANIFEST_SHA256 = "6659bfd5c3f75204808c6756defdabd83c77aca1addfa73c2df57be745cce40d"
MANIFEST_PATH = Path(__file__).with_name("source_manifest.json")
CHANNELS = ("PO5", "PO3", "POZ", "PO4", "PO6", "O1", "OZ", "O2")
CHANNEL_INDICES = (53, 54, 55, 56, 57, 60, 61, 62)
# np.arange matches the floating-point reference grid in the released E1 recipe.
FREQUENCIES = tuple(np.r_[np.arange(8.6, 15.81, 0.2), 8.0, 8.2, 8.4].tolist())
SUBJECTS = range(1, 71)
CHUNK_BYTES = 1 << 20


def source_files() -> list[dict]:
    """Return the ordered pins for the complete upstream cohort."""
    content = MANIFEST_PATH.read_bytes()
    if sha256(content).hexdigest() != SOURCE_MANIFEST_SHA256:
        raise ValueError("BETA source manifest SHA-256 mismatch")
    manifest = json.loads(content)
    files = manifest["files"]
    if (
        manifest["dataset"] != REPOSITORY or manifest["revision"] != REVISION
        or [pin["name"] for pin in files] != [f"S{s}.mat" for s in SUBJECTS]
        or sum(pin["bytes"] for pin in files) != 5_276_480_869
    ):
        raise ValueError("BETA source manifest contains a different release or cohort")
    return files


def trial_id(subject_number: int, block_number: int, target_index: int) -> str:
    """Stable key for one acquisition coordinate. Model inputs contain only EEG."""
    coord = [operator.index(n) for n in (subject_number, block_number, target_index)]
    subject, block, target = coord
    if subject not in SUBJECTS or block not in range(1, 5) or target not in range(40):
        raise ValueError("Trial coordinates outside BETA cohort")
    key = f"beta-8ch-v1/S{subject}/B{block}/C{target}".encode("ascii")
    return "beta-" + sha256(key).hexdigest()[:32]


def _verify(content: bytes, pin: dict) -> None:
    if len(content) != pin["bytes"] or sha256(content).hexdigest() != pin["sha256"]:
        raise ValueError(f"BETA file size or SHA-256 mismatch for {pin['name']}")


def _extract(data: dict, subject_number: int) -> np.ndarray:
    raw, info = data["EEG"], data["suppl_info"]
    samples = 750 if subject_number <= 15 else 1000
    if (
        raw.shape != (64, samples, 4, 40) or np.iscomplexobj(raw)
        or info["srate"] != 250 or info["sub"] != f"S{subject_number}"
    ):
        raise ValueError("Unexpected native EEG shape, participant or sampling rate")
    names = [str(name).upper() for name in info["chan"][:, -1]]
    if len(names) != 64 or tuple(names.index(name) for name in CHANNELS) != CHANNEL_INDICES:
        raise ValueError("Native posterior channel map differs from the benchmark")
    freqs = np.asarray(info["freqs"], dtype=np.float64).ravel()
    if freqs.shape != (40,) or not np.allclose(freqs, FREQUENCIES, rtol=0, atol=1e-8):
        raise ValueError("Native target frequency map differs from the benchmark")
    # Native axes are electrode, sample, block, condition. No extra filtering.
    selected = raw[list(CHANNEL_INDICES), 125:625, :, :].transpose(2, 3, 0, 1)
    windows = np.ascontiguousarray(selected, dtype=np.float64)
    if not np.isfinite(windows).all():
        raise ValueError("Nonfinite data in the selected author windows")
    return windows


def _read_subject(data_dir: Path, pin: dict, subject_number: int) -> np.ndarray:
    from scipy.io import loadmat

    path = data_dir / pin["name"]
    if path.stat().st_size != pin["bytes"]:
        raise ValueError(f"BETA file size mismatch for {path.name}")
    content = path.read_bytes()
    _verify(content, pin)
    # Parse the verified bytes; a concurrent replacement cannot change the input.
    data = loadmat(BytesIO(content), simplify_cells=True, variable_names=["data"])["data"]
    return _extract(data, subject_number)


def iter_subjects(data_dir: Path) -> Iterator[tuple[int, np.ndarray]]:
    """Yield (one-based participant, float64[4, 40, 8, 500]) in native target order."""
    files = source_files()
    root = Path(data_dir)
    # Allow accompanying upstream README/Description files; reject any other MAT cohort.
    names = {p.name for p in root.iterdir() if p.suffix.lower() == ".mat"}
    if names != {pin["name"] for pin in files}:
        raise ValueError("Expected exactly the original S1.mat through S70.mat in the data directory")
    for subject_number, pin in zip(SUBJECTS, files):
        yield subject_number, _read_subject(root, pin, subject_number)


def _download(data_dir: Path, pin: dict, endpoint: str = HUB_ENDPOINT) -> None:
    dest = data_dir / pin["name"]
    if dest.exists():
        _verify(dest.read_bytes(), pin)
        return
    url = f"{endpoint}/datasets/{REPOSITORY}/resolve/{REVISION}/{dest.name}?download=true"
    digest = sha256()
    size = 0
    with NamedTemporaryFile(dir=data_dir, prefix=".beta-", suffix=".part", delete=False) as output:
        temp = Path(output.name)
    try:
        with urlopen(url, timeout=90) as response, temp.open("wb") as output:
            for block in iter(lambda: response.read(CHUNK_BYTES), b""):
                size += len(block)
                if size > pin["bytes"]:
                    raise ValueError(f"Download exceeds expected size for {dest.name}")
                digest.update(block)
                output.write(block)
        if size != pin["bytes"] or digest.hexdigest() != pin["sha256"]:
            raise ValueError(f"Downloaded size or SHA-256 mismatch for {dest.name}")
        temp.replace(dest)
    finally:
        temp.unlink(missing_ok=True)


def download(data_dir: Path, endpoint: str = HUB_ENDPOINT) -> None:
    """Fetch missing MAT files and authenticate existing files before reuse."""
    files = source_files()
    data_dir.mkdir(parents=True, exist_ok=True)
    for i, pin in enumerate(files, start=1):
        _download(data_dir, pin, endpoint)
        print(f"BETA source verified {i}/{len(files)}", flush=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["download"])
    parser.add_argument("--data-dir", type=Path, required=True)
    parser.add_argument("--endpoint", choices=[HUB_ENDPOINT, MIRROR_ENDPOINT], default=HUB_ENDPOINT,
                        help="Hugging Face download endpoint. Both use the same revision and hashes.")
    args = parser.parse_args()
    download(args.data_dir, args.endpoint)


if __name__ == "__main__":
    main()
