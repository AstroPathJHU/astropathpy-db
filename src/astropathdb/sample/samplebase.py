"""
basic sample class
"""

from ..wsi.wsiutils import WSI
from ..dbutils.utils import ClassUtils


#
class SampleBase(WSI):
    """
    Class that holds sample level information.
    """

    def __init__(self, *args, sampleid=1, **kwargs):
        #
        super().__init__(*args, **kwargs)
        #
        self.__sampleid = sampleid
        self.__sample_clinical = None
        #
        self.__mirror_clutils = ClassUtils(
            cl=self, classname=SampleBase.__name__
        )

    def _database_setter(self, value):
        super()._database_setter(value)
        self.__mirror_clutils.clear_class_attr()
        self.sampleid = 0

    @property
    def sampleid(self):
        """
        the sampleid to work with
        """
        return self.__sampleid

    @sampleid.setter
    def sampleid(self, value):
        self._sampleid_setter(value)

    def _sampleid_setter(self, value):
        """
        sets the sampleid; uses a separate method to allow for child overrides
        """
        self.__sampleid = value
        if self.__mirror_clutils.attr_isnotnone("sample_clinical"):
            self.sample_clinical = value

    @property
    def sample_clinical(self):
        """
        the sample level clincial information, from the dbo.ExtendedClinical
        table
        """
        if self.__mirror_clutils.attr_isnone("sample_clinical"):
            self.sample_clinical = self.__sampleid
        #
        return self.__sample_clinical

    @sample_clinical.setter
    def sample_clinical(self, value):
        self.__sample_clinical = self.query(
            f"SELECT * FROM dbo.ExtendedClinical WHERE sampleid = {value}"
        )
        if "SlideID" in list(self.__sample_clinical.columns):
            self.__slideid = self.__sample_clinical["SlideID"][0]
        if "Response" in list(self.__sample_clinical.columns):
            self.__response = self.__sample_clinical["Response"][0]
        if "LiveStatus" in list(self.__sample_clinical.columns):
            self.__live_status = self.__sample_clinical["LiveStatus"][0]

    @property
    def slideid(self):
        """
        the slideID for a particular sampleid
        """
        if self.__mirror_clutils.attr_isnone("slideid"):
            self.sample_clinical = self.__sampleid
        #
        return self.__slideid

    @property
    def response(self):
        """
        the Response for a particular sampleid
        """
        if self.__mirror_clutils.attr_isnone("response"):
            self.sample_clinical = self.__sampleid
        #
        return self.__response

    @property
    def live_status(self):
        """
        the LiveStatus for a particular sampleid
        """
        if self.__mirror_clutils.attr_isnone("live_status"):
            self.sample_clinical = self.__sampleid
        #
        return self.__live_status

    def get_hpf_count(self):
        """
        get hpf count for a sample
        """
        dbquerystring = f"""
        SELECT count(*) c
        FROM dbo.hpf
        WHERE sampleid = {self.sampleid}
        """
        #
        df = self.query(dbquerystring)
        return df.c[0]

    def get_cell_count(self):
        """
        get cell count for a sample
        """
        dbquerystring = f"""
        SELECT count(*) c
        FROM dbo.celltag
        WHERE sampleid = {self.sampleid}
        """
        #
        df = self.query(dbquerystring)
        return df.c[0]

    def get_ptype_count(self):
        """
        get cell counts for a sample of each phenotypes
        """
        dbquerystring = f"""
        SELECT p.phenotype, count(*) c
        FROM dbo.celltag t, dbo.phenotype p
        WHERE sampleid = {self.sampleid}
        AND p.ptype = t.ptype
        GROUP BY t.ptype, p.phenotype, p.ptype
        """
        #
        df = self.query(dbquerystring)
        return df
