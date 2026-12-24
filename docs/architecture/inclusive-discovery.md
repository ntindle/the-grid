# Inclusive discovery on exact UTC grids

The discovery goal is to recover potentially missed physical events across all
usable observations, not just quiet windows or complete sensor matrices. A
known event, weather disturbance or solar flare is descriptive context and
a possible explanation, not a reason to suppress a coincident candidate.
Invalid measurements must remain distinguishable from missing measurements
and cannot supply evidentiary weight.

## Interfaces

The existing `grid.search.search` and `python -m grid.cli` paths remain strict:
they require finite aligned observations and matched-size null blocks. Their
calibration is conditional on exchangeability. They are not implicitly changed
by the inclusive API.

`grid.discovery.discover` is an additive, descriptive exact-grid search. It
accepts immutable point-sample `grid.observations.Series` inputs spanning
an explicit earlier training interval and a disjoint target interval.
All times are POSIX UTC integer nanoseconds, with half-open windows.
For example, after a source-specific adapter has produced normalized point
samples with calibrated units and quality flags:

```python
from grid.discovery import discover

report = discover(
    streams,  # distinct channels in fixed order; their metadata identifies sources
    training_start_ns=training_start,
    training_stop_ns=training_stop,
    start_ns=target_start,
    stop_ns=target_stop,
    step_ns=cadence_ns,
    templates={"positive": [1, 1], "negative": [-1, -1]},
    contexts={known_event_time_ns: ["known event overlaps"]},
)
```

This illustrative call assumes two compatible channels and exact-grid labels.
The existing alignment contract rejects off-grid times. Do not force jittery
samples or integrated bins into this interface without a documented,
source-specific time/support transformation. Pin the original inputs and
transformation parameters outside the scan, and keep their immutable raw
bytes. The `source` field should identify that provenance; `source_row` is
the zero-based index in the supplied normalized Series, not an assumed
original archive file line. The API does not reinterpret source-specific
quality reasons beyond the Boolean validity contract.

## Scoring and output

The model is fitted on a fully observed, explicitly supplied background
interval; the caller must choose independent and representative training.
Partial/missing training data are rejected rather than interpolated, used
to guess correlation, or silently dropped. For each target row, let
\(I\) be the set of valid channels. Using standardized observations and a
fixed response in standardized units, the local score is

\[
S_I=\frac{a_I^\mathsf{T} C_{II}^{-1} z_I}
         {\sqrt{a_I^\mathsf{T} C_{II}^{-1} a_I}}.
\]

Here the principal covariance submatrix \(C_{II}\) is used, not the
corresponding submatrix of the full precision matrix. If all observations
are invalid/absent, or the restricted template has no nonzero response,
there is no score. A valid channel with zero modeled response may still
contribute covariance information.

The report contains every requested UTC row and every template, with
local score or null, explicit status, valid and response-supporting channel
and network labels, and each observation's status, normalized source row,
and raw value (nonfinite invalid values serialized as explicit strings).
Source, units, network and channel metadata and model parameters accompany
the report. A network label does not by itself establish independence.
A missing observation has no source row. An empty context list means no
annotation supplied, not verified quiet conditions. Context labels cannot
affect either measurement eligibility or the context-blind score. No
threshold, peak removal or catalog-event veto is applied; multiple rises
in one window remain available for investigation. The output is a scan
evidence catalog, not classified events.

## Calibration limitations

The inclusive scores are explicitly **uncalibrated**. `global_p` is null.
Rows with different support and templates cannot automatically be compared
as equally significant. Before making false-alarm or localization claims,
freeze the full search and repeat it on exchangeable null realizations
with relevant support/exposure, temporal and cross-instrument dependence,
and environmental context; include adaptive choices and template trials.
Context-conditioned models or residual comparisons may be used separately
if justified, but cannot erase the context-blind results. A single valid
instrument provides a candidate for follow-up, not independent corroboration.
The regression tests are synthetic engineering tests, not real-event
recoveries.
