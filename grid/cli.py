"""Run a fixed-template search on a regularly sampled UTC or numeric grid."""
import argparse
import csv
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
import json
import re

import numpy as np

from grid.fusion import fit_background
from grid.search import search

_ISO = re.compile(
    r"(?P<seconds>\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2})"
    r"(?:\.(?P<fraction>\d{1,9}))?(?P<zone>Z|[+-]\d{2}:\d{2})"
)
_EPOCH = datetime(1970, 1, 1, tzinfo=timezone.utc)


def _time_grid(labels):
    def parse(s):
        match = _ISO.fullmatch(s)
        if match:
            zone = match["zone"]
            if zone != "Z" and (int(zone[1:3]) >= 24 or int(zone[4:]) >= 60):
                raise ValueError(f"Invalid UTC offset: {s}")
            when = datetime.fromisoformat(match["seconds"] + zone).astimezone(timezone.utc)
            delta = when - _EPOCH
            fraction_ns = int((match["fraction"] or "").ljust(9, "0"))
            return "UTC", (delta.days * 86400 + delta.seconds) * 10**9 + fraction_ns
        try:
            value = Decimal(s)
        except InvalidOperation:
            raise ValueError(f"Expected timezone-aware ISO 8601 or integer timestamps: {s}") from None
        if not value.is_finite() or abs(value) >= Decimal(2**63) or value != value.to_integral_value():
            raise ValueError(f"Expected a finite integer timestamp: {s}")
        return "numeric", int(value)

    entries = [parse(s) for s in labels]
    modes = {m for m, _ in entries}
    if len(modes) != 1:
        raise ValueError("Use one timestamp standard for the entire CSV")
    times = [n for _, n in entries]
    diffs = [b - a for a, b in zip(times, times[1:])]
    if not diffs or any(d <= 0 for d in diffs):
        raise ValueError("Timestamps must be strictly increasing")
    if any(d != diffs[0] for d in diffs):
        raise ValueError("Timestamps must have consistent cadence; align and QC before searching")
    return modes.pop(), diffs[0]


def load_aligned_csv(path):
    with open(path, encoding="utf-8", newline="") as handle:
        reader = csv.reader(handle)
        columns = next(reader, [])
        if len(columns) < 2 or any(not s.strip() for s in columns) or len(set(columns)) < len(columns):
            raise ValueError("Expected unique timestamp and sensor columns")
        times, values = [], []
        for row in reader:
            if len(row) != len(columns):
                raise ValueError(f"Wrong number of CSV fields at line {reader.line_num}")
            times.append(row[0].strip())
            values.append([float(v) for v in row[1:]])
    mode, cadence = _time_grid(times)
    x = np.asarray(values)
    if not np.isfinite(x).all():
        raise ValueError("Missing or nonfinite data; quality-control and align first")
    return times, columns[1:], x, mode, cadence


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("csv", help="CSV with UTC-aware timestamps or integer ticks, then sensor values")
    p.add_argument("--training", type=int, required=True)
    p.add_argument("--window", type=int, required=True)
    args = p.parse_args()
    try:
        times, channels, x, mode, cadence = load_aligned_csv(args.csv)
        if args.training < 2 or args.window < 1 or len(x) < args.training + 2*args.window:
            raise ValueError("Insufficient training, null and target samples")
        model = fit_background(x[:args.training])
        target = x[-args.window:]
        null = [x[i:i+args.window] for i in range(args.training, len(x)-2*args.window+1, args.window)]
        a = np.ones(x.shape[1])
        result = search(target, model, [a, -a], null)
    except (OSError, ValueError, csv.Error) as exc:
        p.error(str(exc))
    result["timestamp"] = times[len(x)-args.window+result["sample"]]
    result["channels"] = channels
    result["cadence_ns" if mode == "UTC" else "cadence_ticks"] = cadence
    result["warning"] = "Global p is conditional on exchangeable null blocks; not evidence of exotic physics."
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
