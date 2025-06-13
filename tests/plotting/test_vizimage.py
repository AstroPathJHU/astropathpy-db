"""
Test that the image plotting methods work
"""

from matplotlib import pyplot as plt
from sidus import plotting as pl


def test_basic_showimage(astrosample_1):
    """
    Default plotting
    """
    assert pl.ShowImage(sdata=astrosample_1).show() is None
    #
    plt.close("all")


def test_plot_kwargs(astrosample_1):
    """
    change fig_kwargs and imshow_kwargs
    """
    #
    assert (
        pl.ShowImage(
            astrosample_1,
            fig_kwargs={"figsize": (4, 3), "dpi": 300},
            imshow_kwargs={"alpha": 0.5},
        ).show()
        is None
    )
    #
    plt.close("all")


def test_scale_input(astrosample_1):
    """
    change the coordinate system
    """
    #
    assert (
        pl.ShowImage(
            astrosample_1,
            scale=7,
            fig_kwargs={"figsize": (4, 3), "dpi": 300},
        ).show()
        is None
    )
    #
    plt.close("all")


def test_axes_on(astrosample_1):
    """
    turn the axes on
    """
    #
    assert pl.ShowImage(astrosample_1, axes_visible=True).show() is None
    #
    plt.close("all")


def test_bounding_box(astrosample_1):
    """
    bounding box
    """
    #
    assert (
        pl.ShowImage(
            astrosample_1,
            bb=(29000, 13000, 33500, 20000),
            fig_kwargs={"figsize": (3, 3), "dpi": 300},
        ).show()
        is None
    )
    #
    plt.close("all")


def test_small_bounding_box(astrosample_1):
    """
    test smaller bounding box
    """
    #
    assert (
        pl.ShowImage(
            astrosample_1,
            bb=(32000, 15360, 33280, 16640),
            fig_kwargs={"figsize": (3, 3), "dpi": 300},
        ).show()
        is None
    )
    #
    plt.close("all")
