:html_theme.sidebar_secondary.remove:

.. include:: ./defs/external_refs.txt


.. _astropathdb_home_page:

.. image:: ./_figs/astropathdb_logo.svg
   :alt: AstroPathdb
   :class: dark-light

=========================================================

.. image:: https://img.shields.io/badge/Python-3.10-3776AB?style=plastic&logo=python&logoColor=ffdd54
   :target: https://www.python.org
   :alt: Python 3.10


.. image:: https://img.shields.io/badge/Python-3.11-3776AB?style=plastic&logo=python&logoColor=ffdd54
   :target: https://www.python.org
   :alt: Python 3.11

-------------------------------------------------------------------------------

*astropathdb* is an analysis package developed to provide a user friendly 
API to query the |astropath| databases from the |sciserver|. The
|astropath| databases are a set of Microsoft SQL Server databases that
contain multispectral imaging data of whole slide specimens at single cell
resolution. This documentation contains a schema for the databases and some example
analyses using *astropathdb*.

The package is designed to help data scientists begin analyzing the |astropath| data in
|python| with limited initial SQL knowledge. Once more familar with the database
format we hope users will use the package to write their own SQL queries and
perform unique analyses.

-------------------------------------------------------------------------------

.. grid:: 1 2 2 4
   :gutter: 3

   .. grid-item-card:: :material-outlined:`info;2em;sd-text-primary` Introduction
      :link: intro/introduction
      :link-type: doc

      Learn about AstroPath,
      how get/set up data access, 
      and how to set up an environment.

   .. grid-item-card:: :material-outlined:`schema;2em;sd-text-primary` Schema
      :link: database_schema/database_schema
      :link-type: doc
      
      A complete database schema for the
      AstroPath databases.

   .. grid-item-card:: :material-outlined:`data_exploration;2em;sd-text-primary` Tutorials
      :link: pkg_examples_tutorials/examples_and_tutorials
      :link-type: doc
      
      Get started with some easy
      examples and tutorials!

   .. grid-item-card:: :material-outlined:`api;2em;sd-text-primary` API
      :link: _generated/index
      :link-type: doc
      
      A complete API documentation.

-------------------------------------------------------------------------------

To get started, head over to the :ref:`introduction`. Specifically, if using |astropath|
datasets you will need to create a |sciserver| account, sign in with it on the |astropath|
website and accept the data use agreement according to the directions in the
:ref:`where_to_start` section of the documentation. If using a local
dataset you can skip to the :ref:`installation instructions<astropathdbpy_install>`
and then head to the :ref:`examples_and_tutorials` or checkout the full :ref:`API<api>`.

|sciserver_compute| is a compute environment offered by the |sciserver| for public use.
For convenience, we have also included a brief introduction describing how to use
|sciserver_compute| to access our datasets, in the :ref:`creating_containers` section. 

This package is a part of the |sidus| ecosystem, which can be used more broadly
for datasets outside of |astropath|. In |sidus| we include some very basic
instructions on how to set up a local |jupyter| environment using |VSCode| in the
:ref:`sidus:setting_up_a_local_environment_doc` section. Those instructions are extended to
detail how we recommend logging into |sciserver| locally in the
:ref:`logging_into_sciserver_locally` section. 

-------------------------------------------------------------------------------

.. toctree::
   :hidden:
   :caption: Components

   intro/introduction
   database_schema/database_schema
   pkg_examples_tutorials/examples_and_tutorials

*astropathdb* API:
----------------------

*astropathdb* Modules
^^^^^^^^^^^^^^^^^^^^^^^

.. autoapisummary::

   astropathdb.db_io
   astropathdb.analysis
   astropathdb.tools
   astropathdb.plotting

.. toctree::
   :hidden:
   :caption: API

   API <_generated/index>
   