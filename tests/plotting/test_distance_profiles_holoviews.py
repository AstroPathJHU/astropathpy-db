"""Tests for the interactive density profiles over distance to the tumor boundary."""

import panel as pn
import pytest

from astropathdb.logging.exceptions import DistanceProfileError
from astropathdb.plotting import TumorDistanceProfiles


class TestTumorDistanceProfiles:
    """Median and quantile band of a density over distance for each group of patients."""

    @pytest.fixture(autouse=True)
    def setup(self, distance_table):
        """Responders are colored blue and drawn before non-responders."""
        # pylint: disable=attribute-defined-outside-init
        self.colors = {"Responder": "#0072B2", "Non-Responder": "#D55E00"}
        self.profiles = TumorDistanceProfiles(distance_table, colors=self.colors)

    def test_profiles_summarize_each_group_when_none_selected(self):
        """Each group's samples give a median curve and an interquartile band per distance."""
        overlay = self.profiles.profiles()

        curves = [layer for layer in overlay if layer.group == "Curve"]
        assert [curve.label for curve in curves] == ["Responder (n=3)", "Non-Responder (n=1)"]
        assert curves[0].dimension_values("value").tolist() == [20, 150]
        assert curves[0].dimension_values("samples").tolist() == [3, 2]
        assert curves[0].dimension_values("group").tolist() == ["Responder (n=3)"] * 2
        assert curves[0].get_dimension("value").label == "density"
        band = next(layer for layer in overlay if layer.group == "Area")
        assert band.label == curves[0].label
        assert band.dimension_values("low").tolist() == [15, 125]
        assert band.dimension_values("high").tolist() == [30, 175]
        colors = [curve.opts.get().kwargs["color"] for curve in curves]
        assert colors == list(self.colors.values())
        assert overlay.opts.get().kwargs["title"] == "CD8"

    @pytest.mark.parametrize(
        ("selection", "first", "medians", "lows"),
        [
            ({"patients": [1, 4]}, "Responder (n=1)", [10, 100], [10, 100]),
            ({"groupby": "stage"}, "II (n=3)", [10, 50.5], [5.5, 25.75]),
            ({"groups": ["Non-Responder"]}, "Non-Responder (n=1)", [6, 50], [6, 50]),
            ({"value_col": "cells"}, "Responder (n=3)", [10, 37.5], [7.5, 31.25]),
            ({"band": (0, 1)}, "Responder (n=3)", [20, 150], [10, 100]),
        ],
        ids=["patients", "groupby", "groups", "value_col", "band"],
    )
    def test_profiles_follow_selection_when_given(
        self, distance_table, selection, first, medians, lows
    ):
        """Chosen patients, grouping, groups, density, or band redraw the first profile."""
        profiles = TumorDistanceProfiles(distance_table, colors=self.colors, **selection)

        overlay = profiles.profiles()
        curve = next(layer for layer in overlay if layer.group == "Curve")
        assert curve.label == first
        assert curve.dimension_values("value").tolist() == medians
        band = next(layer for layer in overlay if layer.group == "Area")
        assert band.dimension_values("low").tolist() == lows

    def test_opts_replace_defaults_when_given(self, distance_table):
        """An option given replaces its default in the profiles or the layout, not the rest."""
        profiles = TumorDistanceProfiles(
            distance_table, profile_opts={"width": 500}, layout_opts={"height": 200}
        )

        opts = profiles.profiles().opts.get().kwargs
        assert (opts["width"], opts["height"]) == (500, 300)
        opts = profiles.profile_layout().Overlay.I.opts.get().kwargs
        assert (opts["width"], opts["height"], opts["show_legend"]) == (330, 200, False)

    @pytest.mark.parametrize(
        ("phenotypes", "titles"),
        [([], ["CD8", "Tumor"]), (["Tumor"], ["Tumor"])],
        ids=["none-selected", "one-selected"],
    )
    def test_layout_draws_each_phenotype_when_selected(self, phenotypes, titles):
        """The layout holds the profiles of each chosen phenotype, or of all when none is."""
        self.profiles.phenotypes = phenotypes

        layout = self.profiles.profile_layout()
        assert [overlay.opts.get().kwargs["title"] for overlay in layout] == titles

    def test_panel_redraws_profiles_when_chosen_in_widgets(self):
        """The panel offers the table's choices, refills the groups, and shows the layout."""
        widgets, plots = self.profiles.plot_profiles()
        groupby, value_col, phenotype, groups, patients, _, show_layout, _ = widgets

        assert groupby.values == ["response", "stage"]
        assert value_col.values == ["density", "area", "cells"]
        assert phenotype.values == ["CD8", "Tumor"]
        assert isinstance(groups, pn.widgets.MultiChoice)
        assert groups.values == ["Responder", "Non-Responder"]
        assert patients.values == [1, 2, 3, 4, 5]
        groupby.value = "stage"
        assert groups.values == ["II", "III"]
        patients.value = [2, 4]
        curves = [layer for layer in plots[0].object[()] if layer.group == "Curve"]
        assert [curve.label for curve in curves] == ["III (n=2)"]
        assert not plots[1].visible
        show_layout.value = True
        assert plots[1].visible

    @pytest.mark.parametrize(
        ("column", "selector", "expected"),
        [("response", "groupby", "stage"), ("density", "value_col", "area")],
        ids=["groupby", "value_col"],
    )
    def test_init_takes_first_choice_when_default_missing(
        self, distance_table, column, selector, expected
    ):
        """Without ``response`` or ``density``, the first grouping or density is drawn."""
        profiles = TumorDistanceProfiles(distance_table.drop(columns=column))

        assert getattr(profiles, selector) == expected

    @pytest.mark.parametrize("column", ["sampleid", "phenotype", "distance"])
    def test_init_raises_when_column_missing(self, distance_table, column):
        """A table without a ``sampleid``, ``phenotype``, or ``distance`` column raises."""
        with pytest.raises(DistanceProfileError, match="lacks the columns"):
            TumorDistanceProfiles(distance_table.drop(columns=column))

    @pytest.mark.parametrize(
        "selection",
        [{"groupby": "phenotype"}, {"phenotype": "CD4"}, {"groups": ["Stable"]}],
        ids=["groupby", "phenotype", "groups"],
    )
    def test_init_raises_when_choice_outside_table(self, distance_table, selection):
        """A grouping, phenotype, or group the table does not offer raises."""
        with pytest.raises(ValueError, match="does not accept"):
            TumorDistanceProfiles(distance_table, **selection)
