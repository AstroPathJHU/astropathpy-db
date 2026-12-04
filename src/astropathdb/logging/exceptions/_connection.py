"""Connection-related exceptions."""

from typing import Any, ClassVar

from astropathdb.logging.exceptions._base import AstroPathError


class AstroPathConnectionError(AstroPathError, ConnectionError):
    """Base class for all connection exceptions in the astropathdb package."""

    def __init__(
        self, message: str, base: str | tuple[Any, ...] | list[Any] | None = None
    ) -> None:
        if base is None:
            super().__init__(message)
        else:
            base = base if isinstance(base, tuple | list) else (base,)
            super().__init__(message % base)

    def _format_json_dict_to_string(self, data: Any) -> Any:
        if not isinstance(data, dict):
            return data
        return "\n".join([f"\t{k}: {v}" for k, v in data.items()])


class CasJobsLoginError(AstroPathConnectionError):
    """Connection error for CasJobs login."""

    LOGIN_ERROR: ClassVar[str] = "User token is not defined. First log into SciServer."

    def __init__(self) -> None:
        super().__init__(self.LOGIN_ERROR)


class CasJobsInvalidFormatError(AstroPathConnectionError):
    """Illegal input format for CasJobs."""

    FORMAT_ERROR: ClassVar[str] = (
        "Error when executing query. Invalid format parameter specification: %s."
    )

    def __init__(self, accept_format: str) -> None:
        super().__init__(self.FORMAT_ERROR % accept_format)


class CasJobsRequestError(AstroPathConnectionError):
    """The request to CasJobs failed before any response was received."""

    REQUEST_ERROR: ClassVar[str] = (
        "Error when executing query. The request to the CasJobs API failed: %s"
    )

    def __init__(self, error: Exception) -> None:
        super().__init__(self.REQUEST_ERROR % error)


class CasJobsConnectionError(AstroPathConnectionError):
    """Connection error for CasJobs."""

    HTTP_ERROR: ClassVar[str] = (
        "Error when executing query. Http Response from CasJobs API returned "
        "status code: [%r].\n%r"
    )

    def __init__(self, status_code: int, data: dict | str) -> None:
        datas = self._format_json_dict_to_string(data)
        super().__init__(self.HTTP_ERROR % (status_code, datas))


class CasJobsFuturesConnectionError(AstroPathConnectionError):
    """Connection error for CasJobs."""

    FUTURES_ERROR: ClassVar[str] = "%d error(s) occurred while executing queries in parallel."

    def __init__(self, errors: list[Exception]) -> None:
        super().__init__(CasJobsFuturesConnectionError.FUTURES_ERROR % len(errors))


class CasJobsConnectionRefusedError(AstroPathConnectionError, ConnectionRefusedError):
    """Connection refused error for CasJobs."""

    STALE_ERROR: ClassVar[str] = (
        "Error when executing query. Http Response from CasJobs API returned "
        "status code: [%r].\n%s\nThis may indicate that the authentication token "
        "is stale. Use `AstroDB.sci_login()` to refresh the token. If the "
        "issue persists, try restarting the Python session or kernel."
    )

    def __init__(self, status_code: int, data: str | dict) -> None:
        datas = self._format_json_dict_to_string(data)
        super().__init__(self.STALE_ERROR % (status_code, datas))


class AstroPathCredentialsError(AstroPathConnectionError):
    """Credentials were invalid."""

    INVALID_CREDENTIALS_INPUT: ClassVar[str] = (
        "Credentials not found, please input a `username` & `password` or input "
        "a credential_filename to attach to AstroPath database. Database will not be attached."
    )

    def __init__(self) -> None:
        super().__init__(self.INVALID_CREDENTIALS_INPUT)


class AstroPathAuthenticationInputError(AstroPathConnectionError, ValueError):
    """Authentication inputs do not identify one usable source."""

    INPUT_ERROR: ClassVar[str] = "Authentication input is invalid: %s"

    def __init__(self, reason: str) -> None:
        super().__init__(self.INPUT_ERROR, reason)


class AstroPathAuthenticationError(AstroPathConnectionError):
    """SciServer authentication failed without exposing the upstream response."""

    AUTHENTICATION_ERROR: ClassVar[str] = (
        "SciServer authentication failed. Check the selected credentials or token."
    )

    def __init__(self) -> None:
        super().__init__(self.AUTHENTICATION_ERROR)


class AstroPathCredentialDependencyError(AstroPathConnectionError):
    """A credential feature requires an unavailable dependency or backend."""

    DEPENDENCY_ERROR: ClassVar[str] = "Credential dependency unavailable: %s"

    def __init__(self, reason: str) -> None:
        super().__init__(self.DEPENDENCY_ERROR, reason)


class AstroPathCredentialStorageError(AstroPathConnectionError):
    """An authorized keyring write failed after authentication."""

    STORAGE_ERROR: ClassVar[str] = (
        "Could not save credentials to keyring; the session is authenticated. "
        "The token was not exported to the environment."
    )

    def __init__(self) -> None:
        super().__init__(self.STORAGE_ERROR)
