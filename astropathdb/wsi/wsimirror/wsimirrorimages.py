"""
Mirrors the wsi database tables for images.
"""
from .wsitools import WsiMirrorBase


class WsiMirrorImages(WsiMirrorBase):
    """
    Mirrors the database tables with image information, allowing reference
    to them as class properties.
    """

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.__qptiff = None
        self.__zoomc = None

    @property
    def qptiff(self):
        """
        A table of the QPTiffs, including the images themselves and some
        metadata.
        """
        self.init_table(WsiMirrorImages, "qptiff")
        return self.__qptiff

    @property
    def zoomc(self):
        """
        A table with all of the image data for the whole slide images.
        """
        self.init_table(WsiMirrorImages, "zoomc")
        return self.__zoomc

    def database_setter(self, value):
        """
        remove all table properties when
        switching to a new database
        """
        super().database_setter(value)
        self.clear_class_attr(WsiMirrorImages)
