"""Custom exceptions for the astropathdb package."""

from astropathdb.logging.exceptions._analysis import SurvivalCohortError
from astropathdb.logging.exceptions._base import (
    AstroPathError,
    AstroPathTypeError,
    AstroPathValueError,
)
from astropathdb.logging.exceptions._connection import (
    AstroPathAuthenticationError,
    AstroPathAuthenticationInputError,
    AstroPathCredentialsError,
    AstroPathCredentialStorageError,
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
    SampleImageNotFoundError,
)
from astropathdb.logging.exceptions._plotting import (
    CountTableError,
    DistanceProfileError,
    PlotExportError,
)

__all__ = (
    "AstroPathAuthenticationError",
    "AstroPathAuthenticationInputError",
    "AstroPathCredentialStorageError",
    "AstroPathCredentialsError",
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
    "CountTableError",
    "DatabaseNotValidError",
    "DistanceProfileError",
    "InvalidCellFilterError",
    "InvalidPhenotypeFilterError",
    "InvalidPtypeFilterError",
    "InvalidSQLFormatError",
    "PlotExportError",
    "SampleImageNotFoundError",
    "SurvivalCohortError",
)
