"""Two fixed QSPA windows, two frequency bands; descriptive attribution only."""
import argparse
import json
from pathlib import Path

import numpy as np

from grid.ingestion import download
from grid.replay import checked_artifact, utc_ns
from grid.qspa_replay import (BAND, CLOCK_TOL_NS, MARGIN, NPTS, NS,
                              conditioned, inverse_band, records, response_for)

BODY_BAND = (.015, .02, .08, .1)
BODY_BLOCK = 300
EXPECTED = tuple(f"IU.QSPA.{loc}.{ch}" for loc, ch in (
    ("00", "LHZ"), ("10", "LHZ"), ("60", "LHZ"), ("70", "LHZ"), ("80", "LHZ"),
    ("40", "LF1"), ("40", "LF2"), ("40", "LFZ")))
# Fixed theoretical surface-receiver iasp91 predictions, not measured picks.
# USGS us6000my20; source 14.4264, -92.4617, 61.91 km; QSPA -89.9289, 144.4382.
PHASES = {"Pdiff": "2024-05-12T11:53:10.536499Z",
          "PP": "2024-05-12T11:57:30.000478Z"}
SC = "2024-05-10T17:05:00Z"


def block_summary(values, i, length, aligned):
    a = values[:, i:i+length]
    demean = a-a.mean(axis=1, keepdims=True)
    rms = np.sqrt(np.mean(demean**2, axis=1))
    corr = [[None if not aligned or rms[j] == 0 or rms[k] == 0
             else float(np.mean(demean[j]*demean[k])/(rms[j]*rms[k]))
             for k in range(len(a))] for j in range(len(a))]
    return {"demeaned_rms_native_units": rms.tolist(), "zero_lag_correlation": corr,
            "rms_ratio_00_to_10": None if rms[1] == 0 else float(rms[0]/rms[1])}


def summarize(values, lo, length, aligned, annotations):
    if values.shape != (len(EXPECTED), NPTS) or not np.isfinite(values).all():
        raise ValueError("Expected eight complete channel traces")
    if length <= 0 or (NPTS-2*MARGIN) % length:
        raise ValueError("Block size does not tile fixed interior")
    blocks = []
    for i in range(MARGIN, NPTS-MARGIN, length):
        start, stop = lo+i*NS, lo+(i+length)*NS
        blocks.append({"sample_index_range": [i,i+length],
                       "nominal_window_ns": [start,stop],
                       "annotations": [name for name,t in annotations.items()
                                       if start <= utc_ns(t) < stop],
                       **block_summary(values, i, length, aligned)})
    return blocks


def window(manifest, directory, annotations, *, fetch=False):
    lo, hi = map(utc_ns, manifest["window_utc"])
    if hi-lo != NPTS*NS:
        raise ValueError("Expected fixed three-hour window")
    items = manifest["products"]
    if tuple(i["seed_id"] for i in items) != EXPECTED:
        raise ValueError("Unexpected channel identity/order")
    def locate(entry):
        path = directory/entry["filename"]
        if fetch and not path.exists():
            download(entry["url"], path)
        return path

    outputs, times, long_values, body_values = [], [], [], []
    for item in items:
        seed = item["seed_id"]
        x, t, recs = records(checked_artifact(locate(item["waveform"]), item["waveform"]),
                             seed, lo, hi)
        h, response = response_for(locate(item["response"]), item["response"], seed, t)
        v = conditioned(x)
        long, lg = inverse_band(v, h, BAND)
        body, bg = inverse_band(v, h, BODY_BAND)
        outputs.append({"source": item, "response": response, "records": recs,
                        "native_start_ns": int(t[0]), "native_last_ns": int(t[-1]),
                        "raw_counts": x.tolist(), "storm_band_native_units": long.tolist(),
                        "body_band_native_units": body.tolist(),
                        "storm_gain": lg, "body_gain": bg})
        times.append(t)
        long_values.append(long)
        body_values.append(body)
    skew = int(np.max(np.ptp(np.stack(times), axis=0)))
    aligned = skew <= CLOCK_TOL_NS
    return {"window_utc": manifest["window_utc"], "annotations": annotations,
            "max_corresponding_native_label_skew_ns": skew, "relative_label_match": aligned,
            "channels": outputs,
            "storm_blocks": summarize(np.stack(long_values), lo, MARGIN, aligned, annotations),
            "body_blocks": summarize(np.stack(body_values), lo, BODY_BLOCK, aligned, annotations)}


def compare(storm, quake, storm_dir, quake_dir, *, fetch=False):
    if storm["window_utc"] != ["2024-05-10T16:00:00Z", "2024-05-10T19:00:00Z"] or (
       quake["window_utc"] != ["2024-05-12T11:15:00Z", "2024-05-12T14:15:00Z"]):
        raise ValueError("Unexpected comparison windows")
    return {"status": "retrospective uncalibrated same-site comparison",
            "global_p": None, "storm_band_hz": BAND, "body_band_hz": BODY_BAND,
            "edge_support_samples": MARGIN,
            "earthquake": quake["event"], "theoretical_phases": PHASES,
            "storm": window(storm, storm_dir, {"published_SC": SC}, fetch=fetch),
            "quake": window(quake, quake_dir,
                            {f"theoretical_{k}": v for k,v in PHASES.items()}, fetch=fetch)}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("storm_manifest", type=Path)
    p.add_argument("quake_manifest", type=Path)
    p.add_argument("storm_directory", type=Path)
    p.add_argument("quake_directory", type=Path)
    p.add_argument("--fetch", action="store_true")
    args = p.parse_args()
    print(json.dumps(compare(json.loads(args.storm_manifest.read_text()),
                             json.loads(args.quake_manifest.read_text()),
                             args.storm_directory, args.quake_directory, fetch=args.fetch),
                     allow_nan=False))


if __name__ == "__main__":
    main()
