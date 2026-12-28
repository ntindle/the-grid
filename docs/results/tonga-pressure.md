# Hunga Tonga: native-cadence pressure replay

This is a two-site ingestion and timing check, not a wave-arrival fit or a
false-alarm experiment. The [Ringler et al. data repository](https://github.com/aringler-usgs/tonga_paper)
provides the two MiniSEED files pinned by commit, length and SHA-256 in the
[manifest](../../benchmarks/tonga-pressure.json). No raw archive is redistributed.

```sh
pip install -e '.[archives]'
python -m grid.tonga_replay benchmarks/tonga-pressure.json .grid-cache/tonga --fetch
```

- The unlabeled Tonga file contains 2,880 consecutive native one-minute
  samples. Its attribution to the Nukuʻalofa barometer and its hPa units come
  from the [associated Ringler et al. study](https://www.usgs.gov/publications/global-seismographic-network-reveals-atmospherically-coupled-normal-modes-excited-2022),
  not the MiniSEED channel identifiers.
- Fiji `II.MSVF.00.LDI` contains 90,003 consecutive 1-Hz samples. The adapter
  retains raw counts and separately divides by 10 counts/Pa after validating
  the exact EarthScope channel and covering epoch. The manifest pins the
  canonical XML channel element, excluding dynamic service-wrapper metadata.
  The neighboring `10.LHZ` record is not a pressure response. Absence of
  missing or nonfinite rows is not a full instrument-quality assessment.

For [04:00, 06:00) UTC on 2022-01-15, Tonga has 120 samples spanning
985.2–1011.5 hPa; Fiji has 7,200 samples spanning 91,050.9–92,520.9 Pa
(910,509–925,209 counts). The Fiji maximum in that fixed window is at
05:09:15 UTC. These values are descriptive: maxima are not phase arrivals.
The hour preceding the window is local context, not a matched control. No
resampling, clock shift or onset alignment was applied; observation support
within the native samples was not inferred from cadence.

Two nearby sites cannot validate direction or a globally coherent wave model.
A phase-based validation must use additional geographically separated
stations and independent holdout regions. Keep the seismic origin, atmospheric
wave reference and any ocean-only arrival models separate. For broader
context see the [USGS global seismoacoustic synthesis](https://www.usgs.gov/publications/atmospheric-waves-and-global-seismoacoustic-observations-january-2022-hunga-eruption).

## Regional airport pressure archive

The [ASOS regional manifest](../../benchmarks/tonga-asos.json) pins seven actual
monthly NOAA DSI-6406 Page 2 files (30,097,663 bytes). Independently checked
source hashes, fixed local standard time offsets and stored UTC hour/minute
for every physical row; local date rollover is accounted for. Source
[format documentation](https://www.ncei.noaa.gov/data/automated-surface-observing-system-one-minute-pg2/doc/asos-1min-pg2_documentation.pdf)
describes the three separate station-pressure fields in inches Hg; these
are not altimeter or sea-level estimates. Each monthly source is retained
unchanged in the cache, not redistributed in Git.

```sh
python -m grid.asos_replay benchmarks/tonga-asos.json .grid-cache/asos --fetch > asos.json
```

The output includes every requested minute label, all original pressure
slots and physical line IDs in each window, plus explicit missing/unparsed,
out-of-range and ambiguous duplicate statuses. Numbers are kept as integer
thousandths of an inch Hg (encoding increment, not instrument precision).
Identical same-slot duplicate readings yield one resolved value with both
source rows; disagreements between records do not yield an invented value.
Same-site pair differences are annotated with the operational 0.04 inHg
tolerance; the original readings are not removed. The three sensors count
as one geographic site. The NWS [ASOS User's Guide, §§3.3.2 and 5.2](https://www.weather.gov/media/asos/aum-toc.pdf)
describes six ten-second subsamples per minute, missing subread handling,
and the minute observation collected through the minute boundary but
available 23 seconds later. The archived time label is preserved: precise
subsample phase/averaging endpoints of these 2022 archive products are not
independently verified. A later timing analysis must forward-average a
higher-rate model at the supported cadence rather than interpolate the
minute series or subtract 23 seconds.

All intervals are half-open UTC. These fixed 75-minute windows were
selected before amplitude analysis, to test engineering coverage:

| Site | Jan 15 window | Jan 15 labels / expected | Jan 16 window | Jan 16 labels / expected | Numeric channels |
|---|---|---:|---|---:|---|
| Guam PGUM | 08:45–10:00 | 75/75 | 08:45–10:00 | 75/75 | 3 |
| Honolulu PHNL | 08:05–09:20 | 75/75 | 08:05–09:20 | 75/75 | 3 |
| San Francisco KSFO | 11:12–12:27 | 75/75 | 11:12–12:27 | 75/75 | 3 |
| New York KJFK | 14:41–15:56 | 0/75 | 14:41–15:56 | 75/75 | 0 / 3 |
| Newark KEWR | 14:41–15:56 | 75/75 | 14:41–15:56 | 75/75 | 3 |
| Denton KDTO | 12:42–13:57 | 75/75 | 06:10–07:25 | 75/75 | 2 |

Newark and Denton are reserved for evaluation rather than timing-method
tuning. Denton Jan 16 has 76 physical rows for 75 labels; lines 20477 and
20478 have the same 06:22 UTC pressure readings and both remain visible.
The third pressure slot is absent throughout Denton's January source; no
third instrument or zero signal is inferred. A separate February 4 Islip
KISP local gust-front challenge ([Allen et al., §4.3](https://amt.copernicus.org/articles/17/113/2024/#section4))
has 180/180 minute labels, [17:00,20:00), and three numeric channels.
It is not a negative control. These checks establish archive coverage,
not arrival phase, instrument health, event recovery or significance.
The report SHA-256 is
`d519129cc384de171b8e2259d697f58be9339f55382915376895bb93a8ee2b26`.

### Repeat-passage context before control selection

For the spherical model with radius R = 6371 km, haversine shortest arc d
and circumference C = 2πR, the first four path distances are d, C−d,
C+d, 2C−d. Analyst-selected onset bounds 04:13–04:30 UTC Jan 15 and
speeds 295–335 m/s give broad *planning* bounds using approximate site
coordinates (manifest). Jan 16 long-arc possible arrival bounds include
Guam 08:37–12:45, Honolulu 09:14–13:27 and Denton 04:56–08:34 UTC
(times rounded down to minutes). Guam and Denton comparison windows
fall within those bounds, Honolulu partially overlaps. These are not
detected arrivals or uncertainty intervals. Keep all comparisons visible;
no quiet/null assumption follows from overlapping or nonoverlapping
model bounds. First-pass envelopes may also be wider than engineering
windows. Define wider phase-estimation windows prospectively before
examining target waveform shape. The [repeat-passage study](https://acp.copernicus.org/articles/26/16837/2026/)
describes branch-dependent polarity and shape; a single signed template
need not represent all passages.

### Separately archived polar holdout

AWI [Neumayer III January 2022](https://doi.pangaea.de/10.1594/PANGAEA.947093)
is CC BY 4.0 at −70.65°, −8.25°, 42 m. Verified full
`?format=textfile` response, 4,635,892 bytes, SHA-256
`6878f142f9e33f55396a4fbc5fa076db60692a4d1147b65956a77ac8f5399f47`.
44,640 strictly consecutive minute labels, two finite pressure fields
throughout; zero-based parameter slots 12 and 13 have identical short
headers but distinct metadata (Digiquartz 6000-16B SN107123 and Vaisala
PTB330 SN S4540354). Preserve both as one site. Jan 15 [12:30,14:00)
and neighboring dates Jan14/16/17 each have 90 labels; these are coverage
checks only. Publication QC removes known bad raw measurements; timestamp
averaging endpoints are not verified. At this coverage-only stage, the Neumayer amplitudes were not inspected.
The separately frozen v2 experiment below integrates this geographically
distinct archive.

The [fixed-source phase protocol](../research/tonga-pressure-phase.md)
defines native-support contrast and holdout rules separately from this
coverage audit, before examining the regional target waveforms.

### Fixed-source first-pass pressure-front experiment

The [v1 protocol](../research/tonga-pressure-phase.md) was frozen in
[commit cad2984](https://github.com/ntindle/the-grid/commit/cad29840db28c64fbc546b7a1454796499f167a9)
before opening the target waveforms for phase scoring. Six pinned January
ASOS files were freshly retrieved, verified, and scored with the same
native-minute contrast rule. The cache-only second run was byte-identical:
SHA-256 `f098af90817f895ee55aef7e2b5c9be5bb3c85bea97da7207d0747a04d2563d7`.
Each retained padded window includes the original rows, per-slot contrasts,
and signed site scores outside the physical envelope.

| Site | Role | Jan 15 first-pass band (UTC, inclusive) | Scored / expected | Selected rise (UTC label) | Contrast (0.001 inHg) | Proxy minus fitted prediction (min) |
|---|---|---|---:|---|---:|---:|
| PGUM | development | 08:59–09:56 | 58/58 | 09:28 | 27.6 | −10.7 |
| PHNL | development | 08:23–09:14 | 52/52 | 08:56 | 29.2 | −1.0 |
| KSFO | development | 11:16–12:32 | 77/77 | 12:22 | 14.8 | +8.0 |
| KDTO | held out | 12:40–14:07 | 88/88 | 13:12 | 12.0 | −37.8 |
| KEWR | held out | 14:29–16:11 | 103/103 | 15:18 | 11.0 | −35.6 |
| KJFK | held out | 14:31–16:13 | 0/103 | unscoreable | — | — |

The development fit landed on **both prior boundaries** (04:13 UTC,
295 m/s), with RMS label residual 464.6 s (7.7 min). The held-out proxies
preceded predictions by about 38 and 36 minutes. This is a **negative
validation result for the common strongest-rise proxy and constant-speed
model as specified**, not a non-detection of the known eruption. A unique
positive contrast in a wide band can select a different pressure-front
phase or a local disturbance; neither a common phase nor independent
confirmation follows. JFK lacks all labels even in the larger 233-minute
padded window. Denton had two usable slots; the other four scored sites
had three. The same-site slots were not weighted as independent stations.
No p-value, localization, phase uncertainty or sensitivity estimate is
reported.

Do not retune v1 against Denton or Newark. Their values are now observed
and cannot serve as fresh holdouts for a revised estimator. A future
protocol should distinguish first rise from later stronger features,
compare forward-averaged waveforms and preserve multiple plausible phase
associations rather than picking the peak nearest a known model. Reserve
Neumayer and additional as-yet-unscored stations for testing a frozen
revision; independently qualify control windows. Known repeat arrivals
and weather context remain visible, never automatic vetoes.

### Multi-phase catalog and Antarctic waveform holdout

The [v2 protocol](../research/tonga-pressure-catalog.md) was frozen in
[commit 68f7c4b](https://github.com/ntindle/the-grid/commit/68f7c4bd57edb0d4f07d2c8d18d879df94bc2d0a)
before scoring the Neumayer waveforms. The original v1 failed experiment
above is unchanged. This independent data adapter uses the January
station-pressure publication by Schmithüsen and Ockenfuß (2022),
[DOI 10.1594/PANGAEA.947093](https://doi.pangaea.de/10.1594/PANGAEA.947093),
CC BY 4.0. Both redundant pressure channels retain device identities,
native hPa, archived labels and the original tabular source-line fields.
All 44,640 labels in the January file are consecutive; the six-day
experiment window contains both numeric slots on all 8,640 labels.
The publication already removes known erroneous measurements, so these
are not raw six-second samples or a clock-accuracy assessment.

The CLI consumed seven pinned actual archives; the initial sequential
fetch returned HTTP 503 at San Francisco and was resumed with the same
pinned files. A cache-only rerun reproduced all 52,713,089 JSON bytes
(SHA-256 `987155e03b57e28a4d876d3edb143a2a1281fb13302d080cf47b25922dfef62d`).

Across Jan 14–19 UTC, 56,266 of 60,480 possible site-minute labels
are archived and 56,086 have a site contrast. The detector catalogs
6,690 signed extrema, 524 tagged by the descriptive four-robust-scale
rule. There are 5,875 extrema outside all four broad path envelopes,
including 343 tagged candidates. Sixteen tagged extrema precede the
published 04:28 UTC main-pulse origin. These are pressure features,
not 524 detected events or an estimate of false alarms; the off-model
candidates remain available for further attribution.

| Site | Present / 8,640 | Extrema | Elevated | Elevated outside all 4 bands | First elevated rise UTC Jan 15 | Difference from fixed reference |
|---|---:|---:|---:|---:|---|---:|
| PGUM | 6,333 | 703 | 12 | 6 | 09:20 | −10.0 min |
| PHNL | 8,461 | 891 | 35 | 14 | 08:46 | −5.3 min |
| KSFO | 8,640 | 1,012 | 38 | 21 | 11:53 | −1.0 min |
| KDTO | 8,432 | 1,155 | 51 | 35 | 13:12 | −10.7 min |
| KEWR | 7,914 | 969 | 89 | 47 | 15:18 | +0.5 min |
| KJFK | 7,846 | 1,019 | 97 | 59 | unresolved, missing first band | — |
| Neumayer | 8,640 | 941 | 202 | 161 | 13:06 | +3.3 min |

Neumayer's first elevated positive contrast is 0.355 hPa at the 13:06
archived label, using both pressure slots; the fixed literature prediction
is approximately 13:03 UTC. Its Jan 14 baseline contrast median/MAD is
0.012/0.014 hPa. There are twelve signed extrema in the first broad band,
six elevated, and later possible passages with additional candidates.
This is an encouraging independent-archive timing comparison, **not a
verified identical phase** or a calibration of error rates. There was
no adjustment of the reference speed or origin and no nearest-peak
selection. The reference is the independently published global
estimate, not a new GRID fit. All ASOS sites were revealed by v1,
and the Neumayer waveform is now revealed as well.

The v2 earliest-rise proxy can differ from v1's strongest rise, for
example by 29 minutes at San Francisco. The independently published
Atlantic City N1 pressure label at 15:19 UTC and regional 14:45–15:30
UTC first-pass interval ([Rabinovich et al., Table 2](https://zenodo.org/records/15274516))
provide context for Newark's 15:18 proxy, not a co-located phase
determination. [Horváth et al., Figs. 11 and 12](https://doi.org/10.1029/2023JD039329)
report spatially varying speeds and multiple fronts in Texas; their
13:11 UTC C12 brightness-temperature second difference is not a
Denton pressure pick. These comparisons do not overturn the failed
v1 fit or justify tuning against now-revealed sites.

The first-phase rule, amplitude scale, physical annotations, and full
catalog must be independently evaluated on untouched datasets. Weather
and repeat passages can overlap; Jan 14 is not a qualified null.
No directional localization, significance or sensitivity is claimed.

### Full January fixed-source coincidence search

[Protocol](../research/tonga-coincidence.md) and implementation were frozen
in [commit c5f4590](https://github.com/ntindle/the-grid/commit/c5f4590f293fcb05091d8ab79863c0dbd47474d2)
before scoring the full-month comparison. This uses the already revealed
Tonga source and January 15 waveforms for retrospective method development,
not a blind eruption discovery. Seven fresh pinned archives were retrieved.
The cache-only rerun matched byte-for-byte
(90,096,738 bytes, SHA-256
`6fa468e193ca56cd3cbb18d7c09602ad01aced0d884350eb09148fd2f6e5aab1`).
The output includes 278,481 present of 312,480 possible site-minute
labels, 277,706 standardized site contrasts, and 1,830,240 origin/speed
trials (44,640 minute labels × 41 speed templates). There are 11,082
trials with no available site score, retained as unscoreable.
The 41 delay vectors are distinct, but neighboring trials share
overlapping measurement support and are highly dependent.

The largest same-sign concurrence count on each UTC origin day was:

| Descriptive period | Daily maximum = 0 | = 1 | = 2 | = 3 | = 4 |
|---|---:|---:|---:|---:|---:|
| Jan 1–7 (training overlaps; included in scan) | 1 | 4 | 2 | 0 | 0 |
| Jan 8–30 excluding Jan 15 | 7 | 11 | 4 | 0 | 0 |
| Jan 15 known-event day | 0 | 0 | 0 | 0 | 1 |
| Jan 31 (archive truncation) | 0 | 1 | 0 | 0 | 0 |

January 15 is the only day reaching four sites above the descriptive
threshold with common sign at the source-conditioned delays. There
are 79 tied maximum trials, none selected over another:

- 30 positive-count trials from origin labels 04:04–04:20 UTC
  (17 distinct labels), speed 301–312 m/s.
- 49 negative-count trials spanning 04:07–04:39 UTC
  (25 distinct labels), speed 295–317 m/s.

All maxima have available mask 95 (Guam, Honolulu, San Francisco,
Denton, Newark, Neumayer), with response mask 71 (Guam, Honolulu,
San Francisco, Neumayer), and JFK unavailable. The 04:28 UTC,
318 m/s grid point nearest the external nominal reference has
two positive and one negative responses (same available mask),
not the maximum. Do not shift the reference after looking at these
results. The presence of two signs and numerous tied origins/speeds
is evidence of phase ambiguity, not precise source timing or direction.
The scan is not a validation of the v1 strongest-rise fit.

The exact six-site support mask at the January 15 maximum appears in
18,749 trials that day. Only five other non-training dates have any
trials with that same mask: Jan 10 (13,450, maximum 0), Jan 11
(11,164, max 1), Jan 14 (6,384, max 1), Jan 18 (410, max 0),
Jan 24 (1,353, max 0). Trial exposure and meteorological state
differ; they are **not exchangeable null scans**. Thus the known
event day leading this exploratory month ranking is encouraging but
does not establish false-alarm probability or detection significance.
Days with possible repeat passages remain included, and the code
preserves every trial and signed, unshifted site trace. A validated
future experiment requires independent, context-matched full-search
blocks and an evaluation on previously unseen events/sites.
