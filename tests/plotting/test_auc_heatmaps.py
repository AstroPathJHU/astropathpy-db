"""Tests for the hotspot AUC heatmap."""

import matplotlib.pyplot as plt
import pandas as pd
import pytest

from astropathdb.plotting import HotspotAUCHeatmap


class TestHotspotAUCHeatmap:
    """A heatmap of AUC per cell group across the fraction of HPFs."""

    def test_show_draws_default_figure_when_no_axes_given(self, auc_data):
        """Without an axes, the heatmap builds a white 3 x 4 inch figure in its default style."""
        fig, ax = HotspotAUCHeatmap(auc_data).show()
        cbar = ax.collections[0].colorbar

        assert tuple(fig.get_size_inches()) == (3, 4)
        assert fig.get_facecolor() == (1, 1, 1, 1)
        assert (ax.get_title(), ax.get_xlabel(), ax.get_ylabel()) == ("PD1", "% of HPFs", "")
        assert cbar.ax.get_ylabel() == "AUC"
        assert cbar.ax.yaxis.label.get_fontfamily() == ["arial"]
        assert cbar.mappable.get_clim() == (0.5, 0.75)
        assert cbar.mappable.get_cmap().name == "Spectral_r"

    def test_show_draws_on_given_axes_when_ax_passed(self, auc_data):
        """A caller's axes is drawn on and returned with its figure."""
        fig, ax = plt.subplots()
        assert HotspotAUCHeatmap(auc_data, ax=ax).show() == (fig, ax)

    def test_ylabels_name_mapped_groups_when_defaults_apply(self, auc_data):
        """Rows show default group names, the marker's sign, and its tertile as math text."""
        _, ax = HotspotAUCHeatmap(auc_data).show()
        expected = ["$CD8^{-}FoxP3^{-}PD1^{mid}$", "$FoxP3^{+}CD8^{+}PD1^{neg}$"]
        assert [label.get_text() for label in ax.get_yticklabels()] == expected

    def test_ylabels_keep_group_keys_when_mapping_empty(self):
        """An empty mapping leaves group keys as given; halves read as low and high."""
        index = ["Other;PD1+;PD1:1of2", "Other;PD1+;PD1:2of2"]
        auc_data = pd.DataFrame(0.6, index=index, columns=[0.5])
        _, ax = HotspotAUCHeatmap(auc_data, group_mapping={}, ntiles=2).show()
        expected = ["$Other^{+}PD1^{low}$", "$Other^{+}PD1^{high}$"]
        assert [label.get_text() for label in ax.get_yticklabels()] == expected

    def test_ylabels_name_quartiles_when_four_tiles(self):
        """Four tiles read as quartiles Q1 to Q4."""
        index = [f"CD3;PD1+;PD1:{tile}of4" for tile in range(1, 5)]
        auc_data = pd.DataFrame(0.6, index=index, columns=[0.5])
        _, ax = HotspotAUCHeatmap(auc_data, ntiles=4).show()
        expected = [
            "$CD3^{+}PD1^{Q1}$",
            "$CD3^{+}PD1^{Q2}$",
            "$CD3^{+}PD1^{Q3}$",
            "$CD3^{+}PD1^{Q4}$",
        ]
        assert [label.get_text() for label in ax.get_yticklabels()] == expected

    @pytest.mark.parametrize(
        ("options", "expected"),
        [
            ({}, ["0", "1", "29", "50", "57"]),
            ({"add_zeros": False, "aspercent": False}, ["0.01", "0.29", "0.5", "0.57"]),
        ],
        ids=["defaults", "fractions"],
    )
    def test_xticks_sorted_when_options_vary(self, auc_data, options, expected):
        """Columns sort ascending; by default an empty 0 column leads and fractions read as %."""
        before = auc_data.copy()
        heatmap = HotspotAUCHeatmap(auc_data, heatmap_kwargs={"xticklabels": True}, **options)
        _, ax = heatmap.show()

        assert [label.get_text() for label in ax.get_xticklabels()] == expected
        pd.testing.assert_frame_equal(auc_data, before)

    def test_overrides_replace_named_defaults_when_given(self, auc_data):
        """Caller styling replaces each default it names; the defaults it omits still apply."""
        heatmap = HotspotAUCHeatmap(
            auc_data,
            metric="ROC AUC",
            heatmap_kwargs={"cmap": "viridis", "vmin": 0, "vmax": 1},
            fig_kwargs={"figsize": (5, 2)},
            title="PD-1 hotspots",
        )
        fig, ax = heatmap.show()
        cbar = ax.collections[0].colorbar

        assert tuple(fig.get_size_inches()) == (5, 2)
        assert fig.get_facecolor() == (1, 1, 1, 1)
        assert (ax.get_title(), ax.get_xlabel()) == ("PD-1 hotspots", "% of HPFs")
        assert cbar.ax.get_ylabel() == "ROC AUC"
        assert cbar.mappable.get_clim() == (0, 1)
        assert cbar.mappable.get_cmap().name == "viridis"

    def test_colorbar_keeps_rc_font_when_fontsize_none(self, auc_data):
        """With font sizing turned off, the colorbar label keeps Matplotlib's font family."""
        _, ax = HotspotAUCHeatmap(auc_data, fontsize=None).show()
        label = ax.collections[0].colorbar.ax.yaxis.label
        assert label.get_fontfamily() == plt.rcParams["font.family"]
