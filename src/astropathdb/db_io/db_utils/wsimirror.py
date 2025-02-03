"""
Basic database utilities for setting a wsi access point
"""

from collections.abc import Mapping
from typing import Any, Union, Iterable

from pandas import DataFrame

from sidus.shared._constants import MIFDEFCONST
from sidus.tools._utils import _hexcolor_df_to_cmap

from .dbconnect import SciBase
from ...shared._constants import APDBTCONST
from ...shared._docs import _docstring


@_docstring.interpd
class WsiMirrorBase(SciBase):
    """
    Base class to mirror the database tables as properties.

    This is used to build the :class:`.CellMeta`, :class:`.MetaDat`, and the
    :class:`.WsiSchema`. These are in turn added as properties of the same
    name to :class:`.AstroDB`.

    Args:
        %(SciBase:args)s
        **kwargs: Keyword arguments for :class:`.SciBase`.
    """

    mirror_name = None
    mirrored_tables = None

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.__slots__ = self.mirrored_tables
        for attribute in self.__slots__:
            setattr(self, attribute, None)

    def _database_setter(self, value):
        super()._database_setter(value)
        for attribute in self.__slots__:
            setattr(self, attribute, None)

    def __getattribute__(self, name):
        #
        if (
            object.__getattribute__(self, name) is None
            and name in self.mirrored_tables
        ):
            setattr(self, name, self._get_sql_table(name))
        return object.__getattribute__(self, name)


