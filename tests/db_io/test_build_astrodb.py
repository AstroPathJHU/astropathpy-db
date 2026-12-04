# pylint: skip-file

"""tests for astrodb."""

import copy
import logging
import re
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from types import SimpleNamespace

import pandas as pd
import pytest
import sqlalchemy
import urllib3
from SciServer import Authentication
from sidus.shared._constants import MIFDEFCONST
from sqlalchemy.dialects import mssql

from astropathdb import AstroDB
from astropathdb.db_io.build_astrodb import LoadDBSession
from astropathdb.db_io.dbconnect import (
    CasJobsUrllib3Client,
    SciBase,
    canonical_database_name,
)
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


def test_astrodb_all_public_dbs(casjobs_client):
    """Test astrodb init on all public dbs, whose information table has a datetime2 column."""
    for db in AstroDB.public_dbs_metadata:
        #
        testdb = AstroDB(database=db, db_connection=casjobs_client)
        assert testdb.database == db
        _ = testdb.schema.wsi_tables
        creationdate = getattr(testdb, db).releaseinfo.creationdate
        assert isinstance(creationdate.type, mssql.DATETIME2)


def test_astrodb_uses_the_default_database(casjobs_client):
    """Without a database the default public database is connected and queried."""
    db = AstroDB(db_connection=casjobs_client)
    assert db.database == APDBREF.DEFAULT_DATABASE
    samples = db.query(db.select("sampleid", table_name="samples").limit(3))
    assert samples.shape == (3, 1)
    assert db._casjobs_urllib3_pool is casjobs_client


def test_astrodb_public_zoomc_is_a_synonym_with_an_orm_table(casjobs_client):
    """The ORM table of zoomc, a synonym in the public databases, is defined on first use."""
    db = AstroDB(database="apmifwsi001_DR2", db_connection=casjobs_client)
    session = db.apmifwsi001_DR2
    assert "zoomc" not in session.table_names
    zoomc = session.zoomc
    assert "zoomc" in session.table_names
    assert set(zoomc.__table__.columns.keys()) == {
        "sampleid",
        "level",
        "x",
        "y",
        "ztype",
        "img",
    }
    assert isinstance(zoomc.ztype.type, mssql.TINYINT)
    assert isinstance(zoomc.img.type, sqlalchemy.VARBINARY)
    assert db.print_sql(db.select("ztype", table_name="zoomc"), as_string=True) == (
        "SELECT zoomc.ztype \nFROM zoomc"
    )
    with pytest.raises(AttributeError, match="no attribute 'nothing'"):
        _ = session.nothing


def test_astrodb_public_metadata(astrodb_apmifwsi001_dr2):
    """Public databases have the astroid of a sample and no extended clinical table."""
    samples = astrodb_apmifwsi001_dr2.metadata.samples
    assert "astroid" in samples.columns
    assert samples["sampleid"].is_unique
    #
    message = "Invalid object name 'extendedclinical'"
    with pytest.raises(CasJobsConnectionError, match=re.escape(message)):
        _ = astrodb_apmifwsi001_dr2.metadata.extendedclinical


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


def test_canonical_database_name_does_not_rebuild_its_lookup(mocker):
    """The registries are read once, not on each call."""

    class CountingRegistry(dict):
        iterations = 0

        def __iter__(self):
            type(self).iterations += 1
            return super().__iter__()

    for registry in ("PUBLIC_DATABASES", "WSI_DATABASES"):
        mocker.patch.object(APDBWSICONST, registry, CountingRegistry({"x": {}}))
    assert canonical_database_name("APMIFWSI001_dr2") == "apmifwsi001_DR2"
    assert canonical_database_name("WSI01") == "wsi01"
    assert CountingRegistry.iterations == 0


