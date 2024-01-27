"""
Basic database utilities for setting up and launching queries.
"""
import geopandas
import shapely
from . import scifuncs as scf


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
    ):
        """
        Get the sciserver authentication key for a user. If no input is
        added the script checks for a creds/sciserver_creds.txt and
        expects the file to have two lines: username, and password.
        Optionally, one can input a username and password for the
        sciserver or a credentials_filename.

        Args:
            username: the username for sciserver (default: None)
            password: the password for sciserver (default: None)
            credential_filename: the full path to a txt file with the
                username and password on two lines of the file.
        """
        #
        self.__sci_login(username, password, credential_filename)
        self.__database = database
        self.sql = ""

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
        self.database_setter(value)

    def database_setter(self, value):
        """
        sets the current active database for use.
        we use a separate setter function so that the setter
        can be overriden by child classes but we can still
        access the previous using 'super().database_setter(value)'.
        An alternative approach was to use @SciBase.database.setter
        in child classes to replace the setter, then access the
        intermediate parent setters using
        [parentclassname].database.fset(self, value). This had three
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

    @staticmethod
    def __sci_login(username, password, credential_filename):
        """
        private method to login to the SciServer. See the base
        function at sci_login for more details.

        Args:
            username: the username for sciserver (default: None)
            password: the password for sciserver (default: None)
            credential_filename: the full path to a txt file with the
                username and password on two lines of the file.
        """
        scf.sci_login(username, password, credential_filename)

    @staticmethod
    def check_authentication():
        """
        Checks for access to the sciserver and throws and error
        if there is no access token.
        """
        scf.check_authentication()

    def query(self, sql=None, long=False):
        """
        Queries a specified database with an input sql statement,
        optionally using a 'long' Cas.Jobs query.

        Args:
            sql: the sql statement to use
            long: logical to use a long cas jobs query or not (default = FALSE)
        """
        if sql is None:
            sql = self.sql
        else:
            self.sql = sql
        #
        return scf.query(self.__database, sql, long)

    @staticmethod
    def dbstring(sql_str):
        """
        A helper function that adds quotes to a string
        used for easier function input.

        Args:
            sql_str: a string to add quotes to when building a
                database query
        """
        return scf.dbstring(sql_str)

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
