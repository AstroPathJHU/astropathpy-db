"""
Mirrors the wsi database tables for the image/staining controls.
"""
from .wsitools import WsiMirrorBase


class WsiMirrorControls(WsiMirrorBase):
    """
    Mirrors the database tables with information about the controls stained
    with slides, allowing reference to them as class properties.
    """

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.__ctrlcores = None
        self.__ctrlfluxes = None
        self.__ctrlsamples = None

    @property
    def ctrlcores(self):
        """
        The control cores used for the calibrations.
        """
        self.init_table(WsiMirrorControls, "ctrlcores")
        return self.__ctrlcores

    @property
    def ctrlfluxes(self):
        """
        The intensity measured for each core in the controls.
        """
        self.init_table(WsiMirrorControls, "ctrlfluxes")
        return self.__ctrlfluxes

    @property
    def ctrlsamples(self):
        """
        A table for identifying information from each control.
        """
        self.init_table(WsiMirrorControls, "ctrlsamples")
        return self.__ctrlsamples

    def database_setter(self, value):
        """
        remove all table properties when
        switching to a new database
        """
        super().database_setter(value)
        self.clear_class_attr(WsiMirrorControls)