@pytest.mark.parametrize("db_connection", [True, None])
def test_astrodb_raises_for_an_unknown_database_before_it_logs_in(mocker, db_connection):
    """A wrong name raises its own error, not a credentials error or a login."""
    login = mocker.patch.object(SciBase, "sci_login", side_effect=RuntimeError("login"))
    pool = mocker.patch("astropathdb.db_io.dbconnect.CasJobsUrllib3Client")
    with pytest.raises(DatabaseNotValidError):
        SciBase("wsi99", db_connection=db_connection)
    with pytest.raises(DatabaseNotValidError):
        AstroDB(database="wsi99", db_connection=db_connection)
    login.assert_not_called()
    pool.assert_not_called()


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


def test_astrodb_takes_the_database_positionally_and_logs_in_once(mocker):
    """Without ``db_connection``, the one login and its pool serve the ORM of the database."""
    login = mocker.patch.object(SciBase, "sci_login")
    pool = mocker.patch("astropathdb.db_io.dbconnect.CasJobsUrllib3Client").return_value
    session = mocker.patch(
        "astropathdb.db_io.build_astrodb.LoadDBSession",
        side_effect=lambda *_, db, **__: SimpleNamespace(db=db),
    )
    db = AstroDB("WSI01")
    assert db.database == "wsi01"
    login.assert_called_once_with(None, None, credential_filename=None)
    session.assert_called_once()
    assert session.call_args.args == ()
    assert session.call_args.kwargs == {"db": "wsi01", "db_connection": pool}
    assert db.wsi01.db == "wsi01"
    assert db._casjobs_urllib3_pool is pool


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


SYNONYM_COLUMNS = [
    ("zoomc", "sampleid", "int", None, 10),
    ("zoomc", "level", "tinyint", None, 3),
    ("zoomc", "x", "int", None, 10),
    ("zoomc", "ztype", "tinyint", None, 3),
    ("zoomc", "img", "varbinary", -1, None),
]


def synonym_connection(mocker, tables=(("samples", "sampleid", "int"),), synonyms=()):
    """A connection that answers the schema query and the query for the synonym columns."""

    def execute_query(sql, **_):
        if "sys.synonyms" in sql:
            return pd.DataFrame(
                list(synonyms),
                columns=["TABLE_NAME", "COLUMN_NAME", "DATA_TYPE", "MAX_LEN", "NUM_PREC"],
            )
        return schema_query_result(*tables)

    connection = mocker.Mock()
    connection.execute_query.side_effect = execute_query
    return connection


def synonym_queries(connection):
    """The queries for the synonym columns that the connection has been sent."""
    return [
        call
        for call in connection.execute_query.call_args_list
        if "sys.synonyms" in call.args[0]
    ]


def test_load_db_session_loads_the_synonym_tables_on_the_first_missing_attribute(mocker):
    """The query for the synonyms is sent on the first missing attribute, only once."""
    connection = synonym_connection(mocker, synonyms=SYNONYM_COLUMNS)
    session = LoadDBSession(db="apmifwsi001_DR2", db_connection=connection)
    assert connection.execute_query.call_count == 1
    assert "zoomc" not in session.table_names
    assert not synonym_queries(connection)
    #
    zoomc = session.zoomc
    assert len(synonym_queries(connection)) == 1
    assert synonym_queries(connection)[0].kwargs["context"] == "apmifwsi001_DR2"
    assert zoomc.__tablename__ == "zoomc"
    assert list(zoomc.__table__.columns.keys()) == ["sampleid", "level", "x", "ztype", "img"]
    assert isinstance(zoomc.ztype.type, mssql.TINYINT)
    assert [column.name for column in zoomc.__table__.primary_key] == ["sampleid"]
    #
    session.load_synonym_tables()
    assert session.zoomc is zoomc
    assert len(synonym_queries(connection)) == 1
    with pytest.raises(AttributeError, match="no attribute 'nothing'"):
        _ = session.nothing
    assert len(synonym_queries(connection)) == 1
    assert connection.execute_query.call_count == 2


