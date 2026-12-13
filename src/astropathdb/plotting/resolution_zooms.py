"""A whole sample beside zooms into one point of it at increasingly fine image scales."""

from collections.abc import Mapping, Sequence
from typing import Any

import matplotlib.pyplot as plt
from matplotlib.axes import Axes
from matplotlib.figure import Figure
from matplotlib.patches import ConnectionPatch, FancyArrowPatch, Patch, Rectangle
from matplotlib.transforms import blended_transform_factory
from sidus.plotting import SpatialPlot
from sidus.shared._types import ColorInputType
from spatialdata import SpatialData


def _zooms(
    center: tuple[int, int], scales: Sequence[int], final_size: int
) -> dict[int, tuple[int, int, int, int]]:
    """Return the bounding box ``(ymin, ymax, xmin, xmax)`` of each zoom, keyed by its level.

    Every zoom is centered on ``center``. The last spans ``final_size`` full resolution
    pixels and each zoom before it doubles that span for each level it is coarser, so every
    panel holds the same number of image pixels.
    """
    zooms = {}
    for level in scales:
        span = final_size * 2 ** (level - scales[-1])
        ymin, xmin = (coord - span // 2 for coord in center)
        zooms[level] = (ymin, ymin + span, xmin, xmin + span)
    return zooms


class _ResolutionZooms:
    """Figure of one sample's overview beside a column of panels for each zoom into it.

    The overview fills the left of the figure; each later column holds one zoom, drawn at
    its own scale with one square panel per layer. Each column is larger than the one before
    it, the last spans the height of the overview, and every column is centered on it. The
    figure is laid out in inches and sized to fit.
    """

    # Margins in inches: below for the arrow over the legend, right for the layer labels,
    # and between the overview and the first zoom column for the lines that join them
    _BOTTOM, _TOP, _LEFT, _RIGHT, _OVERVIEW_GAP = 0.9, 0.1, 0.1, 0.4, 0.5

    def __init__(
        self,
        sdata: SpatialData,
        sampleid: int | str,
        zooms: Mapping[int, tuple[int, int, int, int]],
        layers: Mapping[str, Mapping[str, Any]],
        legend_colors: Mapping[str, ColorInputType] | None,
        overview_width: float,
        panel_size: float,
        growth: float,
        gap: float,
    ) -> None:
        self._sdata, self._sampleid, self._zooms = sdata, sampleid, zooms
        self._layers, self._legend_colors, self._gap = layers, legend_colors, gap
        #
        sides = [panel_size / growth**power for power in reversed(range(len(zooms)))]
        height = len(layers) * panel_size + (len(layers) - 1) * gap
        left = self._LEFT + overview_width + self._OVERVIEW_GAP
        width = left + sum(sides) + (len(zooms) - 1) * gap + self._RIGHT
        self._figure = plt.figure(
            figsize=(width, self._BOTTOM + height + self._TOP), facecolor="black"
        )
        self._overview = self._add_axes(self._LEFT, self._BOTTOM, overview_width, height)
        self._panels = self._add_panels(left, sides)

    def _add_axes(self, left: float, bottom: float, width: float, height: float) -> Axes:
        """Add axes at a position given in inches from the lower left of the figure."""
        fig_width, fig_height = self._figure.get_size_inches()
        return self._figure.add_axes((
            left / fig_width,
            bottom / fig_height,
            width / fig_width,
            height / fig_height,
        ))

    def _add_panels(self, left: float, sides: list[float]) -> list[list[Axes]]:
        """Add a column of square panels for each side, in inches, from ``left``, by layer."""
        rows = len(self._layers)
        lefts = [left + sum(sides[:col]) + col * self._gap for col in range(len(sides))]
        middle = self._BOTTOM + (rows * sides[-1] + (rows - 1) * self._gap) / 2
        return [
            [
                self._add_axes(
                    x,
                    middle + ((rows - 1) / 2 - row) * (side + self._gap) - side / 2,
                    side,
                    side,
                )
                for x, side in zip(lefts, sides, strict=True)
            ]
            for row in range(rows)
        ]

    def _draw_zoom(self, col: int, level: int, bbox: tuple[int, int, int, int]) -> None:
        """Draw each layer of one zoom column at the scale of its level."""
        for row, kwargs in enumerate(self._layers.values()):
            SpatialPlot(
                self._sdata,
                sampleid=self._sampleid,
                bbox=bbox,
                imshow_kwargs={"scale": f"scale{level}"},
                ax=self._panels[row][col],
                **kwargs,
            ).show()

    def _mark_first_zoom(self) -> None:
        """Box the first zoom on the overview and join the box to the first zoom column."""
        ymin, ymax, xmin, xmax = next(iter(self._zooms.values()))
        self._overview.add_patch(
            Rectangle((xmin, ymin), xmax - xmin, ymax - ymin, fill=False, ec="white", lw=1.5)
        )
        for corner, panel, edge in (
            ((xmax, ymin), self._panels[0][0], (0, 1)),
            ((xmax, ymax), self._panels[-1][0], (0, 0)),
        ):
            self._figure.add_artist(
                ConnectionPatch(
                    corner,
                    edge,
                    "data",
                    "axes fraction",
                    axesA=self._overview,
                    axesB=panel,
                    color="white",
                    ls="--",
                )
            )

    def _annotate(self) -> None:
        """Label the layers, add an arrow under the zoom columns, and add the color legend."""
        for row, label in zip(self._panels, self._layers, strict=True):
            row[-1].text(
                1.04,
                0.5,
                label,
                rotation=270,
                transform=row[-1].transAxes,
                va="center",
                color="white",
            )
        #
        # x in figure fractions, y in inches up from the bottom, clear of the legend below
        below = blended_transform_factory(
            self._figure.transFigure, self._figure.dpi_scale_trans
        )
        xmin = self._panels[-1][0].get_position(original=True).x0
        xmax = self._panels[-1][-1].get_position(original=True).x1
        self._figure.add_artist(
            FancyArrowPatch(
                (xmin, 0.75),
                (xmax, 0.75),
                transform=below,
                arrowstyle="-|>",
                mutation_scale=15,
                color="white",
            )
        )
        self._figure.text(
            (xmin + xmax) / 2,
            0.5,
            "Higher resolution",
            transform=below,
            ha="center",
            va="center",
            color="white",
        )
        #
        if self._legend_colors is None:
            return
        self._figure.legend(
            [Patch(color=color) for color in self._legend_colors.values()],
            list(self._legend_colors),
            loc="lower left",
            bbox_to_anchor=(0.01, 0.0),
            ncol=len(self._legend_colors),
            frameon=False,
            labelcolor="white",
        )

    def show(self) -> Figure:
        """Draw the overview and every zoom column, then mark and label them."""
        SpatialPlot(
            self._sdata, sampleid=self._sampleid, elements_to_plot="images", ax=self._overview
        ).show()
        for col, (level, bbox) in enumerate(self._zooms.items()):
            self._draw_zoom(col, level, bbox)
        self._mark_first_zoom()
        self._annotate()
        return self._figure


def resolution_zoom_plot(
    sdata: SpatialData,
    sampleid: int | str,
    center: tuple[int, int],
    layers: Mapping[str, Mapping[str, Any]],
    legend_colors: Mapping[str, ColorInputType] | None = None,
    *,
    scales: Sequence[int] = (2, 1, 0),
    final_size: int = 1024,
    overview_width: float = 5.0,
    panel_size: float = 2.3,
    growth: float = 1.25,
    gap: float = 0.1,
) -> Figure:
    """Plot a whole sample beside zooms into one point of it at increasingly fine scales.

    The whole sample fills the left of the figure at a scale chosen from its size. Each later
    column shows one zoom centered on ``center`` at its own scale, one panel per layer, and
    is larger than the column before it. The last zoom spans ``final_size`` full resolution
    pixels and each zoom before it is twice as wide for each scale it is coarser, so every
    panel shows the same number of image pixels. A white box marks the first zoom on the
    whole sample, and dashed lines join the box to the first zoom column. The figure is
    sized to fit the sizes given in inches.

    Args:
        sdata: Data holding the elements of the sample, as :func:`~.load_astrosample`
            loads them.
        sampleid: The sample to plot.
        center: The ``(y, x)`` point every zoom is centered on, in full resolution pixels.
        layers: The label of each row of panels mapped to the
            :class:`~sidus.plotting.spatial_plots.SpatialPlot` arguments that draw it, such
            as ``shapes``, ``column``, and ``elements_to_plot``. The figure sets the sample,
            bounding box, axes, and image scale of each panel.
        legend_colors: The color of each category the layers draw, shown in a legend under
            the whole sample. ``None`` leaves out the legend.
        scales: The level of the image scale of each zoom column, such as ``2`` for
            ``'scale2'``, from the coarsest to the finest.
        final_size: The side of the last zoom, in full resolution pixels.
        overview_width: The width of the whole sample, in inches.
        panel_size: The side of each panel of the last zoom column, in inches.
        growth: How many times the side of each zoom column's panels is the side of the
            panels of the column before it.
        gap: The space between panels, in inches.

    Returns:
        The figure.

    Examples:
        .. code-block:: python

            layers = {
                "Image": {"elements_to_plot": "images"},
                "Cell phenotypes": {
                    "shapes": "cells_boundaries",
                    "column": "phenotype",
                    "elements_to_plot": "shapes",
                },
            }
            fig = resolution_zoom_plot(astrosample, 546, (21384, 18988), layers)
    """
    return _ResolutionZooms(
        sdata,
        sampleid,
        _zooms(center, scales, final_size),
        layers,
        legend_colors,
        overview_width,
        panel_size,
        growth,
        gap,
    ).show()
