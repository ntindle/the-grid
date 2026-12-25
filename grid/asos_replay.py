"""Pinned regional ASOS replay: coverage, raw pressure slots and context only."""
import argparse
from collections import Counter
import json
from pathlib import Path

from grid.asos import read_page2, window_report
from grid.ingestion import download
from grid.replay import checked_artifact


def audit(manifest, directory, *, fetch=False):
    stations = {}
    for station, entry in manifest["stations"].items():
        path = directory / entry["filename"]
        if fetch and not path.exists():
            download(entry["url"], path)
        records = read_page2(checked_artifact(path, entry), station=station,
                             month=entry["month"], utc_offset_hours=entry["utc_offset_hours"])
        counts = Counter(r.utc_ns for r in records)
        windows = {}
        for name, window in entry["windows"].items():
            report = window_report(records, *window["bounds_utc"])
            report["role"] = window["role"]
            report["context"] = window.get("context", [])
            windows[name] = report
        stations[station] = {
            "source": {k: entry[k] for k in ("url", "bytes", "sha256", "month", "utc_offset_hours")},
            "site_dependency": f"NOAA ASOS {station}",
            "physical_rows": len(records), "distinct_labels": len(counts),
            "duplicate_labels": sum(n > 1 for n in counts.values()),
            "windows": windows,
        }
    return {
        "status": "descriptive archive replay; no arrival fit, detection or calibrated null",
        "pressure_units": "integer thousandths of inch Hg; original six-character fields retained",
        "sampling": {"nominal_average_s": 60, "operational_subsample_s": 10,
                     "archive_label_convention": "UTC label preserved; exact averaging phase unverified"},
        "context_model": manifest.get("context_model"),
        "stations": stations,
    }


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
