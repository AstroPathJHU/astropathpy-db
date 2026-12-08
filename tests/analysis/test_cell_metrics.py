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


def test_distance_histogram_profiles_each_sample_when_by_sample(astrodb_wsi01):
    """Each sample and phenotype has a zero-filled, normalized profile that sums to the pooled."""
    bins = {"sampleid": (47, 49), "step_size": 500, "distance": [-1000, 2000]}
    hist = al.get_distance_histogram(astrodb=astrodb_wsi01, by_sample=True, min_area=0, **bins)
    columns = ["sampleid", "phenotype", "dist", "area", "cells", "density", "norm_density"]
    assert list(hist.columns) == columns
    assert hist.groupby(["sampleid", "dist"])["phenotype"].nunique().eq(6).all()
    #
    # Sample 47 has 3 FoxP3 cells among 12371 random points in one bin and 1 among 1168 in another.
    sample = hist[hist["sampleid"] == 47].set_index("phenotype")
    inner, outer = 3 / 12371, 1 / 1168
    expected = [0, inner / (inner + outer), 0, outer / (inner + outer), 0]
    np.testing.assert_allclose(sample.loc["FoxP3", "norm_density"], expected, rtol=1e-9)
    assert (sample.loc["FoxP3CD8", "density"] == 0).all()
    assert sample.loc["FoxP3CD8", "norm_density"].isna().all()
    #
    pooled = al.get_distance_histogram(astrodb=astrodb_wsi01, ptype="CD8", **bins)
    cd8 = hist[hist["phenotype"] == "CD8"].groupby("dist")[["cells", "area"]].sum()
    np.testing.assert_allclose(cd8["cells"] / cd8["area"], pooled["density"], rtol=1e-9)


@pytest.mark.parametrize(
    ("kwargs", "outer"),
    [({}, [500, 0]), ({"min_area": 0.02}, [500, 500])],
    ids=["default", "given"],
)
def test_distance_histogram_drops_small_bins_when_min_area(astrodb_wsi01, kwargs, outer):
    """Bins with less tissue than the minimum area are left out and each profile renormalized."""
    bins = {"sampleid": (47, 49), "step_size": 500, "distance": [-1000, 2000]}
    hist = al.get_distance_histogram(astrodb=astrodb_wsi01, by_sample=True, **kwargs, **bins)
    # The outermost bins of samples 47 and 49 hold 0.017 and 0.023 mm² of tissue.
    assert hist.groupby("sampleid")["dist"].max().tolist() == outer
    totals = hist.groupby(["sampleid", "phenotype"])["norm_density"].sum(min_count=1)
    np.testing.assert_allclose(totals.dropna(), 1, rtol=1e-9)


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
