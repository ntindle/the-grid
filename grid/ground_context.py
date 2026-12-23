"""Replay pinned coarse environmental context, never a radio detection score."""
import argparse
from collections import Counter
from datetime import date, datetime
import json
from pathlib import Path
import re

import numpy as np

from grid.goes import read_goes_xrs
from grid.ingestion import download
from grid.replay import checked_artifact, utc_ns

NS = 10**9


def read_kp(text, year):
    """GFZ definitive WDC fixed columns; Kp codes are tenths, not Ap."""
    rows = {}
    for line in text.splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        if len(line) < 58 or int(line[:2]) != year % 100:
            raise ValueError("Invalid GFZ WDC date or row length")
        day = date(year, int(line[2:4]), int(line[4:6]))
        if day in rows:
            raise ValueError("Duplicate Kp date")
        codes = tuple(int(line[i:i+2]) for i in range(12, 28, 2))
        if any(k not in {0, 3, 7, 10, 13, 17, 20, 23, 27, 30, 33, 37, 40,
                         43, 47, 50, 53, 57, 60, 63, 67, 70, 73, 77, 80,
                         83, 87, 90, 99} for k in codes):
            raise ValueError("Invalid Kp code")
        ap = line[55:58].strip()
        rows[day] = (tuple(None if k == 99 else k for k in codes),
                     int(ap) if ap else None)
    return rows


def read_dst(text, year, month):
    """Kyoto provisional monthly table; headings 1–24 mean hourly intervals."""
    month_name = datetime(year, month, 1).strftime("%B").upper()
    if not re.search(rf"\b{month_name}\s+{year}\b", text):
        raise ValueError("Unexpected Dst month")
    if "Hourly Equatorial Dst Values (PROVISIONAL)" not in text:
        raise ValueError("Expected provisional Dst table")
    rows = {}
    inside = False
    for line in text.splitlines():
        if line.strip() == "DAY":
            inside = True
            continue
        if inside and "</pre>" in line:
            break
        if not inside or not line.strip() or line.strip().startswith("<!--"):
            continue
        m = re.fullmatch(r"\s*(\d{1,2})\s+([\d\s+-]+)", line)
        if not m:
            raise ValueError("Unexpected Dst row")
        day = date(year, month, int(m[1]))
        vals = [int(v) for v in re.findall(r"[+-]?\d+", m[2])]
        if len(vals) != 24 or day in rows:
            raise ValueError("Expected 24 unique hourly Dst values per day")
        rows[day] = tuple(None if v == 9999 else v for v in vals)
    if not rows:
        raise ValueError("Missing Dst rows")
    return rows


def clock_minutes(clock):
    h, m, s = map(int, clock.split(":"))
    if not (0 <= h <= 23 and 0 <= m <= 59 and s == 0):
        raise ValueError("Expected minute-aligned clock within one UTC day")
    return 60*h + m


def overlapping_bins(values, minutes, lo, hi):
    """Report intersecting native support, not resampled context points."""
    return [{"start_minute_utc": i*minutes, "stop_minute_utc": (i+1)*minutes,
             "value": value}
            for i, value in enumerate(values)
            if i*minutes < hi and (i+1)*minutes > lo]


def _event_clock(value):
    if value == "////":
        return None
    if not re.fullmatch(r"\d{4}", value):
        raise ValueError("Invalid SWPC clock")
    h, m = int(value[:2]), int(value[2:])
    if h > 23 or m > 59:
        raise ValueError("Invalid SWPC clock")
    return h*60 + m


def swpc_context(text, day, lo, hi):
    """Catalog entries, not measured solar flux or proof of contamination.

    Keep uncertain timing qualifiers and report an exact right-boundary start
    separately. A catalog end at the left boundary is a conservative touch.
    """
    if f":Date: {day:%Y %m %d}" not in text:
        raise ValueError("Unexpected SWPC report date")
    overlaps, boundary, uncertain, qualified = [], [], [], []
    for line in text.splitlines():
        if not re.match(r"^\s*\d", line):
            continue
        m = re.fullmatch(
            r"\s*(\d+)\s*\+?\s+([A-Z]?)(\d{4}|////)\s+([A-Z]?)(\d{4}|////)"
            r"\s+([A-Z]?)(\d{4}|////)\s+(\S+)\s+(\S+)\s+(\S+)\s+(.*)",
            line)
        if not m:
            raise ValueError("Unparsed SWPC event row")
        start, end = _event_clock(m[3]), _event_clock(m[7])
        event = {"event": m[1], "start": m[2]+m[3], "maximum": m[4]+m[5],
                 "end": m[6]+m[7], "observatory": m[8], "type": m[10],
                 "details": m[11].strip()}
        if any(m[i] for i in (2, 4, 6)):
            qualified.append(event)
        if start is None or end is None or end < start:
            uncertain.append(event)
        elif start == hi or end == lo:
            boundary.append(event)
        elif start < hi and end >= lo:
            overlaps.append(event)
    return {"overlap": overlaps, "boundary": boundary, "uncertain": uncertain,
            "qualified_times": qualified}


