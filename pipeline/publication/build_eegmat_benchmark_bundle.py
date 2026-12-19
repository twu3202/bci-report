"""Build or verify the standalone source archive for the EEGMAT arithmetic versus rest scorer."""
import argparse
import json
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from tempfile import NamedTemporaryFile
from zipfile import ZIP_STORED, ZipFile, ZipInfo


ROOT = Path(__file__).resolve().parents[2]
PACKAGE = Path("pipeline/eegmat_benchmark")
BUNDLE_NAME = "bci-report-eegmat-arithmetic-rest-20261212.zip"
DEFAULT_OUTPUT = ROOT / "research/benchmark_adoption_20261212/second_protocol" / BUNDLE_NAME

# Keep additions explicit. The source directory may also hold local reports or caches.
SCORER_FILES = (
    "__init__.py", "__main__.py", "example_ts_lr.py",
    "protocol.json", "reference.py", "runner.py", "source.py",
    "test_runner.py", "example_aggregate.json",
)


def bundle_bytes() -> bytes:
    sources = {name: ROOT / name for name in ("LICENSE", "LICENSE-DATA")}
    sources["README.md"] = ROOT / PACKAGE / "README.md"
    for name in SCORER_FILES:
        path = PACKAGE / name
        sources[path.as_posix()] = ROOT / path
    contents = {name: path.read_bytes() for name, path in sources.items()}
    # Bind the example to the verified full-cohort run before adding it to the archive.
    example = contents[(PACKAGE / "example_aggregate.json").as_posix()]
    if sha256(example).hexdigest() != "8bee59eb231f32f8056fbf877c778277b73e95e761ad160458c3917fb339cccf":
        raise ValueError("EEGMAT example differs from the verified cohort aggregate")
    receipt = json.loads(example)
    files = dict(receipt["provenance"]["file_sha256"])
    files["example_ts_lr.py"] = receipt["method"]["implementation_sha256"]
    for name, digest in files.items():
        if sha256(contents[(PACKAGE / name).as_posix()]).hexdigest() != digest:
            raise ValueError(f"Rerun the full EEGMAT example after changing {name}")
    contents["SHA256SUMS"] = "".join(
        f"{sha256(data).hexdigest()}  {name}\n" for name, data in sorted(contents.items())
    ).encode("ascii")
    stream = BytesIO()
    # Stored entries avoid dependence on the host zlib version. ZipInfo defaults
    # to the DOS epoch and we set the host and permissions explicitly.
    with ZipFile(stream, "w", compression=ZIP_STORED) as archive:
        for name, data in sorted(contents.items()):
            info = ZipInfo(name)
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            archive.writestr(info, data)
    return stream.getvalue()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--check", action="store_true", help="Verify an existing ZIP against the source files")
    args = parser.parse_args()
    archive = bundle_bytes()
    if args.check:
        if args.output.read_bytes() != archive:
            parser.exit(1, f"Archive differs from the current source: {args.output}\n")
    else:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        with NamedTemporaryFile(dir=args.output.parent, delete=False) as tmp:
            temp_path = Path(tmp.name)
        try:
            temp_path.write_bytes(archive)
            temp_path.chmod(0o644)
            temp_path.replace(args.output)
        finally:
            temp_path.unlink(missing_ok=True)
    print(f"{sha256(archive).hexdigest()}  {args.output.name}")


if __name__ == "__main__":
    main()
