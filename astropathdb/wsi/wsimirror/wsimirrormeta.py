"""
Mirrors the wsi database tables for metadata information.
"""
from .wsitools import WsiMirrorBase


class WsiMirrorMeta(WsiMirrorBase):
    """
    Mirrors the database tables with metadata information,
    allowing reference to them as class properties.
    """

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.__annotationinfo = None
        self.__clinical = None
        self.__cohort = None
        self.__constants = None
        self.__extendedclinical = None
        self.__samples = None
        self.__slides = None

    @property
    def annotationinfo(self):
        """
        This table contains metadata information about
        annotations.
        """
        self.init_table(WsiMirrorMeta, "annotationinfo")
        return self.__annotationinfo

    @property
    def clinical(self):
        """
        The clinical data for each sample in the project.
        """
        self.init_table(WsiMirrorMeta, "clinical")
        return self.__clinical

    @property
    def cohort(self):
        """
        The project cohort pair ids for the database.
        """
        self.init_table(WsiMirrorMeta, "cohort")
        return self.__cohort

    @property
    def constants(self):
        """
        A table of constants from the images.
        """
        self.init_table(WsiMirrorMeta, "constants")
        return self.__constants

    @property
    def extendedclinical(self):
        """
        A clinical table with some additional info (such as the 'sampleid').
        """
        self.init_table(WsiMirrorMeta, "extendedclinical")
        return self.__extendedclinical

    @property
    def samples(self):
        """
        The samples table contains the sampleid and slideid pairing.
        """
        self.init_table(WsiMirrorMeta, "samples")
        return self.__samples

    @property
    def slides(self):
        """
        A table that includes the sampleid, slideid and redcap translation.
        """
        self.init_table(WsiMirrorMeta, "slides")
        return self.__slides

    def database_setter(self, value):
        """
        remove all table properties when
        switching to a new database
        """
        super().database_setter(value)
        self.clear_class_attr(WsiMirrorMeta)
