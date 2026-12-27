# Multi-phase Tonga pressure catalog (v2)

The v1 strongest-rise constant-speed fit [failed regional validation](../results/tonga-pressure.md#fixed-source-first-pass-pressure-front-experiment).
Do not tune that fit against its revealed holdouts. As a separately frozen
experiment, run one common phase-proxy catalog on the ASOS records and the
independently published [AWI Neumayer station pressure](https://doi.org/10.1594/PANGAEA.947093).
Neumayer's waveforms have not been used to design this rule; published
regional event information is already known, so this is not blind recovery.

Process every native minute from January 14 00:00 through January 20 00:00
UTC (half-open), including all known and possible repeat passages. Use the
v1 adjacent five-label contrast per complete sensor slot, converted to hPa
(ASOS conventional inHg; AWI already hPa), and site median. AWI's two
identically named fields are distinguished by ordered device metadata.
Keep all original observations/fields and explicit missing labels. Do not
interpolate, average across gaps or infer subminute support endpoints.
AWI has publication-level QC and unavailable rejected subreads.

Catalog every strictly positive local maximum and strictly negative local
minimum of the site contrast; contiguous equal-value plateaus are one
candidate with beginning and end labels. Both adjacent neighboring
scores must exist and be strictly smaller/larger; missing edges remain
in the trace without inventing a local extremum. Candidate membership
is independent of any source model or environmental annotation.
Compute descriptive median and MAD of all score labels whose ten-minute
support lies within January 14 UTC, requiring at least 60 such labels.
Flag absolute deviation of at least 4 times 1.4826 MAD (no p-value).
If MAD is zero or support inadequate, leave the tag and deviation
undefined. January 14 is not a certified matched or exchangeable null.

Using site coordinates and R=6371 km, annotate every candidate with
overlap with the four broad path envelopes from v1 (shortest arc d,
C-d, C+d, 2C-d), and residual range to a separately fixed *published reference*
04:28 UTC and 318.2 m/s ([Wright et al. 2022](https://doi.org/10.1038/s41586-022-05012-5)).
This is not fitted to our archive. For a descriptive first-pass comparison,
report the earliest positive elevated maximum/plateau wholly inside the
first broad envelope with robust z >= 4. Never pick the peak nearest a
prediction. Incomplete score coverage marks the proxy unresolved; zero
MAD or no qualifying rise also stays unresolved. All other candidates,
including weak, after/before predicted passage, weather, and repeated
features, remain in the report. This revision tests a reproducible
early-rise diagnostic, not a common-phase identification or localization.
Do not interpret correspondence as significance without full-search
empirical calibration on qualified controls.

```sh
python -m grid.tonga_catalog benchmarks/tonga-asos.json .grid-cache/asos --fetch > tonga-catalog.json
```
