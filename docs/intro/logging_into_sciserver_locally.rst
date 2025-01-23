.. include:: ./../defs/external_refs.txt

.. _logging_into_sciserver_locally:

===============================
Logging into SciServer Locally
===============================

To get started using |astropath| locally, the first step is to set up an
environment and :ref:`pip install the package <astropathdbpy_install>`. The
:ref:`sidus:setting_up_a_local_environment_doc` section of the |sidus|
documentation provides a brief set of instructions for creating a |python|
environemnt, including installing |vscode|, setting up a |jupyter| Notebook,
setting up a |conda| environment, and introduces *pip* installs.

Once the package is installed, a connection to the |astropath| databases
can be created through the class :class:`.AstroDB`. On initialization of an
:class:`.AstroDB` instance, a connection to the |sciserver| is attempted. 

:class:`.AstroDB` accepts the following input to establish the connection:

.. code-block:: text

    AstroDB(<database = [database]>)
    AstroDB(<database = [database]>, username = [username], password = [password])
    AstroDB(<database = [database]>, credential_filename = [credential_filename])

with the ``<>`` surrounding the optional argument (``database``) in each parameter set denoted above.

- ``database``: the database to query from (default: ``'wsi01'``)
- ``username``: |sciserver| username (Default: ``None``)
- ``password``: |sciserver| password (Default: ``None``)
- ``credential_filename``: a full path to a text file with the username and password on the first two lines

Explicitly, the class takes in a named `database` *context* and accepts |sciserver|
credentials via `username` and `password` input or by reading the credentials from
a `credential_filename`. When not in |sciserver_compute|, the code searches for a
`credential_filename` at *./astropathdpy-db/scicreds/sciserver_creds.txt* by default.
Passing a `username` and `password` or a `credential_filename` will override this
behavior.

The `credential_filename`` itself should contain the user's |sciserver| username and
password on lines 1 and 2 respectively. There is a template file loaded in the
directory for convenience, the actual file itself is in the *.gitignore* file
to prevent accidentally loading the credentials file to github.