.. include:: ./../defs/external_refs.txt

.. _introduction_doc:

======================================
Introduction
======================================

The |astropath| databases are Microsoft SQL Server databases. Each project is typically
contained in a separate database `context`, named ``<dataset>_<release>``, where
``<dataset>`` is the unique project identifier and ``<release>`` the data release (e.g.
``apmifwsi001_DR2``, ``apmifwsi002_DR3``).

The |sciserver| hosts the |astropath| databases and provides public access to them. The
|sciserver| is "a collaborative environment for server-side analysis with extremely large
datasets". Its `CasJobs` API queries the hosted databases from |python| or `R`, either on your
own computer or on a |sciserver| compute container. *astropathdb* builds on `CasJobs` to provide
an API specialized for querying the |astropath| databases.

This section takes you from no access to a first query: get access to the data, choose a
computing environment, install the package, and log into |sciserver|. It also covers
contributing to the package and links to other helpful resources.

-----------------------------------------------------------------------------------------------------------

.. grid:: 1 2 2 3
   :gutter: 3

   .. grid-item-card:: :octicon:`play;2em;sd-text-primary` Where to Start?
      :link: where_to_start
      :link-type: doc

      Get access to the datasets
      & figure out what to do next

   .. grid-item-card:: :octicon:`codespaces;2em;sd-text-primary` Code Environments
      :link: setting_up_environments
      :link-type: doc

      Getting started on a |sciserver|
      container or a local environment

   .. grid-item-card:: :material-outlined:`download;2em;sd-text-primary` Installation
      :link: astropathdbpy_install
      :link-type: doc

      Learn how to install the package

   .. grid-item-card:: :material-outlined:`login;2em;sd-text-primary` SciServer Local Login
      :link: logging_into_sciserver_locally
      :link-type: doc

      Learn how to log into |sciserver|
      in a local environment / session

   .. grid-item-card:: :material-outlined:`library_add;2em;sd-text-primary` Contributing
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