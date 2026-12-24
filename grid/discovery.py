"""Inclusive, uncalibrated fixed-template search over exact point-sample grids.

Unlike the calibrated complete-matrix search, this reports every grid row,
including rows with no usable evidence. Context is descriptive, not a veto.
"""
from collections.abc import Mapping
from numbers import Integral

import numpy as np

from grid.fusion import fit_background, score
from grid.observations import align_exact


def discover(streams, *, training_start_ns, training_stop_ns, start_ns, stop_ns,
             step_ns, templates, contexts=None, shrinkage=0.1):
    """Return a JSON-serializable scan with source-level evidence for every row.

    Streams are immutable Series with globally unique channel names and a
    fixed calibration/units across both windows. Fit the existing regularized
    covariance on an explicitly earlier, fully observed training interval;
    this does not estimate missing background correlations or certify that
    the training data are representative. Templates map names to fixed
    response vectors in stream order (standardized units). Optional contexts
    map exact target UTC nanoseconds to lists of descriptive labels.

    No threshold, peak suppression, imputation, or significance calculation
    is performed. The scores are descriptive, including at changing support.
    """
    streams = tuple(streams)
    training = align_exact(streams, training_start_ns, training_stop_ns, step_ns)
    target = align_exact(streams, start_ns, stop_ns, step_ns)
    if training_stop_ns > start_ns:
        raise ValueError("Training must precede and not overlap the target")
    if not training.valid.all():
        raise ValueError("Background model requires a fully observed training interval")
    mean, scale, cov = fit_background(training.values, shrinkage)
    if (not np.isfinite(mean).all() or not np.isfinite(scale).all()
            or not np.isfinite(cov).all() or np.any(scale <= 0)):
        raise ValueError("Nonfinite or degenerate background model")

    if not isinstance(templates, Mapping) or not templates:
        raise ValueError("Expected named fixed response templates")
    responses = {}
    for name, response in templates.items():
        a = np.asarray(response, dtype=float)
        if (not isinstance(name, str) or not name.strip()
                or a.shape != mean.shape or not np.isfinite(a).all() or not a.any()):
            raise ValueError("Invalid named response template")
        responses[name] = a

    # Context cannot enter any score calculation. Reject off-grid context
    # rather than silently shifting its association with an observation.
    contexts = {} if contexts is None else contexts
    if not isinstance(contexts, Mapping):
        raise ValueError("Expected context mapping by target UTC nanoseconds")
    labels = {}
    for stamp, tags in contexts.items():
        if (not isinstance(stamp, Integral) or isinstance(stamp, bool)
                or not start_ns <= stamp < stop_ns or (stamp-start_ns) % step_ns
                or not isinstance(tags, (tuple, list))
                or any(not isinstance(tag, str) or not tag.strip() for tag in tags)):
            raise ValueError("Invalid target context annotation")
        labels[int(stamp)] = list(tags)

    # Batch identical masks. The principal covariance submatrix is the
    # marginal covariance of the actual observed channels, not a submatrix
    # of the precision (inverse covariance) of all channels.
    masks, group = np.unique(target.valid, axis=0, return_inverse=True)
    scores = {name: np.full(len(target.time_ns), np.nan) for name in responses}
    for index, valid in enumerate(masks):
        rows = np.flatnonzero(group == index)
        if not valid.any():
            continue
        model = mean[valid], scale[valid], cov[np.ix_(valid, valid)]
        for name, a in responses.items():
            restricted = a[valid]
            if not restricted.any():
                continue
            local = score(target.values[np.ix_(rows, valid)], model, restricted)
            if not np.isfinite(local).all():
                raise ValueError("Nonfinite local score")
            scores[name][rows] = local

    # Original immutable input streams remain authoritative. Source+channel
    # + normalized UTC timestamp + source row index identify each observed
    # sample; a missing row has no observation ID. Flagged finite raw values
    # are reported but never used to score; nonfinite raw values are encoded
    # explicitly as strings so strict JSON never silently changes their meaning.
    positions = [np.searchsorted(s.time_ns, target.time_ns) for s in streams]
    rows = []
    for i, time in enumerate(target.time_ns):
        evidence = []
        for col, s in enumerate(streams):
            j = int(positions[col][i])
            present = j < len(s.time_ns) and s.time_ns[j] == time
            if not present:
                evidence.append({"channel": s.channel, "status": "missing",
                                 "source_row": None, "raw_value": None})
                continue
            value = float(s.values[j])
            if not np.isfinite(value):
                value = str(value)
            evidence.append({"channel": s.channel,
                             "status": "valid" if s.good[j] else "flagged",
                             "source_row": j, "raw_value": value})
        valid = target.valid[i]
        rows.append({
            "time_ns": int(time), "context": labels.get(int(time), []),
            "observations": evidence,
            "valid_channels": [s.channel for j, s in enumerate(streams) if valid[j]],
            "valid_network_labels": sorted({s.network for j, s in enumerate(streams) if valid[j]}),
            "templates": {
                name: {
                    "local_score": (None if np.isnan(scores[name][i]) else float(scores[name][i])),
                    "status": ("no_valid_observations" if not valid.any()
                               else "no_response_support" if not a[valid].any()
                               else "uncalibrated"),
                    "response_channels": [s.channel for j, s in enumerate(streams)
                                          if valid[j] and a[j] != 0],
                    "response_network_labels": sorted({s.network for j, s in enumerate(streams)
                                                       if valid[j] and a[j] != 0}),
                } for name, a in responses.items()
            },
        })
    return {
        "status": "uncalibrated_discovery", "global_p": None,
        "training_window_ns": [int(training_start_ns), int(training_stop_ns)],
        "target_window_ns": [int(start_ns), int(stop_ns)], "step_ns": int(step_ns),
        "training_rows": len(training.time_ns), "shrinkage": float(shrinkage),
        "background_model": {"mean": mean.tolist(), "scale": scale.tolist(),
                             "covariance": cov.tolist()},
        "channels": [{"channel": s.channel, "network": s.network, "units": s.units,
                      "source": s.source} for s in streams],
        "response_templates": {name: a.tolist() for name, a in responses.items()},
        "rows": rows,
    }
