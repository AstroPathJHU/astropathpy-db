"""Tests for the interactive Kaplan-Meier panel."""

import numpy as np
import pandas as pd
import pytest

from astropathdb.logging.exceptions import SurvivalCohortError
from astropathdb.plotting import KaplanMeier, kaplan_meier_plot


class TestKaplanMeier:
    """Survival curves of cohorts picked from a density table."""

    @pytest.fixture(autouse=True)
    def setup(self, density_table, survival_data):
        """Tumor places five samples as adverse prognosis and CD8 three as favorable."""
        # pylint: disable=attribute-defined-outside-init
        self.km = KaplanMeier(
            density_table,
            survival_data,
            time_col="months",
            event_col="died",
            mrank=0.2,
            adverse_prognosis_features=["Tumor;all"],
            favorable_prognosis_features=["CD8;all"],
            adverse_prognosis_cutoff=5,
            favorable_prognosis_cutoff=3,
        )

    def test_curves_are_product_limit_estimates_when_follow_up_censored(self):
        """Censored samples leave the risk set without a step; the title compares cohorts."""
        curves = self.km.survival_curves()
        adverse = curves["Adverse Prognosis"]

        assert adverse.dimension_values("time").tolist() == [0, 1, 2, 3, 4, 5]
        expected = [1, 4 / 5, 4 / 5, 8 / 15, 4 / 15, 4 / 15]
        np.testing.assert_allclose(adverse.dimension_values("survival"), expected, rtol=1e-12)
        title = curves.opts.get().kwargs["title"]
        assert (
            "Adverse Prognosis n=5, Favorable Prognosis n=3, Intermediate Prognosis n=0"
            in title
        )
        assert "p = 0.0831" in title

    @pytest.mark.parametrize(
        ("change", "expected"),
        [
            ({"adverse_prognosis_cutoff": 3}, [0, 1, 2, 3]),
            ({"mrank": 1.0}, [0, 4, 5, 6, 7, 8]),
        ],
        ids=["cutoff", "mrank"],
    )
    def test_adverse_prognosis_follows_parameter_when_changed(self, change, expected):
        """A new cutoff or fraction of fields regroups the samples behind the curves."""
        self.km.param.update(**change)

        adverse = self.km.survival_curves()["Adverse Prognosis"]
        assert adverse.dimension_values("time").tolist() == expected

    @pytest.mark.parametrize(
        ("at_init", "after_init"),
        [
            ({}, {"default_feature_groups_selector": "Default 1"}),
            ({"default_feature_groups_selector": "Default 1"}, {}),
        ],
        ids=["after_init", "at_init"],
    )
    def test_preset_selects_table_features_when_chosen(
        self, density_table, survival_data, at_init, after_init
    ):
        """The preset, chosen at or after init, selects its table features and no others."""
        km = KaplanMeier(
            density_table,
            survival_data,
            time_col="months",
            event_col="died",
            favorable_prognosis_features=["CD8;all"],
            **at_init,
        )
        km.param.update(**after_init)

        assert km.adverse_prognosis_features == ["Tumor;all"]
        assert km.favorable_prognosis_features == []

    def test_panel_titles_reason_when_cutoffs_exceed_samples(self):
        """Cutoffs past the sample count raise from the curves and title the panel's plot."""
        self.km.adverse_prognosis_cutoff = 9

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
        """A second density per sample, type, and fraction, or a second sample row, raises."""
        tables = {"density_table": density_table, "survival_data": survival_data}
        tables[repeated] = pd.concat([tables[repeated]] * 2)

        with pytest.raises(SurvivalCohortError, match=match):
            KaplanMeier(**tables, time_col="months", event_col="died")

    def test_init_raises_when_column_missing(self, density_table, survival_data):
        """A time column absent from the survival data raises."""
        with pytest.raises(SurvivalCohortError, match="not present"):
            KaplanMeier(density_table, survival_data, time_col="weeks", event_col="died")


class TestKaplanMeierPlot:
    """Kaplan-Meier curves built and returned in one call."""

    def test_panel_plots_returned_curves_when_dynamic(self, density_table, survival_data):
        """The panel plots the curves returned without ``dynamic``, at the largest fraction."""
        cohorts = {
            "adverse_prognosis_features": ("Tumor;all",),
            "adverse_prognosis_cutoff": 5,
            "favorable_prognosis_cutoff": 3,
        }
        curves = kaplan_meier_plot(
            density_table, survival_data, "months", "died", **cohorts, dynamic=False
        )
        panel = kaplan_meier_plot(density_table, survival_data, "months", "died", **cohorts)

        adverse = curves["Adverse Prognosis"]
        assert adverse.dimension_values("time").tolist() == [0, 4, 5, 6, 7, 8]
        title = panel[1].object[()].opts.get().kwargs["title"]
        assert title == curves.opts.get().kwargs["title"]
