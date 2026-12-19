"""Reconstruct the two-second EEGMAT protocol from verified PhysioNet EDFs."""

import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.request import urlopen

import numpy as np
from scipy.signal import resample_poly

REVISION = "PhysioNet EEGMAT 1.0.0"
URL = "https://physionet.org/files/eegmat/1.0.0/"
MANIFEST = "SHA256SUMS.txt"
CHANNELS = ("FP1", "FP2", "F3", "F4", "F7", "F8", "T3", "T4", "C3", "C4",
            "T5", "T6", "P3", "P4", "O1", "O2", "FZ", "CZ", "PZ")
SOURCE_MANIFEST_SHA256 = "85c71151495c8543e80fd48559cb62eca7b6c407ed5e96c8e490db7ecabf1fa0"
# source_replay/workload_replay.json, physionet-eegmat-1.0.0 input_sha256
REPLAY_PINS = {
    "epochs.npy": "53d24246c3896c345e413ee8bdbcfee5d5ff895099b2d5b0fbc66800b6bce352",
    "labels.npy": "4a88e5771fb8147fc105ed2dad212664665230ad6f9e3d3b47fc92b8a86210fb",
    "subjects.npy": "849e985ad6fc3aae8a6384e92c578cb85f4c8bd859242071ab34e30590cca9c4",
}
EDF_SIGNAL_FIELDS = (("channel", 16), ("transducer", 80), ("unit", 8),
                     ("physical_min", 8), ("physical_max", 8), ("digital_min", 8),
                     ("digital_max", 8), ("prefilter", 80), ("samples", 8), ("reserved", 32))


def first_minute(content):
    with BytesIO(content) as source:
        header = source.read(256)
        nsignals = int(header[252:256])
        if (int(header[184:192]) != (nsignals + 1) * 256
                or float(header[244:252]) != 1.0 or int(header[236:244]) < 60):
            raise ValueError("Unexpected EDF record length or header")
        fields = {}
        for key, width in EDF_SIGNAL_FIELDS:
            fields[key] = [source.read(width).decode("ascii").strip() for _ in range(nsignals)]
        channels = [value.removeprefix("EEG ").upper() for value in fields["channel"]]
        selected = [channels.index(ch) for ch in CHANNELS]
        counts = np.array(fields["samples"], dtype=int)
        if any(fields["unit"][i] != "uV" for i in selected) or np.any(counts[selected] != 500):
            raise ValueError("Expected EDF microvolt signals at 500 Hz")
        # EDF interleaves one second of each signal per record. The annotations
        # channel has a different length and must be counted in the record stride.
        record_width = int(counts.sum())
        records = np.frombuffer(source.read(60 * record_width * 2), dtype="<i2").reshape(60, record_width)
    offsets = np.r_[0, counts.cumsum()]
    digital = np.stack([records[:, offsets[i]:offsets[i + 1]].reshape(-1) for i in selected])
    pmin, pmax, dmin, dmax = (
        np.asarray(fields[key], dtype=float)[selected, None]
        for key in ("physical_min", "physical_max", "digital_min", "digital_max")
    )
    gain = (pmax - pmin) / (dmax - dmin)
    offset = pmin - dmin * gain
    # Mirror the unit round-trip through volts in the original EDF reader.
    microvolts = (digital * gain + offset) * 1e-6 * 1e6
    windows = microvolts.reshape(len(CHANNELS), 30, 1000).transpose(1, 0, 2)
    windows -= windows.mean(axis=-1, keepdims=True)
    return windows.astype("<f4")


def npy_hash(values):
    with BytesIO() as stream:
        np.save(stream, values, allow_pickle=False)
        return sha256(stream.getbuffer()).hexdigest()


def checked(directory, name, digest, download):
    path = directory / name
    if path.exists() or not download:
        data = path.read_bytes()
        if sha256(data).hexdigest() != digest:
            raise ValueError(f"EEGMAT checksum mismatch for {name}")
        return data
    with urlopen(URL + name, timeout=120) as response:
        data = response.read(5_000_000)
    if sha256(data).hexdigest() != digest:
        raise ValueError(f"EEGMAT download checksum mismatch for {name}")
    with NamedTemporaryFile(dir=directory, delete=False) as tmp:
        tmp.write(data)
    try:
        Path(tmp.name).replace(path)
    finally:
        Path(tmp.name).unlink(missing_ok=True)
    return data


def recordings(directory, download=False):
    data = checked(directory, MANIFEST, SOURCE_MANIFEST_SHA256, download)
    pins = {name: digest for digest, name in (line.split() for line in data.decode().splitlines())}
    names = [f"Subject{s:02d}_{condition}.edf" for s in range(36) for condition in (1, 2)]
    if sorted(name for name in pins if name.endswith(".edf")) != names:
        raise ValueError("Unexpected release file list")
    if not download and sorted(p.name for p in directory.iterdir() if p.suffix.lower() == ".edf") != names:
        raise ValueError("Expected the 72 original EEGMAT EDFs")
    for name in names:
        yield name, checked(directory, name, pins[name], download)


def load(directory):
    native = np.empty((2160, 19, 1000), dtype="<f4")
    labels = np.empty(2160, dtype="<i8")
    subjects = np.empty(2160, dtype="<U9")
    for index, (name, data) in enumerate(recordings(directory)):
        rows = slice(index * 30, (index + 1) * 30)
        native[rows] = first_minute(data)
        person, condition = Path(name).stem.split("_")
        labels[rows] = int(condition) - 1
        subjects[rows] = person
    hashes = {key: npy_hash(x) for key, x in zip(REPLAY_PINS, (native, labels, subjects), strict=True)}
    if hashes != REPLAY_PINS:
        raise ValueError("EDF reconstruction differs from the original 500 Hz benchmark inputs")
    canonical = np.empty((2160, 19, 500), dtype="<f4")
    for start in range(0, len(native), 32):
        canonical[start:start+32] = resample_poly(native[start:start+32], 1, 2, axis=-1)
    if not np.isfinite(canonical).all():
        raise ValueError("Nonfinite resampled EEG")
    return canonical, labels, subjects


def split(subjects, spec):
    people, indices = np.unique(subjects, return_inverse=True)
    folds = indices % 5
    split = []
    for f in range(5):
        test = folds == f
        split.append({"fold": f, "train_subjects": np.unique(subjects[~test]).tolist(),
                      "test_subjects": np.unique(subjects[test]).tolist(),
                      "train_count": int((~test).sum()), "test_count": int(test.sum())})
    content = (json.dumps(split, indent=2) + "\n").encode()
    if len(people) != 36 or sha256(content).hexdigest() != spec["historical_split_sha256"]:
        raise ValueError("Participant split differs from the frozen five folds")
    return folds


def trial_ids():
    for person in range(36):
        for condition in (1, 2):
            for window in range(30):
                key = f"eegmat-v1/Subject{person:02d}_{condition}-w{window:02d}"
                yield "eegmat-" + sha256(key.encode()).hexdigest()[:32]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["download"])
    parser.add_argument("--data-dir", required=True, type=Path)
    args = parser.parse_args()
    args.data_dir.mkdir(parents=True, exist_ok=True)
    for number, (name, _) in enumerate(recordings(args.data_dir, download=True), 1):
        print(f"Verified {number}/72 {name}", flush=True)
