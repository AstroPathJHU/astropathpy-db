.. include:: ../defs/external_refs.txt

.. _data_reference_doc:

==============
Data Reference
==============

.. rst-class:: section-subtitle

Technical and scientific reference material.

This section is for looking up what the |astropath| databases hold: which datasets are
public, the tables and columns of each database, and what each measurement means. Start with
the :doc:`available_datasets`, then use the :ref:`database_schema_doc` and the
:ref:`measurement_definitions_doc` while writing queries.

.. grid:: 1 2 2 3
   :gutter: 3

   .. grid-item-card:: :material-outlined:`dataset;2em;sd-text-primary` Available Datasets
      :link: available_datasets
      :link-type: doc

      The public databases, with their tissue, imaging panel and data release.

   .. grid-item-card:: :material-outlined:`schema;2em;sd-text-primary` Database Schema
      :link: ../database_schema/_generated/database_schema
      :link-type: doc

      The tables of each database and the columns of each table.

   .. grid-item-card:: :material-outlined:`science;2em;sd-text-primary` Measurement Definitions
      :link: ../database_schema/_generated/measurement_definitions
      :link-type: doc

      The measurements of the databases, grouped by what they measure.

.. toctree::
   :hidden:

   available_datasets
   ../database_schema/_generated/database_schema
   ../database_schema/_generated/measurement_definitions
