"""
Mirrors the wsi database tables for cell level information.
"""

from .common import WsiMirrorBase
from .common import sql_tbl_property


class Cells(WsiMirrorBase):
    """
    Mirrors the database tables with cell level information,
    allowing reference to them as class properties.
    """

    mirror_name = "Cells"
    mirrored_tables = (
        "cellall",
        "celltag",
        "randomcell",
        "neighbors",
        "neighborsdr",
        "neighborsrr",
    )
    cellall = sql_tbl_property(mirrored_tables[0])
    celltag = sql_tbl_property(mirrored_tables[1])
    randomcell = sql_tbl_property(mirrored_tables[2])
    neighbors = sql_tbl_property(mirrored_tables[3])
    neighborsdr = sql_tbl_property(mirrored_tables[4])
    neighborsrr = sql_tbl_property(mirrored_tables[5])
