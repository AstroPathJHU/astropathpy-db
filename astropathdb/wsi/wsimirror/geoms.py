"""
Mirrors the wsi database tables for the cell and annotation geometries.
"""

from .common import WsiMirrorBase
from .common import sql_tbl_property


class Geoms(WsiMirrorBase):
    """
    Mirrors the database tables with cell and annotation geometries,
    allowing reference to them as class properties.
    """

    mirror_name = "Geoms"
    mirrored_tables = (
        "annotations",
        "cellgeom",
        "cellpos",
        "cellposwithgtdist",
        "fieldgeometry",
        "rtanno_b",
    )
    annotations = sql_tbl_property(mirrored_tables[0])
    cellgeom = sql_tbl_property(mirrored_tables[1])
    cellpos = sql_tbl_property(mirrored_tables[2])
    cellposwithgtdist = sql_tbl_property(mirrored_tables[3])
    fieldgeometry = sql_tbl_property(mirrored_tables[4])
    rtanno_b = sql_tbl_property(mirrored_tables[5])
