.. include:: ./../defs/external_refs.txt

.. _astropathdbpy_install:

=======================================
Installing astropathdb-py
=======================================

Install astropathdb-py
======================================
To install the package, start by cloning the repository with:

.. code-block:: text

    git clone https://github.com/AstroPathJHU/astropathpy-db.git

Navigate to the repository in a |cmd| or |conda| prompt (`instructions <activating_a_conda_environment>`)
and use the following to install:

.. code-block:: text

    pip install .

For use in |sciserver_compute| (applies some enforced dependencies) use:

.. code-block:: text

    pip install .[sciserver]

For use in a |jupyter| notebook, with testing and documentation support use:

.. code-block:: text

    pip install .[jupyter]

For building docs only:

.. code-block:: text

    pip install .[docs]

For testing only use:

.. code-block:: text

    pip install .[test]