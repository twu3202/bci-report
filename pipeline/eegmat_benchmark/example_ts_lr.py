"""E5/P2 supervised example. Build a new model for every call to fit."""

import numpy as np
from scipy.signal import butter, sosfiltfilt
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from pyriemann.estimation import Covariances
from pyriemann.tangentspace import TangentSpace


def fit(windows, labels, *, sample_rate, channels, seed):
    """Return a prediction function closing over this training fold only."""
    sos = butter(4, [4, 40], btype="bandpass", fs=sample_rate, output="sos")

    def filtered(x):
        return sosfiltfilt(sos, x.astype(np.float64), axis=-1, padtype="odd", padlen=125)

    model = make_pipeline(
        Covariances(estimator="oas"),
        TangentSpace(metric="riemann"),
        LogisticRegression(C=1.0, solver="lbfgs", max_iter=5000),
    )
    model.fit(filtered(windows), labels)

    def predict(batch):
        return model.predict_proba(filtered(batch)).argmax(axis=1)

    return predict
