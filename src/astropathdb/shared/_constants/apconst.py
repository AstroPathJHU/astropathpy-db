"""queries generic for AstroPath"""


class APDBQCONST:  # pylint: disable=too-few-public-methods
    """
    sql queries generic for AstroPath
    """

    SELECT_MIXING_MATRIX = """
            SELECT layer, color
            FROM dbo.MergeConfig
            WHERE batchid = (SELECT min(batchid) FROM dbo.MergeConfig)
            """


class APDBTCONST:  # pylint: disable=too-few-public-methods
    """
    constants related to the astropath tables
    """

    LAYER = "layer"
    COLOR = "color"
    PTYPE = "ptype"
    PHENOTYPE = "phenotype"


class APDBWSICONST:  # pylint: disable=too-few-public-methods
    """
    The available wsi databases and some metadata about them
    """

    TISSUE_TYPE = "TissueType"
    MELANOMA = "melanoma"
    MCC = "mcc"
    LUNG = "lung"
    PDAC = "pdac"

    DESCRIPTION = "description"
    COHORT = "cohort"
    SLIDE = "slide"

    WSI_DATABASES = {
        "wsi01": {
            TISSUE_TYPE: MELANOMA,
            COHORT: "1",
            SLIDE: "1",
        },
        "wsi02": {
            TISSUE_TYPE: LUNG,
            COHORT: "2",
            SLIDE: "1",
        },
        "wsi03": {
            TISSUE_TYPE: MELANOMA,
            COHORT: "1",
            SLIDE: "2",
        },
        "wsi04": {
            TISSUE_TYPE: PDAC,
            COHORT: "3",
            SLIDE: "1",
        },
        "wsi06": {
            TISSUE_TYPE: LUNG,
            COHORT: "2",
            SLIDE: "2",
        },
        "wsi09": {
            TISSUE_TYPE: MCC,
            COHORT: "4",
            SLIDE: "1",
        },
        "wsi11": {
            TISSUE_TYPE: MELANOMA,
            COHORT: "5",
            SLIDE: "1",
        },
        "wsi13": {
            TISSUE_TYPE: MELANOMA,
            COHORT: "6",
            SLIDE: "1",
        },
    }
