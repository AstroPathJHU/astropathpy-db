"""Tests for Moran's I from the AstroPath neighbor tables.

Expected values come from each sample's downloaded cell (and random point) positions, with
neighbors found by a k-d tree and the statistics computed with SciPy, not from SQL.
"""

import numpy as np
import pandas as pd
import pytest

import astropathdb.analysis.spatial.morans_i as morans_i_module
from astropathdb.analysis import get_local_morans_i, get_morans_i, label_local_morans_i
from astropathdb.logging.exceptions import MoransIInputError


class TestGetMoransI:
    """Global Moran's I per sample and marker."""

    def test_positivity_matches_reference_when_two_samples(self, astrodb_apmifwsi001_dr2):
        """Sample 27's CD8 at 15 µm is 0.223914; rows run by sample, then panel order."""
        out = get_morans_i(astrodb=astrodb_apmifwsi001_dr2, sampleid=[71, 27], distance=15)

        columns = ["sampleid", "marker", "distance", "n", "n_with_neighbors", "mean"]
        assert list(out.columns) == [*columns, "morans_i"]
        markers = ["CD8", "FoxP3", "Tumor", "CD163", "FoxP3CD8", "PDL1", "PD1"]
        assert out["sampleid"].tolist() == [27] * 7 + [71] * 7
        assert out["marker"].tolist() == markers * 2
        assert list(out["marker"].cat.categories) == markers
        assert out["distance"].tolist() == [15.0] * 14
        assert out["n"].tolist() == [63556] * 7 + [44390] * 7
        assert out["n_with_neighbors"].tolist() == [63203] * 7 + [44105] * 7
        expected = [0.22391401, 0.10423904, 0.32981757, 0.13298454, 0.01480195, 0.46688471]
        expected += [0.41380853, 0.11942238, 0.04529200, 0.52451727, 0.25872864, -0.00008221]
        expected += [0.39669924, 0.18009652]
        np.testing.assert_allclose(out["morans_i"], expected, rtol=0, atol=1e-8)
        expected = [0.01844043, 0.01164328, 0.64725596, 0.09229656, 0.00129020, 0.04361508]
        expected += [0.05646988, 0.00939401, 0.00702861, 0.60612751, 0.08303672, 0.00009011]
        expected += [0.05742284, 0.03322820]
        np.testing.assert_allclose(out["mean"], expected, rtol=0, atol=1e-8)

    def test_intensity_uses_every_stored_pair_when_no_distance(self, astrodb_apmifwsi001_dr2):
        """Without a distance, every pair under 50 pixels is used and reported in microns."""
        out = get_morans_i(
            astrodb=astrodb_apmifwsi001_dr2, sampleid=[27, 71], value="intensity"
        )

        assert out["marker"].tolist() == ["PDL1", "CD8", "FoxP3", "Tumor", "PD1", "CD163"] * 2
        np.testing.assert_allclose(out["distance"], 24.93675, rtol=0, atol=1e-9)
        assert out["n_with_neighbors"].tolist() == [63524] * 6 + [44374] * 6
        expected = [0.67349981, 0.65482478, 0.45783042, 0.43576653, 0.58781057, 0.30310490]
        expected += [0.64746149, 0.38262847, 0.27556151, 0.59797643, 0.39532859, 0.50932038]
        np.testing.assert_allclose(out["morans_i"], expected, rtol=0, atol=1e-8)
        expected = [0.77243860, 0.24284866, 0.92286878, 2.84470300, 1.70454667, 1.04351979]
        expected += [0.76765512, 0.24268508, 0.66863407, 2.37134213, 1.09170352, 0.72882826]
        np.testing.assert_allclose(out["mean"], expected, rtol=0, atol=1e-8)

    def test_intensity_sums_chunks_when_neighbors_lack_value(self, astrodb_wsi02, mocker):
        """Over 500-cell chunks, a neighbor with no intensity counts for no cell."""
        mocker.patch.object(morans_i_module, "_CHUNK_CELLS", 500)

        out = get_morans_i(astrodb=astrodb_wsi02, sampleid=104, value="intensity", distance=15)

        assert out["n"].tolist() == [2877, 2877, 2877, 2870, 2877, 2877]
        assert out["n_with_neighbors"].tolist() == [2814, 2814, 2814, 2807, 2814, 2814]
        expected = [0.75493296, 0.49564330, 0.25390022, 0.81792310, 0.52915341, 0.62494091]
        np.testing.assert_allclose(out["morans_i"], expected, rtol=0, atol=1e-8)
        expected = [1.47980700, 0.36431987, 0.83616241, 2.95270969, 1.70205286, 0.88671368]
        np.testing.assert_allclose(out["mean"], expected, rtol=0, atol=1e-8)

    def test_markers_follow_panel_order_when_selected(self, astrodb_apmifwsi001_dr2):
        """Selected markers return in panel order, with the values of the full panel."""
        out = get_morans_i(
            astrodb=astrodb_apmifwsi001_dr2, sampleid=71, marker=["PD1", "CD8"], distance=15
        )

        assert out["marker"].tolist() == ["CD8", "PD1"]
        np.testing.assert_allclose(out["morans_i"], [0.11942238, 0.18009652], atol=1e-8)

    @pytest.mark.parametrize(
        ("arguments", "match"),
        [
            ({"value": "area"}, "value must be one of"),
            ({"distance": 0}, "must be above 0"),
            ({"distance": -5.0}, "must be above 0"),
            ({"marker": ["CD8", "CD4"]}, "panel"),
            ({"distance": 24.94}, "neighbor cap"),
            ({"sampleid": [27, 9999]}, "database"),
        ],
        ids=["value", "zero-distance", "negative-distance", "marker", "cap", "sample"],
    )
    def test_raises_when_input_is_invalid(self, astrodb_apmifwsi001_dr2, arguments, match):
        """An unknown value, sample or marker, or a distance out of range is refused."""
        kwargs = {"sampleid": 27} | arguments
        with pytest.raises(MoransIInputError, match=match):
            get_morans_i(astrodb=astrodb_apmifwsi001_dr2, **kwargs)


