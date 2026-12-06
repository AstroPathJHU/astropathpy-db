"""default constants used throughout the package."""

from dataclasses import dataclass
from typing import ClassVar

from sidus.shared._constants import DCONST


@dataclass(frozen=True)
class HOTSPOTREF:
    """Fixed settings of the CD8 hotspot tables."""

    RANKING_PHENOTYPE: ClassVar[str] = "CD8"
    # the phenotype that sums every phenotype of the database
    POOLED_PHENOTYPE: ClassVar[str] = "all"
    TUMOR_FRACTION: ClassVar[tuple[float, float]] = (0.05, 1.0)
    ANNOTATION_FRACTION: ClassVar[float] = 0.25
    ANNOTATION_BUFFER: ClassVar[float] = 100.0
    QUANTILES: ClassVar[int] = 3
    # proportion mode: 'mrank' is the fraction 'p' of a sample's ranked fields
    MRANK: ClassVar[str] = "p"
    RUN: ClassVar[int] = 1
    # square pixels per density area unit: one square millimetre at 0.5 micron per pixel
    AREA_UNIT: ClassVar[float] = 4e6
    MYDB_TABLE_PREFIX: ClassVar[str] = "astropathdb_hotspot_"
    FIELD_COLUMNS: ClassVar[tuple[str, ...]] = (
        "sampleid",
        "hpfid",
        "annoarea",
        "primarea",
        "cellcount",
        "cell_d",
        "cellflux",
        "cellflux_d",
        "r",
        "p",
    )
    DENSITY_COLUMNS: ClassVar[tuple[str, ...]] = (
        "id",
        "sampleid",
        "mytype",
        "dens",
        "mrank",
        "run",
        "expression",
    )


@dataclass(frozen=True)
class APDBREF:
    """defaults for database things."""

    DEFAULT_DATABASE: ClassVar[str] = "apmifwsi001_DR2"
    SQL_QUERY: ClassVar[str] = DCONST.EMPTY_STRING

    CREDS_FILEPATH: ClassVar[str] = "../../../scicreds/sciserver_creds.txt"

    GEOM_WKT_NAME: ClassVar[str] = "wkt"
