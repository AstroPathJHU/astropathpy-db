"""Interactive bars of a count per patient, colored by the group of each patient."""

from collections.abc import Mapping
from types import MappingProxyType
from typing import Any, ClassVar

import holoviews as hv
import pandas as pd
import panel as pn
import param
from sidus.plotting.hv_plot import ensure_backend

from astropathdb.logging.exceptions import CountTableError
from astropathdb.plotting._colors import group_colors


class PatientBars(param.Parameterized):
    """Bars of a count totaled per patient, colored by the group of each patient.

    Each bar is the total of ``value_col`` over the rows of one patient. The bars are ordered
    by group and, within a group, from the largest total down, and the legend gives the
    number of patients drawn in each group. The bars follow the parameters, so the panel
    from :meth:`~.PatientBars.plot_bars` picks the grouping, the count, and the patients
    interactively.

    Args:
        count_table: One or more rows per sample with the column ``sampleid``, a column per
            grouping, and a numeric column per count. Samples without a group are left out.
        colors: Color of each group, in the order the groups are drawn. A group left out is
            drawn after those listed, in an unused color of a colorblind-safe palette.
        bar_opts: Options of ``holoviews.Bars`` that replace the defaults ``width=750``,
            ``height=280``, ``xrotation=90``, ``xlabel="patient"``, ``ylabel`` as
            ``value_col``, ``show_legend=True``, and ``tools=["hover"]``.
        groupby: Column that groups the patients, among the columns holding one value per
            sample.
        value_col: Column totaled per patient, among the numeric columns.
        patients: Each ``sampleid`` drawn. Every patient is drawn when empty.

    Raises:
        CountTableError: The table has no ``sampleid`` column.
        ValueError: ``groupby``, ``value_col``, or a patient is not among those the table
            offers.

    Examples:
        .. code-block:: python

            bars = PatientBars(
                cell_counts,
                colors={"Responder": "#0072B2", "Non-Responder": "#D55E00"},
                bar_opts={"ylabel": "cells in the window"},
                groupby="response",
                value_col="cells",
            )
            bars.plot_bars()

    .. seealso::

        :ref:`tumor_distance_example`
    """

    BAR_OPTS: ClassVar[Mapping[str, Any]] = MappingProxyType(
        {
            "width": 750,
            "height": 280,
            "xrotation": 90,
            "xlabel": "patient",
            "show_legend": True,
            "tools": ["hover"],
        }
    )

    groupby = param.Selector(doc="Column that groups the patients.")
    value_col = param.Selector(doc="Column totaled per patient.")
    patients = param.ListSelector(
        default=[], objects=[], doc="Each sampleid drawn; every patient when empty."
    )

    def __init__(
        self,
        count_table: pd.DataFrame,
        colors: Mapping[Any, str] | None = None,
        bar_opts: Mapping[str, Any] = MappingProxyType({}),
        **params,
    ) -> None:
        selected = {
            name: params.pop(name)
            for name in ("groupby", "value_col", "patients")
            if name in params
        }
        super().__init__(**params)
        ensure_backend("bokeh")
        #
        if "sampleid" not in count_table.columns:
            found = (count_table.columns.tolist(),)
            raise CountTableError(CountTableError.MISSING_SAMPLEID, found)
        self._counts = count_table
        self._colors = dict(colors or {})
        self._bar_opts = dict(bar_opts)
        #
        columns = count_table.columns.drop("sampleid")
        per_sample = count_table.groupby("sampleid")[columns.tolist()].nunique()
        options = (
            ("groupby", [column for column in columns if per_sample[column].le(1).all()]),
            ("value_col", count_table[columns].select_dtypes("number").columns.tolist()),
            ("patients", per_sample.index.tolist()),
        )
        for name, objects in options:
            self.param[name].objects = objects
            self.param[name].check_on_set = True
        self.param.update(**{"groupby": "response", "value_col": "cells", **selected})

    def _totals(self) -> pd.DataFrame:
        """Total of the value column per selected patient, beside the patient's group."""
        totals = (
            self._counts.groupby(["sampleid", self.groupby])[self.value_col]
            .sum()
            .rename_axis(["sampleid", "group"])
            .reset_index(name="value")
        )
        return totals[totals["sampleid"].isin(self.patients)] if self.patients else totals

    @param.depends("groupby", "value_col", "patients")
    def bars(self) -> hv.Bars:
        """Bar of each patient's total under the current parameters.

        Returns:
            One bar per patient drawn, keyed by ``sampleid``. The ``value`` dimension holds
            the totals and the ``group`` dimension the group of each patient with the number
            of patients drawn in it, as ``"Responder (n=34)"``.
        """
        totals = self._totals()
        colors = group_colors(self._colors, sorted(totals["group"].unique()))
        rank = {group: position for position, group in enumerate(colors)}
        totals = totals.sort_values("value", ascending=False, kind="stable").sort_values(
            "group", key=lambda groups: groups.map(rank), kind="stable"
        )
        #
        sizes = totals["group"].value_counts()
        labels = {group: f"{group} (n={sizes[group]})" for group in colors if group in sizes}
        totals = totals.assign(
            sampleid=totals["sampleid"].astype(str), group=totals["group"].map(labels)
        )
        cmap = {label: colors[group] for group, label in labels.items()}
        #
        vdims = [
            hv.Dimension("value", label=self.value_col),
            hv.Dimension("group", label=self.groupby),
        ]
        opts = {**self.BAR_OPTS, "ylabel": self.value_col, **self._bar_opts}
        return hv.Bars(totals, "sampleid", vdims).opts(color="group", cmap=cmap, **opts)

    def plot_bars(self) -> pn.Row:
        """Lay out the parameter widgets beside bars that follow them.

        Returns:
            Widgets for the grouping column, the count column, and the patients, beside the
            bars of :meth:`~.PatientBars.bars`.
        """
        widgets = pn.Column(
            pn.widgets.Select.from_param(self.param.groupby, name="Group by"),
            pn.widgets.Select.from_param(self.param.value_col, name="Value"),
            pn.widgets.MultiChoice.from_param(
                self.param.patients, name="Patients", placeholder="All patients"
            ),
        )
        return pn.Row(widgets, hv.DynamicMap(self.bars))
