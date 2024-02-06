"""class to build the database models"""

from dataclasses import dataclass
import sqlalchemy
import geoalchemy2
from ...scitools import SciBase


@dataclass
class SchemaColumnNames:
    """
    The names for the Schema Columns of interest
    Args:
    """

    column_name = "COLUMN_NAME"
    table_name = "TABLE_NAME"
    primary_key = "PRIMARYKEYCOLUMN"
    data_type = "DATA_TYPE"


class LoadDBSession(SciBase):
    """
    create a database model for sqlalchemy by looping through
    all possible tables
    """

    def __init__(self, *args, auto_build=True, **kwargs):
        #
        super().__init__(*args, **kwargs)
        #
        self.primary_keys = self.__get_primary_keys()
        self.dbcolumns = self.__get_all_columns()
        #
        if auto_build:
            self.define_all_tables()
        #
        self.table_name = None
        self.table_columns = None
        self.primary_key = None

    def define_all_tables(self):
        """
        loops through all tables in the schema
        """
        table_names = self.dbcolumns[SchemaColumnNames.table_name].unique()
        #
        for table_name in table_names:
            #
            try:
                self.define_generic_table(table_name)
            except Exception as e:
                raise ValueError(
                    f"Error building database session for "
                    f"{self.database} on table: {table_name}"
                ) from e

    def define_generic_table(self, table_name):
        """
        defines a single generic table model for sql as an
        attribute of the class
        """
        self.table_name = table_name
        self.table_columns = self.__get_table_columns()
        #
        # don't make an object for a table without any columns
        #
        if len(self.table_columns.index) == 0:
            return
        #
        self.primary_key = self.__get_primary_key()
        class_attrs = self.__define_generic_table_columns()
        #
        setattr(
            self,
            table_name,
            type(
                self.table_name.capitalize(),
                (sqlalchemy.orm.declarative_base(),),
                class_attrs,
            ),
        )

    #
    def __get_primary_keys(self):
        """
        get the primary keys for all tables in the database
        https://stackoverflow.com/questions/3930338/sql-server-get-table-primary-key-using-sql-query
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
        #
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
        """ """
        keys = self.primary_keys.loc[
            self.primary_keys[SchemaColumnNames.table_name] == self.table_name
        ]
        #
        if len(keys.index) == 0:
            return self.table_columns[SchemaColumnNames.column_name].iloc[0]
        return keys[SchemaColumnNames.primary_key].iloc[0]

    #
    def __get_table_columns(self):
        """ """
        return self.dbcolumns[
            self.dbcolumns[SchemaColumnNames.table_name] == self.table_name
        ]

    def __define_generic_table_columns(self):
        """
        define a generic table for the sql schema provided

        Args:
            table_name: the name of the table
            primary_key: the primary key column for the table
            table_columns: a data frame with the column_name and data_type
                columns from the information schema
        """
        #
        class_attrs = {"__tablename__": self.table_name}
        #
        for column in self.table_columns[SchemaColumnNames.column_name]:
            #
            column_data = self.table_columns.loc[
                self.table_columns["COLUMN_NAME"] == column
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
        was not found
        """
        #
        dtype = column_data[SchemaColumnNames.data_type].values[0]
        column = column_data[SchemaColumnNames.column_name].values[0]
        #
        if column == self.primary_key:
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
                    getattr(sqlalchemy.dialects.mssql, dtype.upper()),
                    primary_key=is_key,
                )
            }

        raise ValueError(
            f"Unknown data type for column: {column}"
            f"in table: {self.table_name} -- {dtype}"
        )
