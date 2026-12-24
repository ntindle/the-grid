# HILFO VLF coverage around GRB 221009A

HILFO (Miroslav Najman, Czechia) provides [daily CSVs](https://www.ok1dub.cz/vlf/monthly_csv_data/2022/10/)
with nominal five-second samples and [documented UTC station time](https://www.mudrnajmanova.cz/vlf/index_2022.php).
The [operator's event report, pp. 40–41](https://ok1dub.cz/%40MiroslavNajman/%40MiroslavNajman2024.pdf#page=40)
motivates checking the burst and same-day solar flare separately. These reports
are not GRID detections. The file header identifies 12 transmitter-frequency
channels. Absolute amplitude reference, clock error and redistribution terms
are not established. DHO and ICV share transmitters with Algiers; the 12
channels are one receiver, not 12 independent instruments.

Reproduce the coverage audit from the repository root:

```sh
python -m grid.hilfo_replay benchmarks/hilfo-grb-221009a.json /tmp/hilfo --fetch
```

The manifest verifies file sizes and SHA-256 before decoding. Filter by UTC
row labels, not filename day; files can start the previous UTC night. Hourly
blocks can repeat headers and change column order, as seen on October 14 and
16. Decode each header by channel name. Keep repeated and irregular UTC labels
in parsed rows; the audit separately counts conflicting duplicates and steps
between unique labels. It does not interpolate or claim exact clock accuracy.

| October 2022 dates | Physical rows per day | Unique UTC labels per day |
| --- | ---: | ---: |
| 2, 6, 8, 9, 10, 11, 14, 16 | 1,440 | 1,439 |
| 22, 23, 29 | 1,439 | 1,438 |
| 30 | 1,438 | 1,437 |

These counts use [12:30, 14:30) UTC. On event day the repeated label at
13:12:50 has identical values, followed by a ten-second step. The separate
event-day [14:00, 15:00) window contains 720 unique five-second labels and
covers the cataloged C3.9 episode. Treat it as an attribution challenge, not
a negative. Dates 2, 11 and 30 have [cataloged solar overlap](https://www.ngdc.noaa.gov/stp/space-weather/swpc-products/daily_reports/solar_event_reports/2022/10/);
the October 14 challenge remains reserved, not a certified quiet window.
The three added comparison dates (6, 22, 29) also have one repeated label
with identical values in each window, and a ten-second step; 22 and 29
have additional irregular timing. The [environmental screen](ground-context-grb-221009a.md)
qualifies none of these as negative controls.
Coverage does not qualify matched controls: illumination, transmission and
receiver behavior still need screening before freezing a score. No event
amplitude, recovery statistic, false-alarm rate or direction is reported.

## Exact-grid compatibility

A separate label-only check on the pinned October 8 and 9 files found that
all 360 labels in October 8 [12:30,13:00) UTC have seconds modulo five equal
to four; none are on a grid anchored at 12:30:00. The October 9 two-hour
window has 1,439 exact five-second grid labels, one repeated identical
measurement at 13:12:50 (zero-based parsed record indices 10234 and 10235),
and no record labeled 13:12:55. This does not establish whether a physical
measurement was lost or mislabeled. This is a useful real missing-slot
challenge for the inclusive search API. Do not round training timestamps
onto the event grid or discard duplicate provenance. A native time-support
policy and duplicate mapping must precede a scored replay. No amplitudes
were scored in this check.