def test_load_db_session_lists_the_synonym_tables_once_loaded(mocker):
    """The columns and table names of the session include the synonyms afterwards."""
    connection = synonym_connection(mocker, synonyms=SYNONYM_COLUMNS)
    session = LoadDBSession(db="apmifwsi001_DR2", db_connection=connection)
    schema_columns = len(session._dbcolumns.index)
    session.load_synonym_tables()
    assert list(session.table_names) == ["samples", "zoomc"]
    assert len(session._dbcolumns.index) == schema_columns + len(SYNONYM_COLUMNS)
    zoomc = session._dbcolumns[session._dbcolumns["TABLE_NAME"] == "zoomc"]
    assert zoomc["COLUMN_NAME"].tolist() == [column[1] for column in SYNONYM_COLUMNS]
    assert zoomc["MAX_LEN"].tolist()[-1] == -1
    assert session.samples.__tablename__ == "samples"
    #
    session.load_synonym_tables()
    assert len(synonym_queries(connection)) == 1


def test_load_synonym_tables_accepts_synonyms_without_lengths_or_precisions(mocker):
    """Columns that all have a null length, as for a synonym of integers, still combine."""
    connection = synonym_connection(
        mocker,
        tables=(("samples", "sampleid", "varchar"),),
        synonyms=[("counts", "sampleid", "int", None, 10), ("counts", "n", "int", None, 10)],
    )
    session = LoadDBSession(db="apmifwsi001_DR2", db_connection=connection)
    assert session.counts.__table__.columns.keys() == ["sampleid", "n"]
    assert session._dbcolumns["MAX_LEN"].isna().all()


def test_load_db_session_does_not_query_for_tables_it_has_or_private_names(mocker):
    """A table of the schema query, an underscore name or a copy never sends the query."""
    connection = synonym_connection(mocker, synonyms=SYNONYM_COLUMNS)
    session = LoadDBSession(db="apmifwsi001_DR2", db_connection=connection)
    assert session.samples.__tablename__ == "samples"
    assert session.table_names is not None
    assert session.database == "apmifwsi001_DR2"
    for name in ("_missing", "__deepcopy__", "_ipython_display_"):
        assert not hasattr(session, name)
    assert copy.copy(session).samples is session.samples
    with pytest.raises(AttributeError):
        _ = session.__missing_dunder__
    # before ``__init__`` has finished nothing is loaded, and nothing recurses
    unfinished = LoadDBSession.__new__(LoadDBSession)
    with pytest.raises(AttributeError):
        _ = unfinished.zoomc
    assert not synonym_queries(connection)
    assert connection.execute_query.call_count == 1


def test_load_db_session_without_synonyms_adds_no_table(mocker):
    """A database without synonyms sends the query for a missing table and stays as it was."""
    connection = synonym_connection(mocker)
    session = LoadDBSession(db="wsi01", db_connection=connection)
    columns = session._dbcolumns
    with pytest.raises(AttributeError, match="no attribute 'zoomc'"):
        _ = session.zoomc
    assert len(synonym_queries(connection)) == 1
    assert session._dbcolumns is columns
    assert list(session.table_names) == ["samples"]
    with pytest.raises(AttributeError):
        _ = session.zoomc
    assert len(synonym_queries(connection)) == 1


def test_load_synonym_tables_can_be_retried_after_a_failed_query(mocker):
    """A query that fails leaves the session as it was, and the next lookup asks again."""
    connection = synonym_connection(mocker, synonyms=SYNONYM_COLUMNS)
    session = LoadDBSession(db="apmifwsi001_DR2", db_connection=connection)
    answer = connection.execute_query.side_effect
    connection.execute_query.side_effect = CasJobsConnectionError(500, {})
    with pytest.raises(CasJobsConnectionError):
        session.load_synonym_tables()
    assert list(session.table_names) == ["samples"]
    #
    connection.execute_query.side_effect = answer
    assert session.zoomc.__tablename__ == "zoomc"
    assert list(session.table_names) == ["samples", "zoomc"]


