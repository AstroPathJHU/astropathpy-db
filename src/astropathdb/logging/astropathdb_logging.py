"""logging class for the package."""

import logging

from astropathdb.logging._log_constants import LOGDEFS

astropathdb_logger = logging.getLogger(LOGDEFS.PACKAGE_NAME)


def init_log(log_level: int | None = None) -> None:
    """Set up the log for sidus.

    Args:
        log_level: the log level to set for the package logger
    """
    if log_level is not None:
        logging.getLogger(LOGDEFS.PACKAGE_NAME).setLevel(log_level)
    #
    formatter = logging.Formatter(LOGDEFS.LOGGING_FORMAT)
    handler = logging.StreamHandler()
    handler.setFormatter(formatter)
    logging.getLogger(LOGDEFS.PACKAGE_NAME).addHandler(handler)


init_log(logging.INFO)
