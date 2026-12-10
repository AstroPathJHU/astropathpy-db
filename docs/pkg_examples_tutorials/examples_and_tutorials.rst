:orphan:

.. _examples_and_tutorials:

=======================
Examples and Tutorials
=======================

These examples and tutorials introduce the core functionality of *astropathdb*. Full
descriptions of the functions, classes, and methods are in the :ref:`api` section of the
documentation.

Connect to *AstroPath* & Load Sample Data
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

.. grid:: 1 3 3 3
   :gutter: 3

   .. grid-item-card::
      :img-top: ../user_guide/imgs/astrodb_connection.png
      :link: ../user_guide/connections_and_configuration
      :link-type: doc
      :text-align: center

      Connecting to *AstroPath* with :class:`.AstroDB`

   .. grid-item-card::
      :img-top: ../user_guide/imgs/loading_astropath_sample_data.png
      :link: ../user_guide/loading_sample_data
      :link-type: doc
      :text-align: center

      Loading *AstroPath* Sample Data


Basic Query Tutorials
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

.. grid:: 1 2 2 3
   :gutter: 3

   .. grid-item-card::
      :img-top: ../user_guide/imgs/raw_sql_queries.png
      :link: ../user_guide/querying_with_sql
      :link-type: doc
      :text-align: center

      Query the database with raw ``SQL``

   .. grid-item-card::
      :img-top: ../user_guide/imgs/orm_sql_queries.png
      :link: ../user_guide/querying_with_sqlalchemy
      :link-type: doc
      :text-align: center

      Query the database with ``SQLAlchemy``

   .. grid-item-card::
      :img-top: ../user_guide/imgs/raw_sql_queries.png
      :link: ../tutorials/query_region_densities_with_raw_sql
      :link-type: doc
      :text-align: center

      Query region densities with raw ``SQL``

Metrics
^^^^^^^^^^^^^^^^^^

.. grid:: 1 2 2 3
   :gutter: 3

   .. grid-item-card:: Compare Cell Densities Across Treatment Types
      :img-top: ../tutorials/imgs/densities_card.png
      :link: ../tutorials/cellular_composition_and_density
      :link-type: doc
      :text-align: center

      See which cell types are denser in responders than in non-responders, inside and outside
      the tumor.

   .. grid-item-card:: Understanding Expression Distributions
      :img-top: ../tutorials/imgs/expression_histograms_card.png
      :link: ../tutorials/expression_histograms
      :link-type: doc
      :text-align: center

      See how a marker's intensity is spread across a cohort and where positive cells separate
      from negative ones.

   .. grid-item-card:: Profile Cell Density Around the Tumor Boundary
      :img-top: ../tutorials/imgs/tumor_distance_card.png
      :link: ../tutorials/spatial_analysis
      :link-type: doc
      :text-align: center

      See how far each cell type reaches into the tumor and how that differs between responders
      and non-responders.

   .. grid-item-card:: Assess Expression Co-Variance
      :img-top: ../tutorials/imgs/xy_expressions_card.png
      :link: ../tutorials/xy_expressions
      :link-type: doc
      :text-align: center

      Explore how two markers correlate.


Spatial Clustering
^^^^^^^^^^^^^^^^^^

.. grid:: 1 2 2 3
   :gutter: 3

   .. grid-item-card:: PD-1 and PD-L1 in CD8 Hotspots and Overall Survival in Lung Cancer
      :img-top: ../examples/clinical_associations/imgs/cd8_hotspots_survival_card.png
      :link: ../examples/clinical_associations/cd8_hotspots_survival
      :link-type: doc
      :text-align: center

      Learn whether PD-1 and PD-L1 in a sample's densest CD8 fields track with overall
      survival.

   .. grid-item-card:: Locate CD8 Hotspots Across a Slide
      :img-top: ../examples/spatial_organization/imgs/quantized_grid_card.png
      :link: ../examples/spatial_organization/quantized_grid
      :link-type: doc
      :text-align: center

      Find where CD8 cells concentrate on a slide and which marker densities there separate
      patient groups.

   .. grid-item-card:: Measure Clustering of Cell Types Across Tissue Regions
      :img-top: ../examples/spatial_organization/imgs/morans_i_v1_card.png
      :link: ../examples/spatial_organization/morans_i_v1
      :link-type: doc
      :text-align: center

      See whether regions rich in CD8 or tumor cells group together, and how that changes with
      region size.

   .. grid-item-card:: Map Where Marker-Positive Cells Cluster
      :img-top: ../examples/spatial_organization/imgs/morans_i_v2_card.png
      :link: ../examples/spatial_organization/morans_i_v2
      :link-type: doc
      :text-align: center

      Map where cells cluster on slides by marker, and see how strongly each sample's cells
      cluster.

   .. grid-item-card:: The Diversity of Niches Unlocking Treatment Sensitivity (DONUTS)
      :img-top: ../examples/cellular_neighborhoods/imgs/donut_analysis_card.png
      :link: ../examples/cellular_neighborhoods/donut_analysis
      :link-type: doc
      :text-align: center

      Find the neighborhoods that resemble those around rare CD8FoxP3 cells, even where few
      such cells were imaged.

   .. grid-item-card:: Group One Sample's Cells by Marker Expression
      :img-top: ../examples/cell_phenotyping/imgs/normal_umap_v1_card.png
      :link: ../examples/cell_phenotyping/normal_umap_v1
      :link-type: doc
      :text-align: center

      See which cell populations separate when one sample's cells are grouped by marker
      expression.

   .. grid-item-card:: Group Cells by Marker Expression Across Samples
      :img-top: ../examples/cell_phenotyping/imgs/normal_umap_v2_card.png
      :link: ../examples/cell_phenotyping/normal_umap_v2
      :link-type: doc
      :text-align: center

      See how well expression-based groups recover the assigned phenotypes in a responder and a
      non-responder.
