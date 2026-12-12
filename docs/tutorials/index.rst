.. include:: ../defs/external_refs.txt

.. _tutorials_doc:

=========
Tutorials
=========

.. rst-class:: section-subtitle

Guided, end-to-end scientific workflows.

Each tutorial is one guided analysis of a public |astropath| dataset, from the first query to a
comparison between groups of patients, with the computation done in the database. They assume
a working connection, set up in :ref:`getting_started_doc`, and basic queries, covered in the
:ref:`user_guide_doc`. Start with Cellular Composition and Density; the :ref:`examples_doc`
apply the same tools to focused scientific questions.

.. grid:: 1 2 2 2
   :gutter: 3
   :class-row: justify-content-center

   .. grid-item-card:: :material-outlined:`grid_view;2em;sd-text-primary`
      Cellular Composition and Density
      :link: cellular_composition_and_density
      :link-type: doc

      Count cells by phenotype and region in SQL, divide by the tissue area, and see which cell
      types are denser in responders than in non-responders, inside and outside the tumor.

      :bdg-primary:`Beginner` :bdg-secondary:`apmifwsi002_DR3` :bdg-secondary:`apmifwsi001_DR2`
      :bdg-info:`about 2 min`

   .. grid-item-card:: :material-outlined:`bar_chart;2em;sd-text-primary` Molecular Expression
      :link: molecular_expression
      :link-type: doc

      See how a marker's intensity is spread across a cohort, where positive cells separate
      from negative ones, and how two markers vary together.

      :bdg-warning:`Intermediate` :bdg-secondary:`apmifwsi001_DR2` :bdg-info:`about 2 min`

   .. grid-item-card:: :material-outlined:`radar;2em;sd-text-primary` Spatial Analysis
      :link: spatial_analysis
      :link-type: doc

      Profile cell density around the tumor boundary, and see how far each cell type reaches
      into the tumor in responders and non-responders.

      :bdg-warning:`Intermediate` :bdg-secondary:`apmifwsi001_DR2` :bdg-info:`about 1 min`

   .. grid-item-card:: :material-outlined:`groups;2em;sd-text-primary`
      Cohort and Clinical Analysis
      :link: cohort_and_clinical_analysis
      :link-type: doc

      Join the cohort, sample, and clinical tables to per-sample cell summaries, and compare
      them between responders and non-responders.

      :bdg-primary:`Beginner` :bdg-secondary:`apmifwsi001_DR2` :bdg-info:`about 1 min`

.. toctree::
   :hidden:

   cellular_composition_and_density
   molecular_expression
   spatial_analysis
   cohort_and_clinical_analysis
