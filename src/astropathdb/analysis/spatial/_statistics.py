"""Moran's I and its significance from per-cell arrays or additive sums, with no database.

Weights are binary and row-standardized: a cell's lag is the plain mean of its neighbors'
values, NaN for a cell with no neighbor. Per-cell arrays have shape ``(cells,)`` or
``(cells, markers)`` and reduce over cells. A NaN value leaves its cell out of the count,
mean and standard deviation; a marker with zero variance gives NaN statistics.
"""

import numpy as np
from scipy import stats

# Variance at or below this fraction of the mean square is rounding error on a constant.
_ZERO_VARIANCE_RTOL = 1e-12
# Value side, then neighbor side; ``H`` is above the mean.
QUADRANTS = ("HH", "LH", "LL", "HL")
# Indexed by (value above the mean, lag above the mean).
_QUADRANT_GRID = np.array(QUADRANTS)[[[2, 1], [3, 0]]]


def _ratio(numerator: np.ndarray, denominator: np.ndarray) -> np.ndarray:
    """Divide elementwise, NaN where the denominator is zero."""
    shape = np.broadcast(numerator, denominator).shape
    out = np.full(shape, np.nan)
    return np.divide(numerator, denominator, out=out, where=denominator != 0)


def _mean_and_sd(value: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Mean and population standard deviation over cells with a value, NaN sd at zero variance."""
    count = np.count_nonzero(~np.isnan(value), axis=0)
    mean = _ratio(np.nansum(value, axis=0), count)
    variance = _ratio(np.nansum((value - mean) ** 2, axis=0), count)
    mean_square = _ratio(np.nansum(value**2, axis=0), count)
    variance = np.where(variance <= _ZERO_VARIANCE_RTOL * mean_square, np.nan, variance)
    return mean, np.sqrt(variance)


def morans_i_from_sums(
    *,
    n: np.ndarray,
    sum_value: np.ndarray,
    sum_squares: np.ndarray,
    n_with_neighbors: np.ndarray,
    sum_value_lag: np.ndarray,
    sum_lag: np.ndarray,
    sum_value_with_neighbors: np.ndarray,
) -> np.ndarray:
    """Global Moran's I per marker from sums that add across cell subsets.

    ``n``, ``sum_value`` and ``sum_squares`` run over every cell with a value; the other
    sums run over the ``n_with_neighbors`` of those cells that have a neighbor.
    """
    mean = _ratio(sum_value, n)
    cross = (
        sum_value_lag
        - mean * sum_lag
        - mean * sum_value_with_neighbors
        + mean**2 * n_with_neighbors
    )
    spread = sum_squares - n * mean**2
    spread = np.where(spread <= _ZERO_VARIANCE_RTOL * sum_squares, np.nan, spread)
    return _ratio(n * cross, n_with_neighbors * spread)


def local_morans_i(
    value: np.ndarray, lag: np.ndarray
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Standardized value, standardized lag, local Moran's I and quadrant for each cell.

    Quadrants are those of ``QUADRANTS``, and an empty string for a cell with no local
    Moran's I.
    """
    mean, sd = _mean_and_sd(value)
    z = (value - mean) / sd
    standardized_lag = np.where(np.isnan(value), np.nan, (lag - mean) / sd)
    local_i = z * standardized_lag
    quadrant = _QUADRANT_GRID[(z > 0).astype(int), (standardized_lag > 0).astype(int)]
    return z, standardized_lag, local_i, np.where(np.isnan(local_i), "", quadrant)


def hypergeom_test(
    observed: np.ndarray, population: np.ndarray, successes: np.ndarray, draws: np.ndarray
) -> tuple[np.ndarray, np.ndarray]:
    """Exact two-sided p-value of a hypergeometric count, and its excess over the mean.

    The p-value is twice the smaller tail; the excess is positive when the count is above
    its expectation, which keeps the direction the two-sided p-value drops.
    """
    lower = stats.hypergeom.cdf(observed, population, successes, draws)
    upper = stats.hypergeom.sf(observed - 1, population, successes, draws)
    p = np.minimum(1.0, 2.0 * np.minimum(lower, upper))
    return p, observed - draws * _ratio(successes, population)


def binary_p_values(
    *,
    value: np.ndarray,
    n_neighbors: np.ndarray,
    positive_neighbors: np.ndarray,
    random_neighbors: np.ndarray,
    n_positive: np.ndarray,
    n_cells: int,
    n_random: int,
) -> dict[str, tuple[np.ndarray, np.ndarray]]:
    """Labeling and random-field ``(p-value, excess)`` of each cell's positive-neighbor count.

    The labeling null draws the neighbors from the other cells; the random-field null splits
    the positive and random neighbors in proportion to the other positive cells and the
    random points. Both are NaN for a cell with no neighbor.
    """
    other_positive = n_positive - value
    tests = {
        "labeling": hypergeom_test(
            positive_neighbors, n_cells - 1, other_positive, n_neighbors
        ),
        "random_field": hypergeom_test(
            positive_neighbors,
            other_positive + n_random,
            other_positive,
            positive_neighbors + random_neighbors,
        ),
    }
    no_neighbor = n_neighbors == 0
    return {
        null: tuple(np.where(no_neighbor, np.nan, out) for out in outs)
        for null, outs in tests.items()
    }


def benjamini_hochberg(p: np.ndarray) -> np.ndarray:
    """Benjamini-Hochberg q-values per marker over the cells whose p-value is not NaN."""
    order = np.argsort(p, axis=0)
    ranked = np.take_along_axis(p, order, axis=0)
    rank = np.arange(1, p.shape[0] + 1).reshape((-1,) + (1,) * (p.ndim - 1))
    scaled = ranked * np.count_nonzero(~np.isnan(p), axis=0) / rank
    monotone = np.flip(np.fmin.accumulate(np.flip(scaled, axis=0), axis=0), axis=0)
    q = np.empty_like(monotone)
    np.put_along_axis(q, order, np.minimum(monotone, 1.0), axis=0)
    return q
