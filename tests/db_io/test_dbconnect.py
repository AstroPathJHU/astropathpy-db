# ruff: noqa: S106
# Authentication integration uses inert placeholder credentials.
"""AstroDB connections, authentication, and database names."""

import re

import pytest
import sqlalchemy
import urllib3
from sqlalchemy.dialects import mssql

from astropathdb import AstroDB
from astropathdb.db_io._sciserver.casjobs import CasJobsUrllib3Client
from astropathdb.db_io.dbconnect import canonical_database_name
from astropathdb.logging.exceptions import (
    CasJobsConnectionError,
    CasJobsFuturesConnectionError,
    CasJobsRequestError,
    DatabaseNotValidError,
)
from astropathdb.shared._constants import APDBREF


class TestCanonicalDatabaseName:
    """A database name resolves to its registered spelling, in any letter case."""

    @pytest.mark.parametrize(
        ("given", "registered"),
        [
            ("apmifwsi001_DR2", "apmifwsi001_DR2"),
            ("apmifwsi001_dr2", "apmifwsi001_DR2"),
            ("APMIFWSI001_DR2", "apmifwsi001_DR2"),
            ("APMIFWSI001_dr2", "apmifwsi001_DR2"),
            ("wsi01", "wsi01"),
            ("WSI01", "wsi01"),
        ],
        ids=["registered", "lower", "upper", "swapped", "private", "private-upper"],
    )
    def test_returns_registered_spelling_when_given_any_case(self, given, registered):
        """A registered name, in any letter case, resolves to its registered spelling."""
        assert canonical_database_name(given) == registered

    @pytest.mark.parametrize(
        "database",
        ["wsi99", "apmifwsi001_DR3", "apmifwsi001", "", None, 1],
        ids=["unknown", "other-release", "no-release", "empty", "none", "not-text"],
    )
    def test_raises_when_the_name_is_not_registered(self, database):
        """An unregistered name, or a value that is not text, raises."""
        with pytest.raises(DatabaseNotValidError, match="is not defined"):
            canonical_database_name(database)


