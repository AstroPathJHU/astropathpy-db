"""tests for astrosample."""

from astropathdb import AstroDB, load_astrosample


def test_astrosample_wsi01_init(astrodb_wsi01):
    """Test astrosample init for wsi01 sample."""
    sdata = load_astrosample(
        sampleid=1,
        astrodb=astrodb_wsi01,
        cells_table={"ptype": 2},
        cells_positions={"ptype": 2},
        cells_boundaries={"ptype": 2},
    )
    assert len(sdata["sampleid_1_image"].groups) == 11
    assert sdata["sampleid_1_annotations"].shape == (2, 5)
    assert sdata["sampleid_1_cells_positions"].shape == (1032, 3)
    assert sdata["sampleid_1_cells_boundaries"].shape == (1032, 1)
    assert sdata["sampleid_1_mIF"].shape == (1032, 6)


def test_astrosample_wsi02_init(astrodb_wsi02):
    """Test astrosample init for wsi02 sample (has different markers)."""
    sdata = load_astrosample(
        sampleid=100,
        astrodb=astrodb_wsi02,
        cells_table={"ptype": 2},
    )
    assert len(sdata["sampleid_100_image"].groups) == 11
    assert sdata["sampleid_100_annotations"].shape == (4, 5)
    assert sdata["sampleid_100_mIF"].shape == (2111, 6)


def test_astrosample_wsi03_init(casjobs_client):
    """Test astrosample init for wsi03 sample (has different image layers)."""
    astrodb_wsi03 = AstroDB(database="wsi03", db_connection=casjobs_client)
    #
    sdata = load_astrosample(
        sampleid=201,
        astrodb=astrodb_wsi03,
        cells_table={"ptype": 1},
    )
    assert len(sdata["sampleid_201_image"].groups) == 11
    assert sdata["sampleid_201_annotations"].shape == (3, 5)
    assert sdata["sampleid_201_mIF"].shape == (3522, 6)


def test_astrosample_load_two_samples(astrodb_wsi01):
    """Test loading a second sample into an existing SpatialData."""
    sdata = load_astrosample(sampleid=1, astrodb=astrodb_wsi01, annotations=False)
    assert len(sdata["sampleid_1_image"].groups) == 11
    load_astrosample(sampleid=2, sdata=sdata, astrodb=astrodb_wsi01, annotations=False)
    assert len(sdata["sampleid_2_image"].groups) == 11


def test_astrosample_load_boundaries_later(astrodb_wsi01):
    """Test adding cell boundaries to an already loaded sample."""
    sdata = load_astrosample(sampleid=1, astrodb=astrodb_wsi01, annotations=False)
    assert len(sdata["sampleid_1_image"].groups) == 11
    load_astrosample(
        sampleid=1,
        sdata=sdata,
        astrodb=astrodb_wsi01,
        annotations=False,
        cells_boundaries={"ptype": 2},
    )
    assert sdata["sampleid_1_cells_boundaries"].shape == (1032, 1)
