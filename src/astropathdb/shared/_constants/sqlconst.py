"""constanst for using sqlalchemy"""

from dataclasses import dataclass


@dataclass
class SQLTYPECONST:
    """
    SQL data type constant names for sqlalchemy and
    astropath/sciserver compatibility
    """

    SQLALCHEMY = [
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
    MSSQL = ["bit", "real", "tinyint", "xml"]
    #
    GEOMETERY = "geometry"


@dataclass
class SQLINCONST:
    """
    sqlalchemy arg input constants
    """

    LITERAL_BINDS = "literal_binds"


@dataclass
class SQLQCONST:
    """
    sql query constants
    """

    SELECT = "SELECT"
    FROM = "FROM"
    WHERE = "WHERE"
    ORDERBY = "ORDER BY"
    AND = "AND"
    DISTINCT = "distinct"
    IN = "IN"
    EQUAL_TO = "="
    GREATER_THAN = ">"
    LESS_THAN = "<"
    GREATER_OR_EQUAL_TO = f"{GREATER_THAN}{EQUAL_TO}"
    LESS_OR_EQUAL_TO = f"{LESS_THAN}{EQUAL_TO}"

    SELECT_STAR_FROM = f"{SELECT} * {FROM} "


def _join_str(*args, sep: str = " ") -> str:
    """
    Join a lists of strings

    Args:
        args: Strings to join.
        sep: What to use to separate the strings.

    Returns:
        A joined string.
    """
    return sep.join(args)


@dataclass
class CASJOBSDCONST:
    """
    General data constants for submitting requests to ``CasJobs``
    """

    JOB_ID = "<job_id>"
    TABLENAME_ID = "<tablename>"
    HTTP_CODE_ID = "<code>"
    CONTEXT_ID = "<context>"
    TASKNAME_ID = "<taskname>"
    #
    DEFAULT_THREADS = 25
    DEFAULT_DATABASE = "MyDB"
    #
    # custom and default accept output formats
    #
    # for "application/json+array"
    #
    ACCEPT_PANDAS = "pandas"
    ACCEPT_JSON = "json"
    ACCEPT_DICT = "dict"
    ACCEPT_LIST = "list"
    ACCEPT_PANDAS_CONCAT = "pandas_concat"
    #
    ACCEPT_AS_JSON_ARRAY = (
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
    ACCEPT_CSV = "csv"
    ACCEPT_READABLE = "readable"
    ACCEPT_STRINGIO = "StringIO"
    ACCEPT_AS_TEXT = (ACCEPT_CSV, ACCEPT_READABLE, ACCEPT_STRINGIO)
    #
    # for "application/fits
    #
    ACCEPT_FITS = "fits"
    ACCEPT_BYTESIO = "BytesIO"
    ACCEPT_AS_FITS = (
        ACCEPT_FITS,
        ACCEPT_BYTESIO,
    )
    #
    DEFAULT_RETURNTYPE = ACCEPT_PANDAS
    #
    # For CasJobs input variables and fields
    #
    SCISCRIPT_PYTHON = "SciScript-Python.CasJobs."
    SCISCRIPT_PYTHON_COMPUTE = f"Compute.{SCISCRIPT_PYTHON}"
    TASKNAME = "TaskName"
    QUERY = "Query"
    #
    # CasJobs header contents
    #
    X_AUTH_TOKEN = "X-Auth-Token"
    CONTENT_TYPE = "Content-Type"
    CONTENT_JSON = "application/json"
    ACCEPT = "Accept"
    #
    # CasJobs return fields
    #
    RESULT = "Result"
    COLUMNS = "Columns"
    DATA = "Data"
    #


@dataclass
class CASJOBSEXCEPT:
    """
    Exception strings from ``SciScript-Python``
    """

    LOGIN_ERROR = "User token is not defined. First log into SciServer."
    ILLEGAL_FORMAT_ERROR = _join_str(
        "Error when executing query. Illegal format parameter specification: "
    )
    EXECUTE_QUERY_ERROR = "Error when executing query."
    HTTP_ERROR = _join_str(
        "Http Response from CasJobs API",
        f"returned status code {CASJOBSDCONST.HTTP_CODE_ID}:\n",
    )
    SESSION_NOT_CLOSED = "Http session from CasJobs API did not close"
    ILLEGAL_SQL_ERROR = _join_str(
        "Error when executing query. Illegal sql format specification",
        "Format must be a string or Iterable.",
    )
    STALE_TOKEN_ERROR = _join_str(
        "\nResponse indicates a stale authentication token.",
        "The token has been reset, please try to login again.",
        "\nEither using CasJobs.Authentication or by building a",
        "new astropathdb class object with appropriate credentials input.",
    )
