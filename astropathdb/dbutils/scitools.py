"""
basic database utilities for setting up and launching queries 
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
        self.__scilogin(username, password, credential_filename)
        self.__database = database

    @property 
    def database(self):
        return self.__database

    @database.setter
    def database(self, value):
        self.__database = value

    @staticmethod
    def __scilogin(username, password, credential_filename):
        scf.scilogin(username, password, credential_filename)

    @staticmethod
    def checkauthentication():
        scf.checkauthentication()

    def query(self, sql = '', long = False):
        return scf.query(self.__database, sql, long)

    @staticmethod
    def dbstring(str):
        return scf.dbstring(str)


    

    

    

