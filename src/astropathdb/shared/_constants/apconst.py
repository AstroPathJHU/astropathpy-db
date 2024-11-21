"""queries generic for AstroPath"""

from dataclasses import dataclass


@dataclass
class APDBQCONST:
    """
    sql queries generic for AstroPath
    """

    SELECT_MIXING_MATRIX = """
        SELECT layer, color
        FROM dbo.MergeConfig
        WHERE batchid = (SELECT min(batchid) FROM dbo.MergeConfig)
        AND LAYER < 9
        """
    """
    Query to select the mixing matrix from the database.
    """


@dataclass
class APDBTCONST:
    """
    constants related to the astropath tables
    """

    DBO = "dbo"

    # TABLE NAMES
    ANNOTATIONS = "annotations"
    CELLTAG = "celltag"
    CELLGEOM = "cellgeom"
    ZOOMC = "zoomC"

    # COLUMN NAMES
    BATCHID = "batchid"
    PHENOTYPE = "phenotype"
    LAYER = "layer"
    COLOR = "color"
    PX = "px"
    PY = "py"
    SAMPLEID = "sampleid"
    CELLID = "cellid"
    PTYPE = "ptype"
    EXPRPHENOTYPE = "exprphenotype"
    X = "x"
    Y = "y"
    ZTYPE = "ztype"
    IMG = "img"
    LEVEL = "level"
    LNAME = "lname"
    GANNO = "ganno"
    GEOM = "geom"
    CELL_POSITIONS = ["py", "px"]
    POS = "pos"
    #
    CELLTAG_SAMPLEID = "celltag.sampleid"
    CELLTAG_CELLID = "celltag.cellid"
    CELLTAG_PTYPE = "celltag.ptype"
    CELLTAG_EXPRPHENOTYPE = "celltag.exprphenotype"
    #
    CELLGEOM_CELLID = "cellgeom.cellid"
    CELLGEOM_BTYPE = "cellgeom.btype"
    BTYPE = "btype"
    CELLGEOM_GEOM = "cellgeom.geom"


@dataclass
class APDCONST:
    """
    Data constants for :class:`.AstroSample` keys.
    """

    LABEL_SPACER = "_"
    """
    Spacer used when building labels for elements.
    """

    SAMPLE_LABEL = APDBTCONST.SAMPLEID
    """
    Label used to identify a sample's data.
    """
    ANNOTATIONS = "annotations"
    """
    Label used to identify a sample's annotations.
    """
    IMAGES = "image"
    """
    Label used to identify a sample's image.
    """
    RGBS_LABEL = "rgb"
    """
    Label used to identify a sample's rgb image.
    """
    CELLS_LABEL = "cells"
    """
    Label used to identify a sample's cell data.
    """
    CELLS_BOUNDARIES = f"{CELLS_LABEL}_boundaries"
    """
    Label used to identify a sample's cell geometry data.
    """
    CELLS_POSITIONS = f"{CELLS_LABEL}_positions"
    """
    Label used to identify a sample's cell point data.
    """
    CELLS_TABLE = "mIF"
    """
    Label used to identify a sample's cell table data.
    """
    RADIUS_LABEL = "radius"
    """
    Label used for the points 'radius' column.
    """
    CELL_FILTERS = (
        "sampleid",
        "px",
        "py",
        "in_bounding_box",
        "ptype",
        "btype",
        "exprphenotype",
        "tdist",
    )
    #
    # ANNOTATION_FILTERS = ("sampleid", "lname")
    #
    FILTER_DEFAULTS = {
        "lname": {
            "lname": ("SegError", "outline"),
            "table_name": "annotations",
            "include": False,
        },
        "sampleid": {"sampleid": "<self>"},
        "btype": {"btype": 0, "table_name": "cellgeom"},
    }
    #
    TABLE_NAME = "table_name"
    """
    Variable indicating the ``table_name`` used in various locations.
    """
    #
    ANNOTATIONS_DEFAULTS = {
        "columns": (),
        "instance_id": APDBTCONST.LNAME,
        "region_id": APDBTCONST.SAMPLEID,
        "geometry_id": APDBTCONST.GANNO,
        TABLE_NAME: APDBTCONST.ANNOTATIONS,
        "kwargs": {
            APDBTCONST.SAMPLEID: FILTER_DEFAULTS[APDBTCONST.SAMPLEID],
            APDBTCONST.LNAME: FILTER_DEFAULTS[APDBTCONST.LNAME],
        },
    }
    #
    CELL_TABLE_DEFAULTS = {
        "columns": (
            APDBTCONST.PTYPE,
            APDBTCONST.EXPRPHENOTYPE,
        ),
        "coordinate_ids": APDBTCONST.CELL_POSITIONS,
        "instance_id": APDBTCONST.CELLID,
        "region_id": APDBTCONST.SAMPLEID,
        TABLE_NAME: APDBTCONST.CELLTAG,
        "kwargs": {
            APDBTCONST.SAMPLEID: FILTER_DEFAULTS[APDBTCONST.SAMPLEID],
        },
    }
    #
    CELL_POSITIONS_DEFAULTS = {
        "columns": (
            APDBTCONST.PTYPE,
            APDBTCONST.EXPRPHENOTYPE,
        ),
        "instance_id": APDBTCONST.CELLID,
        "region_id": APDBTCONST.SAMPLEID,
        "geometry_id": APDBTCONST.POS,
        TABLE_NAME: APDBTCONST.CELLTAG,
        "kwargs": {
            APDBTCONST.SAMPLEID: FILTER_DEFAULTS[APDBTCONST.SAMPLEID],
        },
    }
    #
    CELL_BOUNDARIES_DEFAULTS = {
        "columns": (),
        "instance_id": APDBTCONST.CELLID,
        "region_id": APDBTCONST.SAMPLEID,
        "geometry_id": APDBTCONST.GEOM,
        TABLE_NAME: APDBTCONST.CELLGEOM,
        "kwargs": {
            APDBTCONST.BTYPE: FILTER_DEFAULTS[APDBTCONST.BTYPE],
        },
    }
    #
    ELEMENT_DEFAULTS = {
        ANNOTATIONS: ANNOTATIONS_DEFAULTS,
        CELLS_TABLE: CELL_TABLE_DEFAULTS,
        CELLS_POSITIONS: CELL_POSITIONS_DEFAULTS,
        CELLS_BOUNDARIES: CELL_BOUNDARIES_DEFAULTS,
    }
    #
    REQUIRED_COLUMNS = {
        ANNOTATIONS: ("region_id", "instance_id", "geometry_id"),
        CELLS_TABLE: (
            "region_id",
            "instance_id",
            "coordinate_ids",
            "expression_ids",
        ),
        CELLS_POSITIONS: ("region_id", "instance_id", "geometry_id"),
        CELLS_BOUNDARIES: ("region_id", "instance_id", "geometry_id"),
    }
    #
    IMAGE_COL_KEYS = "level"
    IMAGE_COL_KEYS_2 = "ztype"
    ANNOTATIONS_COL_KEYS = "ganno"
    CELLS_TABLE_COL_KEYS = "px"
    CELLS_POSITIONS_COL_KEYS = "pos"
    CELLS_BOUNDARIES_COL_KEYS = "max_cellid"


