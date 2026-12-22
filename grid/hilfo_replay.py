"""Audit pinned HILFO event and comparison coverage, without scoring signals."""
import argparse
from collections import Counter
from datetime import datetime
import json
from pathlib import Path

from grid.hilfo import read_hilfo_csv
from grid.ingestion import download
from grid.replay import checked_artifact


def audit_window(rows, lo, hi):
    selected = [(stamp, values) for stamp, values in rows if lo <= stamp < hi]
    records = {}
    conflicts = set()
    for stamp, values in selected:
        if records.setdefault(stamp, values) != values:
            conflicts.add(stamp)
    times = list(records)
    steps = Counter(int((b - a).total_seconds()) for a, b in zip(times, times[1:]))
    return {
        "physical_rows": len(selected),
        "unique_labels": len(times),
        "repeated_rows": len(selected) - len(times),
        "conflicting_labels": len(conflicts),
        "step_histogram_seconds": dict(sorted(steps.items())),
    }


def audit(manifest, directory, *, fetch=False):
    reports = []
    for entry in manifest["products"]:
        path = directory / entry["filename"]
        if fetch and not path.exists():
            download(entry["url"], path)
        labels, rows = read_hilfo_csv(checked_artifact(path, entry))
        if set(labels) != set(manifest["channel_labels"]):
            raise ValueError("unexpected HILFO channel inventory")
        windows = {}
        for name, clocks in manifest["windows_utc"].items():
            if name == "solar_challenge" and entry["role"] != "event":
                continue
            lo, hi = (datetime.fromisoformat(f"{entry['date']}T{clock}Z") for clock in clocks)
            windows[name] = audit_window(rows, lo, hi)
        reports.append({"date": entry["date"], "role": entry["role"], "windows": windows})
    return {"status": "coverage only; no signal score or calibrated controls",
            "channel_labels": manifest["channel_labels"],
            "windows_utc": manifest["windows_utc"], "products": reports}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("raw_directory", type=Path)
    parser.add_argument("--fetch", action="store_true")
    args = parser.parse_args()
    print(json.dumps(audit(json.loads(args.manifest.read_text()), args.raw_directory,
                           fetch=args.fetch), indent=2))


if __name__ == "__main__":
    main()
