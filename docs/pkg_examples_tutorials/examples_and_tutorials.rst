.. _examples_and_tutorials:

=======================
Examples and Tutorials
=======================

These examples and tutorials introduce the core functionality of *astropathdb*. Full
descriptions of the functions, classes, and methods are in the :ref:`api` section of the
documentation.

.. note::

   - '*': Marks tutorials that have not been started.
   - '+': Marks tutorials that are in progress.

Connect to *AstroPath* & Load Sample Data
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

.. grid:: 1 3 3 3
   :gutter: 3

   .. grid-item-card::
      :img-top: connecting_to_astropath/imgs/astrodb_connection.png
      :link: connecting_to_astropath/connecting_with_astrodb
      :link-type: doc
      :text-align: center

      Connecting to *AstroPath* with :class:`.AstroDB`

   .. grid-item-card::
      :img-top: connecting_to_astropath/imgs/loading_astropath_sample_data.png
      :link: connecting_to_astropath/loading_astropath_sample_data
      :link-type: doc
      :text-align: center

      Loading *AstroPath* Sample Data

.. toctree::
   :hidden:
   :caption: Connect to *AstroPath* & Load Sample Data

   connecting_to_astropath/connecting_with_astrodb
   connecting_to_astropath/loading_astropath_sample_data


Basic Query Tutorials
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

.. grid:: 1 2 2 3
   :gutter: 3

   .. grid-item-card::
      :img-top: basic_raw_queries/imgs/raw_sql_queries.png
      :link: basic_raw_queries/query_with_raw_sql
      :link-type: doc
      :text-align: center

      Query the database with raw ``SQL``

   .. grid-item-card::
      :img-top: basic_orm_queries/imgs/orm_sql_queries.png
      :link: basic_orm_queries/query_with_sqlalchemy
      :link-type: doc
      :text-align: center

      Query the database with ``SQLAlchemy``

.. toctree::
   :hidden:
   :caption: Basic Query Tutorials

   basic_raw_queries/query_with_raw_sql
   basic_orm_queries/query_with_sqlalchemy
   basic_raw_queries/query_region_densities_with_raw_sql

Metrics
^^^^^^^^^^^^^^^^^^

.. list-table::

   * - :ref:`densities_example` +
   * - :ref:`densities_example` +
   * - :ref:`expression_histograms_example` +
   * - :ref:`tumor_distance_example` +
   * - :ref:`xy_expressions_example` +

.. toctree::
   :hidden:
   :caption: Metrics

   metrics/astropath
   metrics/densities
   metrics/expression_histograms
   metrics/tumor_distance
   metrics/xy_expressions


Spatial Clustering
^^^^^^^^^^^^^^^^^^

.. list-table::

   * - :ref:`quantized_grid_example` +
   * - :ref:`cd8_hotspots_survival_example` +
   * - :ref:`morans_i_example` +
   * - :ref:`donut_analysis_example`
   * - :ref:`normal_umap_example`

.. toctree::
   :hidden:
   :caption: Spatial Clustering

   spatial_clustering/quantized_grid
   spatial_clustering/cd8_hotspots_survival
   spatial_clustering/morans_i_v1
   spatial_clustering/donut_analysis
   data_clustering_approaches/normal_umap