BaseClasses
===========

Here we provided an introduction to some of the base classes. Note the descriptions herein are not holtistic,
rather they are meant to be a starter guide, full descriptions can be found in the API section of the documentation.


sciBase Intro
------------------

The most basic class is the ``sciBase``, though most users will find that the ``queriesBase`` and the ``sampleObj`` 
entry points much more useful.

An instance of the ``sciBase`` class can be created using one of the following commands, as described in the *Introduction*. 
This class has no other inputs.

.. code-block:: text

    astropathdb.dbutils.scitools.sciBase()
    astropathdb.dbutils.scitools.sciBase(username = [username], password = [password])
    astropathdb.dbutils.scitools.sciBase(credential_filename = [credential_filename])

Once an instance of this class is created, the user has access to a few helpful utilities:

* ``query()``:
    * description: queries the database in either short or long format, a generic replacement for SciServer.CasJobs.executeQuery on the database in the sciBase.database variable
    * params:
        * *sql*: is the sql query.
        * *long*: which specifies to run as a long Cas.Jobs query (default: ``False``)
    * examples:
        * ``sciBase.query('select * from dbo.phenotype')``
* ``dbstring()``:
    * description: is a helper function that adds quotes to a string used for easier function input

queriesBase Intro
------------------

On top of the sciBase we build the ``queriesBase`` (``astropathdb.dbutils.queries.queriesBase``). 
This is the first entry point for most users. The unique class inputs are as follows 
(all of which save as public properties in the class):

* *outliers*: a comma separated string of outliers to exclude from analysis
* *tmax*: the minimum tissue area samples should have to be analyzed

This class contains a few more helpful utilities:

* ``queriesBase.gettable(table_name, topn, colnames)``: get a table from the database using the defined input.
* ``queriesBase.listprocedures()``: list all stored procedures in the database
* ``queriesBase.listfunctions()``: list all functions in the database
* ``queriesBase.getparams()``: get the parameters for a stored procedure or function as a table
* ``queriesBase.samples``: a property with the samples included as a commas separated list (excluding 
  patients based on the outliers and tmax inputs) edited by providing a list of attribute, value pairs to the property
    * example: queriesBase.samples(('attr', 'value'))

sampleObj Intro
------------------

The last class denoted here is the ``sampleObj`` class (all other class definitions can be found in the full documentation.

The ``astropathdb.sample.sampleObj`` class is awesome, try it out.