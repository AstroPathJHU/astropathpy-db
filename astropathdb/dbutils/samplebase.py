"""
basic sample class
"""
from .queries import queriesBase
#
class sampleBase(queriesBase):
    """
    class to hold sample level info
    """
    def __init__(self, *args, sampleid = 1, **kwargs):
        super().__init__(*args, **kwargs)
        self.sampleid = sampleid
    
    @queriesBase.database.setter
    def database(self, value):
        self.sciBase_database_setter(value)
        self.wsiMirror_database_setter()
        self.queriesBase_database_setter()
        self.sampleBase_database_setter()
        self.sampleid = 0

    def sampleBase_database_setter(self):
        self.clear_class_attr('sampleBase')

    @property
    def sampleid(self):
        """
        the sampleid to work with
        """
        return self.__sampleid
    
    @sampleid.setter
    def sampleid(self, value):
        self.sampleBase_sampleid_setter(value)
    
    def sampleBase_sampleid_setter(self, value):
        self.__sampleid = value
        if hasattr(self, '_sampleBase__sample_clinical'):
            self.sample_clinical = value

    @property
    def sample_clinical(self):
        """
        the sample level clincial information, from the dbo.ExtendedClinical table
        """
        if not hasattr(self, '_sampleBase__sample_clinical'):
            self.sample_clinical = self.__sampleid
        #
        return self.__sample_clinical
    
    @sample_clinical.setter
    def sample_clinical(self, value):
        self.__sample_clinical = self.query(
            'select * from dbo.ExtendedClinical where sampleid = {0}'.format(value))
        if 'SlideID' in list(self.__sample_clinical.columns):
            self.__slideid = self.__sample_clinical['SlideID'][0]
        if 'Response' in list(self.__sample_clinical.columns):
            self.__response = self.__sample_clinical['Response'][0]
        if 'LiveStatus' in list(self.__sample_clinical.columns):
            self.__live_status = self.__sample_clinical['LiveStatus'][0]

    @property
    def slideid(self):
        """
        the slideID for a particular sampleid
        """
        if not hasattr(self, '_sampleBase__slideid'):
            self.sample_clinical = self.__sampleid
        #
        return self.__slideid

    @property
    def response(self):
        """
        the Response for a particular sampleid
        """
        if not hasattr(self, '_sampleBase__response'):
            self.sample_clinical = self.__sampleid
        #
        return self.__response

    @property
    def live_status(self):
        """
        the LiveStatus for a particular sampleid
        """
        if not hasattr(self, '_sampleBase__live_status'):
            self.sample_clinical = self.__sampleid
        #
        return self.__live_status
    
    def get_hpf_count(self):
        """
        get hpf count for a sample
        """
        dbquerystring=f"""
        select count(*) c 
        from dbo.hpf 
        where sampleid = {self.sampleid}
        """
        #
        df = self.query(dbquerystring)
        return df.c[0]
    
    def get_cell_count(self):
        """
        get cell count for a sample
        """
        dbquerystring=f"""
        select count(*) c 
        from dbo.celltag 
        where sampleid = {self.sampleid}
        """
        #
        df = self.query(dbquerystring)
        return df.c[0]

    def get_ptype_count(self):
        """
        get cell counts for a sample of each phenotypes
        """
        dbquerystring=f"""
        select p.phenotype, count(*) c
        from dbo.celltag t, dbo.phenotype p
        where sampleid = {self.sampleid}
        and p.ptype = t.ptype
        group by t.ptype, p.phenotype, p.ptype
        """
        #
        df = self.query(dbquerystring)
        return df