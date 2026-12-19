# High-energy mission lifecycle and notice provenance

The monitor inventory includes both historical observations and candidates for
future live notices. Do not infer continuous coverage or a validated GRID
integration from an entry.

| Instrument | Role | Reference |
| --- | --- | --- |
| Swift BAT/XRT | Historical archive; mission reentered November 4, 2026 | [NASA lifecycle](https://ccmc.gsfc.nasa.gov/challenges/swift-challenge/), [HEASARC data](https://heasarc.gsfc.nasa.gov/docs/heasarc/missions/swift.html) |
| INTEGRAL | Historical archive; mission operations ended in 2025 | [NASA GCN archived mission](https://gcn.nasa.gov/missions/archive/integral) |
| SVOM ECLAIRs | Live notice candidate; VOEvent topic `gcn.notices.svom.voevent.eclairs` | [NASA GCN SVOM](https://gcn.nasa.gov/missions/svom) |
| Einstein Probe WXT | Live notice candidate; topic `gcn.notices.einstein_probe.wxt.alert` | [NASA GCN Einstein Probe](https://gcn.nasa.gov/missions/einstein-probe) |

Existing archival replay inputs are unchanged. No live connection, notice
packet ingestion, or waveform acquisition was tested for these candidates.

## Example for event association

[SVOM GCN 46456](https://gcn.nasa.gov/circulars/46456) reports GRB 261216B
(SVOM ID sb26121602), with a trigger at 10:56:25 UTC on December 16, 2026
and 11 notices from one trigger sequence. [Einstein Probe GCN 46479](https://gcn.nasa.gov/circulars/46479)
associates its later EP261216a trigger at 12:13:11 UTC with the same event
during a follow-up observation. That difference is observing chronology, not
a propagation delay. Preserve instrument aliases, observing windows,
trigger/publication times and revisions as separate fields. Neither repeated
notices nor a scheduled follow-up establish independent prompt detections.
