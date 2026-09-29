"""Custom exceptions for the astropathdb package."""

from astropathdb.logging.exceptions._base import (
    AstroPathError,
    AstroPathTypeError,
    AstroPathValueError,
)
from astropathdb.logging.exceptions._connection import (
    AstroPathCredentialsError,
    AstroPathCredentialsFileNotFoundError,
    CasJobsConnectionError,
    CasJobsConnectionRefusedError,
    CasJobsFuturesConnectionError,
    CasJobsInvalidFormatError,
    CasJobsLoginError,
    CasJobsRequestError,
)
from astropathdb.logging.exceptions._database import (
    AstroPathDatabaseError,
    DatabaseNotValidError,
    InvalidCellFilterError,
    InvalidPhenotypeFilterError,
    InvalidPtypeFilterError,
    InvalidSQLFormatError,
)

__all__ = (
    "AstroPathCredentialsError",
    "AstroPathCredentialsFileNotFoundError",
    "AstroPathDatabaseError",
    "AstroPathError",
    "AstroPathTypeError",
    "AstroPathValueError",
    "CasJobsConnectionError",
    "CasJobsConnectionRefusedError",
    "CasJobsFuturesConnectionError",
    "CasJobsInvalidFormatError",
    "CasJobsLoginError",
    "CasJobsRequestError",
    "DatabaseNotValidError",
    "InvalidCellFilterError",
    "InvalidPhenotypeFilterError",
    "InvalidPtypeFilterError",
    "InvalidSQLFormatError",
)
