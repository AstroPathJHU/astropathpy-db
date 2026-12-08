"""queries generic for AstroPath."""

from dataclasses import dataclass
from typing import Any, ClassVar

from sidus.shared._constants import SIDUSCONST


@dataclass(frozen=True)
class APDBQCONST:
    """sql queries generic for AstroPath."""

    SELECT_MIXING_MATRIX: ClassVar[str] = """
        SELECT layer, color
        FROM dbo.MergeConfig
        WHERE batchid = (SELECT min(batchid) FROM dbo.MergeConfig)
        AND LAYER < 9
        """
    """
    Query to select the mixing matrix from the database.
    """


@dataclass(frozen=True)
class APDBTCONST:
    """constants related to the astropath tables."""

    DBO: ClassVar[str] = "dbo"

    # TABLE NAMES
    ANNOTATIONS: ClassVar[str] = "annotations"
    CELLTAG: ClassVar[str] = "celltag"
    CELLGEOM: ClassVar[str] = "cellgeom"
    ZOOMC: ClassVar[str] = "zoomc"
    CELLZINDEX: ClassVar[str] = "cellzindex"

    # COLUMN NAMES
    BATCHID: ClassVar[str] = "batchid"
    CELLID: ClassVar[str] = "cellid"
    COLOR: ClassVar[str] = "color"
    EXPRPHENOTYPE: ClassVar[str] = "exprphenotype"
    GANNO: ClassVar[str] = "ganno"
    GEOM: ClassVar[str] = "geom"
    IMG: ClassVar[str] = "img"
    LAYER: ClassVar[str] = "layer"
    LEVEL: ClassVar[str] = "level"
    LNAME: ClassVar[str] = "lname"
    PHENOTYPE: ClassVar[str] = "phenotype"
    POS: ClassVar[str] = "pos"
    PTYPE: ClassVar[str] = "ptype"
    PX: ClassVar[str] = "px"
    PY: ClassVar[str] = "py"
    SAMPLEID: ClassVar[str] = "sampleid"
    TARGET: ClassVar[str] = "target"
    X: ClassVar[str] = "x"
    Y: ClassVar[str] = "y"
    ZTYPE: ClassVar[str] = "ztype"
    TDIST: ClassVar[str] = "tdist"
    #
    CELL_POSITIONS: ClassVar[list[str]] = ["py", "px"]
    # ``dbo.neighbors`` stores the cell pairs closer than this many pixels.
    NEIGHBOR_CAP_PIXELS: ClassVar[int] = 50
    #
    CELLTAG_SAMPLEID: ClassVar[str] = "celltag.sampleid"
    CELLTAG_CELLID: ClassVar[str] = "celltag.cellid"
    CELLTAG_PTYPE: ClassVar[str] = "celltag.ptype"
    CELLTAG_EXPRPHENOTYPE: ClassVar[str] = "celltag.exprphenotype"
    #
    CELLGEOM_CELLID: ClassVar[str] = "cellgeom.cellid"
    CELLGEOM_BTYPE: ClassVar[str] = "cellgeom.btype"
    BTYPE: ClassVar[str] = "btype"
    CELLGEOM_GEOM: ClassVar[str] = "cellgeom.geom"


@dataclass(frozen=True)
class APDCONST:
    """Data constants for :class:`.AstroSample` keys."""

    CELL_ELEMENTS: ClassVar[tuple[str, ...]] = (
        SIDUSCONST.CELLS_BOUNDARIES,
        SIDUSCONST.CELLS_POSITIONS,
        SIDUSCONST.CELLS_TABLE,
    )

    RADIUS_LABEL: ClassVar[str] = "radius"
    """
    Label used for the points 'radius' column.
    """
    CELL_FILTERS: ClassVar[tuple[str, ...]] = (
        "sampleid",
        "px",
        "py",
        "in_bounding_box",
        "ptype",
        "btype",
        "exprphenotype",
        "tdist",
    )
    """
    Tuple of column names used for filtering cells.
    """
    FILTER_DEFAULTS: ClassVar[dict[str, dict[str, Any]]] = {
        "lname": {
            "lname": ("SegError", "outline"),
            "table_name": "annotations",
            "include": False,
        },
        "sampleid": {"sampleid": "<self>"},
        "btype": {"btype": 0, "table_name": "cellgeom"},
    }
    #
    TABLE_NAME: ClassVar[str] = "table_name"
    """
    Variable indicating the ``table_name`` used in various locations.
    """
    ANNOTATIONS_DEFAULTS: ClassVar[dict[str, Any]] = {
        "columns": ("lname", "color"),
        "instance_id": "annoid",
        "sample_id": APDBTCONST.SAMPLEID,
        "geometry_id": APDBTCONST.GANNO,
        TABLE_NAME: APDBTCONST.ANNOTATIONS,
        APDBTCONST.SAMPLEID: "<self>",
        APDBTCONST.LNAME: {
            "lname": ("SegError", "outline"),
            "table_name": "annotations",
            "include": False,
        },
    }
    #
    CELL_TABLE_DEFAULTS: ClassVar[dict[str, Any]] = {
        "columns": (
            APDBTCONST.PTYPE,
            APDBTCONST.EXPRPHENOTYPE,
            APDBTCONST.TDIST,
        ),
        "coordinate_ids": APDBTCONST.CELL_POSITIONS,
        "instance_id": APDBTCONST.CELLID,
        "sample_id": APDBTCONST.SAMPLEID,
        TABLE_NAME: APDBTCONST.CELLTAG,
        APDBTCONST.SAMPLEID: "<self>",
    }
    #
    CELL_POSITIONS_DEFAULTS: ClassVar[dict[str, Any]] = {
        "columns": (),
        "instance_id": APDBTCONST.CELLID,
        "sample_id": APDBTCONST.SAMPLEID,
        "geometry_id": APDBTCONST.POS,
        TABLE_NAME: APDBTCONST.CELLTAG,
        APDBTCONST.SAMPLEID: "<self>",
    }
    #
    CELL_BOUNDARIES_DEFAULTS: ClassVar[dict[str, Any]] = {
        "columns": (),
        "instance_id": APDBTCONST.CELLID,
        "geometry_id": APDBTCONST.GEOM,
        TABLE_NAME: APDBTCONST.CELLGEOM,
        "btype": {"btype": 0, "table_name": "cellgeom"},
    }
    #
    ELEMENT_DEFAULTS: ClassVar[dict[str, Any]] = {
        SIDUSCONST.ANNOTATIONS: ANNOTATIONS_DEFAULTS,
        SIDUSCONST.CELLS_TABLE: CELL_TABLE_DEFAULTS,
        SIDUSCONST.CELLS_POSITIONS: CELL_POSITIONS_DEFAULTS,
        SIDUSCONST.CELLS_BOUNDARIES: CELL_BOUNDARIES_DEFAULTS,
    }
    #
    REQUIRED_COLUMNS: ClassVar[dict[str, tuple[str, ...]]] = {
        SIDUSCONST.ANNOTATIONS: ("sample_id", "instance_id", "geometry_id"),
        SIDUSCONST.CELLS_TABLE: (
            "sample_id",
            "instance_id",
            "coordinate_ids",
            "expression_ids",
        ),
        SIDUSCONST.CELLS_POSITIONS: ("sample_id", "instance_id", "geometry_id"),
        SIDUSCONST.CELLS_BOUNDARIES: ("instance_id", "geometry_id"),
    }
    #
    IMAGE_COL_KEYS: ClassVar[str] = "level"
    IMAGE_COL_KEYS_2: ClassVar[str] = "ztype"
    ANNOTATIONS_COL_KEYS: ClassVar[str] = "ganno"
    CELLS_TABLE_COL_KEYS: ClassVar[str] = "px"
    CELLS_POSITIONS_COL_KEYS: ClassVar[str] = "pos"
    CELLS_BOUNDARIES_COL_KEYS: ClassVar[str] = "max_cellid"


