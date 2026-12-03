# pylint: skip-file

"""tests for astrodb."""

import re

import pandas as pd
import pytest
import sqlalchemy
import urllib3
from SciServer import Authentication
from sqlalchemy.dialects import mssql

from astropathdb import AstroDB
from astropathdb.db_io.build_astrodb import LoadDBSession
from astropathdb.db_io.dbconnect import CasJobsUrllib3Client, canonical_database_name
from astropathdb.logging import astropathdb_logger
from astropathdb.logging.exceptions import (
    AstroPathCredentialsError,
    AstroPathCredentialsFileNotFoundError,
    CasJobsConnectionError,
    CasJobsFuturesConnectionError,
    CasJobsRequestError,
    DatabaseNotValidError,
)
from astropathdb.shared._constants import APDBREF, APDBWSICONST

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


ALL_DATABASES = (*APDBWSICONST.PUBLIC_DATABASES, *APDBWSICONST.WSI_DATABASES)


def test_public_databases_refer_to_their_source_metadata():
    """Each public database has the metadata dictionary of the database it was built from."""
    sources = {
        "apmifwsi001_DR2": "wsi01",
        "apmifwsi002_DR3": "wsi02",
        "apmifwsi011_DR3": "wsi11",
        "apmifwsi013_DR2": "wsi13",
        "apmifwsi034_DR3": "wsi34",
    }
    assert set(AstroDB.public_dbs_metadata) == set(sources)
    for public, source in sources.items():
        assert AstroDB.public_dbs_metadata[public] is AstroDB.wsi_dbs_metadata[source]
    assert not set(AstroDB.public_dbs_metadata) & set(AstroDB.wsi_dbs_metadata)


@pytest.mark.parametrize("database", ALL_DATABASES)
def test_canonical_database_name_keeps_the_registered_spelling(database):
    """A registered name, in any letter case, resolves to its registered spelling."""
    assert canonical_database_name(database) == database
    assert canonical_database_name(database.lower()) == database
    assert canonical_database_name(database.upper()) == database
    assert canonical_database_name(database.swapcase()) == database


def test_canonical_database_name_resolves_the_letter_case():
    """Public names keep the capital ``DR``, private names are lower case."""
    assert canonical_database_name("apmifwsi001_dr2") == "apmifwsi001_DR2"
    assert canonical_database_name("APMIFWSI001_DR2") == "apmifwsi001_DR2"
    assert canonical_database_name("WSI01") == "wsi01"


@pytest.mark.parametrize("database", ["wsi99", "apmifwsi001_DR3", "apmifwsi001", "", None, 1])
def test_canonical_database_name_raises_for_unknown_names(database):
    """A name in neither registry raises, and the message lists the public databases."""
    with pytest.raises(DatabaseNotValidError) as error:
        canonical_database_name(database)
    assert repr(database) in str(error.value)
    assert all(name in str(error.value) for name in APDBWSICONST.PUBLIC_DATABASES)


def test_astrodb_defaults_to_the_public_database(offline_astrodb):
    """Without a database the default public database is used for the context and the ORM."""
    assert APDBREF.DEFAULT_DATABASE == "apmifwsi001_DR2"
    db, session = offline_astrodb()
    assert db.database == "apmifwsi001_DR2"
    session.assert_called_once()
    assert db.apmifwsi001_DR2.db == "apmifwsi001_DR2"
    #
    db.query("SELECT 1")
    execute_query = db._casjobs_urllib3_pool.execute_query
    assert execute_query.call_args.kwargs["context"] == "apmifwsi001_DR2"


