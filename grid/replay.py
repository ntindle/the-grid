"""Descriptive replay of pinned archive files; never reports a detection p-value."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import tarfile
import zipfile

import numpy as np

from grid.algiers import read_algiers
from grid.fermi import read_fermi_pha
from grid.goes import read_goes_xrs
from grid.stix import geocentric_offset_ns, read_stix_ql

NS = 10**9
EPOCH = datetime(1970, 1, 1, tzinfo=timezone.utc)


def utc_ns(value):
    when = datetime.fromisoformat(value)
    if when.tzinfo is None:
        raise ValueError("A UTC offset is required")
    dt = when.astimezone(timezone.utc) - EPOCH
    return (dt.days * 86400 + dt.seconds) * NS + dt.microseconds * 1000


def format_utc(ns):
    seconds, fraction = divmod(int(ns), NS)
    return datetime.fromtimestamp(seconds, timezone.utc).strftime("%Y-%m-%dT%H:%M:%S") + f".{fraction:09}Z"


def checked_artifact(path, entry):
    if path.stat().st_size != entry["bytes"]:
        raise ValueError(f"Unexpected size: {path.name}")
    with path.open("rb") as f:
        actual = hashlib.file_digest(f, "sha256").hexdigest()
    if actual != entry["sha256"]:
        raise ValueError(f"Unexpected checksum: {path.name}")
    return path


def unpack_member(archive, destination, entry):
    """Extract only pinned bytes, never archive paths or links."""
    if "tar_member" in entry:
        with tarfile.open(archive) as ar:
            member = ar.getmember(entry["tar_member"])
            if not member.isfile() or member.size != entry["bytes"]:
                raise ValueError("Unexpected archive member type or size")
            with ar.extractfile(member) as src:
                data = src.read(entry["bytes"] + 1)
    elif "zip_member" in entry:
        with zipfile.ZipFile(archive) as ar:
            member = ar.getinfo(entry["zip_member"])
            if member.is_dir() or member.file_size != entry["bytes"]:
                raise ValueError("Unexpected archive member type or size")
            with ar.open(member) as src:
                data = src.read(entry["bytes"] + 1)
    else:
        raise ValueError("No archive member specified")
    if len(data) != entry["bytes"] or hashlib.sha256(data).hexdigest() != entry["sha256"]:
        raise ValueError("Extracted member does not match manifest")
    if destination.exists():
        return checked_artifact(destination, entry)
    with destination.open("xb") as f:
        f.write(data)
    return destination


def summarize(series, window, *, correction_ns=0):
    lo, hi = map(utc_ns, window)
    time = series.time_ns + correction_ns
    inside = (time >= lo) & (time < hi)
    good = np.flatnonzero(inside & series.good)
    answer = {"units": series.units, "rows": int(inside.sum()), "good_rows": len(good)}
    if len(good):
        values = series.values[good]
        peak = int(good[np.argmax(values)])
        answer.update(
            minimum=float(np.min(values)),
            median=float(np.median(values)),
            maximum=float(series.values[peak]),
            maximum_utc=format_utc(time[peak]),
        )
    return answer


def replay(manifest, directory, *, omit_algiers=False):
    entries = manifest["artifacts"]
    windows = manifest["windows_utc"]

    def locate(key):
        entry = entries[key]
        return checked_artifact(directory / entry["filename"], entry), entry

    fermi_path, fermi = locate("fermi")
    goes_path, goes = locate("goes")
    gbm = read_fermi_pha(fermi_path, source=fermi["canonical"]).series(fermi["channel_ids"])
    solar = read_goes_xrs(goes_path, satellite=16, source=goes["url"])
    stix_path, stix = locate("stix")
    stix_product = read_stix_ql(stix_path, source=stix["url"])
    stix_series = stix_product.series(stix["channel_ids"])
    offset = geocentric_offset_ns(stix["earth_to_spacecraft_icrf_km"],
                                  *stix["source_direction_icrf_ra_dec_deg"])
    report = {
        "status": manifest["status"],
        "reference_utc": manifest["reference_utc"],
        "fermi": {key: summarize(gbm, windows[key]) for key in ("pretrigger", "prompt", "main_emission")},
        "stix": {
            "geocentric_offset_s": offset / NS,
            **{key: summarize(stix_series, windows[key], correction_ns=offset)
               for key in ("pretrigger", "prompt", "main_emission")},
        },
        "goes_solar_context": {s.channel: summarize(s, windows["goes_context"]) for s in solar},
    }
    if omit_algiers:
        report["algiers"] = {"status": "Explicitly omitted"}
    else:
        ground_path, ground = locate("algiers")
        vl = read_algiers(ground_path, source=ground["citation"])
        report["algiers"] = {
            "channel": vl.series.channel,
            "frequency_hz": vl.frequency_hz,
            "gps_quality_raw": vl.gps_quality_raw,
            "pretrigger": summarize(vl.series, windows["ground_baseline"]),
            "response": summarize(vl.series, windows["ground_response"]),
        }
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("raw_directory", type=Path)
    parser.add_argument("--unpack-stix", type=Path, help="Extract the verified FITS member from a downloaded ESA tar")
    parser.add_argument("--unpack-algiers", type=Path, help="Extract the verified MAT member from a downloaded Mendeley ZIP")
    parser.add_argument("--omit-algiers", action="store_true", help="Run without the ground VLF product")
    args = parser.parse_args()
    manifest = json.loads(args.manifest.read_text())
    for key in ("stix", "algiers"):
        archive = getattr(args, f"unpack_{key}")
        if archive:
            entry = manifest["artifacts"][key]
            unpack_member(archive, args.raw_directory / entry["filename"], entry)
    print(json.dumps(replay(manifest, args.raw_directory, omit_algiers=args.omit_algiers), indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
