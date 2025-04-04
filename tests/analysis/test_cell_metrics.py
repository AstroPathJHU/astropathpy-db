"""tests for expression histograms"""

from astropathdb import analysis as al


# def test_cell_counts(astrodb_wsi01):
#    """
#    Test that the image can be cropped and a scale can be specified
#    """
#    data = al.get_cell_counts(astrodb=astrodb_wsi01)
#
#    assert data.shape == (433, 5)


def test_cell_densities(astrodb_wsi01):
    """
    Test that the image can be cropped and a scale can be specified
    """
    data = al.get_cell_densities(astrodb=astrodb_wsi01)
    assert data.shape == (433, 5)
    #
    data = al.get_cell_densities(
        astrodb=astrodb_wsi01, tdist={"tdist": 0, "operator": ">="}
    )
    assert data.shape == (427, 5)
    #
    data = al.get_cell_densities(
        astrodb=astrodb_wsi01,
        sampleid={"sampleid": (1, 2), "table_name": "celltag"},
    )
    assert data.shape == (12, 5)
    #
    data = al.get_cell_densities(
        astrodb=astrodb_wsi01,
        exprphenotype={"phenotype": "PD1", "bitwise": True},
    )
    assert data.shape == (427, 5)
    #
    data = al.get_cell_densities(
        astrodb=astrodb_wsi01, exprphenotype={"phenotype": "PD1"}
    )
    assert data.shape == (425, 5)
    #
    data = al.get_cell_densities(
        astrodb=astrodb_wsi01,
        exprphenotype={"phenotype": "PD1", "include": False, "bitwise": True},
    )
    assert data.shape == (429, 5)


def test_xy_expressions(astrodb_wsi01):
    """
    Test that the image can be cropped and a scale can be specified
    """
    data = al.get_xy_expression(
        astrodb=astrodb_wsi01,
        xopal="cmembrane540",
        yopal="cnucleus570",
        ptype={"phenotype": "CD8"},
        sampleid={"sampleid": 1},
    )
    assert data.shape == (1032, 2)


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


def test_distance_histograms(astrodb_wsi01):
    """
    Test that the image can be cropped and a scale can be specified
    """
    hist = al.get_distance_histogram(
        astrodb=astrodb_wsi01, ptype={"phenotype": "CD8"}
    )
    assert hist.shape == (160, 3)
    #
