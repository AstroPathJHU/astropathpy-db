"""
basic database queries
"""
import SciServer.CasJobs as cj
from .wsitools import wsiBase

class queriesBase(wsiBase):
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
        super().__init__(*args, **kwargs)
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
            self.__samples = self.get_sample_string()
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
        self.__samples = self.get_sample_string()

    def get_sample_string(self):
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

    def get_table(self, table_name, top_n = None, col_names = None):
        """
        Selects a specified table from a database, optionally selecting
        only the topn rows or a specified set of columns
        
        Args:
            table_name: the name of the table to pull
            top_n: number of top lines to gather
            col_names: optional comma separated list of columns to include
        """
        if top_n is None:
            if col_names is None:
                dbquerystring = "select * from dbo.{0}".format(table_name)
            else:
                dbquerystring = "select {0} from dbo.{1}".format(col_names, table_name)
        else:
            if col_names is None:
                dbquerystring = "select top {0} * from dbo.{1}".format(top_n, table_name)
            else:
                dbquerystring = "select top {0} {1} from dbo.{2}".format(top_n, col_names, table_name)
        df = self.query(dbquerystring)
        return(df)
    
    def get_phenotype(self, ptype):
        """
        select the phenotype string
        from a ptype
        """
        dbquerystring=f"""
        select phenotype
        FROM dbo.phenotype
        WHERE ptype = {ptype}
        """
        #
        df = self.query(dbquerystring)
        return df.phenotype[0]

    def get_ptype(self, phenotype):
        """
        select the ptype number
        from a phenotype input
        """
        dbquerystring=f"""
        select ptype
        FROM dbo.phenotype
        WHERE phenotype = '{phenotype}'
        """
        #
        df = self.query(dbquerystring)
        return df.ptype[0]

    def cells_in_sample(
        self, columns = '*', ptype = None, 
        expr = None, anno = None, expr_uni_positive = False):
        """
        get specified columns for all cells in a sample 
        with the ptype and expression marker filters added.

        Args:
            columns: columns to capture
            ptype: the ptypes to capture (tuple or int)
            expr: the expression marker bit integer to capture
            anno: the annotation region to filter on
            expr_uni_positive: only positive for the 
                specified expression status vs positive for
                all combinations with that status
        """
        if anno is not None:
            sql=f"""
            select c.{columns}
            from dbo.celltag c join dbo.annotations a 
                on a.ganno.STContains(c.pos) = 1
            where a.sampleid = c.sampleid
            and c.sampleid = {self.sampleid}
            and a.lname = {anno}
            """
        else:
            sql=f"""
            select {columns}
            FROM dbo.celltag c
            WHERE sampleid = {self.sampleid}        
            """
        #
        sql = self.add_ptype_filter(sql, ptype)
        #
        sql = self.add_expr_filter(sql, expr, expr_uni_positive)
        #
        return self.query(sql)

    @staticmethod
    def add_ptype_filter(sql, ptype = None):
        """
        optionally add a ptype filter to the end of a query

        Args:
            sql: sql query
            ptype: ptype to filter on
        """
        if ptype is not None:
            if isinstance(ptype, tuple):
                return f"{sql} and ptype in {ptype}"
            else:
                return f"{sql} and ptype = {ptype}"
        #
        return sql
    
    @staticmethod
    def add_expr_filter(sql, expr = None, uni_positive = False):
        """
        optionally add an expression marker
        filter to the end of a query

        Args:
            sql: sql query
            expr: expr to filter on
            uni_positive: only positive for the 
                specified expression status vs positive for
                all combinations
        """
        if expr is not None:
            if uni_positive: 
                return f"{sql} exprPhenotype = {expr}"
            else:
                return f"{sql} (exprPhenotype & {expr}) = {expr}"
        #
        return sql

    def get_params(self, procedure):
        """
        Gets the input parameters for a stored procedure or 
        function from the data base

        Args:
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
        df = self.query(sql)
        #
        return(df)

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
        df = self.query(sql)
        #
        return(df)