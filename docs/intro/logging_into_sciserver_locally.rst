.. include:: ./../defs/external_refs.txt

.. _logging_into_sciserver_locally:

===============================
Logging into SciServer Locally
===============================

Once the package is installed, the user should import one of the base classes to begin.
All classes inherit the follow name - value paired inputs: 

- ``database``: the database to query from (default: ``'wsi01'``)
- ``username``: |sciserver| username (Default: ``None``)
- ``password``: |sciserver| password (Default: ``None``)
- ``credential_filename``: a full path to a text file with the username and password on the first two lines

On initialization for every base class, we attempt to connect to the |sciserver|. By default we
searchs in the *./astropathdpy-db/scicreds/* folder for a *sciserver_creds.txt* file. This file
should contain the user's |sciserver| username and password on lines 1 and 2 respectively. There
is a template file loaded in the directory for convenience, the actual file itself is in the
*.gitignore* file to prevent accidentally loading the credentials file to github. Note that the
file must be present before ``pip install`` for it to be activated. 

The package provides two alternatives to using the default file. First, the user
can add ``username`` AND ```password``` arguments. Second, the user can add the
full path to a credentials file using the ``credential_filename`` argument.

Thus an instance of any of the *astropathdb* classes can be initialized by:

.. code-block:: text

    className(<database = [database]>)
    className(<database = [database]>, username = [username], password = [password])
    className(<database = [database]>, credential_filename = [credential_filename])

with the ``<>`` surrounding the optional argument (``database``) in each parameter set denoted above.
All other classes are defined with default parameters and should initialize as long as the user
statisfies the credential requirements using one of those three options.