# Run a decoder on the BETA eight-channel protocol

Compare a fixed, window-wise SSVEP decoder with FBCCA on the same 11,200 trials from 70 people. The scorer writes an aggregate JSON with both scores, their paired difference, uncertainty, software versions and citations. It can also write a one-row CSV for a paper. Start in the repository root or extract the ZIP into an empty directory and run the commands there. [BCI Report protocol](https://bci.report/protocols/beta-8ch/)

## Run the supplied CCA example

Use Python 3.10 or later with NumPy and SciPy. The commands below use a POSIX shell. The data directory must have space for 5,276,480,869 bytes of MAT files (about 5.28 GB), plus temporary workspace. Choose a private directory for the recordings and logs.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install numpy scipy
python -m unittest pipeline.beta_benchmark.test_runner
BETA_DATA=../beta-recordings
mkdir -p run
python -m pipeline.beta_benchmark.source download --data-dir "$BETA_DATA"
python -m pipeline.beta_benchmark run --data "$BETA_DATA" --method example-cca \
  --output run/cca.json --table run/cca.csv --runner 'Your name or team' \
  2>run/cca.log
```

Replace the runner name with the person or team executing the command. The built-in example has a fixed method name, version and citation. For the Linux acceptance environment, use Python 3.10.12 and `python -m pip install numpy==2.2.6 scipy==1.15.3`. For an existing installation, set `BETA_DATA` to the directory directly containing `S1.mat` through `S70.mat`. The downloader verifies existing files and fetches missing ones. If Hugging Face is unreachable, append `--endpoint https://hf-mirror.com` to the download command to use the same file pins via the mirror. The scorer checks each original file's size and SHA-256 before extracting its windows. A mismatch stops the run. The source manifest records every pin for the specified revision. [BETA v3](https://doi.org/10.6084/m9.figshare.12264401.v3) · [Pinned MAT mirror](https://huggingface.co/datasets/Bingchuan/BETA/tree/d4290c0200db8a104e0f557349dc49f90ba79506)

The reference check requires exactly **8,858 correct** (79.0892857143% balanced accuracy). It checks the mean macro-F1 of 0.7886702585944437 and the reported bootstrap endpoints, 75.0714285714% and 82.8125000000%, within absolute tolerance `1e-10` against the full-precision values in `pipeline/beta_benchmark/protocol.json`. The historical Standard CCA row provides a second check for the supplied example, 63.1160714286% balanced accuracy and 0.6262284336377374 mean macro-F1. [FBCCA reference row](https://bci.report/data/core-matrix-20261106-beta-8ch.csv) · [Standard CCA row](https://bci.report/data/beta-8ch-results.csv)

The bundled `pipeline/beta_benchmark/example_aggregate.json` is a full internal acceptance run on the pinned BETA files. Standard CCA had 7,069 correct. Its difference from FBCCA was −15.97 percentage points (paired 95% interval −19.64 to −12.50). The JSON records the operator, UTC completion, runtime and source hashes. Use it to check the scientific values of a repeat run. A new run records its own time and operator.

## Supply your own decoder

Create `my_decoder.py` in the working directory, or install an importable module. Implement `predict(windows, *, frequencies, sample_rate)` as in `pipeline/beta_benchmark/example_cca.py`. The input is a read-only float64 array with shape `(batch, 8, 500)`. Return a one-dimensional integer array with one index into the supplied `frequencies` for each input window. The native 40-target order wraps from 15.8 Hz to 8.0 Hz. Sorting the frequencies silently changes the meaning of the predicted indices.

```sh
python -m pipeline.beta_benchmark run --data "$BETA_DATA" --method my_decoder:predict \
  --method-name 'Your decoder' --method-version 'Your adapter and model revision' \
  --method-citation 'Method authors, title and DOI or repository URL' \
  --runner 'Person or team who executed the run' \
  --output run/my-decoder.json --table run/my-decoder.csv
```

The scorer randomizes the input order within each participant. Predict each window independently. Freeze all parameters before evaluation. Record training data and possible BETA exposure with `--training-disclosure`, add `--weights-sha256` for a checkpoint if applicable, and keep BETA labels, file order and other test windows out of inference. The callback runs in the same local Python process as the scorer. Use trusted code and disclose any data or weights your adapter loads. These comparisons cover fixed decoders. Training or calibrating on BETA, changing the montage, split or decision window, or substituting another headset defines a different experiment.

For a private round trip, add `--private-output run/local-predictions.json` to your scoring command to save candidate and reference predictions by opaque trial ID. Then use `--predictions run/local-predictions.json` in place of `--method` and its identity arguments. Use fresh output paths. The importer checks the protocol and data digests, trial coverage and allowed class indices. A re-score records the current scoring operator, the original prediction generator and entry point when declared, and the exact input file digest. The provenance of separately generated predictions and compliance with the held-data boundary require review of the method. Keep recordings, per-trial IDs and predictions, person-level analyses, fitted weights and logs in private storage.

## Read and cite the result

The cohort has four blocks and 40 targets per person. Each trial contributes once, with all blocks from a person assigned to the same one of seven folds. The decoder receives the eight channels in the order `PO5, PO3, POZ, PO4, PO6, O1, OZ, O2`. The 500 samples span two seconds starting at stimulus onset, native half-open samples `[125, 625)` at 250 Hz. The two arms share these author-preprocessed windows. FBCCA applies its own seven-band filter bank and five harmonics. The example CCA applies a window-local 6–80 Hz filter and three harmonics. The paired difference therefore compares both complete pipelines. Upstream zero-phase filtering limits interpretation of decision-time signal availability.

Both scores average participants equally. Each person contributes four trials per target, so their balanced accuracy equals their ordinary accuracy here. Macro-F1 averages 40 class-specific F1 values per person before averaging across people. `paired_comparison.delta_pp` is the candidate balanced accuracy minus FBCCA, in percentage points. The percentile intervals resample participants 10,000 times, retaining each person's paired results. `accuracy` and `ci95` are fractions. Use `balanced_accuracy_pct`, `ci95_pct`, and `ci95_pp` for reporting.

Use the CSV row with its 95% intervals and the JSON's `citation`. Replace placeholders in this attribution example with the actual method identity and report values. Add `--reviewer 'Name'` only after that person has reviewed the run. An omitted reviewer is recorded as unspecified.

> [Method, method version and authors] scored [BA]% (95% interval [L, U]) on the BCI Report BETA eight-channel protocol, version beta-8ch-external-v1, using BETA v3 (Liu et al., 2020). On the same 70 people and 11,200 trials, the difference from FBCCA (Chen et al., 2015) was [D] percentage points (95% paired interval [L, U]). Run by [actual runner].

The JSON records the protocol ID and digest, source revision, decoder implementation digest and run environment. Link the exact model/adapter revision separately if it uses additional code or weights. Cite the BETA authors, method authors, FBCCA reference and the historical BCI Report release `core-matrix-update-20261106`. [BETA paper](https://doi.org/10.3389/fnins.2020.00627) · [FBCCA paper](https://doi.org/10.1088/1741-2560/12/4/046008) · [Historical results](https://bci.report/data/core-matrix-20261106-beta-8ch.csv)

## Licences and archive integrity

BCI Report code is MIT licensed (`LICENSE`). The filter-bank design follows Masaki Nakanishi's MIT-licensed implementation, with its notice in `pipeline/beta_benchmark/FBCCA-LICENSE`. BCI Report cohort measurements carry CC BY 4.0 (`LICENSE-DATA`). BETA v3 has its own CC BY 4.0 attribution to Bingchuan Liu and coauthors. BCI Report evaluated it for personal noncommercial research and shares cohort aggregates. Obtain recordings from their source. [Filter-bank source](https://github.com/mnakanishi/TRCA-SSVEP/blob/35c1b8a7ebfa3774dd7266931784d04ae09f3461/src/filterbank.m) · [Source and data-use record](https://bci.report/data-use/)

The ZIP contains a `SHA256SUMS` inventory. Run `shasum -a 256 -c SHA256SUMS` (macOS) or `sha256sum -c SHA256SUMS` (Linux) in the extracted directory. To rebuild from a checkout, keep `LICENSE`, `LICENSE-DATA`, `pipeline/beta_benchmark/` and `pipeline/publication/build_beta_benchmark_bundle.py` in their original positions. Run `python pipeline/publication/build_beta_benchmark_bundle.py` to write the site download or add `--check` to compare it with the source files byte for byte.
