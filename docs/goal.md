# The GRID — scientific goals and research program

Named after the planetary detection network in *He Who Fights with Monsters*. The GRID aims to turn humanity's existing scientific and infrastructure monitoring into a distributed observatory spanning Earth and eventually the solar system.

## Motivation

White holes motivated the project: hypothetical objects or black-hole transitions might produce emissions or disturbances that existing surveys do not recognize. No confirmed white hole or unique observational signature is established. The broader goal is model-aware and model-agnostic discovery of unusual physical events, not confirmation of a predetermined theory.

A signal may be individually insignificant in many instruments yet jointly significant when its timing, spatial pattern and physical response agree. Conversely, common environmental causes can create convincing false coincidences. The GRID must distinguish these cases without discarding potentially informative coverage. Search for previously missed signals throughout the available data, including periods of known events, environmental disturbances and partial instrument coverage. Preserve the raw measurements and quality metadata; invalid or absent samples are not observations, but do not disqualify valid measurements from other instruments. Treat known events and environmental activity as competing explanations, not automatic vetoes. Discovery, attribution and statistical validation are distinct stages.

## Monitoring registry

Preserve and expand the candidate inventory in [monitors.csv](../monitors.csv): astronomy (gamma, radio, optical), particles (neutrinos, cosmic rays, neutrons, muons), gravitational waves and gravimetry, precision clocks and GNSS, magnetometers, ionosphere and atmospheric networks, solar and interplanetary spacecraft, amateur radio propagation, seismic and infrasound networks, radiation monitors, and infrastructure telemetry (power, network, aviation, satellite anomalies). Aggregators and instruments are not independent by default.

For every source record archive/API, access restrictions, licensing, historical coverage, cadence, location/trajectory, clock standard and uncertainty, units, calibration, quality flags, physical sensitivity, environmental confounders and shared dependencies. Never assume data is public or available at the required cadence.

## Detection proposals

1. **Covariance-aware subthreshold fusion:** standardized residuals z and response template a; score a^T C^-1 z / sqrt(a^T C^-1 a). For independent equal signals z0, combined score is z0 sqrt(N); equal pairwise correlation rho reduces it to z0 sqrt(N/(1+(N-1)rho)). Fit background on independent data and calibrate empirically.
2. **Directional beamforming:** scan sky directions and propagation speeds using station/spacecraft positions, clock uncertainties and physically motivated time delays. Earth light-crossing time is about 42 ms; one AU about 499 s. Coarse instruments cannot resolve these delays.
3. **Earth occultation and response geometry:** test day/night, horizon, shielding, altitude and magnetic orientation patterns. Non-detections matter only with known sensitivity and coverage.
4. **Sidereal stacking:** distinguish celestial periodicity from solar-day and human schedules; control seasonal and sampling aliases.
5. **Dependence anomalies:** search covariance changes, wavelet coherence, mutual information, dynamic latent factors and change points even when marginal values appear normal.
6. **Causal cascades:** test physically plausible delayed responses across radiation, ionization, radio propagation and other channels. Temporal ordering alone does not prove causation.
7. **Event stacking:** align independently cataloged events to search for weak common signatures, precursors or aftereffects, using matched controls.
8. **Interplanetary triangulation:** exploit spacecraft baselines and ephemerides to distinguish local, solar and distant sources.
9. **Unknown response discovery:** learn candidate latent patterns on discovery data, freeze models and evaluate on independent held-out data. AI may propose hypotheses, never certify discoveries.

## Architecture

Raw immutable observations and provenance -> normalized UTC/appropriate physical time coordinates with explicit uncertainty -> quality masks and alignment -> environmental/background models -> residual data lake -> fixed and exploratory search engines -> global null calibration -> localization and candidate dossiers -> independent validation.

Store raw checksums, source versions, transformation parameters, model versions, search configuration and reproducible outputs. Never silently fill missing observations. Retain candidate-level coverage, quality and alternative explanations, including single-instrument candidates and subsequent arrivals after a strong signal. Use qualified control periods for calibration, not as a restriction on the data searched. See [inclusive discovery](architecture/inclusive-discovery.md) for the current exact-grid interface. Maintain a physical coupling registry distinguishing demonstrated, plausible, speculative and unsupported sensor responses.

