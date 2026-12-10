"""A direct SQL Server connection that writes tables without SciServer."""

import pandas as pd
from geopandas import GeoDataFrame
from sqlalchemy import MetaData, create_engine


class DirectSQLConnection:
    """Connect directly to an AstroPath SQL Server database to write tables.

    Writing requires database write permissions. Fill in ``creds`` with the
    'username', 'password', 'IP', and 'port' of the SQL Server before connecting.

    Examples:
        Write a table to the 'test' database:

        .. code-block:: python

            from astropathdb.db_io._direct_sql import DirectSQLConnection

            db = DirectSQLConnection()
            db.creds = {
                "username": "<username>",
                "password": "<password>",
                "IP": "<server>",
                "port": 1433,
            }
            db.open_connection(database="test")
            db.write_to_database(df, table_name="my_table")
    """

    def __init__(self) -> None:
        self.dbengine = None
        self.dbmeta = None
        self.creds = dict.fromkeys({"username", "password", "IP", "port"})

    def open_connection(self, database: str = "test") -> None:
        """Connect to a database with ``creds``.

        Sets ``dbengine`` to the SQLAlchemy engine and ``dbmeta`` to the database's
        reflected table metadata.

        Args:
            database: The database to connect to.
        """
        self.dbengine = create_engine(
            f"""mssql+pymssql://{self.creds["username"]}:{self.creds["password"]}@{
                self.creds["IP"]
            }:{self.creds["port"]}/{database}""",
        )
        self.dbmeta = MetaData()
        self.dbmeta.reflect(bind=self.dbengine)

    def write_to_database(
        self,
        data: pd.DataFrame | GeoDataFrame,
        table_name: str,
        if_exists: str = "append",
        *,
        index: bool = False,
    ) -> None:
        """Write a dataframe to a database table.

        Connects to the 'test' database if no connection is open. Geometries in a
        :class:`~geopandas.GeoDataFrame` are written as well-known text.

        Args:
            data: The data to write.
            table_name: The table to write to.
            if_exists: What to do if the table exists: 'fail', 'replace', or 'append'.
            index: Write the dataframe index as a column.
        """
        if self.dbengine is None:
            self.open_connection()
        #
        if isinstance(data, GeoDataFrame):
            data = GeoDataFrame.to_wkt(data)
        #
        data.to_sql(name=table_name, con=self.dbengine, if_exists=if_exists, index=index)
