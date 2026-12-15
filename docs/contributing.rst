.. include:: ./defs/external_refs.txt

.. _contributing_doc:

=================
Contributing
=================

Welcome to the *astropathdb* contributing guide!
==================================================

This page is for people who want to develop *astropathdb*. Start with the
:ref:`development installation <development_installation>`.

Making Changes
==============================================

Do not push to the |main| branch. Make each change on a new branch. Open an |GI| on GitHub and
link your branch to it; the issue is where we discuss the change and track its progress.

Merge changes into |main| through |PR|, and only once every check passes.

Code formatting
==============================================
GitHub Actions check the code of |PR| into the ``main`` or ``dev`` branch. |ruff| checks the
formatting, and |pylint| and |ruff| lint the code.

This repository sets its own line lengths: |linelength| for |ruff| and 100 for |pylint|.

``uv sync`` installs the |pre_commit| hooks into the project environment. Enable them once per
clone:

.. code-block:: text

    uv run pre-commit install --hook-type pre-commit --hook-type pre-push


Documentation
==============================================
|sphinx| builds the documentation, and its |autoapi| extension builds the API pages from the
Google-style
`docstrings <https://sphinxcontrib-napoleon.readthedocs.io/en/latest/example_google.html>`_
in the code. |autoapi| expects the code in |subpackage| folders one level below
``src/astropathdb``. To document a new |subpackage|:

- Add it to the module lists in ``docs/_templates/index.rst``.
- Merge into |main|; the documentation rebuilds with the new |subpackage|.

To preview documentation changes before you push:

- Install the documentation dependencies (see :ref:`development_installation`).
- Open a |cmd| in the ``docs`` folder.
- Run ``uv run sphinx-build -M html . _build``.
- Open ``docs/_build/html/index.html``.
