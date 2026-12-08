:html_theme.sidebar_secondary.remove:

.. include:: ./defs/external_refs.txt


.. _astropathdb_home_page:

.. image:: ./_figs/astropathdb_logo.svg
   :alt: AstroPathdb
   :class: dark-light

=========================================================

.. image:: https://img.shields.io/badge/Python-3.12-3776AB?style=plastic&logo=python&logoColor=ffdd54
   :target: https://www.python.org
   :alt: Python 3.12


.. image:: https://img.shields.io/badge/Python-3.13-3776AB?style=plastic&logo=python&logoColor=ffdd54
   :target: https://www.python.org
   :alt: Python 3.13

-------------------------------------------------------------------------------

*astropathdb* is an analysis package that provides a user-friendly
API to query the |astropath| databases from the |sciserver|. The
|astropath| databases are a set of Microsoft SQL Server databases that
contain multispectral imaging data of whole-slide specimens at single-cell
resolution. This documentation contains a schema for the databases and some example
analyses using *astropathdb*.

The package is designed to help data scientists begin analyzing the |astropath| data in
|python| with limited initial SQL knowledge. Once users are more familiar with the database
format, we hope they will use the package to write their own SQL queries and
perform unique analyses.

-------------------------------------------------------------------------------

.. grid:: 1 2 2 4
   :gutter: 3

   .. grid-item-card:: :material-outlined:`info;2em;sd-text-primary` Introduction
      :link: intro/introduction
      :link-type: doc

      Learn about AstroPath,
      how to get data access,
      and how to set up an environment.

   .. grid-item-card:: :material-outlined:`schema;2em;sd-text-primary` Schema
      :link: database_schema/_generated/database_schema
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

To get started, head over to the :ref:`Introduction<introduction_doc>`. To use |astropath|
datasets, you will need to create a |sciserver| account, sign in with it on the |astropath|
website, and accept the data use agreement as described in the
:ref:`where_to_start` section of the documentation. If using a local
dataset, you can skip to the :ref:`installation instructions<astropathdbpy_install>`
and then head to the :ref:`examples_and_tutorials` or check out the full :ref:`API<api>`.

|sciserver_compute| is a compute environment offered by the |sciserver| for public use.
For convenience, the :ref:`creating_containers` section briefly describes how to use
|sciserver_compute| to access our datasets.

This package is a part of the |sidus| ecosystem, which can be used more broadly
for datasets outside of |astropath|. The :ref:`sidus:setting_up_a_local_environment_doc`
section of the |sidus| documentation has some basic instructions on setting up a local
|jupyter| environment using |VSCode|. The :ref:`logging_into_sciserver_locally` section
extends those instructions with how we recommend logging into |sciserver| locally.

-------------------------------------------------------------------------------

.. toctree::
   :hidden:
   :caption: Components

   intro/introduction
   database_schema/_generated/database_schema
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
