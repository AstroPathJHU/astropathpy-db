.. include:: ../defs/external_refs.txt

.. _quick_start:

===========
Quick Start
===========

This page takes you from no access to a first query.

1. Log in
=========

Click **Sign in with SciServer** below, or on the |astropath_database_access| tab.
It takes you through three steps:
 
#. **Sign in to SciServer.** You will be redirected to the |sciserver| login page.
   If you don't have an account you can create one there.
#. **Accept the data use agreement** and provide your institutional affiliation in
   the form that appears after signing in.
#. **Start working.** A |sciserver_compute| container opens with *astropathdb*
   installed.

.. button-link:: https://apps.sciserver.org/login-portal/Account/Login?callbackUrl=https%3A%2F%2Fastropath.org%2Fagreement
   :color: primary
   :outline:

   Sign in with SciServer

2. Set up
=============

.. tab-set::

   .. tab-item:: SciServer Compute
      :sync: sciserver

      You will be taken directly into a |sciserver_compute| container with access to the
      |astropath| databases and a local store of the data as Zarr and Parquet files. Some
      examples are stored in the home compute directory and ready to run. No installation
      and no login are needed.
      
      Go to step 3 to run a query!

      .. note::

         These notebooks come from the :ref:`tutorials_doc` and change often.
         A list will follow once they settle. 
      
   .. tab-item:: Local environment
      :sync: local

      Install *astropathdb* on your computer or server:

      .. tab-set:: 

         .. tab-item:: Install with ``uv`` 

            Add to your project, or use ``uv init`` to create one:

            .. code-block:: text

               uv add git+https://github.com/AstroPathJHU/astropathpy-db.git

         .. tab-item:: Install with ``pip``
               
            .. code-block:: text

               pip install git+https://github.com/AstroPathJHU/astropathpy-db.git

      .. seealso::

         :ref:`Install and Sign In <astropathdbpy_install>` → xxextras and development
         installation

.. _quick_start_first_query:

3. Run a query
====================

.. tab-set::

   .. tab-item:: SciServer Compute
      :sync: sciserver

      .. code-block:: python

         from astropathdb import AstroDB, load_astrosample

         astrodb = AstroDB(database="apmifwsi002_DR3")

   .. tab-item:: Local environment
      :sync: local

      .. code-block:: python

         from astropathdb import AstroDB, load_astrosample

         astrodb = AstroDB(database="apmifwsi002_DR3", username="sciserver_username", password="sciserver_password")

      .. seealso::

         :ref:`authentication` → for other ways to provide your credentials

.. code-block:: python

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

   - :ref:`cellular_composition_and_density_example` (preloaded in |sciserver_compute|!)
   - :ref:`molecular_expression_example`
   - :ref:`spatial_analysis_example`
   - :ref:`cohort_and_clinical_analysis_example`

4. Next steps
=============

The :ref:`Database Schema<database_schema_doc>` details each table and its columns, and is a
great place to familiarize yourself with the |astropath| databases. From here:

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
