"""Pinned QSPA magnetic-storm response replay, not independent ground motion."""
import argparse
import hashlib
from io import BytesIO
import json
from pathlib import Path
import xml.etree.ElementTree as ET

import numpy as np

from grid.ingestion import download
from grid.replay import checked_artifact, utc_ns

NS = 10**9
BAND = (.001, .0015, .005, .006)
TAPER = 600
MARGIN = 1800
NPTS = 10800
CLOCK_TOL_NS = 10000


def band_weights(f, band=BAND):
    a, b, c, d = band
    if not 0 < a < b < c < d < .5:
        raise ValueError("Invalid band for 1 Hz samples")
    w = np.zeros_like(f)
    inside = (f >= b) & (f <= c)
    rise = (f > a) & (f < b)
    fall = (f > c) & (f < d)
    w[inside] = 1
    w[rise] = .5*(1-np.cos(np.pi*(f[rise]-a)/(b-a)))
    w[fall] = .5*(1+np.cos(np.pi*(f[fall]-c)/(d-c)))
    return w


def inverse_band(x, response, band=BAND):
    """Invert the complex native-unit response only in the declared band."""
    x = np.asarray(x, dtype=float)
    h = np.asarray(response, dtype=complex)
    f = np.fft.rfftfreq(len(x), 1.)
    if x.ndim != 1 or not np.isfinite(x).all() or h.shape != f.shape:
        raise ValueError("Invalid signal or response shape")
    w = band_weights(f, band)
    active = w > 0
    g = abs(h[active])
    if not len(g) or not np.isfinite(g).all() or min(g) <= 0 or max(g)/min(g) > 1e6:
        raise ValueError("Invalid or ill-conditioned in-band response")
    spectrum = np.zeros_like(h)
    spectrum[active] = np.fft.rfft(x)[active]*w[active]/h[active]
    y = np.fft.irfft(spectrum, n=len(x))
    if not np.isfinite(y).all():
        raise ValueError("Nonfinite inverse")
    return y, {"active_gain_min": float(min(g)), "active_gain_max": float(max(g))}


def conditioned(x):
    if len(x) != NPTS:
        raise ValueError("Expected fixed three-hour response segment")
    t = np.linspace(-1., 1., len(x))
    x = np.asarray(x, float)
    trend = np.mean(x) + t*(np.dot(t, x)/np.dot(t,t))
    w = np.ones(len(x))
    edge = .5*(1-np.cos(np.linspace(0, np.pi, TAPER)))
    w[:TAPER], w[-TAPER:] = edge, edge[::-1]
    return (x-trend)*w


def records(path, seed_id, lo, hi):
    """Decode every physical record; keep its own UTC phase and flags."""
    from obspy import read
    from obspy.io.mseed.util import get_record_information

    raw = path.read_bytes()
    if len(raw) % 512:
        raise ValueError("Unexpected record length")
    counts, times, metadata = [], [], []
    n = 0
    for offset in range(0, len(raw), 512):
        chunk = raw[offset:offset+512]
        info = get_record_information(BytesIO(chunk))
        stream = read(BytesIO(chunk), format="MSEED")
        if len(stream) != 1:
            raise ValueError("Unexpected record trace count")
        tr = stream[0]
        if (tr.id != seed_id or tr.stats.delta != 1 or tr.data.dtype.kind != "i"
                or tr.data.dtype.itemsize != 4 or np.ma.isMaskedArray(tr.data)
                or info["encoding"] != 11 or info["record_length"] != 512
                or info["npts"] != len(tr.data) or tr.stats.mseed.dataquality != "M"):
            raise ValueError("Unexpected native record format")
        start = tr.stats.starttime.ns
        if info["starttime"].ns != start or not len(tr.data):
            raise ValueError("Record start or count mismatch")
        if not times:
            origin = start
        residual = start - (origin + n*NS)
        if abs(residual) > CLOCK_TOL_NS:
            raise ValueError("Record discontinuity; do not filter across gaps")
        flags = {k: int(info[k]) for k in ("activity_flags", "io_and_clock_flags",
                    "data_quality_flags", "timing_quality", "time_correction")}
        if flags != {"activity_flags": 0, "io_and_clock_flags": 32,
                    "data_quality_flags": 0, "timing_quality": 100, "time_correction": 0}:
            raise ValueError("Unqualified record QC; original bytes retained")
        metadata.append({"byte_offset": offset, "first_sample_index": n, "npts": len(tr.data),
                         "start_ns": start, "nominal_phase_residual_ns": residual,
                         "data_quality": "M", **flags})
        counts.append(tr.data)
        times.append(start + np.arange(len(tr.data), dtype=np.int64)*NS)
        n += len(tr.data)
    t = np.concatenate(times)
    if n != NPTS or t[0] < lo or t[-1] >= hi or t[0] >= lo+NS or t[-1] < hi-NS:
        raise ValueError("Unexpected complete native coverage")
    return np.concatenate(counts), t, metadata


