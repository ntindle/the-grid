# Sensor discovery and model-agnostic inference

The GRID distinguishes scientific (purpose-built), opportunistic (physical measurements collected for other purposes), indirect (downstream effects), and discovery (dataset qualification) layers.

## Qualification

Discover public archives, APIs and partnership opportunities; identify the physical observable; characterize sensitivity, cadence, calibration, coverage, access, licensing and dependencies; replay known physical events; qualify only with reproducible evidence. Record rejected candidates and limitations. AI proposes sources and hypotheses, not scientific certification.

## Registry model

Network -> instrument -> station or platform -> measurement channel -> observable. Use stable identifiers and explicit many-to-many dependencies for shared clocks, transmitters, processing, instruments and environmental drivers. Keep monitors.csv as canonical candidate inventory until a validated schema migration replaces it. Distinguish candidates, verified access, integrated sources and experimentally qualified channels.

## Model-agnostic methods

Learn normal cross-domain relationships using masked time-series prediction, self-supervised learning, graph neural networks, dynamic latent factors and information-theoretic dependence measures. Search for changes in relationships even when marginal readings are normal. Freeze discovery models before held-out evaluation; calibrate the entire adaptive search against dependency-preserving nulls.

For N equally sensitive channels with common pairwise correlation rho, effective independent count is N/(1+(N-1)rho). This illustrative model shows why massive sensor counts do not guarantee significance. Use measured covariance, hierarchical dependence models and independent validation in real analyses.
