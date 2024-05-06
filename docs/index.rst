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


.. grid:: 2 3 3 4

   .. grid-item-card:: Introduction
      :link: intro/introduction
      :link-type: doc

      Some background stuff

   .. grid-item-card:: Schema
      :link: database_schema/schema
      :link-type: doc
      
      AstroPath Database Schema

   .. grid-item-card:: Examples and Tutorials
      :link: pkg_examples_tutorials/examples_and_tutorials
      :link-type: doc
      
      Examples and Tutorials

   .. grid-item-card:: API
      :link: _generated/astropathdb/index
      :link-type: doc
      
      API

.. toctree::
   :hidden:
   :caption: Components

   intro/introduction
   database_schema/schema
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

   