class TestAstroDBConnection:
    """AstroDB loads the ORM and mirrored tables of a database through a shared client."""

    def test_database_is_the_name_when_connected(self, astrodb_wsi02):
        """A connection queries the database it was opened for."""
        assert astrodb_wsi02.database == "wsi02"

    @pytest.mark.parametrize(
        "database",
        [
            pytest.param("apmifwsi001_DR2", id="public-001"),
            pytest.param("apmifwsi002_DR3", id="public-002"),
            pytest.param("apmifwsi011_DR3", id="public-011"),
            pytest.param("apmifwsi013_DR2", id="public-013"),
            pytest.param("apmifwsi034_DR3", id="public-034"),
            pytest.param("wsi01", id="private-01"),
            pytest.param("wsi02", id="private-02"),
            pytest.param("wsi03", id="private-03"),
            pytest.param("wsi04", id="private-04"),
            pytest.param("wsi05", id="private-05"),
            pytest.param("wsi06", id="private-06"),
            pytest.param("wsi07", id="private-07"),
            pytest.param("wsi08", id="private-08"),
            pytest.param("wsi09", id="private-09"),
            pytest.param("wsi11", id="private-11"),
            pytest.param("wsi13", id="private-13"),
            pytest.param("wsi14", id="private-14"),
            pytest.param("wsi16", id="private-16"),
            pytest.param("wsi23", id="private-23"),
            pytest.param("wsi34", id="private-34"),
            pytest.param("wsi36", id="private-36"),
            pytest.param("wsi44", id="private-44"),
            pytest.param("wsi51", id="private-51"),
        ],
    )
    def test_lists_tables_when_connected_to_any_database(self, casjobs_client, database):
        """A registered database connects under its registered name and lists its tables."""
        db = AstroDB(database=database, db_connection=casjobs_client)
        assert db.database == database
        assert not db.schema.wsi_tables.empty

    @pytest.mark.parametrize(
        "database", ["wsi21", "ap10xtest"], ids=["private-21", "10x-test"]
    )
    def test_loads_orm_when_the_database_is_special(self, casjobs_client, database):
        """The special databases, whose tables are not listed, connect and load their ORM."""
        db = AstroDB(database=database, db_connection=casjobs_client)
        assert db.database == database
        assert getattr(db, database).table_names.size

    @pytest.mark.parametrize(
        "database",
        [
            pytest.param("apmifwsi001_DR2", id="public-001"),
            pytest.param("apmifwsi002_DR3", id="public-002"),
            pytest.param("apmifwsi011_DR3", id="public-011"),
            pytest.param("apmifwsi013_DR2", id="public-013"),
            pytest.param("apmifwsi034_DR3", id="public-034"),
        ],
    )
    def test_dates_release_with_datetime2_when_public(self, casjobs_client, database):
        """Each public database dates its release with a DATETIME2 column."""
        db = AstroDB(database=database, db_connection=casjobs_client)
        creationdate = getattr(db, database).releaseinfo.creationdate
        assert isinstance(creationdate.type, mssql.DATETIME2)

    def test_queries_default_database_when_none_is_given(self, casjobs_client):
        """Without a database the default public database is connected and queried."""
        db = AstroDB(db_connection=casjobs_client)
        assert db.database == APDBREF.DEFAULT_DATABASE
        samples = db.query(db.select("sampleid", table_name="samples").limit(3))
        assert samples.shape == (3, 1)
        assert db._casjobs_urllib3_pool is casjobs_client  # pylint: disable=protected-access

    def test_maps_zoomc_when_connected_to_a_public_database(self, casjobs_client):
        """The public databases have the ORM table of zoomc."""
        db = AstroDB(database="apmifwsi001_DR2", db_connection=casjobs_client)
        session = db.apmifwsi001_DR2  # pylint: disable=no-member
        assert "zoomc" in session.table_names
        zoomc = session.zoomc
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

    def test_lists_samples_when_connected_to_a_public_database(self, astrodb_apmifwsi001_dr2):
        """Public databases have the astroid of a sample and no extended clinical table."""
        samples = astrodb_apmifwsi001_dr2.metadata.samples
        assert "astroid" in samples.columns
        assert samples["sampleid"].is_unique
        #
        message = "Invalid object name 'extendedclinical'"
        with pytest.raises(CasJobsConnectionError, match=re.escape(message)):
            _ = astrodb_apmifwsi001_dr2.metadata.extendedclinical

    def test_queries_other_database_when_its_session_is_loaded(self, astrodb_wsi02):
        """A loaded session of another database is queried by naming that database."""
        astrodb_wsi02.load_db_session("wsi01")
        ptypes = astrodb_wsi02.query(
            astrodb_wsi02.select(astrodb_wsi02.wsi01.phenotype), db="wsi01"
        )
        assert ptypes.shape == (6, 3)

    def test_raises_casjobs_errors_when_a_query_fails(self, astrodb_wsi02, mocker):
        """A failed query, a failed parallel query, and a dropped request each raise."""
        with pytest.raises(CasJobsConnectionError, match=r"status code: \[500\]"):
            astrodb_wsi02.query("select * from nothing")
        with pytest.raises(CasJobsFuturesConnectionError, match=r"1 error\(s\) occurred"):
            astrodb_wsi02.query(["select * from nothing", "select top 2 * from dbo.celltag"])
        mocker.patch.object(
            CasJobsUrllib3Client.http,
            "urlopen",
            side_effect=urllib3.exceptions.ProtocolError("dropped"),
        )
        with pytest.raises(CasJobsRequestError, match="API failed: dropped"):
            astrodb_wsi02.query("select top 2 * from dbo.celltag")

    def test_wsi_dbs_metadata_lists_projects_when_read_from_the_class(self):
        """AstroDB lists each registered database with the tissue and cohort of its project."""
        metadata = AstroDB.wsi_dbs_metadata
        assert {name: (db["Tissue"], db["cohort"]) for name, db in metadata.items()} == {
            "apmifwsi001_DR2": ("melanoma", 1),
            "apmifwsi002_DR3": ("lung", 2),
            "apmifwsi011_DR3": ("lung", 5),
            "apmifwsi013_DR2": ("melanoma", 1),
            "apmifwsi034_DR3": ("lung", 7),
        }


