"""
This builds a wsi mirror where the table data is reflected
as properties of the classes.
"""

import numpy
import pandas
from ...scitools.sciserverutils import SciBase
from .cellmeta import CellMeta
from .metadata import MetaData
from .wsischema import WsiSchema


def _default_mixing_matrix():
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
    return pandas.DataFrame(mixing_data, columns=("layer", "color"))


class WsiMirror(SciBase):
    """
    Class to change/modify things at the wsi/database level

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
        self.__build_mirror()

    def _database_setter(self, value):
        """
        remove all table properties when switching to a new database
        """
        super()._database_setter(value)
        self.__mixing_matrix = None
        self.__phenotype_i = None
        self.__ptype_i = None
        self.cellmeta.database = value
        self.metadata.database = value
        self.schema.database = value

    def __build_mirror(self):
        """
        builds the mirror variables for smaller tables to the current datbase
        """
        self.cellmeta = CellMeta(database=self.database, db_connect=False)
        self.metadata = MetaData(database=self.database, db_connect=False)
        self.schema = WsiSchema(database=self.database, db_connect=False)

    @property
    def db_mixing_matrix(self):
        """
        the mixing matrix in the database choosen as a pandas df
        """
        sql = """
            SELECT layer, color
            FROM dbo.MergeConfig
            WHERE batchid = (SELECT min(batchid) FROM dbo.MergeConfig)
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
        if self.__mixing_matrix is None:
            if self.__use_default_colors:
                self.mixing_matrix = _default_mixing_matrix()
            elif self.__input_mixing_matrix is not None:
                self.mixing_matrix = self.__input_mixing_matrix
            else:
                self.mixing_matrix = self.db_mixing_matrix
        #
        return self.__mixing_matrix

    @mixing_matrix.setter
    def mixing_matrix(self, hexcolors):
        self.__mixing_matrix = self._mixing_matrix_from_pandas(hexcolors)

    def _mixing_matrix_from_pandas(self, hexcolors_df):
        """
        convert a pandas dataframes with columns layer and Color to
        a numpy array that can be used a mixing matrix.

        Args:
            hexcolors_df: the pandas dataframe to convert
        """
        #
        m = numpy.zeros((len(hexcolors_df), 3))
        #
        for n in numpy.arange(len(hexcolors_df)):
            c1 = hexcolors_df["color"].iloc[n][1:]
            for a in range(3):
                idx = 2 * a
                m[n, a] = 16 * int(c1[idx], 16) + int(c1[idx + 1], 16)
        m = m / 256
        return m

    @property
    def ptype_i(self):
        """
        phenotype table from the database with the ptype as the index
        """
        if self.__ptype_i is None:
            self.__ptype_i = self.cellmeta.phenotype.set_index(
                "ptype", inplace=False
            )
        return self.__ptype_i

    @property
    def phenotype_i(self):
        """
        phenotype table from the database with the phenotype as the index
        """
        if self.__phenotype_i is None:
            self.__phenotype_i = self.cellmeta.phenotype.set_index(
                "Phenotype", inplace=False
            )
        return self.__phenotype_i

    def get_phenotype(self, ptype):
        """
        select a phenotype string from a ptype

        Args:
            ptype: a single ptype
        """
        return self.ptype_i.loc[ptype].Phenotype

    def get_ptype(self, phenotype):
        """
        select the ptype number from a phenotype input

        Args:
            phenotype: a single phenotype
        """
        return self.phenotype_i.loc[phenotype].ptype
