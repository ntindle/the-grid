# The Grid

An open research platform for planetary-scale detection of weak, correlated physical anomalies, named after the detection network in He Who Fights with Monsters.

Initial target: reproduce known astrophysical events using independent monitoring streams before searching for unknown phenomena, including speculative white-hole signatures. An anomaly is not evidence of a white hole without a discriminating physical model.

## Quick start
Python 3.11+. Install with `pip install -e .`, run `python -m grid.demo`, and test with `python -m unittest discover -s tests`.

For partial instrument coverage, use the [inclusive discovery API](docs/architecture/inclusive-discovery.md). Its per-time scores are explicitly uncalibrated and preserve context and flagged/missing observations; the existing calibrated CLI still requires complete finite matrices.

## Roadmap
1. Audit monitor access, cadence, provenance, licensing and dependencies.
2. Implement Fermi, GOES, NMDB and GNSS TEC adapters.
3. Retrospective replay of GRB 221009A with solar-context comparisons; held-out recovery for validation.
4. Directional and sidereal stacking, covariance changes and causal lag models.
5. Global false-alarm calibration and independent validation.

## References
- AMON: https://doi.org/10.1016/j.astropartphys.2013.03.003
- GPS dark matter: https://doi.org/10.1038/s41467-017-01440-4
- GRB ionosphere: https://doi.org/10.1038/s41467-023-42551-5
- White hole signals: https://arxiv.org/abs/1409.4031
- GNOME: https://arxiv.org/abs/2102.13379

Synthetic demonstrations are not real detections. Registry and bibliography require auditing.

See the [historical benchmark and archive checks](docs/grb-221009a.md) for reproducible observational work. Install optional archive readers with `pip install -e ".[archives]"`.
