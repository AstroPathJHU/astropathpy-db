"""Tests for the plot of a whole sample beside zooms into it."""

import pytest

from astropathdb.plotting import resolution_zoom_plot


class TestResolutionZoomPlot:
    """A whole sample beside a column of panels for each zoom into it."""

    @pytest.mark.parametrize(
        ("colors", "labels"),
        [({"CD8": "red", "Tumor": "green"}, ["CD8", "Tumor"]), (None, [])],
        ids=["legend", "no-legend"],
    )
    def test_columns_follow_zooms_when_plotted(self, zoom_sample, colors, labels):
        """Each scale draws a column of the layers centered on one point, sized in inches.

        Only the whole sample boxes a zoom.
        """
        layers = {
            "Image": {"elements_to_plot": "images"},
            "Cells": {
                "shapes": "cells_boundaries",
                "column": "phenotype",
                "elements_to_plot": "shapes",
            },
        }

        fig = resolution_zoom_plot(
            zoom_sample,
            546,
            (200, 70),
            layers,
            colors,
            scales=(1, 0),
            final_size=64,
            overview_width=3,
            panel_size=2,
            growth=1.5,
        )
        overview, *panels = fig.axes
        top, bottom = panels[:2], panels[2:]

        assert [ax.get_xlim() for ax in top] == [(6, 134), (38, 102)]
        assert [sorted(ax.get_ylim()) for ax in top] == [[136, 264], [168, 232]]
        inches = [
            float(side)
            for ax in (overview, *top)
            for side in ax.get_position(original=True).size * fig.get_size_inches()
        ]
        assert inches == pytest.approx([3, 4.1, 4 / 3, 4 / 3, 2, 2])
        boxes = [
            (p.get_xy(), p.get_width(), p.get_height())
            for p in overview.patches + top[0].patches
        ]
        assert boxes == [((6, 136), 128, 128)]
        layer_labels = [text.get_text() for ax in (top[1], bottom[1]) for text in ax.texts]
        assert layer_labels == ["Image", "Cells"]
        legend = [t.get_text() for entries in fig.legends for t in entries.get_texts()]
        assert legend == labels
