"""Example plug-in implementing the published standard CCA recipe (H3)."""

from functools import lru_cache

import numpy as np
from scipy.signal import butter, sosfiltfilt


@lru_cache(maxsize=1)
def _reference_basis(frequencies, sample_rate, n_samples):
    time = np.arange(n_samples) / sample_rate
    harmonics = np.arange(1, 4)
    angles = 2 * np.pi * np.asarray(frequencies)[:, None, None] * harmonics[None, :, None] * time
    waves = np.stack((np.sin(angles), np.cos(angles)), axis=2).reshape(-1, 6, n_samples)
    waves -= waves.mean(axis=-1, keepdims=True)
    return np.linalg.qr(waves.transpose(0, 2, 1))[0]


def predict(windows, *, frequencies, sample_rate):
    """Return one zero-based index in the supplied frequency list per window."""
    sos = butter(4, [6, 80], btype="bandpass", fs=sample_rate, output="sos")
    filtered = sosfiltfilt(sos, windows, axis=-1, padtype="odd", padlen=27)
    # Preserve the historic pipeline's float32 storage between filter and CCA.
    x = filtered.astype(np.float32).astype(np.float64).transpose(0, 2, 1)
    x -= x.mean(axis=1, keepdims=True)
    q, singular, _ = np.linalg.svd(x, full_matrices=False)
    q *= (singular > singular[:, :1] * 1e-10)[:, None, :]
    refs = _reference_basis(tuple(frequencies), sample_rate, x.shape[1])
    cross = np.einsum("btc,kth->bkch", q, refs, optimize=True)
    return np.linalg.svd(cross, compute_uv=False)[..., 0].argmax(axis=1)
