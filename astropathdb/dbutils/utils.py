"""
basic database classes
"""
from .queries import queriesBase
#
class sampleBase(queriesBase):
    """
    class to hold sample level info
    """
    def __init__(self, *args, sampleid = 1):
        super().__init__(*args)
        self.sampleid = sampleid
        

    @property
    def sampleid(self):
        """
        the sampleid to work with
        """
        return self.__sampleid
    
    @sampleid.setter
    def sampleid(self, value):
        self.__sampleid = value
    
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
            'select * from dbo.ExtendedClinical where sampleid = {0}'.format(self.__sampleid))
        self.__slideID = self.__sample_clinical['SlideID'][0]
        self.__Response = self.__sample_clinical['Response'][0]
        self.__LiveStatus = self.__sample_clinical['LiveStatus'][0]

    @property
    def slideID(self):
        """
        the slideID for a particular sampleid
        """
        if not hasattr(self, '_sampleBase__slideID'):
            self.sample_clinical = self.__sampleid
        else:
            print('true')
        #
        return self.__slideID

    @property
    def Response(self):
        """
        the slideID for a particular sampleid
        """
        if not hasattr(self, '_sampleBase__Response'):
            self.sample_clinical = self.__sampleid
        #
        return self.__Response

    @property
    def LiveStatus(self):
        """
        the slideID for a particular sampleid
        """
        if not hasattr(self, '_sampleBase__LiveStatus'):
            self.sample_clinical = self.__sampleid
        #
        return self.__LiveStatus
