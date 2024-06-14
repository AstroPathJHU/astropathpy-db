"""tests for astrodb"""

import os
from astropathdb import AstroDB


class TestAstroDB:
    """test the refs classes"""

    def test_astrodb_init(self, astrodb):
        """test astrodb obj"""
        db = astrodb
        assert db.database == "wsi02"

    def test_astrodb_all_dbs(self, astrodb):
        """test astrodb on all available dbs"""
        for db in astrodb.wsi_dbs_metadata:
            _ = AstroDB(
                username=os.environ["SCISERVER_USERNAME"],
                password=os.environ["SCISERVER_PASSWORD"],
                database=db,
                autobuild=True,
            )

    def test_astrodb_load_db_session(self, astrodb):
        """test load db session method"""
        astrodb.load_db_session("wsi02")

    def test_astrodb_cellmeta(self, astrodb):
        """test cellmeta attributes load"""
        _ = astrodb.cellmeta.batch
        _ = astrodb.cellmeta.boundarytype
        _ = astrodb.cellmeta.exprmarkers
        _ = astrodb.cellmeta.exprphenotype
        _ = astrodb.cellmeta.mergeconfig
        _ = astrodb.cellmeta.phenotype

    def test_astrodb_metadata(self, astrodb):
        """test metadata attributes load"""
        # _ = astrodb.metadata.annotationsinfo
        _ = astrodb.metadata.clinical
        _ = astrodb.metadata.cohort
        _ = astrodb.metadata.constants
        _ = astrodb.metadata.extendedclinical
        _ = astrodb.metadata.samples
        _ = astrodb.metadata.slides

    def test_astrodb_schema(self, astrodb):
        """test schema attributes load"""
        _ = astrodb.schema.wsi_tables
        _ = astrodb.schema.wsi_procedures
        _ = astrodb.schema.wsi_functions

    def test_astrodb_get_phenotype(self, astrodb):
        """test the get_phenotype method"""
        assert "CD8" == astrodb.cellmeta.get_phenotype(1)

    def test_astrodb_get_ptype(self, astrodb):
        """test the get_ptype method"""
        assert 1 == astrodb.cellmeta.get_ptype("CD8")

    def test_astrodb_sample_filter(self, astrodb):
        """test the get_ptype method"""
        astrodb.load_db_session()
        test_stmt = astrodb.print_sql(
            astrodb.select("cellid", table_name="celltag").sampleid_filter(1),
            as_string=True,
        )
        assert (
            "SELECT celltag.cellid \nFROM celltag \nWHERE sampleid = 1"
            == test_stmt
        )
