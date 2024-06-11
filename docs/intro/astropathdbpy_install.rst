.. _install py package:

=======================================
Getting Started With astropathdb-py
=======================================

Install astropathdb-py
======================================
To install the package, start by cloning the repository with:

.. code-block:: text

    git clone https://github.com/AstroPathJHU/astropathpy-db.git

Navigate to the repository in a command prompt and use the following to install:

.. code-block:: text

    pip install .

Getting Started
======================================

Once the package is installed, the user should import one of the base classes to 
begin. All classes have the following inputs (along with inputs for the respective class): 

- *database*: the database to query from (default: ``'wsi01'``)
- *username*: `SciServer` username (Default: ``None``)
- *password*: `SciServer` password (Default: ``None``)
- *credential_filename*: a full path to a text file with the username and password on the first two lines (Default: ``None``)

On initialization for every base class, we attempt to connect to the ``SciServer``. 
By default the function searchs in the *./astropathpy-db/scicreds/* folder for a 
*sciserver_creds.txt* file. This file should contain the user's ``SciServer`` 
username and password on lines 1 and 2 respectively. There is a template file loaded 
in the directory for convenience, the actual file itself is in the *.gitignore* file 
to prevent accidentally loading the credentials file to github. Note that the file 
must be present before ``pip install`` for it to be activated. 

The package provides two alternatives to using the default file. First, the user can 
add ``username`` AND ``password`` arguments. Second, the user can add the full path 
to a credentials file using the ``credential_filename`` argument.

Thus an instance of any of the astropathdb classes can be initialized by:

.. code-block:: text

    className(<database = [database]>)
    className(<database = [database]>, username = [username], password = [password])
    className(<database = [database]>, credential_filename = [credential_filename])

The ``<>`` surrounds the optional argument (``database``) in each parameter set denoted 
above. All other classes are defined with default parameters and should initialize as 
long as the user satisfies the credential requirements using one of those three options.

For a brief introduction to the base classes check the *BaseClasses* page of the introduction
and check out the full *API* for more detailed information.