"""
Mirrors the wsi database tables for metadata information.
"""

from .common import WsiMirrorBase
from .common import _sql_tbl_property


class MetaData(WsiMirrorBase):  # pylint: disable=too-few-public-methods
    """
    Mirrors the database tables with metadata information,
    allowing reference to them as class properties.
    """

    mirror_name = "MetaData"
    mirrored_tables = (
        "annotationsinfo",
        "clinical",
        "cohort",
        "constants",
        "extendedclinical",
        "samples",
        "slides",
    )
    annotationsinfo = _sql_tbl_property(mirrored_tables[0])
    clinical = _sql_tbl_property(mirrored_tables[1])
    cohort = _sql_tbl_property(mirrored_tables[2])
    constants = _sql_tbl_property(mirrored_tables[3])
    extendedclinical = _sql_tbl_property(mirrored_tables[4])
    samples = _sql_tbl_property(mirrored_tables[5])
    slides = _sql_tbl_property(mirrored_tables[6])
