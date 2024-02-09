"""
class to build the sqlalchemy database mappings
"""

from dataclasses import dataclass
import sqlalchemy
from sqlalchemy.orm import declarative_base
from sqlalchemy.dialects import mssql
import geoalchemy2
from ...scitools import SciBase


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


class LoadDBSession(SciBase):
    """
    This class creates a database model for sqlalchemy by looping through
    all possible tables and defining the datatype of each column. ``Geometry``
    datatypes are defined using a fork of the ``geoalchemy2`` package. Since
    SQL Server is not case senstive for tables and columns, we convert all to
    lower case.

    Args:
        autobuild: logical value on whether or not to autobuild the sqlalchemy
            mappings
    """

    #
    def __init__(self, *args, db, autobuild=True, **kwargs):
        #
        self.database = db
        super().__init__(*args, **kwargs)
        #
        self._primary_keys = self.__get_primary_keys()
        """_primary_keys: dataframe of the primary keys for all tables in the
                database"""
        self._dbcolumns = self.__get_all_columns()
        """_dbcolumns: dataframe of columns and table names in the database"""
        if autobuild:
            self._define_all_tables()
        self._table_name = None
        """__table_name: the current table to work on"""
        self._table_columns = None
        """__table_columns: the current column to work on"""
        self._primary_key = None
        """__primary_key: the primary key of the current table."""

    def _define_all_tables(self):
        """
        Loop for the tables in the schema.
        """
        table_names = self._dbcolumns[SchemaColumnNames.table_name].unique()
        #
        for table_name in table_names:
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
    def __get_primary_keys(self):
        """
        get the primary keys for all tables in the database
        https://stackoverflow.com/questions/3930338/sql-server-get-
            table-primary-key-using-sql-query
        """
        return self.query(
            f"""
            SELECT LOWER(KU.table_name) as {SchemaColumnNames.table_name},
                LOWER(column_name) as {SchemaColumnNames.primary_key}
            FROM INFORMATION_SCHEMA.TABLE_CONSTRAINTS AS TC
                INNER JOIN INFORMATION_SCHEMA.KEY_COLUMN_USAGE AS KU
                    ON TC.CONSTRAINT_TYPE = 'PRIMARY KEY'
                    AND TC.CONSTRAINT_NAME = KU.CONSTRAINT_NAME
            ORDER BY KU.TABLE_NAME,KU.ORDINAL_POSITION
            """
        )

    #
    def __get_all_columns(self):
        """
        Get all the columns from the information schema and the tables they
        belong to.
        """
        return self.query(
            f"""
            SELECT LOWER(TABLE_NAME) as {SchemaColumnNames.table_name},
                LOWER(COLUMN_NAME) as {SchemaColumnNames.column_name},
                DATA_TYPE as {SchemaColumnNames.data_type}
            FROM INFORMATION_SCHEMA.COLUMNS
            """
        )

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
        sqlalchemy_datatypes = [
            "int",
            "float",
            "bigint",
            "smallint",
            "varchar",
            "binary",
            "decimal",
            "datetime",
            "date",
            "varbinary",
        ]
        #
        mssql_datatypes = [
            "bit",
            "real",
            "tinyint",
        ]
        #
        if dtype in sqlalchemy_datatypes:
            return {
                f"{column}": sqlalchemy.Column(
                    getattr(sqlalchemy, dtype.upper()), primary_key=is_key
                )
            }
        #
        if dtype == "geometry":
            return {
                f"{column}": sqlalchemy.Column(
                    geoalchemy2.Geometry(), primary_key=is_key
                )
            }
        #
        if dtype in mssql_datatypes:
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
