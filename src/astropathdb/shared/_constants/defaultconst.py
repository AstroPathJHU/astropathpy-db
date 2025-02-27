"""default constants used throughout the package"""

from dataclasses import dataclass

from sidus.shared._constants import DCONST


@dataclass
class APDBREF:
    """defaults for database things"""

    WSI01 = "wsi01"
    SQL_QUERY = DCONST.EMPTY_STRING

    CREDS_FILEPATH = "../../../../scicreds/sciserver_wcreds.txt"

    GEOM_WKT_NAME = "wkt"


@dataclass
class ANALYSISREF:
    """Defaults for analysis"""

    DEFAULT_CUTOFFS = [7, 7]
    DEFAULT_FEATURE_GROUPS = {
        1: ["CD163;PDL1-", "Tumor;all", "Tumor;PDL1-"],
        2: [
            "Tumor;PDL1+;PDL1:1of3",
            "CD8FoxP3;all",
            "CD8FoxP3;PD1+;PD1:1of3",
            "CD8FoxP3;PD1+;PD1:2of3",
            "CD8FoxP3;PDL1-",
            "CD8FoxP3;PDL1+;PDL1:1of3",
            "CD8;PDL1+;PDL1:1of3",
        ],
    }
