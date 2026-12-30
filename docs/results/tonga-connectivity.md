# Tonga infrastructure chronology and sparse RTT replay

The [fixed protocol](../research/ripe-atlas-replay.md) was committed at
`58a0c0ef0e1c30545682c8c2cfb702a99320a85a` before calculating the RTT
reference and evaluating target values. The prior coverage and cable
chronology were already known. This is a retrospective noncommercial
research qualification of an infrastructure observable, not a blind
physical-event detection.

## Reproduction

```sh
python -m grid.ripe_atlas benchmarks/tonga-ripe-atlas.json /tmp/atlas --fetch > /tmp/atlas-replay.json
```

The [manifest](../../benchmarks/tonga-ripe-atlas.json) pins all eight archive
queries for institutional probe 11691, including two new matched-clock ping
comparison queries. All eight responses were freshly fetched and checked
against their byte counts and SHA-256; the new Jan 8 and Feb 26 ping
responses independently matched in a second retrieval. Two cache-based
replays were byte-identical: 376,176 bytes, SHA-256
`b114a51d08310d33bd51cc0aab7b8c26d752f5995159522fd548f0e29729c21e`.
The local report uses integer UTC Unix seconds, source indices and
separate stored/end time; it never emits endpoint addresses. Keep raw
archive payloads out of the repository; see [source terms](../monitors/ripe-atlas.md).

## Returned records, loss and latency

| Window (UTC, 2022) | Returned pings | Complete three-reply records | Three explicit timeouts | Min / median / max per-record median RTT (ms, replies only) |
|---|---:|---:|---:|---|
| Jan 8 03–07 (training overlap) | 60 | 60 | 0 | 203.968 / 204.084 / 237.262 |
| Jan 15 03–07 (event) | 39 | 39 | 0 | 203.951 / 204.087 / 204.334 |
| Feb 21 08–Feb 23 00 (recovery) | 566 | 386 | 180 | 203.859 / 204.108 / 272.577 |
| Feb 26 03–07 | 60 | 60 | 0 | 233.653 / 255.104 / 267.613 |

There are 725 ping records, 1,635 returned RTTs and 540 explicit
packet timeouts. All 545 records with replies target the same reported
endpoint group. No mixed reply/timeout rows appear in these pinned ping
queries. The 180 no-reply records have no RTT score. The event query has no
returned record after 05:33:20; **this is not 100% measured packet loss**
for that interval. Recovery results and controller events occur out of
order in raw responses; the largest recovery storage lag is 48,381 s
(13 h 26 min 21 s). Preserve source index, not ingestion-order time.

The Jan 8 scale fitted to 60 record medians is 204.0838815 ms center and
0.0409953726 ms scaled MAD. The table illustrates why that narrow scale is
not a calibrated uncertainty: even the training window reaches
237.262 ms at 06:05:19 (descriptive score +809.31). The Jan 15 event
maximum is 204.334 ms at 05:09:19 (+6.09). Feb 26's median is
255.104 ms, roughly 51 ms above the Jan 8 median, with maximum
267.613 ms (+1,549.68); the recovery interval's maximum is
272.577 ms at Feb 22 19:41:21 (+1,670.76). These are dimensional
RTTs and dimensionless descriptive residuals, **not** Gaussian sigma,
a false-alarm estimate, causal attribution, or a travel-time anomaly
in ambient physics. The event latency is not distinguished from
infrastructure behavior by this reference. Other anomalous intervals
remain available for investigation.

## Traceroute context

The 21 archived traceroutes (8 / 5 / 8 on Jan 8 / Jan 15 / Feb 26)
each have 14 consecutive hop labels and all three terminal-hop packets
returned from the reported target. Their returned responder-address sets
by hop are identical across all 21 traces, internally compared without
exposing addresses. One intermediate-hop packet explicitly timed out in
the Feb 26 window. All returned pings and traces have the same target
identifier across these queries. Last event trace: 05:26:19 UTC.
Identical reported hop sets do not imply unchanged underlying physical
route, capacity, queuing, anycast termination or cable state. In particular,
the much larger Feb 26 RTTs are present despite the same reported hop
sets. No path stability is inferred during missing trace intervals.

## Separate chronology

| UTC Jan 15 2022 | Evidence type |
|---|---|
| 04:30 | Published domestic cable break |
| 05:26:19 | Last returned same-target traceroute in event query |
| by 05:30 | Cloudflare reported almost no traffic from main ISPs |
| 05:33:20 | Last returned successful ping in event query |
| 05:39:28 | Atlas controller disconnect |
| 05:44 | Published international cable break |

The cable break times are published reports from
[the cable survey, Figure 6D and text](https://link.springer.com/article/10.1007/s00445-025-01832-1)
and the [survey/operator study](https://www.science.org/doi/10.1126/science.adi3038);
the traffic aggregate comes from [Cloudflare](https://blog.cloudflare.com/tonga-internet-outage).
The controller disconnect precedes the reported international break by
about 4 min 32 s. These records have different mechanisms and clock
semantics and may have shared dependencies. Neither the cable fault,
controller event, provider traffic, ping nor traceroute is an independent
pressure-wave phase pick. The next returned controller connect occurs on
Feb 21 at 10:16:06 UTC; intermittent disconnect/connect events follow.
That is not a certified outage duration or statement of countrywide status.

One campus, one target and incomplete coverage cannot calibrate discovery
or establish an independent physical detection. A wider multi-target,
multi-probe matched baseline, routing and endpoint context and prospective
validation would be needed. All returned observations remain available,
even during the known disturbance.
