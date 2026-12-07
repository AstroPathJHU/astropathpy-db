"""Tests for the cell-level Moran's I statistics."""

from math import comb

import esda
import numpy as np
import pytest
from libpysal.weights import DistanceBand
from scipy.spatial import cKDTree

from astropathdb.analysis.spatial import _statistics as st

THRESHOLD = 8.0


def _lag(xy: np.ndarray, value: np.ndarray) -> np.ndarray:
    """Plain mean of the values of the neighbors within the threshold that have a value."""
    pairs = cKDTree(xy).query_pairs(THRESHOLD, output_type="ndarray")
    i, j = np.vstack([pairs, pairs[:, ::-1]]).T
    has_value = ~np.isnan(value[j])
    k = np.bincount(i, weights=has_value, minlength=len(xy))
    total = np.bincount(i, weights=np.where(has_value, value[j], 0.0), minlength=len(xy))
    lag = np.full(len(xy), np.nan)
    return np.divide(total, k, out=lag, where=k > 0)


def _enumerated_p(observed: int, population: int, successes: int, draws: int):
    """Twice the smaller hypergeometric tail, enumerated with binomial coefficients."""
    pmf = [
        comb(successes, s) * comb(population - successes, draws - s) / comb(population, draws)
        for s in range(draws + 1)
    ]
    return min(1.0, 2 * min(sum(pmf[: observed + 1]), sum(pmf[observed:])))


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


class TestMoransI:
    """Global and local Moran's I agree with esda on a binary distance band."""

    @staticmethod
    def _esda_weights(xy: np.ndarray) -> DistanceBand:
        """Row-standardized binary distance band built by libpysal."""
        w = DistanceBand(xy, THRESHOLD, binary=True, silence_warnings=True)
        w.transform = "r"
        return w

    def test_global_matches_esda_when_from_sums(self, cells):
        """Additive sums give esda's Moran's I on the cells with a value."""
        xy, value = cells
        valid = ~np.isnan(value)
        expected = esda.Moran(value[valid], self._esda_weights(xy[valid]), permutations=0).I
        lag = _lag(xy, value)
        with_neighbor = valid & ~np.isnan(lag)

        from_sums = st.morans_i_from_sums(
            n=valid.sum(),
            sum_value=np.nansum(value),
            sum_squares=np.nansum(value**2),
            n_with_neighbors=with_neighbor.sum(),
            sum_value_lag=(value * lag)[with_neighbor].sum(),
            sum_lag=lag[with_neighbor].sum(),
            sum_value_with_neighbors=value[with_neighbor].sum(),
        )

        assert from_sums == pytest.approx(expected, rel=1e-12)

    def test_local_matches_esda_when_cells_have_neighbors(self, cells):
        """z, lag and quadrant match esda; local I is esda's scaled by n / (n - 1)."""
        xy, value = cells
        valid = ~np.isnan(value)
        w = self._esda_weights(xy[valid])
        local = esda.Moran_Local(value[valid], w, permutations=0)

        z, standardized_lag, local_i, quadrant = st.local_morans_i(value, _lag(xy, value))

        has_neighbor = np.asarray(w.sparse.sum(axis=1)).ravel() > 0
        lag_of_z, local_lag = (w.sparse @ local.z)[has_neighbor], standardized_lag[valid]
        # esda scales by n - 1 over the sum of squares; the population variance divides by n.
        scaled = local_i[valid] * (valid.sum() - 1) / valid.sum()
        assert (~has_neighbor).sum() >= 2
        np.testing.assert_allclose(z[valid], local.z, rtol=1e-12)
        np.testing.assert_allclose(local_lag[has_neighbor], lag_of_z, rtol=1e-9)
        np.testing.assert_allclose(scaled[has_neighbor], local.Is[has_neighbor], rtol=1e-9)
        np.testing.assert_array_equal(
            quadrant[valid], np.array(["", "HH", "LH", "LL", "HL"])[local.q * has_neighbor]
        )
        assert np.isnan(np.stack([local_lag, scaled])[:, ~has_neighbor]).all()
        assert np.isnan(np.stack([z, standardized_lag, local_i])[:, ~valid]).all()
        assert set(quadrant[~valid]) <= {""}

    @pytest.mark.parametrize("constant", [0.0, 1.0], ids=["all-zero", "all-positive"])
    def test_statistics_are_nan_when_marker_has_zero_variance(self, constant):
        """A constant marker gives NaN global and local values and no quadrant."""
        value = np.full((4, 2), constant)
        lag = np.array([[constant] * 2, [constant] * 2, [np.nan] * 2, [constant] * 2])

        z, standardized_lag, local_i, quadrant = st.local_morans_i(value, lag)
        from_sums = st.morans_i_from_sums(
            n=np.array([4, 4]),
            sum_value=np.full(2, 4 * constant),
            sum_squares=np.full(2, 4 * constant),
            n_with_neighbors=np.array([3, 3]),
            sum_value_lag=np.full(2, 3 * constant),
            sum_lag=np.full(2, 3 * constant),
            sum_value_with_neighbors=np.full(2, 3 * constant),
        )

        assert np.isnan(from_sums).all()
        assert np.isnan(np.stack([z, standardized_lag, local_i])).all()
        assert set(quadrant.ravel()) == {""}


