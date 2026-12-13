.. include:: ../defs/external_refs.txt

.. _quick_start:

===========
Quick Start
===========

This page takes you from no access to a first query. Each step links the page with the
details.

1. Get access
=============

On the |astropath| website, open the |astropath_database_access| tab and click
**Sign in with SciServer**, or click the button below. If you do not have a |sciserver|
account, you will be prompted to create one. After signing in, accept the data use
agreement and provide your institutional affiliation and research purpose.

.. button-link:: https://apps.sciserver.org/login-portal/Account/Login?callbackUrl=https%3A%2F%2Fastropath.org%2Fagreement
   :color: primary
   :outline:

   Sign in with SciServer

2. Set up
=============

.. tab-set::

   .. tab-item:: SciServer Compute

      You will be taken directly into a |sciserver_compute| container with access to the
      |astropath| databases and a local store of the data as Zarr and Parquet files. Some
      examples are already stored in your compute directory that you can immediately access
      to start querying the data. No installation and no login are needed.
      
   .. tab-item:: Local environment

      To work on your own computer or server instead, install |astropathdb| and authenticatewhen
      connecting to an |astropath| database.

      .. tab-set:: 

         .. tab-item:: Install with ``uv`` 

            .. code-block:: text

               uv add git+https://AstroPathJHU/astropathpy-db.git

         .. tab-item:: Install with ``pip``
               
            .. code-block:: text

               pip install git+https://AstroPathJHU/astropathpy-db.git
      
      .. code-block:: py

         from astropathdb import AstroDB

         astrodb = AstroDB(database="apmifwsi002_DR3", username="sciserver_username", password="sciserver_password")
      
.. seealso::
   
   :ref:`astropathdbpy_install` -> additional details on installation.
   :ref:`authentication` -> details on other methods for authentication.


.. _quick_start_first_query:

3. Run a query
====================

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

   - :ref:`cellular_composition_and_density_example` (the notebook preloaded in |sciserver_compute|!)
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
