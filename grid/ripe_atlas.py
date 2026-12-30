"""Sparse RIPE Atlas archive replay; infrastructure context, not wave evidence."""
import argparse
from collections import Counter
import json
import math
from pathlib import Path
from statistics import median

from grid.ingestion import download
from grid.replay import checked_artifact

KINDS = {7000: "connection", 1001: "ping", 5001: "traceroute"}
NOMINAL_S = {1001: 240, 5001: 1800}
TRAINING = "ping_jan08"


def integer(value):
    if type(value) is not int or value < 0:
        raise ValueError("Expected nonnegative integer")
    return value


def packet(p):
    # This pinned adapter only supports explicit RTT and timeout results.
    # Unknown/error variants must not silently become packet loss.
    if not isinstance(p, dict) or ("rtt" in p) == ("x" in p):
        raise ValueError("Unknown or ambiguous packet outcome")
    if "x" in p:
        if p["x"] != "*":
            raise ValueError("Unknown timeout token")
        return {"status": "timeout", "rtt_ms": None}
    v = p["rtt"]
    if type(v) not in (int, float) or not math.isfinite(v) or v < 0:
        raise ValueError("Invalid RTT")
    return {"status": "reply", "rtt_ms": v}


def group_id(groups, key):
    """Report equality groups rather than addresses or address hashes."""
    if key not in groups:
        groups[key] = len(groups) + 1
    return groups[key]


def parse(payload, entry, probe_id, targets, paths):
    """Keep source record/packet ordering; sort records only by measured time."""
    mid = entry["measurement_id"]
    kind = KINDS[mid]
    lo, hi = map(integer, (entry["query_start_s"], entry["query_stop_s"]))
    if lo >= hi or not isinstance(payload, list):
        raise ValueError("Expected bounded array response")
    rows = []
    for i, obj in enumerate(payload):
        if (not isinstance(obj, dict) or obj.get("msm_id") != mid
                or obj.get("prb_id") != probe_id or obj.get("type") != kind):
            raise ValueError("Unexpected measurement/probe identity")
        t, stored = map(integer, (obj["timestamp"], obj["stored_timestamp"]))
        if not lo <= t < hi or stored < t:
            raise ValueError("Unexpected timestamp or storage order")
        r = {"source_index": i, "measurement_s": t, "stored_s": stored,
             "storage_lag_s": stored-t, "kind": kind}
        if kind == "connection":
            if obj["event"] not in ("connect", "disconnect"):
                raise ValueError("Unknown controller event")
            r["event"] = obj["event"]
        else:
            expected_proto = "ICMP" if kind == "ping" else "UDP"
            if (obj["af"] != 4 or obj["proto"] != expected_proto
                    or not isinstance(obj["dst_addr"], str) or not obj["dst_addr"]):
                raise ValueError("Unexpected target protocol")
            r["target_group"] = group_id(targets, obj["dst_addr"])
            r["protocol"] = expected_proto
            if kind == "ping":
                sent, received = map(integer, (obj["sent"], obj["rcvd"]))
                packets = [packet(p) for p in obj["result"]]
                replies = [p["rtt_ms"] for p in packets if p["status"] == "reply"]
                if (integer(obj["step"]) != NOMINAL_S[mid] or obj["dup"] != 0
                        or sent != len(packets) or received != len(replies)):
                    raise ValueError("Inconsistent ping packet accounting")
                r.update(sent=sent, received=received, packets=packets,
                         median_rtt_ms=median(replies) if replies else None)
            else:
                end = integer(obj["endtime"])
                if end < t:
                    raise ValueError("Traceroute end precedes start")
                hops, signature = [], []
                for h in obj["result"]:
                    label = integer(h["hop"])
                    if not label or (hops and label <= hops[-1]["hop"]):
                        raise ValueError("Unordered hop labels")
                    packets, responders = [], set()
                    for p in h["result"]:
                        out = packet(p)
                        address = p.get("from")
                        if out["status"] == "reply":
                            if not isinstance(address, str) or not address:
                                raise ValueError("Missing hop responder")
                            responders.add(address)
                            out["reported_target"] = address == obj["dst_addr"]
                        else:
                            out["reported_target"] = None
                        packets.append(out)
                    hops.append({"hop": label, "packets": packets})
                    signature.append((label, tuple(sorted(responders))))
                r.update(end_s=end, hops=hops, reported_hop_group=group_id(paths, tuple(signature)))
        rows.append(r)
    return sorted(rows, key=lambda r: (r["measurement_s"], r["source_index"]))


def coverage(rows, entry):
    """Intervals describe returned labels, never an estimate of lost packets."""
    times = sorted({r["measurement_s"] for r in rows})
    lo, hi = entry["query_start_s"], entry["query_stop_s"]
    return {"returned_records": len(rows), "distinct_labels": len(times),
            "repeated_records": len(rows)-len(times),
            "nominal_measurement_spacing_s": NOMINAL_S.get(entry["measurement_id"]),
            "first_s": times[0] if times else None, "last_s": times[-1] if times else None,
            "unobserved_boundary_s": [times[0]-lo, hi-times[-1]] if times else None,
            "no_returned_records": not times,
            "inter_label_spacing_s": dict(sorted(Counter(b-a for a, b in zip(times, times[1:])).items()))}


def fit_reference(rows):
    values = [r["median_rtt_ms"] for r in rows if r["median_rtt_ms"] is not None]
    center = median(values) if values else None
    scale = 1.4826 * median(abs(v-center) for v in values) if values else None
    groups = sorted({r["target_group"] for r in rows})
    return {"n": len(values), "median_ms": center, "scale_ms": scale,
            "target_groups": groups,
            "usable": len(values) >= 30 and len(groups) == 1 and scale > 0}


def replay(manifest, directory, *, fetch=False):
    targets, paths, products = {}, {}, []
    names = set()
    for e in manifest["products"]:
        if e["name"] in names:
            raise ValueError("Duplicate product name")
        names.add(e["name"])
        path = directory / e["filename"]
        if fetch and not path.exists():
            download(e["url"], path)
        rows = parse(json.loads(checked_artifact(path, e).read_text()), e,
                     manifest["probe_id"], targets, paths)
        products.append({"source": e, "coverage": coverage(rows, e),
                         "training_overlap": e["name"] == TRAINING, "rows": rows})
    ref = [p for p in products if p["training_overlap"]]
    if len(ref) != 1 or ref[0]["source"]["measurement_id"] != 1001:
        raise ValueError("Expected fixed ping reference")
    model = fit_reference(ref[0]["rows"])
    for p in products:
        if p["source"]["measurement_id"] == 1001:
            for r in p["rows"]:
                v = r["median_rtt_ms"]
                eligible = model["usable"] and r["target_group"] in model["target_groups"]
                r["rtt_descriptive_z"] = (v-model["median_ms"])/model["scale_ms"] if v is not None and eligible else None
                r["score_status"] = ("no_reply" if v is None else
                    "reference_not_applicable" if not eligible else "uncalibrated")
    return {"status": "infrastructure context only; no physical detection",
            "global_p": None, "probe_id": manifest["probe_id"],
            "training": TRAINING, "background": model, "products": products}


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
