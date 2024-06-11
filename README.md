# astropathpy-db 
[![python](https://img.shields.io/badge/Python-3.9-3776AB.svg?style=flat&logo=python&logoColor=ffdd54)](https://www.python.org)
[![python](https://img.shields.io/badge/Python-3.10-3776AB?style=plastic&logo=python&logoColor=ffdd54)](https://www.python.org)
<br>
<br>
Data analysis package which provides user friendly access to the AstroPath databases in the SciServer using the CasJobs API. The full documentation for the package can be found
[here](https://laughing-adventure-mzoz3p7.pages.github.io/).

### Contributing
See the [Contributing Page](https://laughing-adventure-mzoz3p7.pages.github.io/intro/contributing.html) for details on how to contribute.

# Installation and Getting Started
## Installation
clone the repository with: <br>
```
git clone https://github.com/AstroPathJHU/astropathpy-db.git
```
navigate to the repository in a command prompt and use the following command to install:
```
pip install .
```

## Getting Started
Once the package is installed, the user should import one of the base classes to begin. All classes inherit the follow name - value paired inputs: 

- ```database```: the database to query from (default: `wsi01`)
- ```username```: `SciServer` username (Default: `None`)
- ```password```: `SciServer` password (Default: `None`)
- ```credential_filename```: a full path to a text file with the username and password on the first two lines

On initialization for every base class, we attempt to connect to the `SciServer`. By default the function searchs in the *./astropathdpy-db/scicreds/* folder for a *sciserver_creds.txt* file. This file should contain the user's `SciServer` username and password on lines 1 and 2 respectively. There is a template file loaded in the directory for convenience, the actual file itself is in the *.gitignore* file to prevent accidentally loading the credentials file to github. Note that the file must be present before `pip install` for it to be activated. 

The package provides two alternatives to using the default file. First, the user can add `username` AND `password` arguments. Second, the user can add the full path to a credentials file using the `credential_filename` argument. <br>

Thus an instance of any of the astropathdb classes can be initialized by:

```
className(<database = [database]>)
className(<database = [database]>, username = [username], password = [password])
className(<database = [database]>, credential_filename = [credential_filename])
```
with the `<>` surrounding the optional argument (`database`) in each parameter set denoted above. All other classes are defined with default parameters and should initialize as long as the user statisfies the credential requirements using one of those three options.