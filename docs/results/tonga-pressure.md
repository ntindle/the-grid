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
averaging endpoints are not verified. No Neumayer amplitude inspection or
adapter yet; retain as a geographically distinct, independently sourced
held-out measurement family.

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
