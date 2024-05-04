"""
Mirrors the wsi database tables for cell level information.
"""

from .common import WsiMirrorBase
from .common import _sql_tbl_property


class Cells(WsiMirrorBase):  # pylint: disable=too-few-public-methods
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
    cellall = _sql_tbl_property(mirrored_tables[0])
    celltag = _sql_tbl_property(mirrored_tables[1])
    randomcell = _sql_tbl_property(mirrored_tables[2])
    neighbors = _sql_tbl_property(mirrored_tables[3])
    neighborsdr = _sql_tbl_property(mirrored_tables[4])
    neighborsrr = _sql_tbl_property(mirrored_tables[5])
