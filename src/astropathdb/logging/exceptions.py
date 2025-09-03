"""astropathdb log exceptions"""

from typing import Union
from .astropathdb_logging import astropathdb_logger
from ._log_constants import EXCEPT, CASJOBSEXCEPT
from ..shared._constants import APDCONST


class CasJobsLoginError(ConnectionError):
    """Connection error for CasJobs login."""

    def __init__(self):
        astropathdb_logger.error(CASJOBSEXCEPT.LOGIN_ERROR)
        super().__init__(CASJOBSEXCEPT.LOGIN_ERROR)


class CasJobsIllegalFormatError(ValueError):
    """Illegal input format for CasJobs."""

    def __init__(self, accept_format: str):
        astropathdb_logger.error(
            CASJOBSEXCEPT.ILLEGAL_FORMAT_ERROR, accept_format
        )
        super().__init__(CASJOBSEXCEPT.ILLEGAL_FORMAT_ERROR % accept_format)


class CasJobsConnectionError(ConnectionError):
    """Connection error for CasJobs."""

    def __init__(self, status_code: int, data: Union[dict, str]):
        if isinstance(data, dict):
            datas = []
            for key, value in data.items():
                datas.append(f"     {key}: {value}")
            data = "\n".join(datas)
        astropathdb_logger.error(
            CASJOBSEXCEPT.HTTP_ERROR, str(status_code), data
        )
        super().__init__(CASJOBSEXCEPT.HTTP_ERROR % (status_code, data))


class CasJobsFuturesConnectionError(ConnectionError):
    """Connection error for CasJobs."""

    def __init__(self, errors: list[Exception]):
        astropathdb_logger.error(CASJOBSEXCEPT.FUTURES_ERROR, len(errors))
        super().__init__(CASJOBSEXCEPT.FUTURES_ERROR % len(errors))


class CasJobsConnectionRefusedError(ConnectionRefusedError):
    """Connection refused error for CasJobs."""

    def __init__(self, status_code: int, data: str):
        if isinstance(data, dict):
            datas = []
            for key, value in data.items():
                datas.append(f"     {key}: {value}")
            data = "\n".join(datas)
        astropathdb_logger.error(
            CASJOBSEXCEPT.STALE_TOKEN_ERROR, str(status_code), data
        )
        super().__init__(CASJOBSEXCEPT.STALE_TOKEN_ERROR % (status_code, data))


class InvalidSQLFormatError(TypeError):
    """Invalid SQL format error for CasJobs."""

    def __init__(self, sql):
        astropathdb_logger.error(
            CASJOBSEXCEPT.ILLEGAL_SQL_ERROR, sql, type(sql)
        )
        super().__init__(CASJOBSEXCEPT.ILLEGAL_SQL_ERROR % sql, type(sql))


class CredFileNotFoundError(FileNotFoundError):
    """Credential file input could not be identified."""

    def __init__(self, file_name: str):
        file_name = str(file_name)
        astropathdb_logger.error(EXCEPT.CREDS_FILE_NOT_FOUND, file_name)
        super().__init__(EXCEPT.CREDS_FILE_NOT_FOUND % file_name)


class InvalidCredsInputError(ValueError):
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


class InvalidPhenotypeFilterError(Exception):
    """Exception raised"""

    def __init__(self, database: str, ptype_filter: dict):
        astropathdb_logger.error(EXCEPT.INVALID_PHENOTYPE_FILTER, ptype_filter)
        astropathdb_logger.error(EXCEPT.STD_ASTROPATHDB_ERROR, database)
        super().__init__(f"database: {database}, ptype_filter: {ptype_filter}")


class InvalidPtypeFilterError(Exception):
    """Exception raised"""

    def __init__(self, database: str, ptype_filter: dict):
        astropathdb_logger.error(EXCEPT.INVALID_PTYPE_FILTER, ptype_filter)
        astropathdb_logger.error(EXCEPT.STD_ASTROPATHDB_ERROR, database)
        super().__init__(f"database: {database}, ptype_filter: {ptype_filter}")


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
            EXCEPT.STD_ASTROPATHDB_SAMPLE_ERROR, database, sampleid
        )
        pre = f"database: {database}, sampleid: {sampleid}"
        if post is not None:
            super().__init__(pre, post)
        else:
            super().__init__(pre)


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
