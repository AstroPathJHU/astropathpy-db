"""
Mirrors the wsi database tables for hpf information.
"""

from .common import WsiMirrorBase
from .common import sql_tbl_property


class HPFs(WsiMirrorBase):
    """
    Mirrors the database tables with information related to
    the high powered fields imaged for the whole slide images,
    allowing reference to them as class properties.
    """

    mirror_name = "HPFs"
    mirrored_tables = (
        "exposures",
        "hpf",
        "hpfall",
    )
    exposures = sql_tbl_property(mirrored_tables[0])
    hpf = sql_tbl_property(mirrored_tables[1])
    hpfall = sql_tbl_property(mirrored_tables[2])
