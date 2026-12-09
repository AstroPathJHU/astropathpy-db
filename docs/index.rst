:html_theme.sidebar_secondary.remove:

.. include:: ./defs/external_refs.txt


.. |astropathdb_logo| image:: ./_figs/astropathdb_logo.svg
   :alt: astropathdb
   :class: dark-light homepage-logo

.. _astropathdb_home_page:

=====================
|astropathdb_logo|
=====================

.. rst-class:: homepage-tagline

A scalable computational interface for single-cell, whole-slide multiplex imaging data.

.. container:: content-narrow

   Multiplex tissue imaging enables the study of cellular phenotypes, molecular expression, and
   spatial organization within intact tissue. At whole-slide resolution, these technologies generate
   extensive datasets that require scalable computational approaches.

   *astropathdb* is an open-source |python| package for accessing and analyzing the |astropath| databases,
   a collection of whole-slide multiplex immunofluorescence datasets hosted through |sciserver|. The
   package supports programmatic querying, integration of cellular and clinical measurements, and
   spatial analysis, leveraging database-side computation to minimize data transfer and local
   computational requirements.

.. grid:: auto
   :gutter: 2
   :class-container: homepage-buttons
   :class-row: justify-content-center

   .. grid-item::

      .. button-ref:: intro/where_to_start
         :ref-type: doc
         :color: primary
         :shadow:

         Quick Start

   .. grid-item::

      .. button-ref:: available_datasets
         :ref-type: ref
         :color: primary
         :outline:

         Explore Datasets

   .. grid-item::

      .. button-link:: https://github.com/AstroPathJHU/astropathpy-db
         :color: primary
         :outline:

         :octicon:`mark-github` GitHub

-------------------------------------------------------------------------------

.. figure:: ./_figs/astropath_showcase.png
   :alt: A whole-slide multiplex image shown at three resolutions with its tumor
         annotation and single-cell phenotypes.
   :class: dark-light
   :align: center
   :width: 100%

   A whole-slide multiplex immunofluorescence image at increasing resolution, with its tumor
   annotation and the phenotype of every cell.

.. _core_capabilities:

Core capabilities
=================

.. grid:: 1 2 2 4
   :gutter: 3
   :class-row: justify-content-center

   .. grid-item-card:: :material-outlined:`biotech;2em;sd-text-primary` Explore AstroPath datasets
      :link: database_schema/_generated/database_schema
      :link-type: doc

      Access and query whole-slide multiplex imaging datasets, integrating cellular measurements
      and associated clinical metadata in available |astropath| datasets.

   .. grid-item-card:: :material-outlined:`speed;2em;sd-text-primary` Large-scale computation
      :link: pkg_examples_tutorials/basic_raw_queries/query_region_densities_with_raw_sql
      :link-type: doc

      Analyze extensive single-cell datasets through database-side computation, minimizing
      data transfer and local memory requirements.

   .. grid-item-card:: :material-outlined:`scatter_plot;2em;sd-text-primary` Spatial characterization
      :link: pkg_examples_tutorials/metrics/tumor_distance
      :link-type: doc

      Perform reproducible analyses of cellular composition, molecular expression, spatial
      organization, and clinical associations across patient cohorts.

   .. grid-item-card:: :material-outlined:`hub;2em;sd-text-primary` Spatial omics integration
      :link: pkg_examples_tutorials/connecting_to_astropath/loading_astropath_sample_data
      :link-type: doc

      Convert database-derived measurements into ``SpatialData`` representations for
      downstream analysis and visualization with |sidus|.

-------------------------------------------------------------------------------

.. _quick_example:

Quick example
=============

.. container:: content-medium

   .. code-block:: python

      from astropathdb import AstroDB, load_astrosample

      astrodb = AstroDB(database="apmifwsi002_DR3")

      # count the cells of each phenotype in samples across the cohort
      counts = astrodb.query("""
         SELECT c.sampleid, p.phenotype, COUNT(*) AS ncells
         FROM dbo.celltag c
         JOIN dbo.phenotype p ON p.ptype = c.ptype
         GROUP BY c.sampleid, p.phenotype
      """)

      # load the whole-slide images and tissue annotations of the same samples
      astrosample = load_astrosample(sampleid=[545, 548], astrodb=astrodb)

:ref:`connecting_with_astrodb_example` and :ref:`loading_astropath_sample_data_example` explain
each step.


.. _featured_workflows:

