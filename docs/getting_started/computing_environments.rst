.. include:: ../defs/external_refs.txt

.. _setting_up_environments:

======================
Computing Environments
======================

There are two ways to access |astropath| datasets. The first, and likely the easier
introductory option, is to create a container on |sciserver_compute|. This option needs no
local installation, provides access to the |sciserver| cloud computing resources, and logs
into |sciserver| for you. The second option is to install the |python| package on your own
computer or server and log into |sciserver| from there. The tabs below describe both
workflows.

.. tab-set::

   .. tab-item:: SciServer Compute

      .. _creating_containers:

      .. rubric:: Getting Started with |sciserver_compute|

      In addition to hosting large datasets, the |sciserver| hosts compute environments for
      analyzing them for academic use with |sciserver_compute|. |sciserver_compute| is an
      "application that allows users to easily create and run Jupyter Notebooks containing code
      and instructions to analyze and process SciServer hosted data sets." More details about
      these compute environments are in their
      `documentation <https://www.sciserver.org/support/how-to-use-sciserver/#collapse-whatiscompute>`_.
      These compute environments are Docker containers, created from a provided set of
      `images <https://www.sciserver.org/compute-images/>`_, with a limited amount of storage and
      computational resources.

      Simply put, this provides a cloud computing environment with some preinstalled software
      (such as |jupyter| or R), so you can start accessing the datasets without installing
      anything on your computer.

      The |sciserver| also provides
      `Example Notebooks <https://www.sciserver.org/support/example-notebooks/>`_ to help users
      get started, with more detailed steps on creating a container.

      Before creating a container, take a moment to read the information about file storage at
      the bottom of the |sciserver_compute| page. It may not make perfect sense now, but it will
      become important later: the container gives you access to a few different folders, and
      when and for how long files are kept in each may change over time.

      .. rubric:: |sciserver_compute| with |astropath| Dataset & *astropathdb* Access

      #. Create a |sciserver| account, sign in with it on the |astropath| website, and accept
         the data use agreement as described in :ref:`data_access_doc`.
      #. Navigate to |sciserver_compute|.
      #. Click on *Create Container*.
      #. Give the container a unique name and leave the *Domain* alone.
      #. Use **SciServer Essentials 3.0** as the *Compute Image*.
      #. In *User Volumes*, select *AstroPathDocumentation*.
      #. Click *Create* in the lower right-hand corner.

      To open the container, click on its name in the table of containers. This should open a
      new window for the container.

      Next, install the package with ``pip``:

      #. Open a *Terminal* by clicking on its icon toward the bottom of the *Launcher* window
         that opens.
      #. In the terminal, run the following command as is:

         .. code-block:: text

             pip install workspace/Storage/bgreen42/AstroPathDocumentation/astropathpy-db/.[sciserver]

      The installation may take a few minutes. Once it finishes, create a new |jupyter|
      notebook by clicking the *+* icon at the top of the |jupyter| Lab window and selecting
      |python| under the *Notebook* section.

      You do not need to log in from the notebook: the container is already logged into
      |sciserver| (see :ref:`logging_into_sciserver_locally`). Head over to
      :ref:`connecting_with_astrodb_example` for a first query, then to the
      :ref:`tutorials_doc` and :ref:`examples_doc` sections for more analyses.

   .. tab-item:: Local environment

      Install the package on your own computer or server by following
      :ref:`astropathdbpy_install`, then log in with your |sciserver| account as described in
      :ref:`logging_into_sciserver_locally`.

      .. note::

         We recommend using |uv| to create the project environment when working locally.
         A brief introduction to |uv| environments can be found in the
         :ref:`sidus:setting_up_a_local_environment_doc` section of the |sidus| documentation.
