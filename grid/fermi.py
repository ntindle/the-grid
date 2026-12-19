"""Fermi GBM CTIME/CSPEC PHAII ingestion (Astropy optional)."""

from dataclasses import dataclass

import numpy as np

from .observations import Series


# NASA FSSC GRB 221009A GBM advisory; do not use bins overlapping these intervals.
# https://fermi.gsfc.nasa.gov/ssc/data/analysis/grb221009a.html
GRB_221009A_TRIGGER_MET = 687014224.987530
GRB_221009A_BAD_SECONDS = ((219, 277), (508, 514))
_BOUNDARY_TOLERANCE_S = 2e-6  # FITS MET values are double-precision seconds.


def _utc_ns(met, header):
    """Use the FITS TT reference epoch, not arithmetic on a UTC clock string."""
    from astropy.time import Time, TimeDelta

    if header.get("TIMESYS", "").strip().upper() != "TT" or header.get("TIMEUNIT") != "s":
        raise ValueError("Expected GBM MET in TT seconds")
    reference = Time(header["MJDREFI"], header["MJDREFF"], format="mjd", scale="tt")
    # Astropy's unix output provides the POSIX-compatible UTC scale for these
    # observations; the split epoch and long output avoid float64 Unix rounding.
    unix = (reference + TimeDelta(met, format="sec")).to_value("unix", subfmt="long")
    return np.rint(unix * 1_000_000_000).astype(np.int64)


@dataclass(frozen=True)
class FermiPHA:
    """Unresampled GBM counts, with UTC bin support and per-row quality."""
    source: str
    detector: str
    product: str
    start_ns: np.ndarray
    stop_ns: np.ndarray
    energy_lo_kev: np.ndarray
    energy_hi_kev: np.ndarray
    channel_ids: np.ndarray
    counts: np.ndarray
    exposure_s: np.ndarray
    quality: np.ndarray
    good: np.ndarray

    def series(self, channels=None):
        """Aggregate explicit channel IDs into a live-time-corrected rate.

        Times are bin centers for display, not point samples. Keep the returned
        Series with this object's start/stop/exposure for resampling. All GBM
        detectors share a network label and are not independent observatories.
        """
        wanted = self.channel_ids.tolist() if channels is None else list(channels)
        if not wanted or len(set(wanted)) != len(wanted):
            raise ValueError("Expected distinct, nonempty GBM channel IDs")
        selection = np.isin(self.channel_ids, wanted)
        if selection.sum() != len(wanted):
            raise ValueError("Unknown GBM channel ID")
        total = self.counts[:, selection].sum(axis=1, dtype=np.float64)
        rates = np.full(len(total), np.nan)
        np.divide(total, self.exposure_s, where=self.good, out=rates)
        usable = self.stop_ns > self.start_ns
        timestamp = self.start_ns[usable] + (self.stop_ns[usable] - self.start_ns[usable]) // 2
        order = np.argsort(timestamp, kind="stable")
        timestamp = timestamp[order]
        distinct = np.ones(len(timestamp), dtype=bool)
        ties = np.diff(timestamp) == 0
        distinct[1:] &= ~ties
        distinct[:-1] &= ~ties
        return Series(
            "fermi-gbm:" + self.detector.lower() + ":" + self.product.lower()
            + ":ch" + ",".join(map(str, sorted(wanted))),
            "fermi-gbm",
            "counts/s (live time)",
            self.source,
            timestamp[distinct],
            rates[usable][order][distinct],
            self.good[usable][order][distinct],
        )


