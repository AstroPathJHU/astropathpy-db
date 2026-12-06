"""constanst for using sqlalchemy."""

from dataclasses import dataclass
from typing import ClassVar


@dataclass(frozen=True)
class SQLTYPECONST:
    """SQL type constants for sqlalchemy and astropath/sciserver compatibility."""

    SQLALCHEMY: ClassVar[list[str]] = [
        "int",
        "float",
        "bigint",
        "smallint",
        "varchar",
        "nvarchar",
        "binary",
        "decimal",
        "datetime",
        "date",
        "varbinary",
    ]
    #
    # data types specific for mssql
    #
    MSSQL: ClassVar[list[str]] = ["bit", "datetime2", "real", "tinyint", "xml"]
    #
    GEOMETERY: ClassVar[str] = "geometry"


@dataclass
class SQLINCONST:
    """sqlalchemy arg input constants."""

    LITERAL_BINDS: ClassVar[str] = "literal_binds"


@dataclass
class SQLQCONST:
    """sql query constants."""

    SELECT: ClassVar[str] = "SELECT"
    FROM: ClassVar[str] = "FROM"
    WHERE: ClassVar[str] = "WHERE"
    ORDERBY: ClassVar[str] = "ORDER BY"
    AND: ClassVar[str] = "AND"
    DISTINCT: ClassVar[str] = "distinct"
    IN: ClassVar[str] = "IN"
    EQUAL_TO: ClassVar[str] = "="
    GREATER_THAN: ClassVar[str] = ">"
    LESS_THAN: ClassVar[str] = "<"
    GREATER_OR_EQUAL_TO: ClassVar[str] = f"{GREATER_THAN}{EQUAL_TO}"
    LESS_OR_EQUAL_TO: ClassVar[str] = f"{LESS_THAN}{EQUAL_TO}"

    SELECT_STAR_FROM: ClassVar[str] = f"{SELECT} * {FROM} "


def _join_str(*args, sep: str = " ") -> str:
    """Join a lists of strings.

    Args:
        args: Strings to join.
        sep: What to use to separate the strings.

    Returns:
        A joined string.
    """
    return sep.join(args)


@dataclass
class CASJOBSDCONST:
    """General data constants for submitting requests to ``CasJobs``."""

    JOB_ID: ClassVar[str] = "<job_id>"
    TABLENAME_ID: ClassVar[str] = "<tablename>"
    HTTP_CODE_ID: ClassVar[str] = "<code>"
    CONTEXT_ID: ClassVar[str] = "<context>"
    TASKNAME_ID: ClassVar[str] = "<taskname>"
    #
    DEFAULT_THREADS: ClassVar[int] = 25
    DEFAULT_DATABASE: ClassVar[str] = "MyDB"
    #
    # custom and default accept output formats
    #
    # for "application/json+array"
    #
    ACCEPT_PANDAS: ClassVar[str] = "pandas"
    ACCEPT_JSON: ClassVar[str] = "json"
    ACCEPT_DICT: ClassVar[str] = "dict"
    ACCEPT_LIST: ClassVar[str] = "list"
    ACCEPT_PANDAS_CONCAT: ClassVar[str] = "pandas_concat"
    #
    ACCEPT_AS_JSON_ARRAY: ClassVar[tuple] = (
        ACCEPT_PANDAS,
        ACCEPT_JSON,
        ACCEPT_DICT,
        ACCEPT_LIST,
        ACCEPT_PANDAS_CONCAT,
        "application/json+array",
    )
    #
    # for "text/plain"
    #
    ACCEPT_CSV: ClassVar[str] = "csv"
    ACCEPT_READABLE: ClassVar[str] = "readable"
    ACCEPT_STRINGIO: ClassVar[str] = "StringIO"
    ACCEPT_AS_TEXT: ClassVar[tuple] = (ACCEPT_CSV, ACCEPT_READABLE, ACCEPT_STRINGIO)
    #
    # for "application/fits
    #
    ACCEPT_FITS: ClassVar[str] = "fits"
    ACCEPT_BYTESIO: ClassVar[str] = "BytesIO"
    ACCEPT_AS_FITS: ClassVar[tuple] = (
        ACCEPT_FITS,
        ACCEPT_BYTESIO,
    )
    #
    DEFAULT_RETURNTYPE: ClassVar[str] = ACCEPT_PANDAS
    #
    # For CasJobs input variables and fields
    #
    SCISCRIPT_PYTHON: ClassVar[str] = "SciScript-Python.CasJobs."
    SCISCRIPT_PYTHON_COMPUTE: ClassVar[str] = f"Compute.{SCISCRIPT_PYTHON}"
    TASKNAME: ClassVar[str] = "TaskName"
    QUERY: ClassVar[str] = "Query"
    #
    # CasJobs header contents
    #
    X_AUTH_TOKEN: ClassVar[str] = "X-Auth-Token"  # noqa: S105
    CONTENT_TYPE: ClassVar[str] = "Content-Type"
    CONTENT_JSON: ClassVar[str] = "application/json"
    ACCEPT: ClassVar[str] = "Accept"
    #
    # CasJobs return fields
    #
    RESULT: ClassVar[str] = "Result"
    COLUMNS: ClassVar[str] = "Columns"
    DATA: ClassVar[str] = "Data"
    #
    # CasJobs job status fields and codes
    #
    JOB_STATUS: ClassVar[str] = "Status"
    JOB_MESSAGE: ClassVar[str] = "Message"
    JOB_CANCELLED: ClassVar[int] = 3
    JOB_FAILED: ClassVar[int] = 4
    # Fields a finished job's status keeps; the rest, such as the login token in
    # 'Params', are dropped.
    JOB_STATUS_FIELDS: ClassVar[tuple[str, ...]] = (
        "JobID",
        JOB_STATUS,
        JOB_MESSAGE,
        "Rows",
        "TimeSubmit",
        "TimeStart",
        "TimeEnd",
    )
    #
    EXECUTE: ClassVar[str] = "executeQuery"
    POST: ClassVar[str] = "POST"
