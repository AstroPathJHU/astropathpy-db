"""Base exception classes for the astropathdb package."""

from typing import Any, ClassVar

from astropathdb.logging.astropathdb_logging import astropathdb_logger


class AstroPathError(Exception):
    """Base class for all exceptions in the astropathdb package."""

    def __init__(self, message: str) -> None:
        astropathdb_logger.error(message)
        super().__init__(message)


class AstroPathTypeError(AstroPathError, TypeError):
    """Base class for astropathdb type errors with consistent error logging.

    Args:
        argument_name: The name of the argument that caused the error.
        expected_type: The expected type of the argument.
        input_value: The value of the argument that caused the error.
        possible_type: The type of the argument that caused the error.
    """

    TYPE_ERROR: ClassVar[str] = (
        "Invalid input type for '%s'. Expected %s. Got '%s' of type '%s'."
    )

    def __init__(
        self,
        argument_name: str,
        expected_type: str,
        input_value: Any,
        possible_type: type | None = None,
    ) -> None:
        _type = possible_type if input_value is None else type(input_value).__name__
        base = (argument_name, expected_type, input_value, _type)
        super().__init__(self.TYPE_ERROR % base)


class AstroPathValueError(AstroPathError, ValueError):
    """Base class for all value exceptions in the astropathdb package."""

    def __init__(
        self, message: str, base: str | tuple[Any, ...] | list[Any] | None = None
    ) -> None:
        if base is None:
            super().__init__(message)
        else:
            base = base if isinstance(base, tuple | list) else (base,)
            super().__init__(message % base)
