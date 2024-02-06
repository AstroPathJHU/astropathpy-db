"""
Mirrors the wsi database tables for cell type metadata information.
"""
from .wsitools import WsiMirrorBase


class WsiMirrorCellMeta(WsiMirrorBase):
    """
    Mirrors the database tables with cell type metadata information,
    allowing reference to them as class properties.
    """

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.__batch = None
        self.__boundarytype = None
        self.__exprmarkers = None
        self.__exprphenotype = None
        self.__mergeconfig = None
        self.__phenotype = None

    @property
    def batch(self):
        """
        The batch tables describe the regeants' lot and concentrations stained
        on each batch of slides.
        """
        self.init_table(WsiMirrorCellMeta, "batch")
        return self.__batch

    @property
    def boundarytype(self):
        """
        A table specifying the boundary name (bname) to boundary
        name (btype) translation (btype is used in the cellgeom table).
        """
        self.init_table(WsiMirrorCellMeta, "boundarytype")
        return self.__boundarytype

    @property
    def exprmarkers(self):
        """
        A table with extended information related to the expression markers.
        """
        self.init_table(WsiMirrorCellMeta, "exprmarkers")
        return self.__exprmarkers

    @property
    def exprphenotype(self):
        """
        The expression marker to bit value translation for each Opal.
        """
        self.init_table(WsiMirrorCellMeta, "exprphenotype")
        return self.__exprphenotype

    @property
    def mergeconfig(self):
        """
        Indicates each target antibody and some preprocessing settings.
        """
        self.init_table(WsiMirrorCellMeta, "mergeconfig")
        return self.__mergeconfig

    @property
    def phenotype(self):
        """
        The phenotype to ptype translation.
        """
        self.init_table(WsiMirrorCellMeta, "phenotype")
        return self.__phenotype

    def database_setter(self, value):
        """
        remove all table properties when
        switching to a new database
        """
        super().database_setter(value)
        self.clear_class_attr(WsiMirrorCellMeta)
