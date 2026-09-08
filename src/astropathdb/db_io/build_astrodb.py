"""
Builds the AstroDB
"""

from collections.abc import Mapping
from dataclasses import dataclass
from types import MappingProxyType
from typing import Union, Optional, Any, Iterable

import geoalchemy2
from pandas import DataFrame
from sidus.shared._constants import MIFDEFCONST
from sidus.tools._colors import _hexcolor_df_to_cmap
import sqlalchemy
from sqlalchemy.orm import declarative_base
from sqlalchemy.dialects import mssql

from .dbconnect import SciBase
from ..logging.exceptions import (
    DatabaseNotValidError,
    InvalidPhenotypeFilterError,
)
from ..shared._geoalchemy2_patch import (
    select_dialect_admin,
    select_dialect_types,
)
from ..shared._constants import SQLTYPECONST, APDBTCONST, APDBWSICONST
from ..shared._docs import _docstring
from .sql import SQL

geoalchemy2.admin.select_dialect = select_dialect_admin
geoalchemy2.types.select_dialect = select_dialect_types


@dataclass
class SchemaColumnNames:
    """
    This class defines the output table names from the information
    schema used when building the sqlalchemy database mappings.

    Args:
        column_name: the string the ``column_name`` from the
            database information schema will be renamed to.
        table_name: the string the ``table_name`` from the
            database information schema will be renamed to.
        primary_key: the string the ``primary_key`` from the
            database information schema will be renamed to.
        data_type: the string the ``data_type`` from the
            database information schema will be renamed to.
    """

    column_name = "COLUMN_NAME"
    table_name = "TABLE_NAME"
    primary_key = "PRIMARYKEYCOLUMN"
    data_type = "DATA_TYPE"
    max_len = "MAX_LEN"
    num_prec = "NUM_PREC"


