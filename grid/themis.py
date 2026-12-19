"""THEMIS/ARTEMIS level-2 full-mode SST energy spectrograms from daily CDFs."""
from dataclasses import dataclass

import numpy as np

from grid.observations import Series

_NS = 1_000_000_000
_UNITS = "eV/(cm^2-s-sr-eV)"


@dataclass(frozen=True)
class ThemisSST:
    """Unresampled apparent particle energy flux and native integration support."""

    probe: str
    species: str
    source: str
    center_ns: np.ndarray
    start_ns: np.ndarray
    stop_ns: np.ndarray
    energy_ev: np.ndarray
    flux: np.ndarray
    quality: np.ndarray
    good: np.ndarray

    def series(self, index):
        """Show one native band at bin centers; never reinterpret as photon flux."""
        if index < 0 or index >= self.flux.shape[1]:
            raise ValueError("Unknown SST channel index")
        unique = np.r_[True, np.diff(self.center_ns) > 0]
        good = self.good[:, index]
        return Series(f"{self.probe}:sst:{self.species}:{index}", "THEMIS/ARTEMIS SST",
                      _UNITS, self.source, self.center_ns[unique],
                      np.where(good, self.flux[:, index], np.nan)[unique], good[unique])


def read_themis_sst(path, *, probe, source, species="ion"):
    """Use the CDF's physical POSIX time, not its unmaterialized virtual epoch.

    Preserve L2 quality flags and exclude all nonzero flags. The All-Q
    spectrogram is used with its associated explicit quality flags; the
    Good-Only virtual/empty product is not assumed to be materialized.
    """
    from cdflib import CDF

    if probe not in ("tha", "thb", "thc", "thd", "the") or not source:
        raise ValueError("Expected a THEMIS probe and source provenance")
    mode = {"ion": "psif", "electron": "psef"}.get(species)
    if not mode:
        raise ValueError("SST species must be ion or electron")
    cdf = CDF(path)
    if cdf.globalattsget().get("Logical_source") != [f"{probe}_l2_sst"]:
        raise ValueError("CDF is not the requested L2 SST probe")
    base = f"{probe}_{mode}"
    flux_key = f"{base}_en_eflux"
    time_key = f"{base}_time"
    delta_key = f"{base}_delta_time"
    clock = cdf.varattsget(time_key)
    if (clock.get("UNITS") != "sec" or "seconds since 01-Jan-1970" not in clock.get("CATDESC", "")
            or "Unleaped seconds" not in clock.get("VAR_NOTES", "")
            or cdf.varattsget(delta_key).get("UNITS") != "sec"):
        raise ValueError("Unexpected SST time standard")
    flux_attrs = cdf.varattsget(flux_key)
    if (flux_attrs.get("UNITS") != f"{_UNITS} (All Qs)"
            or cdf.varattsget(flux_key + "_yaxis").get("UNITS") != "eV"):
        raise ValueError("Unexpected SST flux or energy units")
    t = np.asarray(cdf.varget(time_key), dtype=np.longdouble)
    duration = np.asarray(cdf.varget(delta_key), dtype=np.longdouble)
    energy = np.asarray(cdf.varget(flux_key + "_yaxis"), dtype=float)
    flux = np.asarray(cdf.varget(flux_key), dtype=float)
    flag = np.asarray(cdf.varget(f"{base}_data_quality"))
    if (t.ndim != 1 or not len(t) or duration.shape != t.shape or flag.shape != t.shape
            or flag.dtype.kind not in "iu" or flux.ndim != 2 or flux.shape[0] != len(t)
            or flux.shape != energy.shape or not np.isfinite(t).all()
            or np.any((t < 0) | (t > 5e9)) or not np.isfinite(duration).all()
            or np.any((duration <= 0) | (duration > 86_400))
            or np.any(np.diff(t) < 0)):
        raise ValueError("Malformed SST timestamps, integration durations, or spectrogram")
    center = np.rint(t * _NS).astype(np.int64)
    half = np.rint(duration * (_NS // 2)).astype(np.int64)
    start, stop = center - half, center + half
    overlap = np.zeros(len(t), dtype=bool)
    overlap[1:] |= np.maximum.accumulate(stop)[:-1] > start[1:]
    overlap[:-1] |= stop[:-1] > np.minimum.accumulate(start[::-1])[::-1][1:]
    good = ((flag == 0) & ~overlap)[:, None] & (
        np.isfinite(flux) & np.isfinite(energy) & (energy > 0)
        & (flux >= flux_attrs["VALIDMIN"]) & (flux <= flux_attrs["VALIDMAX"])
    )
    finite_fill = flux_attrs.get("FILLVAL", np.nan)
    if np.isfinite(finite_fill):
        good &= flux != finite_fill
    arrays = (center, start, stop, energy, flux, flag, good)
    for array in arrays:
        array.flags.writeable = False
    return ThemisSST(probe, species, str(source), *arrays)
