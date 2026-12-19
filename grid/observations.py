"""Quality-aware observations and explicit UTC alignment.

All epoch integers use the POSIX UTC timeline in nanoseconds. Sources with
other time scales must convert before constructing a Series.
"""
from dataclasses import dataclass
from numbers import Integral

import numpy as np


@dataclass(frozen=True)
class Series:
    channel: str
    network: str
    units: str
    source: str
    time_ns: np.ndarray
    values: np.ndarray
    good: np.ndarray

    def __post_init__(self):
        t = np.asarray(self.time_ns)
        x = np.asarray(self.values, dtype=float)
        good = np.asarray(self.good)
        if not all((self.channel, self.network, self.units, self.source)):
            raise ValueError("Channel, network, units and source are required")
        if (t.ndim != 1 or t.dtype.kind != "i" or x.shape != t.shape
                or good.shape != t.shape or good.dtype.kind != "b"):
            raise ValueError("Expected integer UTC nanoseconds, values and Boolean quality mask")
        if not len(t) or np.any(t[1:] <= t[:-1]):
            raise ValueError("Timestamps must be strictly increasing")
        if np.any(good & ~np.isfinite(x)):
            raise ValueError("Good observations must be finite")
        for name, value in (("time_ns", t.astype(np.int64)), ("values", x), ("good", good)):
            value = value.copy()
            value.flags.writeable = False
            object.__setattr__(self, name, value)


@dataclass(frozen=True)
class Aligned:
    time_ns: np.ndarray
    values: np.ndarray
    valid: np.ndarray
    channels: tuple[str, ...]


def align_exact(streams, start_ns, stop_ns, step_ns):
    """Align point samples onto [start, stop) without resampling or interpolation.

    Samples inside the window but off-grid are an error. Absent or flagged
    samples stay NaN and false, never zero. Bin averaging or clock corrections
    belong in a documented source-specific transformation.
    """
    streams = list(streams)
    channels = tuple(s.channel for s in streams)
    if not streams or len(set(channels)) != len(channels):
        raise ValueError("Expected distinct channels")
    if not all(isinstance(v, Integral) and not isinstance(v, bool)
               for v in (start_ns, stop_ns, step_ns)):
        raise ValueError("Grid times and step must be integer nanoseconds")
    start_ns, stop_ns, step_ns = map(int, (start_ns, stop_ns, step_ns))
    span = stop_ns - start_ns
    if step_ns <= 0 or span <= 0 or span % step_ns:
        raise ValueError("Window must be an integer number of positive steps")
    if span > np.iinfo(np.int64).max or not (-2**63 <= start_ns < stop_ns <= 2**63-1):
        raise ValueError("Grid outside signed nanosecond range")
    time = np.arange(start_ns, stop_ns, step_ns, dtype=np.int64)
    values = np.full((len(time), len(streams)), np.nan)
    valid = np.zeros(values.shape, dtype=bool)
    for col, s in enumerate(streams):
        lo, hi = np.searchsorted(s.time_ns, [start_ns, stop_ns])
        delta = s.time_ns[lo:hi] - start_ns
        if np.any(delta % step_ns):
            raise ValueError(f"Off-grid samples in {s.channel}")
        good = s.good[lo:hi]
        rows = delta[good] // step_ns
        values[rows, col] = s.values[lo:hi][good]
        valid[rows, col] = True
    return Aligned(time, values, valid, channels)
