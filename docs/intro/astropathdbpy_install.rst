.. include:: ./../defs/external_refs.txt

.. _astropathdbpy_install:

=======================================
Installing astropathdb
=======================================

Local installation
======================================

*astropathdb* supports |python| 3.12 and 3.13. Installing it locally requires ``git`` and
|uv|; ``git`` is also used to download some dependencies directly from GitHub.

Start by cloning the repository:

.. code-block:: text

    git clone https://github.com/AstroPathJHU/astropathpy-db.git

Navigate to the new ``astropathpy-db`` folder in a |cmd| and use |uv| to create the project
environment and install the locked dependencies:

.. code-block:: text

    uv sync --no-default-groups

Run |python| and other tools inside the project environment with ``uv run``, for example
``uv run python``.

Optional extras add dependencies for specific uses. Pass each extra you need to the same
``uv sync`` command:

- ``jupyter`` installs |jupyter| for working in notebooks.
- ``keyring`` saves your |sciserver| password in the operating-system keyring (see
  :ref:`logging_into_sciserver_locally`).

.. code-block:: text

    uv sync --no-default-groups --extra jupyter --extra keyring

Next, log in with your |sciserver| account as described in
:ref:`logging_into_sciserver_locally`.

Installing on |sciserver_compute|
======================================

|sciserver_compute| containers ship their own |python| environment, so the package and its
``sciserver`` extra, which pins some dependencies for that environment, are installed into it
with ``pip`` rather than into a |uv| project environment:

.. code-block:: text

    pip install .[sciserver]

See :ref:`creating_containers` for the full container instructions.

Development installation
======================================

For development, ``uv sync`` installs the default ``dev`` dependency group, which includes the
testing, documentation, and |jupyter| dependencies:

.. code-block:: text

    uv sync

To install only the documentation dependencies:

.. code-block:: text

    uv sync --no-default-groups --group docs

To install only the testing dependencies:

.. code-block:: text

    uv sync --no-default-groups --group test

Run the tests inside the project environment with ``uv run``:

.. code-block:: text

    uv run pytest tests
