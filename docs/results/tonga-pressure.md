# Hunga Tonga: native-cadence pressure replay

This is a two-site ingestion and timing check, not a wave-arrival fit or a
false-alarm experiment. The [Ringler et al. data repository](https://github.com/aringler-usgs/tonga_paper)
provides the two MiniSEED files pinned by commit, length and SHA-256 in the
[manifest](../../benchmarks/tonga-pressure.json). No raw archive is redistributed.

```sh
pip install -e '.[archives]'
python -m grid.tonga_replay benchmarks/tonga-pressure.json .grid-cache/tonga --fetch
```

- The unlabeled Tonga file contains 2,880 consecutive native one-minute
  samples. Its attribution to the Nukuʻalofa barometer and its hPa units come
  from the [associated Ringler et al. study](https://www.usgs.gov/publications/global-seismographic-network-reveals-atmospherically-coupled-normal-modes-excited-2022),
  not the MiniSEED channel identifiers.
- Fiji `II.MSVF.00.LDI` contains 90,003 consecutive 1-Hz samples. The adapter
  retains raw counts and separately divides by 10 counts/Pa after validating
  the exact EarthScope channel and covering epoch. The manifest pins the
  canonical XML channel element, excluding dynamic service-wrapper metadata.
  The neighboring `10.LHZ` record is not a pressure response. Absence of
  missing or nonfinite rows is not a full instrument-quality assessment.

For [04:00, 06:00) UTC on 2022-01-15, Tonga has 120 samples spanning
985.2–1011.5 hPa; Fiji has 7,200 samples spanning 91,050.9–92,520.9 Pa
(910,509–925,209 counts). The Fiji maximum in that fixed window is at
05:09:15 UTC. These values are descriptive: maxima are not phase arrivals.
The hour preceding the window is local context, not a matched control. No
resampling, clock shift or onset alignment was applied; observation support
within the native samples was not inferred from cadence.

Two nearby sites cannot validate direction or a globally coherent wave model.
A phase-based validation must use additional geographically separated
stations and independent holdout regions. Keep the seismic origin, atmospheric
wave reference and any ocean-only arrival models separate. For broader
context see the [USGS global seismoacoustic synthesis](https://www.usgs.gov/publications/atmospheric-waves-and-global-seismoacoustic-observations-january-2022-hunga-eruption).
