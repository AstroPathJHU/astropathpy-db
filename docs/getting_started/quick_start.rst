.. include:: ./../defs/external_refs.txt

.. _where_to_start:

======================================
Where to Start?
======================================

If you do not have access to the databases yet, create a |sciserver| account on the
|sciserver| website. Detailed directions on creating an account are in their
`How to use SciServer <https://www.sciserver.org/support/how-to-use-sciserver/>`_ guide,
which also contains much more information about the |sciserver|. Next, sign in to the
|astropath| website with that |sciserver| account and accept the data use agreement there.

To start analyzing the |astropath| data, choose where to run your code:

- **SciServer Compute.** Create a container on |sciserver_compute| and install the package
  there. This needs no local installation, and the container logs into |sciserver| for you.
  Follow :ref:`creating_containers`.
- **Your own computer or server.** Follow the
  :ref:`installation instructions<astropathdbpy_install>`, then log in with your |sciserver|
  account as described in :ref:`logging_into_sciserver_locally`.

The :ref:`setting_up_environments` section compares the two options.

.. note::

   We recommend using |uv| to create the project environment when working locally.
   The :ref:`sidus:setting_up_a_local_environment_doc` section of the |sidus|
   documentation contains a brief introduction to |uv| environments.

The :ref:`Data Reference<database_schema_doc>` details each table and its columns, and is a great place
for new users to familiarize themselves with the |astropath| databases. In the future, the
:ref:`Data Reference<database_schema_doc>` will also list the functions and stored procedures installed
in the databases.

Finally, the :ref:`examples_and_tutorials` section provides detailed examples of querying the
databases and accessing datasets. Start with :ref:`connecting_with_astrodb_example` to run a
first query.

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

   .. grid-item-card:: :material-outlined:`schema;2em;sd-text-info` Data Reference
      :link: ../database_schema/_generated/database_schema
      :link-type: doc

      The tables and columns of the
      AstroPath databases.

   .. grid-item-card:: :material-outlined:`data_exploration;2em;sd-text-info` Tutorials
      :link: ../pkg_examples_tutorials/examples_and_tutorials
      :link-type: doc

      Get started with some easy
      examples and tutorials!