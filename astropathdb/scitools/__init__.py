"""
Basic database utilities for setting up and launching queries.
"""

import pathlib
import geopandas
import shapely
import sqlalchemy
import SciServer.CasJobs as cj


class SciBase:
    """
    Class to create a login link to the database and other
    lowing lying interactions with CasJobs/database utilities.
    Base class for working with the db.
    """

    def __init__(
        self,
        database="wsi01",
        username=None,
        password=None,
        credential_filename=None,
        db_connect=True,
    ):
        """
        Gets the sciserver authentication key for a user. If no input is
        added the script checks for a '_/astropathdb/creds/sciserver_creds.txt'
        and expects the file to have two lines: username, and password.
        Optionally, one can input a ``username`` and ``password`` for the
        sciserver or a ``credentials_filename``.

        Args:
            database: the database to link to (default: ``'wsi01'``)
            username: the username for sciserver (default: ``None``)
            password: the password for sciserver (default: ``None``)
            credential_filename: the full path to a .txt file with the
                username and password on two lines of the file.
            db_connect (bool): whether or not to build a database connection
        """
        #
        if db_connect:
            self.__sci_login(username, password, credential_filename)
        self.__database = database
        self.sql = ""
        self.sql_alchemy_contruct = None

    @property
    def database(self):
        """
        The database to interact with.
        """
        return self.__database

    @database.setter
    def database(self, value):
        """
        sets the database, see database_setter for more details.
        """
        self._database_setter(value)

    def _database_setter(self, value):
        """
        sets the current active database for use.
        we use a separate setter function so that the setter
        can be overriden by child classes but we can still
        access the previous using ``super().database_setter(value)``.
        An alternative approach was to use @SciBase.database.setter
        in child classes to replace the setter, then access the
        intermediate parent setters using
        ``[parentclassname].database.fset(self, value)``. This had three
        draw backs: first, this creates a new property in the child
        class vs. modifying the existing parent property; second,
        we have to import SciBase and the intermediate parent (where
        the setter was last redefined); finally, pylint couldn't
        find the member and threw a warning. We use this logic
        for other properties as well and refer here.

        Args:
            value: the new database to link to
        """
        self.__database = value

    def __sci_login(self, username, password, credential_filename):
        """
        private method to login to the SciServer. See the base
        function at sci_login for more details.

        Args:
            username: the username for sciserver (default: None)
            password: the password for sciserver (default: None)
            credential_filename: the full path to a txt file with the
                username and password on two lines of the file.
        """
        if self._check_authentication():
            return
        #
        if username is not None and password is not None:
            cj.Authentication.login(username, password)
            return
        #
        if credential_filename is not None:
            if isinstance(credential_filename, str):
                credential_filename = pathlib.Path(credential_filename)
            if not credential_filename.is_file():
                print("[credential_filename] added but file does not exist")
                return
        else:
            here = pathlib.Path(__file__).parent
            credential_filename = here / "../creds/sciserver_creds.txt"
        #
        if credential_filename.is_file():
            with open(credential_filename, "r", encoding="utf-8") as f:
                username = f.readline()
                password = f.readline()
            cj.Authentication.login(
                username.replace("/n", "").strip(),
                password.replace("/n", "").strip(),
            )
        else:
            print(
                """
                credentials file not attached to package, please use
                input a username AND password or a credential_filename
                """
            )

    def _check_authentication(self):
        """
        Checks for access to the sciserver and throws and error
        if there is no access token.
        """
        #
        if cj.Authentication.token.value is None:
            return False
        #
        return True

    def query(self, sql=None, long=False):
        """
        Queries a specified database with an input sql statement,
        optionally using a 'long' Cas.Jobs query.

        Args:
            sql: the sql statement to use
            long: logical to use a long cas jobs query or not (default = FALSE)
        """
        self.__handle_sql(sql)
        #
        if long:
            if self.__database is None:
                job_id = cj.submitJob(self.sql)
            else:
                job_id = cj.submitJob(self.sql, context=self.__database)
            #
            df = cj.waitForJob(job_id, verbose=False)
            #
        else:
            if self.__database is None:
                df = cj.executeQuery(self.sql)
            else:
                df = cj.executeQuery(self.sql, context=self.__database)

        return df

    def __handle_sql(self, sql=None):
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
            sql = self.sql
        #
        if not isinstance(sql, str):
            self.sql_alchemy_contruct = sql
            sql = str(
                sql.compile(
                    dialect=sqlalchemy.dialects.mssql.dialect(),
                    compile_kwargs={"literal_binds": True},
                )
            )
        #
        self.sql = sql

    def print_sql(self, sql=None):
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
        print(
            str(
                sql.compile(
                    dialect=sqlalchemy.dialects.mssql.dialect(),
                    compile_kwargs={"literal_binds": True},
                )
            )
        )
        #

    def print_sa_construct(self, sql=None):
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
        print(str(sql))
        #

    @staticmethod
    def dbstring(sql_str):
        """
        A helper function that adds quotes to a string
        used for easier function input.

        Args:
            sql_str: a string to add quotes to when building a
                database query
        """
        return f"'{sql_str}'"

    @staticmethod
    def convert_to_geom(df, column):
        """
        convert a pandas dataframe of geoseries data to a
        geopandas dataframe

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

    def gquery(self, sql=None, long=False):
        """
        Queries a specified database with an input sql statement,
        optionally using a 'long' Cas.Jobs query. Also does a
        geo conversion on the geometry column 'wkt'

        Args:
            sql: the sql statement to use
            long: logical to use a long cas jobs query or not (default = FALSE)
        """
        return self.convert_to_geom(self.query(sql, long), "wkt")

    def get_sql_table(self, table_name):
        """
        Selects a specified table from a database, optionally selecting
        only the topn rows or a specified set of columns

        Args:
            table_name: the name of the table to pull
            top_n: number of top lines to gather
            col_names: optional comma separated list of columns to include
        """
        #
        return self.query(f"SELECT * FROM {table_name}")
