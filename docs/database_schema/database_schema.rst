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

   .. tab-item:: wsi01

      .. csv-table:: wsi01 Schema
         :file: ./wsi01_schema.csv
         :widths: 5, 70
         :header-rows: 1
         :class: longtable

   .. tab-item:: wsi02

      .. csv-table:: wsi02 Schema
         :file: ./wsi02_schema.csv
         :widths: 5, 70
         :header-rows: 1
         :class: longtable

   .. tab-item:: wsi03

      .. csv-table:: wsi03 Schema
         :file: ./wsi03_schema.csv
         :widths: 5, 70
         :header-rows: 1
         :class: longtable

   .. tab-item:: wsi04

      .. csv-table:: wsi04 Schema
         :file: ./wsi04_schema.csv
         :widths: 5, 70
         :header-rows: 1
         :class: longtable

   .. tab-item:: wsi05

      .. csv-table:: wsi05 Schema
         :file: ./wsi05_schema.csv
         :widths: 5, 70
         :header-rows: 1
         :class: longtable

   .. tab-item:: wsi06

      .. csv-table:: wsi06 Schema
         :file: ./wsi06_schema.csv
         :widths: 5, 70
         :header-rows: 1
         :class: longtable

   .. tab-item:: wsi07

      .. csv-table:: wsi07 Schema
         :file: ./wsi07_schema.csv
         :widths: 5, 70
         :header-rows: 1
         :class: longtable

   .. tab-item:: wsi08

      .. csv-table:: wsi08 Schema
         :file: ./wsi08_schema.csv
         :widths: 5, 70
         :header-rows: 1
         :class: longtable

   .. tab-item:: wsi09

      .. csv-table:: wsi09 Schema
         :file: ./wsi09_schema.csv
         :widths: 5, 70
         :header-rows: 1
         :class: longtable

   .. tab-item:: wsi11

      .. csv-table:: wsi11 Schema
         :file: ./wsi11_schema.csv
         :widths: 5, 70
         :header-rows: 1
         :class: longtable

   .. tab-item:: wsi13

      .. csv-table:: wsi13 Schema
         :file: ./wsi13_schema.csv
         :widths: 5, 70
         :header-rows: 1
         :class: longtable

   .. tab-item:: wsi14

      .. csv-table:: wsi14 Schema
         :file: ./wsi14_schema.csv
         :widths: 5, 70
         :header-rows: 1
         :class: longtable

   .. tab-item:: wsi16

      .. csv-table:: wsi16 Schema
         :file: ./wsi16_schema.csv
         :widths: 5, 70
         :header-rows: 1
         :class: longtable

   .. tab-item:: wsi21

      .. csv-table:: wsi21 Schema
         :file: ./wsi21_schema.csv
         :widths: 5, 70
         :header-rows: 1
         :class: longtable

   .. tab-item:: wsi23

      .. csv-table:: wsi23 Schema
         :file: ./wsi23_schema.csv
         :widths: 5, 70
         :header-rows: 1
         :class: longtable

   .. tab-item:: wsi34

      .. csv-table:: wsi34 Schema
         :file: ./wsi34_schema.csv
         :widths: 5, 70
         :header-rows: 1
         :class: longtable

   .. tab-item:: wsi36

      .. csv-table:: wsi36 Schema
         :file: ./wsi36_schema.csv
         :widths: 5, 70
         :header-rows: 1
         :class: longtable

   .. tab-item:: wsi51

      .. csv-table:: wsi51 Schema
         :file: ./wsi51_schema.csv
         :widths: 5, 70
         :header-rows: 1
         :class: longtable

   .. tab-item:: ap10xtest

      .. csv-table:: ap10xtest Schema
         :file: ./ap10xtest_schema.csv
         :widths: 5, 70
         :header-rows: 1
         :class: longtable

.. toctree::
   :hidden:

   rst/affine schema
   rst/align schema
   rst/annotationinfo schema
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
   rst/extendedclinical schema
   rst/fieldgeometry schema
   rst/fieldoverlaps schema
   rst/gridarea schema
   rst/griddefinition schema
   rst/gridgeometry schema
   rst/hotspotcd8 schema
   rst/hpf schema
   rst/hpfall schema
   rst/imstat schema
   rst/loadfiles schema
   rst/loadfilesp schema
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
   rst/responders schema
   rst/samples schema
   rst/samplestats schema
   rst/slides schema
   rst/xform schema
   rst/xwarp schema
   rst/zindexlookup schema
   rst/zoomc schema
