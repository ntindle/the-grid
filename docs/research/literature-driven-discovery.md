# Literature-driven archive discovery

Use scholarly metadata and lawful full text from OpenAlex, Crossref, DataCite, NASA ADS, arXiv, Semantic Scholar, CORE, OpenAIRE, Unpaywall and repository registries to extract cited physical relationships: phenomenon, mechanism, observable, response magnitude, sign, delay, conditions, uncertainty, evidence type and contradictory findings. Link each claim to its source and distinguish observed effects from predictions.

The discovery loop is literature -> physical response graph -> archive discovery -> event coverage join -> preregistered experiment -> held-out recovery -> independently reviewed evidence -> graph update. AI-generated links are hypotheses until verified. Index metadata and query bounded windows near storage rather than copying petabytes.

## Catalogs

- [Archive candidates](../monitors/archive-candidates.csv): research archive discovery queue, not a replacement for the canonical root monitor registry.
- [Benchmark events](benchmark-events.csv): seed event catalog; date anchors are not precise UTC event times. Expand from authoritative event catalogs (GRB, GW, solar flare, CME, GLE, earthquake, eruption, meteor and eclipse catalogs). Include ordinary events, weak events, non-events and off-Earth controls; avoid selecting only famous extremes.

Qualify archive coverage, access, license, units, cadence, location, clock uncertainty, processing level, shared dependencies and retention. Prefer raw samples, calibration/control signals, rejected samples and quality flags; preserve calibrated products too. Never assume raw is better without measuring instrument artifacts. Record missing coverage separately from non-detection.

Join event windows to archive coverage and physical response models, including plausible delays and spatial geometry. Freeze evaluation criteria before held-out recovery. Publish null results, provenance and uncertainty.

## Future spectral fusion

Investigate FFT-based matched filtering, cross-spectral coherence, phase/delay fitting, wavelets and multirate models after event-conditioned qualification. Handle irregular sampling with suitable methods (e.g. Lomb-Scargle for periodicity); do not blindly interpolate gaps. Correct for clock offsets, spectral leakage, colored noise, shared references and trials across frequencies, delays, directions and channels. Validate against injections and dependency-preserving nulls. Spectral coherence is not itself evidence of an exotic cause.

See [historical event recovery](historical-event-recovery.md) for evaluation requirements.
