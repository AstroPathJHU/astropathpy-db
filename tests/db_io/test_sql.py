"""tests for sql."""

import pytest

from astropathdb.logging.exceptions import DatabaseNotValidError


def test_sql_dynamic_sampleid_filter(astrodb_wsi02):
    """Test each of the sql filters."""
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


def test_sql_dynamic_ptype_filter(astrodb_wsi02):
    """Test each of the sql filters."""
    test_stmt = astrodb_wsi02.print_sql(
        astrodb_wsi02.select("cellid", table_name="celltag").ptype_filter(1),
        as_string=True,
    )
    assert test_stmt == "SELECT celltag.cellid \nFROM celltag \nWHERE ptype = 1"


def test_sql_context_is_looked_up_by_the_canonical_name(offline_astrodb):
    """A context given as text finds the ORM attribute in any letter case."""
    astrodb, _ = offline_astrodb(database="apmifwsi001_DR2")
    astrodb.load_db_session("wsi02")
    assert astrodb.get_table(table_name="db") == "apmifwsi001_DR2"
    assert astrodb.get_table("apmifwsi001_dr2", "db") == "apmifwsi001_DR2"
    assert astrodb.get_table("APMIFWSI001_DR2", "db") == "apmifwsi001_DR2"
    assert astrodb.get_table("WSI02", "db") == "wsi02"
    with pytest.raises(DatabaseNotValidError):
        astrodb.get_table("wsi99", "db")
