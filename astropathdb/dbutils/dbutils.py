import SciServer.CasJobs as cj

def query(database = None, sql = '', long = False):
    """
    query queries a specified database with an input sql statement, 
        optionally using a 'long' Cas.Jobs query

    :param database: the database to use (e.g. 'wsi01')
    :param sql: the sql statement to use
    :param long: logical to use a long cas jobs query or not (default = FALSE)
    """
    dbcheckauthentication()
    #
    if long:
        if database is None:
            jobId = cj.SubmitJob(sql)
        else:
            jobId = cj.SubmitJob(sql, context = database)
        #
        df = cj.waitForJob(jobId, verbose = False)
        #
    else:
        if database is None:
            df = cj.executeQuery(sql)
        else:
            df = cj.executeQuery(sql, context = database)
    
    return(df)
        
def dbcheckauthentication():
    """
    dbcheckauthentication checks for access to the sciserver and throws and error
    if there is no access token 
    """
    token = cj.Authentication.getToken()
    #
    if token is None:
        raise Exception("""
                        Please use 
                        SciServer.CasJobs.Authentication.login(username, password)
                        to get an access token
                        """)
    
def dbstring(str):
    """
    dbstring is a helper function that adds quotes to a string 
    used for easier function input 
    """
    str = "'{0}'".format(str)
    return(str)