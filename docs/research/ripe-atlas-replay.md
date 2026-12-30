# Sparse infrastructure replay: Tonga, version 1

This is a retrospective coverage and attribution experiment, not detection
of a propagating physical wave. Use the public institutional probe and the
eight pinned result queries in the Tonga RIPE manifest. The Jan 8 and Feb 26
03:00–07:00 UTC windows are same weekday/time comparisons for the event query;
they are not matched nulls. Connection results and the recovery interval
provide discontinuous additional evidence, not global internet coverage.

- Store raw immutable response bytes locally and validate exact byte size and
  checksum. The response index and source hash identify each record. Preserve
  duplicates, out-of-order rows, measurement seconds, separate storage time,
  actual traceroute end time and all returned packet positions. Unknown
  packet variants or inconsistent identity/accounting fail explicitly; do
  not silently turn them into loss. Only a returned explicit timeout is a
  timeout. No synthetic label grid or assumed exact measurement schedule.
- Compare target identifiers and reported responder sets per hop internally;
  report sequential equality groups, never addresses, prefixes, or hashes of
  addresses. Group equivalence is only equality of the returned sets, not
  evidence of a stable physical route or path geometry. No hop-level
  geolocation or physical propagation inference.
- For each ping record with replies, compute its median RTT in milliseconds.
  With at least 30 such records to a single target in the fixed Jan 8
  reference, fit center = median of record medians and scale = 1.4826 times
  their MAD. A nonpositive scale is unusable. Report descriptive signed
  standardized residuals for every record with a reply and same target;
  explicitly flag no reply or incompatible reference. Jan 8 includes
  training overlap. Neither complete packet timeouts nor absence is a zero
  RTT or a score. No significance, threshold selection, interpolation or
  calibration from these three intervals. Infrastructure state may change
  substantially over days; anycast and shared network dependencies remain.
- Controller events, ping packets, traceroute paths, provider aggregate
  reports and published cable-fault times are distinct evidence types;
  do not collapse them into a common arrival-time pick. All observations
  remain visible regardless of the known eruption or outage.
