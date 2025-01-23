.. include:: ./../defs/external_refs.txt

.. _setting_up_environments:

============================================================================
Setting Up Code Environments
============================================================================

There are two ways to access |astropath| datasets. The first, and likely easier
introductory option, would be to create a container on |sciserver|. This option
does not require any local installation and provides access to their cloud computing
resources. The second option would be to install the |python| package locally and
use the package on a local computer or server. Details on both of these workflows
can be found in the following subsections.

.. note::
    
   We recommend using |conda| to create a virtual environment when working locally.
   A brief introduction to virtual environments can be found in the
   :ref:`sidus:setting_up_a_local_environment_doc` section of the |sidus| documentation. 

-----------------------------------------------------------------------------------------------------------

.. grid:: 1 2 2 2
   :gutter: 4

   .. grid-item-card:: :material-outlined:`info;2em;sd-text-info` SciServer Compute
      :link: getting_started_with_sciserver_compute
      :link-type: doc

      Learn about creating and using a
      |sciserver_compute| environment

   .. grid-item-card:: :material-outlined:`schema;2em;sd-text-info` Local Compute
      :link: logging_into_sciserver_locally
      :link-type: doc
      
      Learn about logging into the
      |sciserver| from your local computer

.. toctree::
   :hidden:

   getting_started_with_sciserver_compute
   logging_into_sciserver_locally