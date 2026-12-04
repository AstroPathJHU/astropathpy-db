.. include:: ./defs/short_description.txt

.. _database_schema_doc:

=================================
AstroPath Database Schema
=================================

This page describes the AstroPath database tables and provide links to more 
detailed schema tables. Those tables have 4 columns: ``name``, ``type`` 
(a.k.a. datatype), ``length`` (a.k.a. number of bytes), and ``description``.

=================================
Description
=================================

The AstroPath data is housed in a Microsoft SQL database. Data is stored in a 
number of tables enumerated below. The most important tables being the celltag 
table (where the corrected cell by cell data is stored), the annotations table 
(where the tissue annotation data is stored), and the clinical table (where the 
clinical data is stored).

.. tab-set::

   .. tab-item:: apmifwsi001_DR2

      .. csv-table:: apmifwsi001_DR2 Schema
         :file: ./apmifwsi001_DR2_schema.csv
         :widths: 5, 70
         :header-rows: 1
         :class: longtable

   .. tab-item:: apmifwsi002_DR3

      .. csv-table:: apmifwsi002_DR3 Schema
         :file: ./apmifwsi002_DR3_schema.csv
         :widths: 5, 70
         :header-rows: 1
         :class: longtable

   .. tab-item:: apmifwsi011_DR3

      .. csv-table:: apmifwsi011_DR3 Schema
         :file: ./apmifwsi011_DR3_schema.csv
         :widths: 5, 70
         :header-rows: 1
         :class: longtable

   .. tab-item:: apmifwsi013_DR2

      .. csv-table:: apmifwsi013_DR2 Schema
         :file: ./apmifwsi013_DR2_schema.csv
         :widths: 5, 70
         :header-rows: 1
         :class: longtable

   .. tab-item:: apmifwsi034_DR3

      .. csv-table:: apmifwsi034_DR3 Schema
         :file: ./apmifwsi034_DR3_schema.csv
         :widths: 5, 70
         :header-rows: 1
         :class: longtable

.. toctree::
   :hidden:

   rst/affine schema
   rst/align schema
   rst/annotations schema
   rst/batch schema
   rst/boundarytype schema
   rst/cell schema
   rst/cellall schema
   rst/cellgeom schema
   rst/cellpos schema
   rst/cellposzindex schema
   rst/celltag schema
   rst/cellzindex schema
   rst/clinical schema
   rst/cohort schema
   rst/constants schema
   rst/ctrlcores schema
   rst/ctrlfluxes schema
   rst/ctrlsamples schema
   rst/duplicates schema
   rst/exposures schema
   rst/exprmarkers schema
   rst/exprphenotype schema
   rst/fieldgeometry schema
   rst/fieldoverlaps schema
   rst/gridarea schema
   rst/griddefinition schema
   rst/gridgeometry schema
   rst/hotspotcd8 schema
   rst/hpf schema
   rst/hpfall schema
   rst/imstat schema
   rst/mergeconfig schema
   rst/neighbors schema
   rst/neighborsdr schema
   rst/neighborsrr schema
   rst/overlapgeometry schema
   rst/overlaplayers schema
   rst/overlaps schema
   rst/phenotype schema
   rst/qptiff schema
   rst/randomcell schema
   rst/rect schema
   rst/releaseinfo schema
   rst/releasetables schema
   rst/samples schema
   rst/samplestats schema
   rst/zindexlookup schema
   rst/zoomc schema
