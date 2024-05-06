"""
This builds a wsi mirror where the table data is reflected
as properties of the classes.
"""

from typing import Optional
from typing import Union

import numpy
import pandas

from ...shared._constants import APDBQCONST
from ...shared._constants import APDBTCONST
from ...shared._constants import APDBREF
from ...shared._constants import DCONST
from ...scitools.sciserverutils import SciBase
from .cellmeta import CellMeta
from .metadata import MetaData
from .wsischema import WsiSchema


def _default_mixing_matrix() -> pandas.DataFrame:
    """
    The mixing matrix that was used for the foundational AstroPath paper.

    This was the publication in Science, 2021. Set the
    ``input_mixing_matrix`` to 'default' to use this mixing matrix.
    """
    mixing_data = APDBREF.DEFAULT_MIXING_MATRIX
    return pandas.DataFrame(
        mixing_data, columns=(APDBTCONST.LAYER, APDBTCONST.COLOR)
    )


class WsiMirror(SciBase):
    """
    Class to change/modify things at the wsi/database level

    Args:
        mixing_matrix: use an inputted mixing_matrix (a pandas df:
            (layer #, hexcolor)).
    """

    def __init__(
        self,
        *args,
        input_mixing_matrix: Optional[Union[str, pandas.DataFrame]] = None,
        **kwargs,
    ):
        super().__init__(*args, **kwargs)
        if (
            isinstance(input_mixing_matrix, str)
            and input_mixing_matrix == DCONST.DEFAULT_ID
        ):
            self.__input_mixing_matrix = _default_mixing_matrix()
        self.__mixing_matrix = None
        self.__ptype_i = None
        self.__phenotype_i = None
        self.cellmeta: CellMeta = CellMeta(
            database=self.database, db_connect=False
        )
        """
        A collection of properties that mirrors data related to cohort cells.

        Has the following table attributes:
            - :ref:`batch<batch schema>`
            - :ref:`boundarytype<boundarytype schema>`
            - :ref:`exprmarkers<exprmarkers schema>`
            - :ref:`exprphenotype<exprphenotype schema>`
            - :ref:`mergeconfig<mergeconfig schema>`
            - :ref:`phenotype<phenotype schema>`
        """
        self.metadata: MetaData = MetaData(
            database=self.database, db_connect=False
        )
        """
        A collection of properties that mirrors data related to cohort metadata.

        Has the following table attributes:
            - :ref:`annotationsinfo<annotationsinfo schema>`
            - :ref:`clinical<clinical schema>`
            - :ref:`cohort<cohort schema>`
            - :ref:`constants<constants schema>`
            - :ref:`extendedclinical<extendedclinical schema>`
            - :ref:`samples<samples schema>`
            - :ref:`slides<slides schema>`
        """
        self.schema: WsiSchema = WsiSchema(
            database=self.database, db_connect=False
        )
        """
        A collection of properties that mirrors data related to cohort schema.

        Has the following table attributes:
            - :attr:`~.WsiSchema.wsi_tables`
            - :attr:`~.WsiSchema.wsi_procedures`
            - :attr:`~.WsiSchema.wsi_functions`

        Has the following methods:
            - :meth:`~.WsiSchema.list_tables`
            - :meth:`~.WsiSchema.list_procedures`
            - :meth:`~.WsiSchema.list_functions`
            - :meth:`~.WsiSchema.get_params`
        """

    def _database_setter(self, value) -> None:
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

    @property
    def db_mixing_matrix(self) -> pandas.DataFrame:
        """
        the mixing matrix in the database choosen as a pandas df
        """
        return self.query(APDBQCONST.SELECT_MIXING_MATRIX)

    @property
    def mixing_matrix(self):
        """
        A ``mxnx3`` matrix for converting images to rgb.

        Setter takes a dataframe with two columns, ``layer`` and ``color``.
        It converts hex values from the ``color`` column to colors and
        organizes them into a mixing matrix to apply to an image.

        If mixing matrix is not set, it is defined based on the inputs at
        initialization. If ``input_mixing_matrix`` is set to 'default',
        it will use the mixing matrix for the foundational AstroPath
        paper published in Science, 2021. If a dataframe for a matrix was
        supplied to ``input_mixing_matrix`` that dataframe is transformed
        into an appropriate numpy array.

        If ``input_mixing_matrix`` was not set, then the mixing matrix
        is grabbed from the :attr:`~.SciBase.database` using the default
        values in the :ref:`mergeconfig schema`.

        Note:
            The mixing matrix will not change if the :attr:`~.SciBase.database`
            is changed. This behavior is divergent from most of the other
            properties in the objects and is done on purpose as we cannot
            be sure if the user has manually set the matrix. If this behavior
            is not desired set the mixing matrix to ``None`` after changing the
            :attr:`~.SciBase.database`.
        """
        #
        if self.__mixing_matrix is None:
            if self.__input_mixing_matrix is not None:
                self.mixing_matrix = self.__input_mixing_matrix
            else:
                self.mixing_matrix = self.db_mixing_matrix
        #
        return self.__mixing_matrix

    @mixing_matrix.setter
    def mixing_matrix(self, value):
        if value is None:
            self.__mixing_matrix = value
        else:
            self.__mixing_matrix = self._mixing_matrix_from_pandas(value)

    def _mixing_matrix_from_pandas(self, hexcolors_df: pandas.DataFrame):
        """
        Convert a dataframe to a mixing matrix.

        The dataframe should have two columns,
        ``layer`` and ``color``. The dataframe should have the
        same number of rows as the current :attr:`~.SciBase.database`
        image layers.

        Args:
            hexcolors_df: the pandas dataframe to convert to a numpy
                array in the form of a mixing matrix.
        """
        #
        m = numpy.zeros((len(hexcolors_df), 3))
        #
        for n in numpy.arange(len(hexcolors_df)):
            c1 = hexcolors_df[APDBTCONST.COLOR].iloc[n][1:]
            for a in range(3):
                idx = 2 * a
                m[n, a] = 16 * int(c1[idx], 16) + int(c1[idx + 1], 16)
        m = m / 256
        return m

    @property
    def ptype_i(self) -> pandas.DataFrame:
        """
        phenotype table from the database with the ptype as the index
        """
        if self.__ptype_i is None:
            self.__ptype_i = self.cellmeta.phenotype.set_index(
                APDBTCONST.PTYPE, inplace=False
            )
        return self.__ptype_i

    @property
    def phenotype_i(self) -> pandas.DataFrame:
        """
        phenotype table from the database with the phenotype as the index
        """
        if self.__phenotype_i is None:
            self.__phenotype_i = self.cellmeta.phenotype.set_index(
                APDBTCONST.PHENOTYPE, inplace=False
            )
        return self.__phenotype_i

    def get_phenotype(self, ptype: int) -> str:
        """
        select a phenotype string from a ptype

        Args:
            ptype: a single ptype
        """
        return self.ptype_i.loc[ptype].phenotype

    def get_ptype(self, phenotype: str):
        """
        select the ptype number from a phenotype input

        Args:
            phenotype: a single phenotype
        """
        return self.phenotype_i.loc[phenotype].ptype