@pytest.mark.parametrize(
    ("given", "canonical"),
    [
        ("apmifwsi002_dr3", "apmifwsi002_DR3"),
        ("APMIFWSI002_DR3", "apmifwsi002_DR3"),
        ("apmifwsi002_DR3", "apmifwsi002_DR3"),
        ("WSI02", "wsi02"),
        ("wsi02", "wsi02"),
    ],
)
def test_astrodb_database_is_the_canonical_name(offline_astrodb, given, canonical):
    """The database name is canonical however it is given to the constructor."""
    for args, kwargs in [((given,), {}), ((), {"database": given})]:
        db, session = offline_astrodb(*args, **kwargs)
        assert db.database == canonical
        assert db.cellmeta.database == db.metadata.database == db.schema.database == canonical
        session.assert_called_once()
        assert session.call_args.kwargs["db"] == canonical
        assert getattr(db, canonical).db == canonical
        db.query("SELECT 1")
        assert db._casjobs_urllib3_pool.execute_query.call_args.kwargs["context"] == canonical


def test_astrodb_database_setter_resolves_the_name(offline_astrodb):
    """Setting the database resolves its name, and the ORM attribute is named by it."""
    db, _ = offline_astrodb()
    db.database = "apmifwsi011_dr3"
    assert db.database == "apmifwsi011_DR3"
    assert db.apmifwsi011_DR3.db == "apmifwsi011_DR3"
    assert db.cellmeta.database == db.metadata.database == db.schema.database
    assert db.metadata.database == "apmifwsi011_DR3"
    #
    db.database = "WSI13"
    assert db.database == "wsi13"
    assert db.wsi13.db == "wsi13"
    assert db.schema.database == "wsi13"
    #
    with pytest.raises(DatabaseNotValidError):
        db.database = "wsi99"
    assert db.database == "wsi13"


def test_astrodb_load_db_session_resolves_the_name(offline_astrodb):
    """Loading a session by any spelling fills one attribute named by the canonical name."""
    db, session = offline_astrodb(database="wsi01")
    session.reset_mock()
    db.load_db_session("APMIFWSI034_dr3")
    assert db.database == "wsi01"
    assert db.apmifwsi034_DR3.db == "apmifwsi034_DR3"
    session.assert_called_once()
    # an existing session is not loaded again, in any spelling, unless asked
    db.load_db_session("apmifwsi034_DR3")
    db.load_db_session("wsi01")
    db.load_db_session()
    session.assert_called_once()
    db.load_db_session("APMIFWSI034_DR3", reload=True)
    assert session.call_count == 2
    assert not hasattr(db, "APMIFWSI034_DR3")
    with pytest.raises(DatabaseNotValidError):
        db.load_db_session("wsi99")


def test_astrodb_init_raises_for_an_unknown_database(offline_astrodb):
    """An unknown database name raises when the connection is built."""
    with pytest.raises(DatabaseNotValidError):
        offline_astrodb(database="wsi99")


def schema_query_result(*columns):
    """The two result sets of the schema query for (table, column, data type) rows."""
    return [
        pd.DataFrame(
            [(*column, None, None) for column in columns],
            columns=["TABLE_NAME", "COLUMN_NAME", "DATA_TYPE", "MAX_LEN", "NUM_PREC"],
        ),
        pd.DataFrame(columns=["TABLE_NAME", "PRIMARYKEYCOLUMN"]),
    ]


def test_load_db_session_maps_datetime2(mocker):
    """A ``datetime2`` column, as in the release information table, maps to DATETIME2."""
    connection = mocker.Mock()
    connection.execute_query.return_value = schema_query_result(
        ("releaseinfo", "release", "varchar"),
        ("releaseinfo", "creationdate", "datetime2"),
    )
    session = LoadDBSession(db="apmifwsi001_DR2", db_connection=connection)
    assert isinstance(session.releaseinfo.creationdate.type, mssql.DATETIME2)
    assert isinstance(session.releaseinfo.release.type, sqlalchemy.VARCHAR)


def test_load_db_session_raises_for_an_unknown_data_type(mocker):
    """A column type without an ORM type raises and names the column, table and type."""
    connection = mocker.Mock()
    connection.execute_query.return_value = schema_query_result(
        ("releaseinfo", "creationdate", "datetimeoffset"),
    )
    message = (
        "Unknown data type for column: creationdate in table: releaseinfo -- datetimeoffset"
    )
    with pytest.raises(ValueError, match=re.escape(message)):
        LoadDBSession(db="apmifwsi001_DR2", db_connection=connection)
