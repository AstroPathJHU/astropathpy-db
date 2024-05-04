"""
Mirrors the wsi database tables for the cell and annotation geometries.
"""

from .common import WsiMirrorBase
from .common import _sql_tbl_property


class Geom(WsiMirrorBase):  # pylint: disable=too-few-public-methods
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
    annotations = _sql_tbl_property(mirrored_tables[0])
    cellgeom = _sql_tbl_property(mirrored_tables[1])
    cellpos = _sql_tbl_property(mirrored_tables[2])
    cellposwithgtdist = _sql_tbl_property(mirrored_tables[3])
    fieldgeometry = _sql_tbl_property(mirrored_tables[4])
    rtanno_b = _sql_tbl_property(mirrored_tables[5])
