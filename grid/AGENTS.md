# Observational data and search

- Normalize source clocks explicitly before UTC alignment; point samples and
  time-integrated bins are not interchangeable. Preserve original bin support
  and exposure, mask invalid measurements (without deleting raw samples or masking unrelated
  channels), and fail on mislabeled cadence.
- Separate archive-index verification from retrieving and parsing real bytes.
  Pin exact analysis inputs by version and checksum. Do not check raw archive
  files into the repo by default.
- Include sensor/site dependencies in reports. GOES solar irradiance is
  environmental context for the GRB replay, not independent evidence of a
  gamma-ray burst. Multiple bands on one spacecraft share dependencies.
- A retrospective use of a published trigger time or sky position is not a
  blind reconstruction. Distinguish descriptive comparisons from a held-out
  full-search false-alarm calibration.
- Preserve coarse environmental covariates (Kp, Dst and GOES averages) at
  native support. Separate average QC from excluded-input and correction flags;
  a catalog event or missing report is not by itself a path-specific veto.

- Keep inclusive discovery separate from the strict calibrated finite-grid
  search. In a partial row, score only genuinely valid observations using
  their marginal covariance and fixed response; retain missing/flagged
  reasons, network dependencies and unscoreable times. Context labels must
  not alter context-blind scores or candidate membership. Do not treat
  changing-support scores as calibrated or a single receiver as corroboration.

- For ASOS Page 2 pressure, preserve source record numbers, original fields,
  duplicate labels and separate co-located sensor slots. Resolve identical
  observations only; conflicting or present-vs-missing duplicates stay
  ambiguous without losing their originals. Station agreement is a quality
  annotation, not an automatic veto. Minute averages are not point samples;
  reporting latency is not clock offset.

- For pressure-front timing, freeze the native-support contrast, physical
  envelope, phase ambiguity rules, and regional holdouts before examining
  target values. A known-source fit is not localization or a detection;
  preserve signed scores outside the envelope and unselected candidates.

- Pressure candidate extrema are generated independent of physical arrival
  annotations. Preserve all signed candidates, tied intervals and missing
  scores; mark first-rise proxies unresolved when coverage or baseline
  support is inadequate. A descriptive MAD threshold is not a p-value.

- Full-time pressure coincidence scans retain every origin/speed trial,
  availability masks and both signed response masks. Compare block maxima
  with exact support and trial exposure visible; do not equate equal-length
  days or duplicated rounded delays with exchangeable independent trials.

- For HILFO native-label contrast replay, resolve duplicates per channel and
  retain all source indices, exact support gaps and irregular label phases.
  Do not round a shifted training phase onto another day's clock. Use the
  fixed contrast and baseline in docs/research/hilfo-native-contrast.md;
  single-receiver channel scores and catalog annotations do not establish
  independent detection or false-alarm calibration.

- RIPE Atlas is sparse infrastructure context: keep measurement, storage and
  traceroute end timestamps distinct, preserve duplicate/out-of-order sources,
  and distinguish explicit packet timeout from no returned record. Report
  target/hop equivalence groups, never raw endpoint addresses or prefixes.
  Network effects share dependencies and are not physical arrival picks.

- For QSPA response comparisons, preserve record-level native phases and QC;
  never filter across unqualified gaps or use a single secular sensitivity
  scalar as a long-period transfer function. Calibrated apparent seismic
  velocity and co-located magnetic field may reflect common coupling, not
  independent spatial detection. Acausal filters cannot establish onset.
- For overlapping known-event QSPA comparisons, freeze separate physical
  frequency bands and model-arrival annotations before inspecting amplitudes;
  retain every supported block and the co-occurring magnetic context.
  Theoretical phase predictions are not observed picks or a quiet null.
- Cross-site response comparisons require exact channel-specific units,
  orientation and stage contracts. Normalize calibrated units explicitly;
  native-label skew gates each pair, not unrelated channels. Polynomial
  pressure response requires declared valid support; keep raw points
  even when physical conversion is unqualified.
