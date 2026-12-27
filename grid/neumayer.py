"""Read the pinned AWI Neumayer PANGAEA station-pressure minute averages."""
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
import re

from grid.asos import MINUTE_NS
from grid.replay import format_utc, utc_ns

CHANNELS = ("Digiquartz_107123", "PTB330_S4540354")
HEADER = "PoPoPoPo [hPa] (1-min average, redundant meas...)"
IDENTITIES = ("Digiquartz 6000-16B, SN 107123", "PTB330, SN S4540354")


@dataclass(frozen=True)
class Record:
    line: int
    time_ns: int
    fields: tuple[str, ...]


def read_neumayer(path, *, month):
    """Validate the repeated pressure headers against the ordered metadata."""
    metadata = []
    records = []
    with open(path, encoding="utf-8", newline="") as stream:
        iterator = enumerate(stream, 1)
        for line, raw in iterator:
            if raw.strip() == "*/":
                break
            if raw.lstrip().startswith("Station pressure [hPa] (PoPoPoPo)"):
                metadata.append(raw)
        else:
            raise ValueError("Missing PANGAEA metadata terminator")
        if len(metadata) != 2 or any(identity not in m for identity, m in zip(IDENTITIES, metadata)):
            raise ValueError("Unexpected pressure sensor identity/order")
        _, raw = next(iterator)
        headers = raw.rstrip("\r\n").split("\t")
        if len(headers) != 18 or headers[0] != "Date/Time" or headers[12:14] != [HEADER, HEADER]:
            raise ValueError("Unexpected Neumayer column identity/order")
        for line, raw in iterator:
            fields = tuple(raw.rstrip("\r\n").split("\t"))
            if len(fields) != len(headers) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}(?::00)?", fields[0]):
                raise ValueError(f"Unexpected Neumayer row at line {line}")
            if fields[0][:7] != month:
                raise ValueError(f"Unexpected source month at line {line}")
            # PANGAEA time labels are UTC; average support phase is not known.
            time = utc_ns(fields[0] + "Z")
            if time % MINUTE_NS or (records and time <= records[-1].time_ns):
                raise ValueError(f"Duplicate or unordered label at line {line}")
            records.append(Record(line, time, fields))
    if not records:
        raise ValueError("Empty Neumayer data")
    return headers, records


def field(raw):
    if not raw.strip():
        return {"raw": raw, "status": "missing", "hpa": None}
    try:
        value = Decimal(raw)
    except InvalidOperation:
        return {"raw": raw, "status": "unparsed", "hpa": None}
    if not value.is_finite() or value <= 0:
        return {"raw": raw, "status": "invalid_pressure", "hpa": None}
    return {"raw": raw, "status": "numeric", "hpa": str(value)}


def window_report(headers, records, start, stop):
    lo, hi = map(utc_ns, (start, stop))
    if lo % MINUTE_NS or hi % MINUTE_NS or lo >= hi:
        raise ValueError("Expected increasing minute window")
    by_time = {r.time_ns: r for r in records if lo <= r.time_ns < hi}
    minutes = []
    for t in range(lo, hi, MINUTE_NS):
        r = by_time.get(t)
        slots = {ch: field(r.fields[i]) if r else {"raw": None, "status": "absent_label", "hpa": None}
                 for ch, i in zip(CHANNELS, (12, 13))}
        minutes.append({"utc_label": format_utc(t), "source_rows": [{"line": r.line, "fields": r.fields}] if r else [],
                        "slots": slots})
    return {"bounds_utc": [start, stop], "headers": headers, "minutes": minutes,
            "expected_labels": len(minutes), "present_labels": len(by_time),
            "numeric_labels": {ch: sum(m["slots"][ch]["status"] == "numeric" for m in minutes) for ch in CHANNELS}}
