"""
Basic database utilities for setting a wsi access point
"""
import numpy as np
import pandas as pd
from .scitools import sciBase
from .querytools import apQueryUtils

class wsiBase(sciBase, apQueryUtils):
    """
    Class to change/modify things at the wsi/database
    level
    Args:
        use_default_colors: use the mixing matrix from the original astropath 
            publication
        mixing_matrix: use an inputted mixing_matrix (a pandas df: (layer #, hexcolor)).
            superceded by use_default_colors
    """
    def __init__(self, *args, use_default_colors = False, input_mixing_matrix = None, **kwargs):
        super().__init__(*args, **kwargs)
        self.__use_default_colors = use_default_colors
        self.__input_mixing_matrix = input_mixing_matrix

    @property
    def DEFAULT_MIXING_MATRIX(self):
        """
        The default colors applied in the original astropath
        publication.
        """
        mixing_data = [
            [0, '#0000FF'],
            [1, '#7BC043'],
            [2, '#F4E76F'],
            [3, '#EE4035'],
            [4, '#F37736'],
            [5, '#2CBECC'], 
            [6, '#B361B4'], 
            [7, '#000000']]
        return pd.DataFrame(mixing_data, columns = ('layer', 'Color'))

    @property
    def DB_MIXING_MATRIX(self):
        sql = """
            select layer, Color 
            from dbo.MergeConfig 
            where BatchID = (select min(BatchID) from dbo.MergeConfig)
            """
        return self.query(sql)

    @property
    def mixing_matrix(self):
        """
        Takes the hex values from the database and organizes 
        them into a mixing matrix to apply to an image,
        optionally supply a pandas dataframe with a color field and 
        color for each layer.
        """
        #
        if not hasattr(self, '_wsiBase__mixing_matrix'):
            if self.__use_default_colors:
                self.mixing_matrix = self.DEFAULT_MIXING_MATRIX
            elif self.__input_mixing_matrix is not None:
                self.mixing_matrix = self.__input_mixing_matrix
            else:
                self.mixing_matrix = self.DB_MIXING_MATRIX 
        #
        return self.__mixing_matrix

    @mixing_matrix.setter
    def mixing_matrix(self, hexcolors):
        #
        m = np.zeros((len(hexcolors), 3))
        #    
        for n in np.arange(len(hexcolors)):
            c1 = hexcolors['Color'].iloc[n][1:]
            for a in range(3):
                idx = 2*a
                m[n, a] = 16 * int(c1[idx], 16) + int(c1[idx + 1], 16)
        self.__mixing_matrix = (m / 256)

class wsiUpkeep(wsiBase):
    """
    class with methods for generic database upkeep
    protocols such as checking sql function arguments
    """
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

    def list_tables(self):
        """
        list all tables in the database
        """
        sql = f"""
            SELECT *
            FROM information_schema.tables
            order by 3
            """
        #
        return self.query(sql)

    def get_params(self, procedure):
        """
        Gets the input parameters for a stored procedure or 
        function from the data base

        Args:
            procedure: the name of the procedure or function to 
                query (schema.procedure_name)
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

    def list_procedures(self):
        """
        Lists the stored procedures in the database
        
        Args:
            dbname: the name of the wsi database to query from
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

        Args:
            dbname: the name of the wsi database to query from
        """
        sql = """
            select SPECIFIC_NAME, ROUTINE_NAME
            from INFORMATION_SCHEMA.ROUTINES
            where ROUTINE_TYPE = 'FUNCTION'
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
        return self.query(
            self.construct_query(table_name, *args, **kwargs))

