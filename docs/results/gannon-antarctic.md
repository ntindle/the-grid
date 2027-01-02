# Gannon storm: geographically separate QSPA and Scott Base replay

The [two-site protocol](../research/antarctic-two-site-storm.md) was
committed as `9ffb4c3befc8a05cbd83d3db3e599586355aae06` before
examining Scott Base amplitudes. QSPA's [storm](gannon-qspa.md) and
[earthquake comparator](chiapas-qspa.md) were already known. The
sites are about 1,350 km apart (WGS84 station coordinates:
QSPA −89.9289°, 144.4382°; SBA −77.8492°, 166.7572°). They are
geographically distinct, but both are IU stations; this is not
two independent archive networks or a blind test.

## Verified observations and reproduction

Use the command and exact two manifests in the protocol. Fresh GETs
of all 15 waveform files matched their byte pins; all 15 covering
channel response hashes matched. All 565 physical MiniSEED records
(342 QSPA, 223 SBA) passed format, timing and QC checks, preserving
162,000 raw samples (10,800 per channel). For the 13 linear-response
channels, maximum pairwise corresponding label skew was 3 us, not
proof of absolute clock accuracy. Native subsecond pressure phases
at SBA 30 and 31 were approximately 0.666680 and 0.971001 s,
whereas field and seismic labels were near 0.069538 s.

SBA response native units and stages differ from QSPA. All numerical
evalresp/sensitivity ratios at reference frequency agreed within
approximately 1.2 parts per million of unity, including SBA's nT
response (the documented ObsPy undefined-unit warning remains).
This verifies the numerical unit scale, not physical transfer
uncertainty. Apply nT-to-T only to corrected SBA magnetic traces;
SBA LF1 is east, LF2 north, opposite QSPA's suffixes. Both vertical
seismometer channels at SBA have declared dip −90°.

The 30.LDO pressure polynomial has no nonempty declared valid range:
all 10,800 raw values retained, none qualified in Pa. 31.LDO's
point conversion yields 10,800 values within its declared pressure
range, 98,612.859–98,718.371 Pa. No pressure band/correlation score
or attribution is made. Neither one is dropped from the report.

Python 3.12.16 / ObsPy 1.5.2 / NumPy 2.6.0: 8,516,018-byte JSON
SHA-256 `a83d8525f4d5e4f0fcf10f1c2c42a7ae161ab5627c1d004667de96ac106f3043`;
a cache-only rerun was byte-identical. 75 local tests, synthetic demo
and end-to-end CLI passed. The JSON contains every raw count, both
complete corrected traces for linear-response channels, pressure
point estimates/nulls, and all 28 interior blocks with all pairwise
correlations and native timing checks. No historical p-value.

## All four storm-band blocks

RMS values are demeaned; seismometer apparent velocity in nm/s,
magnetic field in nT. For clarity SBA axes are shown in local
geographic north/east/up order (LF2/LF1/LFZ). These are not a
common Earth-fixed vector frame.

| UTC block start | QSPA 00 / 10 nm/s | SBA 00 / 10 nm/s | SBA N / E / U nT | QSPA 00/10 signed r | SBA 00/10 signed r |
|---|---:|---:|---:|---:|---:|
| 16:30 | 292.972 / 150.266 | 211.272 / 282.056 | 31.837 / 19.436 / 13.609 | +0.783 | −0.951 |
| 17:00 (SC) | 1140.623 / 523.327 | 561.031 / 640.187 | 73.042 / 62.411 / 31.079 | +0.916 | −0.947 |
| 17:30 | 510.102 / 323.517 | 538.779 / 650.129 | 41.287 / 46.500 / 26.337 | +0.824 | −0.973 |
| 18:00 | 338.916 / 205.537 | 163.621 / 177.526 | 30.550 / 17.369 / 9.444 | +0.679 | −0.943 |

All eight QSPA channels and four of five SBA linear-response channels
have their largest storm-band block RMS at 17:00–17:30 containing the
published SC; SBA 10 peaks in the next block. All three SBA magnetic
axes therefore provide a separate-site observation of concurrent
field fluctuations. This is coincident energy, not a precise onset or
a measured propagation delay. Cross-site local-axis signed
correlations for 16:30, 17:00, 17:30, 18:00 respectively are
N +0.212/+0.261/+0.572/+0.089, E +0.418/+0.267/+0.320/+0.100,
U +0.183/−0.227/−0.049/−0.237. Largest absolute cross-site
seismometer correlations across the ten pairs are
0.484/0.504/0.388/0.242 respectively. No common vector-frame fit.

## A frequency-dependent sign reversal at Scott Base

The two nominally up-oriented SBA verticals are strongly opposed
in the long-period band in **every** fixed block (signed r
−0.973 to −0.943, RMS ratio 00/10 0.749–0.922). In the body band
across all 24 fixed 5-min blocks they are positively correlated
(+0.878 to +0.999, RMS ratio 0.856–1.221). Both have their largest
body-band RMS at 18:20–18:25 (15.757 and 15.826 nm/s); this is
not the SC block. At 17:05–17:10 the body-band pair is +0.878,
12.930 and 10.589 nm/s, not the opposite signs of the storm band.
The strongest body-band field blocks are not simultaneous across
all SBA axes. No later feature is discarded just because it is not
the known SC.

The band-dependent polarity difference is inconsistent with a simple
frequency-independent shared vertical trace or constant sign inversion.
It is consistent with the instrument-specific responses to storm
perturbations discussed by [Díaz (2024)](https://doi.org/10.1038/s41598-024-81079-6)
and [Díaz (2025)](https://doi.org/10.5194/egusphere-egu25-6076).
It does not establish a magnetic coupling mechanism, exclude
site-specific actual ground motion or response/orientation error, or
establish that the body band is pure motion. At SBA the maximum
absolute same-site seismic/field correlation across six pairs
in the long band is only 0.297/0.357/0.397/0.272 across the four
blocks. The test does not reproduce a horizontal-field derivative
model. A separate known earthquake at SBA, independently operated
magnetic observatories, and a fixed vector/phase model are useful
follow-ups; the independent 1 s Talos Dome measurements in
[Santarelli et al.](https://doi.org/10.1029/2025JA035031) are a
literature lead, not yet a verified GRID archive.

The comparison preserves opposite-polarity and off-SC signals.
No sign flip was applied to improve agreement. Neither same-site
nor cross-site concurrent response is a calibrated independent
detection, and no direction or false-alarm rate is claimed.
