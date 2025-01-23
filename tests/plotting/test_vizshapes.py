"""test show show shapes plotting"""

from sidus import plotting as pl

from astropathdb import load_astrosample


def test_basic_showshapes_annotations(astrodb_wsi01):
    """
    Test that the image plotting methods work
    """
    astrosample = load_astrosample(sampleid=1, astrodb=astrodb_wsi01)
    # basic
    assert (
        pl.ShowShapes(
            astrosample,
            sampleid=1,
        ).show()
        is None
    )
    # turn off image
    assert (
        pl.ShowShapes(astrosample, sampleid=1, imvisible=False).show() is None
    )
    # change arguments
    assert (
        pl.ShowShapes(
            astrosample,
            sampleid=1,
            column={"lname": "tumor"},
            shapes_kwargs={"cmap": ["tab:orange"], "alpha": 0.1},
            fig_kwargs={"dpi": 300},
        ).show()
        is None
    )
    # scaling
    assert (
        pl.ShowShapes(
            astrosample,
            sampleid=1,
            scale=7,
            fig_kwargs={"dpi": 300},
        ).show()
        is None
    )
    # bounding box
    assert (
        pl.ShowShapes(
            astrosample,
            sampleid=1,
            bb=(29000, 13000, 33500, 20000),
            fig_kwargs={"dpi": 300},
        ).show()
        is None
    )


def test_basic_showshapes_cells(astrodb_wsi01):
    """
    Test that the image plotting methods work
    """
    astrosample = load_astrosample(
        sampleid=20,
        astrodb=astrodb_wsi01,
        cells_boundaries=True,
        cells_boundaries_kwargs={
            "columns": ["ptype"],
            "ptype": {"ptype": [2, 3]},
        },
    )
    #
    assert (
        pl.ShowShapes(
            astrosample,
            sampleid=20,
            bb=(26300, 11600, 27200, 12400),
            shapes_element_id="sampleid_20_cells_boundaries",
            fig_kwargs={"dpi": 300},
        ).show()
        is None
    )
    #
    assert (
        pl.ShowShapes(
            astrosample,
            sampleid=20,
            bb=(20000, 10000, 45000, 25000),
            shapes_kwargs={
                "cells_kwargs": {
                    "column": "ptype",
                    "cmap": astrodb_wsi01.cellmeta.phenotype,
                }
            },
        ).show()
        is None
    )
    #
    assert (
        pl.ShowShapes(
            astrosample,
            sampleid=20,
            bb=(20000, 10000, 45000, 25000),
            shapes_element_id="sampleid_20_cells_boundaries",
            shapes_kwargs={
                "cells_kwargs": {
                    "column": "ptype",
                    "cmap": astrodb_wsi01.cellmeta.phenotype,
                }
            },
        ).show()
        is None
    )
    #
    assert (
        pl.ShowShapes(
            astrosample,
            sampleid=20,
            bb=(26300, 11600, 27200, 12400),
            shapes_element_id="sampleid_20_cells_boundaries",
            shapes_kwargs={
                "cells_kwargs": {
                    "column": "ptype",
                    "cmap": astrodb_wsi01.cellmeta.phenotype,
                }
            },
        ).show()
        is None
    )


def test_basic_showshapes_cell_heatmap(astrodb_wsi01):
    """
    Test that the image plotting methods work
    """
    astrosample = load_astrosample(
        sampleid=20,
        astrodb=astrodb_wsi01,
        cells_boundaries=True,
        cells_table=True,
        cells_boundaries_kwargs={"ptype": {"ptype": [2, 3]}},
        cells_table_kwargs={"ptype": {"ptype": [2, 3]}},
    )
    #
    assert (
        pl.ShowShapes(
            astrosample,
            sampleid=20,
            shapes_element_id="sampleid_20_cells_boundaries",
            column="centirecell620",
            shapes_kwargs={"cmap": "magma"},
        ).show()
        is None
    )
