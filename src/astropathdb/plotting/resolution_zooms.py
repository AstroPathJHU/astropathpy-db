"""A whole sample beside zooms into it at increasingly fine image scales."""

import time
from collections.abc import Mapping
from typing import Any

import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.figure import Figure
from matplotlib.patches import ConnectionPatch, FancyArrowPatch, Patch, Rectangle
from matplotlib.typing import ColorType
from sidus.plotting import SpatialPlot
from spatialdata import SpatialData


class _ResolutionZooms:
    """Grid of one sample's overview beside a column of panels for each zoom into it.

    The overview spans every row of the first column; each later column holds one zoom,
    drawn at its own scale with one panel per row.
    """

    def __init__(
        self,
        sdata: SpatialData,
        sampleid: int | str,
        zooms: Mapping[int, tuple[int, int, int, int]],
        rows: Mapping[str, Mapping[str, Any]],
        legend_colors: Mapping[str, ColorType] | None,
    ) -> None:
        self._sdata, self._sampleid = sdata, sampleid
        self._zooms, self._rows, self._legend_colors = zooms, rows, legend_colors
        #
        self._figure = plt.figure(figsize=(14, 8), facecolor="black")
        self._grid = self._figure.add_gridspec(
            len(rows),
            len(zooms) + 1,
            width_ratios=(3.4, *[1] * len(zooms)),
            wspace=0.05,
            hspace=0.05,
            left=0.01,
            right=0.96,
            top=0.93,
            bottom=0.1,
        )
        self._overview = self._figure.add_subplot(self._grid[:, 0])
        self._panels = [
            [self._figure.add_subplot(self._grid[row, col + 1]) for col in range(len(zooms))]
            for row in range(len(rows))
        ]

    def _draw_zoom(self, col: int, level: int, bbox: tuple[int, int, int, int]) -> dict:
        """Draw each row of one zoom column, title it, and return the time it took to draw."""
        start = time.perf_counter()
        for row, kwargs in enumerate(self._rows.values()):
            SpatialPlot(
                self._sdata,
                sampleid=self._sampleid,
                bbox=bbox,
                imshow_kwargs={"scale": f"scale{level}"},
                ax=self._panels[row][col],
                **kwargs,
            ).show()
        seconds = round(time.perf_counter() - start, 1)
        #
        resolution = "full" if level == 0 else f"1/{2**level}"
        self._panels[0][col].set_title(f"scale{level}: {resolution} resolution", color="white")
        return {
            "scale": f"scale{level}",
            "resolution": resolution,
            "full resolution pixels": f"{bbox[1] - bbox[0]} x {bbox[3] - bbox[2]}",
            "seconds": seconds,
        }

    def _mark_zooms(self) -> None:
        """Box each zoom on the column before it and join the overview to the first zoom."""
        for ax, (ymin, ymax, xmin, xmax) in zip(
            (self._overview, *self._panels[0][:-1]), self._zooms.values(), strict=True
        ):
            ax.add_patch(
                Rectangle(
                    (xmin, ymin), xmax - xmin, ymax - ymin, fill=False, ec="white", lw=1.5
                )
            )
        #
        ymin, ymax, _, xmax = next(iter(self._zooms.values()))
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
        """Label the rows, add an arrow under the zoom columns, and add the color legend."""
        for row, label in zip(self._panels, self._rows, strict=True):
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
        xmin, xmax = self._grid[-1, 1:].get_position(self._figure).intervalx
        self._figure.add_artist(
            FancyArrowPatch(
                (xmin, 0.06),
                (xmax, 0.06),
                transform=self._figure.transFigure,
                arrowstyle="-|>",
                mutation_scale=15,
                color="white",
            )
        )
        self._figure.text(
            (xmin + xmax) / 2, 0.025, "Higher resolution", ha="center", color="white"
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

    def show(self) -> tuple[Figure, pd.DataFrame]:
        """Draw the overview and every zoom column, then mark and label them."""
        SpatialPlot(
            self._sdata, sampleid=self._sampleid, elements_to_plot="images", ax=self._overview
        ).show()
        timings = [
            self._draw_zoom(col, level, bbox)
            for col, (level, bbox) in enumerate(self._zooms.items())
        ]
        self._mark_zooms()
        self._annotate()
        return self._figure, pd.DataFrame(timings)


def resolution_zoom_plot(
    sdata: SpatialData,
    sampleid: int | str,
    zooms: Mapping[int, tuple[int, int, int, int]],
    rows: Mapping[str, Mapping[str, Any]],
    legend_colors: Mapping[str, ColorType] | None = None,
) -> tuple[Figure, pd.DataFrame]:
    """Plot a whole sample beside zooms into it at increasingly fine image scales.

    The whole sample fills the first column at a scale chosen from the size of the figure.
    Each later column shows one zoom at its own scale, one panel per row, under a title
    naming the scale and its resolution. A white box marks each zoom on the column before
    it, and dashed lines join the whole sample to the first zoom.

    Args:
        sdata: Data holding the elements of the sample, as :func:`~.load_astrosample`
            loads them.
        sampleid: The sample to plot.
        zooms: The bounding box ``(ymin, ymax, xmin, xmax)`` of each zoom in full resolution
            pixels, keyed by the level of the scale it is drawn at (``2`` for
            ``'scale2'``) and ordered as the columns. Each zoom lies inside the one before
            it, where its box is drawn.
        rows: The label of each row mapped to the
            :class:`~sidus.plotting.spatial_plots.SpatialPlot` arguments that draw its
            panels, such as ``shapes``, ``column``, and ``elements_to_plot``. The figure
            sets the sample, bounding box, axes, and image scale of each panel.
        legend_colors: The color of each category the rows draw, shown in a legend under
            the whole sample. ``None`` leaves out the legend.

    Returns:
        The figure, and a table with one row per zoom giving its scale, its resolution, its
        size in full resolution pixels, and the seconds its column took to read and draw.

    Examples:
        .. code-block:: python

            rows = {
                "Image": {"elements_to_plot": "images"},
                "Cell phenotypes": {
                    "shapes": "cells_boundaries",
                    "column": "phenotype",
                    "elements_to_plot": "shapes",
                },
            }
            zooms = {1: (20480, 22528, 18432, 20480), 0: (20480, 21504, 18432, 19456)}
            fig, timings = resolution_zoom_plot(astrosample, 546, zooms, rows)
    """
    return _ResolutionZooms(sdata, sampleid, zooms, rows, legend_colors).show()
