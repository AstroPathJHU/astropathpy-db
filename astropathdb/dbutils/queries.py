"""
basic database queries
"""

import SciServer.CasJobs as cj
from .scitools import sciBase

class queriesBase(sciBase):
    """
    class with basic database queries, inherits from sciBase
    
    Args:
        outliers: comma separated list of outlier sampleids to 
                    exclude from analysis. (default: '*' -- includes all samples)
        tmax: the minimum tumor area on the sample required for a sample
            to be included in mm2. (default: '*' -- includes all samples)
        alternateid: some cohorts have an alternate ID column that can
            be filtered on. Should test on a case by case basis. 
            (default: 0 -- includes all samples)
    """
    def __init__(self, *args, outliers = '*', tmax = '*', alternateid = '*', **kwargs):
        super().__init__(*args)
        self.outliers = outliers
        self.tmax = tmax
        self.alternateid = alternateid
        
    @property
    def samples(self):
        """
        string of samples in a comma separated string, used for database
        queries. This is an SQL method for passing a pseudo table as an 
        argument.
        """
        if not hasattr(self, '_queriesBase__samples'):
            self.__samples = self.getsamplestring()
        return self.__samples
    
    @samples.setter
    def samples(self, value):
        """
        edit the samples string using a list of 'attribute', 'value' pairs
        """
        #
        for v in range(0, len(value), 2):
            setattr(self, value[v], value[v+1])
        #
        self.__samples = self.getsamplestring()

    def getsamplestring(self):
        """
        Returns a string of samples to use as input to different functions 
        and queries in the form of a comma separated list. This is a common
        SQL method for passing a pseudo table as an argument. Uses the SQL 
        function dbo.fGetSampSubset

        Args:
            outliers: comma separated list of outlier sampleids to 
                exclude from analysis. (default: '*' -- includes all samples)
            tmax: the minimum tumor area on the sample required for a sample
                to be included in mm2. (default: '*' -- includes all samples)
            alternateid: some cohorts have an alternate ID column that can
                be filtered on. Should test on a case by case basis. 
                (default: 0 -- includes all samples)
        """

        dbquerystring = """
        select * from dbo.fGetSampSubset({0}, {1}, {2})
        """.format(self.dbstring(self.outliers), self.dbstring(self.tmax),
                    self.dbstring(self.alternateid))
        samples = self.query(dbquerystring)
        #
        return(samples)

    def gettable(self, tablename, topn = None, colnames = None):
        """
        Selects a specified table from a database, optionally selecting
        only the topn rows or a specified set of columns
        
        Args:
            tablename: the name of the table to pull
            topn: number of top lines to gather
            colnames: optional comma separated list of columns to include
        """
        if topn is None:
            if colnames is None:
                dbquerystring = "select * from dbo.{0}".format(tablename)
            else:
                dbquerystring = "select {0} from dbo.{1}".format(colnames, tablename)
        else:
            if colnames is None:
                dbquerystring = "select top {0} * from dbo.{1}".format(topn, tablename)
            else:
                dbquerystring = "select top {0} {1} from dbo.{2}".format(topn, colnames, tablename)
        df = self.query(dbquerystring)
        return(df)

    def getparams(self, procedure):
        """
        Gets the input parameters for a stored procedure or 
            function from the data base

            Args:
                dbname: the name of the wsi database to query from
                procedure: the name of the procedure or function to 
                    query (schema.procedure_name)
        """
        sql = """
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
            from sys.parameters where object_id = object_id('{0}')
            """.format(procedure)
        #
        df = self.query(sql)
        #
        return(df)

    def listprocedures(self):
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
        df = self.query(sql)
        #
        return(df)

    def listfunctions(self):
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
        df = self.query(sql)
        #
        return(df)