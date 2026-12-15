.. include:: ../defs/external_refs.txt

.. _getting_started_doc:
.. _quick_start:

===============
Getting Started
===============

.. rst-class:: section-subtitle

From no access to a first query in a few minutes.

The |astropath| databases live on the |sciserver|, a cloud platform for large scientific
datasets. Anyone with a |sciserver| account can use them after accepting the |astropath| data
use agreement.

1. Sign in
==========

Click **Sign in with SciServer** below. Three steps follow:

#. **Sign in to SciServer.** If you have no account, create one on the |sciserver| sign-in
   page.
#. **Accept the data use agreement.** A form asks for your institution and research purpose.
   The |astropath_dua| page holds the full text.
#. **Start working.** A |sciserver_compute| v3.0 (beta) container opens, with *astropathdb*
   installed and the |astropath| data volume.

.. button-link:: https://apps.sciserver.org/login-portal/Account/Login?callbackUrl=https%3A%2F%2Fastropath.org%2Fagreement
   :color: primary
   :outline:

   Sign in with SciServer

2. Run a first query
====================

The container already holds your |sciserver| session, so you don't sign in again. Open a new
notebook (the *+* icon, then |python| under *Notebook*) and run:

.. code-block:: python

   from astropathdb import AstroDB, load_astrosample

   astrodb = AstroDB(database="apmifwsi002_DR3")

   # count the cells of each phenotype in every sample; only the counts are transferred
   counts = astrodb.query("""
       SELECT c.sampleid, p.phenotype, COUNT(*) AS ncells
       FROM dbo.celltag c
       JOIN dbo.phenotype p ON p.ptype = c.ptype
       GROUP BY c.sampleid, p.phenotype
   """)

   # load the whole-slide images and tissue annotations of one or many samples
   astrosample = load_astrosample(sampleid=[545, 548], astrodb=astrodb)

.. seealso::

   - :ref:`cellular_composition_and_density_example` (preloaded in your container)
   - :ref:`molecular_expression_example`
   - :ref:`spatial_analysis_example`
   - :ref:`cohort_and_clinical_analysis_example`

3. Choose where to keep working
===============================

Most people keep working in the container. To run code on your own computer instead, install
the package there. You need the sign-in button only once, to accept the data use agreement.

.. grid:: 1 2 2 2
   :gutter: 3
   :class-row: justify-content-center

   .. grid-item-card:: :material-outlined:`cloud;2em;sd-text-primary` Working on SciServer
      :link: sciserver
      :link-type: doc

      Your container, where your files live, and how to create your own container.

   .. grid-item-card:: :material-outlined:`computer;2em;sd-text-primary` Working Locally
      :link: local_setup
      :link-type: doc

      Install *astropathdb* on your own computer and sign in from your code.

Next steps
==========

The :ref:`Database Schema<database_schema_doc>` describes each table and its columns. Start
there to learn the |astropath| databases, then go on to:

.. grid:: 1 2 2 4
   :gutter: 3
   :class-row: justify-content-center

   .. grid-item-card:: :material-outlined:`menu_book;2em;sd-text-primary` User Guide
      :link: ../user_guide/index
      :link-type: doc

      Understand and use individual package capabilities.

   .. grid-item-card:: :material-outlined:`school;2em;sd-text-primary` Tutorials
      :link: ../tutorials/index
      :link-type: doc

      Guided, end-to-end scientific workflows.

   .. grid-item-card:: :material-outlined:`school;2em;sd-text-primary` Examples
      :link: ../examples/index
      :link-type: doc

      A gallery of focused scientific applications.

   .. grid-item-card:: :material-outlined:`link;2em;sd-text-primary` Helpful Resources
      :link: ../helpful_resources
      :link-type: doc

      Help with |sciserver|, `CasJobs`, SQL and |jupyter|.

.. toctree::
   :hidden:

   sciserver
   local_setup