class TestGetLocalMoransI:
    """Local Moran's I per cell and marker, on the 2,877 cells of ``wsi02`` sample 104."""

    @pytest.fixture(autouse=True)
    def setup(self, mocker):
        """Split the sample into 500-cell chunks, so neighbors cross chunk boundaries."""
        mocker.patch.object(morans_i_module, "_CHUNK_CELLS", 500)

    def test_positivity_matches_kdtree_reference_when_every_pair(self, astrodb_wsi02):
        """Statistics, quadrants, both tests, and named cells match a k-d tree."""
        out = get_local_morans_i(astrodb=astrodb_wsi02, sampleid=104)

        columns = ["sampleid", "cellid", "px", "py", "marker", "distance", "value", "z", "lag"]
        columns += ["local_i", "quadrant", "n_neighbors", "n_random", "p_labeling"]
        columns += ["q_labeling", "excess_labeling", "p_random_field", "q_random_field"]
        assert list(out.columns) == [*columns, "excess_random_field"]
        markers = ["CD8", "FoxP3", "Tumor", "CD163", "FoxP3CD8", "PDL1", "PD1"]
        assert list(out["marker"].cat.categories) == markers
        assert list(out["quadrant"].cat.categories) == ["HH", "LH", "LL", "HL"]
        assert out.groupby("marker", observed=True).size().tolist() == [2877] * 7
        assert (out.groupby("marker", observed=True)["cellid"].diff().dropna() > 0).all()
        assert out["marker"].is_monotonic_increasing
        np.testing.assert_allclose(out["distance"], 24.93675, rtol=0, atol=1e-5)
        assert out.groupby("marker", observed=True)["n_random"].sum().tolist() == [33027] * 7
        means = out.groupby("marker", observed=True)["local_i"].mean()
        expected = [0.03257915, 0.00363816, 0.52874139, 0.12204105, -0.00075680, 0.28988831]
        np.testing.assert_allclose(means, [*expected, 0.03702619], rtol=0, atol=1e-8)
        counts = out.groupby("marker", observed=True)["quadrant"].value_counts().unstack()
        expected = [[31, 628, 2169, 47], [5, 392, 2445, 33], [973, 299, 1445, 158]]
        expected += [[108, 862, 1855, 50], [0, 24, 2849, 2], [440, 632, 1647, 156]]
        expected += [[111, 1061, 1619, 84]]
        assert counts[["HH", "LH", "LL", "HL"]].to_numpy().tolist() == expected
        significant = out[["q_labeling", "q_random_field"]].le(0.05).groupby(out["marker"])
        expected = [[2, 0], [0, 0], [991, 117], [25, 16], [0, 0], [247, 172], [2, 8]]
        assert significant.sum().to_numpy().tolist() == expected
        #
        named = [(104000100006, "Tumor"), (104000200198, "PDL1"), (104000300513, "Tumor")]
        rows = out.set_index(["cellid", "marker"]).loc[named]
        columns = ["value", "z", "lag", "n_neighbors", "n_random", "p_labeling"]
        columns += ["p_random_field", "excess_labeling", "excess_random_field"]
        expected = [
            [0, -0.804839, -0.684409, 17, 13, 0.004811, 0.138150, -5.685327, -2.857247]
        ]
        expected += [[1, 1.956318, 1.031012, 16, 11, 0.000636, 0.001875, 6.689847, 6.499019]]
        expected += [[0, -0.804839, np.nan, 0, 4, np.nan, np.nan, np.nan, np.nan]]
        np.testing.assert_allclose(rows[columns].to_numpy(float), expected, rtol=0, atol=1e-6)
        assert rows["quadrant"].iloc[:2].tolist() == ["LL", "HH"]
        assert pd.isna(rows["quadrant"].iloc[2])

    def test_intensity_matches_kdtree_reference_when_distance(self, astrodb_wsi02):
        """Intensity statistics match a k-d tree; a cell or neighbor with no intensity is out."""
        out = get_local_morans_i(
            astrodb=astrodb_wsi02, sampleid=104, value="intensity", distance=15
        )

        columns = ["sampleid", "cellid", "px", "py", "marker", "distance", "value", "z", "lag"]
        assert list(out.columns) == [*columns, "local_i", "quadrant", "n_neighbors"]
        markers = ["PDL1", "CD8", "FoxP3", "Tumor", "PD1", "CD163"]
        assert list(out["marker"].cat.categories) == markers
        assert out["distance"].unique().tolist() == [15.0]
        by_marker = out.groupby("marker", observed=True)
        assert by_marker.size().tolist() == [2877, 2877, 2877, 2870, 2877, 2877]
        expected = [11702, 11702, 11702, 11620, 11702, 11702]
        assert by_marker["n_neighbors"].sum().tolist() == expected
        expected = [0.75493296, 0.49564330, 0.25390022, 0.81792310, 0.52915341, 0.62494091]
        np.testing.assert_allclose(by_marker["local_i"].mean(), expected, rtol=0, atol=1e-5)
        counts = by_marker["quadrant"].value_counts().unstack()
        expected = [[1208, 314, 1069, 223], [490, 367, 1810, 147], [715, 401, 1400, 298]]
        expected += [[1259, 157, 1269, 122], [948, 387, 1273, 206], [1061, 334, 1199, 220]]
        assert counts[["HH", "LH", "LL", "HL"]].to_numpy().tolist() == expected