@_docstring.interpd
class CellMeta(WsiMirrorBase):
    """
    Mirrors the database tables with cell type metadata information,
    allowing reference to them as class properties.

    Args:
        %(SciBase:args)s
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
    def mixing_matrix(self):
        """
        A ``layerx3`` matrix for converting images to rgb.

        By default the mixing matrix in the
        ref:`mergeconfig<mergeconfig_schema>` table will be used. The matrix
        can be changed by passing either 'default' or a mapping of
        ``{layer: hex color}`` to the property. If input ``mixing_matrix``
        is set to 'default', it will use the mixing matrix for the
        foundational AstroPath paper published in *Science, 2021*. If a
        mapping for a matrix is supplied the ``mixing_matrix``, that mapping
        will be applied to the :ref:`mergeconfig<mergeconfig_schema>` table
        stored in the :attr:`~.WsiMirror.cellmeta` property and used for
        visualization.

        Note:
            The mixing matrix will default back to the database mixing matrix
            if the :attr:`~.SciBase.database` is updated.
        """
        hexcolors_df = self.mergeconfig[
            self.mergeconfig[APDBTCONST.BATCHID]
            == self.mergeconfig[APDBTCONST.BATCHID].min()
        ]
        #
        return _hexcolor_df_to_cmap(hexcolors_df)

    @mixing_matrix.setter
    def mixing_matrix(self, value: Union[str, Mapping[str, Any]]):
        #
        if value is None:
            setattr(self, "mergeconfig", None)
            self.set_ptype_colors()
            return
        #
        if isinstance(value, str) and value == "default":
            value = MIFDEFCONST.MIXING_MATRIX
        #
        self.mergeconfig[APDBTCONST.COLOR] = self.mergeconfig[
            APDBTCONST.LAYER
        ].map(value)
        #
        self.set_ptype_colors()

    def set_ptype_colors(self):
        """
        Set the ptype colors to the mixing matrix colors
        """
        filtered_config = self._filtered_mergeconfig
        filtered_config["phenotype"] = filtered_config["target"]
        filtered_config.loc[
            filtered_config["imageqa"] == "Tumor", "phenotype"
        ] = "Tumor"
        filtered_config.loc[
            filtered_config["phenotype"] == "DNA", "phenotype"
        ] = "Other"
        cmap = self.phenotype["phenotype"].map(
            filtered_config.set_index("phenotype")["color"]
        )
        self.phenotype["color"] = cmap.fillna(self.phenotype["color"].str[:-2])
        self.phenotype["color"] = self.phenotype["color"] + "FF"

    @property
    def expression_columns(self) -> list:
        """
        Get the target expression column names from mergeconfig for celltag.
        """
        filtered_mergeconfig = self._filtered_mergeconfig
        is_numeric = filtered_mergeconfig["opal"].str.isdecimal()
        filtered_mergeconfig = filtered_mergeconfig[is_numeric]

        def merge_and_clean(compartment, opal):
            merged = f"c{compartment}{opal}"
            cleaned = "".join(e for e in merged if e.isalnum())
            return cleaned.lower()

        return filtered_mergeconfig.apply(
            lambda row: merge_and_clean(row["compartment"], row["opal"]), axis=1
        ).tolist()

    @property
    def expression_targets(self) -> list:
        """
        Get the target expression column names from mergeconfig for celltag.
        """
        filtered_mergeconfig = self._filtered_mergeconfig
        is_numeric = filtered_mergeconfig["opal"].str.isdecimal()
        filtered_mergeconfig = filtered_mergeconfig[is_numeric]

        def merge_and_clean(target, image_qa):
            if image_qa == "Tumor":
                return image_qa
            return target

        return filtered_mergeconfig.apply(
            lambda row: merge_and_clean(row["target"], row["imageqa"]), axis=1
        ).tolist()

    @property
    def _filtered_mergeconfig(self) -> DataFrame:
        return self.mergeconfig[
            (
                self.mergeconfig[APDBTCONST.BATCHID]
                == self.mergeconfig[APDBTCONST.BATCHID].min()
            )
            & (self.mergeconfig["opal"] != "AF")
            # & (self.mergeconfig["opal"] != "DAPI")
        ].copy()

    def get_phenotype(self, ptype: Union[int, Iterable]) -> Union[str, list]:
        """
        Select the phenotype string from ptype.

        Args:
            ptype: A ptype or list of ptypes.
        """
        if isinstance(ptype, str):
            raise TypeError(
                " ".join(
                    (
                        f"ptype should be int or iterable not {type(ptype)}",
                        "you may need ``get_ptype``",
                    )
                )
            )
        if isinstance(ptype, int):
            return (
                self.phenotype.set_index(APDBTCONST.PTYPE).loc[ptype].phenotype
            )
        ptype = list(ptype)
        return (
            self.phenotype.set_index(APDBTCONST.PTYPE)
            .loc[ptype]
            .phenotype.tolist()
        )

    def get_ptype(self, phenotype: Union[str, Iterable]) -> Union[int, list]:
        """
        Select the ptype number from phenotype input.

        Args:
            phenotype: A phenotype or list of phenotypes
        """
        if isinstance(phenotype, int):
            raise TypeError(
                " ".join(
                    (
                        "phenotype should be str or iterable not",
                        f"{type(phenotype)} you may need ``get_phenotype``",
                    )
                )
            )
        if not isinstance(phenotype, str) and isinstance(phenotype, Iterable):
            phenotype = list(phenotype)
        return (
            self.phenotype.set_index(APDBTCONST.PHENOTYPE)
            .loc[phenotype]
            .ptype.tolist()
        )

    def get_exprphenotype(
        self, phenotype: Union[str, Iterable]
    ) -> Union[int, list]:
        """
        Select the ptype number from phenotype input.

        Args:
            phenotype: A phenotype or list of phenotypes
        """
        if isinstance(phenotype, int):
            raise TypeError(
                " ".join(
                    (
                        "phenotype should be str or iterable not",
                        str(type(phenotype)),
                    )
                )
            )
        if not isinstance(phenotype, str) and isinstance(phenotype, Iterable):
            phenotype = list(phenotype)
        return (
            self.exprmarkers.set_index(APDBTCONST.TARGET)
            .loc[phenotype]
            .val.sum()
        )


@_docstring.interpd
class MetaDat(WsiMirrorBase):
    """
    Mirrors the database tables with metadata information.

    This allows some tables to be referenced as class properties.

    Args:
        %(SciBase:args)s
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
    """
    References general upkeeping things about the databases, allowing
    reference to them as class properties.

    Args:
        %(SciBase:args)s
        **kwargs: Keyword arguments for :class:`.SciBase`.
    """

    mirror_name = "WsiSchema"
    mirrored_tables = (
        "wsi_tables",
        "wsi_procedures",
        "wsi_functions",
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.__slots__ = self.mirrored_tables
        for attribute in self.__slots__:
            setattr(self, attribute, None)

    def _database_setter(self, value):
        super()._database_setter(value)
        for attribute in self.__slots__:
            setattr(self, attribute, None)

    def __getattribute__(self, name):
        #
        if (
            object.__getattribute__(self, name) is None
            and name in self.mirrored_tables
        ):
            method_name = name.replace("wsi", "list")
            setattr(self, name, getattr(self, f"_{method_name}")())
        return object.__getattribute__(self, name)

    def _list_tables(self):
        """
        list all tables in the current database and return as a dataframe
        """
        sql = """
            SELECT *
            FROM INFORMATION_SCHEMA.TABLES
            ORDER by 3
            """
        #
        return self.query(sql)

    def _list_procedures(self):
        """
        Lists the stored procedures in the current database and return as a
        dataframe
        """
        sql = """
            SELECT SPECIFIC_NAME, ROUTINE_NAME
            FROM INFORMATION_SCHEMA.ROUTINES
            WHERE ROUTINE_TYPE = 'PROCEDURE'
            """
        #
        return self.query(sql)

    def _list_functions(self):
        """
        Lists the stored functions in the current database and return as a
        dataframe
        """
        sql = """
            SELECT SPECIFIC_NAME, ROUTINE_NAME
            FROM INFORMATION_SCHEMA.ROUTINES
            WHERE ROUTINE_TYPE = 'FUNCTION'
            """
        #
        return self.query(sql)

    def get_params(self, procedure):
        """
        Gets the input parameters for a stored procedure or
        function from the data base.

        Args:
            procedure: the procedure to get the parameters for
        """
        sql = f"""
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
        return self.query(sql)


@_docstring.interpd
class WsiMirror(SciBase):
    """
    Class to mirrors tables utility tables from the database and allow caching.

    Args:
        %(SciBase:args)s
        **kwargs: Keyword arguments for :class:`.SciBase`.
    """

    def __init__(self, *args, **kwargs):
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
            - ``get_phenotype``: select a phenotype string from a ptype
            - ``get_ptype``: select the ptype number from a phenotype input
            - :attr:`~.CellMeta.expression_targets`
            - :meth:`~.CellMeta.set_ptype_colors`: Set colors for phenotype to
              mixing matrix.
        """
        return self.__cellmeta

    @cellmeta.setter
    def cellmeta(self, value):
        if isinstance(value, CellMeta):
            self.__cellmeta = value

    @property
    def metadata(self) -> MetaDat:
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
        return self.__metadata

    @metadata.setter
    def metadata(self, value):
        if isinstance(value, MetaDat):
            self.__metadata = value

    @property
    def schema(self) -> WsiSchema:
        """
        A collection of properties that mirrors data related to cohort schema.

        Has the following table attributes:
            - :attr:`~.WsiSchema.wsi_tables`
            - :attr:`~.WsiSchema.wsi_procedures`
            - :attr:`~.WsiSchema.wsi_functions`

        Has the following methods:
            - :meth:`~.WsiSchema.get_params`
        """
        return self.__schema

    @schema.setter
    def schema(self, value):
        if isinstance(value, WsiSchema):
            self.__schema = value

    def _database_setter(self, value) -> None:
        """
        remove all table properties when switching to a new database
        """
        super()._database_setter(value)
        self.cellmeta.database = value
        self.metadata.database = value
        self.schema.database = value
