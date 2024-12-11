"""tests for expression histograms"""

from astropathdb import analysis as al


def test_expression_histograms(astrodb_wsi01):
    """
    Test that the image can be cropped and a scale can be specified
    """
    data = al.get_expression_histogram(astrodb=astrodb_wsi01)
    assert data.shape == (220, 3)
    #
    data = al.get_expression_histogram(
        astrodb=astrodb_wsi01,
        sampleid={"sampleid": 1},
        ptype={"phenotype": "CD8"},
        opal="cmembrane540",
    )
    assert data.shape == (220, 3)
