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
| 14 | Reserved challenge, not a tuning window. Cook reports a similar 37.5 kHz feature without the GRB; archive mapping and the feature itself are not verified. |

The reader uses row UTC timestamps, not the filename date, and accepts
missing five-second slots without filling them. It rejects duplicates and
off-grid timestamps. An exploratory check against the corresponding original
DAT files matched all 17,757 Oct 9 and all 17,325 Oct 14 timestamps and channel
triplets ([issue #1](https://github.com/ntindle/the-grid/issues/1)); this does
not verify clock accuracy. The export gives neither physical units nor
quality or saturation flags. The three channels have generic names and
are retained in raw logger units. They are not independent receivers.
[Cook's report](https://britastro.org/wp-content/uploads/2021/03/grbrag.pdf)
shows more frequencies than are present in this export; plot legends are
not column mappings.

This is a coverage audit, not a reproduction of Cook's frequency-specific
measurements. The dates are not certified as matched controls: require
receiver configuration and transmitter checks, continuous GOES context,
and a frozen scoring rule with sufficient held-out exposure before
estimating false alarms. Cook comparison days cannot calibrate Algiers.
