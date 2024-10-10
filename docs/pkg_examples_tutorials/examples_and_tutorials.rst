.. _examples_and_tutorials:

=======================
Examples and Tutorials
=======================

Here we provided an introduction to some of the base classes. 
Full descriptions can be found in the API section of the documentation.

The primary elements of the API include :class:`.AstroDB` and
:class:`.AstroSample`. The examples in this section outline how to
create those objects and then how to use them to query the database.

.. note::
   
   - '*': Beside the names indicates tutorials that have not been started
   - '+': Indicates tutorials that are in progress

:class:`.AstroDB`
^^^^^^^^^^^^^^^^^^^

.. grid:: 1 3 3 3
   :gutter: 3

   .. grid-item-card:: 
      :img-top: astrodb/imgs/astrodb_connection.png
      :link: astrodb/connecting_with_astrodb
      :link-type: doc
      :text-align: center

      Connecting to *AstroPath* with :class:`.AstroDB` +

   .. grid-item-card:: 
      :img-top: astrodb/imgs/raw_sql_queries.png
      :link: astrodb/query_with_raw_sql
      :link-type: doc
      :text-align: center

      Raw SQL Queries *

   .. grid-item-card:: 
      :img-top: astrodb/imgs/orm_sql_queries.png
      :link: astrodb/query_with_sqlalchemy
      :link-type: doc
      :text-align: center

      ORM SQL Queries with ``sqlalchemy`` *
      
.. toctree::
   :hidden:
   :caption: AstroDB
   
   astrodb/connecting_with_astrodb
   astrodb/query_with_raw_sql
   astrodb/query_with_sqlalchemy
   astrodb/query_region_densities_with_raw_sql

:class:`.AstroSample`
^^^^^^^^^^^^^^^^^^^^^^

.. grid:: 1 2 2 3
   :gutter: 3

   .. grid-item-card:: 
      :img-top: astrosample/imgs/astrosample.png
      :link: astrosample/loading_an_astrosample
      :link-type: doc
      :text-align: center

      Loading an :class:`.AstroSample` +

   .. grid-item-card:: 
      :img-top: astrosample/imgs/loading_cell_data_with_astrosample.png
      :link: astrosample/load_images_with_astrosample
      :link-type: doc
      :text-align: center

      Load images with :class:`.AstroSample` +
   
   .. grid-item-card:: 
      :img-top: astrosample/imgs/loading_cell_data_with_astrosample.png
      :link: astrosample/load_annotations_with_astrosample
      :link-type: doc
      :text-align: center
      
      Load annotations with :class:`.AstroSample` +

   .. grid-item-card:: 
      :img-top: astrosample/imgs/loading_cell_data_with_astrosample.png
      :link: astrosample/load_cells_with_astrosample
      :link-type: doc
      :text-align: center

      Load cells with :class:`.AstroSample` +

.. toctree::
   :hidden:
   :caption: AstroSample
   
   astrosample/loading_an_astrosample
   astrosample/load_images_with_astrosample
   astrosample/load_annotations_with_astrosample
   astrosample/load_cells_with_astrosample


Plotting Elements
^^^^^^^^^^^^^^^^^^

.. list-table::
   :widths: 50

   * - :ref:`show_images_example` +
   * - :ref:`image_color_transformations_example` +
   * - :ref:`show_annotations_example` +
   * - :ref:`show_cells_example` +
   

.. toctree::
   :hidden:
   :caption: Plotting Elements

   plotting_elements/show_images
   plotting_elements/image_color_transformations
   plotting_elements/show_annotations
   plotting_elements/show_cells

Metrics
^^^^^^^^^^^^^^^^^^

.. list-table::

   * - :ref:`densities_example` +
   * - :ref:`expression_histograms_example` *
   * - :ref:`tumor_distance_example` *
   * - :ref:`xy_expressions_example` *

.. toctree::
   :hidden:
   :caption: Metrics

   metrics/densities
   metrics/expression_histograms
   metrics/tumor_distance
   metrics/xy_expressions

Geostatistics
^^^^^^^^^^^^^^^^^^

.. list-table::

   * - :ref:`g_function_example` *
   * - :ref:`k_function_example` *
   * - :ref:`kriging_example` *
   * - :ref:`variograms_example` *

.. toctree::
   :hidden:
   :caption: Geostatistics

   geostatistics/g_function
   geostatistics/k_function
   geostatistics/kriging
   geostatistics/variograms

Spatial Clustering
^^^^^^^^^^^^^^^^^^

.. list-table::

   * - :ref:`spatial_heatmaps_example` +
   * - :ref:`quantized_grid_example` +
   * - :ref:`morans_i_example` +
   * - :ref:`scan_statistics_example` *

.. toctree::
   :hidden:
   :caption: Spatial Clustering

   spatial_clustering/spatial_heatmaps
   spatial_clustering/quantized_grid
   spatial_clustering/morans_i
   spatial_clustering/scan_statistics

Data Clustering Approaches
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

.. list-table::

   * - :ref:`normal_umap_example` *
   * - :ref:`spatial_features_umap_example` *

.. toctree::
   :hidden:
   :caption: Data Clustering Approaches

   data_clustering_approaches/normal_umap
   data_clustering_approaches/spatial_features_umap

Experimental
^^^^^^^^^^^^^^^^

.. list-table::
   :width: 50

   * - :ref:`adding_tables_to_database_example` +
   * - :ref:`update_db_schema_example` +

.. toctree::
   :hidden:
   :caption: Experimental

   experimental/adding_tables_to_database
   experimental/update_db_schema
