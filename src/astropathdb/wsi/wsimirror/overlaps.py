"""
Mirrors the wsi database tables for the overlapping regions between HPFs.
"""

from .common import WsiMirrorBase
from .common import _sql_tbl_property


class Overlaps(WsiMirrorBase):  # pylint: disable=too-few-public-methods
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
    duplicates = _sql_tbl_property(mirrored_tables[0])
    overlapgeometry = _sql_tbl_property(mirrored_tables[1])
    overlaplayers = _sql_tbl_property(mirrored_tables[2])
    overlaps = _sql_tbl_property(mirrored_tables[3])
    fieldoverlaps = _sql_tbl_property(mirrored_tables[4])
