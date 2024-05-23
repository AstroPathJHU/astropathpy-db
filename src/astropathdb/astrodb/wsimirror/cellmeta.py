"""
Mirrors the wsi database tables for cell type metadata information.
"""

from .common import WsiMirrorBase
from .common import _sql_tbl_property


class CellMeta(WsiMirrorBase):  # pylint: disable=too-few-public-methods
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
    batch = _sql_tbl_property(mirrored_tables[0])
    """
    batch table, see :ref:`batch_schema` for more details
    """
    boundarytype = _sql_tbl_property(mirrored_tables[1])
    exprmarkers = _sql_tbl_property(mirrored_tables[2])
    exprphenotype = _sql_tbl_property(mirrored_tables[3])
    mergeconfig = _sql_tbl_property(mirrored_tables[4])
    phenotype = _sql_tbl_property(mirrored_tables[5])
