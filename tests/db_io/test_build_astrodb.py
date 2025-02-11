"""tests for astrodb"""

from astropathdb import AstroDB


def test_astrodb_init(astrodb_wsi02):
    """test init and verify the database"""
    db = astrodb_wsi02
    assert db.database == "wsi02"


def test_astrodb_all_dbs(astrodb_wsi02, username, password):
    """test astrodb init on all available dbs"""
    for db in astrodb_wsi02.wsi_dbs_metadata:
        #
        testdb = AstroDB(username=username, password=password, database=db)
        #
        if db in ["wsi21", "ap10xtest"]:
            continue
        # test cellmeta tables
        _ = testdb.cellmeta.batch
        # test metadata tables
        _ = testdb.metadata.clinical
        # test schemas tables
        _ = testdb.schema.wsi_tables


def test_astrodb_load_db_session(astrodb_wsi02):
    """test load db session method with all databases"""
    astrodb_wsi02.load_db_session("wsi01")
    ptypes = astrodb_wsi02.query(
        astrodb_wsi02.select(astrodb_wsi02.wsi01.phenotype), db="wsi01"
    )
    assert ptypes.shape == (6, 3)


def test_astrodb_get_phenotype(astrodb_wsi02):
    """test the get_phenotype method"""
    assert "CD8" == astrodb_wsi02.cellmeta.get_phenotype(1)


def test_astrodb_get_ptype(astrodb_wsi02):
    """test the get_ptype method"""
    assert 1 == astrodb_wsi02.cellmeta.get_ptype("CD8")
