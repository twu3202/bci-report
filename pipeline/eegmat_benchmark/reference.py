"""Spectral ridge as fitted in the 2026-09-20 arithmetic-rest release."""

import numpy as np
from scipy.signal import welch
from sklearn.linear_model import RidgeClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler


def features(windows):
    # The original runner cached float32 features and promoted them for fitting.
    rows = []
    for start in range(0, len(windows), 64):
        batch = windows[start:start+64].astype(np.float64)
        f, power = welch(batch, fs=250, nperseg=500, noverlap=250, axis=-1)
        selected = power[..., (f >= 0.5) & (f <= 45)]
        relative = selected / np.maximum(selected.sum(axis=-1, keepdims=True), 1e-30)
        rows.append(np.log(np.maximum(relative, 1e-12)).reshape(len(batch), -1).astype(np.float32))
    return np.concatenate(rows).astype(np.float64)


def predict(matrix, labels, folds):
    predictions = np.empty(len(labels), dtype=np.int64)
    for f in range(5):
        train = folds != f
        clf = make_pipeline(StandardScaler(), RidgeClassifier(
            alpha=100.0, solver="cholesky", class_weight="balanced"))
        clf.fit(matrix[train], labels[train])
        predictions[~train] = clf.decision_function(matrix[~train]) > 0
    return predictions
