.. include:: ./../defs/external_refs.txt

.. _setting_up_environments:

============================================================================
Setting Up Code Environments
============================================================================

There are two ways to access |astropath| datasets. The first, and likely the easier
introductory option, is to create a container on |sciserver_compute|. This option needs no
local installation, provides access to the |sciserver| cloud computing resources, and logs
into |sciserver| for you. The second option is to install the |python| package on your own
computer or server and log into |sciserver| from there. The following pages describe both
workflows.

.. note::

   We recommend using |uv| to create the project environment when working locally.
   A brief introduction to |uv| environments can be found in the
   :ref:`sidus:setting_up_a_local_environment_doc` section of the |sidus| documentation.

-----------------------------------------------------------------------------------------------------------

.. grid:: 1 2 2 2
   :gutter: 4

   .. grid-item-card:: :material-outlined:`info;2em;sd-text-info` SciServer Compute
      :link: ../intro/getting_started_with_sciserver_compute
      :link-type: doc

      Learn about creating and using a
      |sciserver_compute| environment

   .. grid-item-card:: :material-outlined:`schema;2em;sd-text-info` Local Compute
      :link: installation
      :link-type: doc

      Install the package and log into
      |sciserver| from your local computer

.. toctree::
   :hidden:

   ../intro/getting_started_with_sciserver_compute