"""astropathdb warnings."""

import logging
import warnings
from collections.abc import Generator
from contextlib import contextmanager

from sidus.logging import warnings as sidus_warnings

from astropathdb.logging.astropathdb_logging import astropathdb_logger


@contextmanager
def astropathdb_warning(
    _logger: logging.Logger = astropathdb_logger,
) -> Generator[None, None, None]:
    """Temporarily redirect warnings to the package logger."""

    def astropathdb_show_warning(
        message: str,
        category: type[Warning],
        filename: str,
        lineno: int,
        _file: object | None = None,
        line: str | None = None,
    ) -> None:
        formatted_warning = warnings.formatwarning(message, category, filename, lineno, line)
        _logger.warning(formatted_warning)

    with warnings.catch_warnings():
        warnings.simplefilter("default")
        warnings.showwarning = astropathdb_show_warning
        yield


def deprecated_function(
    new_function: str, _logger: logging.Logger = astropathdb_logger
) -> None:
    """Decorator to mark a function as deprecated."""
    return sidus_warnings.deprecated_function(new_function, _logger)


def deprecated_arg_name(
    aliases: dict[str, str], _logger: logging.Logger = astropathdb_logger
) -> None:
    """Decorator to mark a argument as deprecated."""
    return sidus_warnings.deprecated_arg_name(aliases, _logger)


def deprecated_class(new_class: type, _logger: logging.Logger = astropathdb_logger) -> None:
    """Decorator to mark a class as deprecated."""
    return sidus_warnings.deprecated_class(new_class, _logger)
