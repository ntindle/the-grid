"""Replay individual Cook channels with pinned training/target files and context."""
import argparse
import json
from pathlib import Path

import numpy as np

from grid.cook import STEP_NS, read_cook_csv
from grid.discovery import discover
from grid.ingestion import download
from grid.observations import Series
from grid.replay import checked_artifact, utc_ns


def replay(manifest, directory, *, fetch=False):
    config = manifest["inclusive_discovery"]
    dates = [config["training_date"], config["target_date"]]
    if dates[0] >= dates[1]:
        raise ValueError("Training date must precede target date")
    entries = []
    for day in dates:
        matches = [entry for entry in manifest["products"] if entry["date"] == day]
        if len(matches) != 1:
            raise ValueError("Expected one pinned product per configured date")
        entries.append(matches[0])
    windows = [tuple(utc_ns(f"{day}T{clock}Z") for clock in manifest["window_utc"])
               for day in dates]
    source = "cook:sha256:" + ":".join(e["sha256"] for e in entries)
    streams = []
    for entry in entries:
        path = directory / entry["filename"]
        if fetch and not path.exists():
            download(entry["url"], path)
        streams.append(read_cook_csv(checked_artifact(path, entry), source=entry["sha256"]))

    start, stop = windows[1]
    # Catalog intervals are descriptive annotations, not evidence or vetoes.
    # They are minute-labeled, so use the declared half-open interpretation.
    contexts = {}
    for event in entries[1]["catalog_xray_events_utc"]:
        lo, hi = (utc_ns(f"{dates[1]}T{event[key]}:00Z") for key in ("start", "end"))
        if lo >= hi:
            raise ValueError("Invalid catalog interval")
        for stamp in range(start, stop, STEP_NS):
            if lo <= stamp < hi:
                contexts.setdefault(stamp, []).append(f"SWPC {event['class']} catalog overlap")

    scans = []
    for pairs in zip(*streams, strict=True):
        a, b = pairs
        if (a.channel, a.network, a.units) != (b.channel, b.network, b.units):
            raise ValueError("Cook channel identity changed")
        slices = [slice(*map(int, np.searchsorted(s.time_ns, w)))
                  for s, w in zip(pairs, windows, strict=True)]
        joined = Series(a.channel, a.network, a.units, source,
                        *[np.concatenate([getattr(s, name)[sl]
                                          for s, sl in zip(pairs, slices, strict=True)])
                          for name in ("time_ns", "values", "good")])
        # All indices refer to normalized parsed measurement records,
        # excluding file headers. Ranges map every joined source_row to
        # the original file's parsed record, even if a target row is absent.
        offset = 0
        ranges = []
        for entry, sl in zip(entries, slices, strict=True):
            length = sl.stop - sl.start
            ranges.append({"joined_rows": [offset, offset+length],
                           "file_records": [sl.start, sl.stop],
                           "filename": entry["filename"], "sha256": entry["sha256"],
                           "url": entry["url"]})
            offset += length

        options = dict(training_start_ns=windows[0][0], training_stop_ns=windows[0][1],
                       start_ns=start, stop_ns=stop, step_ns=STEP_NS,
                       templates={"positive": [1], "negative": [-1]})
        plain = discover([joined], **options)
        tagged = discover([joined], contexts=contexts, **options)
        # Compare the entire result, not only peak scores, without altering
        # the output annotation or storing a second report on disk.
        untagged_rows = [{**row, "context": []} for row in tagged["rows"]]
        if {**tagged, "rows": untagged_rows} != plain:
            raise ValueError("Context annotation changed the discovery evidence")
        scans.append({"channel": a.channel, "source_record_ranges": ranges,
                      "context_invariant": True, "scan": tagged})
    return {
        "status": "descriptive engineering replay; no qualified control or detection",
        "training_date": dates[0], "target_date": dates[1],
        "catalog": manifest["catalog"], "catalog_intervals": entries[1]["catalog_xray_events_utc"],
        "external_reference": config.get("external_reference"),
        "context_rule": "half-open catalog interval intersected with native sample labels",
        "channels": scans,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("raw_directory", type=Path)
    parser.add_argument("--fetch", action="store_true")
    args = parser.parse_args()
    print(json.dumps(replay(json.loads(args.manifest.read_text()), args.raw_directory,
                            fetch=args.fetch), indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
