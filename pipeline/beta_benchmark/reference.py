"""Batch the Chen 2015 M3 kernel over the 40 candidate frequencies.

The scalar oracle is the original BCI Report fbcca_core.py. Its filter
design follows Nakanishi's TRCA-SSVEP (35c1b8a7); see FBCCA-LICENSE.
"""

from functools import lru_cache

import numpy as np

from . import fbcca_core as core


@lru_cache(maxsize=1)
def reference_rows():
    # Match the original experiment's floating-point frequency construction.
    frequencies = np.r_[np.arange(8.6, 15.81, 0.2), 8.0, 8.2, 8.4]
    references = core.reference_signals(frequencies, 250, 500, 5)
    bases = np.stack([core._row_basis(rows) for rows in references])
    return np.ascontiguousarray(bases.reshape(400, 500).T)


def scores(windows):
    """Return [windows, 40] scores with the same rank cutoff as the scalar oracle."""
    filtered = core.filter_decision_window(windows, input_stage=core.AUTHOR_WINDOW_STAGE)
    result = np.zeros((len(filtered), 40), dtype=np.float64)
    for index in range(7):
        rows = filtered[:, index]
        centered = rows - rows.mean(axis=-1, keepdims=True)
        scale = np.max(np.abs(centered), axis=(1, 2), keepdims=True)
        normalized = np.divide(centered, scale, out=np.zeros_like(centered), where=scale > 0)
        _, singular, basis = np.linalg.svd(normalized, full_matrices=False)
        basis *= (singular > singular[:, :1] * core.RANK_RTOL)[:, :, None]
        with np.errstate(divide="ignore", over="ignore", invalid="ignore"):
            cross = basis @ reference_rows()
        cross = cross.reshape(len(rows), 8, 40, 10).transpose(0, 2, 1, 3)
        rho = np.linalg.svd(cross, compute_uv=False)[..., 0]
        if not np.isfinite(rho).all() or np.any(rho > 1 + core.CCA_BOUND_TOL):
            raise FloatingPointError("FBCCA correlation exceeds numerical bounds")
        result += ((index + 1) ** -1.25 + 0.25) * np.clip(rho, 0, 1) ** 2
    return result