def _hist(values):
    a = np.ma.asarray(values)
    counts = Counter(str(int(v)) for v in a.compressed())
    if np.ma.getmaskarray(a).sum():
        counts["missing"] = int(np.ma.getmaskarray(a).sum())
    return dict(sorted(counts.items()))


def goes_context(path, day, lo, hi):
    """Summarize XRS-B flux and provenance of one-minute native averages."""
    from netCDF4 import Dataset

    _, b = read_goes_xrs(path, satellite=16, source=path.name)
    origin = utc_ns(f"{day.isoformat()}T00:00:00Z")
    expected = origin + np.arange(1440, dtype=np.int64)*60*NS
    if not np.array_equal(b.time_ns, expected):
        raise ValueError("GOES daily time axis does not match manifest date")
    good = b.good[lo:hi]
    flux = b.values[lo:hi][good]
    if not len(flux):
        summary = None
    else:
        summary = dict(zip(("min", "median", "max"),
                           map(float, (np.min(flux), np.median(flux), np.max(flux)))))
    with Dataset(path) as ds:
        hist = {}
        for name in ("xrsb_flag", "xrsb_num", "xrsb_flag_excluded", "electron_correction_flag"):
            v = ds.variables[name]
            if v.shape != (1440,):
                raise ValueError(f"Unexpected GOES metadata shape: {name}")
            hist[name] = _hist(v[lo:hi])
        # Keep flags distinct; an excluded input or significant correction
        # on another diode does not imply an invalid XRS-B average.
    return {"native_bin_seconds": 60, "rows": hi-lo, "good_flux_rows": int(good.sum()),
            "xrsb_flux_W_m2": summary, "metadata_histograms": hist}


def audit(manifest, directory, *, fetch=False):
    def locate(entry):
        path = directory / entry["filename"]
        if fetch and not path.exists():
            download(entry["url"], path)
        return checked_artifact(path, entry)
    dates = [date.fromisoformat(r["date"]) for r in manifest["days"]]
    if not dates or len(set(dates)) != len(dates) or len({(d.year, d.month) for d in dates}) != 1:
        raise ValueError("Expected distinct dates within one month")
    lo, hi = map(clock_minutes, manifest["window_utc"])
    if not lo < hi:
        raise ValueError("Invalid window")
    kp = read_kp(locate(manifest["kp"]).read_text(), dates[0].year)
    dst = read_dst(locate(manifest["dst"]).read_text(), dates[0].year, dates[0].month)
    rows = []
    for entry, day in zip(manifest["days"], dates):
        codes, ap = kp[day]
        rows.append({"date": day.isoformat(), "role": entry["role"],
                     "kp_x10": overlapping_bins(codes, 180, lo, hi),
                     "kp_ap_daily": ap,
                     "kp_preceding_native_bin": overlapping_bins(codes, 180, max(0, lo//180*180-180), lo//180*180),
                     "dst_nT_provisional": overlapping_bins(dst[day], 60, lo, hi),
                     "goes": goes_context(locate(entry["goes"]), day, lo, hi),
                     "swpc": swpc_context(locate(entry["swpc"]).read_text(), day, lo, hi)})
    return {"status": "environmental context only; no qualified nulls or signal score",
            "window_utc": manifest["window_utc"], "days": rows}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("raw_directory", type=Path)
    parser.add_argument("--fetch", action="store_true")
    args = parser.parse_args()
    print(json.dumps(audit(json.loads(args.manifest.read_text()), args.raw_directory,
                           fetch=args.fetch), indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
