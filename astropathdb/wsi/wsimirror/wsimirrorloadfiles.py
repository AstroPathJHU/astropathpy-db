"""
Mirrors the wsi database tables for the database loading file information.
"""
from .wsitools import WsiMirrorBase


class WsiMirrorLoadFiles(WsiMirrorBase):
    """
    Mirrors the database tables with information about the file loading
    on database creation, allowing reference to them as class properties.
    """

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.__imstat = None
        self.__loadfiles = None
        self.__loadfilesp = None

    @property
    def imstat(self):
        """
        NA
        """
        self.init_table(WsiMirrorLoadFiles, "imstat")
        return self.__imstat

    @property
    def loadfiles(self):
        """
        Locations and information for files loaded from a specified sample.
        """
        self.init_table(WsiMirrorLoadFiles, "loadfiles")
        return self.__loadfiles

    @property
    def loadfilesp(self):
        """
        Locations and information for files loaded from a specified project.
        """
        self.init_table(WsiMirrorLoadFiles, "loadfilesp")
        return self.__loadfilesp

    def database_setter(self, value):
        """
        remove all table properties when
        switching to a new database
        """
        super().database_setter(value)
        self.clear_class_attr(WsiMirrorLoadFiles)
