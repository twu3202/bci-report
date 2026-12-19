# Train and compare a decoder on EEGMAT

Can a decoder tell pre-task rest from serial subtraction in a new person? Compare your method with Spectral ridge on the same 36 people and 2,160 windows in the [BCI Report arithmetic and rest protocol](https://bci.report/protocols/arithmetic-rest/). Each fold fits a new model. The scorer writes a cohort JSON and an optional one-row CSV with the paired difference and uncertainty.

## Run the TS+LR example

Extract the ZIP into an empty directory or start in the repository root. The acceptance run used Python 3.12 on CPU and the following package versions. Choose private locations for the 183,609,000 bytes of EDF files and any logs or predictions. No GPU, weights or API key are needed.

```sh
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install numpy==2.5.3 scipy==1.18.1 scikit-learn==1.9.0 pyriemann==0.12
python -m unittest pipeline.eegmat_benchmark.test_runner
EEGMAT_DATA=../eegmat-1.0.0
python -m pipeline.eegmat_benchmark.source download --data-dir "$EEGMAT_DATA"
python -m pipeline.eegmat_benchmark run --data "$EEGMAT_DATA" \
  --method example-ts-lr --runner 'Your name or team' \
  --output run/ts-lr.json --table run/ts-lr.csv
```

Replace the runner name. For existing [PhysioNet EEGMAT 1.0.0](https://physionet.org/content/eegmat/1.0.0/) data, use the directory containing the 72 original EDF files and SHA256SUMS.txt. Download verifies existing files and fetches missing ones. Keep an unmodified copy of the release manifest. The scorer verifies it by SHA-256, then verifies each EDF, the reconstructed epochs, labels, subjects, resampled input and split. A mismatch stops scoring. Check the package versions and original files before retrying. No demographic table is required.

The example fits a 4–40 Hz fourth-order Butterworth filter design to the fixed sampling rate. It applies the filter forward and backward within each window with 125 samples of odd padding. It estimates an OAS covariance per window, learns the Riemannian tangent-space reference on training people and fits logistic regression (C = 1, LBFGS, 5,000 iteration limit). Spectral ridge uses the same unfiltered 250 Hz input to compute a single 500-sample Welch segment. Each channel contributes 90 log relative power bins between 0.5 and 45 Hz inclusive. A StandardScaler and balanced ridge classifier (alpha 100, Cholesky) fit on the training fold. The comparison covers both full pipelines.

| Method | Correct | Balanced accuracy | Descriptive 95% interval | Mean macro-F1 |
| --- | ---: | ---: | ---: | ---: |
| Spectral ridge | 1,226 | 56.76% | 54.58–58.94% | 0.5577 |
| TS+LR | 1,415 | 65.51% | 59.63–71.76% | 0.5915 |

The full internal acceptance run is in `pipeline/eegmat_benchmark/example_aggregate.json`. The reference must reproduce the Spectral ridge count, F1 and interval in `protocol.json` to absolute tolerance 1e-10. TS+LR improved by **8.75 percentage points** (unadjusted paired 95% interval 3.01 to 14.63). The [historical E5/P2 comparison](https://bci.report/data/core-matrix-20261106.json) used a Bonferroni-adjusted 98.75% interval of 1.55 to 16.06 across four primary contrasts. The local scorer reports unadjusted 95% intervals for a single comparison. [Reference row](https://bci.report/data/arithmetic-rest-results.csv) · [TS+LR row](https://bci.report/data/core-matrix-20261106-arithmetic-rest.csv)

## Fit your own method

Put `my_decoder.py` in the working directory. Implement `fit(windows, labels, *, sample_rate, channels, seed)` and return a callable `predict(batch)`. See `pipeline/eegmat_benchmark/example_ts_lr.py`. PyRiemann is needed only by that example. This minimal adapter uses log variance and shrinkage LDA.

```python
import numpy as np
from sklearn.discriminant_analysis import LinearDiscriminantAnalysis

def fit(windows, labels, *, sample_rate, channels, seed):
    def features(x):
        return np.log(np.maximum(x.var(axis=2, dtype=np.float64), 1e-12))
    model = LinearDiscriminantAnalysis(solver="lsqr", shrinkage="auto")
    model.fit(features(windows), labels)
    return lambda batch: model.predict(features(batch))
```

```sh
python -m pipeline.eegmat_benchmark run --data "$EEGMAT_DATA" \
  --method my_decoder:fit --method-name 'Log variance LDA' --method-version '1' \
  --method-citation 'BCI Report, EEGMAT README log variance LDA example' \
  --training-disclosure 'Training folds only. No external data or weights.' \
  --runner 'Your name or team' --output run/lda.json --table run/lda.csv
```

Both calls receive read-only float32 arrays of shape (N, 19, 500), in microvolts at 250 Hz. The channel order is FP1, FP2, F3, F4, F7, F8, T3, T4, C3, C4, T5, T6, P3, P4, O1, O2, FZ, CZ, PZ. Only fit receives labels. Predict returns one integer per window, 0 for rest or 1 for arithmetic. Batch size defaults to 120 and can be set with `--batch-size`. Held windows arrive in a fresh random order. Predictions must be independent of other test windows, order and batch size.

Participants sorted by ID have test fold equal to their zero-based index modulo five. Each person contributes both files to one held fold. Fold zero trains on 28 people and tests eight. Each remaining fold trains on 29 and tests seven. Fit a fresh model on every call. Learn all scalers and representations on training people only. Fix hyperparameters before evaluation, use the supplied seed 20260919 when needed and carry no state between folds. Disclose any pretraining and possible EEGMAT exposure, including `--weights-sha256` for checkpoints. Run only trusted adapters. They execute locally in the scorer process. Review the method and training history separately for compliance.

To save private predictions, add `--private-output run/decisions.json`. For a local re-score, replace the method and identity flags with `--predictions run/decisions.json` and use fresh output paths. The importer verifies IDs, bindings and classes and checks any supplied reference against a fresh fit. The re-score retains the declared generator and adapter, and records the current runner and input file digest. Opaque IDs are reproducible. Keep predictions, models, logs and person-level analyses private.

## Interpret and cite

The source already underwent ICA cleaning. The first 60 seconds of each file contribute 30 disjoint two-second windows at 500 Hz. The loader omits ECG and the ear-difference channel, centers each channel in each window and resamples to 250 Hz with polyphase filtering. The labels come from the file suffixes. Each condition occupies a separate recording in a fixed order, so differences may reflect recording or time effects. This benchmark measures condition discrimination and cannot establish arithmetic ability, count quality or real-time performance.

Each person contributes 30 windows per class. Mean participant balanced accuracy therefore equals overall accuracy. Macro-F1 averages the two class F1 values per person, then averages across people. `ci95_pct` is in percent. `paired_comparison.delta_pp` subtracts Spectral ridge from the candidate in percentage points. The percentile intervals use 10,000 participant resamples with both methods kept together for differences. They describe participant variation with overlapping training sets and omit variation across refits and training seeds.

Use the CSV with the JSON citation, method revision, protocol digest and actual runner. Supply `--reviewer` only for a completed review. Suggested wording follows.

> [Method and version] achieved [BA]% balanced accuracy (95% interval [L, U]) on BCI Report EEGMAT arithmetic versus rest, version eegmat-arithmetic-rest-external-v1. Across 36 held-out participants and 2,160 windows, the difference from Spectral ridge was [D] percentage points (paired 95% interval [L, U]). Run by [runner].

Attribute [EEG During Mental Arithmetic Tasks 1.0.0](https://doi.org/10.13026/C2JQ1P) to Igor Zyma, Ivan Seleznov, Anton Popov, Mariia Chernykh and Oleksii Shpenkov under the [Open Data Commons Attribution License 1.0](https://opendatacommons.org/licenses/by/1-0/). Cite [Zyma et al. (2019)](https://doi.org/10.3390/data4010014), [Pollard et al. (2026)](https://doi.org/10.1038/s44360-026-00096-z), BCI Report and the method authors. BCI Report used the dataset for personal noncommercial research and shares aggregate measurements only. Its code is MIT licensed and its measurements are CC BY 4.0. See LICENSE and LICENSE-DATA. Obtain data separately from PhysioNet.

Check the extracted archive with `shasum -a 256 -c SHA256SUMS` or `sha256sum -c SHA256SUMS`. In a source checkout, rebuild with `python pipeline/publication/build_eegmat_benchmark_bundle.py --output eegmat.zip`. Add `--check` to verify the archive byte for byte.
