# RIPE Atlas historical connectivity: Tonga attribution challenge

RIPE Atlas provides archived active network measurements; internet latency
is a network observable, not a precision spacetime or atmospheric detector.
This check uses an institutional public probe (11691, USP Tonga Campus)
and three documented [built-in measurement IDs](https://atlas.ripe.net/docs/getting-started/built-in-measurements):
1001 (IPv4 ICMP to k.root-servers.net; nominal 240 s between measurements)
5001 (IPv4 UDP traceroute to the same target; nominal 1,800 s),
and 7000 (connect/disconnect events). Anycast, routing changes, campus
connectivity and common upstream dependencies limit physical interpretation.

Three query responses were retrieved independently twice in December 2026
and matched exact byte counts and SHA-256. Query bounds are Unix UTC seconds;
the actual returned observation times, not requested bounds or storage times,
establish recorded coverage.

| Response | UTC query window | Bytes | SHA-256 |
|---|---|---:|---|
| [7000](https://atlas.ripe.net/api/v2/measurements/7000/results/?probe_ids=11691&start=1642204800&stop=1645660800) | Jan 15 00:00–Feb 24 00:00, 2022 | 1493 | be099232d57ecd654cba0441ec31f33d92c82a3b9da633ebe67098bc125d51a3 |
| [1001 event](https://atlas.ripe.net/api/v2/measurements/1001/results/?probe_ids=11691&start=1642215600&stop=1642230000) | Jan 15 03:00–07:00 | 17692 | 5babc5757b94dc057fe0eeb8e2e2134b49ab73568312c569fceec369a8643642 |
| [1001 recovery](https://atlas.ripe.net/api/v2/measurements/1001/results/?probe_ids=11691&start=1645430400&stop=1645574400) | Feb 21 08:00–Feb 23 00:00 | 245616 | 6638a9e5f5901850cc50ee8e7cfb0a5b3c32a5578cb31dd9d6f17157cbc9ec4a |

The eight 7000 records are out of chronological order in the response.
Sorted by measurement timestamp, the Jan 15 disconnect is at 05:39:28 UTC;
the next *returned* connect is Feb 21 10:16:06 UTC. The final returned
connect is Feb 21 23:11:06 UTC (Feb 22 local). No assumption of complete
connection-event logging or countrywide outage follows.

The Jan 15 query returned 39 distinct measurements from 03:01:18 through
05:33:20 UTC. Each sent and received three packets (117 returned RTTs);
no result is returned later within that query. Absence is not packet loss.
The recovery query returned 566 distinct measurements, of which 386
received all three packets and 180 explicitly timed out on all three
(1158 returned RTTs and 540 timeouts). Storage delay spans 40–144 s
for the event query and 34–48,381 s during recovery. Keep storage timestamp
separate from measurement timestamp. Counts, identities, timing and schema
were checked in the initial coverage audit. The later descriptive RTT
replay is linked below.

[Cloudflare's outage report](https://blog.cloudflare.com/tonga-internet-outage)
provides a separate published infrastructure chronology, not independent
ground-wave evidence. IODA's Jan 15 03:00–07:00 UTC country TO ping-slash24
and BGP queries returned empty data arrays, not measured zero. Do not
merge these into a single physical detection. The sparse-record adapter now preserves source order, timestamps, timeout
and missing-record distinctions, query bounds and provenance. See the
[replay protocol](../research/ripe-atlas-replay.md) and the
[reproducible eight-query experiment](../results/tonga-connectivity.md).

The raw RIPE results can include endpoint addresses. Do not redistribute
raw payloads or report IP addresses/prefixes. Review the
[RIPE Atlas service terms](https://www.ripe.net/about-us/legal/ripe-atlas-service-terms-and-conditions/)
before reuse; commercial use requires prior permission. This is a
noncommercial historical archive qualification, not an operational monitor.
