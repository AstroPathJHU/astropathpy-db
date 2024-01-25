"""
Basic database utilities for setting a wsi access point
"""
from .scitools import SciBase
from .querytools import APQueryUtils


class WsiBase(SciBase, APQueryUtils):
    """
    Class to change/modify things at the wsi/database
    with methods for generic database upkeep
    protocols such as checking sql function arguments
    """

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.__wsi_tables = None
        self.__wsi_procedures = None
        self.__wsi_functions = None

    # @SciBase.database.setter
    # def database(self, value):
    #    self.database_setter(value)

    def database_setter(self, value):
        """
        remove all table properties when
        switching to a new database
        """
        super().database_setter(value)
        self.clear_class_attr("WsiBase")

    @property
    def wsi_tables(self):
        "a dataframe of tables in the database"
        self.init_wsibase_table("tables")
        return self.__wsi_tables

    @property
    def wsi_procedures(self):
        "a dataframe of procedures in the database"
        self.init_wsibase_table("procedures")
        return self.__wsi_procedures

    @property
    def wsi_functions(self):
        "a dataframe of functions in the database"
        self.init_wsibase_table("functions")
        return self.__wsi_functions

    def checkattr(self, cl, attr):
        """
        check if an attribute is none, returns logical
        value. True if not None and False if None

        Args:
            cl: the class for the attribute
            attr: the attribute
        """
        return getattr(self, f"_{cl}__{attr}") is not None

    def setattr_byname(self, cl, attr, value):
        """
        set an attribute using its full name

        Args:
            cl: the class for the attribute
            attr: the attribute
            value: value to set the attribute to
        """
        setattr(self, f"_{cl}__{attr}", value)

    def init_wsibase_table(self, table):
        """
        initialize a table property if
        it is empty

        Args:
            table: the name of the table/property
        """
        if not self.checkattr("WsiBase", f"wsi_{table}"):
            self.set_wsibase_table(table)

    def set_wsibase_table(self, table):
        """
        set a table property

        Args:
            table: the name of the table/property
        """
        setattr(self, f"_WsiBase__wsi_{table}", getattr(self, f"list_{table}")())

    def clear_class_attr(self, classname):
        """
        clear all attributes associated with a
        particular class
        """
        matching = [s for s in dir(self) if classname in s]
        for match in matching:
            if getattr(self, match) is not None:
                setattr(self, match, None)
            # delattr(self, match)

    def list_tables(self):
        """
        list all tables in the database
        """
        sql = """
            SELECT *
            FROM information_schema.tables
            order by 3
            """
        #
        return self.query(sql)

    def list_procedures(self):
        """
        Lists the stored procedures in the database
        """
        sql = """
            select SPECIFIC_NAME, ROUTINE_NAME
            from INFORMATION_SCHEMA.ROUTINES
            where ROUTINE_TYPE = 'PROCEDURE'
            """
        #
        return self.query(sql)

    def list_functions(self):
        """
        Lists the stored functions in the database
        """
        sql = """
            select SPECIFIC_NAME, ROUTINE_NAME
            from INFORMATION_SCHEMA.ROUTINES
            where ROUTINE_TYPE = 'FUNCTION'
            """
        #
        return self.query(sql)

    def get_params(self, procedure):
        """
        Gets the input parameters for a stored procedure or
        function from the data base
        """
        sql = f"""
            select  
            'Parameter_name' = name,  
            'Type' = type_name(user_type_id),  
            'Length' = max_length,  
            'Prec' = case when type_name(system_type_id) = 'uniqueidentifier' 
                then precision  
                else OdbcPrec(system_type_id, max_length, precision) end,  
            'Scale' = OdbcScale(system_type_id, scale),  
            'Param_order' = parameter_id,  
            'Collation' = convert(sysname, 
                case when system_type_id in (35, 99, 167, 175, 231, 239)  
                then ServerProperty('collation') end)  
            from sys.parameters where object_id = object_id('{procedure}')
            """
        #
        return self.query(sql)

    def get_sql_table(self, table_name, *args, **kwargs):
        """
        Selects a specified table from a database, optionally selecting
        only the topn rows or a specified set of columns

        Args:
            table_name: the name of the table to pull
            top_n: number of top lines to gather
            col_names: optional comma separated list of columns to include
        """
        #
        return self.query(self.construct_query(table_name, *args, **kwargs))


class WsiMirrorTools(WsiBase):
    """
    class to mirror the database tables as
    properties. We can get subsets of the
    table using the set_table method.
    """

    # @staticmethod
    # def attr_name(cl, table):
    #    "build the attribute name"
    #    return f"_{cl}__{table}"

    def init_table(self, cl, table):
        """
        initialize a table property if
        it does not exist

        Args:
            table: the name of the table/property
        """
        if self.checkattr(cl, table):
            self.set_table(cl, table)

    def set_table(self, cl, table):
        """
        set a table property

        Args:
            table: the name of the table/property
        """
        self.setattr_byname(cl, table, self.get_sql_table(table))
        #

    def subset_table(self, cl, table, *args, **kwargs):
        """
        subset a table property with provided args

        Args:
            table: the name of the table/property
            *args: the filter criteria added without clauses
            **kwargs: the key word args for get_sql_table
        """
        self.setattr_byname(cl, table, self.get_sql_table(table, *args, **kwargs))
