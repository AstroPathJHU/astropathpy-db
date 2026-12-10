.. include:: ../defs/external_refs.txt

.. _quick_start:
.. _where_to_start:

===========
Quick Start
===========

This page takes you from no access to a first query in six steps. Each step links the page
with the details.

1. Get access
=============

Create a |sciserver| account, sign in to the |astropath| website with it, and accept the data
use agreement there. :ref:`data_access_doc` walks through each step.

2. Choose a computing environment
=================================

Choose where to run your code:

- **SciServer Compute.** A container on |sciserver_compute| needs no local installation and
  logs into |sciserver| for you.
- **Your own computer or server.** Install the package locally and log in with your
  |sciserver| account.

:ref:`setting_up_environments` compares the two options.

3. Install the package
======================

On |sciserver_compute|, create a container and install the package into it as described in
:ref:`creating_containers`. Locally, follow the
:ref:`installation instructions<astropathdbpy_install>`.

4. Authenticate
===============

On |sciserver_compute| there is nothing to do: the container is already logged in. Locally,
provide your |sciserver| credentials as described in :ref:`logging_into_sciserver_locally`.

5. Run a first query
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

:ref:`connecting_with_astrodb_example` and :ref:`loading_astropath_sample_data_example` explain
each step.

6. Next steps
=============

The :ref:`Database Schema<database_schema_doc>` details each table and its columns, and is a
great place to familiarize yourself with the |astropath| databases. From here:

.. grid:: 1 2 2 4
   :gutter: 3

   .. grid-item-card:: :material-outlined:`menu_book;2em;sd-text-primary` User Guide
      :link: ../user_guide/index
      :link-type: doc

      Understand and use individual package capabilities.

   .. grid-item-card:: :material-outlined:`school;2em;sd-text-primary` Tutorials
      :link: ../tutorials/index
      :link-type: doc

      Guided, end-to-end scientific workflows.

   .. grid-item-card:: :material-outlined:`link;2em;sd-text-primary` Helpful Resources
      :link: ../helpful_resources
      :link-type: doc

      Help with |sciserver|, `CasJobs`, SQL and |jupyter|.

   .. grid-item-card:: :material-outlined:`library_add;2em;sd-text-primary` Contributing
      :link: ../contributing
      :link-type: doc

      Develop, test and document the package.