@_docstring.interpd
class LoadDBSession(SciBase):
    """
    This class creates a database model for sqlalchemy by looping through
    all possible tables and defining the datatype of each column. ``Geometry``
    datatypes are defined using a fork of the ``geoalchemy2`` package. Since
    SQL Server is not case senstive for tables and columns, we convert all to
    lower case.

    Args:
        %(SciBase:args)s
        db: database to map
        **kwargs: Keyword arguments for :class:`.SciBase`.
    """

    def __init__(self, *args, db, **kwargs):
        #
        kwargs["database"] = db
        super().__init__(*args, **kwargs)
        #
        datas = self.__get_columns_and_primary_keys()
        self._dbcolumns = datas[0]
        """dataframe of columns and table names in the database"""
        self._primary_keys = datas[1]
        """dataframe of the primary keys for all tables in the database"""
        self.table_names = self._dbcolumns[
            SchemaColumnNames.table_name
        ].unique()
        """table names for the current database"""
        self._define_all_tables()
        self._table_name = None
        """the current table to work on"""
        self._table_columns = None
        """the current column to work on"""
        self._primary_key = None
        """the primary key of the current table."""

    def _define_all_tables(self):
        """
        Loop for the tables in the schema.
        """
        #
        for table_name in self.table_names:
            self._define_generic_table(table_name)

    def _define_generic_table(self, table_name):
        """
        Defines a single generic table model for sql as an
        attribute of the class.

        Args:
            table_name: the table name to create a model for.
        """
        self._table_name = table_name
        self._table_columns = self.__get_table_columns()
        #
        # don't make an object for a table without any columns
        #
        if len(self._table_columns.index) == 0:
            return
        #
        self._primary_key = self.__get_primary_key()
        class_attrs = self.__define_generic_table_columns()
        #
        setattr(
            self,
            table_name,
            type(
                self._table_name.capitalize(),
                (declarative_base(),),
                class_attrs,
            ),
        )

    #
    def __get_columns_and_primary_keys(self):
        """
        get the primary keys for all tables in the database
        https://stackoverflow.com/questions/3930338/sql-server-get-
        table-primary-key-using-sql-query
        """
        return self.query(f"""
            SELECT LOWER(TABLE_NAME) as {SchemaColumnNames.table_name},
                LOWER(COLUMN_NAME) as {SchemaColumnNames.column_name},
                DATA_TYPE as {SchemaColumnNames.data_type},
                CHARACTER_MAXIMUM_LENGTH as {SchemaColumnNames.max_len},
                NUMERIC_PRECISION as {SchemaColumnNames.num_prec}
            FROM INFORMATION_SCHEMA.COLUMNS
            WHERE TABLE_SCHEMA = 'dbo';
            SELECT LOWER(KU.table_name) as {SchemaColumnNames.table_name},
                LOWER(column_name) as {SchemaColumnNames.primary_key}
            FROM INFORMATION_SCHEMA.TABLE_CONSTRAINTS AS TC
                INNER JOIN INFORMATION_SCHEMA.KEY_COLUMN_USAGE AS KU
                    ON TC.CONSTRAINT_TYPE = 'PRIMARY KEY'
                    AND TC.CONSTRAINT_NAME = KU.CONSTRAINT_NAME
                    AND TC.CONSTRAINT_SCHEMA = 'dbo'
            ORDER BY KU.TABLE_NAME,KU.ORDINAL_POSITION;
            """)

    #
    def __get_primary_key(self):
        """
        get the primary key of a table (defined by `self._table_name`). If no
        keys are present we use the first column, if multiple keys are
        present we use the first one.
        """
        keys = self._primary_keys.loc[
            self._primary_keys[SchemaColumnNames.table_name] == self._table_name
        ]
        #
        if len(keys.index) == 0:
            return self._table_columns[SchemaColumnNames.column_name].iloc[0]
        return keys[SchemaColumnNames.primary_key].iloc[0]

    #
    def __get_table_columns(self):
        """
        subset the table columns for a `self._table_name`.
        """
        return self._dbcolumns[
            self._dbcolumns[SchemaColumnNames.table_name] == self._table_name
        ]

    def __define_generic_table_columns(self):
        """
        define all columns for the `self._table_name`.
        """
        #
        class_attrs = {"__tablename__": self._table_name}
        #
        for column in self._table_columns[SchemaColumnNames.column_name]:
            #
            column_data = self._table_columns.loc[
                self._table_columns["COLUMN_NAME"] == column
            ]
            #
            class_attrs.update(self.__define_generic_column(column_data))
            #
        #
        return class_attrs
        #

    #
    def __define_generic_column(self, column_data, is_key=False):
        """
        define a generic sql column, returns an error if data type
        was not found.
        """
        #
        dtype = column_data[SchemaColumnNames.data_type].values[0]
        column = column_data[SchemaColumnNames.column_name].values[0]
        #
        if column == self._primary_key:
            is_key = True
        #
        if dtype in SQLTYPECONST.SQLALCHEMY:
            return {
                f"{column}": sqlalchemy.Column(
                    getattr(sqlalchemy, dtype.upper()), primary_key=is_key
                )
            }
        #
        if dtype == SQLTYPECONST.GEOMETERY:
            return {
                f"{column}": sqlalchemy.Column(
                    geoalchemy2.Geometry(), primary_key=is_key
                )
            }
        #
        if dtype in SQLTYPECONST.MSSQL:
            return {
                f"{column}": sqlalchemy.Column(
                    getattr(mssql, dtype.upper()),
                    primary_key=is_key,
                )
            }

        raise ValueError(
            f"Unknown data type for column: {column}"
            f"in table: {self._table_name} -- {dtype}"
        )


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
    def _callable_mask(self) -> list:
        """True for each expression target that carries a positivity call"""
        valid = (
            set(self.exprmarkers["target"])
            | set(self.phenotype["phenotype"])
        )
        return [t in valid for t in self.expression_targets]

    @property
    def callable_targets(self) -> list:
        """
        Expression targets that carry a positivity call.

        Excludes stained channels absent from both exprmarkers and
        phenotype, such as segmentation or reference channels.
        """
        return [t for t, ok in zip(self.expression_targets, self._callable_mask) if ok]

    @property
    def callable_columns(self) -> list:
        """Intensity columns matching callable_targets, in the same order."""
        return [c for c, ok in zip(self.expression_columns, self._callable_mask) if ok]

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
        ptypes = (
            self.phenotype.set_index(APDBTCONST.PHENOTYPE)
            .loc[phenotype]
            .ptype.tolist()
        )
        return (
            [int(ptype) for ptype in ptypes]
            if isinstance(ptypes, list)
            else int(ptypes)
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
            - `wsi_tables`
            - `wsi_procedures`
            - `wsi_functions`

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


@_docstring.interpd
class AstroDB(WsiMirror, SQL):
    """
    This is the base class for connecting to the AstroPath databases.

    The class builds unique connections to the database in a few ways.
    First, we use the ``credentials`` arguments defined in :class:`.AstroDB`
    to login into the ``SciServer``. Next,
    :ref:`sqlalchemy<sqlalchemy:index_toplevel>` is used to create an
    Object Relational Mapping (ORM), storing the ORMs as attributes in the
    class instance. Finally smaller utility tables and views are defined
    as properties within the class for easy referencing downstream and
    *context* specific caching.

    As described in the :ref:`introduction_doc`, each project in *AstroPath*
    is typicaly contained in a separate database *context*. The ORMs for
    each database *context* accessed (or loaded) are added as
    attributes to the class instance, with the same name as the *context*.
    For example, for the 'wsi01' and 'wsi02' *contexts* the ORM can be
    accessed with ``AstroDB.wsi01`` and ``AstroDB.wsi02``, respecitively.
    Importantly, the only *context* attribute filled on class initialization
    is the one for the input :attr:`~.AstroDB.database` value. Other ORM
    attributes can be filled by changing the :attr:`~.AstroDB.database` to a
    new *context* or by using :meth:`~.AstroDB.load_db_session` (which will
    keep the current :attr:`~.AstroDB.database` value). Using the *context*
    specific attributes we can access multiple databases at once
    after the mappings have been generated to query across projects.

    The *context* specific properties noted above, populate with data from
    the current :attr:`~.AstroDB.database` when called and clear out when
    the :attr:`~.AstroDB.database` is changed. This allows us to cache some
    data from the current active database in memory for things like a list
    of the tables in the database or the markers targeted by a panel. See the
    properties :attr:`~.AstroDB.cellmeta`, :attr:`~.AstroDB.metadata`, and
    :attr:`~.AstroDB.schema` below for details on what is stored in the
    properties.

    Args:
        %(WsiMirror:args)s
        **kwargs: Keyword arguments for :class:`.SciBase`.

    .. seealso::

        :ref:`connecting_with_astrodb_example`,
        :ref:`query_with_raw_sql_example`,
        :ref:`query_with_sqlalchemy_example`
    """

    wsi_dbs_metadata: dict = APDBWSICONST.WSI_DATABASES
    """
    A dictionary with primary keys denoting the available astropath databases.

    Each database contains a subsequent mappping for related metadata.

    :attr:`~.AstroDB.wsi_dbs_metadata` keys:
      - tissue: The cancer tissue type.
      - cohort: A unique number denoting a set of patients.
      - machine: The microscope that was used to image the slides.
      - method: The method for staining, denoted as 'Manual' or 'Automated'.
      - panel: A descriptive string denoting the antibody-fluor pairings,
        each panel is given a unique string.
      - stainconfig: A number denoting a combination of machine, method, and
        panel.
      - xlevel: The numeric cut level from the block that was used for each
        slide.
    """

    def __init__(self, *args, **kwargs):
        #
        super().__init__(*args, **kwargs)
        #
        if "db_connection" not in kwargs:
            self._create_db_attr(*args, **kwargs)
        #
        self.load_db_session(db=self.database)

    def _database_setter(self, value):
        """
        Switch to a new database, attribute set for ``wsiXX``
        """
        super()._database_setter(value)
        self.load_db_session(db=self.database)

    def load_db_session(
        self, db: Optional[str] = None, reload: Optional[bool] = False, **kwargs
    ) -> None:
        """
        Create an ORM mapping of ``db`` and store as a named attribute.

        The ORM attribute will be named by the ``db`` specified.

        Only generates the ORM attribute if it did not previously
        exist. Will default to the active :attr:`~.AstroDB.database`
        if no ``db`` is provided.

        Args:
            db: The database to load a new session for (Defaults to the
                :attr:`~.AstroDB.database` attribute value).
            reload: Reload the ORM, useful if the database changes
                during analysis.
        """
        if not hasattr(self, f"{db}") or reload:
            self._create_db_attr(db=db, **kwargs)

    def _create_db_attr(self, *args, db: Optional[str] = None, **kwargs):
        """
        Private method for an ORM mapping of ``db``, accepting positional args.

        The ORM attribute will be named by the ``db`` specified.

        Only generates the ORM attribute if it did not previously
        exist. Will default to the active :attr:`~.AstroDB.database`
        if no ``db`` is provided.

        Args:
            db: The database to load a new session for (Defaults to the
                :attr:`~.AstroDB.database` attribute value).
        """
        if db is None:
            db = self.database
        #
        self._check_valid_database(db)
        #
        setattr(
            self,
            db,
            LoadDBSession(
                *args, db=db, db_connection=self._casjobs_urllib3_pool, **kwargs
            ),
        )

    @staticmethod
    def _check_valid_database(database: str) -> None:
        """
        Check if the database *context* has been defined for the package.

        Args:
            database: the database to check
        """
        #
        if database not in APDBWSICONST.WSI_DATABASES:
            raise DatabaseNotValidError(database)

    def update_ptype_filter(
        self, ptype: Mapping[str, Any] = MappingProxyType({})
    ) -> dict:
        """
        Updates the ``ptype_filter`` to allow for ``phenotype`` key.

        Args:
            ptype: A mapping for a filter generated by
                :func:`~._create_dynamic_filter` which will be applied
                by :meth:`~.AstroDB.add_sql_filters`. Values to filter
                can either be supplied to the 'ptype' or 'phenotype' key,
                do not add both. The code will perform the appropriate 'ptype'
                lookup if a 'phenotype' is supplied.

        .. seealso::
            :ref:`phenotype_schema`:
                - A description of the 'ptype' and 'phenotype' keys.
            :func:`~._create_dynamic_filter`:
                - For a description of the filters.
            :meth:`~.AstroDB.add_sql_filters`
                - For a description of how the filters are added to the
                  :meth:`~.AstroDB.select` statements when using a
                  mappings.
        """
        if isinstance(ptype, (MappingProxyType, dict)):
            ptype = dict(ptype)
        elif isinstance(ptype, str) or (
            isinstance(ptype, list) and isinstance(ptype[0], str)
        ):
            ptype = {"phenotype": ptype}
        else:
            ptype = {"val": ptype}
        #
        if "phenotype" in ptype:
            if "val" in ptype or "ptype" in ptype:
                raise InvalidPhenotypeFilterError(
                    ptype_filter=ptype,
                    database=self.database,
                )
            #
            ptype["val"] = self.cellmeta.get_ptype(ptype["phenotype"])
            #
        #
        if "ptype" not in ptype:
            ptype.setdefault("val", "*")
        #
        return ptype

    def update_exprphenotype_filter(
        self, exprphenotype: Mapping[str, Any] = MappingProxyType({})
    ) -> dict:
        """
        Updates the ``ptype_filter`` to allow for ``phenotype`` key.

        Args:
            exprphenotype: A mapping for a filter generated by
                :func:`~._create_dynamic_filter` which will be applied
                by :meth:`~.AstroDB.add_sql_filters`. Values to filter
                can either be supplied to the 'exprphenotype' or
                'phenotype' key, do not add both. The code will
                perform the appropriate 'exprphenotype' bit value
                lookup if a 'phenotype' is supplied.

        .. seealso::
            :ref:`exprmarkers_schema`:
                - A description of the 'exprphenotype' and 'phenotype' keys.
            :func:`~._create_dynamic_filter`:
                - For a description of the filters.
            :meth:`~.AstroDB.add_sql_filters`
                - For a description of how the filters are added to the
                  :meth:`~.AstroDB.select` statements when using a
                  mappings.
        """
        if isinstance(exprphenotype, (MappingProxyType, dict)):
            exprphenotype = dict(exprphenotype)
        elif isinstance(exprphenotype, str) or (
            isinstance(exprphenotype, list)
            and isinstance(exprphenotype[0], str)
        ):
            exprphenotype = {"phenotype": exprphenotype}
        else:
            exprphenotype = {"val": exprphenotype}
        #
        if "phenotype" in exprphenotype:
            if "val" in exprphenotype or "ptype" in exprphenotype:
                raise InvalidPhenotypeFilterError(
                    ptype_filter=exprphenotype,
                    database=self.database,
                )
            #
            exprphenotype["val"] = int(
                self.cellmeta.get_exprphenotype(exprphenotype["phenotype"])
            )
            #
        #
        if "exprphenotype" not in exprphenotype:
            exprphenotype.setdefault("val", "*")
        #
        return exprphenotype

    def update_filter_dict(self, **filters):
        """
        Group update on some defaults on specific filters.

        .. seealso::
            :meth:`~.AstroDB.update_exprphenotype_filter` and
            :meth:`~.AstroDB.update_ptype_filter`
        """
        if filters.get("ptype"):
            filters["ptype"] = self.update_ptype_filter(filters["ptype"])
        #
        if filters.get("exprphenotype"):
            filters["exprphenotype"] = self.update_exprphenotype_filter(
                filters["exprphenotype"]
            )
        for filter_key, filter_values in filters.items():
            if "dist" in filter_key:
                filters[filter_key] = self._default_between(
                    filter_key, filter_values
                )
        return filters
