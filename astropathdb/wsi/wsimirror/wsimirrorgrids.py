"""
Mirrors the wsi database tables for the image grids and the zindex lookups
used for display functions.
"""
from .wsitools import WsiMirrorBase


class WsiMirrorGrids(WsiMirrorBase):
    """
    Mirrors the database tables with information about the image grids
    and the zindex lookups, allowing reference to them as class properties.
    """

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.__cellposzindex = None
        self.__cellzindex = None
        self.__gridarea = None
        self.__griddefinition = None
        self.__gridgeometry = None
        self.__zindexlookup = None

    @property
    def cellposzindex(self):
        """
        NA
        """
        self.init_table(WsiMirrorGrids, "cellposzindex")
        return self.__cellposzindex

    @property
    def cellzindex(self):
        """
        NA
        """
        self.init_table(WsiMirrorGrids, "cellzindex")
        return self.__cellzindex

    @property
    def gridarea(self):
        """
        Areas of the ``zoomC`` grid in different annotations.
        """
        self.init_table(WsiMirrorGrids, "gridarea")
        return self.__gridarea

    @property
    def griddefinition(self):
        """
        The pixel and maximum image size for different image resolution layers.
        """
        self.init_table(WsiMirrorGrids, "griddefinition")
        return self.__griddefinition

    @property
    def gridgeometry(self):
        """
        The tissue annotations in a specified ``zoomC`` grid.
        """
        self.init_table(WsiMirrorGrids, "gridgeometry")
        return self.__gridgeometry

    @property
    def zindexlookup(self):
        """
        NA
        """
        self.init_table(WsiMirrorGrids, "zindexlookup ")
        return self.__zindexlookup

    def database_setter(self, value):
        """
        remove all table properties when
        switching to a new database
        """
        super().database_setter(value)
        self.clear_class_attr(WsiMirrorGrids)
