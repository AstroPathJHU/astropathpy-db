"""
Mirrors the wsi database tables for hpf information.
"""
from .wsitools import WsiMirrorBase


class WsiMirrorHPFs(WsiMirrorBase):
    """
    Mirrors the database tables with information related to
    the high powered fields imaged for the whole slide images,
    allowing reference to them as class properties.
    """

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.__exposures = None
        self.__hpf = None
        self.__hpfall = None

    @property
    def exposures(self):
        """
        A table of the exposures used to capture the images.
        """
        self.init_table(WsiMirrorHPFs, "exposures")
        return self.__exposures

    @property
    def hpf(self):
        """
        The high powered fields (hpf) table for fields in the good tissue
        region.
        """
        self.init_table(WsiMirrorHPFs, "hpf")
        return self.__hpf

    @property
    def hpfall(self):
        """
        The high powered fields (hpf) table for all fields in each sample.
        """
        self.init_table(WsiMirrorHPFs, "hpfall")
        return self.__hpfall

    def database_setter(self, value):
        """
        remove all table properties when
        switching to a new database
        """
        super().database_setter(value)
        self.clear_class_attr(WsiMirrorHPFs)
