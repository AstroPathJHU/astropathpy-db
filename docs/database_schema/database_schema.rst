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

   .. tab-item:: WSI01

      .. csv-table:: WSI01 Schema
         :file: ./wsi01_schema.csv
         :widths: 5, 70
         :header-rows: 1
         :class: longtable

   .. tab-item:: WSI02

      .. csv-table:: WSI02 Schema
         :file: ./wsi02_schema.csv
         :widths: 5, 70
         :header-rows: 1
         :class: longtable

   .. tab-item:: WSI03

      .. csv-table:: WSI03 Schema
         :file: ./wsi03_schema.csv
         :widths: 5, 70
         :header-rows: 1
         :class: longtable

   .. tab-item:: WSI04

      .. csv-table:: WSI04 Schema
         :file: ./wsi04_schema.csv
         :widths: 5, 70
         :header-rows: 1
         :class: longtable

   .. tab-item:: WSI05

      .. csv-table:: WSI05 Schema
         :file: ./wsi05_schema.csv
         :widths: 5, 70
         :header-rows: 1
         :class: longtable

   .. tab-item:: WSI06

      .. csv-table:: WSI06 Schema
         :file: ./wsi06_schema.csv
         :widths: 5, 70
         :header-rows: 1
         :class: longtable

   .. tab-item:: WSI07

      .. csv-table:: WSI07 Schema
         :file: ./wsi07_schema.csv
         :widths: 5, 70
         :header-rows: 1
         :class: longtable

   .. tab-item:: WSI08

      .. csv-table:: WSI08 Schema
         :file: ./wsi08_schema.csv
         :widths: 5, 70
         :header-rows: 1
         :class: longtable

   .. tab-item:: WSI09

      .. csv-table:: WSI09 Schema
         :file: ./wsi09_schema.csv
         :widths: 5, 70
         :header-rows: 1
         :class: longtable

   .. tab-item:: WSI11

      .. csv-table:: WSI11 Schema
         :file: ./wsi11_schema.csv
         :widths: 5, 70
         :header-rows: 1
         :class: longtable

   .. tab-item:: WSI13

      .. csv-table:: WSI13 Schema
         :file: ./wsi13_schema.csv
         :widths: 5, 70
         :header-rows: 1
         :class: longtable

   .. tab-item:: WSI14

      .. csv-table:: WSI14 Schema
         :file: ./wsi14_schema.csv
         :widths: 5, 70
         :header-rows: 1
         :class: longtable

   .. tab-item:: WSI16

      .. csv-table:: WSI16 Schema
         :file: ./wsi16_schema.csv
         :widths: 5, 70
         :header-rows: 1
         :class: longtable

   .. tab-item:: WSI21

      .. csv-table:: WSI21 Schema
         :file: ./wsi21_schema.csv
         :widths: 5, 70
         :header-rows: 1
         :class: longtable

   .. tab-item:: WSI23

      .. csv-table:: WSI23 Schema
         :file: ./wsi23_schema.csv
         :widths: 5, 70
         :header-rows: 1
         :class: longtable

   .. tab-item:: WSI34

      .. csv-table:: WSI34 Schema
         :file: ./wsi34_schema.csv
         :widths: 5, 70
         :header-rows: 1
         :class: longtable

   .. tab-item:: WSI36

      .. csv-table:: WSI36 Schema
         :file: ./wsi36_schema.csv
         :widths: 5, 70
         :header-rows: 1
         :class: longtable

   .. tab-item:: AP10XTEST

      .. csv-table:: AP10XTEST Schema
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
   rst/calibration schema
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
   rst/responders schema
   rst/samples schema
   rst/slides schema
   rst/xform schema
   rst/xwarp schema
   rst/zindexlookup schema
   rst/zoomc schema
