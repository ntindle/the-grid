# Full-time fixed-source pressure coincidence comparison

This engineering experiment follows the [multi-phase catalog](tonga-pressure-catalog.md).
The source is fixed to the known Tonga volcano, not localized from the data.
The comparison extends the interval to every minute of January 2022 UTC.
The six-day event catalog has already been inspected: this is retrospective
method development, not a preregistered blind detection.

For each site, retain the same native-support ten-minute contrast (site
median across genuinely valid co-located slots) and fit a fixed descriptive
median and MAD to January 1–7 UTC, requiring the entire contrast support
inside that training interval and at least 60 scores. Standardize by
1.4826 MAD, leaving absent or zero-scale scores undefined. This is
a training interval, not a certified null; its scan outputs remain visible
and explicitly in-sample.

For every origin-minute label from January 1 through January 31 and
every integer speed 295–335 m/s, use the shortest spherical path distance
from the known Tonga coordinates and round d/v to the nearest minute
(half-up). Each trial samples exactly one archived contrast label per
site, with no interpolation or peak search around it. Count positive
standardized responses at least +4 and negative at most −4 separately;
the trial's descriptive same-sign concurrence count is their maximum.
Preserve bitmasks of available sites and both response signs, including
all missing and one-site trials. Never count co-located slots as separate
sites, never count an absent score as zero, and do not call the count a
probability. Newark and JFK are distinct sites but share regional weather,
and the ASOS sites share network and processing dependencies; no spatial
or statistical independence is asserted. The fixed source only tests compatibility with one physical
family; the unshifted site traces remain available.

For each UTC origin day, summarize the maximum across the **whole**
origin/speed grid and separately across each exact available-site mask.
Record the trial exposure and number of ties, keeping every trial in
the output. Identical rounded shift vectors are not independent trials.
All days, including training, known events, possible repeat passages and
archive-boundary gaps, are searched; annotate the training overlap and
truncated archive end. Compare full-day maxima descriptively, not with
unqualified empirical p-values. Exchangeability requires independent
controls with matched coverage and relevant physical/environmental regime,
and comparable opportunity for the full search; identical day length alone
is insufficient. No cross-day rank is a validated false-alarm probability.

Archive bytes are pinned and kept in the cache; each site's explicit
minute arrays preserve original native pressure slots, source line
references, signed contrasts and unavailable scores. Output bitmask
arrays are indexed by speed then origin-minute; site identity is given
by model.site_order, with bit zero corresponding to the first site.
A zero available mask means unscoreable, not measured no anomaly.

```sh
python -m grid.tonga_coincidence benchmarks/tonga-asos.json .grid-cache/asos --fetch > tonga-coincidence.json
```
