"""Full-month, fixed-source pressure coincidence search; descriptive ranks only."""
import argparse
from decimal import Decimal
import json
from pathlib import Path
from statistics import median

import numpy as np

from grid import asos, neumayer
from grid.ingestion import download
from grid.replay import checked_artifact, format_utc, utc_ns
from grid.tonga_catalog import contrasts, MINUTE
from grid.tonga_phase import DEVELOPMENT, HOLDOUT, HALF, distance_m

START = "2022-01-01T00:00:00Z"
STOP = "2022-02-01T00:00:00Z"
TRAIN_STOP = "2022-01-08T00:00:00Z"
SITES = DEVELOPMENT + HOLDOUT + ("Neumayer",)
SPEEDS = tuple(range(295,336))
PER_DAY = 1440
Z_THRESHOLD = 4
# Seven sites; use a single bit per location, never a bit per sensor slot.
BITS = np.array([i.bit_count() for i in range(256)], dtype=np.uint8)


def standardize(trace, start, stop):
    """Fit one fixed pre-event robust baseline, retain every input label."""
    a,b = map(utc_ns,(start,stop))
    base = [v for t,_,v in trace if v is not None and a+HALF*MINUTE <= t <= b-HALF*MINUTE]
    center = median(base) if len(base) >= 60 else None
    mad = median(abs(x-center) for x in base) if center is not None else None
    scale = mad*Decimal("1.4826") if mad else None
    z=np.array([float((v-center)/scale) if scale and v is not None else np.nan for _,_,v in trace])
    return z, {"training_labels":len(base),"median_hpa":float(center) if center is not None else None,
               "mad_hpa":float(mad) if mad is not None else None,
               "robust_scale_hpa":float(scale) if scale is not None else None}


def offsets(distances, speeds):
    """Nearest archived label, with half-up rounding, no interpolation."""
    d=np.asarray(distances,dtype=float)
    v=np.asarray(speeds,dtype=float)
    if d.ndim!=1 or v.ndim!=1 or not np.all(np.isfinite(d)) or not np.all(np.isfinite(v)) or np.any(d<0) or np.any(v<=0):
        raise ValueError("Invalid distances or speeds")
    return np.floor(d[None,:]/v[:,None]/60+0.5).astype(int)


def scan(z, shifts):
    """Return [speed, origin-minute] support and signed elevated site masks."""
    z=np.asarray(z,dtype=float)
    shifts=np.asarray(shifts)
    if z.ndim!=2 or not 1<=z.shape[0]<=8 or shifts.ndim!=2 or shifts.shape[1]!=z.shape[0] or shifts.dtype.kind not in "iu" or np.any(shifts<0):
        raise ValueError("Incompatible site scores and delays")
    n=z.shape[1]
    shape=(len(shifts),n)
    valid=np.zeros(shape,dtype=np.uint8)
    positive=np.zeros_like(valid)
    negative=np.zeros_like(valid)
    for i,ds in enumerate(shifts):
        for j,d in enumerate(ds):
            if d>=n:
                continue
            values=z[j,d:]
            m=np.isfinite(values)
            bit=np.uint8(1<<j)
            valid[i,:n-d] |= np.where(m,bit,0).astype(np.uint8)
            positive[i,:n-d] |= np.where(m & (values>=Z_THRESHOLD),bit,0).astype(np.uint8)
            negative[i,:n-d] |= np.where(m & (values<=-Z_THRESHOLD),bit,0).astype(np.uint8)
    return valid,positive,negative


def summarize_block(valid,positive,negative):
    """Count *all* trials, including duplicated shift templates and gaps."""
    if valid.shape!=positive.shape or valid.shape!=negative.shape or valid.ndim!=2:
        raise ValueError("Incompatible trial arrays")
    if np.any((positive|negative)&~valid) or np.any(positive&negative):
        raise ValueError("Elevated flags require valid disjoint support")
    # count largest same-sign concurrence, not a Gaussian score.
    counts=np.maximum(BITS[positive],BITS[negative])
    summary={}
    for mask in np.unique(valid):
        inside=valid==mask
        n=int(inside.sum())
        if mask==0:
            summary[str(int(mask))]={"trials":n,"maximum":None,"ties":None}
            continue
        peak=int(counts[inside].max())
        # all ties remain in complete trial arrays; no arbitrary chosen peak.
        summary[str(int(mask))]={"trials":n,"maximum":peak,"ties":int(np.sum(inside & (counts==peak)))}
    nonzero=valid!=0
    peak=int(counts[nonzero].max()) if np.any(nonzero) else None
    return {"trials":int(valid.size),"scoreable":int(nonzero.sum()),"maximum":peak,
            "ties":int(np.sum(nonzero & (counts==peak))) if peak is not None else None,
            "by_exact_site_mask":summary}


