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
    AstroPathCredentialDependencyError,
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

__all__ = (
    "AstroPathAuthenticationError",
    "AstroPathAuthenticationInputError",
    "AstroPathCredentialDependencyError",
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
    "DatabaseNotValidError",
    "InvalidCellFilterError",
    "InvalidPhenotypeFilterError",
    "InvalidPtypeFilterError",
    "InvalidSQLFormatError",
    "SampleImageNotFoundError",
    "SurvivalCohortError",
)
