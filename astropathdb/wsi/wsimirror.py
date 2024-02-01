"""
mirrors the wsi database tables
"""
import numpy as np
import pandas as pd
from .wsimirrorcellmeta import WsiMirrorCellMeta
from .wsimirrorcells import WsiMirrorCells
from .wsimirrorcontrols import WsiMirrorControls
from .wsimirrorcorrections import WsiMirrorCorrections
from .wsimirrorgeoms import WsiMirrorGeoms
from .wsimirrorgrids import WsiMirrorGrids
from .wsimirrorhpfs import WsiMirrorHPFs
from .wsimirrorimages import WsiMirrorImages
from .wsimirrormeta import WsiMirrorMeta
from .wsimirroroverlaps import WsiMirrorOverlaps
from .wsimirrorschema import WsiMirrorSchema


class WsiMirror(
    WsiMirrorCellMeta,
    WsiMirrorCells,
    WsiMirrorControls,
    WsiMirrorCorrections,
    WsiMirrorGeoms,
    WsiMirrorGrids,
    WsiMirrorHPFs,
    WsiMirrorImages,
    WsiMirrorMeta,
    WsiMirrorOverlaps,
    WsiMirrorSchema,
):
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

    def database_setter(self, value):
        """
        remove all table properties when
        switching to a new database
        """
        super().database_setter(value)
        self.setattr_byname(WsiMirror, "mixing_matrix", None)
        self.clear_class_attr(WsiMirrorCellMeta)
        self.clear_class_attr(WsiMirrorCells)
        self.clear_class_attr(WsiMirrorControls)
        self.clear_class_attr(WsiMirrorCorrections)
        self.clear_class_attr(WsiMirrorGeoms)
        self.clear_class_attr(WsiMirrorGrids)
        self.clear_class_attr(WsiMirrorHPFs)
        self.clear_class_attr(WsiMirrorImages)
        self.clear_class_attr(WsiMirrorMeta)
        self.clear_class_attr(WsiMirrorOverlaps)
        self.clear_class_attr(WsiMirrorSchema)

    @property
    def default_mixing_matrix(self):
        """
        The default colors applied in the original astropath
        publication.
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
        """ "
        the mixing matrix in the database choosen
        """
        sql = """
            select layer, Color 
            from dbo.MergeConfig 
            where BatchID = (select min(BatchID) from dbo.MergeConfig)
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
        if self.attr_isnone(WsiMirror, "mixing_matrix"):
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
