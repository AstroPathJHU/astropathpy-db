Introduction
======================================

The AstroPath databases are Microsoft SQL databases, each project is typically contained in a 
separate database `context`, specified in SQL by a unqiue prefix. The format is typically: `wsiXX`,
where `XX` indicates some number representing the unique project identifiers (e.g. 'wsi01', 'wsi02').

The SciServer is used to host the AstroPath databases, allowing access to the outside world. Through 
SciServer we can access the data through their `CasJobs` API either locally or using a compute node 
on SciServer. The SciServer creators have developed `CasJobs` to allow database queries through the 
SciServer through both `R` and `python`. Using `CasJobs` we have developed *astropathdb* an API more 
specialized for users to query the AstroPath databases. 

Where to Start?
------------------------

If you haven't requested access to the databases, head over to the 
`SciServer website <https://sciserver.org/>`_ and create a new username and 
password. Then send that username and password to Benjamin Green (bgreen42@jhu.edu) 
to request access to our data group. 

Next, the :ref:`Schema<database schema>` details each table and their respective columns and is 
a great place for new users to start so that they can familarize themselves with the database. 
The :ref:`Schema<database schema>` also contains a dictionary of functions and stored procedures 
installed in most if not all of the databases. 

To start analyzing the SciServer data, head over to create a SciServer container and install 
the *astropathdb* package (:ref:`directions<create containers>`) or open the package locally and 
jump right in (:ref:`directions<install py package>`). Since the data is all held in a database 
hosted through the SciServer, most queries can be run from a normal laptop or computer. If 
you are new to coding or are back from a long time away, head over to (:ref:`intro for dummies`)
for some tips on getting started.

Helpful Resources
------------------------

The `CasJobs` `API documentation <https://www.sciserver.org/support/documentation/>`_ 
and additional details on how to use `CasJobs` to query data can be found in this
`CasJobs guide <https://skyserver.sdss.org/CasJobs/Guide.aspx>`_ on the SciServer website. 

Please refer to the `SkyServer help section <https://skyserver.sdss.org/dr17/Support/sql_help>`_ 
for a great intro to databasing and some of the features that are available in SQL.
