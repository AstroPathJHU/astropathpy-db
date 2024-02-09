BaseClasses
===============================================================================

Here we provided an introduction to some of the base classes. 
Full descriptions can be found in the API section of the documentation.


``SciBase`` Intro
-------------------------------------------------------------------------------

``SciBase`` is the base class for all objects in the package. It authenticates
a connection the `SciServer` through ``CasJobs``. Accessing this package
directly allows users to easily connect to a database and start querying the
data.

An instance of the ``SciBase`` class can be created using one of the following
commands, as described in the :ref:`install page<install py package>`.

.. code-block:: text

    astropathdb.SciBase(<database = [database]>)
    astropathdb.SciBase(<database = [database]>, username = [username], password = [password])
    astropathdb.SciBase(<database = [database]>, credential_filename = [credential_filename])

The ``<>`` surrounds the optional argument (``database``) in each parameter set denoted 
above. Once an instance of this class is created, the user has access to a few helpful
methods.

* ``query()``:
    * description: queries the database in either short or long format, a generic wrapper for ``CasJobs.executeQuery()``
    * params:
        * *sql*: is the sql query.
        * *long*: which specifies to run as a long Cas.Jobs query (default: ``False``)
    * examples:
        * ``sciBase.query('select * from dbo.phenotype')``
* ``dbstring()``:
    * description: is a helper function that adds quotes to a string used for easier function input

``WSI`` Intro
-------------------------------------------------------------------------------

The ``astropathdb.WSI`` class is awesome, try it out.

``SampleObj`` Intro
-------------------------------------------------------------------------------

The last class denoted here is the ``SampleObj`` class 
(all other class definitions can be found in the full documentation).

The ``astropathdb.SampleObj`` class is awesome, try it out.