.. include:: ./../defs/external_refs.txt

.. _where_to_start:

======================================
Where to Start?
======================================

If you haven't requested access to the databases, head over to the 
|sciserver| website and create a new username and password. Detailed directions on
creating an account can be found on the |sciserver| website in their
`How to use SciServer <https://www.sciserver.org/support/how-to-use-sciserver/>`_ guide.
This guide also contains a ton of additional information and resources for understanding the
|sciserver|. Next, send that username and password to Benjamin Green (bgreen42@jhu.edu) to
request access to our data group. Details on data groups can also be found in the
`How to use SciServer <https://www.sciserver.org/support/how-to-use-sciserver/>`_ guide.

To start analyzing the |astropath| data, you can either create container on
|sciserver| or install the package and login locally. Details on these two workflows can be
found in the :ref:`setting_up_environments` section. If you are familar with Python and want
to analyze data on your local computer or server, you might be able to skip these
sections and head to the :ref:`installation instructions<astropathdbpy_install>`.

.. note::
    
   We recommend using |conda| to create a virtual environment when working locally.
   The :ref:`sidus:setting_up_a_local_environment_doc` section of the |sidus|
   documentation contains a brief introduction to virtual environments. 

Next, the :ref:`Schema<database_schema_doc>` details each table and their respective columns and is 
a great place for new users to familarize themselves with the |astropath| database schema. In
the future, the :ref:`Schema<database_schema_doc>` will also contain a dictionary of functions and stored
procedures installed in most if not all of the databases. 

Finally, the :ref:`examples_and_tutorials` section provide detailed examples querying the database
and accessing datasets.

-------------------------------------------------------------------------------

.. grid:: 1 2 2 4
   :gutter: 2

   .. grid-item-card:: :octicon:`codespaces;2em;sd-text-info` Code Environments
      :link: setting_up_environments
      :link-type: doc

      Getting started on a |sciserver|
      container or a local environment.

   .. grid-item-card:: :material-outlined:`download;2em;sd-text-info` Installation
      :link: astropathdbpy_install
      :link-type: doc
      
      Learn how to install the package.

   .. grid-item-card:: :material-outlined:`schema;2em;sd-text-info` Schema
      :link: ../database_schema/database_schema
      :link-type: doc
      
      A complete database schema for the
      AstroPath databases.

   .. grid-item-card:: :material-outlined:`data_exploration;2em;sd-text-info` Tutorials
      :link: ../pkg_examples_tutorials/examples_and_tutorials
      :link-type: doc
      
      Get started with some easy
      examples and tutorials!