.. include:: ../defs/external_refs.txt

.. _user_guide_doc:

==========
User Guide
==========

.. rst-class:: section-subtitle

Understand and use individual package capabilities.

This section is for anyone who can log into |sciserver| and wants to learn what the
|astropath| databases hold and how *astropathdb* reads them. Start with
:doc:`database_organization`, then work through the pages in order; each builds on the ones
before it.

.. grid:: 1 2 2 2
   :gutter: 3
   :class-row: justify-content-center

   .. grid-item-card:: :material-outlined:`schema;2em;sd-text-primary` Database Organization
      :link: database_organization
      :link-type: doc

      The databases, their main tables, and how the tables join.

   .. grid-item-card:: Connections and Configuration
      :img-top: imgs/astrodb_connection.png
      :link: connections_and_configuration
      :link-type: doc

      Connect with :class:`.AstroDB` and read the metadata tables.

   .. grid-item-card:: Querying with SQL
      :img-top: imgs/raw_sql_queries.png
      :link: querying_with_sql
      :link-type: doc

      Count, join, and compare cells with raw ``T-SQL``.

   .. grid-item-card:: Querying with SQLAlchemy
      :img-top: imgs/orm_sql_queries.png
      :link: querying_with_sqlalchemy
      :link-type: doc

      Build the same queries from ``SQLAlchemy`` constructs.

   .. grid-item-card:: Loading Sample Data
      :img-top: imgs/loading_astropath_sample_data.png
      :link: loading_sample_data
      :link-type: doc

      Load images, annotations, and cells into ``SpatialData``.

   .. grid-item-card:: :material-outlined:`layers;2em;sd-text-primary` SpatialData Integration
      :link: spatialdata_integration
      :link-type: doc

      Plot the elements, add shapes from a query, and zoom to single cells.

.. toctree::
   :hidden:

   database_organization
   connections_and_configuration
   querying_with_sql
   querying_with_sqlalchemy
   loading_sample_data
   spatialdata_integration
