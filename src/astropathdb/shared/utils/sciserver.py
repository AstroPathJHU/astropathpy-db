"""
Basic database utilities for setting up and launching queries.
"""

from typing import Optional
from typing import Union
import pathlib

import pandas
import geopandas
import shapely
import sqlalchemy
import SciServer.CasJobs as cj

from ...logging import EXCEPT
from ...logging import astropathdb_logger
from .._constants import APDBREF
from .._constants import DCONST
from .._constants import FCONST
from .._constants import SQLINCONST
from .._constants import SQLQCONST


class SciBase:
    """Base class for working with the db.

    Class to create a login link to the database and other
    lowing lying interactions with CasJobs/database utilities.
    """

    def __init__(
        self,
        *args,
        database: str = APDBREF.DEFAULT_ASTRO_DATABASE,
        username: Optional[str] = None,
        password: Optional[str] = None,
        credential_filename: Optional[Union[str, pathlib.Path]] = None,
        db_connect: bool = True,
        **kwargs,
    ):
        """
        Gets the sciserver authentication key for a user. If no input is added
        the script checks for a '_/src/astropathdb/creds/sciserver_creds.txt'
        and expects the file to have two lines: username, and password.
        Optionally, one can input a ``username`` and ``password`` for the
        SciServer or a ``credentials_filename``.

        Args:
            database: the database to link to (default: ``'wsi01'``)
            username: the username for sciserver (default: ``None``)
            password: the password for sciserver (default: ``None``)
            credential_filename: the full path to a .txt file with the
                username and password on two lines of the file.
            db_connect: whether or not to build a database connection
        """
        #
        super().__init__(*args, **kwargs)
        #
        if db_connect:
            self.__sci_login(username, password, credential_filename)
        self.__database = database
        self.sql = APDBREF.DEFAULT_SQL_QUERY
        """
        This attribute stores the last run query.

        The attribute will store the string that was directly passed to the
        database. We can also set this attribute directly, with either a sql
        query as a string or an sqlalchemy construct, then run
        :meth:`~.SciBase.query`, without an ``sql`` argument, to pass the query
        to the database. In either case the attribute will revert to the string
        that was directly passed to the database.
        """
        self.sql_alchemy_contruct = None

    @property
    def database(self) -> str:
        """
        This stores the database to interact with.

        This is always used to stored the primary database. The property
        is set using a wrapper method :meth:`~.SciBase._database_setter`.
        See that method documentation for further details.
        """
        return self.__database

    @database.setter
    def database(self, value: str):
        self._database_setter(value)

    def _database_setter(self, value: str) -> None:
        """
        Sets the current active database for use.

        A separate setter method was used so that the setter can be overriden
        by child classes but we can still access the previous using
        ``super().database_setter(value)``.

        An alternative approach was to use @SciBase.database.setter in child
        classes to replace the setter, then access the intermediate parent
        setters using ``[parentclassname].database.fset(self, value)``. This had
        three draw backs: first, this creates a new property in the child
        class vs. modifying the existing parent property; second,
        we have to import SciBase and the intermediate parent (where
        the setter was last redefined); finally, pylint couldn't
        find the member and threw a warning. We use this logic
        for other properties as well and refer here for rationale.

        Args:
            value: the new database to link to
        """
        self.__database = value

    def _check_authentication(self) -> bool:
        """
        Checks for access to the sciserver.
        """
        #
        if cj.Authentication.token.value is None:
            return False
        #
        return True

    def __sci_login(
        self,
        username: Optional[str] = None,
        password: Optional[str] = None,
        credential_filename: Optional[Union[str, pathlib.Path]] = None,
    ) -> None:
        """
        Private method to login to the SciServer.

        First, checks for an authentication token. If no token, looks, in order
        for username / password, creds file from input, creds file at default
        location ('_/src/astropathdb/creds/sciserver_creds.txt'). Returns a
        warning if it fails.

        Args:
            username: the username for sciserver (default: None)
            password: the password for sciserver (default: None)
            credential_filename: the full path to a txt file with the
                username and password on two lines of the file.
        """
        #
        # first check if we have already authenticated
        #
        if self._check_authentication():
            return
        #
        # if provided, login with supplied creds
        #
        if username is not None and password is not None:
            cj.Authentication.login(username, password)
            return
        #
        # if no input, try to determine the path to creds file.
        #
        if credential_filename is not None:
            if isinstance(credential_filename, str):
                credential_filename = pathlib.Path(credential_filename)
            if not credential_filename.is_file():
                astropathdb_logger.warning(EXCEPT.CREDS_FILE_NOT_FOUND)
                return
        else:
            here = pathlib.Path(__file__).parent
            credential_filename = here / APDBREF.DEFAULT_CREDS_FILEPATH
        #
        # if creds file exists use it otherwise pass a warning.
        #
        if credential_filename.is_file():
            with open(
                credential_filename, FCONST.READ_ONLY, encoding=FCONST.UTF_8
            ) as f:
                username = f.readline()
                password = f.readline()
            cj.Authentication.login(
                username.replace(
                    FCONST.NEWLINE_CHAR, DCONST.EMPTY_STRING
                ).strip(),
                password.replace(
                    FCONST.NEWLINE_CHAR, DCONST.EMPTY_STRING
                ).strip(),
            )
        else:
            astropathdb_logger.warning(EXCEPT.INVALID_CREDS_INPUT)

    @staticmethod
    def __sql_compile(sql: sqlalchemy.sql.expression.ClauseElement) -> str:
        """run the sqlalchemy compile method on an sql input."""
        return str(
            sql.compile(
                dialect=sqlalchemy.dialects.mssql.dialect(),
                compile_kwargs={SQLINCONST.LITERAL_BINDS: True},
            )
        )

    def __handle_sql(
        self,
        sql: Optional[
            Union[str, sqlalchemy.sql.expression.ClauseElement]
        ] = None,
    ) -> None:
        """
        Handle the sql argument for :meth:`~.SciBase.query`.

        Will get the sql statement from :attr:`~.SciBase.sql` if no statment
        is supplied. If the statement is not a string, we assume that it is
        an SQLAlchemy construct, we extract the string and store it in
        :attr:`~.SciBase.sql`.

        Args:
            sql: the sql statement as a string or sqlalchemy construct
        """
        if sql is None:
            sql = self.sql
        #
        if not isinstance(sql, str):
            self.sql_alchemy_contruct = sql
            sql = self.__sql_compile(sql)
        #
        self.sql = sql

    def query(
        self,
        sql: Optional[
            Union[str, sqlalchemy.sql.expression.ClauseElement]
        ] = None,
        long: Optional[bool] = False,
        db: str = None,
    ) -> pandas.DataFrame:
        """
        Queries a specified database with an input sql statement.

        Optionally using a 'long' ``Cas.Jobs`` query. Note that the 'long'
        query through ``Cas.Jobs`` has some subtle intricacies, see the
        ``Cas.Jobs`` documentation for more details.

        Args:
            sql: the sql statement to use
            long: logical to use a long cas jobs query or not
                (default = ``FALSE`` )
            db: database context (example: "MyDB")
        """
        self.__handle_sql(sql)
        #
        if long:
            if db is not None:
                job_id = cj.submitJob(self.sql, context=db)
            else:
                job_id = cj.submitJob(self.sql, context=self.__database)
            df = cj.waitForJob(job_id, verbose=False)
        else:
            if db is not None:
                df = cj.executeQuery(self.sql, context=db)
            else:
                df = cj.executeQuery(self.sql, context=self.__database)

        return df

    def print_sql(self, sql=None, construct: Optional[bool] = False) -> None:
        """
        handle the sql argument for the 'query' method.
        Will get the sql statement from 'self.sql' if no
        statment is applied. If the statement is not a string,
        we assume that it is an SQLAlchemy object, we extract
        the string and return it.

        Args:
            sql: the sql statement to use as a string or sqlalchemy
                construct
        """
        if sql is None:
            sql = self.sql_alchemy_contruct
        #
        if construct:
            print(str(sql))
        else:
            print(self.__sql_compile(sql))
        #

    @staticmethod
    def dbstring(sql_str: str) -> str:
        """
        A helper function that wraps quotes to a string.

        This can be used for passing strings into the sql statement.

        Args:
            sql_str: a string to add quotes to when building a
                database query
        """
        return f"'{sql_str}'"

    @staticmethod
    def convert_to_geom(df, column: str) -> geopandas.GeoDataFrame:
        """
        convert a pandas dataframe of geoseries data to a geopandas dataframe.

        Args:
            df: the input data frame
            column: the column with the geoseries data
        """
        #
        geom = geopandas.GeoDataFrame(
            df, geometry=df[column].apply(shapely.wkt.loads)
        )
        #
        return geom

    def gquery(
        self,
        sql: Optional[
            Union[str, sqlalchemy.sql.expression.ClauseElement]
        ] = None,
        long: Optional[bool] = False,
    ) -> geopandas.GeoDataFrame:
        """
        Queries a specified database with an input sql statement,
        optionally using a 'long' Cas.Jobs query. Also does a
        geo conversion on the geometry column 'wkt'

        Args:
            sql: the sql statement to use
            long: logical to use a long cas jobs query or not (default = FALSE)
        """
        return self.convert_to_geom(
            self.query(sql, long), APDBREF.DEFAULT_GEOM_WKT_NAME
        )

    def get_sql_table(self, table_name: str) -> pandas.DataFrame:
        """
        Selects a specified table from a database.

        Converts all columns to lowercase.

        Args:
            table_name: the name of the table to pull
        """
        #
        df = self.query(f"{SQLQCONST.SELECT_STAR_FROM}{table_name}")
        df.columns = map(str.lower, df.columns)
        return df
