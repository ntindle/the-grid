"""Decode NOAA GOES-R XRS science-quality Level 2 one-minute flux."""
from datetime import datetime, timezone

import numpy as np

from grid.observations import Series

_EPOCH_NS = int(datetime(2000, 1, 1, 12, tzinfo=timezone.utc).timestamp()) * 10**9
_TIME_UNITS = "seconds since 2000-01-01 12:00:00 UTC"


def read_goes_xrs(path, *, satellite, source):
    """Return XRS A/B; each time is the start of a 60-second average.

    NOAA's time counter omits leap seconds and maps directly to POSIX UTC.
    Only quality flag 0 is accepted: eclipse, interpolation and bad/missing
    samples remain masked. Both bands share the same spacecraft and network.
    """
    from netCDF4 import Dataset

    if satellite not in (16, 17, 18, 19):
        raise ValueError("Unsupported GOES-R satellite")
    with Dataset(path) as ds:
        clock = ds.variables["time"]
        if clock.units != _TIME_UNITS:
            raise ValueError(f"Unsupported GOES clock: {clock.units}")
        seconds = np.ma.asarray(clock[:], dtype=np.float64).filled(np.nan)
        if (seconds.ndim != 1 or not np.isfinite(seconds).all()
                or np.any(seconds % 60) or np.any(np.abs(seconds) > 2e9)):
            raise ValueError("Expected finite, minute-aligned GOES time offsets")
        time = seconds.astype(np.int64) * 10**9 + _EPOCH_NS
        result = []
        for band in ("xrsa", "xrsb"):
            flux = ds.variables[f"{band}_flux"]
            if flux.units != "W/m2":
                raise ValueError(f"Unexpected flux units: {flux.units}")
            values = np.ma.asarray(flux[:], dtype=np.float64).filled(np.nan)
            flag = ds.variables[f"{band}_flag"][:]
            good = (~np.ma.getmaskarray(flag) & (np.ma.getdata(flag) == 0)
                    & np.isfinite(values))
            safe = np.where(good, values, np.nan)
            result.append(Series(f"goes{satellite}.{band}", "NOAA GOES XRS",
                                 "W/m2", str(source), time, safe, good))
    return tuple(result)
