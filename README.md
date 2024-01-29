# astropathpy-db 
[![python](https://img.shields.io/badge/Python-3.8-3776AB.svg?style=flat&logo=python&logoColor=ffdd54)](https://www.python.org)
<br>
<br>
Data analysis package which provides user friendly access to the AstroPath databases in the SciServer using the CasJobs API.

### Contributing
See the [Contributing Page](./docs/CONTRIBUTING.md#welcome-to-the-astropathdb-contributing-guide) for details on how to contribute.

### Documentation Note
  A full Sphinx generated API can be found in the html document located at: *./docs/.source/_build/html/index.html* (the repo will need to be checked out/downloaded to open it). Below is a short description copied from the Sphinx documentation on installing and getting started but will not always contain the lastest documentation. 

# Installation
clone the repository with: <br>
```
git clone https://github.com/AstroPathJHU/astropathpy-db.git
```
navigate to the repository in a command prompt and use the following command to install:
```
pip install .
```

# Getting Started
Once the package is installed, the user should import one of the base classes to begin. All classes inherit the follow name - value paired inputs: 

- ```database```: the database to query from (default: `wsi01`)
- ```username```: `SciServer` username (Default: `None`)
- ```password```: `SciServer` password (Default: `None`)
- ```credential_filename```: a full path to a text file with the username and password on the first two lines

On initialization for every base class, we attempt to connect to the `SciServer`. By default the function searchs in the *./astropathdb/creds/* folder for a *sciserver_creds.txt* file. This file should contain the user's `SciServer` username and password on lines 1 and 2 respectively. There is a template file loaded in the directory for convenience, the actual file itself is in the *.gitignore* file to prevent accidentally loading the credentials file to github. Note that the file must be present before `pip install` for it to be activated. 

The package provides two alternatives to using the default file. First, the user can add `username` AND `password` arguments. Second, the user can add the full path to a credentials file using the `credential_filename` argument. <br>

Thus an instance of any of the astropathdb classes can be initialized by:

```
className(<database = [database]>)
className(<database = [database]>, username = [username], password = [password])
className(<database = [database]>, credential_filename = [credential_filename])
```
with the `<>` surrounding the optional argument (`database`) in each parameter set denoted above. All other classes are defined with default parameters and should initialize as long as the user statisfies the credential requirements using one of those three options.

## `sciBase`

The most basic class is the `sciBase`, though most users will find that the `queriesBase` and the `sampleObj` entry points much more useful. 

An on instance of the `sciBase` class can be created using one of the following commands as noted above. This class has no other inputs.

```
astropathdb.dbutils.scitools.sciBase()
astropathdb.dbutils.scitools.sciBase(username = [username], password = [password])
astropathdb.dbutils.scitools.sciBase(credential_filename = [credential_filename])
```

Once an instance of this class is create, the user has access to a few helpful utilities:

- `query()`:
  - `description`: queries the database in either short or long format, a generic replacement for `SciServer.CasJobs.executeQuery` on the database in the `sciBase.database` variable
  - `params`:
    - `sql`: is the sql query. 
    - `long`: which specifies to run as a long `Cas.Jobs` query (default: `False`)
  - `examples`:
    - `sciBase.query('select * from dbo.phenotype')`
- `dbstring`
  - `description`: is a helper function that adds quotes to a string used for easier function input 

## `queriesBase`

On top of the `sciBase` we build the `queriesBase` (astropathdb.dbutils.queries.queriesBase`). This is the first entry point for most users. The unique class inputs are as follows (all of which save as public properties in the class):
- `outliers`: a comma separated string of outliers to exclude from analysis
- `tmax`: the minimum tissue area samples should have to be analyzed

This class contains a few more helpful utilities:

- `queriesBase.gettable(table_name, topn, colnames)`: get a table from the database using the defined input.
- `queriesBase.listprocedures()`: list all stored procedures in the database
- `queriesBase.listfunctions()`: list all functions in the database
- `queriesBase.getparams()`: get the parameters for a stored procedure or function as a table
- `queriesBase.samples`: a property with the samples included as a commas separated list (excluding patients based on the `outliers` and `tmax` inputs)
  - edited by providing a list of attribute, value pairs to the property
  - example: `queriesBase.samples(('attr', 'value'))`

## `sampleObj`

The last class denoted here is the `sampleObj` class (all other class definitions can be found in the full `pdoc` documentation file located at: *docs/astropathdb.html, see the note about the documentation above).

The `astropathdb.sample.sampleObj` class is awesome, try it out. 



