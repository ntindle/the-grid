"""Algiers AWESOME narrowband MATLAB v4 (Nait Amor, dataset v2, CC BY 4.0)."""
from dataclasses import dataclass
from datetime import datetime, timezone
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import re

import numpy as np

from grid.observations import Series

ALGIERS_DATASET = "https://doi.org/10.17632/82bmr5shtv.2"
_START = tuple(f"start_{k}" for k in ("year", "month", "day", "hour", "minute", "second"))
_FIELDS = (*_START, "data", "station_name", "call_sign", "is_broadband", "is_amp",
           "adc_channel_number", "Fs", "Fc", "gps_quality", "cal_factor", "latitude", "longitude")


@dataclass(frozen=True)
class AlgiersRecord:
    series: Series
    sha256: str
    frequency_hz: int
    sample_rate_hz: int
    gps_quality_raw: int
    calibration_factor: float
    latitude_deg: float
    longitude_deg: float


def read_algiers(path, *, source=ALGIERS_DATASET):
    """Read a single segment, retaining native amplitude and wrapped phase.

    The AWESOME archive convention gives start components in UT. The dataset
    does not document the file's raw GPS quality mapping or a calibrated
    physical amplitude unit. Preserve metadata and apply numerical QC only.
    """
    from scipy.io import loadmat

    raw = Path(path).read_bytes()
    fields = loadmat(BytesIO(raw), variable_names=_FIELDS, appendmat=False)

    def field(name):
        if name not in fields:
            raise ValueError(f"Missing AWESOME field {name}")
        return np.asarray(fields[name])

    def number(name, *, integer=False):
        a = field(name)
        if a.size != 1 or a.dtype.kind not in "iuf" or not np.isfinite(a.item()):
            raise ValueError(f"Invalid AWESOME field {name}")
        value = a.item()
        if integer and int(value) != value:
            raise ValueError(f"Expected integer AWESOME field {name}")
        return int(value) if integer else float(value)

    def label(name):
        a = field(name)
        if a.dtype != np.uint8 or a.ndim > 2 or (a.ndim == 2 and min(a.shape) != 1):
            raise ValueError(f"Expected uint8 ASCII vector for {name}")
        return a.tobytes().decode("ascii")

    def n(name):
        return number(name, integer=True)

    receiver, transmitter = label("station_name"), label("call_sign")
    if receiver != "Algeria" or n("is_broadband") != 0:
        raise ValueError("Expected an Algiers AWESOME narrowband record")
    if not re.fullmatch(r"[A-Z0-9]{1,12}", transmitter):
        raise ValueError("Invalid AWESOME transmitter call sign")
    mode, adc, rate, freq, gps = map(n, ("is_amp", "adc_channel_number", "Fs", "Fc", "gps_quality"))
    factor, lat, lon = map(number, ("cal_factor", "latitude", "longitude"))
    if (mode not in (0, 1) or adc not in (0, 1) or rate not in (1, 50) or
            not 0 < freq < 100_000 or not 0 <= gps <= 255 or factor <= 0 or
            not (-90 <= lat <= 90 and -180 <= lon <= 180)):
        raise ValueError("Unsupported Algiers AWESOME metadata")
    start = datetime(*map(n, _START), tzinfo=timezone.utc)
    posix = start - datetime(1970, 1, 1, tzinfo=timezone.utc)
    first_ns = (posix.days * 86400 + posix.seconds) * 10**9
    values = field("data")
    if (not values.size or values.dtype.kind not in "iuf" or values.ndim not in (1, 2) or
            (values.ndim == 2 and min(values.shape) != 1)):
        raise ValueError("Expected a nonempty real AWESOME data vector")
    values = values.ravel().astype(float, copy=False)
    step = 10**9 // rate
    span = (len(values) - 1) * step
    if span > 2**63 - 1 or not (-2**63 <= first_ns <= first_ns + span <= 2**63 - 1):
        raise ValueError("Algiers timestamps outside signed nanosecond range")
    kind, units = ("amplitude", "receiver_units") if mode else ("phase", "deg")
    good = np.isfinite(values) & ((values >= 0) if mode else (np.abs(values) <= 180))
    series = Series(f"AL/{transmitter}/ADC{adc}/{kind}@{rate}Hz", "CRAAG/Algiers-AWESOME",
                    units, source, first_ns + np.arange(len(values), dtype=np.int64) * step,
                    values, good)
    return AlgiersRecord(series, sha256(raw).hexdigest(), freq, rate, gps, factor, lat, lon)
