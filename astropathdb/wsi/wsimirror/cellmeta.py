"""
Mirrors the wsi database tables for cell type metadata information.
"""

from .common import WsiMirrorBase
from .common import sql_tbl_property


class CellMeta(WsiMirrorBase):
    """
    Mirrors the database tables with cell type metadata information,
    allowing reference to them as class properties.
    """

    mirror_name = "CellMeta"
    mirrored_tables = (
        "batch",
        "boundarytype",
        "exprmarkers",
        "exprphenotype",
        "mergeconfig",
        "phenotype",
    )
    batch = sql_tbl_property(mirrored_tables[0])
    boundarytype = sql_tbl_property(mirrored_tables[1])
    exprmarkers = sql_tbl_property(mirrored_tables[2])
    exprphenotype = sql_tbl_property(mirrored_tables[3])
    mergeconfig = sql_tbl_property(mirrored_tables[4])
    phenotype = sql_tbl_property(mirrored_tables[5])
