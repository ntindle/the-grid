# Observational data and search

- Normalize source clocks explicitly before UTC alignment; point samples and
  time-integrated bins are not interchangeable. Preserve original bin support
  and exposure, mask catalogued bad intervals, and fail on mislabeled cadence.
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
