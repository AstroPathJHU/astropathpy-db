"""shared data constants for the package"""

from dataclasses import dataclass


@dataclass
class DCONST:
    """constants used throughout the package for data manipulation"""

    #
    DEFAULT_ID = "default"
    DASK_OBJECT_DTYPE = "object"
    DASK_AUTOCHUNK = "auto"
    DASK_CONVERT_STRING_FALSE = {"dataframe.convert-string": False}


@dataclass
class FCONST:
    """constants used throughout the package for file things"""

    UTF_8 = "utf-8"
    READ_ONLY = "r"
    NEWLINE_CHAR = "/n"
