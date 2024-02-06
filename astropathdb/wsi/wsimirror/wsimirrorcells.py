"""
Mirrors the wsi database tables for cell level information.
"""
from .wsitools import WsiMirrorBase


class WsiMirrorCells(WsiMirrorBase):
    """
    Mirrors the database tables with cell level information,
    allowing reference to them as class properties.
    """

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.__cellall = None
        self.__celltag = None
        self.__randomcell = None
        self.__neighbors = None
        self.__neighborsdr = None
        self.__neighborsrr = None

    @property
    def cellall(self):
        """
        Contains all the cell data before batch corrections.
        """
        self.init_table(WsiMirrorCells, "cellall")
        return self.__cellall

    @property
    def celltag(self):
        """
        Contains the calibrated cell data for cells within the 'good tissue'
        region (primary data source).
        """
        self.init_table(WsiMirrorCells, "celltag")
        return self.__celltag

    @property
    def randomcell(self):
        """
        A random field of cells for each sample across the wsi databases.
        """
        self.init_table(WsiMirrorCells, "randomcell")
        return self.__randomcell

    @property
    def neighbors(self):
        """
        The table showing the neighboring pairs of cells within 50 pixels.
        """
        self.init_table(WsiMirrorCells, "neighbors")
        return self.__neighbors

    @property
    def neighborsdr(self):
        """
        Neighbors table similar to ``neighbors`` but with data - random pairs.
        """
        self.init_table(WsiMirrorCells, "neighborsdr")
        return self.__neighborsdr

    @property
    def neighborsrr(self):
        """
        Neighbors table similar to ``neighbors`` but with random - random pairs.
        """
        self.init_table(WsiMirrorCells, "neighborsrr")
        return self.__neighborsrr

    # @property
    # def densitytablecd8(self):
    #    self.init_table("densitytablecd8")
    #    return self.__densitytablecd8

    # @property
    # def hotspotcd8(self):
    #    self.init_table("hotspotcd8")
    #    return self.__hotspotcd8
    #

    def database_setter(self, value):
        """
        remove all table properties when
        switching to a new database
        """
        super().database_setter(value)
        self.clear_class_attr(WsiMirrorCells)
