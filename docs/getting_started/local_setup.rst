.. include:: ../defs/external_refs.txt

.. _local_setup_doc:

===============
Working Locally
===============

First, accept the |astropath| data use agreement once: open the |astropath_login| link (step 1
of :ref:`quick_start`), then ignore the container that opens. This page shows how to install
*astropathdb* on your own computer or server and sign in from your code.

.. _astropathdbpy_install:

Installation
============

Install with ``uv`` or ``pip``:

.. tab-set::

    .. tab-item:: Install with ``uv``
        :sync: uv

        Add it to your project. If you have no project yet, run ``uv init`` first.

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

Sign in
=======

|sciserver_compute| signs you in automatically. Elsewhere, sign in when you create an
:class:`~.AstroDB`. The most common ways to provide your credentials:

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

            The path can be relative or absolute.

    .. tab-item:: Keyring storage (requires ``keyring``)

        .. code-block:: python

            from astropathdb import AstroDB

            astrodb = AstroDB(database="apmifwsi002_DR3", username="sciserver_username", password="sciserver_password", store="keyring")
            # later sessions look up the stored password
            astrodb = AstroDB(database="apmifwsi002_DR3", username="sciserver_username")

        .. note::

            Your first sign-in saves your credentials to the OS |keyring|; later sign-ins need
            only your username.


.. seealso::

    :class:`~.AstroDB` → these and other ways to sign in.


.. _development_installation:

Development installation
========================

Clone the repository and run the commands below from its folder:

.. code-block:: console

    git clone https://github.com/AstroPathJHU/astropathpy-db.git
    cd astropathpy-db

``uv sync`` installs the ``dev`` group: testing, documentation, |jupyter|, and ``keyring``
dependencies.

.. code-block:: console

    uv sync

By default you get the PyTorch build from PyPI: with CUDA on Linux, and without CUDA on
Windows and macOS. To choose the build, use the ``cpu`` or ``gpu`` group:

.. code-block:: console

    uv sync --no-default-groups --group cpu
    uv sync --no-default-groups --group gpu

``cpu`` installs the CPU-only build, a much smaller download on Linux. ``gpu`` installs the
CUDA 13.2 build on Linux and Windows; it has no macOS build. You can use only one of the two
groups, and ``pip`` always installs the PyPI build.

To install only the documentation dependencies:

.. code-block:: console

    uv sync --no-default-groups --group docs

To install only the testing dependencies:

.. code-block:: console

    uv sync --no-default-groups --group test

Run the tests in the project environment with ``uv run``:

.. code-block:: console

    uv run pytest tests
