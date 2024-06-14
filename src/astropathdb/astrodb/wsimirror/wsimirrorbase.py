"""
This builds a wsi mirror where the table data is reflected
as properties of the classes.
"""

from ...shared.utils.sciserver import SciBase
from .mirrors import CellMeta
from .mirrors import MetaData
from .wsischema import WsiSchema


class WsiMirror(SciBase):
    """
    Class to change/modify things at the wsi/database level
    """

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.cellmeta: CellMeta = CellMeta(
            database=self.database, db_connect=False
        )
        """
        A collection of properties that mirrors data related to cohort cells.

        Has the following table attributes:
            - :ref:`batch<batch_schema>`
            - :ref:`boundarytype<boundarytype_schema>`
            - :attr:`~.CellMeta.expression_columns`
            - :ref:`exprmarkers<exprmarkers_schema>`
            - :ref:`exprphenotype<exprphenotype_schema>`
            - :ref:`mergeconfig<mergeconfig_schema>`
            - :attr:`~.CellMeta.mixing_matrix`
            - :ref:`phenotype<phenotype_schema>`

        This collection also contains methods ``get_phenotype()`` and
        ``get_ptype()`` which can be used to convert from ``ptype`` to
        ``phenotype`` and vice versa respectively. (ex: ``get_ptype('CD8')
        returns ``2`` for 'wsi01'.)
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
        self.cellmeta.database = value
        self.metadata.database = value
        self.schema.database = value
