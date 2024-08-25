"""get summaries"""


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
