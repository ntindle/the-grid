# QSPA Gannon storm response comparison, version 1

Díaz et al. ([paper](https://doi.org/10.1038/s41598-024-81079-6),
[correction](https://pmc.ncbi.nlm.nih.gov/articles/PMC11836179/)) report
magnetically consistent long-period signals on co-located seismometers in
Antarctica during the May 10, 2024 storm. Their result motivates, but is
not equivalent to, this retrospective replay. The exact channels,
metadata and coverage were verified without evaluating their amplitudes.
The published event and spectral band are known in advance.

- Pin the 16:00–19:00 UTC EarthScope MiniSEED bytes and exact covering
  StationXML channel canonical hashes. Retain individual 512-byte
  records, source indexes, raw counts, timing and QC. Verify 1 Hz,
  int32 STEIM2, 10,800 samples, no integer-sample gaps, and record start
  residuals within 10 microseconds of the initial phase. If unsupported
  QC or a gap occurs, fail the contiguous-filter replay explicitly,
  retaining the source bytes. Clock-lock flags and record continuity do
  not prove absolute timing accuracy.
- Remove a least-squares line over the full 3 h segment, then apply
  cosine taper over 600 samples at each edge. On the real FFT grid
  (1 Hz, 10,800 samples), use the entire four-stage complex response
  in native units (`DEF`, m/s or T), not the sensitivity scalar at
  0.02 Hz. Invert only where the frequency-domain cosine band weight
  is positive (rises 1–1.5 mHz, unity 1.5–5 mHz, falls 5–6 mHz);
  elsewhere zero. Require finite positive active gains and gain
  ratio <= 10^6 as a numerical guard, not response uncertainty.
  No water-level, phase fitting or data-dependent band choice.
- Preserve the full derived trace with the first and last 30 min
  designated edge support, not used as scores. For every consecutive
  30 min interior block report demeaned RMS in native units and
  correlation of corresponding sample indices at zero lag. Preserve
  actual per-record phases; compare indices only if all corresponding
  native labels differ <=10 microseconds, otherwise correlation unavailable.
  This is an engineering label consistency tolerance, not a clock
  accuracy claim or interpolation. The blocks cover 16:30–18:30;
  the published storm sudden commencement near 17:05 UTC lies in the
  second block. Filtering is acausal and finite-record; the pre-SC block
  is not a quiet baseline or evidence for a precursor.
- Five vertical seismometer channels and three magnetometer axes
  share a single site, common timebase and possible coupling. A response
  correction gives apparent velocity, not proof of ground motion. Report
  all blocks, channels and signs; no selected best-lag peak, calibrated
  null, direction, independent network detection or significance.
  A later earthquake or separately held-out site is needed to check
  competing explanations.
