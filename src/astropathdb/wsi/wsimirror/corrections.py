"""
Mirrors the wsi database tables for the image correction data.
"""

from .common import WsiMirrorBase
from .common import _sql_tbl_property


class Corrections(WsiMirrorBase):  # pylint: disable=too-few-public-methods
    """
    Mirrors the database tables with information about the image corrections
    applied to the images, allowing reference to them as class properties.
    """

    mirror_name = "Corrections"
    mirrored_tables = (
        "affine",
        "align",
        "calibrations",
    )
    affine = _sql_tbl_property(mirrored_tables[0])
    align = _sql_tbl_property(mirrored_tables[1])
    calibrations = _sql_tbl_property(mirrored_tables[2])