class TestSignificance:
    """Exact hypergeometric tests of a 0/1 value and their false discovery rate."""

    @pytest.mark.parametrize(
        ("observed", "p", "excess"),
        [(1, 0.6, -0.8), (2, 1.0, 0.2), (3, 0.2, 1.2)],
        ids=["low", "mid", "high"],
    )
    def test_p_doubles_smaller_tail_when_drawing_3_of_5(self, observed, p, excess):
        """3 of 5 with 3 successes: excess is S - 1.8; ``P(S >= 2) = 0.7``, ``P(S <= 2) = 0.9``."""
        assert st.hypergeom_test(observed, 5, 3, 3) == pytest.approx((p, excess))

    def test_binary_p_values_match_enumeration_when_cells_have_neighbors(self):
        """Both nulls match enumerated tails and hand-worked excesses; no neighbor is NaN."""
        value, k = np.array([1, 0, 0, 1, 0]), np.array([3, 2, 0, 4, 1])
        s, r = np.array([1, 2, 0, 2, 0]), np.array([2, 0, 1, 3, 0])
        n_positive, n_cells, n_random = 3, 6, 4
        cases = list(zip(value, k, s, r, strict=True))
        labeling = [_enumerated_p(si, 5, 3 - xi, ki) for xi, ki, si, _ in cases]
        field = [_enumerated_p(si, 7 - xi, 3 - xi, si + ri) for xi, _, si, ri in cases]

        tests = st.binary_p_values(
            value=value,
            n_neighbors=k,
            positive_neighbors=s,
            random_neighbors=r,
            n_positive=n_positive,
            n_cells=n_cells,
            n_random=n_random,
        )

        assert list(tests) == ["labeling", "random_field"]
        expected = np.where(k > 0, labeling, np.nan)
        np.testing.assert_allclose(tests["labeling"][0], expected, rtol=1e-12)
        expected = np.where(k > 0, field, np.nan)
        np.testing.assert_allclose(tests["random_field"][0], expected, rtol=1e-12)
        # Labeling: s - k(3 - x)/5; random field: s - (s + r)(3 - x)/(7 - x).
        expected = [-0.2, 0.8, np.nan, 0.4, -0.6]
        np.testing.assert_allclose(tests["labeling"][1], expected, rtol=0, atol=1e-12)
        expected = [0.0, 8 / 7, np.nan, 1 / 3, 0.0]
        np.testing.assert_allclose(tests["random_field"][1], expected, rtol=0, atol=1e-12)

    def test_benjamini_hochberg_ranks_each_marker_when_p_has_gaps(self):
        """q-values rank within each marker over its non-NaN p-values; NaN stays NaN."""
        p = np.array([[0.01, 0.04, 0.03, np.nan, 0.2], [0.5, np.nan, np.nan, 0.01, 0.02]]).T
        expected = [[0.04, 0.16 / 3, 0.16 / 3, np.nan, 0.2], [0.5, np.nan, np.nan, 0.03, 0.03]]

        np.testing.assert_allclose(st.benjamini_hochberg(p).T, expected, rtol=1e-12)
