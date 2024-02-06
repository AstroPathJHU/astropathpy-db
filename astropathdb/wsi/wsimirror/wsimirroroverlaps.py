"""
Mirrors the wsi database tables for the overlapping regions between HPFs.
"""
from .wsitools import WsiMirrorBase


class WsiMirrorOverlaps(WsiMirrorBase):
    """
    Mirrors the database tables with information about the overlaping
    regions between high powered fields, allowing reference to them
    as class properties.
    """

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.__duplicates = None
        self.__overlapgeometry = None
        self.__overlaplayers = None
        self.__overlaps = None
        self.__fieldoverlaps = None

    @property
    def duplicates(self):
        """
        A table of duplicate cells in the overlap regions.
        """
        self.init_table(WsiMirrorOverlaps, "duplicates")
        return self.__duplicates

    @property
    def overlapgeometry(self):
        """
        Geometry objects for the HPF overlap regions.
        """
        self.init_table(WsiMirrorOverlaps, "overlapgeometry")
        return self.__overlapgeometry

    @property
    def overlaplayers(self):
        """
        Specifies the which overlaps correspond to a given HPF and the location
        of the overlap.
        """
        self.init_table(WsiMirrorOverlaps, "overlaplayers")
        return self.__overlaplayers

    @property
    def overlaps(self):
        """
        Each overlapping pair of HPFs and the x and y positions of the HPFs.
        """
        self.init_table(WsiMirrorOverlaps, "overlaps")
        return self.__overlaps

    @property
    def fieldoverlaps(self):
        """
        Contains the full field geometries.
        """
        self.init_table(WsiMirrorOverlaps, "fieldoverlaps")
        return self.__fieldoverlaps

    def database_setter(self, value):
        """
        remove all table properties when
        switching to a new database
        """
        super().database_setter(value)
        self.clear_class_attr(WsiMirrorOverlaps)