def pinned_channel(path, entry, seed_id, time_ns):
    from obspy import read_inventory, UTCDateTime

    root = ET.parse(path).getroot()
    net, sta, loc, ch = seed_id.split(".")
    nodes = root.findall(f"{{*}}Network[@code='{net}']/{{*}}Station[@code='{sta}']/"
                         f"{{*}}Channel[@code='{ch}'][@locationCode='{loc}']")
    if len(nodes) != 1:
        raise ValueError("Expected exact response channel")
    node = nodes[0]
    digest = hashlib.sha256(ET.canonicalize(ET.tostring(node, encoding="unicode"),
                                           strip_text=True).encode()).hexdigest()
    if digest != entry["channel_sha256"]:
        raise ValueError("Response channel checksum changed")
    inv = read_inventory(str(path))
    channel = inv[0][0][0]
    lo, hi = UTCDateTime(ns=int(time_ns[0])), UTCDateTime(ns=int(time_ns[-1]))
    if channel.start_date > lo or (channel.end_date is not None and channel.end_date <= hi):
        raise ValueError("Response epoch does not cover trace")
    return channel, inv.get_response(seed_id, lo), digest


def response_for(path, entry, seed_id, time_ns, *, contract=None):
    channel, resp, digest = pinned_channel(path, entry, seed_id, time_ns)
    expected, stages = contract if contract is not None else (
        "m/s" if seed_id.endswith(".LHZ") else "T", 4)
    sens = resp.instrument_sensitivity
    if (sens is None or sens.input_units != expected or sens.output_units.lower() != "counts"
            or channel.sample_rate != 1 or len(resp.response_stages) != stages):
        raise ValueError("Unexpected response units/rate/stages")
    h, f = resp.get_evalresp_response(t_samp=1., nfft=NPTS, output="DEF")
    if not np.array_equal(f, np.fft.rfftfreq(NPTS, 1.)):
        raise ValueError("Unexpected response frequency grid")
    return h, {"channel_sha256": digest, "units": expected, "depth_m": channel.depth,
               "azimuth_deg": channel.azimuth, "dip_deg": channel.dip,
               "sensitivity": sens.value, "sensitivity_frequency_hz": sens.frequency}


def replay(manifest, directory, *, fetch=False):
    lo, hi = map(utc_ns, manifest["window_utc"])
    if hi-lo != NPTS*NS:
        raise ValueError("Unexpected replay duration")
    def locate(entry):
        path = directory/entry["filename"]
        if fetch and not path.exists():
            download(entry["url"], path)
        return path

    outputs, times, values = [], [], []
    for item in manifest["products"]:
        seed = item["seed_id"]
        x, t, recs = records(checked_artifact(locate(item["waveform"]), item["waveform"]),
                             seed, lo, hi)
        h, response = response_for(locate(item["response"]), item["response"], seed, t)
        y, stability = inverse_band(conditioned(x), h)
        outputs.append({"source": item, "response": response, "stability": stability,
                        "records": recs, "native_start_ns": int(t[0]), "native_last_ns": int(t[-1]),
                        "raw_counts": x.tolist(), "band_corrected_native_units": y.tolist()})
        times.append(t)
        values.append(y)
    if len({o["source"]["seed_id"] for o in outputs}) != len(outputs):
        raise ValueError("Duplicate channel identity")
    time_matrix = np.stack(times)
    skew = int(np.max(np.ptp(time_matrix, axis=0)))
    aligned = skew <= CLOCK_TOL_NS
    x = np.stack(values)
    blocks = []
    for i in range(MARGIN, NPTS-MARGIN, MARGIN):
        a = x[:,i:i+MARGIN]
        rms = np.sqrt(np.mean((a-a.mean(axis=1,keepdims=True))**2,axis=1))
        corr = [[None if not aligned or rms[j] == 0 or rms[k] == 0
                 else float(np.mean((a[j]-a[j].mean())*(a[k]-a[k].mean()))/(rms[j]*rms[k]))
                 for k in range(len(outputs))] for j in range(len(outputs))]
        blocks.append({"sample_index_range": [i,i+MARGIN],
                       "utc_nominal_window_ns": [lo+i*NS,lo+(i+MARGIN)*NS],
                       "demeaned_rms_native_units": rms.tolist(), "zero_lag_correlation": corr})
    return {"status": "uncalibrated same-site attribution replay; apparent velocity, not ground motion",
            "global_p": None, "band_hz": BAND, "taper_samples_each_edge": TAPER,
            "excluded_edge_samples_each_side": MARGIN, "max_corresponding_native_label_skew_ns": skew,
            "relative_label_match": aligned, "channels": outputs, "blocks": blocks}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("manifest", type=Path)
    p.add_argument("raw_directory", type=Path)
    p.add_argument("--fetch", action="store_true")
    args = p.parse_args()
    print(json.dumps(replay(json.loads(args.manifest.read_text()), args.raw_directory,
                            fetch=args.fetch), allow_nan=False))


if __name__ == "__main__":
    main()
