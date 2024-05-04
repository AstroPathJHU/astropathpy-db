"""
Mirrors the wsi database tables for the image/staining controls.
"""

from .common import WsiMirrorBase
from .common import _sql_tbl_property


class Controls(WsiMirrorBase):  # pylint: disable=too-few-public-methods
    """
    Mirrors the database tables with information about the controls stained
    with slides, allowing reference to them as class properties.
    """

    mirror_name = "Controls"
    mirrored_tables = (
        "ctrlcores",
        "ctrlfluxes",
        "ctrlsamples",
    )
    ctrlcores = _sql_tbl_property(mirrored_tables[0])
    ctrlfluxes = _sql_tbl_property(mirrored_tables[1])
    ctrlsamples = _sql_tbl_property(mirrored_tables[2])
