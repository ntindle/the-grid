"""Fixed-source first-pass pressure-front proxy, not a detection statistic."""
import argparse
import json
from math import asin, ceil, cos, floor, radians, sin, sqrt
from pathlib import Path
from statistics import mean, median

from grid.asos import CHANNELS, MINUTE_NS, read_page2, window_report
from grid.ingestion import download
from grid.replay import NS, checked_artifact, format_utc, utc_ns

DEVELOPMENT = ("PGUM", "PHNL", "KSFO")
HOLDOUT = ("KDTO", "KEWR", "KJFK")
HALF = 5
# Outside the arrival band, keep scanning another hour on each side.
CONTEXT = 60


def distance_m(a, b, radius):
    phi1, lon1 = map(radians, a)
    phi2, lon2 = map(radians, b)
    h = sin((phi1-phi2)/2)**2 + cos(phi1)*cos(phi2)*sin((lon1-lon2)/2)**2
    return 2*radius*asin(sqrt(min(1, max(0, h))))


def band(distance, model):
    """Outward-rounded, inclusive minute labels; not a confidence interval."""
    lo, hi = map(utc_ns, model["onset_bounds_utc"])
    slow, fast = model["speed_bounds_m_s"]
    return ((lo + floor(distance/fast*NS)) // MINUTE_NS * MINUTE_NS,
            (hi + ceil(distance/slow*NS) + MINUTE_NS-1) // MINUTE_NS * MINUTE_NS)


def scan(window, lo, hi):
    """Contrast of adjacent native minute means per slot, no gap crossing."""
    rows = window["minutes"]
    times = [utc_ns(m["utc_label"]) for m in rows]
    if any(b-a != MINUTE_NS for a, b in zip(times, times[1:])):
        raise ValueError("Expected consecutive explicit minute labels")
    trace = []
    for i, t in enumerate(times):
        contrasts = {}
        for ch in CHANNELS:
            support = rows[max(0, i-HALF):i+HALF]
            values = [m["slots"][ch] for m in support]
            if i >= HALF and len(values) == 2*HALF and all(v["status"] == "numeric" for v in values):
                # Sum first, avoiding floating point tie artifacts.
                x = [v["milli_inhg"] for v in values]
                contrasts[ch] = sum(x[HALF:])-sum(x[:HALF])
        score = median(contrasts.values()) if contrasts else None
        trace.append({"utc_label": format_utc(t), "in_first_pass_band": lo <= t <= hi,
                      "slot_contrast_milli_inhg": {ch: contrasts.get(ch)/HALF if ch in contrasts else None for ch in CHANNELS},
                      "site_contrast_milli_inhg": score/HALF if score is not None else None})
    candidates = [r for r in trace if r["in_first_pass_band"] and r["site_contrast_milli_inhg"] is not None]
    result = {"status": "unscoreable", "phase_utc": None, "peak_labels": [],
              "competing_labels": [], "scored_band_labels": len(candidates),
              "expected_band_labels": (hi-lo)//MINUTE_NS+1}
    if not candidates:
        return {"selection": result, "trace": trace}
    peak = max(r["site_contrast_milli_inhg"] for r in candidates)
    peaks = [r["utc_label"] for r in candidates if r["site_contrast_milli_inhg"] == peak]
    result.update(peak_labels=peaks, peak_contrast_milli_inhg=peak)
    if peak > 0:
        result["competing_labels"] = [r["utc_label"] for r in candidates
                                       if r["site_contrast_milli_inhg"] >= 0.9*peak
                                       and all(abs(utc_ns(r["utc_label"])-utc_ns(p)) >= 2*HALF*MINUTE_NS for p in peaks)]
    if len(candidates) != result["expected_band_labels"]:
        result["status"] = "incomplete_band"
    elif peak <= 0:
        result["status"] = "no_positive_front"
    else:
        if len(peaks) != 1 or result["competing_labels"]:
            result["status"] = "ambiguous"
        elif utc_ns(peaks[0]) in (lo, hi):
            result["status"] = "boundary_peak"
        else:
            result.update(status="selected_proxy", phase_utc=peaks[0])
    return {"selection": result, "trace": trace}


def fit(stations, model):
    """Fit only the development phases with the source position fixed."""
    if any(stations[s]["scan"]["selection"]["phase_utc"] is None for s in DEVELOPMENT):
        return None
    base, upper = map(utc_ns, model["onset_bounds_utc"])
    slow, fast = model["speed_bounds_m_s"]
    times = [(utc_ns(stations[s]["scan"]["selection"]["phase_utc"])-base)/NS for s in DEVELOPMENT]
    distances = [stations[s]["distance_m"] for s in DEVELOPMENT]
    options = []
    for speed in range(slow, fast+1):
        origin = min((upper-base)/NS, max(0., mean(t-d/speed for t, d in zip(times, distances))))
        residuals = [t-origin-d/speed for t, d in zip(times, distances)]
        options.append((sum(r*r for r in residuals), speed, origin))
    loss, speed, origin = min(options)
    return {"origin_utc": format_utc(base+round(origin*NS)), "speed_m_s": speed,
            "rms_residual_s": sqrt(loss/len(DEVELOPMENT)), "source_fixed": True,
            "boundary_fit": speed in (slow, fast) or origin in (0, (upper-base)/NS)}


def replay(manifest, directory, *, fetch=False):
    model = manifest["context_model"]
    stations = {}
    coordinates = model["station_approx_lat_lon_deg"]
    for station in DEVELOPMENT + HOLDOUT:
        entry = manifest["stations"][station]
        path = directory / entry["filename"]
        if fetch and not path.exists():
            download(entry["url"], path)
        records = read_page2(checked_artifact(path, entry), station=station,
                             month=entry["month"], utc_offset_hours=entry["utc_offset_hours"])
        coord = coordinates[station]
        distance = distance_m(model["source_lat_lon_deg"], coord, model["radius_m"])
        lo, hi = band(distance, model)
        window = window_report(records, format_utc(lo-(CONTEXT+HALF)*MINUTE_NS),
                               format_utc(hi+(CONTEXT+HALF+1)*MINUTE_NS))
        stations[station] = {
            "role": "development" if station in DEVELOPMENT else "held_out",
            "source": {k: entry[k] for k in ("url", "bytes", "sha256")},
            "distance_m": distance, "band_utc_inclusive": [format_utc(lo), format_utc(hi)],
            "window": window, "scan": scan(window, lo, hi),
        }
    fitted = fit(stations, model)
    if fitted:
        origin = utc_ns(fitted["origin_utc"])
        for site in stations.values():
            prediction = origin + round(site["distance_m"]/fitted["speed_m_s"]*NS)
            phase = site["scan"]["selection"]["phase_utc"]
            site["prediction_utc"] = format_utc(prediction)
            site["phase_minus_prediction_s"] = (utc_ns(phase)-prediction)/NS if phase else None
    return {"status": "retrospective fixed-source phase proxy; not blind localization",
            "global_p": None, "model": model, "fit": fitted, "stations": stations}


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