def replay(manifest,directory,*,fetch=False):
    model=manifest["context_model"]
    traces={}
    distances=[]
    zrows=[]
    source_labels=[]
    for station in SITES:
        polar=station=="Neumayer"
        entry=manifest["neumayer"] if polar else manifest["stations"][station]
        path=directory/entry["filename"]
        if fetch and not path.exists():
            download(entry["url"],path)
        checked_artifact(path,entry)
        if polar:
            headers,records=neumayer.read_neumayer(path,month=entry["month"])
            w=neumayer.window_report(headers,records,START,STOP)
            coords=entry["lat_lon_deg"]
            channels=neumayer.CHANNELS
        else:
            records=asos.read_page2(path,station=station,month=entry["month"],utc_offset_hours=entry["utc_offset_hours"])
            w=asos.window_report(records,START,STOP)
            coords=model["station_approx_lat_lon_deg"][station]
            channels=asos.CHANNELS
        trace=contrasts(w,channels,source="neumayer" if polar else "asos")
        z,baseline=standardize(trace,START,TRAIN_STOP)
        zrows.append(z)
        distances.append(distance_m(model["source_lat_lon_deg"],coords,model["radius_m"]))
        # Original bytes remain immutable in the pinned cache; every minute is
        # addressable via physical source lines, including duplicated rows.
        traces[station]={"source":{k:entry[k] for k in ("url","bytes","sha256")},
                         "baseline":baseline,"present_labels":w["present_labels"],
                         "numeric_labels":w["numeric_labels"],
                         "source_line_ids":[[r["line"] for r in m["source_rows"]] for m in w["minutes"]],
                         "native_slots":[m["slots"] for m in w["minutes"]],
                         "slot_contrasts_hpa":[{c:float(v) for c,v in s.items()} for _,s,_ in trace],
                         "site_contrast_hpa":[float(v) if v is not None else None for _,_,v in trace],
                         "z":[float(v) if np.isfinite(v) else None for v in z]}
        source_labels.append([t for t,_,_ in trace])
    if any(labels!=source_labels[0] for labels in source_labels[1:]):
        raise ValueError("Station label mismatch")
    shifts=offsets(distances,SPEEDS)
    valid,pos,neg=scan(zrows,shifts)
    days=[]
    for i in range(0,valid.shape[1],PER_DAY):
        sl=slice(i,i+PER_DAY)
        days.append({"day":format_utc(utc_ns(START)+i*MINUTE)[:10],
                     "training_overlap":i<7*PER_DAY,
                     # Origins in last day can require unavailable Feb samples.
                     "archive_end_truncation":i+PER_DAY+int(shifts.max())>valid.shape[1],
                     **summarize_block(valid[:,sl],pos[:,sl],neg[:,sl])})
    return {"status":"descriptive fixed-source full-time scan, no exchangeable null certified",
            "global_p":None,"model":{"source_lat_lon_deg":model["source_lat_lon_deg"],
                 "radius_m":model["radius_m"],"scan_start_utc":START,"scan_stop_utc":STOP,
                 "training_stop_utc":TRAIN_STOP,"z_threshold":Z_THRESHOLD,"site_order":list(SITES),
                 "speed_m_s":list(SPEEDS),"shift_minutes":shifts.tolist()},
            "sites":traces,"daily":days,
            "trials":{"shape":list(valid.shape),"available_mask":valid.tolist(),
                      "positive_mask":pos.tolist(),"negative_mask":neg.tolist()}}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("manifest",type=Path);p.add_argument("raw_directory",type=Path)
    p.add_argument("--fetch",action="store_true")
    args=p.parse_args()
    print(json.dumps(replay(json.loads(args.manifest.read_text()),args.raw_directory,fetch=args.fetch),
                     separators=(",",":"),allow_nan=False))


if __name__=="__main__":
    main()
