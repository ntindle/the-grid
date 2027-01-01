# Overlapping earthquake and geomagnetic storm: QSPA two-band replay

The 12 May 2024 M6.4 offshore Chiapas earthquake occurred during recovery
from the May 10 geomagnetic storm. [USGS origin](https://earthquake.usgs.gov/fdsnws/event/1/query?eventid=us6000my20&format=geojson)
and [Kyoto provisional Dst](https://wdc.kugi.kyoto-u.ac.jp/dst_provisional/202405/index.html)
are external context. It is a known positive motion comparator, **not a
quiet control**. The [fixed protocol](../research/qspa-overlapping-earthquake.md)
was committed as `0cb0c8b2af2405ca7771043d2b06f1a20ef5853a` before
target amplitude evaluation. The earlier [storm-only result](gannon-qspa.md)
was already known. This is not a reproduction of the paper's Supplement S3.

## Reproduction and input verification

Use the command in the protocol and the pinned manifests
[storm](../../benchmarks/gannon-qspa.json) and
[earthquake](../../benchmarks/chiapas-qspa.json). In a fresh download all
16 MiniSEED inputs and 16 exact covering StationXML channel canonical
hashes matched. There were 342 storm and 359 earthquake records,
10,800 native 1 Hz samples per channel, 172,800 total. Every record
passed the existing strict 512-byte STEIM2/quality M/time correction
and clock flag checks. Max corresponding native label skew was 3 us
in each window, not an absolute clock accuracy claim. All raw counts and
both corrected traces remain in the output (including edge support).

Python 3.12.16 / ObsPy 1.5.2 / NumPy 2.6.0: 9,932,983-byte JSON
SHA-256 `f48c2fb0b20502458e3b7f45e6e9c0180ab0b170ba2c7362e302355534fd228a`,
identical in a second cache-only run. 72 regression tests, the synthetic
demo and CLI end-to-end fixture passed locally. No p-value is computed
for the historical waveform comparison.

## Selected fixed block summaries

Values are demeaned RMS in a fixed frequency band. For brevity the five
verticals are summarized by their minimum and maximum amplitudes in
nm/s (apparent velocity); the three magnetic axes by minimum and maximum
nT. Neither field is compared numerically to velocity as though units
were interchangeable. The JSON gives individual signed correlations and
values for every block. The model Pdiff/PP labels were frozen beforehand;
the later maximum is a descriptive observation, not an observed phase pick.

| UTC block start | Band; length | Apparent seismic nm/s | Magnetic nT | 00/10 RMS ratio | 00/10 signed r | Max abs seismic–magnetic r (15 pairs) |
|---|---|---:|---:|---:|---:|---:|
| May 10 17:00 (SC block) | storm; 30 min | 100.594–1463.225 | 54.490–75.981 | 2.180 | +0.916 | 0.202 |
| May 10 17:05 (SC block) | body; 5 min | 7.928–18.669 | 6.424–18.038 | 1.063 | +0.568 | 0.730 |
| May 12 11:45 | body; 5 min | 12.067–12.615 | 0.235–0.640 | 1.000 | +0.980 | 0.063 |
| May 12 11:50 (model Pdiff) | body; 5 min | 35.338–36.140 | 0.190–0.624 | 1.023 | +0.998 | 0.139 |
| May 12 11:55 (model PP) | body; 5 min | 84.049–84.891 | 0.295–0.659 | 1.010 | +0.999 | 0.115 |
| May 12 12:30 (max for all five verticals) | body; 5 min | 1464.037–1495.653 | 0.166–0.990 | 1.002 | +0.999975 | 0.044 |
| May 12 11:45 (model Pdiff and PP block) | storm; 30 min | 32.778–446.430 | 11.290–14.957 | 2.577 | +0.474 | 0.760 |
| May 12 13:15 (max for all eight in storm band) | storm; 30 min | 46.242–613.572 | 12.322–22.141 | 2.620 | +0.529 | 0.822 |

The body-band windows containing theoretical arrivals show increased
seismic RMS and closely matched signed waveforms across the five
verticals, with no analogous increase in the magnetic-axis RMS.
The largest later body-band RMS occurs at 12:30–12:35 UTC in all five
verticals; it remains visible rather than being suppressed by the
known-event window. Its phase and attribution are not established here.
In contrast, the lower-frequency band during the same earthquake window
continues to show larger and variable site-specific velocity ratios
and magnetic fluctuations. This tests discrimination of overlapping
signals, not subtraction of the disturbed period.

Across all 24 interior body-band blocks, 00/10 RMS ratios span
0.987–1.023 on May 12 vs 0.942–1.175 on May 10; pair correlations
span +0.980–+0.999975 vs +0.568–+0.990. Across all four storm-band
blocks the ratios span 2.009–2.620 on May 12 vs 1.577–2.180 on May 10,
with correlations +0.396–+0.713 vs +0.679–+0.916. These are descriptive
ranges, not sampling distributions. The May 12 maximum body-band
magnetic RMS occurs much later (13:10 or 13:40 depending on axis),
not in the seismic maximum block. The prior storm band results are
unchanged by the added band.

The results are consistent with common motion in the earthquake
body-wave band during disturbed geomagnetic conditions and a different
response in the storm band. They do not prove that all body-band
signals are earthquake waves, all storm-band signals are magnetic
coupling, or the two sensor types are independent. The 5-minute
blocks are not independent null trials, the frequency filters are
acausal, and the field-axis correlations do not replicate the paper's
horizontal-field derivative comparison. Independent geographically
separated calibrated records, physically appropriate phase/field
models and global false-alarm calibration remain open.
