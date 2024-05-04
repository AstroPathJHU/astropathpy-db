.. _astropathdb_home_page:

.. image:: ./_figs/astropathdb_logo.svg
   :alt: AstroPathdb

=========================================================

The AstroPath databases are a set of Microsoft SQL Server databases that contain multispectral 
imaging data of whole slide specimens at the single cell level. This documentation contains a 
schema for these databases and some examples for extracting data from the database for analysis 
using *astropathdb*. *astropathdb* is an analysis package developed to provide a user friendly 
api to query the AstroPath databases in the SciServer using the CasJobs API. The package's design
is to allow data scientists to begin analyzing the AstroPath data in python with limited initial 
SQL knowledge, as the data scientist becomes more familar with the database format they can then
use the package to write their own SQL queries and perform unique analyses.

To get started, head over to the :ref:`introduction` for a low down on the database. Alternatively 
jump straight into downloading and installing the *astropathdb* package with some directions 
on the :ref:`installation page<install py package>`.


.. image:: https://img.shields.io/badge/Python-3.11-3776AB?style=plastic&logo=python&logoColor=ffdd54
   :target: https://www.python.org
   :alt: Python Version 

.. toctree::
   :maxdepth: 2
   :caption: Introduction:

   intro/introduction

.. toctree::
   :maxdepth: 1
   :caption: Schema:

   database_schema/schema

.. toctree::
   :maxdepth: 2
   :caption: Examples and Tutorials:

   pkg_examples_tutorials/examples_and_tutorials

astropathdb API:
----------------------

.. autoapisummary::
   :recursive:

   astropathdb.annos
   astropathdb.dbutils
   astropathdb.geoms
   astropathdb.img
   astropathdb.sample
   astropathdb.wsi
   astropathdb.vistools

.. toctree::
   :maxdepth: 1
   :hidden:
   :caption: API

   API <_generated/astropathdb/index>
   _generated/astropathdb/annos/index
   _generated/astropathdb/dbutils/index
   _generated/astropathdb/geoms/index
   _generated/astropathdb/img/index
   _generated/astropathdb/sample/index
   _generated/astropathdb/wsi/index
   _generated/astropathdb/vistools/index

   