def test_failing_synonym_query_is_an_attribute_error_that_hasattr_and_getattr_absorb(
    mocker, caplog
):
    """A failing query, as for a lookup of a typo, logs a warning and is no exception."""
    connection = synonym_connection(mocker, synonyms=SYNONYM_COLUMNS)
    session = LoadDBSession(db="apmifwsi001_DR2", db_connection=connection)
    answer = connection.execute_query.side_effect
    failure = CasJobsConnectionError(500, {})
    connection.execute_query.side_effect = failure
    caplog.set_level(logging.WARNING, logger=astropathdb_logger.name)
    #
    assert not hasattr(session, "zoomc")
    assert getattr(session, "zoomc", None) is None
    assert len(synonym_queries(connection)) == 2
    assert [record.levelname for record in caplog.records] == ["WARNING"] * 2
    assert "synonym tables could not be loaded" in caplog.text
    assert "CasJobsConnectionError" in caplog.text
    with pytest.raises(AttributeError, match="no attribute 'zoomc'") as error:
        _ = session.zoomc
    assert error.value.__cause__ is failure
    assert (error.value.name, error.value.obj) == ("zoomc", session)
    # a direct call raises what went wrong
    with pytest.raises(CasJobsConnectionError):
        session.load_synonym_tables()
    assert list(session.table_names) == ["samples"]
    #
    connection.execute_query.side_effect = answer
    assert hasattr(session, "zoomc")
    assert len(synonym_queries(connection)) == 5


def test_concurrent_lookups_of_a_synonym_table_all_get_it_from_one_query(mocker):
    """Threads that look up the table while the query runs wait for it."""
    connection = synonym_connection(mocker, synonyms=SYNONYM_COLUMNS)
    session = LoadDBSession(db="apmifwsi001_DR2", db_connection=connection)
    answer = connection.execute_query.side_effect
    query_started, release_query = threading.Event(), threading.Event()

    def slow_answer(sql, **kwargs):
        if "sys.synonyms" in sql:
            query_started.set()
            assert release_query.wait(timeout=10)
        return answer(sql, **kwargs)

    connection.execute_query.side_effect = slow_answer
    n_threads = 4
    at_lookup = threading.Barrier(n_threads)

    def lookup():
        at_lookup.wait(timeout=10)
        return session.zoomc

    with ThreadPoolExecutor(max_workers=n_threads) as pool:
        futures = [pool.submit(lookup) for _ in range(n_threads)]
        assert query_started.wait(timeout=10)
        time.sleep(0.2)  # the other threads reach their lookup while the query runs
        release_query.set()
        tables = [future.result(timeout=10) for future in futures]
    assert all(table is tables[0] for table in tables)
    assert tables[0].__tablename__ == "zoomc"
    assert len(synonym_queries(connection)) == 1


def test_load_synonym_tables_adds_nothing_when_one_synonym_fails(mocker, caplog):
    """The synonym defined before the failing one is not added to the session either."""
    synonyms = [*SYNONYM_COLUMNS, ("other", "created", "datetimeoffset", None, None)]
    connection = synonym_connection(mocker, synonyms=synonyms)
    session = LoadDBSession(db="apmifwsi001_DR2", db_connection=connection)
    schema_columns = session._dbcolumns
    #
    with pytest.raises(ValueError, match="column: created in table: other"):
        session.load_synonym_tables()
    assert "zoomc" not in vars(session)
    assert "other" not in vars(session)
    assert session._dbcolumns is schema_columns
    assert list(session.table_names) == ["samples"]
    assert not session._synonyms_loaded
    assert (session._table_name, session._table_columns, session._primary_key) == (None,) * 3
    #
    caplog.set_level(logging.WARNING, logger=astropathdb_logger.name)
    assert not hasattr(session, "zoomc")
    assert "datetimeoffset" in caplog.text
    assert len(synonym_queries(connection)) == 2


