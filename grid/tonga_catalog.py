"""Inclusive pressure-phase candidate catalog with external model annotations."""
import argparse
from decimal import Decimal
import json
from math import pi
from pathlib import Path
from statistics import median

from grid import asos, neumayer
from grid.ingestion import download
from grid.replay import NS, checked_artifact, format_utc, utc_ns
from grid.tonga_phase import HALF, DEVELOPMENT, HOLDOUT, band, distance_m

MINUTE = asos.MINUTE_NS
START = "2022-01-14T00:00:00Z"
BASELINE_END = "2022-01-15T00:00:00Z"
STOP = "2022-01-20T00:00:00Z"
ORIGIN = "2022-01-15T04:28:00Z"
SPEED = 318.2
# Convert native integer thousandths of inHg to hPa (conventional inHg).
HPA_PER_MILLI_INHG = Decimal("0.0338638866667")


def contrasts(window, channels, *, source):
    """Exact native-label contrasts; conversion only after complete support."""
    rows = window["minutes"]
    times = [utc_ns(m["utc_label"]) for m in rows]
    if any(b-a != MINUTE for a, b in zip(times, times[1:])):
        raise ValueError("Explicit consecutive minute labels required")
    if source not in ("asos", "neumayer"):
        raise ValueError("Unsupported pressure source")

    def value(slot):
        if slot["status"] != "numeric":
            return None
        return (Decimal(slot["milli_inhg"])*HPA_PER_MILLI_INHG
                if source == "asos" else Decimal(slot["hpa"]))

    values = {ch: [value(m["slots"][ch]) for m in rows] for ch in channels}
    trace = []
    for i,t in enumerate(times):
        scores = {}
        if HALF <= i <= len(rows)-HALF:
            for ch, xs in values.items():
                support = xs[i-HALF:i+HALF]
                if all(x is not None for x in support):
                    scores[ch] = (sum(support[HALF:])-sum(support[:HALF]))/HALF
        trace.append((t, scores, median(scores.values()) if scores else None))
    return trace


def extrema(trace):
    """Retain signed local extrema including plateaus; never bridge a gap."""
    i = 0
    while i < len(trace):
        value = trace[i][2]
        j = i
        if value is not None:
            while j+1 < len(trace) and trace[j+1][2] == value:
                j += 1
            if i > 0 and j+1 < len(trace):
                left, right = trace[i-1][2], trace[j+1][2]
                if left is not None and right is not None:
                    if value > 0 and value > max(left,right):
                        yield i,j,"rise"
                    elif value < 0 and value < min(left,right):
                        yield i,j,"fall"
        i = j+1


def catalogue(trace, branches):
    """Discover extrema before model annotation. Baseline is descriptive only."""
    # Entire ten-minute support must lie within Jan 14.
    base = [v for t,_,v in trace if v is not None and utc_ns(START)+HALF*MINUTE <= t
            and t <= utc_ns(BASELINE_END)-HALF*MINUTE]
    center = median(base) if len(base) >= 60 else None
    mad = median(abs(x-center) for x in base) if center is not None else None
    scale = mad*Decimal("1.4826") if mad else None
    candidates = []
    for i,j,kind in extrema(trace):
        t,_,v = trace[i]
        end = trace[j][0]
        # Model never determines candidate membership or score.
        tags = [b["branch"] for b in branches if t <= b["hi_ns"] and end >= b["lo_ns"]]
        z = (v-center)/scale if scale else None
        residuals = {b["branch"]: [(t-b["prediction_ns"])/NS, (end-b["prediction_ns"])/NS]
                     for b in branches}
        support = sorted({ch for _,s,_ in trace[i:j+1] for ch in s})
        candidates.append({"start_utc": format_utc(t), "end_utc": format_utc(end), "kind": kind,
                           "contrast_hpa": float(v), "baseline_robust_z": float(z) if z is not None else None,
                           "elevated": abs(z) >= 4 if z is not None else None,
                           "support_channels_union": support, "model_band_overlap": tags,
                           "seconds_from_fixed_predictions": residuals})
    first = branches[0]
    selected = next((c for c in candidates if c["kind"] == "rise" and c["elevated"]
                     and c["baseline_robust_z"] >= 4
                     and first["lo_ns"] <= utc_ns(c["start_utc"]) <= utc_ns(c["end_utc"]) <= first["hi_ns"]), None)
    # Missing support before this proxy means no defensible first-rise timing.
    relevant = [v for t,_,v in trace if first["lo_ns"] <= t <= first["hi_ns"]]
    complete = len(relevant) == (first["hi_ns"]-first["lo_ns"])//MINUTE+1 and all(v is not None for v in relevant)
    return {"baseline": {"support_labels": len(base), "center_hpa": float(center) if center is not None else None,
                         "mad_hpa": float(mad) if mad is not None else None, "qualified_null": False},
            "first_pass": {"complete_score_coverage": complete,
                           "earliest_elevated_positive_extremum": selected,
                           "status": ("unscoreable_baseline" if not scale else "incomplete_band" if not complete
                                      else "no_elevated_rise" if selected is None else "selected_proxy")},
            "candidates": candidates,
            "trace": [{"utc_label": format_utc(t), "slot_contrast_hpa": {ch: float(s) for ch,s in scores.items()},
                       "site_contrast_hpa": float(v) if v is not None else None} for t,scores,v in trace]}


