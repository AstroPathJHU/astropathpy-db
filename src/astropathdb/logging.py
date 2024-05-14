"""
logging class for the package
"""

import logging


class EXCEPT:  # pylint: disable=too-few-public-methods
    """create error and warning messages"""

    #
    PACKAGE_NAME = "astropathdb"
    LOGGING_FORMAT = "%(name)s; %(levelname)s: %(message)s; %(asctime)s"
    #
    CREDS_FILE_NOT_FOUND = "[credential_filename] added but file does not exist"
    INVALID_CREDS_INPUT = " ".join(
        (
            "credentials file not attached to package, please use",
            "input a username AND password or input a credential_filename",
            "to attach to AstroPath database. Database will not be attached.",
        )
    )
    #
    DATABASE_NOT_INIT = "database %s not defined cannot load db sesssion"
    #
    BB_QUERY_EMPTY = "Query to determine bounding box returned empty"


def _set_log_level(log_level=None):
    """
    set the log level
    """
    if log_level is not None:
        logging.getLogger(EXCEPT.PACKAGE_NAME).setLevel(log_level)


def _set_log_formatting():
    """
    set the log formatting
    """
    formatter = logging.Formatter(EXCEPT.LOGGING_FORMAT)
    handler = logging.StreamHandler()
    handler.setFormatter(formatter)
    logging.getLogger(EXCEPT.PACKAGE_NAME).addHandler(handler)


astropathdb_logger = logging.getLogger(EXCEPT.PACKAGE_NAME)


def init_log(log_level):
    """
    set up the log for circuss
    """
    _set_log_level(log_level)
    _set_log_formatting()


init_log(logging.INFO)
