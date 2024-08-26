.. include:: ./../defs/external_refs.txt

.. _setting_up_environments:

============================================================================
Setting Up Code Environments
============================================================================

There are two ways to access |astropath| datasets. The first, and likely easier
introductory option, would be to create a container on |sciserver|. This option
does not require any local installation and provides access to their cloud computing
resources. The second option would be to install the |python| package locally and
use the package on a local computer or server.

Details on both of these workflows can be found in the following subsections. In the
*Local Compute* section we provide a set of instructions for installing |vscode|,
setting up a |jupyter| Notebook, and a |conda| environment. This is the platform that our
lab typically uses but is by no means the only way to set up a local environment
and is not meant to be a holistic |python| guide.

.. note::
    
   We recommend using |conda| to create a virtual environment when working locally.
   The :ref:`local_environment` section contains a brief introduction to virtual
   environments.

-----------------------------------------------------------------------------------------------------------

.. grid:: 1 2 2 2
   :gutter: 4

   .. grid-item-card:: :material-outlined:`info;2em;sd-text-info` SciServer Compute
      :link: getting_started_with_sciserver_compute
      :link-type: doc

      Learn about creating a
      |sciserver_compute| environment

   .. grid-item-card:: :material-outlined:`schema;2em;sd-text-info` Local Compute
      :link: local_environment
      :link-type: doc
      
      Learn about settting up a
      local environment

.. toctree::
   :hidden:

   getting_started_with_sciserver_compute
   local_environment