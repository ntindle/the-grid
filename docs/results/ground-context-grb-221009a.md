# Environmental context for the GRB 221009A ground comparison

This audit evaluates environmental coverage and comparability without scoring
VLF amplitudes. Its inputs are not independent positive burst channels.
Replay from the repository root:

```sh
pip install -e '.[archives]'
python -m grid.ground_context benchmarks/ground-context-grb-221009a.json /tmp/grid-context --fetch
```

The manifest pins 12 NOAA GOES-16 XRS science daily files (version 2-2-2),
12 NOAA SWPC daily edited event reports, the GFZ definitive 2022 Kp WDC file,
and the Kyoto provisional October 2022 Dst table by SHA-256 and size.
The Kyoto table is provisional, not the future definitive revision.
Sources retain native time support:

- GOES XRS-B records label the start of one-minute averages; [NOAA archive](https://data.ngdc.noaa.gov/platforms/solar-space-observing-satellites/goes/goes16/l2/data/xrsf-l2-avg1m_science/2022/10/).
- [GFZ Kp format](https://kp.gfz.de/app/format/wdc_fmt.txt) gives fixed-width
  Kp codes in tenths over three-hour UT intervals and daily Ap. Dataset:
  Matzka et al. (2021), [10.5880/Kp.0001](https://doi.org/10.5880/Kp.0001),
  CC BY 4.0; methods: [10.1029/2020SW002641](https://doi.org/10.1029/2020SW002641).
- [Kyoto provisional Dst](https://wdc.kugi.kyoto-u.ac.jp/dst_provisional/202210/index.html)
  headings 13/14/15 describe hourly means spanning 12–13, 13–14, 14–15 UTC;
  see [WDC formats](https://wdc.kugi.kyoto-u.ac.jp/hapi/formats).
- [SWPC edited events](https://www.ngdc.noaa.gov/stp/space-weather/swpc-products/daily_reports/solar_event_reports/2022/10/)
  are reported event times, not flux measurements or labels of VLF contamination.
  The audit retains timing qualifiers and uncertain bounds; a reported start/end
  at a window boundary is reported separately rather than silently assumed quiet.

## Results

All twelve dates have 120 finite, primary-quality-zero XRS-B flux values over
[12:30, 14:30) UTC. Each average uses 59 or 60 contributing observations.
The excluded-input flag 2 identifies particle spikes in inputs omitted from
some averages; it is distinct from primary average QC. The separate electron
correction flag is 0 or 40 in these windows; 40 flags significant corrections
for A and A2, not B (bit 16). Neither those flags nor the absence of a reported
flare establishes a quiet VLF background. The output retains the quality,
sample-count, exclusion and correction histograms independently.

| Oct 2022 | Kp ×10, 09–12 / 12–15 | Ap day | Dst nT, three overlapping hours | XRS-B median (10⁻⁶ W/m²) | SWPC overlap by type |
|---|---:|---:|---|---:|---|
| 2 | 20 / 23 | 12 | −12, −13, −13 | 3.429 | FLA, RBR, XRA, RSP |
| 6 | 23 / 30 | 16 | −22, −28, −27 | 0.887 | RSP |
| 8 | 17 / 27 | 11 | −17, −11, −10 | 0.857 | FLA, RSP |
| **9 (event)** | 30 / 37 | 23 | −29, −32, −33 | 1.331 | FLA, XRA |
| 10 | 30 / 10 | 9 | −11, −14, −16 | 0.816 | RSP |
| 11 | 3 / 10 | 6 | −6, −9, −6 | 0.808 | XRA, RSP |
| 14 (reserved) | 40 / 43 | 16 | −33, −33, −39 | 1.255 | none reported |
| 16 | 37 / 40 | 15 | −7, −16, −11 | 1.191 | XRA starts at 14:30 boundary |
| 22 | 37 / 37 | 24 | −28, −43, −49 | 0.375 | none reported |
| 23 | 10 / 17 | 15 | −13, −13, −8 | 0.299 | none reported |
| 29 | 47 / 40 | 25 | −29, −26, −27 | 0.613 | RSP, RNS |
| 30 | 27 / 23 | 10 | −11, −12, −14 | 0.584 | XRA, RSP |

FLA denotes optical flare, XRA X-ray event, RSP swept-frequency radio event,
RBR fixed-frequency radio burst, RNS radio noise storm. The Oct 9 catalog
includes an optical FLA at 13:12–13:17 UTC without a matching catalog XRA
in that interval, plus the later C3.9 XRA starting 14:10 UTC. This is a
confounder to evaluate, not attribution of the VLF transient.

The initial comparison roster did not cover the event's depressed hourly Dst.
Oct 22 matches the during-window Kp and has no reported SWPC overlap, but has
a different Dst trend and a lower solar flux. Oct 6 and 29 provide closer
Dst context, but reported radio events overlap the window. Oct 14 resembles
the event in Dst and solar flux but was selected from an external comparison
and remains reserved. These are not exchangeable control blocks. Kp and Dst
are broad context, not path-specific observations, and must not be
interpolated to five-second radio sample labels.

The [HILFO coverage audit](hilfo-grb-221009a.md) verifies all twelve dates.
Matching also requires path illumination, transmitter and receiver health,
fixed preprocessing and sufficient independently held-out windows. The
audit does not apply a post hoc solar veto, qualify a negative, estimate
false-alarm probability, or reconstruct direction.
