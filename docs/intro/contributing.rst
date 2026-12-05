.. include:: ./../defs/external_refs.txt

.. _contributing_doc:

=================
Contributing
=================

Welcome to the *astropathdb* contributing guide!
==================================================

This page is designed to help people interested in developing *astropathdb*. Start with the
development installation in :ref:`astropathdbpy_install`.

Making Changes
==============================================

Please do not push directly to the |main| branch of the repository. To make changes, always
create a new branch. We recommend opening an |GI| on the GitHub page and linking your branch
to it. This gives us a great forum to talk about changes and keep track of developments.

When merging changes to the |main| branch, please open a |PR| and verify that all checks pass
before merging or closing the request.

Code formatting
==============================================
GitHub Actions check the code on every |PR| to the ``main`` or ``dev`` branch. The code is
format-checked with |black| and |ruff|, and linted with |pylint|, |flake8|, and |ruff|.

Some of the settings for this repository are unique. For example, the line length is
|linelength| for |black| and |ruff|, and 100 for |pylint| and |flake8|. Please adhere to those
standards when developing.

The |pre_commit| hooks are installed into the project environment by ``uv sync``. Enable them
once per clone with:

.. code-block:: text

    uv run pre-commit install --hook-type pre-commit --hook-type pre-push


Documentation
==============================================
The documentation is built with |sphinx| and its |autoapi| extension. The |autoapi| setup
expects all code to be written in files hosted in |subpackage| folders one level below the
``src/astropathdb`` folder. |sphinx| builds the API documentation from Google-style
`docstrings <https://sphinxcontrib-napoleon.readthedocs.io/en/latest/example_google.html>`_
in the code. If the code follows this format, document a new |subpackage| as follows:

- Add the new |subpackage| to the module lists in ``docs/index.rst`` (under the
  *astropathdb API* section) and ``docs/_templates/index.rst``.
- When the working branch is merged to the |main| branch, the documentation is regenerated
  with the new |subpackage|.

To view documentation changes before pushing to GitHub:

- Install the documentation dependencies (see :ref:`astropathdbpy_install`). The example
  notebooks also need the ``pandoc`` executable.
- Open a |cmd| and navigate to the ``docs`` folder.
- Run ``uv run sphinx-build -M html . _build``.
- The built documentation opens from ``docs/_build/html/index.html``.
