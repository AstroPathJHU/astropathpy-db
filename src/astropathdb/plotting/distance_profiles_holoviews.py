"""Interactive profiles of a density over the distance to the tumor boundary, per group."""

from collections.abc import Hashable, Mapping
from types import MappingProxyType
from typing import Any, ClassVar

import holoviews as hv
import pandas as pd
import panel as pn
import param
from sidus import plotting as pl
from sidus.plotting.hv_plot import ensure_backend
from sidus.tools import col
from sidus.tools.elements import image, shape
from spatialdata import SpatialData

from astropathdb.analysis import add_buffered_area
from astropathdb.logging.exceptions import DistanceProfileError
from astropathdb.plotting._colors import group_colors


class TumorDistanceProfiles(param.Parameterized):
    """Density profiles over the distance to the tumor boundary, by group of patients.

    For each group, a curve follows the median density of the patients drawn at each
    distance and a band spans the patients between two quantiles, so the groups compare on
    one plot. The legend gives the number of patients drawn in each group, and the hover the
    number behind each distance. The profiles follow the parameters, so the panel from
    :meth:`~.TumorDistanceProfiles.plot_profiles` picks the grouping, the density, the
    phenotype, the groups, the patients, and the band interactively, and lays out the
    profiles of each phenotype below on request.

    Args:
        density_table: One row per sample, phenotype, and distance bin with the columns
            ``sampleid``, ``phenotype``, ``distance`` to the tumor boundary, a column per
            grouping, and a numeric column per density, such as the ``by_sample`` table of
            :func:`~.get_distance_histogram` joined to the response of each sample. Samples
            without a group are left out.
        colors: Color of each group, in the order the groups are drawn. A group left out is
            drawn after those listed, in an unused color of a colorblind-safe palette.
        profile_opts: Options of ``holoviews.Overlay`` that replace the defaults
            ``width=600``, ``height=300``, ``legend_position="top_right"``,
            ``show_legend=True``, ``title`` as the phenotype, and ``xlabel`` and ``ylabel``
            as ``distance`` and ``value_col``.
        layout_opts: Options of each phenotype's profiles in the layout that replace
            ``profile_opts`` and the defaults ``width=330``, ``height=250``, and
            ``show_legend=False``.
        layout_cols: Number of plots in each row of the layout.
        groupby: Column that groups the patients, among the columns holding one value per
            sample. ``response`` when the table holds it and none is given, otherwise the
            first.
        value_col: Density summarized at each distance, among the numeric columns.
            ``density`` when the table holds it and none is given, otherwise the first.
        phenotype: Phenotype of the profiles. The first in sorted order when not given.
        groups: Each group drawn. Every group is drawn when empty; choosing another
            ``groupby`` empties it.
        patients: Each ``sampleid`` drawn. Every patient is drawn when empty.
        phenotypes: Each phenotype in the layout. Every phenotype is laid out when empty.
        band: Lower and upper quantile of the densities the band spans.
        show_layout: Lay out the profiles of each phenotype below the panel's plot.

    Raises:
        DistanceProfileError: The table lacks the ``sampleid``, ``phenotype``, or
            ``distance`` column.
        ValueError: ``groupby``, ``value_col``, a phenotype, a group, or a patient is not
            among those the table offers.

    Examples:
        .. code-block:: python

            profiles = TumorDistanceProfiles(
                densities,
                colors={"Responder": "#0072B2", "Non-Responder": "#D55E00"},
                profile_opts={"ylabel": "cells per mm²"},
                phenotype="CD8",
            )
            profiles.plot_profiles()

    .. seealso::

        :ref:`tumor_distance_example`
    """

    REQUIRED_COLUMNS: ClassVar[tuple[str, ...]] = ("sampleid", "phenotype", "distance")
    PROFILE_OPTS: ClassVar[Mapping[str, Any]] = MappingProxyType(
        {
            "width": 600,
            "height": 300,
            "legend_position": "top_right",
            "show_legend": True,
        }
    )
    LAYOUT_OPTS: ClassVar[Mapping[str, Any]] = MappingProxyType(
        {
            "width": 330,
            "height": 250,
            "show_legend": False,
        }
    )
    BAND_ALPHA: ClassVar[float] = 0.2
    BOUNDARY_OPTS: ClassVar[Mapping[str, Any]] = MappingProxyType(
        {
            "color": "gray",
            "line_dash": "dashed",
        }
    )

    groupby = param.Selector(doc="Column that groups the patients.")
    value_col = param.Selector(doc="Density summarized at each distance.")
    phenotype = param.Selector(doc="Phenotype of the profiles.")
    groups = param.ListSelector(
        default=[], objects=[], doc="Each group drawn; every group when empty."
    )
    patients = param.ListSelector(
        default=[], objects=[], doc="Each sampleid drawn; every patient when empty."
    )
    phenotypes = param.ListSelector(
        default=[], objects=[], doc="Each phenotype in the layout; every phenotype when empty."
    )
    band = param.Range(
        default=(0.25, 0.75), bounds=(0, 1), doc="Lower and upper quantile of the band."
    )
    show_layout = param.Boolean(
        default=False, doc="Lay out the profiles of each phenotype below the plot."
    )

    def __init__(
        self,
        density_table: pd.DataFrame,
        colors: Mapping[Hashable, str] | None = None,
        profile_opts: Mapping[str, Any] = MappingProxyType({}),
        layout_opts: Mapping[str, Any] = MappingProxyType({}),
        layout_cols: int = 3,
        **params,
    ) -> None:
        # set once the table fills the selectors' objects, so a choice outside it raises
        selected = {
            name: params.pop(name)
            for name in (
                "groupby",
                "value_col",
                "phenotype",
                "groups",
                "patients",
                "phenotypes",
            )
            if name in params
        }
        super().__init__(**params)
        ensure_backend("bokeh")
        #
        missing = [col for col in self.REQUIRED_COLUMNS if col not in density_table.columns]
        if missing:
            found = (missing, density_table.columns.tolist())
            raise DistanceProfileError(DistanceProfileError.MISSING_COLUMNS, found)
        self._densities = density_table
        self._colors = dict(colors or {})
        self._profile_opts = dict(profile_opts)
        self._layout_opts = dict(layout_opts)
        self._layout_cols = layout_cols
        self._offer_choices()
        # the grouping goes first: choosing it offers its groups and empties the selection
        self.groupby = selected.pop("groupby", self._default("groupby", "response"))
        defaults = {
            "value_col": self._default("value_col", "density"),
            "phenotype": self._default("phenotype"),
        }
        self.param.update(**{**defaults, **selected})

    def _offer_choices(self) -> None:
        """Fill each selector with the choices the table offers, refusing any other."""
        columns = self._densities.columns.drop("sampleid")
        per_sample = self._densities.groupby("sampleid")[columns.tolist()].nunique()
        numeric = self._densities[columns.drop("distance")].select_dtypes("number").columns
        phenotypes = sorted(self._densities["phenotype"].unique().tolist())
        options = (
            ("groupby", [column for column in columns if per_sample[column].le(1).all()]),
            ("value_col", numeric.tolist()),
            ("phenotype", phenotypes),
            ("groups", []),
            ("patients", per_sample.index.tolist()),
            ("phenotypes", phenotypes),
        )
        for name, objects in options:
            self.param[name].objects = objects
            self.param[name].check_on_set = True

    def _default(self, name: str, preferred: str | None = None) -> Any:
        """``preferred`` when selector ``name`` offers it, otherwise its first choice."""
        objects = self.param[name].objects
        return preferred if preferred in objects else next(iter(objects), None)

    @param.depends("groupby", watch=True)
    def _offer_groups(self) -> None:
        """Offer the groups of the grouping column in drawing order, and draw them all."""
        groups = self._densities[self.groupby].dropna().unique().tolist()
        ordered = group_colors(self._colors, sorted(groups))
        self.param.groups.objects = [group for group in ordered if group in groups]
        self.groups = []

    def _drawn_rows(self) -> pd.DataFrame:
        """Rows of the groups and patients drawn holding a value, as ``group`` and ``value``."""
        rows = self._densities.assign(
            group=self._densities[self.groupby], value=self._densities[self.value_col]
        )
        drawn = rows["group"].isin(self.groups or self.param.groups.objects)
        drawn &= rows["value"].notna()
        if self.patients:
            drawn &= rows["sampleid"].isin(self.patients)
        return rows[drawn]

    def _summarize(self, rows: pd.DataFrame) -> pd.DataFrame:
        """Band quantiles, median, and sample count of the values per group and distance."""
        low, high = self.band
        by_bin = rows.groupby(["group", "distance"])["value"]
        summary = {
            "low": by_bin.quantile(low),
            "value": by_bin.median(),
            "high": by_bin.quantile(high),
            "samples": by_bin.count(),
        }
        return pd.concat(summary, axis=1).reset_index()

    def _overlay(self, rows: pd.DataFrame, phenotype: str) -> hv.Overlay:
        """Band and median curve of each group in ``rows`` over distance, for one phenotype.

        The band and the curve of a group share its label, which counts its patients, so the
        legend shows them as one entry and a redraw matches each layer to its group.
        """
        rows = rows[rows["phenotype"] == phenotype]
        profiles = self._summarize(rows)
        sizes = rows.groupby("group")["sampleid"].nunique()
        #
        band_dims = [hv.Dimension("low", label=self.value_col), "high"]
        curve_dims = [
            hv.Dimension("value", label=self.value_col),
            "samples",
            hv.Dimension("group", label=self.groupby),
        ]
        layers = []
        for group, color in group_colors(self._colors, self.param.groups.objects).items():
            if group not in sizes:
                continue
            label = f"{group} (n={sizes[group]})"
            profile = profiles[profiles["group"] == group].assign(group=label)
            band = hv.Area(profile, "distance", band_dims, label=label)
            curve = hv.Curve(profile, "distance", curve_dims, label=label)
            layers.append(band.opts(color=color, alpha=self.BAND_ALPHA))
            layers.append(curve.opts(color=color, tools=["hover"]))
        boundary = hv.VLine(0).opts(**self.BOUNDARY_OPTS)
        return hv.Overlay([*layers, boundary]).opts(title=phenotype)

    @param.depends("groupby", "value_col", "phenotype", "groups", "patients", "band")
    def profiles(self) -> hv.Overlay:
        """Profiles of the phenotype under the current parameters.

        Returns:
            A band and a median curve over ``distance`` for each group drawn, with the
            boundary marked at zero distance. The ``group`` dimension holds the group with
            the number of patients drawn in it, as ``"Responder (n=34)"``, and the
            ``samples`` dimension the number of patients behind each distance.
        """
        opts = {**self.PROFILE_OPTS, **self._profile_opts}
        return self._overlay(self._drawn_rows(), self.phenotype).opts(**opts)

    @param.depends("groupby", "value_col", "groups", "patients", "phenotypes", "band")
    def profile_layout(self) -> hv.Layout:
        """Profiles of each phenotype in the layout under the current parameters.

        Returns:
            The profiles of :meth:`~.TumorDistanceProfiles.profiles` for each phenotype in
            ``phenotypes``, each on its own scale.
        """
        rows = self._drawn_rows()
        opts = {**self.PROFILE_OPTS, **self._profile_opts, **self.LAYOUT_OPTS}
        opts |= self._layout_opts
        overlays = [
            self._overlay(rows, phenotype).opts(**opts)
            for phenotype in self.phenotypes or self.param.phenotypes.objects
        ]
        return hv.Layout(overlays).opts(shared_axes=False).cols(self._layout_cols)

    def plot_profiles(self) -> pn.Row:
        """Lay out the parameter widgets beside profiles that follow them.

        Returns:
            Widgets for the grouping, the density, the phenotype, the groups, the patients,
            the band, and the layout, beside the profiles of
            :meth:`~.TumorDistanceProfiles.profiles`. The layout of
            :meth:`~.TumorDistanceProfiles.profile_layout` shows below them while
            ``show_layout`` is set.
        """
        widgets = pn.Column(
            pn.widgets.Select.from_param(self.param.groupby, name="Group by"),
            pn.widgets.Select.from_param(self.param.value_col, name="Value"),
            pn.widgets.Select.from_param(self.param.phenotype, name="Phenotype"),
            pn.widgets.MultiChoice.from_param(
                self.param.groups, name="Groups", placeholder="All groups"
            ),
            pn.widgets.MultiChoice.from_param(
                self.param.patients, name="Patients", placeholder="All patients"
            ),
            pn.widgets.RangeSlider.from_param(
                self.param.band, name="Band quantiles", step=0.05
            ),
            pn.widgets.Checkbox.from_param(self.param.show_layout, name="Layout by phenotype"),
            pn.widgets.MultiChoice.from_param(
                self.param.phenotypes, name="Layout phenotypes", placeholder="All phenotypes"
            ),
        )
        layout = pn.panel(self.profile_layout, visible=self.param.show_layout)
        return pn.Row(widgets, pn.Column(hv.DynamicMap(self.profiles), layout))


