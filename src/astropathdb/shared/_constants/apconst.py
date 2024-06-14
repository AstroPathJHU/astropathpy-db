"""queries generic for AstroPath"""


class APDCONST:  # pylint: disable=too-few-public-methods
    """
    Data constants for astrosample keys.
    """

    SAMPLE_LABEL = "sampleid_"
    ANNOTATIONS_LABEL = "_anno_"
    IMAGES_LABEL = "_image_"
    RGBS_LABEL = "_rgb_"
    CELLS_LABEL = "_cell"
    CELLS_GEOMS_LABEL = f"{CELLS_LABEL}_geoms"
    CELLS_POINTS_LABEL = f"{CELLS_LABEL}_points"
    CELLS_TABLE_LABEL = "mIF"
    RADIUS_LABEL = "radius"
    #
    CELL_FILTERS = (
        "sampleid",
        "px",
        "py",
        "in_bounding_box",
        "ptype",
        "btype",
        "exprphenotype",
    )
    #
    ANNOTATION_FILTERS = ("sampleid", "lname")


class APDBQCONST:  # pylint: disable=too-few-public-methods
    """
    sql queries generic for AstroPath
    """

    SELECT_MIXING_MATRIX = """
        SELECT layer, color
        FROM dbo.MergeConfig
        WHERE batchid = (SELECT min(batchid) FROM dbo.MergeConfig)
        AND LAYER < 9
        """


class APDBTCONST:  # pylint: disable=too-few-public-methods
    """
    constants related to the astropath tables
    """

    DBO = "dbo"

    # TABLE NAMES
    ANNOTATIONS = "annotations"
    CELLTAG = "celltag"
    ZOOMC = "zoomC"

    # COLUMN NAMES
    BATCHID = "batchid"
    PTYPE = "ptype"
    PHENOTYPE = "phenotype"
    LAYER = "layer"
    COLOR = "color"
    PX = "px"
    PY = "py"
    SAMPLEID = "sampleid"
    X = "x"
    Y = "y"
    ZTYPE = "ztype"
    IMG = "img"
    LEVEL = "level"
    LNAME = "lname"
    CELL_POSITIONS = ["py", "px"]
    CELL_EXPRESSIONS = [
        "cmembrane520",
        "cmembrane540",
        "cnucleus570",
        "centirecell620",
        "cmembrane650",
        "centirecell690",
    ]


class APDBWSICONST:  # pylint: disable=too-few-public-methods
    """
    The available wsi databases and some metadata about them
    """

    TISSUE = "Tissue"
    MELANOMA = "melanoma"
    MCC = "mcc"
    LUNG = "lung"
    PDAC = "pdac"

    DESCRIPTION = "description"
    COHORT = "cohort"

    MACHINE = "machine"
    JHUVECTRA3_1 = "JHUVectra3_1"
    JHUPOLARIS_2 = "JHUPolaris_2"
    BMSPOLARIS_1 = "BMSPolaris_1"

    METHOD = "method"
    MANUAL_METHOD = "Manual"
    AUTOMATED_METHOD = "Automated"

    PANEL = "panel"
    PD1_PDL1_AXIS_PANEL = "PD1/PDL1 Axis Panel"
    TBET_EOMES_PANEL = "T-bet/EOMES"
    PD1_ROLL_CALL_FOXP3_PANEL = "PD1 Roll Call (FoxP3) Panel"
    REGRESSION_PANEL = "Regression Panel"
    BMS_PD1_PDL1_AXIS_PANEL = "BMS PD1/PDL1 Axis Panel"

    STAINCONFIG = "stainconfig"
    XLEVEL = "xlevel"

    WSI_DATABASES = {
        "wsi01": {
            TISSUE: MELANOMA,
            COHORT: 1,
            MACHINE: JHUVECTRA3_1,
            METHOD: MANUAL_METHOD,
            PANEL: PD1_PDL1_AXIS_PANEL,
            STAINCONFIG: 1,
            XLEVEL: 1,
        },
        "wsi02": {
            TISSUE: LUNG,
            COHORT: 2,
            MACHINE: JHUVECTRA3_1,
            METHOD: MANUAL_METHOD,
            PANEL: PD1_PDL1_AXIS_PANEL,
            STAINCONFIG: 1,
            XLEVEL: 1,
        },
        "wsi03": {
            TISSUE: MELANOMA,
            COHORT: 1,
            MACHINE: JHUVECTRA3_1,
            METHOD: MANUAL_METHOD,
            PANEL: TBET_EOMES_PANEL,
            STAINCONFIG: 2,
            XLEVEL: 2,
        },
        "wsi04": {
            TISSUE: PDAC,
            COHORT: 3,
            MACHINE: JHUPOLARIS_2,
            METHOD: AUTOMATED_METHOD,
            PANEL: PD1_ROLL_CALL_FOXP3_PANEL,
            STAINCONFIG: 3,
            XLEVEL: 1,
        },
        "wsi06": {
            TISSUE: LUNG,
            COHORT: 2,
            MACHINE: JHUPOLARIS_2,
            METHOD: AUTOMATED_METHOD,
            PANEL: REGRESSION_PANEL,
            STAINCONFIG: 4,
            XLEVEL: 2,
        },
        "wsi09": {
            TISSUE: MCC,
            COHORT: 4,
            MACHINE: JHUPOLARIS_2,
            METHOD: AUTOMATED_METHOD,
            PANEL: PD1_PDL1_AXIS_PANEL,
            STAINCONFIG: 2,
            XLEVEL: 2,
        },
        "wsi11": {
            TISSUE: LUNG,
            COHORT: 5,
            MACHINE: BMSPOLARIS_1,
            METHOD: AUTOMATED_METHOD,
            PANEL: BMS_PD1_PDL1_AXIS_PANEL,
            STAINCONFIG: 7,
            XLEVEL: 2,
        },
        "wsi13": {
            TISSUE: MELANOMA,
            COHORT: 1,
            MACHINE: JHUVECTRA3_1,
            METHOD: MANUAL_METHOD,
            PANEL: PD1_PDL1_AXIS_PANEL,
            STAINCONFIG: 1,
            XLEVEL: 1,
        },
    }
