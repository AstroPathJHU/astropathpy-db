"""Tests for the interactive per-patient bars."""

import panel as pn
import pytest

from astropathdb.logging.exceptions import CountTableError
from astropathdb.plotting import PatientBars


class TestPatientBars:
    """Bars of a count per patient, grouped and colored by a column of the count table."""

    @pytest.fixture(autouse=True)
    def setup(self, count_table):
        """Responders are colored blue and drawn before non-responders."""
        # pylint: disable=attribute-defined-outside-init
        colors = {"Responder": "#0072B2", "Non-Responder": "#D55E00"}
        self.bars = PatientBars(count_table, colors=colors)

    def test_bars_total_cells_per_patient_when_none_selected(self):
        """Rows sum to one bar per patient, by group then total; no response, no bar."""
        bars = self.bars.bars()

        assert bars.dimension_values("sampleid").tolist() == ["3", "1", "2", "5", "4"]
        assert bars.dimension_values("value").tolist() == [50, 15, 3, 101, 15]
        expected = ["Responder (n=3)"] * 3 + ["Non-Responder (n=2)"] * 2
        assert bars.dimension_values("group").tolist() == expected
        assert bars.opts.get().kwargs["ylabel"] == "cells"

    @pytest.mark.parametrize(
        ("change", "expected", "first"),
        [
            ({"patients": [1, 4, 5]}, ["1", "5", "4"], "Responder (n=1)"),
            ({"groupby": "stage"}, ["5", "3", "1", "4", "6", "2"], "II (n=3)"),
            ({"value_col": "area"}, ["3", "2", "1", "5", "4"], "Responder (n=3)"),
        ],
        ids=["patients", "groupby", "value_col"],
    )
    def test_bars_follow_parameter_when_changed(self, change, expected, first):
        """Chosen patients, grouping, or count column redraw the bars and the group sizes."""
        self.bars.param.update(**change)

        bars = self.bars.bars()
        assert bars.dimension_values("sampleid").tolist() == expected
        assert bars.dimension_values("group")[0] == first

    @pytest.mark.parametrize(
        ("colors", "labels"),
        [
            (None, ["Non-Responder (n=2)", "Responder (n=3)"]),
            ({"Responder": "#0072B2"}, ["Responder (n=3)", "Non-Responder (n=2)"]),
        ],
        ids=["none-listed", "one-listed"],
    )
    def test_unlisted_groups_take_unused_colors(self, count_table, colors, labels):
        """A group without a color follows the listed groups in an unused palette color."""
        cmap = PatientBars(count_table, colors=colors).bars().opts.get().kwargs["cmap"]

        assert list(cmap) == labels
        assert list(cmap.values()) == ["#0072B2", "#D55E00"]

    def test_bar_opts_replace_defaults_when_given(self, count_table):
        """An option given replaces its default and leaves the other defaults in place."""
        bars = PatientBars(count_table, bar_opts={"width": 500}).bars()

        opts = bars.opts.get().kwargs
        assert (opts["width"], opts["height"]) == (500, 280)

    def test_panel_draws_patients_when_chosen_in_widget(self):
        """The panel offers the table's groupings, counts, and patients, and draws a choice."""
        groupby, value_col, patients = (panel := self.bars.plot_bars())[0]

        assert groupby.values == ["response", "stage"]
        assert value_col.values == ["cells", "area"]
        assert isinstance(patients, pn.widgets.MultiChoice)
        assert patients.values == [1, 2, 3, 4, 5, 6]
        patients.value = [2, 4]
        drawn = panel[1].object[()]
        assert drawn.dimension_values("sampleid").tolist() == ["2", "4"]

    def test_init_raises_when_sampleid_missing(self, count_table):
        """A table without a ``sampleid`` column raises."""
        with pytest.raises(CountTableError, match="no 'sampleid' column"):
            PatientBars(count_table.drop(columns="sampleid"))
