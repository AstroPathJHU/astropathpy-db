"""tests for astrosample"""

from astropathdb import load_astrosample


def test_astrosample_wsi01_init(astrodb_wsi01):
    """
    Test astrosample init for wsi01 sample
    """
    sdata = load_astrosample(
        sampleid=1,
        astrodb=astrodb_wsi01,
        cells_boundaries=True,
        cells_positions=True,
        cells_table=True,
    )
    assert len(sdata["sampleid_1_image"].groups) == 11
    assert sdata["sampleid_1_annotations"].shape == (2, 3)
    assert sdata["sampleid_1_cells_positions"].shape == (48577, 4)
    assert sdata["sampleid_1_cells_boundaries"].shape == (48577, 3)
    assert sdata["sampleid_1_mIF"].shape == (48577, 6)


def test_astrosample_wsi02_init(astrodb_wsi02):
    """
    Test astrosample init for wsi02 sample
    """
    sdata = load_astrosample(
        sampleid=100,
        astrodb=astrodb_wsi02,
        cells_boundaries=True,
        cells_positions=True,
        cells_table=True,
    )
    assert len(sdata["sampleid_100_image"].groups) == 11
    assert sdata["sampleid_100_annotations"].shape == (4, 3)
    assert sdata["sampleid_100_cells_positions"].shape == (74767, 4)
    assert sdata["sampleid_100_cells_boundaries"].shape == (74743, 3)
    assert sdata["sampleid_100_mIF"].shape == (74767, 6)


def test_astrosample_wsi03_init(astrodb_wsi03):
    """
    Test astrosample init for wsi03 sample
    """
    sdata = load_astrosample(
        sampleid=201,
        astrodb=astrodb_wsi03,
        cells_positions=True,
        cells_table=True,
        cells_positions_kwargs={"ptype": {"ptype": [1]}},
        cells_table_kwargs={"ptype": {"ptype": [1]}},
    )
    assert len(sdata["sampleid_201_image"].groups) == 11
    assert sdata["sampleid_201_annotations"].shape == (3, 3)
    assert sdata["sampleid_201_cells_positions"].shape == (3522, 4)
    assert sdata["sampleid_201_mIF"].shape == (3522, 6)


def test_astrosample_load_two_samples(astrodb_wsi01):
    """
    Test astrosample init for wsi03 sample
    """
    sdata = load_astrosample(sampleid=1, astrodb=astrodb_wsi01)
    assert len(sdata["sampleid_1_image"].groups) == 11
    load_astrosample(sampleid=2, sdata=sdata, astrodb=astrodb_wsi01)
    assert len(sdata["sampleid_2_image"].groups) == 11


def test_astrosample_load_boundaries_later(astrodb_wsi01):
    """
    Test astrosample init for wsi03 sample
    """
    sdata = load_astrosample(sampleid=1, astrodb=astrodb_wsi01)
    assert len(sdata["sampleid_1_image"].groups) == 11
    load_astrosample(
        sampleid=1, sdata=sdata, astrodb=astrodb_wsi01, cells_boundaries=True
    )
    assert sdata["sampleid_1_cells_boundaries"].shape == (48577, 3)
