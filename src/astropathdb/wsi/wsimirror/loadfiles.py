"""
Mirrors the wsi database tables for the database loading file information.
"""

from .common import WsiMirrorBase
from .common import _sql_tbl_property


class LoadFiles(WsiMirrorBase):  # pylint: disable=too-few-public-methods
    """
    Mirrors the database tables with information about the file loading
    on database creation, allowing reference to them as class properties.
    """

    mirror_name = "LoadFiles"
    mirrored_tables = (
        "imstat",
        "loadfiles",
        "loadfilesp",
    )
    imstat = _sql_tbl_property(mirrored_tables[0])
    loadfiles = _sql_tbl_property(mirrored_tables[1])
    loadfilesp = _sql_tbl_property(mirrored_tables[2])
