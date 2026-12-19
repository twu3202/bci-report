"""Window-local FBCCA primitives; no EEG loading, fitting, or benchmark runner.

Proposed variant: Chen2015 M3, seven overlapping bands, five harmonics,
sum (n**-1.25 + .25)*r_n**2. Filter edges/order/ripple follow the pinned
Nakanishi SCCN implementation. SOS filtering and explicit SciPy padding are
documented adaptations, not a claim of MATLAB numerical identity.

The upstream MIT notice is retained in the adjacent FBCCA-LICENSE.
The CCA below is independently implemented by centered SVD row spaces.
"""
from dataclasses import dataclass
from numbers import Integral

import numpy as np
from scipy.signal import cheb1ord, cheby1, sosfiltfilt

RANK_RTOL = 1e-10
CCA_BOUND_TOL = 1e-8
PASS_LOW_HZ = (6., 14., 22., 30., 38., 46., 54., 62., 70., 78.)
STOP_LOW_HZ = (4., 10., 16., 24., 32., 40., 48., 56., 64., 72.)
INPUT_STAGE = "raw_decision_window"
AUTHOR_WINDOW_STAGE = "author_preprocessed_decision_window"


def _positive_integer(value, name):
    if isinstance(value, (bool, np.bool_)) or not isinstance(value, Integral) or value < 1:
        raise ValueError(f"{name} must be a positive integer")
    return int(value)


def _real_finite(value, name):
    arr = np.asarray(value)
    if np.iscomplexobj(arr) or arr.dtype.kind not in "fiu":
        raise ValueError(f"{name} must be real numeric data")
    arr = np.asarray(arr, dtype=np.float64)
    if not np.all(np.isfinite(arr)):
        raise ValueError(f"{name} must be finite")
    return arr


def extract_decision_window(raw, *, start_sample, n_samples, source_stage):
    """Copy [..., channels, samples] before any epoch-wise filtering.

    source_stage is a caller provenance assertion, not an EEG authenticity test.
    This function cannot detect a falsely described prefiltered cache. Callers
    must audit original extraction, resampling and acquisition bandwidth too.
    """
    if source_stage not in ("raw_unfiltered", "author_preprocessed_pre_epoch_filter"):
        raise ValueError("source must precede project epoch filtering; explicit source provenance required")
    x = _real_finite(raw, "raw")
    n_samples = _positive_integer(n_samples, "n_samples")
    if (isinstance(start_sample, (bool, np.bool_)) or
            not isinstance(start_sample, Integral) or start_sample < 0):
        raise ValueError("start_sample must be a nonnegative integer")
    if x.ndim < 2 or min(x.shape) < 1 or start_sample + n_samples > x.shape[-1]:
        raise ValueError("raw needs channels and a complete requested decision window")
    return x[..., start_sample:start_sample + n_samples].copy()


@dataclass(frozen=True)
class Subband:
    index: int
    passband_hz: tuple
    stopband_hz: tuple
    prototype_order: int
    sos: np.ndarray
    padlen: int


def design_filterbank(fs=250., n_subbands=7):
    """Cheb1ord design loss 3/40 dB, then Cheby1 ripple .5 dB.

    Bandpass final transfer-function order is twice prototype_order. The
    apparently unequal design and realization ripple are upstream choices.
    """
    if not np.isscalar(fs) or not np.isfinite(fs) or fs <= 200:
        raise ValueError("fs must be finite and >200 Hz for the 100-Hz stop edge")
    n_subbands = _positive_integer(n_subbands, "n_subbands")
    if n_subbands > len(PASS_LOW_HZ):
        raise ValueError("at most ten published-family subbands are available")
    result = []
    for i in range(n_subbands):
        wp, ws = (PASS_LOW_HZ[i], 90.), (STOP_LOW_HZ[i], 100.)
        order, wn = cheb1ord(wp, ws, 3., 40., fs=fs)
        sos = cheby1(order, .5, wn, btype="bandpass", fs=fs, output="sos")
        # Freeze the documented SciPy default instead of depending on a hidden
        # future default; extension contains only reflected in-window samples.
        ntaps = 2 * len(sos) + 1 - min(np.sum(sos[:, 2] == 0), np.sum(sos[:, 5] == 0))
        result.append(Subband(i + 1, wp, ws, int(order), sos, int(3 * ntaps)))
    return tuple(result)


def reference_signals(frequencies, fs, n_samples, n_harmonics=5):
    """Return [frequencies, 2*harmonics, samples], t=1/fs,...,T/fs."""
    freqs = _real_finite(frequencies, "frequencies")
    n_samples = _positive_integer(n_samples, "n_samples")
    n_harmonics = _positive_integer(n_harmonics, "n_harmonics")
    if not np.isscalar(fs) or not np.isfinite(fs) or fs <= 0:
        raise ValueError("fs must be positive and finite")
    if (freqs.ndim != 1 or not freqs.size or np.any(freqs <= 0) or
            len(np.unique(freqs)) != len(freqs)):
        raise ValueError("frequencies must be a nonempty unique positive vector")
    if np.any(freqs * n_harmonics >= fs / 2):
        raise ValueError("all requested harmonics must be strictly below Nyquist")
    time = np.arange(1, n_samples + 1, dtype=np.float64) / fs
    angle = 2 * np.pi * freqs[:, None, None] * np.arange(1, n_harmonics + 1)[None, :, None] * time
    result = np.empty((freqs.size, 2 * n_harmonics, n_samples))
    result[:, 0::2] = np.sin(angle)
    result[:, 1::2] = np.cos(angle)
    return result


