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
        """Each zoom draws a titled, boxed column of the rows and a row of the timing table."""
        zooms = {1: (64, 320, 128, 512), 0: (64, 192, 128, 320)}
        rows = {
            "Image": {"elements_to_plot": "images"},
            "Cells": {
                "shapes": "cells_boundaries",
                "column": "phenotype",
                "elements_to_plot": "shapes",
            },
        }

        fig, timings = resolution_zoom_plot(zoom_sample, 546, zooms, rows, colors)
        overview, *panels = fig.axes
        top, bottom = panels[:2], panels[2:]

        assert [ax.get_title() for ax in top] == [
            "scale1: 1/2 resolution",
            "scale0: full resolution",
        ]
        assert [ax.get_xlim() for ax in top] == [(128, 512), (128, 320)]
        boxes = [
            (p.get_xy(), p.get_width(), p.get_height())
            for p in overview.patches + top[0].patches
        ]
        assert boxes == [((128, 64), 384, 256), ((128, 64), 192, 128)]
        row_labels = [text.get_text() for ax in (top[1], bottom[1]) for text in ax.texts]
        assert row_labels == ["Image", "Cells"]
        legend = [t.get_text() for entries in fig.legends for t in entries.get_texts()]
        assert legend == labels
        assert timings.drop(columns="seconds").to_dict("list") == {
            "scale": ["scale1", "scale0"],
            "resolution": ["1/2", "full"],
            "full resolution pixels": ["256 x 384", "128 x 192"],
        }
