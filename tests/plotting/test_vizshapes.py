# pylint: skip-file
# flake8: noqa

"""test show show shapes plotting"""

import matplotlib

matplotlib.use("Agg")

# pylint: disable=C0413
from matplotlib import pyplot as plt
from sidus import plotting as pl


def test_basic_showshapes_annotations(astrosample_1):
    """
    Test that the image plotting methods work
    """
    # basic
    assert pl.ShowShapes(astrosample_1, sampleid=1).show() is None
    #
    plt.close("all")


def test_showshapes_no_image(astrosample_1):
    """
    Test that the image plotting methods work
    """
    # turn off image
    assert (
        pl.ShowShapes(astrosample_1, sampleid=1, imvisible=False).show() is None
    )
    #
    plt.close("all")


def test_showshapes_shapes_kwargs(astrosample_1):
    """
    Test that the image plotting methods work
    """
    # change arguments
    assert (
        pl.ShowShapes(
            astrosample_1,
            sampleid=1,
            column="lname",
            groups={"lname": "tumor"},
            shapes_kwargs={"cmap": ["tab:orange"], "alpha": 0.1},
            fig_kwargs={"dpi": 300},
        ).show()
        is None
    )
    #
    plt.close("all")


def test_showshapes_scaling(astrosample_1):
    """
    Test that the image plotting methods work
    """
    # scaling
    assert (
        pl.ShowShapes(
            astrosample_1, sampleid=1, scale=7, fig_kwargs={"dpi": 300}
        ).show()
        is None
    )
    #
    plt.close("all")


def test_showshapes_bounding_box(astrosample_1):
    """
    Test that the image plotting methods work
    """
    # bounding box
    assert (
        pl.ShowShapes(
            astrosample_1,
            sampleid=1,
            bb=(29000, 13000, 33500, 20000),
            fig_kwargs={"dpi": 300},
        ).show()
        is None
    )
    #
    plt.close("all")


def test_showshapes_cells_basic(astrosample_1_cells):
    """
    Test that basic cells plotting
    """
    #
    assert (
        pl.ShowShapes(
            astrosample_1_cells,
            sampleid=1,
            bb=(32000, 15360, 33280, 16640),
            shapes_element_id="sampleid_1_cells_boundaries",
            fig_kwargs={"dpi": 300},
        ).show()
        is None
    )
    #
    plt.close("all")


def test_showshapes_cells_df_cmap(astrosample_1_cells, astrodb_wsi01):
    """
    Test cmap for cells works
    """
    #
    assert (
        pl.ShowShapes(
            astrosample_1_cells,
            sampleid=1,
            bb=(32000, 15360, 33280, 16640),
            column="ptype",
            shapes_kwargs={
                "cells_kwargs": {
                    "cmap": astrodb_wsi01.cellmeta.phenotype,
                }
            },
        ).show()
        is None
    )
    #
    plt.close("all")


def test_showshapes_cells_df_and_element_id(astrosample_1_cells, astrodb_wsi01):
    """
    Test cmap and element id work together
    """
    #
    assert (
        pl.ShowShapes(
            astrosample_1_cells,
            sampleid=1,
            bb=(32000, 15360, 33280, 16640),
            column="ptype",
            shapes_element_id="sampleid_1_cells_boundaries",
            shapes_kwargs={
                "cells_kwargs": {
                    "cmap": astrodb_wsi01.cellmeta.phenotype,
                }
            },
        ).show()
        is None
    )
    #
    plt.close("all")


def test_basic_showshapes_cell_heatmap(astrosample_1_cells):
    """
    Test that the image plotting methods work
    """
    #
    assert (
        pl.ShowShapes(
            astrosample_1_cells,
            sampleid=1,
            bb=(29000, 13000, 33500, 20000),
            shapes_element_id="sampleid_1_cells_boundaries",
            column="centirecell620",
            shapes_kwargs={"cmap": "magma"},
        ).show()
        is None
    )
    #
    plt.close("all")
