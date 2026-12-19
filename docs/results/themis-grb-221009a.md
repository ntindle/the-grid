# GRB 221009A in the ARTEMIS charged-particle archive

This retrospective replay checks whether ordinary public daily SST products
retain the published main response. It uses no Fermi target measurements,
including the bins affected by the [GBM advisory](https://fermi.gsfc.nasa.gov/ssc/data/analysis/grb221009a.html).
It does use the published event date, time and approximate pulse window; the
channel and windows are exploratory, not a preregistered detection test.

## Provenance and method

- [Agapitov et al. 2023, ApJL 948 L21](https://doi.org/10.3847/2041-8213/accfa0)
  report the opportunistic response of THEMIS/ARTEMIS charged-particle
  detectors. Their fine-time combined product is not reproduced here.
- NASA SPDF [THB](https://spdf.gsfc.nasa.gov/pub/data/themis/thb/l2/sst/2022/)
  and [THC](https://spdf.gsfc.nasa.gov/pub/data/themis/thc/l2/sst/2022/)
  daily CDFs for 2022-10-08 through 2022-10-10, all version 01, are pinned
  with byte counts and SHA-256 in
  [the manifest](../../benchmarks/themis-grb-221009a.json). These are processed,
  full-mode Level 2 products, not raw counter telemetry. This replay adds
  no interpolation, detrending, spectral integration or clock correction.
- Use the full-mode ion energy spectrogram, band index 1 (0-based). Its
  center is 48 keV on THB and 52 keV on THC. Values are apparent particle
  energy flux in the archive's eV/(cm²·s·sr·eV) units, not photon flux or
  evidence that source particles reached the instrument.
- Use POSIX UTC integration centers and preserve each integration duration.
  The nominal event width is 3 s, not three-second uniform sampling.
  Only finite in-range measurements with instrument flag zero and no
  overlapping integration support are eligible; records and flags are
  retained in the reader. [Mission quality flags](https://themis.igpp.ucla.edu/sst_flag.shtml)
  identify flag 1 as the raw counter-saturation indicator.
- Same UTC windows: baseline 13:15:00–13:16:50, main 13:20:30–13:22:00,
  secondary 13:25:00–13:27:00. Each interval is start-inclusive and
  end-exclusive on the recorded spacecraft clock.

```bash
pip install -e '.[archives]'
python -m grid.themis_replay benchmarks/themis-grb-221009a.json .grid-cache/themis --fetch
```

## Observed outcome and limits

THB's 48 keV channel had 25 eligible baseline measurements, with median
18.19 and maximum 36.98 in native units. Its maximum across 21 eligible
main-window measurements was **363.49**, centered at **13:20:51.763 UTC**
on its spacecraft clock, with three-second integration support. This is
consistent at the native cadence with the published main response and the
STIX pulse in [the other archive replay](../grb-221009a.md). Differences
between native and geocentric time and the integration support rule out
using these peaks to infer a subsecond lag or source direction.

THC's main window contained 22 recorded ion bins but all had flag 1,
also present across the THC comparison windows. No THC amplitude passed
the declared mask. THB had no main-window data on either neighboring day.
Neither neighboring date is a usable THB main-window control; daily archive
availability does not imply coverage at a given time. These limitations
apply to this particular public product and mask, not to all ARTEMIS
measurements or the paper's high-time-resolution result. No combined
significance, false-alarm rate, or localization is reported.

Data credit: NASA contract NAS5-02099 and V. Angelopoulos (THEMIS), and
D. Larson and the late R. P. Lin (SST). Files are distributed via NASA SPDF; see [mission data policy and credits](https://themis.igpp.ucla.edu/roadrules.shtml).
