"""Tests for the Moran scatter plots and the group comparison of Moran's I."""

import holoviews as hv
import numpy as np
import pandas as pd
import pytest

from astropathdb.plotting import plot_morans_i_groups, plot_morans_i_scatter


@pytest.fixture(scope="module", autouse=True)
def bokeh():
    """Load the bokeh backend that HoloViews options need."""
    hv.extension("bokeh", logo=False)


class TestPlotMoransIScatter:
    """Moran scatter panels per sample and marker."""

    def test_slope_is_mean_local_i_when_panels_per_sample_and_marker(self):
        """Each panel's line has slope Moran's I, the mean local I over cells with neighbors."""
        rows = [
            (5, "CD8", 1.0, 1.0, "HH"),
            (5, "CD8", -1.0, -0.5, "LL"),
            (5, "FoxP3", 1.0, 1.0, "HH"),
            (5, "FoxP3", 2.0, 0.5, "HH"),
            (27, "CD8", 1.0, 0.5, "HH"),
            (27, "CD8", -0.5, -1.0, "LL"),
            (27, "CD8", 2.0, np.nan, None),
            (27, "CD8", 1.5, -0.4, "HL"),
            (27, "FoxP3", -1.0, 1.0, "LH"),
            (27, "FoxP3", 1.0, 2.0, "HH"),
            (27, "FoxP3", -2.0, -0.5, "LL"),
            (27, "FoxP3", 0.5, np.nan, None),
        ]
        local = pd.DataFrame(rows, columns=["sampleid", "marker", "z", "lag", "quadrant"])
        local["marker"] = pd.Categorical(local["marker"], categories=["CD8", "FoxP3"])
        local["quadrant"] = pd.Categorical(local["quadrant"], ["HH", "LH", "LL", "HL"])
        local["local_i"] = local["z"] * local["lag"]

        layout = plot_morans_i_scatter(local)

        expected = [
            "CD8, sample 5, I = 0.750",
            "FoxP3, sample 5, I = 1.000",
            "CD8, sample 27, I = 0.133",
            "FoxP3, sample 27, I = 0.667",
        ]
        assert [panel.label for panel in layout] == expected
        slopes = [el.slope for panel in layout for el in panel if isinstance(el, hv.Slope)]
        assert slopes == pytest.approx([0.75, 1.0, 0.4 / 3, 2 / 3])
        hv.render(layout)


class TestPlotMoransIGroups:
    """Moran's I per marker, by group of samples."""

    def test_points_carry_group_and_value_when_sample_grouped(self):
        """Each marker's panel holds its samples under their group; ungrouped samples drop."""
        morans_i = pd.DataFrame(
            {
                "sampleid": [5, 5, 27, 27, 71, 71],
                "marker": pd.Categorical(["CD8", "FoxP3"] * 3),
                "n": [10, 10, 20, 20, 30, 30],
                "mean": [0.1, 0.2, 0.3, 0.4, 0.5, 0.6],
                "morans_i": [0.21, 0.22, 0.31, 0.32, 0.41, 0.42],
            }
        )
        groups = pd.Series({5: "responder", 27: "non-responder"})

        layout = plot_morans_i_groups(morans_i, groups)

        assert [panel.label for panel in layout] == ["CD8", "FoxP3"]
        cd8 = layout[0]
        assert list(cd8.keys()) == ["non-responder", "responder"]
        responder = cd8["responder"]
        assert responder.data[["sampleid", "morans_i"]].to_numpy().tolist() == [[5, 0.21]]
        assert [dim.name for dim in responder.vdims] == ["morans_i", "sampleid", "n", "mean"]
        assert cd8["non-responder"].data["sampleid"].tolist() == [27]
        assert layout[1]["non-responder"].data["morans_i"].tolist() == [0.32]
        hv.render(layout)
