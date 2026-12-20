"""Audit pinned Cook VLF window coverage; do not score unqualified controls."""
import argparse
import json
from pathlib import Path

from grid.cook import STEP_NS, read_cook_csv
from grid.ingestion import download
from grid.observations import align_exact
from grid.replay import checked_artifact, utc_ns


def audit(manifest, directory, *, fetch=False):
    reports = []
    for entry in manifest["products"]:
        path = directory / entry["filename"]
        if fetch and not path.exists():
            download(entry["url"], path)
        streams = read_cook_csv(checked_artifact(path, entry), source=entry["url"])
        lo, hi = (utc_ns(f"{entry['date']}T{clock}Z") for clock in manifest["window_utc"])
        aligned = align_exact(streams, lo, hi, STEP_NS)
        count = int(aligned.valid.all(axis=1).sum())
        reports.append({
            "date": entry["date"],
            "role": entry["role"],
            "catalog_xray_events_utc": entry["catalog_xray_events_utc"],
            "expected_rows": len(aligned.time_ns),
            "parsed_rows": count,
            "missing_rows": len(aligned.time_ns) - count,
        })
    return {"status": "coverage only; no instrument QC or calibrated controls",
            "window_utc": manifest["window_utc"], "products": reports}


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
