"""Fixed geographically separated Antarctic storm replay, no calibrated detection."""
import argparse
import json
from pathlib import Path

import numpy as np

from grid.ingestion import download
from grid.replay import checked_artifact, utc_ns
from grid.qspa_replay import (
    BAND, CLOCK_TOL_NS, MARGIN, NPTS, NS, conditioned, inverse_band,
    records, response_for, pinned_channel,
)
from grid.qspa_comparison import BODY_BAND, BODY_BLOCK, SC, EXPECTED

SBA = tuple(f"IU.SBA.{loc}.{ch}" for loc,ch in (
    ("00","LHZ"), ("10","LHZ"), ("40","LF1"), ("40","LF2"), ("40","LFZ"),
    ("30","LDO"), ("31","LDO")))
# Axis labels are station-local geographic coordinates, not a common 3D frame.
# Instrument response contracts were established from exact pinned metadata.
CONTRACTS = {
    **{s: ("m/s", 4, "up", 0., -90.) for s in EXPECTED[:5]},
    EXPECTED[5]: ("T", 4, "north", 0., 0.),
    EXPECTED[6]: ("T", 4, "east", 90., 0.),
    EXPECTED[7]: ("T", 4, "up", 0., -90.),
    SBA[0]: ("m/s", 3, "up", 0., -90.),
    SBA[1]: ("m/s", 3, "up", 0., -90.),
    SBA[2]: ("nT", 2, "east", 90., 0.),
    SBA[3]: ("nT", 2, "north", 0., 0.),
    SBA[4]: ("nT", 2, "up", 0., -90.),
}


def to_si(y, units):
    if units == "nT":
        return y*1e-9, "T"
    if units in ("m/s", "T"):
        return y, units
    raise ValueError("Unexpected linear response units")


def pressure_context(counts, coefficients, bounds):
    """Polynomial maps output counts to input Pa; do not extrapolate."""
    lo, hi = bounds
    if not np.isfinite([lo, hi, *coefficients]).all() or len(coefficients) != 2:
        raise ValueError("Unsupported pressure polynomial")
    nominal = np.polynomial.polynomial.polyval(counts, coefficients)
    valid = (hi > lo) & np.isfinite(nominal) & (nominal >= lo) & (nominal <= hi)
    return {"units": "Pa", "declared_range_pa": [lo,hi],
            "calibrated_point_values": [float(v) if ok else None for v,ok in zip(nominal,valid)],
            "qualified_points": int(np.sum(valid)),
            "status": "point calibration only; no pressure-band or correlation score"}


def pressure_metadata(path, item, t, counts):
    channel, resp, digest = pinned_channel(path,item["response"],item["seed_id"],t)
    p = resp.instrument_polynomial
    if (p is None or resp.instrument_sensitivity is not None
            or resp.response_stages or channel.sample_rate != 1
            or p.input_units != "Pa" or p.output_units.lower() != "counts"
            or p.approximation_type.upper() != "MACLAURIN"
            or (p.frequency_lower_bound,p.frequency_upper_bound) != (0.,.5)):
        raise ValueError("Unexpected pressure response")
    coefficients = [float(c) for c in p.coefficients]
    bounds = [float(p.approximation_lower_bound),float(p.approximation_upper_bound)]
    known = ([0.,.1],[0.,0.]) if item["seed_id"] == SBA[5] else ([80000.,.007362],[80000.,110000.])
    if (coefficients,bounds) != known:
        raise ValueError("Pressure response differs from declared contract")
    return {"channel_sha256":digest,"coefficients":coefficients,
            "latitude_deg":float(channel.latitude),"longitude_deg":float(channel.longitude),
            **pressure_context(counts,coefficients,bounds)}


def pair_metrics(values, times, start, length):
    """Correlations only where that pair has matching native labels."""
    if values.shape != times.shape or not np.isfinite(values).all():
        raise ValueError("Invalid paired traces")
    x = values[:,start:start+length]
    t = times[:,start:start+length]
    z = x-x.mean(axis=1,keepdims=True)
    rms = np.sqrt(np.mean(z*z,axis=1))
    skew = np.max(np.abs(t[:,None,:]-t[None,:,:]),axis=2)
    corr = [[None if skew[j,k] > CLOCK_TOL_NS or rms[j] == 0 or rms[k] == 0
             else float(np.mean(z[j]*z[k])/(rms[j]*rms[k]))
             for k in range(len(x))] for j in range(len(x))]
    return {"rms_si":rms.tolist(),"pair_max_label_skew_ns":skew.tolist(),
            "zero_lag_correlation":corr}