RING_COLORS = {100: "#9CCBF5", 200: "#5C9FE0", 300: "#3672B8"}


def distance_profiles_plot(sdata: SpatialData, annotations: str, sampleid: int) -> None:
    """Plot a heatmap of the distance to the nearest annotation for each cell."""
    for distance in RING_COLORS:
        sdata[f"sampleid_{sampleid}_buffer_{distance}"] = add_buffered_area(
            sdata[f"sampleid_{sampleid}_{annotations}"], distance
        )
    xmin, ymin, xmax, ymax = sdata[
        f"sampleid_{sampleid}_buffer_{max(RING_COLORS)}"
    ].total_bounds
    reordered_bounds = (ymin, ymax, xmin, xmax)
    pl.SpatialPlot(
        sdata,
        sampleid=sampleid,
        bbox=reordered_bounds,
        shapes=[
            shape(
                "cells_positions",
                column=col("tdist"),
                cmap="magma",
                alpha=0.65,
                resolution=0.5,
            ),
            *[
                shape(f"buffer_{distance}", color=color, lw=0.5, alpha=0)
                for distance, color in RING_COLORS.items()
            ],
            shape("annotations", color="#4DE8FF", lw=0.8, alpha=0),
        ],
        images=image("image", alpha=0.45),
        fig_kwargs={"figsize": (4, 4)},
    ).show()
