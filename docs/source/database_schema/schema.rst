.. _database schema:
.. include:: ./defs/short_description.txt

AstroPath Database Schema
=================================

This page describes the AstroPath database tables and provide links to more 
detailed schema tables. Those tables have 4 columns: ``name``, ``type`` 
(a.k.a. datatype), ``length`` (a.k.a. number of bytes), and ``description``.

Description
---------------------------------

The AstroPath data is housed in a Microsoft SQL database. Data is stored in a 
number of tables enumerated below. The most important tables being the celltag 
table (where the corrected cell by cell data is stored), the annotations table 
(where the tissue annotation data is stored), and the clinical table (where the 
clinical data is stored).

.. csv-table:: AstroPath Database Schema
   :file: ./schema.csv
   :widths: 30, 70
   :header-rows: 1
   :class: longtable