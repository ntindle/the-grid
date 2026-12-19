"""Solar Orbiter STIX Level-1 quicklook light-curve FITS ingestion."""

from dataclasses import dataclass

import numpy as np

from .observations import Series


def geocentric_offset_ns(earth_to_spacecraft_icrf_km, ra_deg, dec_deg):
    """Add this hypothesis-dependent far-field delay to spacecraft UTC.

    The baseline is Earth center to spacecraft in equatorial ICRF axes at
    the event epoch. Positive projection means the spacecraft sees photons
    first. This is not the solar timing offset in FITS EAR_TDEL.
    """
    baseline = np.asarray(earth_to_spacecraft_icrf_km, dtype=float)
    if (baseline.shape != (3,) or not np.all(np.isfinite(baseline))
            or not np.isfinite(ra_deg) or not np.isfinite(dec_deg)
            or not (0 <= ra_deg < 360) or not (-90 <= dec_deg <= 90)):
        raise ValueError("Expected finite ICRF baseline and valid sky coordinates")
    ra, dec = np.deg2rad([ra_deg, dec_deg])
    direction = np.array([np.cos(ra) * np.cos(dec), np.sin(ra) * np.cos(dec), np.sin(dec)])
    return round(float(baseline @ direction) / 299792.458 * 1_000_000_000)


@dataclass(frozen=True)
class StixQL:
    """Observed QL counts at unshifted Solar Orbiter spacecraft UTC."""

    source: str
    version: str
    center_ns: np.ndarray
    start_ns: np.ndarray
    stop_ns: np.ndarray
    channel_ids: np.ndarray
    energy_lo_kev: np.ndarray
    energy_hi_kev: np.ndarray
    counts: np.ndarray
    compression_error: np.ndarray
    rate_control: np.ndarray
    control_index: np.ndarray
    good: np.ndarray

    def series(self, channels=None):
        """Return observed rather than live-time-corrected rates.

        STIX quicklook counts lack corrections for deadtime, transmission,
        attenuator effects, and rate-control regimes. All channels come from
        the same observing network. Retain bin support for any future rebin.
        """
        wanted = self.channel_ids.tolist() if channels is None else list(channels)
        if not wanted or len(set(wanted)) != len(wanted):
            raise ValueError("Expected distinct, nonempty STIX channel IDs")
        selection = np.isin(self.channel_ids, wanted)
        if selection.sum() != len(wanted):
            raise ValueError("Unknown STIX channel ID")
        good = np.all(self.good[:, selection], axis=1)
        rate = np.full(len(self.center_ns), np.nan)
        count = self.counts[:, selection].sum(axis=1)
        seconds = (self.stop_ns - self.start_ns) / 1_000_000_000.0
        np.divide(count, seconds, where=good, out=rate)
        return Series(
            "solo-stix:ql:ch" + ",".join(map(str, sorted(wanted))),
            "solo-stix",
            "counts/s (wall time, uncorrected)",
            self.source,
            self.center_ns,
            rate,
            good,
        )


def read_stix_ql(file, *, source):
    """Read an extracted SOAR L1 quicklook FITS, not a SOAR tar response.

    DATE-OBS is the UTC reference. DATA TIME and TIMEDEL are centiseconds
    giving bin centers relative to that reference and full integration widths.
    The returned clock is not corrected to Earth or to the Sun. Missing rows
    are left absent. Nonzero rate-control regimes are retained but conservatively
    masked for the uncorrected rate view.
    """
    from astropy.io import fits
    from astropy.time import Time

    if not source:
        raise ValueError("STIX source provenance is required")
    with fits.open(file, memmap=False) as hdus:
        h = hdus[0].header
        if (h.get("INSTRUME") != "STIX" or h.get("LEVEL") != "L1"
                or (h.get("STYPE"), h.get("SSTYPE")) != (21, 6)
                or h.get("TIMESYS") != "UTC"):
            raise ValueError("Expected a Solar Orbiter STIX Level-1 quicklook light curve in UTC")
        data, energy, control = (hdus[name].data for name in ("DATA", "ENERGIES", "CONTROL"))
        if data.columns["time"].unit != "cs" or data.columns["timedel"].unit != "cs":
            raise ValueError("Expected STIX quicklook centiseconds")
        reference = Time(h["DATE-OBS"], format="isot", scale="utc")
        reference_ns = int(np.rint(reference.to_value("unix", subfmt="long") * 1_000_000_000))
        time_cs = np.array(data["time"], dtype=np.int64)
        duration_cs = np.array(data["timedel"], dtype=np.int64)
        counts = np.array(data["counts"], dtype=float)
        comp = np.array(data["counts_comp_err"], dtype=float)
        rcr = np.array(data["rcr"], copy=True)
        index = np.array(data["control_index"], copy=True)
        ids = np.array(energy["channel"], copy=True)
        lo = np.array(energy["e_low"], dtype=float)
        hi = np.array(energy["e_high"], dtype=float)
        if (not len(time_cs) or not len(ids) or len(np.unique(ids)) != len(ids)
                or counts.shape != (len(time_cs), len(ids)) or comp.shape != counts.shape
                or np.any(time_cs < 0) or np.any(time_cs > 8_640_000)
                or np.any(duration_cs <= 0) or np.any(duration_cs > 8_640_000)
                or np.any(np.diff(time_cs) <= 0)
                or not np.all(np.isfinite(lo) & np.isfinite(hi)) or np.any(lo >= hi)
                or not np.all(np.isin(index, control["index"]))):
            raise ValueError("Malformed STIX quicklook timing, energy, or control metadata")
        center = reference_ns + time_cs * 10_000_000
        half = duration_cs * 5_000_000
        start, stop = center - half, center + half
        good = ((rcr == 0)[:, None] & np.isfinite(counts) & (counts >= 0)
                & np.isfinite(comp) & (comp >= 0))
        # Packet boundaries can introduce a short overlap in archive data.
        # Keep both original supports, but neither has an unambiguous count rate.
        prior_overlap = np.maximum.accumulate(stop)[:-1] > start[1:]
        later_overlap = stop[:-1] > start[1:]
        good[1:][prior_overlap] = False
        good[:-1][later_overlap] = False
        version = str(h["VERSION"]).strip()

    arrays = (center, start, stop, ids, lo, hi, counts, comp, rcr, index, good)
    for array in arrays:
        array.flags.writeable = False
    return StixQL(source, version, *arrays)
