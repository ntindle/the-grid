"""Parse HILFO VLF rows without repairing their clock or guessing calibration."""
import csv
from datetime import datetime, timezone
import math

TIME_HEADER = "YYYY-MM-DD hh:mm:ss"


def read_hilfo_csv(path):
    """Return channel labels and native (UTC datetime, channel values) rows.

    The station documents UTC. Preserve repeated timestamps, including their
    values. Repeated headers can change column order without changing channels.
    """
    channels = None
    rows = []
    with path.open(encoding="ascii", newline="") as stream:
        for line, fields in enumerate(csv.reader(stream), 1):
            try:
                if fields and fields[0] == TIME_HEADER:
                    labels = fields[1:]
                    if not labels or "" in labels or len(labels) != len(set(labels)):
                        raise ValueError("invalid channel names")
                    if channels is None:
                        channels = tuple(labels)
                    if set(labels) != set(channels):
                        raise ValueError("channel inventory changed")
                    order = [labels.index(channel) + 1 for channel in channels]
                    continue
                if channels is None or len(fields) != len(channels) + 1:
                    raise ValueError("invalid record shape")
                stamp = datetime.strptime(fields[0], "%Y-%m-%d %H:%M:%S").replace(
                    tzinfo=timezone.utc
                )
                values = tuple(float(fields[i]) for i in order)
                if not all(map(math.isfinite, values)):
                    raise ValueError("nonfinite measurement")
                if rows and stamp < rows[-1][0]:
                    raise ValueError("timestamps run backwards")
                rows.append((stamp, values))
            except ValueError as error:
                raise ValueError(f"HILFO row {line}: {error}") from error
    if not rows:
        raise ValueError("empty HILFO data")
    return channels, rows
