"""default constants used throughout the package."""

from collections.abc import Mapping
from dataclasses import dataclass
from types import MappingProxyType
from typing import ClassVar

from sidus.shared._constants import DCONST


@dataclass(frozen=True)
class APDBREF:
    """defaults for database things."""

    DEFAULT_DATABASE: ClassVar[str] = "apmifwsi001_DR2"
    SQL_QUERY: ClassVar[str] = DCONST.EMPTY_STRING

    CREDS_FILEPATH: ClassVar[str] = "../../../scicreds/sciserver_creds.txt"

    GEOM_WKT_NAME: ClassVar[str] = "wkt"


@dataclass(frozen=True)
class ANALYSISREF:
    """defaults for analysis things."""

    DEFAULT_CUTOFFS: ClassVar[tuple[int, ...]] = (7, 7)
    DEFAULT_FEATURE_GROUPS: ClassVar[Mapping[int, tuple[str, ...]]] = MappingProxyType(
        {
            1: ("CD163;PDL1-", "Tumor;all", "Tumor;PDL1-"),
            2: (
                "Tumor;PDL1+;PDL1:1of3",
                "CD8FoxP3;all",
                "CD8FoxP3;PD1+;PD1:1of3",
                "CD8FoxP3;PD1+;PD1:2of3",
                "CD8FoxP3;PDL1-",
                "CD8FoxP3;PDL1+;PDL1:1of3",
                "CD8;PDL1+;PDL1:1of3",
            ),
        }
    )
