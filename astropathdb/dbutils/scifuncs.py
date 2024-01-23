"""
Shared functions for sci server access. SciBase inherits these functions.
"""

import SciServer.CasJobs as cj
import pathlib


def sci_login(username, password, credential_filename):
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
    if username is not None and password is not None:
        cj.Authentication.login(username, password)
    if credential_filename is not None:
        if not credential_filename.is_file():
            print("credential file name added but file does not exist")
            return
    else:
        here = pathlib.Path(__file__).parent
        credential_filename = here / "../creds/sciserver_creds.txt"
    if credential_filename.is_file():
        f = open(credential_filename, "r")
        username = f.readline()
        password = f.readline()
        f.close()
        cj.Authentication.login(
            username.replace("/n", "").strip(), password.replace("/n", "").strip()
        )
    else:
        print(
            """
            credentials file not attached to package, please use 
            input a username AND password or a credential_filename
            """
        )


def check_authentication():
    """
    Checks for access to the sciserver and throws and error
    if there is no access token.
    """
    token = cj.Authentication.getToken()
    #
    if token is None:
        raise Exception(
            """
                        Please use 
                        SciServer.CasJobs.Authentication.login(username, password)
                        to get an access token
                        """
        )


def query(database, sql="", long=False):
    """
    Queries a specified database with an input sql statement,
    optionally using a 'long' Cas.Jobs query.

    Args:
        sql: the sql statement to use
        long: logical to use a long cas jobs query or not (default = FALSE)
    """
    # self.checkauthentication()
    #
    if long:
        if database is None:
            jobId = cj.submitJob(sql)
        else:
            jobId = cj.submitJob(sql, context=database)
        #
        df = cj.waitForJob(jobId, verbose=False)
        #
    else:
        if database is None:
            df = cj.executeQuery(sql)
        else:
            df = cj.executeQuery(sql, context=database)

    return df



def dbstring(str):
    """
    a helper function that adds quotes to a string
    used for easier function input
    """
    str = "'{0}'".format(str)
    return str

