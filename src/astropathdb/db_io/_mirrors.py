"""Cached mirrors of the small metadata tables of the current database."""

from collections.abc import Iterable, Mapping, Sequence
from typing import Any

import pandas as pd
from sidus.shared._constants import MIFDEFCONST
from sidus.tools._colors import validate_dataframe_cmap

from astropathdb.db_io._sciserver import SciBase
from astropathdb.logging.exceptions import AstroPathTypeError
from astropathdb.shared._constants import APDBTCONST
from astropathdb.shared._docs import _docstring


@_docstring.interpd
class WsiMirrorBase(SciBase):
    """Base class to mirror the database tables as properties.

    This is used to build the :class:`.CellMeta`, :class:`.MetaDat`, and the
    :class:`.WsiSchema`. These are in turn added as properties of the same
    name to :class:`.AstroDB`.

    Args:
        %{SciBase:args}s
        **kwargs: Keyword arguments for :class:`.SciBase`.
    """

    mirror_name = None
    mirrored_tables = None

    def __init__(self, *args, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        self.__slots__ = self.mirrored_tables
        for attribute in self.__slots__:
            setattr(self, attribute, None)

    def _database_setter(self, value: str) -> None:
        super()._database_setter(value)
        for attribute in self.__slots__:
            setattr(self, attribute, None)

    def __getattribute__(self, name: str) -> Any:
        #
        if object.__getattribute__(self, name) is None and name in self.mirrored_tables:
            setattr(self, name, self._get_sql_table(name))
        return object.__getattribute__(self, name)


@_docstring.interpd
class CellMeta(WsiMirrorBase):
    """Mirrors the database tables with cell type metadata information.

    This allows for easy access to the database tables as class properties.

    Args:
        %{SciBase:args}s
        **kwargs: Keyword arguments for :class:`.SciBase`.
    """

    mirror_name = "CellMeta"
    mirrored_tables = (
        "batch",
        "boundarytype",
        "exprmarkers",
        "exprphenotype",
        "mergeconfig",
        "phenotype",
    )

    @property
    def marker_metadata(self) -> pd.DataFrame:
        """The marker metadata of the current database.

        Holds the rows of the :ref:`mergeconfig<mergeconfig_schema>` table with the lowest
        ``batchid``, with the columns of that database's mergeconfig table, which differ
        between databases.
        """
        return self.mergeconfig[
            self.mergeconfig[APDBTCONST.BATCHID] == self.mergeconfig[APDBTCONST.BATCHID].min()
        ]

    @property
    def mixing_matrix(self) -> pd.DataFrame:
        """A ``layerx3`` matrix for converting images to rgb.

        By default the mixing matrix in the
        :ref:`mergeconfig<mergeconfig_schema>` table will be used. The matrix
        can be changed by passing either 'default' or a mapping of
        ``{layer: hex color}`` to the property. If input ``mixing_matrix``
        is set to 'default', it will use the mixing matrix for the
        foundational AstroPath paper published in *Science, 2021* for the
        number of image layers in the mergeconfig table, and raise a
        ``ValueError`` if there is none. If a
        mapping for a matrix is supplied the ``mixing_matrix``, that mapping
        will be applied to the :ref:`mergeconfig<mergeconfig_schema>` table
        stored in the :attr:`~.WsiMirror.cellmeta` property and used for
        visualization.

        Note:
            The mixing matrix will default back to the database mixing matrix
            if the :attr:`~.SciBase.database` is updated.
        """
        return validate_dataframe_cmap(
            data_df=self.marker_metadata, column_name=APDBTCONST.LAYER
        )

    @mixing_matrix.setter
    def mixing_matrix(self, value: str | Mapping[str, Any]) -> None:
        #
        if value is None:
            merge = "mergeconfig"
            setattr(self, merge, None)
            self.set_ptype_colors()
            return
        #
        if isinstance(value, str) and value == "default":
            n_layers = self.mergeconfig[APDBTCONST.LAYER].nunique()
            if n_layers not in MIFDEFCONST.MIXING_MATRIX:
                msg = (
                    f"No default mixing matrix for {n_layers} image layers, only for "
                    f"{sorted(MIFDEFCONST.MIXING_MATRIX)}"
                )
                raise ValueError(msg)
            value = MIFDEFCONST.MIXING_MATRIX[n_layers]
        #
        self.mergeconfig[APDBTCONST.COLOR] = self.mergeconfig[APDBTCONST.LAYER].map(value)
        #
        self.set_ptype_colors()

    @property
    def _filtered_config(self) -> pd.DataFrame:
        """A copy of the mergeconfig rows of the lowest ``batchid``, minus the AF layer."""
        return self.mergeconfig[
            (
                self.mergeconfig[APDBTCONST.BATCHID]
                == self.mergeconfig[APDBTCONST.BATCHID].min()
            )
            & (self.mergeconfig["opal"] != "AF")
        ].copy()

    @property
    def _expression_rows(self) -> pd.DataFrame:
        """The filtered config rows with a celltag expression column, minus the membrane stain."""
        config = self._filtered_config
        return config[config["opal"].str.isdecimal() & (config["imageqa"] != "Membrane")]

    @property
    def expression_columns(self) -> list[str]:
        """Get the target expression column names from mergeconfig for celltag."""
        rows = self._expression_rows
        return [
            "".join(e for e in f"c{compartment}{opal}" if e.isalnum()).lower()
            for compartment, opal in zip(rows["compartment"], rows["opal"], strict=True)
        ]

    @property
    def expression_targets(self) -> list[str]:
        """Get the target of each :attr:`~.CellMeta.expression_columns` column.

        The tumor marker's target is ``Tumor``.
        """
        rows = self._expression_rows
        return [
            image_qa if image_qa == "Tumor" else target
            for target, image_qa in zip(rows["target"], rows["imageqa"], strict=True)
        ]

    def set_ptype_colors(self) -> None:
        """Set the ptype colors to the mixing matrix colors."""
        config = self._filtered_config
        config["phenotype"] = config["target"]
        config.loc[config["imageqa"] == "Tumor", "phenotype"] = "Tumor"
        config.loc[config["phenotype"] == "DNA", "phenotype"] = "Other"
        #
        cmap = self.phenotype["phenotype"].map(config.set_index("phenotype")["color"])
        #
        self.phenotype["color"] = cmap.fillna(self.phenotype["color"].str[:-2])
        self.phenotype["color"] = self.phenotype["color"] + "FF"

    def get_phenotype(self, ptype: int | Sequence[int]) -> str | list:
        """Select the phenotype string from ptype.

        Args:
            ptype: A ptype or list of ptypes.

        Raises:
            AstroPathTypeError: ``ptype`` is a string.
        """
        if isinstance(ptype, str):
            expected = ("ptype", "an int or iterable of int")
            raise AstroPathTypeError(*expected, ptype)
        if isinstance(ptype, int):
            return self.phenotype.set_index(APDBTCONST.PTYPE).loc[ptype].phenotype
        ptype = list(ptype)
        return self.phenotype.set_index(APDBTCONST.PTYPE).loc[ptype].phenotype.tolist()

    def get_ptype(self, phenotype: str | Sequence[str]) -> int | list[int]:
        """Select the ptype number from phenotype input.

        Args:
            phenotype: A phenotype or list of phenotypes

        Raises:
            AstroPathTypeError: ``phenotype`` is an int.
        """
        if isinstance(phenotype, int):
            expected = ("phenotype", "a str or iterable of str")
            raise AstroPathTypeError(*expected, phenotype)
        if not isinstance(phenotype, str) and isinstance(phenotype, Iterable):
            phenotype = list(phenotype)
        ptypes = self.phenotype.set_index(APDBTCONST.PHENOTYPE).loc[phenotype].ptype.tolist()
        return [int(ptype) for ptype in ptypes] if isinstance(ptypes, list) else int(ptypes)

    def get_exprphenotype(self, phenotype: str | Sequence[str]) -> int | list[str]:
        """Select the ptype number from phenotype input.

        Args:
            phenotype: A phenotype or list of phenotypes

        Raises:
            AstroPathTypeError: ``phenotype`` is an int.
        """
        if isinstance(phenotype, int):
            expected = ("phenotype", "a str or iterable of str")
            raise AstroPathTypeError(*expected, phenotype)
        if not isinstance(phenotype, str) and isinstance(phenotype, Iterable):
            phenotype = list(phenotype)
        return self.exprmarkers.set_index(APDBTCONST.TARGET).loc[phenotype].val.sum()


@_docstring.interpd
class MetaDat(WsiMirrorBase):
    """Mirrors the database tables with metadata information.

    This allows some tables to be referenced as class properties.

    Args:
        %{SciBase:args}s
        **kwargs: Keyword arguments for :class:`.SciBase`.
    """

    mirror_name = "MetaDat"
    mirrored_tables = (
        "clinical",
        "cohort",
        "constants",
        "extendedclinical",
        "samples",
        "slides",
    )


@_docstring.interpd
class WsiSchema(SciBase):
    """References general upkeeping things about the databases.

    This allows reference to them as class properties.

    Args:
        %{SciBase:args}s
        **kwargs: Keyword arguments for :class:`.SciBase`.
    """

    mirror_name = "WsiSchema"
    mirrored_tables = ("wsi_tables", "wsi_procedures", "wsi_functions")

    def __init__(self, *args, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        self.__slots__ = self.mirrored_tables
        for attribute in self.__slots__:
            setattr(self, attribute, None)

    def _database_setter(self, value: pd.DataFrame) -> None:
        super()._database_setter(value)
        for attribute in self.__slots__:
            setattr(self, attribute, None)

    def __getattribute__(self, name: str) -> pd.DataFrame:
        #
        if object.__getattribute__(self, name) is None and name in self.mirrored_tables:
            method_name = name.replace("wsi", "list")
            setattr(self, name, getattr(self, f"_{method_name}")())
        return object.__getattribute__(self, name)

    def _list_tables(self) -> pd.DataFrame:
        """List all tables in the current database and return as a dataframe."""
        sql = """
            SELECT *
            FROM INFORMATION_SCHEMA.TABLES
            ORDER by 3
            """
        #
        return self.query(sql)

    def _list_procedures(self) -> pd.DataFrame:
        """Lists the stored procedures in the current database and return as a dataframe."""
        sql = """
            SELECT SPECIFIC_NAME, ROUTINE_NAME
            FROM INFORMATION_SCHEMA.ROUTINES
            WHERE ROUTINE_TYPE = 'PROCEDURE'
            """
        #
        return self.query(sql)

    def _list_functions(self) -> pd.DataFrame:
        """Lists the stored functions in the current database and return as a dataframe."""
        sql = """
            SELECT SPECIFIC_NAME, ROUTINE_NAME
            FROM INFORMATION_SCHEMA.ROUTINES
            WHERE ROUTINE_TYPE = 'FUNCTION'
            """
        #
        return self.query(sql)

    def get_params(self, procedure: str) -> pd.DataFrame:
        """Gets the input parameters for a stored procedure or function from the data base.

        Args:
            procedure: the procedure to get the parameters for
        """
        sql = """
            SELECT
            'Parameter_name' = name,
            'Type' = type_name(user_type_id),
            'Length' = max_length,
            'Prec' = CASE WHEN type_name(system_type_id) = 'uniqueidentifier'
                THEN precision
                ELSE OdbcPrec(system_type_id, max_length, precision) END,
            'Scale' = OdbcScale(system_type_id, scale),
            'Param_order' = parameter_id,
            'Collation' = convert(sysname,
                CASE WHEN system_type_id in (35, 99, 167, 175, 231, 239)
                THEN ServerProperty('collation') END)
            FROM sys.parameters WHERE object_id = object_id('{procedure}')
            """
        #
        return self.query(sql.format(procedure=procedure))


@_docstring.interpd
class WsiMirror(SciBase):
    """Class to mirrors tables utility tables from the database and allow caching.

    Args:
        %{SciBase:args}s
        **kwargs: Keyword arguments for :class:`.SciBase`.
    """

    def __init__(self, *args, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        self.__cellmeta = CellMeta(
            database=self.database, db_connection=self._casjobs_urllib3_pool
        )
        self.__metadata = MetaDat(
            database=self.database, db_connection=self._casjobs_urllib3_pool
        )
        self.__schema = WsiSchema(
            database=self.database, db_connection=self._casjobs_urllib3_pool
        )

    @property
    def cellmeta(self) -> CellMeta:
        """A collection of properties that mirrors data related to cohort cells.

        Has the following table attributes:
            - :ref:`batch<batch_schema>`
            - :ref:`boundarytype<boundarytype_schema>`
            - :attr:`~.CellMeta.expression_columns`
            - :ref:`exprmarkers<exprmarkers_schema>`
            - :ref:`exprphenotype<exprphenotype_schema>`
            - :ref:`mergeconfig<mergeconfig_schema>`
            - :attr:`~.CellMeta.mixing_matrix`
            - :ref:`phenotype<phenotype_schema>`
            - ``get_phenotype``: select a phenotype string from a ptype
            - ``get_ptype``: select the ptype number from a phenotype input
            - :attr:`~.CellMeta.expression_targets`
            - :meth:`~.CellMeta.set_ptype_colors`: Set colors for phenotype to
              mixing matrix.
        """
        return self.__cellmeta

    @cellmeta.setter
    def cellmeta(self, value: CellMeta) -> None:
        if isinstance(value, CellMeta):
            self.__cellmeta = value

    @property
    def metadata(self) -> MetaDat:
        """A collection of properties that mirrors data related to cohort metadata.

        Has the following table attributes:
            - :ref:`clinical<clinical_schema>`
            - :ref:`cohort<cohort_schema>`
            - :ref:`constants<constants_schema>`
            - ``extendedclinical``
            - :ref:`samples<samples_schema>`
            - ``slides``

        The ``extendedclinical`` and ``slides`` tables are not in every database. Reading
        one from a database without it raises ``CasJobsConnectionError``.
        """
        return self.__metadata

    @metadata.setter
    def metadata(self, value: MetaDat) -> None:
        if isinstance(value, MetaDat):
            self.__metadata = value

    @property
    def schema(self) -> WsiSchema:
        """A collection of properties that mirrors data related to cohort schema.

        Has the following table attributes:
            - `wsi_tables`
            - `wsi_procedures`
            - `wsi_functions`

        Has the following methods:
            - :meth:`~.WsiSchema.get_params`
        """
        return self.__schema

    @schema.setter
    def schema(self, value: WsiSchema) -> None:
        if isinstance(value, WsiSchema):
            self.__schema = value

    def _database_setter(self, value: str) -> None:
        """Remove all table properties when switching to a new database."""
        super()._database_setter(value)
        self.cellmeta.database = self.database
        self.metadata.database = self.database
        self.schema.database = self.database
