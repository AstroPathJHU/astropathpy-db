"""shared data constants for the package"""


class DCONST:  # pylint: disable=too-few-public-methods
    """constants used throughout the package for data manipulation"""

    UNIQUE_INDEX_SPACER = "-"
    EMPTY_STRING = ""
    #
    MULTI_MODALITY_ID = "multi"
    RNA_MODALITY_ID = "rna"
    TBCR_MODALITY_ID = "tbcr"
    SPATIALDATA_TABLE_ID = "table"
    #
    DEFAULT_ID = "default"
    DASK_OBJECT_DTYPE = "object"
    DASK_AUTOCHUNK = "auto"
    DASK_CONVERT_STRING_FALSE = {"dataframe.convert-string": False}


class FCONST:  # pylint: disable=too-few-public-methods
    """constants used throughout the package for file things"""

    UTF_8 = "utf-8"
    READ_ONLY = "r"
    NEWLINE_CHAR = "/n"