@dataclass(frozen=True)
class APDBWSICONST:
    """The available databases and some metadata about them."""

    UNKNOWN = "unknown"

    TISSUE = "Tissue"
    MELANOMA = "melanoma"
    MCC = "mcc"
    LUNG = "lung"
    PDAC = "pdac"
    CRC = "crc"
    PROSTATE = "prostate"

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
    PD1_ROLL_CALL_KI67_PANEL = "PD1 Roll Call (Ki67) Panel"
    REGRESSION_PANEL = "Regression Panel"
    BMS_PD1_PDL1_AXIS_PANEL = "BMS PD1/PDL1 Axis Panel"
    MANASCORE_PANEL = "MANAscore Panel"

    STAINCONFIG = "stainconfig"
    XLEVEL = "xlevel"

    _WSI_DATABASES: ClassVar[dict[str, dict[str, Any]]] = {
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
        "wsi05": {
            TISSUE: MCC,
            COHORT: 3,
            MACHINE: JHUPOLARIS_2,
            METHOD: AUTOMATED_METHOD,
            PANEL: REGRESSION_PANEL,
            STAINCONFIG: 5,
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
        "wsi07": {
            TISSUE: MCC,
            COHORT: 3,
            MACHINE: JHUPOLARIS_2,
            METHOD: AUTOMATED_METHOD,
            PANEL: PD1_ROLL_CALL_KI67_PANEL,
            STAINCONFIG: 5,
            XLEVEL: 1,
        },
        "wsi08": {
            TISSUE: PROSTATE,
            COHORT: 6,
            MACHINE: JHUPOLARIS_2,
            METHOD: AUTOMATED_METHOD,
            PANEL: PD1_PDL1_AXIS_PANEL,
            STAINCONFIG: 6,
            XLEVEL: UNKNOWN,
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
        "wsi44": {
            TISSUE: LUNG,
            COHORT: 5,
            MACHINE: BMSPOLARIS_1,
            METHOD: AUTOMATED_METHOD,
            PANEL: BMS_PD1_PDL1_AXIS_PANEL,
            STAINCONFIG: 7,
            XLEVEL: 1,
        },
        "wsi51": {
            TISSUE: LUNG,
            COHORT: 23,
            MACHINE: JHUPOLARIS_3,
            METHOD: AUTOMATED_METHOD,
            PANEL: MANASCORE_PANEL,
            STAINCONFIG: 20,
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
    Metadata dictionary about the private ``wsiXX`` databases.
    """

    WSI_DATABASES: ClassVar[dict[str, dict[str, Any]]] = {
        "apmifwsi001_DR2": _WSI_DATABASES["wsi01"],
        "apmifwsi002_DR3": _WSI_DATABASES["wsi02"],
        "apmifwsi011_DR3": _WSI_DATABASES["wsi11"],
        "apmifwsi013_DR2": _WSI_DATABASES["wsi13"],
        "apmifwsi034_DR3": _WSI_DATABASES["wsi34"],
    }
    """
    Metadata dictionary about the public release databases.

    The databases are named ``<dataset>_<release>``. Each one has the metadata of the
    ``wsiXX`` database it was built from.
    """

    CONTEXTS: ClassVar[dict[str, str]] = {
        name.lower(): name for name in (*WSI_DATABASES, *_WSI_DATABASES)
    }
    """
    The registered name of every database, public and private, by its lower case name.
    """
