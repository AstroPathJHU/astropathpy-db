"""Cell positions and marker values for the spatial statistics tests."""

import numpy as np
import pytest


@pytest.fixture(params=["binary", "continuous", "missing"])
def cells(request):
    """300 clustered points and two isolated ones, with a 0/1, continuous or gapped value."""
    rng = np.random.default_rng(0)
    xy = np.vstack([rng.uniform(0, 100, (300, 2)), [[500.0, 500.0], [900.0, 100.0]]])
    left = xy[:, 0] < 50
    continuous = np.log1p(rng.gamma(2.0, np.where(left, 30.0, 5.0)))
    missing = continuous.copy()
    missing[[3, 40, 301]] = np.nan
    values = {
        "binary": (rng.random(len(xy)) < np.where(left, 0.6, 0.15)).astype(float),
        "continuous": continuous,
        "missing": missing,
    }
    return xy, values[request.param]
