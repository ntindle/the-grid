"""Native-cadence audit of the two Ringler et al. Tonga pressure products."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
from xml.etree import ElementTree as ET

import numpy as np

from grid.ingestion import download
from grid.observations import Series
from grid.replay import checked_artifact, format_utc, summarize, utc_ns

NS = 10**9
NSMAP = {"s": "http://www.fdsn.org/xml/station/1"}


def read_pressure(path, *, seed_id, step_s, channel, network, units, source):
    """Reject fragmented or mislabeled inputs; do not fabricate samples."""
    from obspy import read

    stream = read(str(path), format="MSEED")
    if len(stream) != 1:
        raise ValueError("Expected exactly one continuous MiniSEED trace")
    trace = stream[0]
    if (trace.id != seed_id or trace.stats.delta != step_s
            or np.ma.isMaskedArray(trace.data)):
        raise ValueError("Unexpected MiniSEED identity, cadence or mask")
    time = trace.stats.starttime.ns + np.arange(trace.stats.npts, dtype=np.int64) * step_s * NS
    if not len(time) or time[-1] != trace.stats.endtime.ns:
        raise ValueError("MiniSEED timing extent mismatch")
    return Series(channel, network, units, source, time, trace.data, np.isfinite(trace.data))


def fiji_response(path, time_ns):
    """Select the exact 00.LDI epoch and return its canonical channel digest and gain."""
    root = ET.parse(path).getroot()
    nodes = root.findall("s:Network[@code='II']/s:Station[@code='MSVF']/"
                         "s:Channel[@code='LDI'][@locationCode='00']", NSMAP)

    def covers(node):
        def epoch(key):
            value = datetime.fromisoformat(node.attrib[key])
            return utc_ns((value if value.tzinfo else value.replace(tzinfo=timezone.utc)).isoformat())

        return (epoch("startDate") <= time_ns[0]
                and ("endDate" not in node.attrib or time_ns[-1] < epoch("endDate")))

    nodes = [node for node in nodes if covers(node)]
    if len(nodes) != 1:
        raise ValueError("Expected exactly one II.MSVF.00.LDI response covering the trace")
    channel = nodes[0]
    response = channel.find("s:Response", NSMAP)
    if response is None:
        raise ValueError("Missing Fiji instrument response")
    digest = hashlib.sha256(ET.canonicalize(ET.tostring(channel, encoding="unicode"),
                                            strip_text=True, rewrite_prefixes=True).encode()).hexdigest()
    stage = response.find("s:Stage[@number='1']", NSMAP)
    if len(response.findall("s:Stage", NSMAP)) != 1 or stage is None:
        raise ValueError("Expected a single scalar Fiji response stage")
    values = [channel.findtext("s:SampleRate", namespaces=NSMAP),
              response.findtext("s:InstrumentSensitivity/s:Value", namespaces=NSMAP),
              stage.findtext("s:StageGain/s:Value", namespaces=NSMAP)]
    units = [stage.findtext(f"s:Coefficients/s:{name}/s:Name", namespaces=NSMAP)
             for name in ("InputUnits", "OutputUnits")]
    if (any(v is None for v in values) or float(values[0]) != 1
            or units != ["Pa", "counts"] or float(values[1]) != float(values[2])
            or not np.isfinite(float(values[1])) or float(values[1]) <= 0):
        raise ValueError("Invalid Fiji pressure response")
    return digest, float(values[1])


def audit(manifest, directory, *, fetch=False):
    def locate(entry):
        path = directory / entry["filename"]
        if fetch and not path.exists():
            download(entry["url"], path)
        return path

    def describe(series):
        return {"units": series.units, "rows": len(series.time_ns),
                "start_utc": format_utc(series.time_ns[0]),
                "last_utc": format_utc(series.time_ns[-1]),
                "windows": {name: summarize(series, window)
                            for name, window in manifest["windows_utc"].items()}}

    observations = {}
    for name, entry in manifest["products"].items():
        path = checked_artifact(locate(entry), entry)
        observations[name] = read_pressure(path, source=entry["url"], **entry["trace"])
    raw = observations["fiji"]
    response = manifest["fiji_response"]
    digest, counts_per_pa = fiji_response(locate(response), raw.time_ns)
    if digest != response["channel_sha256"]:
        raise ValueError("Unexpected Fiji response channel checksum")
    calibrated = Series("II.MSVF.00.LDI_pressure", raw.network, "Pa",
                        f"{raw.source}; {response['url']}#{digest}",
                        raw.time_ns, raw.values / counts_per_pa, raw.good)
    return {"status": "descriptive pressure audit; no arrival fit or calibrated search",
            "windows_utc": manifest["windows_utc"], "fiji_counts_per_pa": counts_per_pa,
            "tonga": describe(observations["tonga"]), "fiji_raw": describe(raw),
            "fiji_pressure": describe(calibrated)}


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
