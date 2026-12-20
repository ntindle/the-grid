"""Read the VLF Data Store's John Cook three-channel UTC CSV exports.

The archive does not identify the transmitters, physical units or quality
flags. Successful parsing is structural eligibility, not instrument QC.
"""
import calendar
import csv
from datetime import datetime

import numpy as np

from grid.observations import Series

STEP_NS = 5_000_000_000
NETWORK = "John Cook Observatory"


def read_cook_csv(path, *, source):
    """Return anonymous, native-unit streams without filling any gaps."""
    expected = {
        "Instrument.Importer.Format": "JohnCook Data File",
        "Observatory.Name": NETWORK,
        "Observation.Channel.Count": "3",
        "Observation.Axis.Label.X": "Time UTC",
        **{f"Observation.Channel.Name.{i}": f"Channel {i}" for i in range(3)},
    }
    header, times, values = {}, [], []
    with open(path, encoding="ascii", newline="") as file:
        for row in csv.reader(file, strict=True):
            if not times and len(row) == 2:
                key, value = row
                if key in header:
                    raise ValueError(f"Duplicate Cook metadata field: {key}")
                header[key] = value
                continue
            if len(row) != 5:
                raise ValueError("Expected a Cook UTC timestamp and three raw values")
            when = datetime.strptime(f"{row[0]} {row[1]}", "%Y-%m-%d %H:%M:%S")
            stamp = calendar.timegm(when.utctimetuple()) * 10**9
            if stamp % STEP_NS or (times and stamp <= times[-1]):
                raise ValueError("Cook timestamps must increase on the five-second UTC grid")
            triplet = [int(v) for v in row[2:]]
            if any(v < 0 or v > 255 for v in triplet):
                raise ValueError("Cook raw channel value outside byte range")
            times.append(stamp)
            values.append(triplet)
    if not times or any(header.get(k) != v for k, v in expected.items()):
        raise ValueError("Unexpected Cook format, receiver, channel names or time standard")
    t = np.asarray(times, dtype=np.int64)
    data = np.asarray(values)
    return tuple(Series(f"cook:channel-{i}", NETWORK, "raw logger units", source,
                        t, data[:, i], np.ones(len(t), dtype=bool)) for i in range(3))
