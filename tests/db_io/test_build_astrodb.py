# pylint: skip-file

"""tests for astrodb."""

import time

import pytest
from SciServer import Authentication

from astropathdb import AstroDB
from astropathdb.logging import astropathdb_logger
from astropathdb.logging.exceptions import (
    AstroPathCredentialsError,
    AstroPathCredentialsFileNotFoundError,
    CasJobsConnectionError,
    CasJobsFuturesConnectionError,
)

astropathdb_logger.setLevel("CRITICAL")


def test_astrodb_init(astrodb_wsi02):
    """Test init and verify the database."""
    db = astrodb_wsi02
    assert db.database == "wsi02"


def test_astrodb_all_dbs(astrodb_wsi02):
    """Test astrodb init on all available dbs."""
    for db in astrodb_wsi02.wsi_dbs_metadata:
        #
        testdb = AstroDB(database=db, db_connection=astrodb_wsi02._casjobs_urllib3_pool)
        time.sleep(2)
        #
        if db in ["wsi21", "ap10xtest"]:
            continue
        _ = testdb.schema.wsi_tables
        time.sleep(2)


def test_astrodb_load_db_session(astrodb_wsi02):
    """Test load db session method with all databases."""
    astrodb_wsi02.load_db_session("wsi01")
    ptypes = astrodb_wsi02.query(
        astrodb_wsi02.select(astrodb_wsi02.wsi01.phenotype), db="wsi01"
    )
    assert ptypes.shape == (6, 3)


def test_astrodb_get_phenotype(astrodb_wsi02):
    """Test the get_phenotype method."""
    assert astrodb_wsi02.cellmeta.get_phenotype(1) == "CD8"


def test_astrodb_get_ptype(astrodb_wsi02):
    """Test the get_ptype method."""
    assert astrodb_wsi02.cellmeta.get_ptype("CD8") == 1


def test_astrodb_casjobs_errors(astrodb_wsi02):
    """Test the casjobs error checking."""
    # bad query
    with pytest.raises(CasJobsConnectionError):
        astrodb_wsi02.query("select * from nothing")
    # bad futures query
    with pytest.raises(CasJobsFuturesConnectionError):
        astrodb_wsi02.query(["select * from nothing", "select top 2 * from dbo.celltag"])


def test_astrodb_credentials_errors():
    """Test the credential input error checking."""
    #
    Authentication.token.value = None
    #
    with pytest.raises(AstroPathCredentialsError):
        AstroDB()
    #
    with pytest.raises(Exception, match=r"Error when logging in*"):
        AstroDB(username="b", password="a")  # noqa: S106
    #
    with pytest.raises(AstroPathCredentialsFileNotFoundError):
        AstroDB(credential_filename="invalid_path.txt")
