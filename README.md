# astropathpy-db 
[![python](https://img.shields.io/badge/Python-3.8-3776AB.svg?style=flat&logo=python&logoColor=ffdd54)](https://www.python.org)
<br>
<br>
Data analysis package which provides user friendly access to the AstroPath databases in the SciServer using the CasJobs API. 


# Installation
clone the repository with: <br>
```
git clone: https://github.com/AstroPathJHU/astropathpy-db.git
```
navigate to the repository in a command prompt and use the following to install:
```
pip install .
```

# Getting Started
Once the package is installed, the user will need to connect to the SciServer with their credentials. 

The function ```astropathdb.dbutils.getsciauth()``` is designed to facilitate this. By default the function searchs in the *./astropathdb/creds/* folder for a *sciserver_creds.txt* file. This file should contain the user's `SciServer` username and password on lines 1 and 2 respectively. There is a template file loaded in the directory for convenience, the actual file itself is in the *.gitignore* file to prevent accidentally loading the credentials file to github. Note that the file must be present before `pip install` for it to be activated. 

There are two alternatives to using the default file. First, the user can add `username` and `password` arguments. Second, the user can add the full path to a credentials file using the `credential_filename` arguement. 

```
astropathdb.dbutils.getsciauth()
astropathdb.dbutils.getsciauth([username], [password])
astropathdb.dbutils.getsciauth([credential_filename])
```

Other basic functions include:
- `astropathdb.dbutils.dbutils.query(dbname, sql)`:
  - `description`: queries the database in either short or long format, a generic replacement for `SciServer.CasJobs.executeQuery`
  - `params`:
    - `dbname`: is the database name
    - `sql`: is the sql query. 
    - `long`: which specifies to run as a long `Cas.Jobs` query (default: `False`)
- `astropathdb.dbutils.dbqueries.gettable(dbname, tablename, topn = NULL, colnames = NULL)`:
  - `description`: selects a specified table from a database, optionally selecting only the topn rows or a specified set of columns
  - `params`:
    - `dbname`: the name of the wsi database to query from
    - `tablename`: the name of the table to pull
    - `topn`: number of top lines to gather
    - `colnames`: optional comma separated list of columns to include
- `astropathdb.dbutils.dbutils.dbstring(str)`:
  - `description`: is a helper function that adds quotes to a string used for easier function input 

  A full `pdoc` generated API can be found in the html document located at: docs/astropathdb.html (it will need to be downloaded and opened in a browser for it to render). 
