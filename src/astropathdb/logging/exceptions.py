"""astropathdb log exceptions"""

from .astropathdb_logging import astropathdb_logger
from ._log_constants import EXCEPT
from ..shared._constants import APDCONST


class CredFileNotFoundError(Exception):
    """Credential file input could not be identified."""

    def __init__(self, file_name: str):
        astropathdb_logger.error(EXCEPT.CREDS_FILE_NOT_FOUND, file_name)
        super().__init__(file_name)


class InvalidCredsInputError(Exception):
    """Credentials were invalid."""

    def __init__(self):
        astropathdb_logger.error(EXCEPT.INVALID_CREDS_INPUT)
        super().__init__(EXCEPT.INVALID_CREDS_INPUT)


class DatabaseNotValidError(Exception):
    """The database is not initialized for access."""

    def __init__(self, database: str):
        astropathdb_logger.error(EXCEPT.DATABASE_NOT_INIT, database)
        super().__init__(database)


class AstroPathImageValueError(Exception):
    """
    General AstroPath Image Exceptions
    """

    def __init__(
        self,
        database: str,
        sampleid: int,
        level: int,
        post: str = None,
    ):
        astropathdb_logger.error(
            EXCEPT.STD_ASTROPATHDB_IMAGE_ERROR, database, sampleid, level
        )
        pre = f"database: {database}, sampleid: {sampleid}, level: {level}"
        if post is not None:
            super().__init__(pre, post)
        else:
            super().__init__(pre)


class InvalidImageQueryError(AstroPathImageValueError):
    """Called if there are not valid tiles in the query range."""

    def __init__(
        self,
        *args,
        x: tuple[int, int] = None,
        y: tuple[int, int] = None,
        **kwargs,
    ):
        if None not in (x, y):
            astropathdb_logger.error(EXCEPT.NO_VALID_TILES_IN_RANGE, x, y)
            super().__init__(*args, post=f"x: {x}, y: {y}", **kwargs)
        else:
            astropathdb_logger.error(EXCEPT.NO_VALID_TILES)
            super().__init__(*args, **kwargs)


class InvalidImageDataFrameError(AstroPathImageValueError):
    """Called if the image dataframe is not in the correct format."""

    def __init__(self, *args, **kwargs):
        astropathdb_logger.error(EXCEPT.IMG_DF_EMPTY)
        super().__init__(*args, **kwargs)


class InvalidImageKeyError(AstroPathImageValueError):
    """Called if the image key requested was invalid."""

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
        post: str = None,
    ):
        astropathdb_logger.error(
            EXCEPT.STD_ASTROPATHDB_ERROR, database, sampleid
        )
        pre = f"database: {database}, sampleid: {sampleid}"
        if post is not None:
            super().__init__(pre, post)
        else:
            super().__init__(pre)


class InvalidPhenotypeFilterError(AstroPathCellError):
    """Exception raised"""

    def __init__(self, *args, ptype_filter: dict, **kwargs):
        astropathdb_logger.error(EXCEPT.INVALID_PHENOTYPE_FILTER, ptype_filter)
        super().__init__(*args, **kwargs)


class InvalidPtypeFilterError(AstroPathCellError):
    """Exception raised"""

    def __init__(self, *args, ptype_filter: dict, **kwargs):
        astropathdb_logger.error(EXCEPT.INVALID_PTYPE_FILTER, ptype_filter)
        super().__init__(*args, **kwargs)


class InvalidCellFilterError(AstroPathCellError):
    """Exception raised"""

    def __init__(self, *args, cell_filter: str, **kwargs):
        #
        cell_filters = ",".join(APDCONST.CELL_FILTERS)
        #
        astropathdb_logger.error(EXCEPT.INVALID_CELL_FILTER, cell_filter)
        astropathdb_logger.error(EXCEPT.INVALID_CELL_FILTER_2, cell_filters)
        #
        post = " ".join(
            (
                f"cell_filter: {cell_filter} does not exist.\n ",
                f"Valid filters are {cell_filters}",
            )
        )
        super().__init__(*args, post=post, **kwargs)


class InvalidAnnotationFilterError(AstroPathCellError):
    """Exception raised"""

    def __init__(self, *args, anno_filter: str, **kwargs):
        #
        anno_filters = ",".join(APDCONST.ANNOTATION_FILTERS)
        #
        astropathdb_logger.error(EXCEPT.INVALID_ANNOTATION_FILTER, anno_filter)
        astropathdb_logger.error(
            EXCEPT.INVALID_ANNOTATION_FILTER_2, anno_filters
        )
        #
        post = " ".join(
            (
                f"annotation_filter: {anno_filter} does not exist.\n ",
                f"Valid filters are {anno_filters}",
            )
        )
        super().__init__(*args, post=post, **kwargs)
