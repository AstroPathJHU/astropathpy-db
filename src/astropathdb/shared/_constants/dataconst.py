"""shared data constants for the package"""


class DCONST:  # pylint: disable=too-few-public-methods
    """constants used throughout the package for data manipulation"""

    UNIQUE_INDEX_SPACER = "-"
    EMPTY_STRING = ""
    #
    MULTI_MODALITY_ID = "multi"
    RNA_MODALITY_ID = "rna"
    TBCR_MODALITY_ID = "tbcr"
    MIF_MODALITY_ID = "mIF"
    SPATIALDATA_TABLE_ID = "table"
    SPATIALDATA_GLOBAL_COORD_SYS = "global"
    SPATIALDATA_SCALE0 = "scale0"
    #
    DEFAULT_ID = "default"
    DASK_OBJECT_DTYPE = "object"
    DASK_AUTOCHUNK = "auto"
    DASK_CONVERT_STRING_FALSE = {"dataframe.convert-string": False}
    #
    DATATYPE_ID = "datatype_id"
    REGION_ID = "region"
    #
    OUTER_JOIN = "outer"
    RIGHT_JOIN = "right"
    DICT_ORIENT_INDEX = "index"
    #
    # anndata join variables
    #
    ANNDATA_MERGE_TYPE = "unique"
    ANNDATA_UNS_MERGE_TYPE = "unique"
    ANNDATA_JOIN_TYPE = OUTER_JOIN
    ANNDATA_FILL_VALUE = 0
    #
    # spatial data variable names
    #
    SPATIAL_UNS_KEY = "spatial"


class FCONST:  # pylint: disable=too-few-public-methods
    """constants used throughout the package for file things"""

    UTF_8 = "utf-8"
    READ_ONLY = "r"
    NEWLINE_CHAR = "/n"
