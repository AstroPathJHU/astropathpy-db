"""
basic sample class
"""

from ...shared.utils.sciserver import SciBase


class SampleBase(SciBase):
    """
    Class that holds sample level information.
    """

    CLINICAL_TABLE_NAME = "dbo.ExtendedClinical"

    def __init__(self, *args, sampleid=1, **kwargs):
        #
        super().__init__(*args, **kwargs)
        #
        self.__sampleid = sampleid
        self.__sample_clinical = None
        #

    def _database_setter(self, value):
        super()._database_setter(value)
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
        and super()
        """
        self.__sampleid = value
        if self.__sample_clinical is not None:
            self.sample_clinical = None

    @property
    def sample_clinical(self):
        """
        the sample level clincial information, from the dbo.ExtendedClinical
        table
        """
        if self.__sample_clinical is None:
            self.sample_clinical = self.__sampleid
        #
        return self.__sample_clinical

    @sample_clinical.setter
    def sample_clinical(self, value):
        #
        self.__sample_clinical = None
        #
        if value is None:
            return
        #
        d = self.query(
            f"""
            SELECT *
            FROM {self.CLINICAL_TABLE_NAME}
            WHERE sampleid = {value}
            """
        )
        #
        if not d.empty:
            self.__sample_clinical = d.to_dict(orient="records")[0]

    def get_hpf_count(self):
        """
        get hpf count for a sample
        """
        df = self.query(
            f"""
            SELECT count(*) c
            FROM dbo.hpf
            WHERE sampleid = {self.sampleid}
            """
        )
        #
        return df.c[0]

    def get_cell_count(self):
        """
        get cell count for a sample
        """
        df = self.query(
            f"""
            SELECT count(*) c
            FROM dbo.celltag
            WHERE sampleid = {self.sampleid}
            """
        )
        #
        return df.c[0]

    def get_ptype_count(self):
        """
        get cell counts for a sample of each phenotypes
        """
        df = self.query(
            f"""
            SELECT p.phenotype, count(*) c
            FROM dbo.celltag t, dbo.phenotype p
            WHERE sampleid = {self.sampleid}
            AND p.ptype = t.ptype
            GROUP BY t.ptype, p.phenotype, p.ptype
            """
        )
        return df