class TestAstroDBAuthentication:
    """AstroDB checks the database name before it logs in, then logs in once."""

    @pytest.mark.parametrize("db_connection", [True, None], ids=["true", "none"])
    def test_raises_before_login_when_database_is_unknown(self, auth_session, db_connection):
        """An unknown name raises its own error before any login is attempted."""
        with pytest.raises(DatabaseNotValidError, match="is not defined"):
            AstroDB("wsi99", db_connection=db_connection)
        auth_session.login.assert_not_called()

    @pytest.mark.usefixtures("casjobs_session")
    def test_logs_in_once_when_sessions_load_without_a_connection(self, auth_session):
        """Without a connection, one login opens the client every ORM session uses."""
        db = AstroDB(username="account", password="placeholder")
        db.load_db_session("wsi02")
        sessions = [db.apmifwsi001_DR2, db.wsi02]  # pylint: disable=no-member
        client = db._casjobs_urllib3_pool  # pylint: disable=protected-access
        # pylint: disable-next=protected-access
        assert all(session._casjobs_urllib3_pool is client for session in sessions)
        auth_session.login.assert_called_once()


class TestAstroDBDatabaseName:
    """AstroDB resolves a database name on construction, on assignment, and on a load."""

    @pytest.mark.parametrize(
        ("args", "kwargs", "name"),
        [
            (("APMIFWSI002_dr3",), {}, "apmifwsi002_DR3"),
            ((), {"database": "APMIFWSI002_dr3"}, "apmifwsi002_DR3"),
            ((), {}, "apmifwsi001_DR2"),
        ],
        ids=["positional", "keyword", "default"],
    )
    def test_uses_registered_name_when_constructed(self, offline_astrodb, args, kwargs, name):
        """The context, mirrored tables and ORM take the registered name, or the default."""
        db, session = offline_astrodb(*args, **kwargs)
        assert db.database == name
        assert db.cellmeta.database == db.metadata.database == db.schema.database == name
        session.assert_called_once()
        assert getattr(db, name).db == name
        db.query("SELECT 1")
        client = db._casjobs_urllib3_pool  # pylint: disable=protected-access
        assert client.execute_query.call_args.kwargs["context"] == name

    def test_switches_database_when_assigned_any_spelling(self, offline_astrodb):
        """An assigned name switches to its registered spelling; an unknown one does not."""
        db, _ = offline_astrodb()
        db.database = "apmifwsi011_dr3"
        assert db.database == "apmifwsi011_DR3"
        assert db.apmifwsi011_DR3.db == "apmifwsi011_DR3"
        mirrors = {db.cellmeta.database, db.metadata.database, db.schema.database}
        assert mirrors == {"apmifwsi011_DR3"}
        with pytest.raises(DatabaseNotValidError, match="is not defined"):
            db.database = "wsi99"
        assert db.database == "apmifwsi011_DR3"

    def test_loads_session_once_when_given_any_spelling(self, offline_astrodb):
        """A session loads once under its registered name, by any spelling, until reloaded."""
        db, session = offline_astrodb(database="wsi01")
        session.reset_mock()
        db.load_db_session("APMIFWSI034_dr3")
        assert db.database == "wsi01"
        assert db.apmifwsi034_DR3.db == "apmifwsi034_DR3"
        db.load_db_session("apmifwsi034_DR3")
        db.load_db_session()
        session.assert_called_once()
        db.load_db_session("APMIFWSI034_dr3", reload=True)
        assert session.call_count == 2
        assert not hasattr(db, "APMIFWSI034_dr3")
        with pytest.raises(DatabaseNotValidError, match="is not defined"):
            db.load_db_session("wsi99")
