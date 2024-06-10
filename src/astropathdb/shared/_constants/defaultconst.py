"""default constants used throughout the package"""

from .dataconst import DCONST


class APDBREF:  # pylint: disable=too-few-public-methods
    """defaults for database things"""

    DEFAULT_ASTRO_DATABASE = "wsi01"
    DEFAULT_SQL_QUERY = DCONST.EMPTY_STRING

    DEFAULT_CREDS_FILEPATH = "../../../../scicreds/sciserver_creds.txt"

    DEFAULT_GEOM_WKT_NAME = "wkt"

    DEFAULT_MIXING_MATRIX = [
        [0, "#0000FF"],
        [1, "#7BC043"],
        [2, "#F4E76F"],
        [3, "#EE4035"],
        [4, "#de8f05"],  # #E8692B #F37736
        [5, "#2CBECC"],
        [6, "#B361B4"],
        [7, "#000000"],
    ]

    DEFAULT_MIXING_MATRIX = [
        [0, "#89CFF0"],
        [1, "#7BC043"],
        [2, "#FFFF00"],
        [3, "#FF0000"],
        [4, "#de8f05"],  # #E8692B
        [5, "#00FFFF"],
        [6, "#FF00FF"],
        [7, "#000000"],
    ]

    DEFAULT_IMAGE_RESOLUTION_LEVEL = 4


class DREF:  # pylint: disable=too-few-public-methods
    """defaults for data things"""

    DEFAULT_DASK_PARITIONS = 4
