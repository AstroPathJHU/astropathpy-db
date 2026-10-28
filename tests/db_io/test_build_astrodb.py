# ruff: noqa: S106
# Authentication integration uses inert placeholder credentials.
# pylint: skip-file

"""tests for astrodb."""

import re

import pytest
import urllib3

from astropathdb import AstroDB
from astropathdb.db_io.dbconnect import CasJobsUrllib3Client
from astropathdb.logging import astropathdb_logger
from astropathdb.logging.exceptions import (
    CasJobsConnectionError,
    CasJobsFuturesConnectionError,
    CasJobsRequestError,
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
        #
        if db in ["wsi21", "ap10xtest"]:
            continue
        _ = testdb.schema.wsi_tables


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


def test_astrodb_casjobs_errors(astrodb_wsi02, mocker):
    """Test the casjobs error checking."""
    # bad query
    message = CasJobsConnectionError.HTTP_ERROR.split("\n")[0] % 500
    with pytest.raises(CasJobsConnectionError, match=re.escape(message)):
        astrodb_wsi02.query("select * from nothing")
    # bad futures query
    message = CasJobsFuturesConnectionError.FUTURES_ERROR % 1
    with pytest.raises(CasJobsFuturesConnectionError, match=re.escape(message)):
        astrodb_wsi02.query(["select * from nothing", "select top 2 * from dbo.celltag"])
    # request that never reaches the API
    mocker.patch.object(
        CasJobsUrllib3Client.http,
        "urlopen",
        side_effect=urllib3.exceptions.ProtocolError("dropped"),
    )
    message = CasJobsRequestError.REQUEST_ERROR % "dropped"
    with pytest.raises(CasJobsRequestError, match=re.escape(message)):
        astrodb_wsi02.query("select top 2 * from dbo.celltag")


@pytest.mark.usefixtures("casjobs_session")
def test_authentication_forwarding_when_constructing_and_reusing_astrodb(
    auth_session, fake_keyring
):
    """AstroDB forwards authentication options and child databases reuse its client."""
    db = AstroDB(username="account", password="placeholder", store="keyring")
    assert db.database == "wsi01"
    assert fake_keyring.passwords == {("astropathdb", "account"): "placeholder"}
    auth_session.login.assert_called_once_with("account", "placeholder")
    db.load_db_session("wsi02")
    assert db.wsi02 is not None
    auth_session.login.assert_called_once()
    reused = AstroDB(db_connection=db._casjobs_urllib3_pool, credential_filename="missing.txt")
    assert reused.database == "wsi01"
    auth_session.login.assert_called_once()
