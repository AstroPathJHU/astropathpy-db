"""
logging class for the package
"""

import logging


class EXCEPT:  # pylint: disable=too-few-public-methods
    """error and warning messages"""

    #
    PACKAGE_NAME = "astropathdb"
    STD_ASTROPATHDB_ERROR = "database: %s, sampleid: %s"
    STD_ASTROPATHDB_IMAGE_ERROR = "database: %s, sampleid: %s, level: %s"
    LOGGING_FORMAT = "%(name)s; %(levelname)s: %(message)s; %(asctime)s"
    #
    CREDS_FILE_NOT_FOUND = "".join(
        ("[credential_filename] added but file does not exist: %s",)
    )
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
    NO_VALID_TILES = "No valid tiles for sample and level in the database."
    #
    NO_VALID_TILES_IN_RANGE = "No valid tiles in range x: %s y: %s"
    #
    IMG_DF_EMPTY = " ".join(
        (
            "Image dataframe is empty, check the image query and that",
            "the image data exists for the sample and level in the",
            "databasec context.",
        )
    )
    #
    SPECIFY_IMAGE_KEY = " ".join(
        (
            "More than one image key found for sample.",
            "Please specify an image_key.",
        )
    )
    #
    INVALID_PHENOTYPE_FILTER = " ".join(
        (
            "Only one of 'val'/'ptype', or 'phenotype' should be",
            "specified. If using the 'phenotype' string use the 'phenotype'",
            "key. \nOtherwise use 'val' or 'ptype'. filter applied: %s",
        )
    )
    #
    INVALID_PTYPE_FILTER = " ".join(
        (
            "Both 'val' and 'ptype' were supplied to the filter,",
            "but they do not match. Either one key should be indicated",
            "or they should match. Filter applied: %s",
        )
    )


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


init_log(logging.ERROR)


class AstroPathImageValueError(Exception):
    """
    General AstroPath Image Exceptions
    """

    def __init__(
        self,
        database: str,
        sampleid: int,
        level: int,
        message: str = EXCEPT.STD_ASTROPATHDB_IMAGE_ERROR,
        post: str = None,
    ):
        astropathdb_logger.error(message, database, sampleid, level)
        pre = f"database: {database}, sampleid: {sampleid}, level: {level}"
        if post is not None:
            super().__init__(pre, post)
        else:
            super().__init__(pre)


class CredFileNotFoundError(Exception):
    """Exception raised"""

    def __init__(self, file_name: str):
        astropathdb_logger.error(EXCEPT.CREDS_FILE_NOT_FOUND, file_name)
        super().__init__(file_name)


class InvalidCredsInputError(Exception):
    """Exception raised"""

    def __init__(self):
        astropathdb_logger.error(EXCEPT.INVALID_CREDS_INPUT)
        super().__init__(EXCEPT.INVALID_CREDS_INPUT)


class InvalidImageQuery(AstroPathImageValueError):
    """Exception raised"""

    def __init__(
        self,
        *args,
        x: tuple[int, int] = None,
        y: tuple[int, int] = None,
        **kwargs,
    ):
        if None not in (x, y):
            astropathdb_logger.error(EXCEPT.NO_VALID_TILES_IN_RANGE, x, y)
            super().__init__(*args, x, y, post=f"x: {x}, y: {y}", **kwargs)
        else:
            astropathdb_logger.error(EXCEPT.NO_VALID_TILES)
            super().__init__(*args, **kwargs)


class InvalidImageDataFrame(AstroPathImageValueError):
    """Exception raised"""

    def __init__(self, *args, **kwargs):
        astropathdb_logger.error(EXCEPT.IMG_DF_EMPTY)
        super().__init__(*args, **kwargs)


class InvalidImageKeyError(AstroPathImageValueError):
    """Exception raised"""

    def __init__(self, *args, **kwargs):
        astropathdb_logger.error(EXCEPT.SPECIFY_IMAGE_KEY)
        super().__init__(*args, **kwargs)


class AstroPathCellError(Exception):
    """
    General AstroPath Cell Exceptions
    """

    def __init__(
        self,
        database: str,
        sampleid: int,
        message: str = EXCEPT.STD_ASTROPATHDB_ERROR,
        post: str = None,
    ):
        astropathdb_logger.error(message, database, sampleid)
        pre = f"database: {database}, sampleid: {sampleid}"
        if post is not None:
            super().__init__(pre, post)
        else:
            super().__init__(pre)


class InvalidPhenotypeFilterError(AstroPathImageValueError):
    """Exception raised"""

    def __init__(self, *args, ptype_filter: dict, **kwargs):
        astropathdb_logger.error(EXCEPT.INVALID_PHENOTYPE_FILTER, ptype_filter)
        super().__init__(*args, **kwargs)


class InvalidPtypeFilterError(AstroPathImageValueError):
    """Exception raised"""

    def __init__(self, *args, ptype_filter: dict, **kwargs):
        astropathdb_logger.error(EXCEPT.INVALID_PTYPE_FILTER, ptype_filter)
        super().__init__(*args, **kwargs)
