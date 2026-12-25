"""Read NCEI DSI-6406 Page 2 station pressure without collapsing records.

Minute labels are preserved as archived. Each pressure channel is a one-minute
summary, not an instantaneous point. The same-site sensor slots are not
independent spatial measurements.
"""
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from decimal import Decimal
import re

from grid.replay import utc_ns, format_utc

MINUTE_NS = 60 * 10**9
PRESSURE_SLICES = (slice(70, 76), slice(78, 84), slice(86, 92))
CHANNELS = ("PRS1", "PRS2", "PRS3")
# Operational instrument range and agreement in NWS ASOS User's Guide §3.3.
MIN_MILLI, MAX_MILLI, AGREEMENT_MILLI = 16900, 31500, 40


@dataclass(frozen=True)
class PressureField:
    raw: str
    milli_inhg: int | None
    status: str


@dataclass(frozen=True)
class PressureRecord:
    line: int  # physical, one-based line in pinned source file
    utc_ns: int
    local_label: str
    utc_hhmm: str
    fields: tuple[PressureField, ...]


def pressure_field(raw):
    value = raw.strip()
    if value in ("", "M"):
        return PressureField(raw, None, "missing")
    if not re.fullmatch(r"[0-9]{2}\.[0-9]{3}", value):
        return PressureField(raw, None, "unparsed")
    milli = int(Decimal(value) * 1000)
    status = "numeric" if MIN_MILLI <= milli <= MAX_MILLI else "outside_nominal_range"
    return PressureField(raw, milli, status)


def read_page2(path, *, station, month, utc_offset_hours):
    """Validate physical format and local/UTC date rollover for each record.

    Fixed local-standard-time offset comes from the pinned station manifest,
    not a DST timezone lookup. Reject mixed stations, local months or clock
    mismatches; preserve duplicate timestamps and original line order.
    """
    if not re.fullmatch(r"[A-Z0-9]{4}", station):
        raise ValueError("Invalid station ID")
    if not isinstance(utc_offset_hours, int) or isinstance(utc_offset_hours, bool):
        raise ValueError("Expected integer fixed local standard time offset")
    tz = timezone(timedelta(hours=utc_offset_hours))
    records = []
    with open(path, encoding="ascii", newline="") as stream:
        for line, raw in enumerate(stream, 1):
            raw = raw.rstrip("\r\n")
            if len(raw) != 112 or raw[5:9] != station:
                raise ValueError(f"Unexpected station/record width at line {line}")
            local, hhmm = raw[13:25], raw[25:29]
            if not re.fullmatch(r"[0-9]{12}", local) or local[:6] != month:
                raise ValueError(f"Unexpected local label at line {line}")
            local_dt = datetime.strptime(local, "%Y%m%d%H%M").replace(tzinfo=tz)
            utc = local_dt.astimezone(timezone.utc)
            if utc.strftime("%H%M") != hhmm:
                raise ValueError(f"UTC clock mismatch at line {line}")
            records.append(PressureRecord(
                line, utc_ns(utc.isoformat()), local, hhmm,
                tuple(pressure_field(raw[s]) for s in PRESSURE_SLICES),
            ))
    if not records:
        raise ValueError("Empty ASOS source")
    return records


def _slot(records, index):
    """Never pick the last duplicated record or average conflicting values."""
    fields = [r.fields[index] for r in records]
    if not fields:
        return {"status": "absent_label", "milli_inhg": None}
    signatures = {(f.status, f.milli_inhg, f.raw if f.status == "unparsed" else "")
                  for f in fields}
    if len(signatures) != 1:
        return {"status": "ambiguous_duplicate", "milli_inhg": None}
    f = fields[0]
    return {"status": f.status, "milli_inhg": f.milli_inhg}


def window_report(records, start, stop):
    """Materialize every minute label, preserving all physical source rows.

    A conflicting duplicate is not a single aligned observation, but neither
    raw measurement is deleted. Agreement is a context annotation only.
    """
    lo, hi = utc_ns(start), utc_ns(stop)
    if lo % MINUTE_NS or hi % MINUTE_NS or hi <= lo:
        raise ValueError("Expected increasing whole-minute UTC bounds")
    grouped = {}
    for r in records:
        if lo <= r.utc_ns < hi:
            grouped.setdefault(r.utc_ns, []).append(r)
    minutes = []
    for ns in range(lo, hi, MINUTE_NS):
        rows = grouped.get(ns, [])
        slots = {ch: _slot(rows, i) for i, ch in enumerate(CHANNELS)}
        numeric = [(ch, s["milli_inhg"]) for ch, s in slots.items()
                   if s["status"] == "numeric"]
        agreement = [
            {"channels": [a, b], "difference_milli_inhg": abs(x-y),
             "within_operational_tolerance": abs(x-y) <= AGREEMENT_MILLI}
            for i, (a, x) in enumerate(numeric) for b, y in numeric[i+1:]
        ]
        minutes.append({
            "utc_label": format_utc(ns),
            "source_rows": [
                {"line": r.line, "local_label": r.local_label, "utc_hhmm": r.utc_hhmm,
                 "pressure": {ch: {"raw": f.raw, "milli_inhg": f.milli_inhg, "status": f.status}
                              for ch, f in zip(CHANNELS, r.fields)}}
                for r in rows
            ],
            "slots": slots,
            "same_site_agreement": agreement,
        })
    return {
        "bounds_utc": [start, stop],
        "expected_labels": len(minutes),
        "present_labels": len(grouped),
        "physical_rows": sum(map(len, grouped.values())),
        "duplicate_labels": sum(len(r) > 1 for r in grouped.values()),
        "numeric_labels": {ch: sum(m["slots"][ch]["status"] == "numeric" for m in minutes)
                           for ch in CHANNELS},
        "minutes": minutes,
    }
