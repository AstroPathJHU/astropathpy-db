.. include:: ./../defs/external_refs.txt

.. _introduction_doc:

======================================
Introduction
======================================

The |astropath| databases are Microsoft SQL databases, each project is typically contained in a 
separate database `context`, specified in SQL by a unqiue prefix. The format is typically: `wsiXX`,
where `XX` indicates some number representing the unique project identifiers (e.g. 'wsi01', 'wsi02').

The |sciserver| is used to host the |astropath| databases and allow public access. The |sciserver| is
"a collaborative environment for server-side analysis with extremely large datasets". Through 
|sciserver| we can access data through the `CasJobs` API either locally or using a compute node 
on |sciserver| itself. The |sciserver| creators have developed `CasJobs` to allow querying
databases through the |sciserver| in both `R` and |python|. Using `CasJobs` we have
developed *astropathdb* an API more specialized for users to query the |astropath| databases. 

In this section we describe how to get data access, how to set up a computing environment, how to
install our package, and provide links to other helpful resources.

-----------------------------------------------------------------------------------------------------------

.. grid:: 1 2 2 3
   :gutter: 3

   .. grid-item-card:: :octicon:`play;2em;sd-text-info` Where to Start?
      :link: where_to_start
      :link-type: doc

      Request access to the datasets
      & figure out what to do next

   .. grid-item-card:: :octicon:`codespaces;2em;sd-text-info` Code Environments
      :link: setting_up_environments
      :link-type: doc
      
      Getting started on a |sciserver|
      container or a local environment

   .. grid-item-card:: :material-outlined:`download;2em;sd-text-info` Installation
      :link: astropathdbpy_install
      :link-type: doc
      
      Learn how to install the package
   
   .. grid-item-card:: :material-outlined:`login;2em;sd-text-info` SciServer Local Login
      :link: logging_into_sciserver_locally
      :link-type: doc
      
      Learn how to log into |sciserver|
      in a local environment / session

   .. grid-item-card:: :material-outlined:`library_add;2em;sd-text-info` Contributing
      :link: contributing
      :link-type: doc
      
      Learn how to contribute!
   
   .. grid-item-card:: :material-outlined:`link;2em;sd-text-info` Helpful Resources
      :link: helpful_resources
      :link-type: doc
      
      Links to some helpful resources.


.. toctree::
   :hidden:

   where_to_start
   setting_up_environments  
   astropathdbpy_install
   logging_into_sciserver_locally
   contributing
   helpful_resources