def read_fermi_pha(file, *, source):
    """Read a local path or binary file object, preserving all measurements.

    Use the actual source URL or a stable dataset identifier as provenance.
    The 221009A advisory is applied by absolute GBM MET to both daily and
    triggered files. No bins within any data gap are synthesized.
    """
    from astropy.io import fits

    if not source:
        raise ValueError("GBM source provenance is required")
    with fits.open(file, memmap=False) as hdus:
        primary = hdus[0].header
        if primary.get("INSTRUME") != "GBM" or primary.get("DATATYPE") not in {"CTIME", "CSPEC"}:
            raise ValueError("Expected a Fermi GBM CTIME or CSPEC PHAII product")
        product, detector = primary["DATATYPE"], primary["DETNAM"]
        spectrum, bounds, gti = (hdus[name].data for name in ("SPECTRUM", "EBOUNDS", "GTI"))
        header = hdus["SPECTRUM"].header
        counts = np.array(spectrum["COUNTS"], copy=True)
        start = np.array(spectrum["TIME"], dtype=np.float64)
        stop = np.array(spectrum["ENDTIME"], dtype=np.float64)
        exposure = np.array(spectrum["EXPOSURE"], dtype=np.float64)
        quality = np.array(spectrum["QUALITY"], copy=True)
        ids = np.array(bounds["CHANNEL"], copy=True)
        energy_lo = np.array(bounds["E_MIN"], dtype=np.float64)
        energy_hi = np.array(bounds["E_MAX"], dtype=np.float64)
        gti_start = np.array(gti["START"], dtype=np.float64)
        gti_stop = np.array(gti["STOP"], dtype=np.float64)
        if (not len(start) or counts.shape != (len(start), len(ids))
                or not len(ids) or len(np.unique(ids)) != len(ids)
                or not np.all(np.isfinite(start) & np.isfinite(stop))
                or np.any(stop < start)
                or not np.all(np.isfinite(energy_lo) & np.isfinite(energy_hi))
                or np.any(energy_lo >= energy_hi)
                or not len(gti_start) or not np.all(np.isfinite(gti_start) & np.isfinite(gti_stop))
                or np.any(gti_stop <= gti_start) or np.any(gti_stop[:-1] > gti_start[1:])):
            raise ValueError("Malformed GBM bin, channel, or GTI support")

        # Daily archives can include a clock/backfill boundary with out-of-order
        # or overlapping bins. Sort records, retain support, and mask ambiguity.
        order = np.argsort(start, kind="stable")
        start, stop, exposure, quality, counts = (
            array[order] for array in (start, stop, exposure, quality, counts)
        )
        duration = stop - start
        good = ((quality == 0) & (duration > 0) & np.isfinite(exposure)
                & (exposure > 0) & (exposure <= duration + _BOUNDARY_TOLERANCE_S)
                & np.all(np.isfinite(counts) & (counts >= 0), axis=1))
        pos = np.flatnonzero(duration > 0)
        left, right = start[pos], stop[pos]
        prior_overlap = np.maximum.accumulate(right)[:-1] - left[1:] > _BOUNDARY_TOLERANCE_S
        later_overlap = right[:-1] - left[1:] > _BOUNDARY_TOLERANCE_S
        good[pos[1:][prior_overlap]] = False
        good[pos[:-1][later_overlap]] = False
        which = np.searchsorted(gti_start, start + _BOUNDARY_TOLERANCE_S, side="right") - 1
        good &= (which >= 0) & (stop <= gti_stop[np.maximum(which, 0)] + _BOUNDARY_TOLERANCE_S)

        # Apply the absolute advisory only on the actual GBM FITS reference
        # epoch, not on arbitrary TT FITS input with a different epoch.
        if header.get("MJDREFI") != 51910 or not np.isclose(
            header.get("MJDREFF", np.nan), 64.184 / 86400, rtol=0, atol=1e-12
        ):
            raise ValueError("Unexpected Fermi GBM MET epoch")
        for lo, hi in GRB_221009A_BAD_SECONDS:
            left = GRB_221009A_TRIGGER_MET + lo
            right = GRB_221009A_TRIGGER_MET + hi
            good &= ~((start < right) & (stop > left))

        start_ns, stop_ns = _utc_ns(start, header), _utc_ns(stop, header)

    arrays = (start_ns, stop_ns, energy_lo, energy_hi, ids, counts, exposure, quality, good)
    for array in arrays:
        array.flags.writeable = False
    return FermiPHA(source, detector, product, *arrays)
