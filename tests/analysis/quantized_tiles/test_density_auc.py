"""Tests for the AUC of a density table between two sample groups."""

import numpy as np

from astropathdb.analysis import estimate_density_table_auc


class TestEstimateDensityTableAUC:
    """AUC of each density between the samples of group 1 and group 0."""

    def test_auc_scores_marker_rows_when_no_filter_applies(self, hotspot_data, groups_df):
        """A marker without preset filters scores each of its rows and no other marker's."""
        auc = estimate_density_table_auc(hotspot_data, groups_df, expression_marker="lag3")

        expected = ["CD8;LAG3+", "CD8;LAG3+;LAG3:1of3", "CD8;LAG3+;LAG3:3of3", "CD8;LAG3-"]
        assert list(auc.index) == expected
        np.testing.assert_array_equal(auc[0.5], [1.0, 0.75, 0.25, 0.0])

    def test_auc_scores_marker_rows_when_table_has_no_quantile_rows(
        self, hotspot_data, groups_df
    ):
        """A table that holds no quantile row scores the positive and the negative rows."""
        binary_rows = hotspot_data[~hotspot_data["mytype"].str.contains(":")]
        auc = estimate_density_table_auc(binary_rows, groups_df, expression_marker="lag3")

        assert list(auc.index) == ["CD8;LAG3+", "CD8;LAG3-"]
        np.testing.assert_array_equal(auc[0.5], [1.0, 0.0])

    def test_rows_run_high_to_negative_when_quantile_filter(self, hotspot_data, groups_df):
        """Quantile-filtered rows run from the highest quantile to the negative row.

        The positive row without a quantile is dropped; the caller's list is left as given.
        """
        filters = ["quantile"]
        auc = estimate_density_table_auc(
            hotspot_data, groups_df, expression_marker="lag3", group_filters=filters
        )

        assert list(auc.index) == ["CD8;LAG3+;LAG3:3of3", "CD8;LAG3+;LAG3:1of3", "CD8;LAG3-"]
        assert filters == ["quantile"]
