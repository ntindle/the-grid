"""Descriptive THEMIS SST GRB replay and control coverage audit."""
import argparse
import json
from pathlib import Path

import numpy as np

from grid.ingestion import download
from grid.replay import checked_artifact, summarize, utc_ns
from grid.themis import read_themis_sst


def replay(manifest, directory, *, fetch=False):
    reports = []
    for entry in manifest["products"]:
        path = directory / entry["filename"]
        if fetch and not path.exists():
            download(entry["url"], path)
        checked_artifact(path, entry)
        product = read_themis_sst(path, probe=entry["probe"], source=entry["url"],
                                  species=entry["species"])
        index = entry["channel_index"]
        s = product.series(index)
        energy = product.energy_ev[:, index]
        r = {"probe": entry["probe"], "date": entry["date"], "role": entry["role"],
             "energy_ev": entry["expected_energy_ev"], "windows": {}}
        for name, window in manifest["windows_utc"].items():
            dates = [f"{entry['date']}T{t}Z" for t in window]
            lower, upper = map(utc_ns, dates)
            indices = (product.center_ns >= lower) & (product.center_ns < upper)
            flags, counts = np.unique(product.quality[indices], return_counts=True)
            bin_energy = energy[indices & np.isfinite(energy)]
            if len(bin_energy) and not np.all(bin_energy == entry["expected_energy_ev"]):
                raise ValueError(f"Unexpected archive channel center in {entry['filename']}")
            summary = summarize(s, dates)
            summary["raw_quality_counts"] = {str(k): int(n) for k, n in zip(flags, counts)}
            widths = (product.stop_ns - product.start_ns)[indices & product.good[:, index]]
            summary["integration_widths_s"] = (np.unique(widths) / 1e9).tolist()
            r["windows"][name] = summary
        reports.append(r)
    return {"status": manifest["status"], "reference_utc": manifest["reference_utc"],
            "results": reports}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("raw_directory", type=Path)
    parser.add_argument("--fetch", action="store_true", help="Download missing pinned CDFs")
    args = parser.parse_args()
    manifest = json.loads(args.manifest.read_text())
    print(json.dumps(replay(manifest, args.raw_directory, fetch=args.fetch),
                     indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
