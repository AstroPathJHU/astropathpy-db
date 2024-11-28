"""tests for sql"""


def test_sql_dynamic_sampleid_filter(astrodb_wsi02):
    """test each of the sql filters"""
    test_stmt = astrodb_wsi02.print_sql(
        astrodb_wsi02.select("cellid", table_name="celltag").sampleid_filter(1),
        as_string=True,
    )
    assert (
        "SELECT celltag.cellid \nFROM celltag \nWHERE sampleid = 1" == test_stmt
    )
    #
    test_stmt = astrodb_wsi02.print_sql(
        astrodb_wsi02.select("cellid", table_name="celltag").sampleid_filter(
            (1, 2)
        ),
        as_string=True,
    )
    assert (
        "SELECT celltag.cellid \nFROM celltag \nWHERE sampleid IN (1, 2)"
        == test_stmt
    )


def test_sql_dynamic_ptype_filter(astrodb_wsi02):
    """test each of the sql filters"""
    test_stmt = astrodb_wsi02.print_sql(
        astrodb_wsi02.select("cellid", table_name="celltag").ptype_filter(1),
        as_string=True,
    )
    assert "SELECT celltag.cellid \nFROM celltag \nWHERE ptype = 1" == test_stmt
