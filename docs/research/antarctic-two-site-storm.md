# QSPA and Scott Base two-site magnetic storm comparison

Extend the [single-site storm replay](qspa-storm-replay.md) and
[overlapping earthquake comparator](qspa-overlapping-earthquake.md)
with the geographically distinct Scott Base (IU.SBA) site. The
[EarthScope metadata](https://ngf.earthscope.org/mda/IU/SBA/) identifies
two vertical seismometers, three fluxgate axes and two pressure
transducers during the 2024 storm. QSPA results are known; Scott Base
waveform header coverage and response metadata were checked before
inspecting target amplitudes. Neither site is an exchangeable negative
control, and both depend on the IU archive/network.

Fixed before Scott Base amplitude evaluation:

- Use identical [16:00,19:00) UTC May 10, 2024 native 1 Hz windows.
  Verify exact MiniSEED byte and StationXML channel-epoch hashes in
  [QSPA](../../benchmarks/gannon-qspa.json) and
  [SBA](../../benchmarks/gannon-sba.json) manifests. Use existing strict
  physical-record format/QC and continuity checks; preserve original
  counts, record offsets, flags and native phases.
- Use full complex evalresp DEF per exact instrument. QSPA contract
  unchanged (4 stages; m/s or T); SBA verticals 3 stages m/s,
  fluxgate axes 2 stages nT. Verify separately that magnitude at the
  sensitivity frequency is within 5% of the declared sensitivity
  (numerical unit check, not accuracy or a scalar calibration).
  ObsPy warns nT is undefined to evalresp; the evaluated native
  gain agrees with counts/nT at the reference frequency and DEF
  performs no integration/differentiation. Convert resulting nT traces
  to T *after* inversion, not before. Require the exact declared
  orientation per channel: QSPA LF1 north, LF2 east; SBA LF1 east,
  LF2 north; LFZ up, LHZ up. Geographic axes are local frames at
  different locations, not a common vector basis. Do not equate
  matching channel suffixes or infer propagation from a signed
  correlation.
- Use existing identical detrend, taper, storm frequency band
  (1–1.5–5–6 mHz), body-wave band (15–20–80–100 mHz), full response
  inversion and stability check. Preserve both complete traces;
  report all four interior 30-min storm and 24 interior 5-min body
  blocks. Report every calibrated channel's demeaned RMS in SI and
  every pair's corresponding native-label max skew and signed
  zero-lag correlation, only if that pair agrees to <=10 us and
  neither trace is constant. No global mask, phase snapping,
  interpolation, fitted delay, best-lag search or local-p correction.
  Annotate published 17:05 SC but do not change membership. Acausal
  filtering precludes onset claims.
- Preserve both SBA pressure raw channels and native subsecond labels,
  separately from linear frequency response. [FDSN StationXML
  InstrumentPolynomial](https://docs.fdsn.org/projects/stationxml/en/latest/reference.html#instrumentpolynomial)
  describes physical input as a polynomial of digital output. Verify
  the pinned linear coefficients and Pa/counts units, and give
  point values only where within a nonempty declared approximation
  range. 30.LDO coefficients 0 and .1, declared range [0,0] (no
  demonstrated valid range; all raw points kept and Pa slots null);
  31.LDO 80000 and .007362, [80000,110000] Pa. Preserve unsupported
  points, no extrapolation. Neither pressure channel is a calibrated
  frequency-response comparison or an automatic veto. Their native
  phases differ substantially from the seismic/field labels.

All blocks and channels remain visible. The intended comparison asks
whether coincident long-band activity extends beyond one site and
whether relative seismometer amplitudes and waveforms are site-specific.
Within-site correlations, cross-site correlations, a common global
disturbance and archive dependence do not establish independent
physical detections, a direction, source identification, or calibrated
false-alarm probabilities.

Reproduction:

```sh
python -m grid.antarctic_replay benchmarks/gannon-qspa.json benchmarks/gannon-sba.json \
  /tmp/qspa /tmp/sba --fetch > antarctic-storm.json
```
