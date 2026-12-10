"""tests for sql."""

import pytest

from astropathdb.logging.exceptions import DatabaseNotValidError


class TestDynamicFilters:
    """A dynamic filter appends the WHERE clause on its column to a select."""

    def test_sampleid_clause_when_given_one_or_many_ids(self, astrodb_wsi02):
        """One sampleid filters by equality, several by membership."""
        test_stmt = astrodb_wsi02.print_sql(
            astrodb_wsi02.select("cellid", table_name="celltag").sampleid_filter(1),
            as_string=True,
        )
        assert test_stmt == "SELECT celltag.cellid \nFROM celltag \nWHERE sampleid = 1"
        #
        test_stmt = astrodb_wsi02.print_sql(
            astrodb_wsi02.select("cellid", table_name="celltag").sampleid_filter((1, 2)),
            as_string=True,
        )
        assert test_stmt == "SELECT celltag.cellid \nFROM celltag \nWHERE sampleid IN (1, 2)"

    def test_ptype_clause_when_given_one_ptype(self, astrodb_wsi02):
        """One ptype filters by equality."""
        test_stmt = astrodb_wsi02.print_sql(
            astrodb_wsi02.select("cellid", table_name="celltag").ptype_filter(1),
            as_string=True,
        )
        assert test_stmt == "SELECT celltag.cellid \nFROM celltag \nWHERE ptype = 1"


class TestSQL:
    """Text names of a context and a table resolve to the loaded ORM."""

    def test_orm_found_when_context_not_canonically_spelled(self, offline_astrodb):
        """A context named as text finds its ORM in any letter case; an unknown name raises."""
        astrodb, _ = offline_astrodb(database="apmifwsi001_DR2")
        astrodb.load_db_session("wsi02")
        assert astrodb.get_table(table_name="db") == "apmifwsi001_DR2"
        assert astrodb.get_table("WSI02", "db") == "wsi02"
        with pytest.raises(DatabaseNotValidError, match="is not defined"):
            astrodb.get_table("wsi99", "db")
