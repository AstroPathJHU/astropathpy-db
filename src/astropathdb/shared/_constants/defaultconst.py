"""default constants used throughout the package"""

from .dataconst import DCONST


class APDBREF:  # pylint: disable=too-few-public-methods
    """defaults for database things"""

    ASTRO_DATABASE = "wsi01"
    SQL_QUERY = DCONST.EMPTY_STRING

    CREDS_FILEPATH = "../../../../scicreds/sciserver_creds.txt"

    GEOM_WKT_NAME = "wkt"

    MIXING_MATRIX = {
        1: "#005592",  # "#0000FF" "#89CFF0","#005592"
        2: "#11FF00",  # "#7BC043",
        3: "#b3b300",  # "#FFF300" "#F4E76F" "#928600" "#FFFF00"
        4: "#D10000",  # "#FF0000" "#EE4035"
        5: "#923D00",  # "#de8f05" "#E8692B" "#F37736"
        6: "#00FFFF",  # "#2CBECC"
        7: "#cc00cc",  # "#e76ff4" "#FF00FF" "#B361B4"
        8: "#000000",
    }

    IMAGE_RESOLUTION_LEVEL = 4

    CONTRAST = 1
    SCALING = 150


class DREF:  # pylint: disable=too-few-public-methods
    """defaults for data things"""

    DEFAULT_DASK_PARITIONS = 4