## Scientific safeguards

Model solar activity, space weather, weather, tides, instrument drift, orbital effects, human schedules, outages and shared processing. Use held-out instruments, time shifts or block resampling that preserve relevant dependencies, negative controls, synthetic injections and prospective tests. Repeat the entire adaptive search under the null, including changes in measurement support, template selection and context-dependent modeling; report global false-alarm rates, trial counts, uncertainty and sensitivity. Empirical p-values have finite resolution. Do not interpret anomaly scores as probabilities of white holes. A null result is useful and must be reported.

## Milestones and definition of functional

- M0: installable package, reproducible synthetic injections, unit and integration tests passing in CI.
- M1: verified historical ingestion from at least two genuinely distinct measurement domains, provenance and quality control, explicit time alignment.
- M2: preregister a replay of GRB 221009A (2022-10-09), freeze search parameters before inspecting target data, use independent astronomical timestamps only for evaluation, compare against matched quiet and solar-event controls. Because the event is already known, this is a retrospective benchmark, not a truly blind discovery.
- M2b: establish a multi-event historical recovery benchmark across independent physical event classes and unconventional archives, with held-out event recovery, baseline comparisons, false-alarm calibration and independently reproducible results. See [historical event recovery](research/historical-event-recovery.md).
- M3: calibrated search across historical windows, directional reconstruction where cadence permits, candidate reports with alternative explanations and held-out validation.
- M4: scheduled ingestion and search, health monitoring, reproducible public reports, expanding registry and prospective validation.

A functional MVP requires M0–M2 execution on actual data with reproducible outputs, including honest reporting of non-detection. A scientifically validated discovery system requires further independent tests. Do not mark milestones complete merely because code exists.

## Starting literature

- AMON subthreshold multimessenger network: https://doi.org/10.1016/j.astropartphys.2013.03.003
- HAWC/IceCube subthreshold coincidences: https://doi.org/10.3847/1538-4357/abcaa4
- GPS clocks as dark matter detectors: https://doi.org/10.1038/s41467-017-01440-4
- GNOME global magnetometer search: https://arxiv.org/abs/2102.13379
- GRB 221009A ionospheric response: https://doi.org/10.1038/s41467-023-42551-5
- White-hole emission models: https://arxiv.org/abs/1409.4031

This is a starting bibliography, not an exhaustive novelty assessment. Audit citations and expand into a structured bibliography with methods, assumptions, data access and reproducibility notes.

## Agent mandate

Continue implementation in small tested changes, inspect CI, prioritize real-data benchmarks over dashboards, maintain this document and the registry, and report blockers and negative results. See [AGENTS.md](../AGENTS.md). Do not fabricate data, test results or scientific conclusions.

## Extended sensing research

The GRID includes purpose-built scientific instruments, opportunistic physical measurements, indirect infrastructure effects and automated sensor discovery. See [opportunistic sensing](research/opportunistic-sensing.md), [sensor discovery and model-agnostic inference](research/sensor-discovery.md), and [additional monitoring candidates](monitors/expanded-candidates.md). These are potential research areas, not demonstrated detection capabilities.

## Historical validation as a core research goal

Work backwards from independently established physical events to discover which historical archives retain useful signatures, then recover held-out events without their labels. Prioritize archive-first discovery and publish reproducible benchmarks that quantify incremental value, sensitivity and false alarms. See [historical event recovery](research/historical-event-recovery.md).

## Literature-driven archive discovery

Maintain a growing catalog of historical events and measurement archives. Use cited physical relationships to join event windows to plausible observables, prioritizing raw and correction telemetry, then validate with held-out recovery. See [literature-driven discovery](research/literature-driven-discovery.md). Spectral fusion is a research direction after source qualification, not a prerequisite for event-conditioned analysis.
