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

    SELECT_STAR_FROM = "SELECT * FROM "
