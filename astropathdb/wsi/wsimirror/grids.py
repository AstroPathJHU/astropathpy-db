"""
Mirrors the wsi database tables for the image grids and the zindex lookups
used for display functions.
"""

from .common import WsiMirrorBase
from .common import sql_tbl_property


class Grids(WsiMirrorBase):
    """
    Mirrors the database tables with information about the image grids
    and the zindex lookups, allowing reference to them as class properties.
    """

    mirror_name = "Grids"
    mirrored_tables = (
        "cellposzindex",
        "cellzindex",
        "gridarea",
        "griddefinition",
        "gridgeometry",
        "zindexlookup",
    )
    cellposzindex = sql_tbl_property(mirrored_tables[0])
    cellzindex = sql_tbl_property(mirrored_tables[1])
    gridarea = sql_tbl_property(mirrored_tables[2])
    griddefinition = sql_tbl_property(mirrored_tables[3])
    gridgeometry = sql_tbl_property(mirrored_tables[4])
    zindexlookup = sql_tbl_property(mirrored_tables[5])
