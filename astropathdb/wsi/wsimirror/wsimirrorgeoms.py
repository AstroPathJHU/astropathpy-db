"""
Mirrors the wsi database tables for the cell and annotation geometries.
"""
from .wsitools import WsiMirrorBase


class WsiMirrorGeoms(WsiMirrorBase):
    """
    Mirrors the database tables with cell and annotation geometries,
    allowing reference to them as class properties.
    """

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.__annotations = None
        self.__cellgeom = None
        self.__cellpos = None
        self.__cellposwithgtdist = None
        self.__fieldgeometry = None
        self.__rtanno_b = None

    @property
    def annotations(self):
        """
        This table contains the tissue annotations for each sampleid.
        """
        self.init_table(WsiMirrorGeoms, "annotations")
        return self.__annotations

    @property
    def cellgeom(self):
        """
        The membrane and nuclear geometries of each cell.
        """
        self.init_table(WsiMirrorGeoms, "cellgeom")
        return self.__cellgeom

    @property
    def cellpos(self):
        """
        The centroids and tumor distances of each cell.
        """
        self.init_table(WsiMirrorGeoms, "cellpos")
        return self.__cellpos

    @property
    def cellposwithgtdist(self):
        """
        the positions of every cell with distances to boundaries
        * not in the schema
        """
        self.init_table(WsiMirrorGeoms, "cellposwithgtdist")
        return self.__cellposwithgtdist

    @property
    def fieldgeometry(self):
        """
        Contains the full field geometries.
        """
        self.init_table(WsiMirrorGeoms, "fieldgeometry")
        return self.__fieldgeometry

    @property
    def rtanno_b(self):
        """
        The 'reduced' tumor annotations.
        * not in the schema
        """
        self.init_table(WsiMirrorGeoms, "rtanno_b")
        return self.__rtanno_b

    def database_setter(self, value):
        """
        remove all table properties when
        switching to a new database
        """
        super().database_setter(value)
        self.clear_class_attr(WsiMirrorGeoms)
