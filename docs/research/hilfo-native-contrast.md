# HILFO native-label contrast replay, version 1

This retrospective protocol tests the existing pinned HILFO windows. Its
primary question is whether changes near a published GRB epoch stand out
against other changes in the archived same-hour windows, not whether their
cause is GRB 221009A. Coverage and operator reports were already known.
No target amplitudes were used to choose the following estimator.

- Use all twelve pinned [12:30,14:30) UTC windows, including the training
  day, solar and reserved challenges, without dropping disturbed periods.
  The October 8 window is the single engineering scale reference, consistent
  with the earlier Cook comparison. It is neither a qualified null nor
  independent of its own scanned results. Earlier dates are retrospective
  comparisons, not prospective predictions.
- Preserve each native label and parsed record index (zero-based, excluding
  headers); reorder by explicit channel name. For a duplicate, equal
  values resolve once per channel, conflicting values cannot be used on that
  channel. Copy all original values and record indices to the local output.
  Never snap jittered labels, fill gaps or merge spans across daily windows.
- At each observed label t, require the twelve exact native labels
  t-30, t-25, ..., t+25 seconds inside the same window. Contrast the
  mean of the latter six values with the mean of the former six.
  Preserve every anchor, no-score reason and missing support offset.
  The support is a label-based estimator, not a verified clock error
  model or instrument integration interval.
- Per channel, fit the median and 1.4826 times MAD of valid October 8
  contrasts, requiring at least 60 and positive finite scale. Report
  signed standardized contrasts for every scoreable anchor and all tied
  daily absolute maxima. An absolute score of 4 is a fixed descriptive
  elevation marker, not Gaussian significance. The twelve channels share
  one receiver, with further transmitter dependencies. Do not combine
  these ranks as independent evidence.
- Preserve pinned SWPC catalog overlap/uncertainty independently of scores;
  annotate unqualified XRA start/end minute labels as half-open intervals
  on the anchor only. This is not a path-specific veto or flux estimate.
  See the separate [environmental audit](../results/ground-context-grb-221009a.md)
  for native GOES/Kp/Dst context. Compare the entire fixed search over
  all pinned windows, not just a trigger-selected peak; no global p-value
  without matched controls, instrument state and time-dependent backgrounds.
  A sharp step contrast can miss slower or otherwise shaped responses.
- Use only pinned archive inputs, and keep locally generated raw and
  derived records outside Git because redistribution terms and absolute
  amplitude calibration remain unverified.
