# John Cook VLF archive coverage for GRB 221009A

The [VLF Data Store](https://www.vlfdata.org/VLFdata/2022/2210/) provides a public
event file and eight comparison files from the same named receiver. The
[manifest](../../benchmarks/cook-grb-221009a.json) pins the original CSVs by
size and SHA-256; no raw data are redistributed here.

```sh
pip install -e .
python -m grid.cook_replay benchmarks/cook-grb-221009a.json .grid-cache/cook --fetch
```

The audit returns **1,440 of 1,440 structurally valid five-second rows**
with three channels in [12:30, 14:30) UTC on each of these October 2022 dates:

| Dates | Role |
| --- | --- |
| 09 | Event; the NOAA catalog contains a separate C3.9 flare beginning at 14:10 UTC. |
| 08, 10, 16, 23 | Comparison candidates; no cataloged X-ray flare overlaps this interval. The Oct 16 flare begins exactly at 14:30 UTC. |
| 02, 11, 30 | Solar-confounder challenges with cataloged flare overlap. |
| 14 | Reserved challenge, not a tuning window. Selected because [Mark Edwards reported](https://britastro.org/wp-content/uploads/2021/03/grbrag.pdf#page=5) a similar 37.5 kHz feature on his receiver without a GRB. The path and feature have not been identified in Cook's archive. |

The reader uses row UTC timestamps, not the filename date, and accepts
missing five-second slots without filling them. It rejects duplicates and
off-grid timestamps. An exploratory check against the corresponding original
DAT files matched all 17,757 Oct 9 and all 17,325 Oct 14 timestamps and channel
triplets ([issue #1](https://github.com/ntindle/the-grid/issues/1)); this does
not verify clock accuracy. The export gives neither physical units nor
quality or saturation flags. The three channels have generic names and
are retained in raw logger units. They are not independent receivers.
The [BAA October report](https://britastro.org/wp-content/uploads/2020/02/2022_October.pdf#page=10)
lists 23.4 and 22.1 kHz for Cook's setup, but does not map the three CSV columns.
The BAA [meeting archive](https://britastro.org/section_information_/radio-astronomy-section-overview/baa-rag-zoom-conference-meetings-archive)
credits the separate November presentation to Edwards; neither his October 14
feature nor his October 9 onset can be assigned to Cook.

This is a coverage audit, not a reproduction of Cook's frequency-specific
measurements. The dates are not certified as matched controls: require
receiver configuration and transmitter checks, continuous GOES context,
and a frozen scoring rule with sufficient held-out exposure before
estimating false alarms. The BAA October report also lists an unclassified
October 10 disturbance at 14:08–14:21 UTC. That is external context, not a
feature verified in Cook's CSV or a reason to discard the date after scoring.
Cook comparison days cannot calibrate Algiers.

## Descriptive inclusive-search integration

The same pinned archive manifest fixes October 8, 2022 as engineering
training and October 9 as target, both [12:30,14:30) UTC, without selecting
on any resulting score. Run:

```sh
python -m grid.cook_discovery benchmarks/cook-grb-221009a.json /tmp/cook --fetch > /tmp/cook-discovery.json
```

This uses the [inclusive exact-grid API](../architecture/inclusive-discovery.md)
separately for each anonymous channel, with fixed positive and negative unit
responses and the default regularized background fit. The three scans are
not independent measurements. Structural validity is not calibrated instrument
QC; the training window is not a qualified representative background.
The pinned files' record ranges map each combined normalized row back to its
original parsed measurement record (zero-based, excluding metadata headers).

| Source date | Parsed file record interval | Combined row interval |
| --- | --- | --- |
| October 8 | [13039, 14479) | [0, 1440) |
| October 9 | [13376, 14816) | [1440, 2880) |

All three scans produced 1,440 training and 1,440 target rows with two
descriptive scores per target row. Each includes 240 samples tagged as
overlapping the cataloged C3.9 solar event: the archived [14:10,14:56) UTC
interval is intersected with the target at 14:30. For every channel the
annotated and unannotated reports were exactly equal apart from context
labels, including observation values, source references, quality status
and computed scores. The Fermi reference trigger at 13:16:59.99 UTC is
retained separately rather than rounded onto a radio sample. A fresh download and cached run produced byte-identical JSON (SHA-256
`545faaa8a8e3258153a9da85f9593a2111ba917b69f3d0d79f638d0f356c6b73`
in the tested environment). The CLI emits the full local report but no raw
archive values are committed here.

This is a reproducible engineering integration, not a GRB recovery or
scientific detection. No score maxima, event-time comparisons, calibrated
false-alarm rates or source directions are reported. Both channel mapping and
receiver configuration remain unverified; do not infer significance from
these descriptive scores. Other dates remain eligible for inclusive
discovery and require subsequent evaluation.
