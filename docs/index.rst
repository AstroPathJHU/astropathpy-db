:html_theme.sidebar_secondary.remove:

.. include:: ./defs/external_refs.txt


.. |astropathdb_logo| image:: ./_figs/astropathdb_logo.svg
   :alt: AstroPathDB
   :class: dark-light homepage-logo

.. _astropathdb_home_page:

=====================
|astropathdb_logo|
=====================

.. rst-class:: homepage-tagline

A scalable computational interface for single-cell, whole-slide multiplex imaging data.

Multiplex tissue imaging enables the investigation of cellular phenotypes, molecular
expression, and spatial organization within intact tissue. At whole-slide resolution, these
technologies generate extensive datasets whose analysis requires efficient access to cellular
measurements, spatial information, and associated clinical metadata.

*astropathdb* is an open-source |python| package for accessing and analyzing the |astropath|
databases, a collection of whole-slide multiplex immunofluorescence datasets hosted through
|sciserver|.

The package provides a programmatic interface for constructing database queries, integrating
cellular and clinical measurements, and performing spatial analyses. By supporting computation
directly within the database, *astropathdb* enables researchers to investigate large datasets
without requiring the complete transfer of underlying cellular measurements to local computing
environments.

.. grid:: auto
   :gutter: 2
   :class-container: homepage-buttons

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

   A whole-slide multiplex immunofluorescence image at increasing resolution, with its tumor
   annotation and the phenotype of every cell.

.. _quick_example:

Quick example
=============

Connect to a dataset, summarize its cells inside the database, and load the images and
annotations of two samples as ``SpatialData``:

.. code-block:: python

   from astropathdb import AstroDB, load_astrosample

   astrodb = AstroDB(database="apmifwsi002_DR3")

   # count the cells of each phenotype in two samples; only the counts are transferred
   counts = astrodb.query("""
       SELECT c.sampleid, p.phenotype, COUNT(*) AS ncells
       FROM dbo.celltag c
       JOIN dbo.phenotype p ON p.ptype = c.ptype
       WHERE c.sampleid IN (545, 548)
       GROUP BY c.sampleid, p.phenotype
   """)

   # load the whole-slide images and tissue annotations of the same samples
   astrosample = load_astrosample(sampleid=[545, 548], astrodb=astrodb)

:ref:`connecting_with_astrodb_example` and :ref:`loading_astropath_sample_data_example` explain
each step.

.. _core_capabilities:

Core capabilities
=================

.. grid:: 1 2 3 3
   :gutter: 3

   .. grid-item-card:: :material-outlined:`biotech;2em;sd-text-primary` Explore scientific datasets
      :link: database_schema/_generated/database_schema
      :link-type: doc

      Access multiplex immunofluorescence measurements, cellular phenotypes, tissue
      annotations, and associated clinical metadata across available |astropath| datasets.

   .. grid-item-card:: :material-outlined:`terminal;2em;sd-text-primary` Programmatic database querying
      :link: pkg_examples_tutorials/basic_raw_queries/query_with_raw_sql
      :link-type: doc

      Construct flexible and reproducible database queries using SQL, SQLAlchemy, and the
      |python| interface provided by *astropathdb*.

   .. grid-item-card:: :material-outlined:`speed;2em;sd-text-primary` Scalable data analysis
      :link: pkg_examples_tutorials/basic_raw_queries/query_region_densities_with_raw_sql
      :link-type: doc

      Perform filtering, aggregation, and statistical computations directly within the
      database, reducing data transfer and local computational requirements.

   .. grid-item-card:: :material-outlined:`groups;2em;sd-text-primary` Cohort-level analysis
      :link: pkg_examples_tutorials/metrics/densities
      :link-type: doc

      Integrate cellular and molecular measurements with specimen-level and clinical
      information to investigate biological variation across patient populations.

   .. grid-item-card:: :material-outlined:`scatter_plot;2em;sd-text-primary` Spatial characterization
      :link: pkg_examples_tutorials/metrics/tumor_distance
      :link-type: doc

      Investigate cellular densities, molecular expression, spatial distributions, and
      relationships within the tissue microenvironment.

   .. grid-item-card:: :material-outlined:`hub;2em;sd-text-primary` Spatial omics integration
      :link: pkg_examples_tutorials/connecting_to_astropath/loading_astropath_sample_data
      :link-type: doc

      Convert database-derived measurements into ``SpatialData`` representations for
      downstream analysis and visualization with |sidus|.

-------------------------------------------------------------------------------

.. _available_datasets:

Available datasets
==================

Each public dataset is a separate database named ``<dataset>_<release>``.

.. grid:: 1 2 3 3
   :gutter: 3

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

.. _featured_workflows:

Featured workflows
==================

.. grid:: 1 2 3 3
   :gutter: 3

   .. grid-item-card:: Cellular composition and density
      :img-top: pkg_examples_tutorials/metrics/imgs/densities_card.png
      :link: pkg_examples_tutorials/metrics/densities
      :link-type: doc

      Compare immune cell populations across tissue regions and patient cohorts.

   .. grid-item-card:: Molecular expression
      :img-top: pkg_examples_tutorials/metrics/imgs/expression_histograms_card.png
      :link: pkg_examples_tutorials/metrics/expression_histograms
      :link-type: doc

      Investigate marker expression and phenotypic heterogeneity.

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

   .. grid-item-card:: Spatial visualization
      :img-top: pkg_examples_tutorials/spatial_clustering/imgs/quantized_grid_card.png
      :link: pkg_examples_tutorials/spatial_clustering/quantized_grid
      :link-type: doc

      Explore the distribution of cellular populations across whole-slide specimens.

All of the completed tutorials are in the :ref:`examples_and_tutorials` section.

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