def _row_basis(rows):
    centered = rows - rows.mean(axis=-1, keepdims=True)
    # Scaling by the largest absolute entry avoids overflow without changing
    # any relative singular values or the intended numerical rank.
    scale = np.max(np.abs(centered))
    if scale == 0:
        return np.empty((0, rows.shape[-1]))
    _, singular, vh = np.linalg.svd(centered / scale, full_matrices=False)
    keep = singular > singular[0] * RANK_RTOL
    return vh[keep]


def _checked_rho(value):
    if not np.isfinite(value) or value < -CCA_BOUND_TOL or value > 1 + CCA_BOUND_TOL:
        raise FloatingPointError("canonical correlation outside fixed numerical tolerance")
    return float(np.clip(value, 0., 1.))


def canonical_correlation(signal_rows, reference_rows):
    """Leading canonical r in [0,1]; zero rank produces exactly zero."""
    x, y = _real_finite(signal_rows, "signal"), _real_finite(reference_rows, "reference")
    if x.ndim != 2 or y.ndim != 2 or min(x.shape + y.shape) < 1 or x.shape[-1] != y.shape[-1]:
        raise ValueError("CCA needs two nonempty row matrices with equal sample counts")
    qx, qy = _row_basis(x), _row_basis(y)
    if not len(qx) or not len(qy):
        return 0.
    return _checked_rho(np.linalg.svd(qx @ qy.T, compute_uv=False)[0])


def filter_decision_window(eeg, *, fs=250., n_subbands=7, input_stage):
    """Return [..., subbands, channels, samples] using only supplied samples."""
    if input_stage not in (INPUT_STAGE, AUTHOR_WINDOW_STAGE):
        raise ValueError("input_stage must explicitly identify a pre-epoch-filter decision window")
    x = _real_finite(eeg, "eeg")
    if x.ndim < 2 or min(x.shape) < 1:
        raise ValueError("eeg must end in nonempty channels,samples dimensions")
    bands = design_filterbank(fs, n_subbands)
    if x.shape[-1] <= max(b.padlen for b in bands) + 1:
        raise ValueError("window too short for declared filter guard; no pad shortening allowed")
    # Bandpass has zero DC gain. Centering first makes constant channels exactly
    # zero and avoids turning roundoff from DC removal into arbitrary CCA rank.
    x = x - x.mean(axis=-1, keepdims=True)
    return np.stack([sosfiltfilt(b.sos, x, axis=-1, padtype="odd", padlen=b.padlen)
                     for b in bands], axis=-3)


@dataclass(frozen=True)
class FBCCAResult:
    scores: np.ndarray
    correlations: np.ndarray
    weights: np.ndarray


def fbcca_scores(eeg, frequencies, *, fs=250., n_harmonics=5, n_subbands=7,
                 window="boxcar", input_stage):
    """Compute Chen Eq6 weighted squared r, preserving all leading batch axes.

    boxcar is the proposed frozen setting. hann is explicit engineering support
    only; choosing it changes the variant and requires a new scientific freeze.
    Taper, if explicitly requested, is applied after in-window filtering to EEG
    and reference alike. No labels, fitting, calibration, or learned weights.
    """
    if window not in ("boxcar", "hann"):
        raise ValueError("window must be explicitly boxcar or hann")
    x = _real_finite(eeg, "eeg")
    if x.ndim < 2 or min(x.shape) < 1:
        raise ValueError("eeg must end in channels,samples")
    refs = reference_signals(frequencies, fs, x.shape[-1], n_harmonics)
    filtered = filter_decision_window(x, fs=fs, n_subbands=n_subbands, input_stage=input_stage)
    taper = np.ones(x.shape[-1]) if window == "boxcar" else np.hanning(x.shape[-1])
    reference_bases = [_row_basis(ref * taper) for ref in refs]
    leading = x.shape[:-2]
    flat = filtered.reshape((-1, n_subbands, x.shape[-2], x.shape[-1]))
    correlations = np.zeros((len(flat), n_subbands, len(refs)))
    for trial, data in enumerate(flat):
        for band, rows in enumerate(data):
            qx = _row_basis(rows * taper)
            for candidate, qy in enumerate(reference_bases):
                if len(qx) and len(qy):
                    correlations[trial, band, candidate] = _checked_rho(
                        np.linalg.svd(qx @ qy.T, compute_uv=False)[0])
    weights = np.arange(1, n_subbands + 1, dtype=float) ** -1.25 + .25
    correlations = correlations.reshape(leading + (n_subbands, len(refs)))
    scores = np.einsum("b,...bk->...k", weights, correlations ** 2)
    return FBCCAResult(scores, correlations, weights)
