"""default constants used throughout the package."""

from dataclasses import dataclass
from typing import ClassVar

from sidus.shared._constants import DCONST


@dataclass(frozen=True)
class APDBREF:
    """defaults for database things."""

    DEFAULT_DATABASE: ClassVar[str] = "apmifwsi001_DR2"
    SQL_QUERY: ClassVar[str] = DCONST.EMPTY_STRING

    CREDS_FILEPATH: ClassVar[str] = "../../../scicreds/sciserver_creds.txt"

    GEOM_WKT_NAME: ClassVar[str] = "wkt"
