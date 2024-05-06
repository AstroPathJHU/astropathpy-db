"""
Build a wsi mirror where the table data is reflected
as properties of the classes.
"""

from .wsimirrorbase import WsiMirror
from .cellmeta import CellMeta
from .metadata import MetaData
from .wsischema import WsiSchema


__all__ = (
    "WsiMirror",
    "CellMeta",
    "MetaData",
    "WsiSchema",
)
