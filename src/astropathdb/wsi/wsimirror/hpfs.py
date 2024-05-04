"""
Mirrors the wsi database tables for hpf information.
"""

from .common import WsiMirrorBase
from .common import _sql_tbl_property


class HPFs(WsiMirrorBase):  # pylint: disable=too-few-public-methods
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
    exposures = _sql_tbl_property(mirrored_tables[0])
    hpf = _sql_tbl_property(mirrored_tables[1])
    hpfall = _sql_tbl_property(mirrored_tables[2])
