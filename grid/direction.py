"""Calibrated fixed-geometry searches for promptly propagating transients.

Use positions in a common inertial frame and clocks corrected to the same
time scale. This model is NOT suitable for ionospheric response delays.
"""
from dataclasses import dataclass

import numpy as np

from grid.fusion import empirical_p, fit_background, score

C_M_S = 299_792_458.0


@dataclass(frozen=True)
class DirectionResult:
    sample: int
    local_score: float
    global_p: float
    null_trials: int
    direction_indices: tuple[int, ...]
    distinct_delay_patterns: int


def plane_wave_lags(positions_m, source_directions, cadence_s, speed_m_s=C_M_S):
    """Whole-sample detector arrival offsets for sky-facing unit vectors.

    Arrival at detector i is earlier when its position relative to detector
    zero projects toward the source. Rounding is part of the search model;
    indistinguishable directions are retained, never reported as distinct
    evidence. Hold geometry fixed only over windows where motion is negligible
    relative to timing uncertainty.
    """
    p = np.asarray(positions_m, dtype=float)
    n = np.asarray(source_directions, dtype=float)
    if (p.ndim != 2 or p.shape[1] != 3 or len(p) < 2 or
            n.ndim != 2 or n.shape[1] != 3 or not len(n) or
            not np.isfinite(p).all() or not np.isfinite(n).all()):
        raise ValueError("Expected finite detector and sky vectors")
    if not np.allclose(np.linalg.norm(n, axis=1), 1, rtol=0, atol=1e-9):
        raise ValueError("Sky directions must be unit vectors")
    if not (np.isfinite(cadence_s) and cadence_s > 0 and
            np.isfinite(speed_m_s) and speed_m_s > 0):
        raise ValueError("Cadence and speed must be positive and finite")
    with np.errstate(over="ignore", invalid="ignore", divide="ignore"):
        delays = -(n @ (p - p[0]).T) / speed_m_s / cadence_s
    if not np.isfinite(delays).all() or np.any(np.abs(delays) >= 2**62):
        raise ValueError("Unrepresentable delay")
    return np.rint(delays).astype(np.int64)


def search_directions(observed, training, null_blocks, lags, response=None):
    """Train a background per distinct delay pattern, then scan identical
    common-support intervals in target and each exchangeable null block.

    Inputs are uniformly sampled finite grids with disjoint training, target,
    and null periods. Match instrument geometry, cadence and environmental
    conditions across trials. One positive signed response template per run;
    choices of sign, speed and other parameters must be incorporated into the
    trial maxima before treating the returned value as a global p-value.
    """
    obs = np.asarray(observed, dtype=float)
    train = np.asarray(training, dtype=float)
    lags = np.asarray(lags)
    if (obs.ndim != 2 or train.ndim != 2 or obs.shape[1] != train.shape[1]
            or lags.ndim != 2 or lags.shape[1] != obs.shape[1]
            or lags.dtype.kind != "i" or not len(lags) or obs.shape[1] < 2
            or not np.isfinite(obs).all() or not np.isfinite(train).all()):
        raise ValueError("Expected finite compatible grids and integer lags")
    patterns, inverse = np.unique(lags, axis=0, return_inverse=True)
    left = max(0, -int(patterns.min()))
    right = max(0, int(patterns.max()))
    if len(obs) <= left + right or len(train) < left + right + 2:
        raise ValueError("No common time support for the requested delays")

    def shifted(x, offset):
        index = np.arange(left, len(x) - right)[:, None] + offset
        return x[index, np.arange(x.shape[1])]

    models = [fit_background(shifted(train, offset)) for offset in patterns]

    def scan(x):
        return np.stack([score(shifted(x, d), m, response)
                         for d, m in zip(patterns, models, strict=True)])

    scores = scan(obs)
    pattern, sample = np.unravel_index(np.argmax(scores), scores.shape)
    peak = float(scores[pattern, sample])
    # Report exact score ties at the selected timestamp and all equivalent directions.
    tied = np.flatnonzero(scores[:, sample] == peak)
    directions = tuple(map(int, np.flatnonzero(np.isin(inverse, tied))))
    maxima = []
    for block in null_blocks:
        block = np.asarray(block, dtype=float)
        if block.shape != obs.shape or not np.isfinite(block).all():
            raise ValueError("Null windows must match the complete target grid")
        maxima.append(float(scan(block).max()))
    return DirectionResult(int(sample + left), peak, empirical_p(peak, maxima),
                           len(maxima), directions, len(patterns))
