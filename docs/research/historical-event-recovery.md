# Historical event recovery

## Research objective

Demonstrate that existing historical archives can function collectively as a distributed observatory by recovering independently established physical events from measurements not originally collected to detect them. Work backwards from known events to discover useful observables, then test whether those observables recover unseen events without access to their labels.

## Benchmark families

| Event | Reference evidence | Candidate secondary channels |
|---|---|---|
| GRB 221009A (2022-10-09) | Gamma-ray catalogs | Ionosphere, VLF, GNSS, radio and radiation |
| GRB 2004-12-27 magnetar giant flare | Gamma-ray catalogs | Ionosphere and radio propagation |
| Solar flares and geomagnetic storms, including May 2024 | Solar and geomagnetic catalogs | GNSS, clocks, radio, grid and internet measurements |
| Hunga Tonga eruption (2022-01-15) | Volcanic and seismic catalogs | Pressure, infrasound, ionosphere and ocean sensors |
| Chelyabinsk meteor (2013-02-15) | Meteor and infrasound catalogs | Optical, seismic, pressure and radar archives |
| Major earthquakes | Independent seismic catalogs | GNSS, pressure, fiber and infrastructure telemetry |
| GW150914 (2015-09-14) | Gravitational-wave catalog | Calibrated gravitational-wave channels; unrelated infrastructure as negative controls |

These are candidate benchmarks, not claims that every listed channel responds. The 2004 event is a magnetar giant flare, not a conventional cosmological GRB.

## Archive-first discovery

Prioritize retained historical observations with reproducible access over hypothetical proprietary telemetry. Candidate archives include PingER, CAIDA Skitter and Ark, RIPE Atlas ping/traceroute/NTP, RouteViews, RIPE RIS, NOAA radar and weather, IGS, Landsat, GOES, geomagnetic archives, OpenSky, seismic archives, CERN Open Data, GWOSC, AAVSO, GDELT and Common Crawl. Verify actual coverage, raw data availability, licensing, cadence and completeness individually. Internet latency is primarily a network observable, not a precision spacetime detector. The [Tonga RIPE Atlas archive qualification](../monitors/ripe-atlas.md) distinguishes recorded packet timeouts from absent measurements.

## Experimental protocol

1. Establish independent event truth, time/location uncertainties and physically plausible response windows.
2. Inventory archive coverage and quality without selecting channels solely because they show a target anomaly.
3. Separate exploratory event-conditioned analysis from confirmatory evaluation. Use discovery events to learn responses; freeze source selection, preprocessing, models, thresholds and search space before evaluating held-out events.
4. Include matched quiet windows, terrestrial confounders, unrelated event classes, synthetic injections and dependency-preserving nulls. Account for all adaptive choices and trials.
5. Run timestamp-blind searches on held-out windows, then reveal reference labels. Preserve all usable observations and overlapping event candidates; qualify controls for calibration without restricting discovery to quiet conditions. Attribute and validate separately from discovery. Compare single-channel, conventional multi-instrument and expanded cross-domain baselines.
6. Report detection efficiency, false alarms per unit time, timing and localization errors where resolvable, uncertainty, incremental contribution of each source family, coverage and negative results.
7. Publish reproducible code, source manifests, checksums, configurations, permitted data or retrieval scripts and machine-readable results. Enable independent researchers to rerun the benchmark.

## Acceptance criteria

A successful benchmark demonstrates reproducible recovery of independently labeled held-out events at a declared false-alarm rate, with quantified uncertainty and comparison against baselines. Demonstrating added value from unconventional archives requires measurable improvement or independently validated complementary information. Failure to find a response is a valid sensitivity constraint, not grounds to tune on held-out labels. Historical recovery validates the tested event classes and sensitivities only; it does not establish sensitivity to white holes or unknown physics.

The enduring goal is a growing benchmark suite spanning event classes, strengths, epochs and observing conditions, followed by prospective validation on newly occurring events.
