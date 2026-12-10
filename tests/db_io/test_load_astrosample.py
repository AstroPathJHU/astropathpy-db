"""tests for astrosample."""

import pytest
from spatialdata import SpatialData

from astropathdb import AstroDB, load_astrosample
from astropathdb.db_io.load_sample import AstroSample


class TestAstroSample:
    """An astrosample built from an astrodb shares its connection state."""

    def test_orms_shared_when_built_from_astrodb(self, schema_client):
        """The ORM of every loaded database is shared with the astrodb, and none is queried."""
        client = schema_client(("celltag", "cellid", "int"))
        astrodb = AstroDB(database="apmifwsi001_dr2", db_connection=client)
        astrodb.load_db_session("WSI02")
        client.reset_mock()
        sample = AstroSample.from_astrodb(sdata=SpatialData(), astrodb=astrodb, sampleid=19)
        client.execute_query.assert_not_called()
        assert sample.database == "apmifwsi001_DR2"
        for name in ("apmifwsi001_DR2", "wsi02"):
            assert vars(sample)[name] is vars(astrodb)[name]


class TestLoadAstrosample:
    """load_astrosample reads the requested elements of a sample into SpatialData."""

    def test_requested_elements_when_loading_from_wsi01(self, astrodb_wsi01):
        """A wsi01 sample loads its image, annotations, cells and cell shapes."""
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

    def test_image_pyramid_when_loading_from_public_database(self, astrodb_apmifwsi001_dr2):
        """A public database sample loads its full image pyramid."""
        sdata = load_astrosample(
            sampleid=19, astrodb=astrodb_apmifwsi001_dr2, annotations=False
        )
        image = sdata["sampleid_19_image"]
        assert len(image.groups) == 11
        assert image["scale0"]["image"].shape == (8, 33280, 38656)

    def test_cell_elements_when_loading_from_public_database(self, astrodb_apmifwsi011_dr3):
        """A public database sample loads its cells, positions and boundaries."""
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

    def test_requested_elements_when_markers_differ_in_wsi02(self, astrodb_wsi02):
        """A wsi02 sample, whose markers differ, loads its image, annotations and cells."""
        sdata = load_astrosample(
            sampleid=100,
            astrodb=astrodb_wsi02,
            cells_table={"ptype": 2},
        )
        assert len(sdata["sampleid_100_image"].groups) == 11
        assert sdata["sampleid_100_annotations"].shape == (4, 5)
        assert sdata["sampleid_100_mIF"].shape == (2111, 6)

    def test_requested_elements_when_layers_differ_in_wsi03(self, casjobs_client):
        """A wsi03 sample, with other image layers, loads its image, annotations and cells."""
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

    def test_second_sample_added_when_sdata_given(self, astrodb_wsi01):
        """A second sample loads into the SpatialData that holds the first."""
        sdata = load_astrosample(sampleid=1, astrodb=astrodb_wsi01, annotations=False)
        assert len(sdata["sampleid_1_image"].groups) == 11
        load_astrosample(sampleid=2, sdata=sdata, astrodb=astrodb_wsi01, annotations=False)
        assert len(sdata["sampleid_2_image"].groups) == 11

    def test_boundaries_added_when_sample_already_loaded(self, astrodb_wsi01):
        """Cell boundaries load into the SpatialData of an already loaded sample."""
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

    @pytest.mark.usefixtures("casjobs_session")
    @pytest.mark.parametrize(
        ("database", "sample", "shape"),
        [(None, 19, (8, 33280, 38656)), ("WSI01", 1, (8, 42496, 66048))],
        ids=["default", "named"],
    )
    def test_db_named_or_default_when_no_astrodb(self, auth_session, database, sample, shape):
        """Without an astrodb, the sample is read from the named database or the default."""
        auth_session.token = "offline"  # noqa: S105 - placeholder token
        sdata = load_astrosample(sampleid=sample, database=database, annotations=False)
        assert sdata[f"sampleid_{sample}_image"]["scale0"]["image"].shape == shape