Featured workflows
==================

.. grid:: 1 2 3 3
   :gutter: 3
   :class-row: justify-content-center

   .. grid-item-card:: Spatial visualization
      :img-top: pkg_examples_tutorials/spatial_clustering/imgs/quantized_grid_card.png
      :link: pkg_examples_tutorials/spatial_clustering/quantized_grid
      :link-type: doc

      Explore the distribution of cellular populations across whole-slide specimens.
   
   .. grid-item-card:: Spatial autocorrelation
      :img-top: pkg_examples_tutorials/spatial_clustering/imgs/morans_i_v1_card.png
      :link: pkg_examples_tutorials/spatial_clustering/morans_i_v1
      :link-type: doc

      Characterize spatial organization using Moran's I.
   
   .. grid-item-card:: Spatial neighborhoods
      :img-top: pkg_examples_tutorials/spatial_clustering/imgs/donut_analysis_card.png
      :link: pkg_examples_tutorials/spatial_clustering/donut_analysis
      :link-type: doc

      Investigate the local cellular composition of the tissue microenvironment.

All of the completed tutorials are in the :ref:`examples_and_tutorials` section.

-------------------------------------------------------------------------------

.. _available_datasets:

Available datasets
==================

Each public dataset is a separate database named ``<dataset>_<release>``.

.. grid:: 1 2 2 4
   :gutter: 3
   :class-row: justify-content-center

   .. grid-item-card:: apmifwsi001_DR2
      :link: database_schema/_generated/database_schema
      :link-type: doc

      **Melanoma**

      PD1/PDL1 Axis Panel

      .. card-footer::

         Data release 2

   .. grid-item-card:: apmifwsi002_DR3
      :link: database_schema/_generated/database_schema
      :link-type: doc

      **Lung**

      PD1/PDL1 Axis Panel

      .. card-footer::

         Data release 3

   .. grid-item-card:: apmifwsi011_DR3
      :link: database_schema/_generated/database_schema
      :link-type: doc

      **Lung**

      BMS PD1/PDL1 Axis Panel

      .. card-footer::

         Data release 3

   .. grid-item-card:: apmifwsi013_DR2
      :link: database_schema/_generated/database_schema
      :link-type: doc

      **Melanoma**

      PD1/PDL1 Axis Panel

      .. card-footer::

         Data release 2

   .. grid-item-card:: apmifwsi034_DR3
      :link: database_schema/_generated/database_schema
      :link-type: doc

      **Lung**

      AKY PD1/PDL1 Axis Panel

      .. card-footer::

         Data release 3

Explore available cohorts, tissue types, imaging panels, molecular markers, clinical
annotations, and data releases.

The :ref:`Data Reference<database_schema_doc>` provides detailed documentation of the
|astropath| database schemas, table relationships, measurement definitions, and dataset
organization.

.. _data_access:

Data access
===========

The |astropath| databases are hosted through |sciserver|. Researchers can access available
public datasets following account registration and acceptance of the applicable data use
agreements, as described in :ref:`where_to_start`.

Analyses can be performed within |sciserver_compute| or through a local |python| environment.
:ref:`creating_containers` describes the first; the
:ref:`installation instructions<astropathdbpy_install>` and
:ref:`logging_into_sciserver_locally` describe the second.

.. _citation_and_publications:

Citation and publications
=========================

If you use *astropathdb* or the |astropath| datasets in your research, please cite the
software and the publications associated with the corresponding datasets.

- **Software.** *astropathdb*, the AstroPath group,
  https://github.com/AstroPathJHU/astropathpy-db. The repository's ``CITATION.cff`` holds
  the citation metadata, which GitHub shows under "Cite this repository".
- **AstroPath platform.** Berry et al., "Analysis of multispectral imaging with the AstroPath
  platform informs efficacy of PD-1 blockade", *Science* 2021,
  `doi:10.1126/science.aba2609 <https://doi.org/10.1126/science.aba2609>`__.
- **Sample identifiers (AstroID).** Will et al., *J Immunother Cancer* 2025,
  `doi:10.1136/jitc-2025-012235 <https://doi.org/10.1136/jitc-2025-012235>`__.

.. toctree::
   :hidden:
   :caption: Components

   intro/introduction
   database_schema/_generated/database_schema
   pkg_examples_tutorials/examples_and_tutorials

.. toctree::
   :hidden:
   :caption: API

   API <_generated/index>
