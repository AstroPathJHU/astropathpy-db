"""Errors while executing queries (not connection related).

Errors here are typically syntax errors. Connection errors can be found
in :mod:`~._connection`.
"""

from typing import ClassVar

from astropathdb.logging.exceptions._base import AstroPathError, AstroPathTypeError
from astropathdb.shared._constants import APDBWSICONST, APDCONST


class AstroPathDatabaseError(AstroPathError):
    """Raised when database-related errors occur, does not include connection errors."""

    SAMPLE_ERROR: ClassVar[str] = " [sampleid]:%r"
    ASTROPATH_ERROR: ClassVar[str] = "[AstroPath]"
    DATABASE_ERROR: ClassVar[str] = "[database]:%r"
    ERROR_WHILE_EXEC: ClassVar[str] = "Errors occurred while executing query in %s: %s."

    def __init__(
        self, msg: str, *, database: str | None = None, sampleid: int | str | None = None
    ) -> None:
        start_msg = (
            self.ASTROPATH_ERROR if database is None else self.DATABASE_ERROR % database
        )
        if sampleid is not None:
            start_msg += self.SAMPLE_ERROR % sampleid
        super().__init__(self.ERROR_WHILE_EXEC % (start_msg, msg))


class DatabaseNotValidError(AstroPathDatabaseError, LookupError):
    """The database is not initialized for access."""

    DATABASE_NOT_INITIALIZED: ClassVar[str] = (
        "Database %r is not defined, cannot load db session. The public databases are "
        "named <dataset>_<release> (%s) and the private wsiXX databases are also accepted. "
        "Check the Schema files in the astropathdb documentation for information on what "
        "databases are available."
    )

    def __init__(self, database: str) -> None:
        public_databases = ", ".join(APDBWSICONST.PUBLIC_DATABASES)
        super().__init__(
            self.DATABASE_NOT_INITIALIZED % (database, public_databases), database=database
        )


class SampleImageNotFoundError(AstroPathDatabaseError, LookupError):
    """The sample has no image tiles."""

    NO_IMAGE_TILES: ClassVar[str] = "The sample has no image tiles in %s"

    def __init__(self, table: str, *, database: str, sampleid: int | str) -> None:
        super().__init__(self.NO_IMAGE_TILES % table, database=database, sampleid=sampleid)


class InvalidSQLFormatError(AstroPathDatabaseError, TypeError):
    """Invalid SQL format error for CasJobs."""

    EXPECTED_SQL: ClassVar[str] = "a string, an SQLAlchemy clause, or a sequence of those"

    def __init__(self, sql: str, database: str | None = None) -> None:
        base = ("query input", self.EXPECTED_SQL, sql, type(sql).__name__)
        super().__init__(AstroPathTypeError.TYPE_ERROR % base, database=database)


class InvalidPhenotypeFilterError(AstroPathDatabaseError, ValueError):
    """Exception raised."""

    INVALID_FILTER: ClassVar[str] = (
        "Only one of 'val'/'ptype', or 'phenotype' should be"
        "specified. If using the 'phenotype' string use the 'phenotype'"
        "key. Otherwise use 'val' or 'ptype'. filter applied: %r."
    )

    def __init__(self, ptype_filter: dict, **kwargs) -> None:
        super().__init__(self.INVALID_FILTER % ptype_filter, **kwargs)


class InvalidPtypeFilterError(AstroPathDatabaseError, ValueError):
    """Exception raised."""

    INVALID_FILTER: ClassVar[str] = (
        "Both 'val' and 'ptype' were supplied to the filter,"
        "but they do not match. Either one key should be indicated"
        "or they should match. Filter applied: %r."
    )

    def __init__(self, ptype_filter: dict, **kwargs) -> None:
        super().__init__(self.INVALID_FILTER % ptype_filter, **kwargs)


class InvalidCellFilterError(AstroPathDatabaseError, ValueError):
    """Exception raised."""

    INVALID_FILTER: ClassVar[str] = (
        "The applied cell filter does not exist:%r. Valid cell filters are:%r."
    )

    def __init__(self, cell_filter: str, **kwargs) -> None:
        cell_filters = ",".join(APDCONST.CELL_FILTERS)
        super().__init__(
            InvalidCellFilterError.INVALID_FILTER % (cell_filter, cell_filters), **kwargs
        )
