"""test show image plotting"""

from astropathdb import load_astrosample
from astropathdb import plotting as pl


def test_basic_showimage(astrodb_wsi01):
    """
    Test that the image plotting methods work
    """
    astrosample = load_astrosample(sampleid=66, astrodb=astrodb_wsi01)
    #
    assert pl.ShowImage(spatial=astrosample).show() is None
    # change fig_kwargs and imshow_kwargs
    assert (
        pl.ShowImage(
            astrosample,
            fig_kwargs={"figsize": (4, 3), "dpi": 300},
            imshow_kwargs={"alpha": 0.5},
        ).show()
        is None
    )
    # change the coordinate system
    assert (
        pl.ShowImage(
            astrosample,
            scale=7,
            fig_kwargs={"figsize": (4, 3), "dpi": 300},
        ).show()
        is None
    )
    # turn the axes on
    assert pl.ShowImage(astrosample, axes_visible=True).show() is None
    # bounding box
    assert (
        pl.ShowImage(
            astrosample,
            bb=(48100, 11900, 57600, 21400),
            fig_kwargs={"figsize": (3, 3), "dpi": 300},
        ).show()
        is None
    )
    # smaller bounding box
    assert (
        pl.ShowImage(
            astrosample,
            bb=(52000, 15250, 54000, 17250),
            fig_kwargs={"figsize": (3, 3), "dpi": 300},
        ).show()
        is None
    )
