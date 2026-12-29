"""Native-label, single-receiver HILFO contrast replay (uncalibrated)."""
import argparse
from collections import defaultdict
from datetime import date, datetime, timedelta
import json
from pathlib import Path

import numpy as np

from grid.ground_context import clock_minutes, swpc_context
from grid.hilfo import read_hilfo_csv
from grid.ingestion import download
from grid.replay import checked_artifact

TRAINING_DATE = "2022-10-08"
OFFSETS = tuple(range(-30, 30, 5))
MIN_TRAINING = 60
MAD_FACTOR = 1.4826
ELEVATED = 4.


def native_window(labels, rows, channels, lo, hi):
    """Retain all parsed record indices, resolve duplicates per channel only."""
    order = [labels.index(ch) for ch in channels]
    grouped = defaultdict(list)
    for index, (stamp, values) in enumerate(rows):
        if lo <= stamp < hi:
            grouped[stamp].append((index, [values[i] for i in order]))
    resolved = {}
    for stamp, records in grouped.items():
        resolved[stamp] = [
            records[0][1][j] if all(v[j] == records[0][1][j] for _, v in records) else None
            for j in range(len(channels))
        ]
    result = []
    for stamp, records in sorted(grouped.items()):
        support = [stamp + timedelta(seconds=offset) for offset in OFFSETS]
        missing = [offset for offset, t in zip(OFFSETS, support) if t not in grouped]
        contrast, reasons = [], []
        for j in range(len(channels)):
            if missing:
                contrast.append(None)
                reasons.append("window_boundary" if any(t < lo or t >= hi for t in support)
                               else "missing_exact_support")
            elif any(resolved[t][j] is None for t in support):
                contrast.append(None)
                reasons.append("conflicting_duplicate")
            else:
                v = [resolved[t][j] for t in support]
                value = float(np.mean(v[6:]) - np.mean(v[:6]))
                if not np.isfinite(value):
                    raise ValueError("Nonfinite contrast")
                contrast.append(value)
                reasons.append("valid")
        result.append({"utc": stamp.isoformat(), "records": [
            {"parsed_index": i, "values": v} for i, v in records],
            "resolved": resolved[stamp], "missing_support_offsets_s": missing,
            "contrast": contrast, "contrast_status": reasons})
    return result


def fit(rows, channels):
    """A fixed per-channel robust scale, never pooled across receivers."""
    models = []
    for j, ch in enumerate(channels):
        a = np.array([r["contrast"][j] for r in rows if r["contrast"][j] is not None])
        center = float(np.median(a)) if len(a) else None
        scale = float(MAD_FACTOR * np.median(np.abs(a-center))) if len(a) else None
        valid = len(a) >= MIN_TRAINING and np.isfinite(scale) and scale > 0
        models.append({"channel": ch, "n": len(a), "median": center, "scale": scale,
                       "usable": bool(valid)})
    return models


def score_rows(rows, models, catalog):
    """Catalog context is attached, never used for scoring or membership."""
    xray = [e for e in catalog["overlap"] if e["type"] == "XRA"
            and e["start"].isdigit() and e["end"].isdigit()]
    for r in rows:
        stamp = datetime.fromisoformat(r["utc"])
        seconds = 3600*stamp.hour + 60*stamp.minute + stamp.second
        r["xray_catalog_overlap"] = [e["event"] for e in xray
            if 60*(60*int(e["start"][:2])+int(e["start"][2:])) <= seconds
            < 60*(60*int(e["end"][:2])+int(e["end"][2:]))]
        r["z"] = [None if v is None or not m["usable"] else (v-m["median"])/m["scale"]
                  for v, m in zip(r["contrast"], models, strict=True)]
        if any(z is not None and not np.isfinite(z) for z in r["z"]):
            raise ValueError("Nonfinite standardized contrast")


def summarize(rows, channels):
    summaries = []
    for j, ch in enumerate(channels):
        scored = [(r["utc"], r["z"][j]) for r in rows if r["z"][j] is not None]
        peak = max((abs(z) for _, z in scored), default=None)
        summaries.append({"channel": ch, "scored": len(scored),
            "elevated": sum(abs(z) >= ELEVATED for _, z in scored),
            "peak_abs_z": peak,
            "peak_labels": [{"utc": stamp, "signed_z": z} for stamp, z in scored if abs(z) == peak]})
    return summaries


def replay(manifest, context_manifest, directory, *, fetch=False):
    channels = manifest["channel_labels"]
    window = manifest["windows_utc"]["same_hour"]
    if window != context_manifest["window_utc"]:
        raise ValueError("Context and radio windows differ")
    if not channels or len(set(channels)) != len(channels):
        raise ValueError("Duplicate or empty channel inventory")
    context = {entry["date"]: entry["swpc"] for entry in context_manifest["days"]}
    days = [e["date"] for e in manifest["products"]]
    if len(set(days)) != len(days) or TRAINING_DATE not in days or set(days) != set(context):
        raise ValueError("Expected matching distinct dates and fixed training day")

    def locate(e):
        p = directory / e["filename"]
        if fetch and not p.exists():
            download(e["url"], p)
        return checked_artifact(p, e)

    reports = []
    for entry in manifest["products"]:
        day = entry["date"]
        labels, rows = read_hilfo_csv(locate(entry))
        if set(labels) != set(channels):
            raise ValueError("Unexpected channel inventory")
        lo, hi = (datetime.fromisoformat(f"{day}T{clock}Z") for clock in window)
        native = native_window(labels, rows, channels, lo, hi)
        swpc = context[day]
        catalog = swpc_context(locate(swpc).read_text(), date.fromisoformat(day),
                               *map(clock_minutes, window))
        reports.append({"date": day, "role": entry["role"], "training_overlap": day == TRAINING_DATE,
                        "radio_source": entry, "catalog_source": swpc, "catalog": catalog,
                        "rows": native})
    models = fit(next(r["rows"] for r in reports if r["training_overlap"]), channels)
    for report in reports:
        score_rows(report["rows"], models, report["catalog"])
        report["summary"] = summarize(report["rows"], channels)
    return {"status": "descriptive native-label scan; no qualified null or detection",
            "global_p": None, "network": "HILFO single receiver", "channels": channels,
            "window_utc": window, "training_date": TRAINING_DATE, "offsets_s": OFFSETS,
            "elevated_abs_z": ELEVATED, "background": models, "days": reports}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("context_manifest", type=Path)
    parser.add_argument("raw_directory", type=Path)
    parser.add_argument("--fetch", action="store_true")
    args = parser.parse_args()
    print(json.dumps(replay(json.loads(args.manifest.read_text()),
                            json.loads(args.context_manifest.read_text()),
                            args.raw_directory, fetch=args.fetch), allow_nan=False))


if __name__ == "__main__":
    main()