class TestLabelLocalMoransI:
    """Each row's quadrant where its test is significant, ``ns`` elsewhere."""

    @pytest.fixture
    def local(self) -> pd.DataFrame:
        """Eight rows; row 2 has no neighbor, and row 3 is ``HL`` against a positive excess."""
        frame = pd.DataFrame(
            {
                "quadrant": ["HH", "LL", None, "HL", "LH", "HH", "LL", None],
                "q_labeling": [0.01, 0.2, np.nan, 0.04, 0.5, 0.01, 0.03, np.nan],
                "q_random_field": [0.2, 0.01, np.nan, 0.04, 0.01, 0.5, 0.03, np.nan],
                "excess_labeling": [1, -1, np.nan, -1, 1, 1, -1, np.nan],
                "excess_random_field": [1, -1, np.nan, 0.5, 1, 1, -1, np.nan],
            },
            index=pd.RangeIndex(10, 18),
        )
        frame["quadrant"] = pd.Categorical(frame["quadrant"], ["HH", "LH", "LL", "HL"])
        return frame

    @pytest.mark.parametrize(
        ("arguments", "expected"),
        [
            ({}, ["ns", "LL", "ns", "ns", "LH", "ns", "LL", "ns"]),
            ({"null": "labeling"}, ["HH", "ns", "ns", "HL", "ns", "HH", "LL", "ns"]),
            (
                {"null": "labeling", "alpha": 0.02},
                ["HH", "ns", "ns", "ns", "ns", "HH", "ns", "ns"],
            ),
        ],
        ids=["random-field", "labeling", "alpha"],
    )
    def test_keeps_quadrant_when_significant_and_excess_agrees(
        self, local, arguments, expected
    ):
        """A quadrant stands where q is at most ``alpha`` and the excess has its neighbor side."""
        out = label_local_morans_i(local, **arguments)

        assert out.tolist() == expected
        assert list(out.cat.categories) == ["HH", "LH", "LL", "HL", "ns"]
        assert out.index.equals(local.index)

    @pytest.mark.parametrize(
        ("null", "drop", "match"),
        [("other", [], "null must be one of"), ("labeling", ["q_labeling"], "positivity")],
        ids=["unknown-null", "no-q-values"],
    )
    def test_raises_when_null_unknown_or_q_values_missing(self, local, null, drop, match):
        """An unknown null, or a frame without the null's q-values, is refused."""
        with pytest.raises(MoransIInputError, match=match):
            label_local_morans_i(local.drop(columns=drop), null=null)
