# Earthquake during the Gannon storm: fixed two-band QSPA comparison

The 2024-05-12 M6.4 offshore Chiapas earthquake ([USGS us6000my20](https://earthquake.usgs.gov/earthquakes/eventpage/us6000my20/executive)) is a known positive ground-motion comparator from Díaz et al. ([paper](https://doi.org/10.1038/s41598-024-81079-6), [correction](https://pmc.ncbi.nlm.nih.gov/articles/PMC11836179/)). It occurs during storm recovery: [Kyoto provisional Dst](https://wdc.kugi.kyoto-u.ac.jp/dst_provisional/202405/index.html) near −100 nT. It is **not a quiet null**. Supplement S3 processing could not be retrieved, so this is a separate retrospective test, not an exact replication. Neither the earthquake origin nor published storm sudden commencement is an observed QSPA arrival.

Before inspecting target waveform amplitudes, fix the following:

- Exact eight QSPA channels and covering response epochs, same as the
  [storm protocol](qspa-storm-replay.md). May 12 [11:15,14:15) UTC
  and the existing May 10 [16:00,19:00) UTC archive. All inputs pinned
  in the two manifests. Keep full native counts, per-record timing flags,
  sample phases and both derived traces. Same-site dependence remains.
- Apply the original three-hour detrend, 600-s cosine edge taper, full
  complex native-unit response inversion and gain ratio guard in both
  windows. Use the same prescribed storm band (1–1.5–5–6 mHz) and a
  separate teleseismic body-wave comparison band (15–20–80–100 mHz,
  12.5–50 s unity support) with the same cosine transitions. The latter
  is an engineering band appropriate to 1 Hz broadband measurements,
  not selected by maximizing a target waveform or copied from S3.
- Report all nonoverlapping 30-minute interior blocks in the storm band
  and 5-minute interior blocks in the body band. Leave 30-minute edge
  support at each end visible, unscored. For each block: demeaned native
  RMS, signed zero-lag correlation across channels only for native label
  skew <=10 us, and fixed 00.LHZ/10.LHZ amplitude ratio. No optimized
  lag, polarity flip, peak-based window choice, or null calibration.
- Known source: USGS preferred origin 11:39:12.718 UTC, latitude
  14.4264°, longitude −92.4617°, depth 61.91 km. Theoretical spherical
  source-to-station distance 104.46521998° for QSPA latitude −89.9289°,
  longitude 144.4382° (StationXML). ObsPy 1.5.2 TauP iasp91 with
  surface receiver and phase list P, Pdiff, PKP, PKIKP, PP gives
  Pdiff 837.81849857 s (11:53:10.536499) and PP 1097.28247828 s
  (11:57:30.000478). Use these only as block annotations, not
  observed picks or precise arrival predictions; local model,
  elevation and source uncertainty not fit. Annotate the published
  storm commencement 17:05 UTC similarly. Keep every block even
  if it has no annotation. Acausal filtering may spread energy across
  labels; no statement about precursors or onset timing.
- Compare amplitude ratios and signed correlations descriptively in
  both windows and bands. Within-site velocity agreement or differing
  amplitude ratios can challenge a simple shared-motion explanation,
  but cannot identify a sensor coupling by themselves. The same
  processing across windows does not make them exchangeable controls.
  Distinct site and independent motion observations and a calibrated
  null remain needed.

Reproduction (use distinct raw directories; filenames repeat):

```sh
python -m grid.qspa_comparison benchmarks/gannon-qspa.json benchmarks/chiapas-qspa.json \
  /tmp/qspa-storm /tmp/qspa-quake --fetch > qspa-comparison.json
```
