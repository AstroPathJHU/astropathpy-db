"""tests for astrosample"""


class TestAstroSample:
    """test the refs classes"""

    def test_astrosample_init(self, astrosample):
        """test astrodb obj"""
        assert astrosample.database == "wsi01"

    def test_astrosample_load_db(self, astrosample):
        """test astrodb obj"""
        astrosample.load_db_session()
        test_stmt = astrosample.print_sql(
            astrosample.select("cellid", table_name="celltag").sampleid_filter(
                astrosample.sampleid
            ),
            as_string=True,
        )
        assert (
            "SELECT celltag.cellid \nFROM celltag \nWHERE sampleid = 1"
            == test_stmt
        )
