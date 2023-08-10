import pathlib
import SciServer.CasJobs as cj

def get_sci_auth(username=None, password=None, credential_filename=None):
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

