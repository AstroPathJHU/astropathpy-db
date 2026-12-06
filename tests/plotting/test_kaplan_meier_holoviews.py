"""Tests for the interactive Kaplan-Meier panel."""

import numpy as np
import pandas as pd
import pytest

from astropathdb.logging.exceptions import SurvivalCohortError
from astropathdb.plotting import KaplanMeier


class TestKaplanMeier:
    """Survival curves of cohorts picked from a density table."""

    @pytest.fixture(autouse=True)
    def setup(self, density_table, survival_data):
        """Tumor places five samples in the bad cohort and CD8 three in the good cohort."""
        # pylint: disable=attribute-defined-outside-init
        self.km = KaplanMeier(
            density_table,
            survival_data,
            time_col="months",
            event_col="died",
            mrank=0.2,
            bad_cohort_features=["Tumor;all"],
            good_cohort_features=["CD8;all"],
            bad_cohort_cutoff=5,
            good_cohort_cutoff=3,
        )

    def test_curves_are_product_limit_estimates_when_follow_up_censored(self):
        """Censored samples leave the risk set without a step; the title compares cohorts."""
        curves = self.km.survival_curves()
        bad = curves["Bad Cohort"]

        assert bad.dimension_values("time").tolist() == [0, 1, 2, 3, 4, 5]
        expected = [1, 4 / 5, 4 / 5, 8 / 15, 4 / 15, 4 / 15]
        np.testing.assert_allclose(bad.dimension_values("survival"), expected, rtol=1e-12)
        title = curves.opts.get().kwargs["title"]
        assert "Bad Cohort n=5, Good Cohort n=3, Intermediate Cohort n=0" in title
        assert "p = 0.0831" in title

    @pytest.mark.parametrize(
        ("change", "expected"),
        [({"bad_cohort_cutoff": 3}, [0, 1, 2, 3]), ({"mrank": 1.0}, [0, 4, 5, 6, 7, 8])],
        ids=["cutoff", "mrank"],
    )
    def test_bad_cohort_follows_parameter_when_changed(self, change, expected):
        """A new cutoff or fraction of fields regroups the samples behind the curves."""
        self.km.param.update(**change)

        bad = self.km.survival_curves()["Bad Cohort"]
        assert bad.dimension_values("time").tolist() == expected

    def test_preset_selects_table_features_when_chosen(self):
        """The preset selects its features that the density table holds and no others."""
        self.km.default_feature_groups_selector = "Default 1"

        assert self.km.bad_cohort_features == ["Tumor;all"]
        assert self.km.good_cohort_features == []

    def test_panel_titles_reason_when_cutoffs_exceed_samples(self):
        """Cutoffs past the sample count raise from the curves and title the panel's plot."""
        self.km.bad_cohort_cutoff = 9

        with pytest.raises(SurvivalCohortError, match="Cutoffs must be"):
            self.km.survival_curves()
        plot = self.km.plot_survival()[1].object[()]
        assert "Cutoffs must be" in plot.opts.get().kwargs["title"]

    @pytest.mark.parametrize(
        ("repeated", "match"),
        [("density_table", "more than one density"), ("survival_data", "more than one row")],
    )
    def test_init_raises_when_table_repeats_rows(
        self, density_table, survival_data, repeated, match
    ):
        """A second density per sample, type, and fraction, or a second row per sample, raises."""
        tables = {"density_table": density_table, "survival_data": survival_data}
        tables[repeated] = pd.concat([tables[repeated]] * 2)

        with pytest.raises(SurvivalCohortError, match=match):
            KaplanMeier(**tables, time_col="months", event_col="died")

    def test_init_raises_when_column_missing(self, density_table, survival_data):
        """A time column absent from the survival data raises."""
        with pytest.raises(SurvivalCohortError, match="not present"):
            KaplanMeier(density_table, survival_data, time_col="weeks", event_col="died")
