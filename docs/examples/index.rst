.. include:: ../defs/external_refs.txt

.. _examples_doc:

========
Examples
========

.. rst-class:: section-subtitle

A gallery of focused scientific applications.

Each example answers one scientific question with the |astropath| databases and assumes you
can connect and query, as :doc:`../getting_started/index` and the :doc:`../user_guide/index`
show. For guided, end-to-end workflows, see the :doc:`../tutorials/index`.

Cell Phenotyping
----------------

.. grid:: 1 2 2 2
   :gutter: 3
   :class-row: justify-content-center

   .. grid-item-card:: Group One Sample's Cells by Marker Expression
      :img-top: cell_phenotyping/imgs/normal_umap_v1_card.png
      :link: cell_phenotyping/normal_umap_v1
      :link-type: doc
      :text-align: center

      See which cell populations separate when one sample's cells are grouped by marker
      expression.

   .. grid-item-card:: Group Cells by Marker Expression Across Samples
      :img-top: cell_phenotyping/imgs/normal_umap_v2_card.png
      :link: cell_phenotyping/normal_umap_v2
      :link-type: doc
      :text-align: center

      See how well expression-based groups recover the assigned phenotypes in a responder and a
      non-responder.

Spatial Organization
--------------------

.. grid:: 1 2 2 3
   :gutter: 3

   .. grid-item-card:: Locate CD8 Hotspots Across a Slide
      :img-top: spatial_organization/imgs/quantized_grid_card.png
      :link: spatial_organization/quantized_grid
      :link-type: doc
      :text-align: center

      Find where CD8 cells concentrate on a slide and which marker densities there separate
      patient groups.

   .. grid-item-card:: Measure Clustering of Cell Types Across Tissue Regions
      :img-top: spatial_organization/imgs/morans_i_v1_card.png
      :link: spatial_organization/morans_i_v1
      :link-type: doc
      :text-align: center

      See whether regions rich in CD8 or tumor cells group together, and how that changes with
      region size.

   .. grid-item-card:: Map Where Marker-Positive Cells Cluster
      :img-top: spatial_organization/imgs/morans_i_v2_card.png
      :link: spatial_organization/morans_i_v2
      :link-type: doc
      :text-align: center

      Map where cells cluster on slides by marker, and see how strongly each sample's cells
      cluster.

Cellular Neighborhoods
----------------------

.. grid:: 1 2 2 3
   :gutter: 3

   .. grid-item-card:: The Diversity of Niches Unlocking Treatment Sensitivity (DONUTS)
      :img-top: cellular_neighborhoods/imgs/donut_analysis_card.png
      :link: cellular_neighborhoods/donut_analysis
      :link-type: doc
      :text-align: center

      Find the neighborhoods that resemble those around rare CD8FoxP3 cells, even where few
      such cells were imaged.

Clinical Associations
---------------------

.. grid:: 1 2 2 3
   :gutter: 3

   .. grid-item-card:: PD-1 and PD-L1 in CD8 Hotspots and Overall Survival in Lung Cancer
      :img-top: clinical_associations/imgs/cd8_hotspots_survival_card.png
      :link: clinical_associations/cd8_hotspots_survival
      :link-type: doc
      :text-align: center

      Learn whether PD-1 and PD-L1 in a sample's densest CD8 fields track with overall
      survival.

.. toctree::
   :hidden:

   cell_phenotyping/normal_umap_v1
   cell_phenotyping/normal_umap_v2
   spatial_organization/quantized_grid
   spatial_organization/morans_i_v1
   spatial_organization/morans_i_v2
   cellular_neighborhoods/donut_analysis
   clinical_associations/cd8_hotspots_survival
