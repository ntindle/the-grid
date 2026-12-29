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
receiver behavior still need screening before interpreting scores. The coverage
audit did not score event amplitudes; the later descriptive replay is below.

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

## Native-label change search (version 1)

The [fixed protocol](../research/hilfo-native-contrast.md) was committed as
`3151f09ad8eab1f02d53f9fe531d802b8f6a6958` before evaluating this replay's
target amplitudes. This is a retrospective engineering test, not a blind
detection. Reproduce the complete local result with:

```sh
python -m grid.hilfo_discovery benchmarks/hilfo-grb-221009a.json \
  benchmarks/ground-context-grb-221009a.json /tmp/hilfo --fetch > /tmp/hilfo-native.json
```

Freshly fetched and checksum-verified all 12 HILFO CSVs and 12 SWPC reports.
With Python 3.12 and NumPy 2.6.0, the cache-only rerun reproduced all
17,247,032 report bytes (SHA-256
`0835061cbfd2959a78bc0debcd6831a9e377c0dde27be14fe864190635842d9e`).
The report retains all 17,275 physical records at 17,263 distinct observed
labels, including original values, record indices and per-channel scores.
These local output data are not redistributed here.

All 12 channels have 1,417 valid October 8 training contrasts and positive
MAD scales. In the twelve same-hour windows, 199,476 of 207,156
label/channel contrasts are valid; 6,096 lack exact interior support and
1,584 have boundary-truncated support. None is imputed or deleted.
The repeated labels resolved identically within each channel in this
replay; synthetic regression tests check channel-specific conflicts too.
There are 22,761 descriptive elevations at absolute standardized
contrast >=4, many on comparison days. These are overlapping
contrasts, not independent events.

| Oct date | Scored | Elevated | Largest absolute score | Channel | UTC anchor |
|---|---:|---:|---:|---|---|
| 2 | 17,004 | 1,403 | 53.04 | NWC 19.8 | 13:05:16 |
| 6 | 17,004 | 844 | 1,225.65 | HWU 18.3 | 12:56:51 |
| 8 (training overlap) | 17,004 | 111 | 13.80 | NWC 19.8 | 12:49:09 |
| 9 (event) | 17,004 | 268 | 30.28 | DHO38 23.4 | 13:21:00 |
| 10 | 16,872 | 874 | 99.42 | ICV 20.27 | 13:30:45 |
| 11 | 17,004 | 3,568 | 145.15 | GBZ 19.6 | 13:55:17 |
| 14 | 17,004 | 2,230 | 88.84 | NWC 19.8 | 13:00:29 |
| 16 | 16,020 | 2,289 | 119.76 | NWC 19.8 | 13:19:31 |
| 22 | 16,188 | 2,194 | 100.70 | NWC 19.8 | 12:36:13 |
| 23 | 16,032 | 2,195 | 102.96 | NWC 19.8 | 12:56:30 |
| 29 | 16,056 | 3,712 | 128.24 | ICV 20.27 | 13:49:51 |
| 30 | 16,284 | 3,073 | 99.75 | NWC 19.8 | 13:41:18 |

At the actual 13:17:00 label nearest the independently reported
[Fermi trigger 13:16:59.99 UTC](https://gcn.nasa.gov/circulars/32642),
three event-day channels crossed the descriptive marker: JXN 16.4
(-4.59), NWC 19.8 (-10.60), HWU 22.6 (+4.14). The latter six samples
include post-anchor values, so this is not a measured onset time. The
strongest event-day change is DHO38 at 13:21:00 (-30.28), not at the
trigger. HWU 22.6 peaks before the trigger label at 13:16:45 (+8.82);
the contrast spans across the published event time. This is not evidence
of a precursor.

As an exploratory reference after the complete scan, compare the maximum
absolute score at each day's native label nearest 13:16:59.99 UTC (no
rounding or offset correction). The Oct 11, 14, 16 and 30 comparisons
exceed the event-day value 10.60 (70.52, 16.42, 29.38 and 39.89,
respectively); Oct 2, 6, 10 are smaller. Oct 22, 23 and 29 have no
scoreable contrast at their nearest native label, rather than a zero
score. The training date's value is 2.55.

**Negative discriminability result:** all ten non-training comparison
days have a larger full-window maximum than the event day. An Oct 8
robust scale is not representative of many other periods, including
nominally non-flare intervals. Oct 9 has 240 anchors tagged by the C3.9
catalog interval, including 27 elevated channel contrasts; the other
241 elevations are also retained. These counts cannot rule solar or
instrumental explanations in or out. Do not select only dates favorable
to recovery, retune the threshold based on this known event, or treat a
quiet catalog as a qualified null. Score shapes, support, transmitter
state, illumination, receiver behavior and same-path cross-receiver
confirmation need further work. No detection, global p-value, direction
or false-alarm rate is claimed.
