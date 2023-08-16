"""
Basic utility to make login into the database more streamlined
"""

import pathlib
import SciServer.CasJobs as cj

def getsciauth(username=None, password=None, credential_filename=None):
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
    if username is not None and password is not None:
        cj.Authentication.login(username, password)
    if credential_filename is not None:
        if not credential_filename.is_file():
            print("credential file name added but file does not exist")
            return
    else:
        here = pathlib.Path(__file__).parent
        credential_filename = here/"../creds/sciserver_creds.txt"
    if credential_filename.is_file():
        f = open(credential_filename, "r")
        username = f.readline()
        password = f.readline()
        f.close()
        cj.Authentication.login(username.replace('/n', '').strip(), password.replace('/n', '').strip())
    else: 
        print("credentials file not attached to package, please use input a username AND password or a credential_filename")
    #

