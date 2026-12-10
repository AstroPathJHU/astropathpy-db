# ruff: noqa: S106
# Authentication integration uses inert placeholder credentials.
"""AstroDB connections, ORM sessions, database names, and cell metadata lookups."""

import re

import pandas as pd
import pytest
import sqlalchemy
import urllib3
from sidus.shared._constants import MIFDEFCONST
from sqlalchemy.dialects import mssql

from astropathdb import AstroDB
from astropathdb.db_io.build_astrodb import LoadDBSession, canonical_database_name
from astropathdb.db_io.dbconnect import CasJobsUrllib3Client
from astropathdb.logging.exceptions import (
    AstroPathTypeError,
    AstroPathValueError,
    CasJobsConnectionError,
    CasJobsFuturesConnectionError,
    CasJobsRequestError,
    DatabaseNotValidError,
)
from astropathdb.shared._constants import APDBREF


@pytest.fixture
def schema_client(mocker):
    """Build a CasJobs client whose schema query returns (table, column, data type) rows."""

    def build(*columns):
        client = mocker.Mock()
        client.execute_query.return_value = [
            pd.DataFrame(
                [(*column, None, None) for column in columns],
                columns=["TABLE_NAME", "COLUMN_NAME", "DATA_TYPE", "MAX_LEN", "NUM_PREC"],
            ),
            pd.DataFrame(columns=["TABLE_NAME", "PRIMARYKEYCOLUMN"]),
        ]
        return client

    return build


@pytest.fixture
def layered_cellmeta(offline_astrodb):
    """Build the cellmeta of an offline database whose merge config has ``n_layers`` layers."""

    def build(n_layers):
        targets = ["DNA", "PDL1", "CD8", "FoxP3", "Sox10/S100", "PD1", "CD163", "NA"]
        opals = ["DAPI", "520", "540", "570", "620", "650", "690", "AF"]
        layers = range(1, n_layers + 1)
        mergeconfig = pd.DataFrame(
            {
                "batchid": [batchid for batchid in (3, 5) for _ in layers],
                "layer": list(layers) * 2,
                "target": targets[:n_layers] * 2,
                "imageqa": ["Tumor" if layer == 5 else "NA" for layer in layers] * 2,
                "opal": opals[:n_layers] * 2,
                "color": "#000000",
            }
        )
        phenotypes = ["Other", "CD8", "FoxP3", "Tumor", "CD163", "FoxP3CD8"]
        colors = ["#888888FF", "#EE4035FF", "#F4E76FFF", "#F37736FF", "#B361B4FF", "#F193D2FF"]
        db, _ = offline_astrodb()
        db.cellmeta.mergeconfig = mergeconfig
        db.cellmeta.phenotype = pd.DataFrame({"phenotype": phenotypes, "color": colors})
        return db.cellmeta

    return build


class TestLoadDBSession:
    """An ORM session maps each column the schema query returns to an ORM type."""

    def test_maps_datetime2_when_a_column_has_that_type(self, schema_client):
        """A ``datetime2`` column, as in the release information table, maps to DATETIME2."""
        client = schema_client(
            ("releaseinfo", "release", "varchar"), ("releaseinfo", "creationdate", "datetime2")
        )
        session = LoadDBSession(db="apmifwsi001_DR2", db_connection=client)
        releaseinfo = session.releaseinfo  # pylint: disable=no-member
        assert isinstance(releaseinfo.creationdate.type, mssql.DATETIME2)
        assert isinstance(releaseinfo.release.type, sqlalchemy.VARCHAR)

    def test_raises_when_a_data_type_is_unknown(self, schema_client):
        """A column type without an ORM type raises the package value error."""
        client = schema_client(("releaseinfo", "creationdate", "datetimeoffset"))
        with pytest.raises(AstroPathValueError, match="Unknown data type"):
            LoadDBSession(db="apmifwsi001_DR2", db_connection=client)


class TestCellMeta:
    """Cell metadata colors the merge config and maps phenotypes to ptypes."""

    def test_default_mixing_matrix_colors_layers_when_sidus_has_one(self, layered_cellmeta):
        """The default matrix is the one sidus has for the layers in the merge config."""
        cellmeta = layered_cellmeta(8)
        cellmeta.mixing_matrix = "default"
        expected = MIFDEFCONST.MIXING_MATRIX[8]
        assert (
            cellmeta.mergeconfig["color"].tolist()
            == [expected[layer] for layer in range(1, 9)] * 2
        )
        #
        # DNA is layer 1, CD8 layer 3, FoxP3 layer 4, the tumor target layer 5 and CD163
        # layer 7; the FoxP3CD8 phenotype has no layer and keeps its color.
        phenotype_colors = cellmeta.phenotype.set_index("phenotype")["color"].to_dict()
        assert phenotype_colors == {
            "Other": expected[1] + "FF",
            "CD8": expected[3] + "FF",
            "FoxP3": expected[4] + "FF",
            "Tumor": expected[5] + "FF",
            "CD163": expected[7] + "FF",
            "FoxP3CD8": "#F193D2FF",
        }

    def test_default_mixing_matrix_raises_when_sidus_has_none(self, layered_cellmeta):
        """A merge config with a number of layers that sidus has no matrix for raises."""
        cellmeta = layered_cellmeta(6)
        with pytest.raises(ValueError, match="No default mixing matrix for 6 image layers"):
            cellmeta.mixing_matrix = "default"
        assert (cellmeta.mergeconfig["color"] == "#000000").all()

    def test_ptype_and_phenotype_round_trip_when_looked_up(self, astrodb_wsi02):
        """``get_phenotype`` and ``get_ptype`` map a ptype and its phenotype to each other."""
        assert astrodb_wsi02.cellmeta.get_phenotype(1) == "CD8"
        assert astrodb_wsi02.cellmeta.get_ptype("CD8") == 1

    @pytest.mark.parametrize(
        ("lookup", "value", "fragment"),
        [
            ("get_phenotype", "CD8", "for 'ptype'"),
            ("get_ptype", 1, "for 'phenotype'"),
            ("get_exprphenotype", 1, "for 'phenotype'"),
        ],
        ids=["get_phenotype_str", "get_ptype_int", "get_exprphenotype_int"],
    )
    def test_lookup_raises_when_given_other_id(self, offline_astrodb, lookup, value, fragment):
        """A phenotype lookup given a ptype, or a ptype lookup given a phenotype, raises."""
        db, _ = offline_astrodb()
        with pytest.raises(AstroPathTypeError, match=fragment):
            getattr(db.cellmeta, lookup)(value)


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
