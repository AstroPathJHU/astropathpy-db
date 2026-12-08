"""Moran scatter plots and group comparisons of cell-level Moran's I."""

from collections.abc import Mapping
from itertools import cycle
from typing import Any

import datashader as ds
import holoviews as hv
import matplotlib as mpl
import pandas as pd
from holoviews.operation.datashader import datashade, dynspread

_QUADRANT_COLORS = {"HH": "#d7191c", "LH": "#abd9e9", "LL": "#2c7bb6", "HL": "#fdae61"}


def _quadrant_legend() -> hv.NdOverlay:
    """Zero-size points that give a datashaded panel its quadrant legend."""
    points = {
        label: hv.Points([(0, 0)], label=label).opts(color=color, size=0)
        for label, color in _QUADRANT_COLORS.items()
    }
    return hv.NdOverlay(points, kdims="quadrant")


def _scatter_panel(cells: pd.DataFrame, title: str) -> hv.Overlay:
    """One Moran scatter panel of the cells of one sample and marker that have a neighbor."""
    cells = cells[cells["local_i"].notna()]
    morans_i = cells["local_i"].mean()
    layers = [hv.HLine(0).opts(color="gray"), hv.VLine(0).opts(color="gray")]
    if not cells.empty:
        kdims = [
            hv.Dimension("z", label="Standardized value"),
            hv.Dimension("lag", label="Standardized neighbor mean"),
        ]
        shaded = datashade(
            hv.Points(cells, kdims, ["quadrant"]),
            aggregator=ds.by("quadrant"),
            color_key=_QUADRANT_COLORS,
            dynamic=False,
        )
        layers = [dynspread(shaded, threshold=0.95), *layers]
        layers.append(hv.Slope(morans_i, 0).opts(color="black"))
    return hv.Overlay([*layers, _quadrant_legend()]).relabel(f"{title}, I = {morans_i:.3f}")


def plot_morans_i_scatter(local: pd.DataFrame) -> hv.Layout:
    """Moran scatter plots of each sample and marker in a local Moran's I result.

    Each panel plots a cell's standardized value against the standardized mean value of
    its neighbors, colored by quadrant, with both zero lines and a line through the origin
    whose slope is the marker's Moran's I. Cells with no neighbor are left out. The panels
    are static images, so they keep their content when a notebook is saved. Load the
    HoloViews ``bokeh`` extension before plotting.

    Args:
        local: The result of :func:`~.get_local_morans_i`.

    Returns:
        One panel per sample and marker, titled with the marker, the sample, and Moran's I,
        one row per sample.

    Examples:
        .. code-block:: python

            import holoviews as hv

            from astropathdb.analysis import get_local_morans_i
            from astropathdb.plotting import plot_morans_i_scatter

            hv.extension("bokeh")
            local = get_local_morans_i(astrodb=astrodb, sampleid=27, value="intensity")
            plot_morans_i_scatter(local)
    """
    panels = [
        _scatter_panel(cells, f"{marker}, sample {sampleid}")
        for (sampleid, marker), cells in local.groupby(
            ["sampleid", "marker"], observed=True, sort=True
        )
    ]
    return hv.Layout(panels).cols(local["marker"].nunique())


def _group_colors(order: list[Any]) -> dict[Any, str]:
    """The default color of each group, in the ``tab10`` palette."""
    palette = [mpl.colors.to_hex(color) for color in mpl.colormaps["tab10"].colors]
    return dict(zip(order, cycle(palette), strict=False))


def plot_morans_i_groups(
    morans_i: pd.DataFrame, groups: pd.Series, *, colors: Mapping[Any, str] | None = None
) -> hv.Layout:
    """Compare each marker's Moran's I between groups of samples.

    Each panel plots the Moran's I of every sample for one marker as a jittered point
    over its group, colored by group; hovering a point shows its sample, cell count, and
    mean value. A sample absent from ``groups``, or whose group is missing, is left out.
    Load the HoloViews ``bokeh`` extension before plotting.

    Args:
        morans_i: The result of :func:`~.get_morans_i`.
        groups: Each sample's group, such as its response, indexed by sample id. A
            categorical series orders the groups by its categories; otherwise they are
            sorted.
        colors: The color of each group. ``None`` takes the ``tab10`` palette in group
            order.

    Returns:
        One panel per marker, titled with the marker.

    Examples:
        .. code-block:: python

            import holoviews as hv
            import pandas as pd

            from astropathdb.analysis import get_morans_i
            from astropathdb.plotting import plot_morans_i_groups

            hv.extension("bokeh")
            morans_i = get_morans_i(astrodb=astrodb, sampleid=[5, 27], distance=15)
            response = pd.Series({5: "responder", 27: "non-responder"})
            plot_morans_i_groups(morans_i, response)
    """
    order = list(groups.astype("category").cat.categories)
    colors = _group_colors(order) if colors is None else colors
    group = pd.Categorical(morans_i["sampleid"].map(groups), categories=order)
    data = morans_i.assign(group=group).dropna(subset="group")
    #
    vdims = [hv.Dimension("morans_i", label="Moran's I"), "sampleid", "n", "mean"]
    panels = []
    for marker, rows in data.groupby("marker", observed=True, sort=True):
        scatters = {
            name: hv.Scatter(members, "group", vdims).opts(
                color=colors[name], jitter=0.4, size=7, tools=["hover"]
            )
            for name, members in rows.groupby("group", observed=True, sort=True)
        }
        panels.append(hv.NdOverlay(scatters, kdims="group").relabel(str(marker)))
    return hv.Layout(panels)
