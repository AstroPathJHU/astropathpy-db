"""
This builds a wsi mirror where the table data is reflected
as properties of the classes.
"""

import pandas

from ...shared._constants import APDBTCONST
from ...shared.utils.sciserver import SciBase
from .cellmeta import CellMeta
from .metadata import MetaData
from .wsischema import WsiSchema


class WsiMirror(SciBase):
    """
    Class to change/modify things at the wsi/database level
    """

    def __init__(
        self,
        *args,
        **kwargs,
    ):
        super().__init__(*args, **kwargs)

        self.__ptype_i = None
        self.__phenotype_i = None
        self.cellmeta: CellMeta = CellMeta(
            database=self.database, db_connect=False
        )
        """
        A collection of properties that mirrors data related to cohort cells.

        Has the following table attributes:
            - :ref:`batch<batch_schema>`
            - :ref:`boundarytype<boundarytype_schema>`
            - :ref:`exprmarkers<exprmarkers_schema>`
            - :ref:`exprphenotype<exprphenotype_schema>`
            - :ref:`mergeconfig<mergeconfig_schema>`
            - :ref:`phenotype<phenotype_schema>`
        """
        self.metadata: MetaData = MetaData(
            database=self.database, db_connect=False
        )
        """
        A collection of properties that mirrors data related to cohort metadata.

        Has the following table attributes:
            - :ref:`clinical<clinical_schema>`
            - :ref:`cohort<cohort_schema>`
            - :ref:`constants<constants_schema>`
            - :ref:`extendedclinical<extendedclinical_schema>`
            - :ref:`samples<samples_schema>`
            - :ref:`slides<slides_schema>`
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
        self.__phenotype_i = None
        self.__ptype_i = None
        self.cellmeta.database = value
        self.metadata.database = value
        self.schema.database = value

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
