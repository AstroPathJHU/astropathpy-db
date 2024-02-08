"""
Mirrors the wsi database tables for metadata information.
"""

from .common import WsiMirrorBase
from .common import sql_tbl_property


class MetaData(WsiMirrorBase):
    """
    Mirrors the database tables with metadata information,
    allowing reference to them as class properties.
    """

    mirror_name = "MetaData"
    mirrored_tables = (
        "annotationinfo",
        "clinical",
        "cohort",
        "constants",
        "extendedclinical",
        "samples",
        "slides",
    )
    annotationinfo = sql_tbl_property(mirrored_tables[0])
    clinical = sql_tbl_property(mirrored_tables[1])
    cohort = sql_tbl_property(mirrored_tables[2])
    constants = sql_tbl_property(mirrored_tables[3])
    extendedclinical = sql_tbl_property(mirrored_tables[4])
    samples = sql_tbl_property(mirrored_tables[5])
    slides = sql_tbl_property(mirrored_tables[6])
