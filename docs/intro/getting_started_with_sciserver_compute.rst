.. include:: ./../defs/external_refs.txt

.. _creating_containers:

============================================================================
Getting Started with |sciserver_compute|
============================================================================

In addition to hosting large datasets, the |sciserver| hosts compute environments for
analyzing them for academic use with |sciserver_compute|. |sciserver_compute| is an
"application that allows users to easily create and run Jupyter Notebooks containing code and
instructions to analyze and process SciServer hosted data sets." More details about these
compute environments are in their
`documentation <https://www.sciserver.org/support/how-to-use-sciserver/#collapse-whatiscompute>`_.
These compute environments are Docker containers, created from a provided set of
`images <https://www.sciserver.org/compute-images/>`_, with a limited amount of storage and
computational resources.

Simply put, this provides a cloud computing environment with some preinstalled software
(such as |jupyter| or R), so you can start accessing the datasets without installing anything
on your computer.

The |sciserver| also provides
`Example Notebooks <https://www.sciserver.org/support/example-notebooks/>`_ to help users get
started, with more detailed steps on creating a container.

Before creating a container, take a moment to read the information about file storage at the
bottom of the |sciserver_compute| page. It may not make perfect sense now, but it will become
important later: the container gives you access to a few different folders, and when and for how
long files are kept in each may change over time.

|sciserver_compute| with |astropath| Dataset & *astropathdb* Access
============================================================================

#. Create a |sciserver| account, sign in with it on the |astropath| website, and accept the
   data use agreement as described in :ref:`where_to_start`.
#. Navigate to |sciserver_compute|.
#. Click on *Create Container*.
#. Give the container a unique name and leave the *Domain* alone.
#. Use **SciServer Essentials 3.0** as the *Compute Image*.
#. In *User Volumes*, select *AstroPathDocumentation*.
#. Click *Create* in the lower right-hand corner.

To open the container, click on its name in the table of containers. This should open a new
window for the container.

Next, install the package with ``pip``:

#. Open a *Terminal* by clicking on its icon toward the bottom of the *Launcher* window that
   opens.
#. In the terminal, run the following command as is:

   .. code-block:: text

       pip install workspace/Storage/bgreen42/AstroPathDocumentation/astropathpy-db/.[sciserver]

The installation may take a few minutes. Once it finishes, create a new |jupyter| notebook by
clicking the *+* icon at the top of the |jupyter| Lab window and selecting |python| under the
*Notebook* section.

You do not need to log in from the notebook: the container is already logged into
|sciserver| (see `Authentication in Compute`_). Head over to
:ref:`connecting_with_astrodb_example` for a first query, then to the
:ref:`examples_and_tutorials` section for more analyses.

Authentication in Compute
=========================

Inside |sciserver_compute|, :class:`~.AstroDB` uses the session the container already holds:

.. code-block:: python

    from astropathdb import AstroDB

    db = AstroDB()

Explicit ``username``, ``password``, and ``credential_filename`` arguments, environment
credentials, environment tokens, and credential files are ignored. The container session has no
username and password, so ``store="keyring"`` and ``store="both"`` raise an error. When the
container session is unavailable, :class:`~.AstroDB` raises a login error instead of trying
another login; restore the |sciserver_compute| session before retrying.

To share the container's token through the current process environment, log in through the
credential manager with ``store="env"``:

.. code-block:: python

    from astropathdb.db_io.credentials import CredentialManager

    CredentialManager(store="env").login()

This sets ``ASTROPATHDB_TOKEN`` for the current process only. It does not write a file, and does
not update other notebook kernels or the parent shell; child processes started afterwards may
inherit it. Never log the token or expose it through debugging or process inspection. All
:class:`~.AstroDB` instances in a process share one identity, and reusing a token does not
validate it with the server. Supplying an existing ``db_connection`` bypasses all
authentication options. See :ref:`logging_into_sciserver_locally` for local login, keyring,
and token-sharing workflows.
