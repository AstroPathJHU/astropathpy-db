"""
Mirrors the wsi database tables for the overlapping regions between HPFs.
"""

from .common import WsiMirrorBase
from .common import sql_tbl_property


class Overlaps(WsiMirrorBase):
    """
    Mirrors the database tables with information about the overlaping
    regions between high powered fields, allowing reference to them
    as class properties.
    """

    mirror_name = "Overlaps"
    mirrored_tables = (
        "duplicates",
        "overlapgeometry",
        "overlaplayers",
        "overlaps",
        "fieldoverlaps",
    )
    duplicates = sql_tbl_property(mirrored_tables[0])
    overlapgeometry = sql_tbl_property(mirrored_tables[1])
    overlaplayers = sql_tbl_property(mirrored_tables[2])
    overlaps = sql_tbl_property(mirrored_tables[3])
    fieldoverlaps = sql_tbl_property(mirrored_tables[4])
