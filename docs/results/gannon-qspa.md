# Antarctic QSPA response replay: May 10, 2024 magnetic storm

The [version 1 protocol](../research/qspa-storm-replay.md) was frozen in
`4a73af70e98b7929fa7643c9532549cd21f97b17` before computing target
amplitudes. The published storm and coupling study were already known;
this is not a blind recovery or a replication of the published estimator.

## Reproducibility and instrument response

```sh
python -m grid.qspa_replay benchmarks/gannon-qspa.json /tmp/qspa --fetch > /tmp/qspa.json
```

Eight EarthScope MiniSEED products and eight matching StationXML channel
records were freshly fetched and verified against the
[manifest's waveform and canonical channel SHA-256 pins](../../benchmarks/gannon-qspa.json).
The outer StationXML document can change creation time on retrieval; the
covering channel, including all four response stages, is pinned.
Two cache-only runs using Python 3.12.16, ObsPy 1.5.2 and NumPy 2.6.0
were byte-identical (2,853,919 bytes, SHA-256
`1aad3f94ef6972553305adcd4a770aee1368b861d4c0478059755be5f12b47de`).

All 342 physical records decoded, comprising 86,400 int32 samples,
10,800 per channel. Each record has timing quality 100, the clock-lock
flag set and zero data-quality flags. Native starts range from
16:00:00.069536 to 16:00:00.069539 UTC; the maximum corresponding
label difference across all records is 3 microseconds. No integer
sample gaps. These are **reported label consistency**, not a measurement
of absolute timing accuracy. Raw counts and their record-level support
remain in the local output; the first and last 30 min of filtered
data are preserved with the edge exclusion described in the protocol.

At 1–6 mHz the positive-weight full complex response magnitude for
00.LHZ spans approximately 0.260–1.676 billion counts/(m/s), versus
3.218 billion at the metadata sensitivity frequency 0.02 Hz.
For 10.LHZ the in-band range is 0.507–15.191 billion, versus 32.848
billion at 0.02 Hz. A scalar calibration would give a materially
different amplitude and ignore phase. The fluxgate gains vary only
slightly in the active band (41.923–41.942 billion counts/T). Do not
interpret equal raw counts or different scalar gains as a physical
amplitude comparison.

## Descriptive band-limited result

Demeaned RMS in the fixed four interior 30-minute blocks (nm/s for
response-corrected **apparent** seismic velocity; nT for the three
magnetometer axes). All eight channels belong to QSPA.

| UTC window | 00.LHZ (270 m) | 10.LHZ (254 m) | 60.LHZ (1 m) | 70.LHZ (146.3 m) | 80.LHZ (3 m) | 40.LF1 | 40.LF2 | 40.LFZ |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 16:30–17:00 | 292.97 | 150.27 | 39.18 | 345.37 | 25.91 | 11.87 | 24.05 | 14.68 |
| 17:00–17:30 | 1140.62 | 523.33 | 124.71 | 1463.22 | 100.59 | 54.49 | 75.98 | 58.30 |
| 17:30–18:00 | 510.10 | 323.52 | 32.05 | 635.16 | 42.40 | 35.20 | 43.45 | 24.66 |
| 18:00–18:30 | 338.92 | 205.54 | 43.33 | 377.43 | 33.67 | 27.94 | 33.93 | 12.27 |

The block containing the published sudden commencement near 17:05 UTC
([NOAA event report](https://repository.library.noaa.gov/view/noaa/68704))
has the highest RMS among these four blocks on **all eight channels**.
00.LHZ/10.LHZ RMS ratios are 1.95, 2.18, 1.58 and 1.65 across the
four blocks; corresponding signed zero-lag correlations are +0.783,
+0.916, +0.824 and +0.679.

In the 17:00–17:30 block the zero-lag correlations of
00.LHZ with the north/east/vertical magnetic axes are +0.003, -0.126
and +0.005. Across all five seismic channels and three magnetic axes
that block the largest absolute coefficient is about 0.202.
All correlation matrices and signed observations are retained in
the report; no lag or axis was selected to maximize agreement.

**Attribution limitation:** concurrent long-period energy and strong
co-located seismic similarity are not proof of a propagating ground
wave or direct instantaneous magnetic coupling. A single-axis
zero-lag magnetic-field correlation does not explain these traces
in the strongest block. Transfer phase, derivatives, multiaxis
coupling, actual motion, instrumental and common environmental
effects remain competing explanations. The published
[study](https://doi.org/10.1038/s41598-024-81079-6) reports a larger
amplitude difference for the deep sensors using its own analysis;
we have not duplicated its exact interval, processing or earthquake
comparator, so our ratios are not a contradiction or reproduction
of that numerical result.

The noncausal filter can carry energy across the nominal storm onset;
the 16:30 block is not a clean background. No significance or onset
precision is inferred. These eight channels cannot count as eight
independent sites. A later earthquake comparison with fixed response
processing, matched storm/no-storm blocks and independently archived
stations must precede physical attribution and full-search calibration.

A subsequent [overlapping earthquake comparison](chiapas-qspa.md) applies
the same storm-band estimator and a separate fixed body-wave band to
both windows, retaining the magnetic disturbance as context.

The [two-site Antarctic comparison](gannon-antarctic.md) extends
the frozen estimator to Scott Base, where the two co-located verticals
have opposite signed long-period waveforms but agreement in the body band.
