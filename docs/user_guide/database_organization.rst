.. include:: ../defs/external_refs.txt

.. _database_organization_doc:
.. _introduction_doc:

=====================
Database Organization
=====================

The |astropath| databases are Microsoft SQL Server databases. Each project is typically
contained in a separate database `context`, named ``<dataset>_<release>``, where
``<dataset>`` is the unique project identifier and ``<release>`` the data release (e.g.
``apmifwsi001_DR2``, ``apmifwsi002_DR3``).

This page describes how the data of a database is organized: its releases, its main tables
and the columns that join them, the cell tables before and after batch correction, and the
imaged fields. The :ref:`database_schema_doc` lists every table and column.

Data releases
=============

Each release of a dataset is loaded into its own database, so a query reads the release that
its database `context` names; the :ref:`available_datasets` table lists the databases. The
databases share their main tables, but the columns of some tables differ between them: the
:ref:`clinical_schema` holds the clinical variables of its cohort, and the calibrated
intensity columns of the :ref:`celltag_schema` follow its imaging panel.

The :ref:`releaseinfo_schema` of each database holds one row about its release: the dataset,
the release, the source database, the |astropath| version, the number of samples, and the
release status.

Main tables
===========

Most analyses start from five tables.

.. list-table::
   :header-rows: 1
   :widths: auto

   * - Table
     - Contents
     - Key columns
   * - :ref:`celltag_schema`
     - One row per cell in the good tissue region, with its calibrated intensities, phenotype,
       position, and distance to the tumor boundary. The primary source of cell data.
     - ``cellid``, ``sampleid``, ``hpfid``, ``ptype``
   * - :ref:`annotations_schema`
     - The tissue annotations of each sample, such as the good tissue and the tumor, as
       geometries named by ``lname``.
     - ``sampleid``
   * - :ref:`clinical_schema`
     - The clinical data of each sample.
     - ``sampleid``, ``astroid``
   * - :ref:`phenotype_schema`
     - The name and display color of each phenotype number.
     - ``ptype``
   * - :ref:`samples_schema`
     - The ``slideid`` and ``astroid`` of each sample.
     - ``sampleid``

Joining tables
==============

Tables join on the key columns they share.

- ``sampleid`` identifies a sample. It joins the cells to the annotations, the clinical data,
  and the samples table of the same database.
- ``ptype`` is the phenotype number of a cell. Joining the :ref:`phenotype_schema` on it
  names the phenotype of each cell.
- ``hpfid`` identifies an imaged field. It joins the cells to the field tables described
  below, such as the :ref:`hpf_schema` and the :ref:`fieldgeometry_schema`.
- ``cellid`` identifies a cell. It joins the :ref:`celltag_schema` to the other per-cell
  tables, such as the cell outlines in the :ref:`cellgeom_schema` and the cell positions in
  the :ref:`cellpos_schema`.

For example, counting the cells of each phenotype in each sample joins the
:ref:`celltag_schema` to the :ref:`phenotype_schema` on ``ptype`` and groups the rows by
``sampleid`` and phenotype; :ref:`query_with_raw_sql_example` builds this query step by step.

Cells before and after batch correction
=======================================

Slides are stained in batches, and the intensity of a marker shifts between batches.
Control samples stained with each batch measure that shift, and calibrating the cell
intensities removes it.

- The :ref:`cell_schema` holds the cells of the good tissue region before batch correction,
  with the mean and total intensity of every imaging channel in each cell compartment.
- The :ref:`celltag_schema` holds the same cells after batch correction, with one calibrated
  intensity per imaging channel, measured in the cell compartment its marker stains. Use it
  to compare intensities between samples.

The :ref:`cellall_schema` holds every cell of each sample before batch correction, inside
and outside the good tissue region.

High-powered fields
===================

Each slide is imaged as a grid of overlapping high-powered fields (HPFs). The ``field``
column numbers the fields of a slide, and ``hpfid`` identifies a field in the database.

- The :ref:`hpf_schema` has one row per field in the good tissue region, with its position
  on the slide and its number of cells; the :ref:`hpfall_schema` has every field.
- Neighboring fields overlap, so each field is assigned a primary area that no other field
  shares. The :ref:`fieldgeometry_schema` holds the geometry of each field and its primary
  area, and the fractions of that area in the good tissue and in the tumor.
- The ``isprimary`` column of the :ref:`cell_schema` marks the cells in the primary area of
  their field, and the :ref:`duplicates_schema` lists the cells found twice in an overlap.

Per-field summaries, such as the CD8 hotspot ranking in the :ref:`hotspotcd8_schema` of
some databases, join to the cells and the field geometries on ``hpfid``.

MyDB
====

Each `CasJobs` user also has `MyDB`, a personal database that queries can write tables to.
A query too long for the synchronous time limit runs as a `CasJobs`
job, with ``long=True`` in :meth:`.AstroDB.query`, and writes its results to a table in
`MyDB`.
