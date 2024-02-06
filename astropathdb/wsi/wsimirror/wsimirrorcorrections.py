"""
Mirrors the wsi database tables for the image correction data.
"""
from .wsitools import WsiMirrorBase


class WsiMirrorCorrections(WsiMirrorBase):
    """
    Mirrors the database tables with information about the image corrections
    applied to the images, allowing reference to them as class properties.
    """

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.__affine = None
        self.__align = None
        self.__calibrations = None

    @property
    def affine(self):
        """
        The affine transformation of the slides for HPF to QPtiff coordinates.
        """
        self.init_table(WsiMirrorCorrections, "affine")
        return self.__affine

    @property
    def align(self):
        """
        The alignment shifts and error estimators for HPF alignment.
        """
        self.init_table(WsiMirrorCorrections, "align")
        return self.__align

    @property
    def calibrations(self):
        """
        The calibration shift factors used to calibrate the cell intensity
        between batches.
        """
        self.init_table(WsiMirrorCorrections, "calibrations")
        return self.__calibrations

    def database_setter(self, value):
        """
        remove all table properties when
        switching to a new database
        """
        super().database_setter(value)
        self.clear_class_attr(WsiMirrorCorrections)