def replay(qspa, sba, qspa_dir, sba_dir, *, fetch=False):
    window = ["2024-05-10T16:00:00Z","2024-05-10T19:00:00Z"]
    lo,hi = map(utc_ns,window)
    channels, times, storm, body, ids = [], [], [], [], []
    for manifest, directory, expected in ((qspa,qspa_dir,EXPECTED),(sba,sba_dir,SBA)):
        if manifest["window_utc"] != window or tuple(p["seed_id"] for p in manifest["products"]) != expected:
            raise ValueError("Unexpected window or channel identity")
        def locate(entry):
            path = directory/entry["filename"]
            if fetch and not path.exists():
                download(entry["url"],path)
            return path
        for item in manifest["products"]:
            seed = item["seed_id"]
            counts,t,recs = records(checked_artifact(locate(item["waveform"]),item["waveform"]),
                                     seed,lo,hi)
            path = locate(item["response"])
            record = {"source":item,"records":recs,"raw_counts":counts.tolist(),
                      "native_start_ns":int(t[0]),"native_last_ns":int(t[-1])}
            if seed in SBA[-2:]:
                record["pressure"] = pressure_metadata(path,item,t,counts)
            else:
                unit,stages,axis,az,dip = CONTRACTS[seed]
                h,meta = response_for(path,item["response"],seed,t,contract=(unit,stages))
                if (meta["azimuth_deg"],meta["dip_deg"]) != (az,dip):
                    raise ValueError("Unexpected instrument orientation")
                # Check the numerical unit scale at sensitivity frequency; never use
                # the scalar in place of the full response.
                channel,resp,_ = pinned_channel(path,item["response"],seed,t)
                sens=resp.instrument_sensitivity
                reference=abs(resp.get_evalresp_response_for_frequencies(
                    [sens.frequency],output="DEF")[0])
                if not np.isfinite(reference) or not .95 <= reference/sens.value <= 1.05:
                    raise ValueError("Response/sensitivity scale mismatch")
                a,ga = inverse_band(conditioned(counts),h,BAND)
                b,gb = inverse_band(conditioned(counts),h,BODY_BAND)
                a,si = to_si(a,unit)
                b,_ = to_si(b,unit)
                record.update({"response":meta,"stage_count":stages,"local_axis":axis,
                               "si_units":si,"latitude_deg":float(channel.latitude),
                               "longitude_deg":float(channel.longitude),
                               "evalresp_to_sensitivity_ratio":float(reference/sens.value),
                               "storm_gain_native":ga,"body_gain_native":gb,
                               "storm_trace_si":a.tolist(),"body_trace_si":b.tolist()})
                ids.append(seed);times.append(t);storm.append(a);body.append(b)
            channels.append(record)
    t = np.stack(times)
    def blocks(v,length):
        x=np.stack(v)
        return [{"sample_index_range":[i,i+length],
                 "nominal_window_ns":[lo+i*NS,lo+(i+length)*NS],
                 "published_SC":lo+i*NS <= utc_ns(SC) < lo+(i+length)*NS,
                 **pair_metrics(x,t,i,length)}
                for i in range(MARGIN,NPTS-MARGIN,length)]
    return {"status":"retrospective two-site comparison; not independent detection",
            "global_p":None,"window_utc":window,"storm_band_hz":BAND,
            "body_band_hz":BODY_BAND,"edge_support_samples":MARGIN,
            "scored_channel_order":ids,"channels":channels,
            "storm_blocks":blocks(storm,MARGIN),"body_blocks":blocks(body,BODY_BLOCK)}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("qspa_manifest",type=Path)
    p.add_argument("sba_manifest",type=Path)
    p.add_argument("qspa_directory",type=Path)
    p.add_argument("sba_directory",type=Path)
    p.add_argument("--fetch",action="store_true")
    a=p.parse_args()
    print(json.dumps(replay(json.loads(a.qspa_manifest.read_text()),
                            json.loads(a.sba_manifest.read_text()),
                            a.qspa_directory,a.sba_directory,fetch=a.fetch),allow_nan=False))


if __name__=="__main__":
    main()