def branches(distance, model):
    circumference = 2*pi*model["radius_m"]
    return [{"branch": name, "lo_ns": lo, "hi_ns": hi,
             "prediction_ns": utc_ns(ORIGIN)+round(d/SPEED*NS)}
            for name,d in zip(("minor_1","major_1","minor_2","major_2"),
                              (distance,circumference-distance,circumference+distance,2*circumference-distance))
            for lo,hi in [band(d,model)]]


def replay(manifest, directory, *, fetch=False):
    model = manifest["context_model"]
    result = {}
    for station in DEVELOPMENT + HOLDOUT + ("Neumayer",):
        polar = station == "Neumayer"
        entry = manifest["neumayer"] if polar else manifest["stations"][station]
        path = directory / entry["filename"]
        if fetch and not path.exists():
            download(entry["url"], path)
        checked_artifact(path, entry)
        if polar:
            headers, records = neumayer.read_neumayer(path, month=entry["month"])
            window = neumayer.window_report(headers, records, START, STOP)
            coord = entry["lat_lon_deg"]
            channels = neumayer.CHANNELS
        else:
            records = asos.read_page2(path, station=station, month=entry["month"],
                                      utc_offset_hours=entry["utc_offset_hours"])
            window = asos.window_report(records, START, STOP)
            coord = model["station_approx_lat_lon_deg"][station]
            channels = asos.CHANNELS
        d = distance_m(model["source_lat_lon_deg"], coord, model["radius_m"])
        paths = branches(d, model)
        scan = catalogue(contrasts(window, channels, source="neumayer" if polar else "asos"), paths)
        result[station] = {"role": "waveform_holdout" if polar else "revealed_diagnostic",
                           "source": {k: entry[k] for k in ("url","bytes","sha256")},
                           "site_dependency": station, "channels": list(channels),
                           "distance_m": d, "paths": [{"branch": b["branch"], "bounds_utc_inclusive":
                               [format_utc(b["lo_ns"]),format_utc(b["hi_ns"])],
                               "fixed_prediction_utc": format_utc(b["prediction_ns"])} for b in paths],
                           "window": window, "scan": scan}
    return {"status": "retrospective candidate catalog; no fitted arrival or calibrated significance",
            "global_p": None, "reference": {"origin_utc": ORIGIN,"speed_m_s": SPEED,
                "doi": "10.1038/s41586-022-05012-5"}, "stations": result}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest",type=Path)
    parser.add_argument("raw_directory",type=Path)
    parser.add_argument("--fetch",action="store_true")
    args=parser.parse_args()
    print(json.dumps(replay(json.loads(args.manifest.read_text()),args.raw_directory,fetch=args.fetch),
                     separators=(",",":"),allow_nan=False))


if __name__ == "__main__":
    main()
