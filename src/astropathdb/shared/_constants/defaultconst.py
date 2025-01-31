"""default constants used throughout the package"""

from dataclasses import dataclass

from sidus.shared._constants import DCONST


@dataclass
class APDBREF:
    """defaults for database things"""

    ASTRO_DATABASE = "wsi01"
    SQL_QUERY = DCONST.EMPTY_STRING

    CREDS_FILEPATH = "../../../../scicreds/sciserver_creds.txt"

    GEOM_WKT_NAME = "wkt"
