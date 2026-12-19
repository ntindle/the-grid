"""Search aligned residual streams using fixed templates and independent null blocks."""
import numpy as np
from grid.fusion import score, empirical_p

def search(observations, model, templates, null_blocks):
    templates = list(templates)
    if not templates:
        raise ValueError("At least one template required")
    def scan(block):
        return np.stack([score(block, model, t) for t in templates])
    observed = scan(observations)
    template, sample = np.unravel_index(np.argmax(observed), observed.shape)
    maxima = []
    for block in null_blocks:
        if np.shape(block) != np.shape(observations):
            raise ValueError("Null blocks must match search dimensions")
        maxima.append(float(scan(block).max()))
    peak = float(observed[template, sample])
    return {"sample": int(sample), "template": int(template), "local_score": peak,
            "global_p": empirical_p(peak, maxima), "null_trials": len(maxima)}
