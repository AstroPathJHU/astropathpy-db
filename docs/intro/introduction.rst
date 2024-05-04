======================================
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

.. toctree::
   :maxdepth: 2
   :caption: Additional Resources:

   where_to_start
   contributing
   creating_containers   
   astropathdbpy_install
   setting_up_code_env