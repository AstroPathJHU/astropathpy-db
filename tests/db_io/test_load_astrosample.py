"""tests for astrosample."""

from spatialdata import SpatialData

from astropathdb import AstroDB, load_astrosample
from astropathdb.db_io.load_sample import AstroSample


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
    assert sdata["sampleid_1_cells_positions"].shape == (1205, 3)
    assert sdata["sampleid_1_cells_boundaries"].shape == (1195, 1)
    assert sdata["sampleid_1_mIF"].shape == (1205, 6)


def test_astrosample_public_image(astrodb_apmifwsi001_dr2):
    """Test loading the image of a public database sample."""
    sdata = load_astrosample(sampleid=19, astrodb=astrodb_apmifwsi001_dr2, annotations=False)
    image = sdata["sampleid_19_image"]
    assert len(image.groups) == 11
    assert image["scale0"]["image"].shape == (8, 33280, 38656)


def test_astrosample_public_cells(astrodb_apmifwsi011_dr3):
    """Test loading the cells, positions and boundaries of a public database sample."""
    sdata = load_astrosample(
        sampleid=669,
        astrodb=astrodb_apmifwsi011_dr3,
        image=False,
        annotations=False,
        cells_table=True,
        cells_positions=True,
        cells_boundaries={"ptype": 2},
    )
    assert sdata["sampleid_669_cells_positions"].shape == (3738, 3)
    assert sdata["sampleid_669_cells_boundaries"].shape == (115, 1)
    assert sdata["sampleid_669_mIF"].shape == (3738, 6)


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
    assert sdata["sampleid_1_cells_boundaries"].shape == (1195, 1)


def test_load_astrosample_defaults_to_the_public_database(mocker):
    """Without an astrodb or a database the default public database is connected."""
    astrodb = mocker.patch("astropathdb.db_io.load_sample.AstroDB")
    mocker.patch("astropathdb.db_io.load_sample.AstroSample")
    load_astrosample(sampleid=19)
    astrodb.assert_called_once_with()
    astrodb.reset_mock()
    load_astrosample(sampleid=19, database="WSI01")
    astrodb.assert_called_once_with(database="WSI01")


def test_astrosample_from_astrodb_keeps_the_loaded_orms(offline_astrodb):
    """The ORM of every loaded database is shared with the astrodb, and none is loaded."""
    astrodb, session = offline_astrodb(database="apmifwsi001_dr2")
    astrodb.load_db_session("WSI02")
    loaded = session.call_count
    sample = AstroSample.from_astrodb(sdata=SpatialData(), astrodb=astrodb, sampleid=19)
    assert session.call_count == loaded
    assert sample.database == "apmifwsi001_DR2"
    for name in ("apmifwsi001_DR2", "wsi02"):
        assert vars(sample)[name] is vars(astrodb)[name]
