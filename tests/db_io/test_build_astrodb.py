# pylint: skip-file

"""tests for astrodb."""

import re

import pytest
import urllib3
from SciServer import Authentication

from astropathdb import AstroDB
from astropathdb.db_io.dbconnect import CasJobsUrllib3Client
from astropathdb.logging import astropathdb_logger
from astropathdb.logging.exceptions import (
    AstroPathCredentialsError,
    AstroPathCredentialsFileNotFoundError,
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


def test_astrodb_init_raises_when_credentials_are_missing_or_rejected(mocker):
    """Init fails for a missing credentials file, rejected credentials, or no credentials."""
    mocker.patch.object(Authentication.token, "value", None)
    login = mocker.patch.object(
        Authentication, "login", side_effect=Exception("Error when logging in")
    )
    # credential_filename that does not exist
    path = "invalid_path.txt"
    message = AstroPathCredentialsFileNotFoundError.CREDENTIALS_FILE_NOT_FOUND % path
    with pytest.raises(AstroPathCredentialsFileNotFoundError, match=re.escape(message)):
        AstroDB(credential_filename=path)
    # username and password that SciServer rejects
    with pytest.raises(Exception, match="Error when logging in"):
        AstroDB(username="b", password="a")  # noqa: S106
    login.assert_called_once_with("b", "a")
    # nothing given and no earlier login; the mocked login never sets a token
    login.side_effect = None
    message = AstroPathCredentialsError.INVALID_CREDENTIALS_INPUT
    with pytest.raises(AstroPathCredentialsError, match=re.escape(message)):
        AstroDB()
