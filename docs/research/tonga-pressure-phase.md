# Fixed-source first-pass pressure phase protocol (v1)

This retrospective benchmark asks whether a **common pressure-front proxy** in
native one-minute station pressure is compatible with a fixed volcanic source.
It does not search for an unknown source, prove a physical phase association,
or measure false alarms. The protocol is defined before inspecting target
pressure amplitudes. The externally known eruption site and broad atmospheric
onset range are inputs, not fitted seismic-origin measurements.

Use the pinned [ASOS manifest](../../benchmarks/tonga-asos.json).
Compute shortest spherical arc distance from its approximate eruption and
station coordinates (R = 6371 km). The inclusive label envelope runs from
04:13 UTC + d/335 m/s rounded down to a minute to 04:30 UTC + d/295 m/s
rounded up. Extend each envelope by 65 minutes on both sides to allow
context and a five-minute contrast on each side. All minute labels, raw
source rows, quality and sensor agreement are retained. No time-label shift,
interpolation, pressure correction or undocumented subminute timing is used.

At each label t, independently for each ASOS sensor slot, subtract the
mean of five consecutive numeric minute labels [t-5 min,t) from the five
[t,t+5 min). Any absent, invalid or ambiguous input makes that slot's
contrast unavailable for that label only. The site contrast is the median
of the available slot contrasts; record all three separately, including
single-slot support. They represent one geographic site, not three independent
observations. A contrast measures a rise across a ten-minute support, not
the arrival of the first molecule or an instantaneous measurement.
The full signed contrast trace (including outside the envelope) is retained.

For comparison with the physical first-passage model only, take the largest
positive site contrast inside the predeclared envelope. Do not assign a
unique phase if any envelope label lacks a site score, if maxima tie, if
a competitor at least ten minutes from the maximum reaches 90% of it,
or if the maximum occurs at the envelope boundary. The 90% and ten-minute
rules are fixed ambiguity heuristics, not statistical thresholds. Record
all ties/competitors and scores even when a phase is not selected. No
amplitude threshold constitutes detection; noise can produce a unique proxy.
Changing sensor support can affect the contrast and must remain visible.

Only Guam, Honolulu and San Francisco can determine the common model.
If each has a unique proxy, fit a common onset and speed by least squares
on the three label times, with speed scanned in 1 m/s steps from 295–335
and onset constrained to 04:13–04:30 UTC. Report fit residuals and boundary
status. Newark, Denton and JFK use exactly the same predefined selection
rule and do not affect fitting. Compare their selected phases with the
fixed prediction; absent/ambiguous proxies remain explicitly unresolved.
No tuning against holdout values. Neumayer remains reserved for an independently
archived pressure family, using the same physical support rule after adapter
qualification. A fit is compatible only in a descriptive timing sense:
clock phase, atmospheric winds, dispersion, local weather, quantization,
and local overlapping disturbances all contribute uncertainty. No significance
or confidence interval follows. Additional repeat passages and outside-band
features remain discoverable; this protocol is not a full search or a veto.
Adjacent-day windows can contain later passages and are not exchangeable nulls.

```sh
python -m grid.tonga_phase benchmarks/tonga-asos.json .grid-cache/asos --fetch > tonga-phase.json
```

See the [archive replay](../results/tonga-pressure.md) for actual data provenance.
