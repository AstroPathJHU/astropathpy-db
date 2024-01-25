"""
basic database queries
"""
from .wsimirror import WsiMirror


class QueriesBase(WsiMirror):
    """
    class with basic database queries, inherits from wsiUpkeep

    Args:
        outliers: comma separated list of outlier sampleids to
            exclude from analysis. (default: '*' -- includes all samples)
    """

    def __init__(self, *args, outliers=0, **kwargs):
        super().__init__(*args, **kwargs)
        self.outliers = outliers
        self.sample_inclusion_criteria = None
        self.__active_samples = None
        self.__ptype_i = None
        self.__phenotype_i = None
        # sample_inclusion_criteria: a py list of sample inclusion criteria
        #    when getting a list of samples for an analysis

    # @wsiMirror.database.setter
    # def database(self, value):
    #    self.sciBase_database_setter(value)
    #    self.wsiMirror_database_setter()
    #    self.QueriesBase_database_setter()

    def database_setter(self, value):
        """
        remove all queries properties when
        switching to a new database
        """
        super().database_setter(value)
        self.clear_class_attr("QueriesBase")

    @property
    def active_samples(self):
        """
        string of samples in a comma separated string, used for database
        queries. This is an SQL method for passing a pseudo table as an
        argument.
        """
        if not self.checkattr("QueriesBase", "active_samples"):
            self.__active_samples = self.get_sample_string()
        return self.__active_samples

    @active_samples.setter
    def active_samples(self, value):
        """
        a string of samples to include for analysis

        Args:
            Value: a list of sample_inclusion_criteria
        """
        #
        self.__active_samples = self.get_sample_string(value)

    def get_sample_string(self, *args, outliers=0, **_):
        """
        Returns a string of samples to use as input to different functions
        and queries in the form of a comma separated list. This is a common
        SQL method for passing a pseudo table as an argument. Uses the SQL
        function dbo.fGetSampSubset

        Args:
            *args: sample inclusion criteria in sql format (ex: 'tmax > 5')
            outliers: a tuple or int of sampleids to exclude for an analysis
        """
        if outliers is not None:
            self.outliers = outliers
        #
        outliers = self.create_sql_clause(
            column="sampleid", value=self.outliers, include=False, clause="where"
        )
        sql = f"select sampleid from dbo.ExtendedClinical {outliers}"
        #
        if args and isinstance(args[0], tuple):
            self.sample_inclusion_criteria = args[0]
        else:
            self.sample_inclusion_criteria = args
        #
        return tuple(
            self.query(self.add_sql_where_clause(sql, *self.sample_inclusion_criteria))[
                "sampleid"
            ]
        )

    @property
    def ptype_i(self):
        """
        phenotype table from the database with the
        ptype as the index
        """
        if not self.checkattr("QueriesBase", "ptype_i"):
            self.__ptype_i = self.phenotype.set_index("ptype", inplace=False)
        return self.__ptype_i

    @property
    def phenotype_i(self):
        """
        phenotype table from the database with the
        phenotype as the index
        """
        if not self.checkattr("QueriesBase", "phenotype_i"):
            self.__phenotype_i = self.phenotype.set_index("Phenotype", inplace=False)
        return self.__phenotype_i

    def get_phenotype(self, ptype):
        """
        select a phenotype string
        from a ptype

        Args:
            ptype: a single ptype
        """
        return self.ptype_i.loc[ptype].Phenotype

    def get_ptype(self, phenotype):
        """
        select the ptype number
        from a phenotype input

        Args:
            phenotype: a single phenotype
        """
        return self.phenotype_i.loc[phenotype].ptype

    def cells_in_sample(self, sampleid, columns="*", anno=None, **kwargs):
        """
        get specified columns for all cells in a sample
        with the ptype and expression marker filters added.

        Args:
            columns: columns to capture
            **kwargs: the cell type filters for add_cell_type_filters
        """
        if anno is not None:
            sql = f"""
                select c.{columns}
                from dbo.celltag c join dbo.annotations a 
                    on a.ganno.STContains(c.pos) = 1
                where a.sampleid = c.sampleid
                and c.sampleid = {sampleid}
                and a.lname = {anno}
                """
        else:
            sql = f"""
                select {columns}
                FROM dbo.celltag c
                WHERE sampleid = {sampleid}        
                """
        #
        sql = f"{sql} {self.sql_cell_type_filters(**kwargs)}"
        #
        return self.query(sql)
