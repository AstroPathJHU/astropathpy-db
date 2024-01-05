"""
Basic database utilities for setting up and launching queries.
"""

import SciServer.CasJobs as cj
import pathlib
from . import scifuncs as scf

class sciBase:
    """
    Class to create a login link to the database and other
    lowing lying interactions with CasJobs\ database utilities. 
    Base class for working with the db.
    """
    def __init__(
        self, database = 'wsi01', username=None,
        password=None, credential_filename=None):
        """
        Get the sciserver authentication key for a user. If no input is 
        added the script checks for a creds/sciserver_creds.txt and
        expects the file to have two lines: username, and password. 
        Optionally, one can input a username and password for the 
        sciserver or a credentials_filename.
        
        Args:
            username: the username for sciserver (default: None)
            password: the password for sciserver (default: None)
            credential_filename: the full path to a txt file with the username and password
                on two lines of the file.
        """
        #
        self.__sci_login(username, password, credential_filename)
        self.__database = database
        self.sql = ''

    @property 
    def database(self):
        """
        The database to interact with.
        """
        return self.__database

    @database.setter
    def database(self, value):
        self.sciBase_database_setter(value)
        
    def sciBase_database_setter(self, value):
        self.__database = value 
        # note that we don't update the mixing matrix; 
        # we can't be sure of user preference

    @staticmethod
    def __sci_login(username, password, credential_filename):
        scf.sci_login(username, password, credential_filename)

    @staticmethod
    def check_authentication():
        """
        Checks for access to the sciserver and throws and error
        if there is no access token.
        """
        scf.check_authentication()

    def query(self, sql = None, long = False):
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
    def dbstring(str):
        """
        A helper function that adds quotes to a string 
        used for easier function input.
        """
        return scf.dbstring(str)