def test_missing_table_error_says_a_synonym_with_an_unreadable_target_is_missing(mocker):
    """After a successful load, the error for a missing table points at the synonyms."""
    connection = synonym_connection(mocker, synonyms=SYNONYM_COLUMNS)
    session = LoadDBSession(db="apmifwsi001_DR2", db_connection=connection)
    session.load_synonym_tables()
    message = (
        "'LoadDBSession' object has no attribute 'zoomd'. A table that is a synonym in the "
        "database (such as 'zoomc' in the public databases) is missing when the target of "
        "the synonym cannot be read."
    )
    with pytest.raises(AttributeError) as error:
        _ = session.zoomd
    assert str(error.value) == message
    assert len(synonym_queries(connection)) == 1


def mixing_matrix_cellmeta(offline_astrodb, n_layers):
    """Get the cellmeta of an offline database whose merge config has ``n_layers`` layers."""
    targets = ["DNA", "PDL1", "CD8", "FoxP3", "Sox10/S100", "PD1", "CD163", "NA"]
    mergeconfig = pd.DataFrame(
        {
            "batchid": [batchid for batchid in (3, 5) for _ in range(n_layers)],
            "layer": list(range(1, n_layers + 1)) * 2,
            "target": (targets * 2)[:n_layers] + (targets * 2)[:n_layers],
            "imageqa": ["Tumor" if layer == 5 else "NA" for layer in range(1, n_layers + 1)]
            * 2,
            "opal": ["AF" if layer == 8 else str(layer) for layer in range(1, n_layers + 1)]
            * 2,
            "color": "#000000",
        }
    )
    phenotype = pd.DataFrame(
        {
            "phenotype": ["Other", "CD8", "FoxP3", "Tumor", "CD163", "FoxP3CD8"],
            "color": [
                "#888888FF",
                "#EE4035FF",
                "#F4E76FFF",
                "#F37736FF",
                "#B361B4FF",
                "#F193D2FF",
            ],
        }
    )
    db, _ = offline_astrodb()
    db.cellmeta.mergeconfig = mergeconfig
    db.cellmeta.phenotype = phenotype
    return db.cellmeta


def test_mixing_matrix_default_uses_the_matrix_of_the_number_of_layers(offline_astrodb):
    """The default mixing matrix is the one sidus has for the layers of the merge config."""
    cellmeta = mixing_matrix_cellmeta(offline_astrodb, 8)
    cellmeta.mixing_matrix = "default"
    expected = MIFDEFCONST.MIXING_MATRIX[8]
    assert (
        cellmeta.mergeconfig["color"].tolist()
        == [expected[layer] for layer in range(1, 9)] * 2
    )
    #
    # DNA is layer 1, CD8 layer 3, FoxP3 layer 4, the tumor target layer 5 and CD163 layer 7;
    # the FoxP3CD8 phenotype has no layer and keeps its color.
    phenotype_colors = cellmeta.phenotype.set_index("phenotype")["color"].to_dict()
    assert phenotype_colors == {
        "Other": expected[1] + "FF",
        "CD8": expected[3] + "FF",
        "FoxP3": expected[4] + "FF",
        "Tumor": expected[5] + "FF",
        "CD163": expected[7] + "FF",
        "FoxP3CD8": "#F193D2FF",
    }


def test_mixing_matrix_default_raises_without_a_matrix_for_the_layers(offline_astrodb):
    """A merge config with a number of layers that sidus has no matrix for raises."""
    cellmeta = mixing_matrix_cellmeta(offline_astrodb, 6)
    with pytest.raises(ValueError, match="No default mixing matrix for 6 image layers"):
        cellmeta.mixing_matrix = "default"
    assert (cellmeta.mergeconfig["color"] == "#000000").all()
