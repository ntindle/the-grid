import numpy as np

def fit_background(background, shrinkage=0.1):
    """Fit mean, scale and regularized correlation on independent background rows."""
    x = np.asarray(background, dtype=float)
    if x.ndim != 2 or len(x) < 2 or not np.isfinite(x).all():
        raise ValueError('Expected finite background matrix with at least two rows')
    if not 0 < shrinkage <= 1:
        raise ValueError('shrinkage must be in (0, 1]')
    mean, scale = x.mean(0), x.std(0, ddof=1)
    if np.any(scale == 0):
        raise ValueError('Constant background channel')
    z = (x - mean) / scale
    cov = np.atleast_2d(np.cov(z, rowvar=False))
    return mean, scale, (1-shrinkage)*cov + shrinkage*np.eye(x.shape[1])

def score(observations, background_model, response=None):
    """Local matched score; response is in standardized units. Not a global p-value."""
    mean, scale, cov = background_model
    x = np.asarray(observations, dtype=float)
    if x.ndim != 2 or x.shape[1] != len(mean) or not np.isfinite(x).all():
        raise ValueError('Expected aligned finite observation matrix')
    a = np.ones(len(mean)) if response is None else np.asarray(response, dtype=float)
    if a.shape != mean.shape or not np.isfinite(a).all() or not np.any(a):
        raise ValueError('Invalid response template')
    w = np.linalg.solve(cov, a)
    return ((x-mean)/scale) @ w / np.sqrt(a @ w)

def empirical_p(observed_max, null_maxima):
    """Null maxima must repeat the entire search on exchangeable null realizations."""
    null = np.asarray(null_maxima, dtype=float)
    if null.ndim != 1 or not len(null) or not np.isfinite(null).all() or not np.isfinite(observed_max):
        raise ValueError('Invalid null maxima')
    return (1 + np.count_nonzero(null >= observed_max))/(len(null)+1)
