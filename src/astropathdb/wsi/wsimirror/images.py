"""
Mirrors the wsi database tables for images.
"""

from .common import WsiMirrorBase
from .common import _sql_tbl_property


class Images(WsiMirrorBase):  # pylint: disable=too-few-public-methods
    """
    Mirrors the database tables with image information, allowing reference
    to them as class properties.
    """

    mirror_name = "Images"
    mirrored_tables = (
        "qptiff",
        "zoomc",
    )
    qptiff = _sql_tbl_property(mirrored_tables[0])
    zoomc = _sql_tbl_property(mirrored_tables[1])