@dataclass
class APDBWSICONST:
    """
    The available wsi databases and some metadata about them
    """

    UNKNOWN = "unknown"

    TISSUE = "Tissue"
    MELANOMA = "melanoma"
    MCC = "mcc"
    LUNG = "lung"
    PDAC = "pdac"
    CRC = "crc"

    DESCRIPTION = "description"
    COHORT = "cohort"

    MACHINE = "machine"
    JHUVECTRA3_1 = "JHUVectra3_1"
    JHUPOLARIS_2 = "JHUPolaris_2"
    JHUPOLARIS_3 = "JHUPolaris_3"
    BMSPOLARIS_1 = "BMSPolaris_1"
    AKYPOLARIS_1 = "AKYPolaris_1"

    METHOD = "method"
    MANUAL_METHOD = "Manual"
    AUTOMATED_METHOD = "Automated"

    PANEL = "panel"
    PD1_PDL1_AXIS_PANEL = "PD1/PDL1 Axis Panel"
    AKY_PD1_PDL1_AXIS_PANEL = "AKY PD1/PDL1 Axis Panel"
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
            XLEVEL: 3,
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
        "wsi14": {
            TISSUE: LUNG,
            COHORT: 2,
            MACHINE: JHUVECTRA3_1,
            METHOD: MANUAL_METHOD,
            PANEL: TBET_EOMES_PANEL,
            STAINCONFIG: 2,
            XLEVEL: 2,
        },
        "wsi16": {
            TISSUE: MELANOMA,
            COHORT: 10,
            MACHINE: JHUPOLARIS_3,
            METHOD: AUTOMATED_METHOD,
            PANEL: PD1_PDL1_AXIS_PANEL,
            STAINCONFIG: 6,
            XLEVEL: 1,
        },
        "wsi21": {
            TISSUE: MELANOMA,
            COHORT: 13,
            MACHINE: JHUPOLARIS_3,
            METHOD: AUTOMATED_METHOD,
            PANEL: PD1_PDL1_AXIS_PANEL,
            STAINCONFIG: 6,
            XLEVEL: 1,
        },
        "wsi23": {
            TISSUE: CRC,
            COHORT: 15,
            MACHINE: JHUPOLARIS_3,
            METHOD: AUTOMATED_METHOD,
            PANEL: PD1_PDL1_AXIS_PANEL,
            STAINCONFIG: 11,
            XLEVEL: 1,
        },
        "wsi34": {
            TISSUE: LUNG,
            COHORT: 7,
            MACHINE: AKYPOLARIS_1,
            METHOD: AUTOMATED_METHOD,
            PANEL: AKY_PD1_PDL1_AXIS_PANEL,
            STAINCONFIG: 8,
            XLEVEL: 1,
        },
        "wsi36": {
            TISSUE: LUNG,
            COHORT: 5,
            MACHINE: BMSPOLARIS_1,
            METHOD: AUTOMATED_METHOD,
            PANEL: BMS_PD1_PDL1_AXIS_PANEL,
            STAINCONFIG: 7,
            XLEVEL: 1,
        },
        "ap10xtest": {
            TISSUE: UNKNOWN,
            COHORT: 0,
            MACHINE: UNKNOWN,
            METHOD: UNKNOWN,
            PANEL: UNKNOWN,
            STAINCONFIG: 0,
            XLEVEL: 0,
        },
    }
    """
    Metadata dictionary about the projects.
    """
