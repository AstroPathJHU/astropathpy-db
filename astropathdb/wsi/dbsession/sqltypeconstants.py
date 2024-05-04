""" data types for sqlalchemy things """


class SQLDCONST:  # pylint: disable=too-few-public-methods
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
