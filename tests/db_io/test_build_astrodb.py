"""tests for astrodb"""

import os
from astropathdb import AstroDB


def test_astrodb_init(astrodb_wsi02):
    """test init and verify the database"""
    db = astrodb_wsi02
    assert db.database == "wsi02"


def test_astrodb_all_dbs(astrodb_wsi02):
    """test astrodb init on all available dbs"""
    for db in astrodb_wsi02.wsi_dbs_metadata:
        _ = AstroDB(
            username=os.environ["SCISERVER_USERNAME"],
            password=os.environ["SCISERVER_PASSWORD"],
            database=db,
        )


def test_astrodb_load_db_session(astrodb_wsi02):
    """test load db session method with all databases"""
    for db in astrodb_wsi02.wsi_dbs_metadata:
        astrodb_wsi02.load_db_session(db)


def test_astrodb_cellmeta(astrodb_wsi02):
    """test that cellmeta attributes load"""
    for db in astrodb_wsi02.wsi_dbs_metadata:
        if db in ["wsi21", "ap10xtest"]:
            continue
        testdb = AstroDB(
            username=os.environ["SCISERVER_USERNAME"],
            password=os.environ["SCISERVER_PASSWORD"],
            database=db,
        )
        _ = testdb.cellmeta.batch
        # _ = testdb.cellmeta.boundarytype
        _ = testdb.cellmeta.exprmarkers
        _ = testdb.cellmeta.exprphenotype
        _ = testdb.cellmeta.mergeconfig
        _ = testdb.cellmeta.phenotype


def test_astrodb_metadata(astrodb_wsi02):
    """test that metadata attributes load for all dbs"""
    for db in astrodb_wsi02.wsi_dbs_metadata:
        if db in ["wsi21", "ap10xtest"]:
            continue
        testdb = AstroDB(
            username=os.environ["SCISERVER_USERNAME"],
            password=os.environ["SCISERVER_PASSWORD"],
            database=db,
        )
        _ = testdb.metadata.clinical
        _ = testdb.metadata.cohort
        _ = testdb.metadata.constants
        # _ = testdb.metadata.extendedclinical
        _ = testdb.metadata.samples
        _ = testdb.metadata.slides


def test_astrodb_schema(astrodb_wsi02):
    """test that schema attributes load for all dbs"""
    for db in astrodb_wsi02.wsi_dbs_metadata:
        if db in ["wsi21", "ap10xtest"]:
            continue
        testdb = AstroDB(
            username=os.environ["SCISERVER_USERNAME"],
            password=os.environ["SCISERVER_PASSWORD"],
            database=db,
        )
        _ = testdb.schema.wsi_tables
        _ = testdb.schema.wsi_procedures
        _ = testdb.schema.wsi_functions


def test_astrodb_get_phenotype(astrodb_wsi02):
    """test the get_phenotype method"""
    assert "CD8" == astrodb_wsi02.cellmeta.get_phenotype(1)


def test_astrodb_get_ptype(astrodb_wsi02):
    """test the get_ptype method"""
    assert 1 == astrodb_wsi02.cellmeta.get_ptype("CD8")
