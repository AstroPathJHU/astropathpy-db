"""
This builds a wsi mirror where the table data is reflected
as properties of the classes.
"""

import numpy as np
import pandas as pd

from .cellmeta import CellMeta
from .metadata import MetaData
from .schema import Schema
from ...dbutils import ClassUtils


class WsiMirror(CellMeta, MetaData, Schema):
    """
    Class to change/modify things at the wsi/database
    level

    Args:
        use_default_colors: use the mixing matrix from the original
            astropath publication
        mixing_matrix: use an inputted mixing_matrix (a pandas df:
            (layer #, hexcolor)). superceded by use_default_colors
    """

    def __init__(
        self,
        *args,
        use_default_colors=False,
        input_mixing_matrix=None,
        **kwargs,
    ):
        super().__init__(*args, **kwargs)
        self.__use_default_colors = use_default_colors
        self.__input_mixing_matrix = input_mixing_matrix
        self.__mixing_matrix = None
        self.__ptype_i = None
        self.__phenotype_i = None
        self.__mirror_clutils = ClassUtils(
            cl=self, classname=WsiMirror.__name__
        )

    def _database_setter(self, value):
        """
        remove all table properties when
        switching to a new database
        """
        super()._database_setter(value)
        self.__mirror_clutils.setattr_byname("mixing_matrix", None)
        self.__mirror_clutils.setattr_byname("phenotype_i", None)
        self.__mirror_clutils.setattr_byname("ptype_i", None)

    @property
    def default_mixing_matrix(self):
        """
        The default colors applied in the original astropath
        publication. Set `.use_default_colors` to `True` to use
        this option.
        """
        mixing_data = [
            [0, "#0000FF"],
            [1, "#7BC043"],
            [2, "#F4E76F"],
            [3, "#EE4035"],
            [4, "#F37736"],
            [5, "#2CBECC"],
            [6, "#B361B4"],
            [7, "#000000"],
        ]
        return pd.DataFrame(mixing_data, columns=("layer", "Color"))

    @property
    def db_mixing_matrix(self):
        """
        the mixing matrix in the database choosen
        """
        sql = """
            SELECT layer, Color
            FROM dbo.MergeConfig
            WHERE BatchID = (SELECT min(BatchID) FROM dbo.MergeConfig)
            """
        return self.query(sql)

    @property
    def mixing_matrix(self):
        """
        Takes the hex values from the database and organizes
        them into a mixing matrix to apply to an image,
        optionally supply a pandas dataframe with a color field and
        color for each layer.
        """
        #
        if self.__mirror_clutils.attr_isnone("mixing_matrix"):
            if self.__use_default_colors:
                self.mixing_matrix = self.default_mixing_matrix
            elif self.__input_mixing_matrix is not None:
                self.mixing_matrix = self.__input_mixing_matrix
            else:
                self.mixing_matrix = self.db_mixing_matrix
        #
        return self.__mixing_matrix

    @mixing_matrix.setter
    def mixing_matrix(self, hexcolors):
        #
        m = np.zeros((len(hexcolors), 3))
        #
        for n in np.arange(len(hexcolors)):
            c1 = hexcolors["Color"].iloc[n][1:]
            for a in range(3):
                idx = 2 * a
                m[n, a] = 16 * int(c1[idx], 16) + int(c1[idx + 1], 16)
        self.__mixing_matrix = m / 256

    @property
    def ptype_i(self):
        """
        phenotype table from the database with the
        ptype as the index
        """
        if self.__mirror_clutils.attr_isnone("ptype_i"):
            self.__ptype_i = self.phenotype.set_index("ptype", inplace=False)
        return self.__ptype_i

    @property
    def phenotype_i(self):
        """
        phenotype table from the database with the
        phenotype as the index
        """
        if self.__mirror_clutils.attr_isnone("phenotype_i"):
            self.__phenotype_i = self.phenotype.set_index(
                "Phenotype", inplace=False
            )
        return self.__phenotype_i

    def get_phenotype(self, ptype):
        """
        select a phenotype string
        from a ptype

        Args:
            ptype: a single ptype
        """
        return self.ptype_i.loc[ptype].Phenotype

    def get_ptype(self, phenotype):
        """
        select the ptype number
        from a phenotype input

        Args:
            phenotype: a single phenotype
        """
        return self.phenotype_i.loc[phenotype].ptype
