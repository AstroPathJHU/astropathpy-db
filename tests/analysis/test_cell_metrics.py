"""tests for expression histograms."""

import numpy as np
import pandas as pd
import pytest
from anndata import AnnData

from astropathdb import analysis as al


def test_cell_densities(astrodb_wsi01):
    """Densities follow each filter, and a sampleid filter needs no table name."""
    data = al.get_cell_densities(astrodb=astrodb_wsi01)
    assert data.shape == (427, 5)
    #
    data = al.get_cell_densities(astrodb=astrodb_wsi01, tdist={"tdist": 0, "operator": ">="})
    assert data.shape == (420, 5)
    #
    data = al.get_cell_densities(
        astrodb=astrodb_wsi01,
        sampleid={"sampleid": (1, 2), "table_name": "celltag"},
    )
    assert data.shape == (12, 5)
    data = al.get_cell_densities(astrodb=astrodb_wsi01, sampleid={"sampleid": (1, 2)})
    assert data.shape == (12, 5)
    #
    data = al.get_cell_densities(
        astrodb=astrodb_wsi01,
        exprphenotype={"phenotype": "PD1", "bitwise": True},
    )
    assert data.shape == (421, 5)
    #
    data = al.get_cell_densities(astrodb=astrodb_wsi01, exprphenotype={"phenotype": "PD1"})
    assert data.shape == (419, 5)
    #
    data = al.get_cell_densities(
        astrodb=astrodb_wsi01,
        exprphenotype={"phenotype": "PD1", "include": False, "bitwise": True},
    )
    assert data.shape == (423, 5)


def test_xy_expressions(astrodb_wsi01):
    """The xy expressions of a sample, and an opal outside the expression columns raises."""
    data = al.get_xy_expression(
        astrodb=astrodb_wsi01,
        xopal="cmembrane540",
        yopal="cnucleus570",
        ptype={"phenotype": "CD8"},
        sampleid={"sampleid": 1},
    )
    assert data.shape == (1031, 2)
    #
    with pytest.raises(ValueError, match="opal input cmembrane780 is not valid"):
        al.get_xy_expression(astrodb=astrodb_wsi01, xopal="cmembrane780")


def test_expression_histograms(astrodb_wsi01):
    """Test that the image can be cropped and a scale can be specified."""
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
    """Test that the image can be cropped and a scale can be specified."""
    hist = al.get_distance_histogram(astrodb=astrodb_wsi01, ptype={"phenotype": "CD8"})
    assert hist.shape == (160, 3)
    #


def test_expression_histogram_from_sdata_uses_the_table_name():
    """The table name given with a spatialdata object selects the table to histogram."""
    expression = np.random.default_rng(0).uniform(0.1, 5, size=(200, 1))
    table = AnnData(X=expression, var=pd.DataFrame(index=["cmembrane520"]))
    sdata = {"sampleid_19_mIF": table}
    #
    hist = al.get_expression_histogram(sdata=sdata, table_name="sampleid_19_mIF")
    assert list(hist.columns) == ["midpoints", "density", "counts"]
    assert hist["counts"].sum() == 200


def test_expression_histogram_from_sdata_validates_the_opal():
    """A suffix of a column resolves as for a database, and an unknown opal raises."""
    expression = np.random.default_rng(0).uniform(0.1, 5, size=(200, 2))
    table = AnnData(X=expression, var=pd.DataFrame(index=["cmembrane520", "cmembrane540"]))
    sdata = {"sampleid_19_mIF": table}
    #
    full_name = al.get_expression_histogram(
        sdata=sdata, table_name="sampleid_19_mIF", opal="cmembrane540"
    )
    suffix = al.get_expression_histogram(sdata=sdata, table_name="sampleid_19_mIF", opal="540")
    pd.testing.assert_frame_equal(suffix, full_name)
    default = al.get_expression_histogram(sdata=sdata, table_name="sampleid_19_mIF")
    assert not default.equals(suffix)
    #
    with pytest.raises(ValueError, match="opal input nothing is not valid"):
        al.get_expression_histogram(sdata=sdata, table_name="sampleid_19_mIF", opal="nothing")
