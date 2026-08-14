"""logging class for the package."""

import logging

from astropathdb.logging._log_constants import LOGDEFS


def _set_log_level(log_level: int | None = None) -> None:
    """Set the log level."""
    if log_level is not None:
        logging.getLogger(LOGDEFS.PACKAGE_NAME).setLevel(log_level)


def _set_log_formatting() -> None:
    """Set the log formatting."""
    formatter = logging.Formatter(LOGDEFS.LOGGING_FORMAT)
    handler = logging.StreamHandler()
    handler.setFormatter(formatter)
    logging.getLogger(LOGDEFS.PACKAGE_NAME).addHandler(handler)


astropathdb_logger = logging.getLogger(LOGDEFS.PACKAGE_NAME)


def init_log(log_level: int = logging.ERROR) -> None:
    """Set up the log for circuss.

    Args:
        log_level: The level of logging to use.
    """
    _set_log_level(log_level)
    _set_log_formatting()


init_log(logging.ERROR)
