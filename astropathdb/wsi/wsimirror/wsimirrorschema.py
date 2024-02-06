"""
References general upkeeping things about the databases including what 
tables, functions, and/or procedures exist.
"""
from .wsitools import WsiMirrorBase


class WsiMirrorSchema(WsiMirrorBase):
    """
    References general upkeeping things about the databases, allowing
    reference to them as class properties.
    """

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.__wsi_tables = None
        self.__wsi_procedures = None
        self.__wsi_functions = None

    @property
    def wsi_tables(self):
        """
        a dataframe of tables in the database
        """
        self.__init_wsibase_table("tables")
        return self.__wsi_tables

    @property
    def wsi_procedures(self):
        """
        a dataframe of procedures in the database
        """
        self.__init_wsibase_table("procedures")
        return self.__wsi_procedures

    @property
    def wsi_functions(self):
        """
        a dataframe of functions in the database
        """
        self.__init_wsibase_table("functions")
        return self.__wsi_functions

    def database_setter(self, value):
        """
        remove all table properties when
        switching to a new database
        """
        super().database_setter(value)
        self.clear_class_attr(WsiMirrorSchema)

    def __init_wsibase_table(self, table_type):
        """
        initialize a table property if
        it is empty

        Args:
            table_type: 'table', 'procedures', or 'functions' to get the table
            for
        """
        if self.attr_isnone(WsiMirrorSchema, f"wsi_{table_type}"):
            self.__set_wsibase_table(table_type)

    def __set_wsibase_table(self, table):
        """
        set a table property

        Args:
            table_type: 'table', 'procedures', or 'functions' to get the table
            for
        """
        self.setattr_byname(
            WsiMirrorSchema, f"wsi_{table}", getattr(self, f"list_{table}")()
        )

    def list_tables(self):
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

    def list_procedures(self):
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

    def list_functions(self):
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
        function from the data base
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
