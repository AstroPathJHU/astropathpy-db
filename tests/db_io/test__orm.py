"""ORM sessions and the ORM types of schema columns."""

import pytest
import sqlalchemy
from sqlalchemy.dialects import mssql

from astropathdb.db_io._orm import LoadDBSession
from astropathdb.logging.exceptions import AstroPathValueError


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
