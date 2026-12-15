.. include:: ../defs/external_refs.txt

.. _astropathdbpy_install:

===================
Install and Sign In
===================

Installation
==============

On |sciserver_compute|, the *astropathdb* package is already installed and ready to use.
This section describes installation methods for *astropathdb* on your own computer or server.

.. tab-set::

    .. tab-item:: Install with ``uv`` 
        :sync: uv

        Add to your project, or use ``uv init`` to create one:

        .. code-block:: console

            uv add git+https://github.com/AstroPathJHU/astropathpy-db.git

    .. tab-item:: Install with ``pip``
        :sync: pip

        .. code-block:: console

            pip install git+https://github.com/AstroPathJHU/astropathpy-db.git


Optional extras add dependencies for specific uses:

.. tab-set::

    .. tab-item:: ``uv`` extras
        :sync: uv

        .. code-block:: console

            uv add git+https://github.com/AstroPathJHU/astropathpy-db.git --extra jupyter --extra keyring

    .. tab-item:: ``pip`` extras
        :sync: pip

        .. code-block:: console

            pip install "astropathdb[jupyter,keyring] @ git+https://github.com/AstroPathJHU/astropathpy-db.git"


- ``jupyter`` installs |jupyter| for working in notebooks.
- ``keyring`` saves your |sciserver| password in the operating-system keyring (see :ref:`authentication`).

.. note::

   To develop *astropathdb*, build its documentation, or run its tests, see
   :ref:`development_installation`.

.. _authentication:

Authentication
==============

On |sciserver_compute|, you will not need to reauthenticate. This section describes
authentication methods for local installations of *astropathdb* on your own computer
or server.

After accepting the |astropath| data use agreement (see :ref:`quick_start`) and 
:ref:`installing astropathdb <astropathdbpy_install>` you can connect to |astropath|.

To authenticate, you can provide your credentials in a few ways, 
we've shown a few of the most common options below:

.. tab-set::

    .. tab-item:: SciServer username and password

        .. code-block:: python

            from astropathdb import AstroDB

            astrodb = AstroDB(database="apmifwsi002_DR3", username="sciserver_username", password="sciserver_password")
    
    .. tab-item:: A file containing your credentials (``.env``, ``.json``, or ``.txt``)

        .. code-block:: python

            from astropathdb import AstroDB

            astrodb = AstroDB(database="apmifwsi002_DR3", token="~/sciserver.env")

        .. note::

            The file can be passed as a relative or absolute path.
    
    .. tab-item:: Keyring storage (requires ``keyring``)

       .. code-block:: python

          from astropathdb import AstroDB

          astrodb = AstroDB(database="apmifwsi002_DR3", username="sciserver_username", password="sciserver_password", store="keyring")
          # subsequent sessions will lookup the stored password
          astrodb = AstroDB(database="apmifwsi002_DR3", username="sciserver_username")

       .. note::

           The first time you authenticate your credentials are saved to the OS |keyring| for
           ``astropathdb``. Subsequent logins can use the stored credentials.


.. seealso::

    :class:`~.AstroDB` → details on these and other ways to authenticate.


.. _development_installation:

Development installation
========================

Clone the repository and run the commands below from its folder:

.. code-block:: console

    git clone https://github.com/AstroPathJHU/astropathpy-db.git
    cd astropathpy-db

For development, ``uv sync`` installs the default ``dev`` dependency group, which includes the
testing, documentation, and |jupyter| dependencies:

.. code-block:: console

    uv sync

The default install takes the PyTorch build published on PyPI: the CUDA build on
Linux and a build without CUDA on Windows and macOS. To choose the build, add the
``cpu`` or ``gpu`` dependency group:

.. code-block:: console

    uv sync --no-default-groups --group cpu
    uv sync --no-default-groups --group gpu

``cpu`` installs the CPU-only build, a much smaller download on Linux. ``gpu``
installs the CUDA 13.2 build on Linux and Windows; it has no macOS build. The two
groups cannot be combined, and ``pip`` installs always take the PyPI build.

For building docs only:

.. code-block:: console

    uv sync --no-default-groups --group docs

To install only the testing dependencies:

.. code-block:: console

    uv sync --no-default-groups --group test

Run the tests inside the project environment with ``uv run``:

.. code-block:: console

    uv run pytest tests
