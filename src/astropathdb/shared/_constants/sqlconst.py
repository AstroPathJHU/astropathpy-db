"""constanst for using sqlalchemy"""


class SQLTYPECONST:  # pylint: disable=too-few-public-methods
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


class SQLINCONST:  # pylint: disable=too-few-public-methods
    """
    sqlalchemy arg input constants
    """

    LITERAL_BINDS = "literal_binds"


class SQLQCONST:  # pylint: disable=too-few-public-methods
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
