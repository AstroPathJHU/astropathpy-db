======================================
Contributing
======================================

Welcome to the *astropathdb* contributing guide!
============================================================================

This page is designed to help people interested in helping develop 
*astropathdb*. 

Making Changes
======================================

Please to do not directly push to the ``main`` branch of the repository.
To make changes in the repo, please always create a new branch. We recommend 
creating an ``Issue`` on the GitHub page and link that branch to the ``Issue``.
This gives us a great forum to talk about changes and keep track of
developments. 


When merging changes to the ``main`` branch, please open a ``pull request``
and verify that all checks are passing before merging/closing the request. 

Code formatting
======================================
GitHub Actions are set up this repository to check the code formatting during
a ``PR`` or ``push``, the format is checked using the ``Black`` formatter and
``Pylint``. 

Some of the settings for this repository are unique, for example line length is 
specified to 80 for both ``Black`` and ``Pylint``. Please try to adhear to those 
standards when developing. 


Documentation
======================================
We have also set up extensive Sphinx documentation via Sphinx's ``autodoc``
function. The ``autodocs`` setup expects all code to be written in files 
hosted in ``module`` folders one level below the *astropathdb* folder. 
Spinx uses `docstrings <https://sphinxcontrib-napoleon.readthedocs.io/en/latest/example_google.html>`_ 
in the code to build the documentation. If this format is adhered to a new
``module`` can be documented with the following steps:
- Adding the new ``module`` folder 
- Name to the './astropathpy-db/docs/source/index.rst' under the *astropathdb API* section
- when the working branch is merged to the ``main`` branch, the documentation will be regenerated with the updated ``module``.

To view the documentation changes before uploading to GitHub, do the following:
- open a ``cmd`` terminal and navigate to the './astropathpy-db/docs' folder (use ``cd``) 
- run the command ``make.bat html``
- a new documentation will be created at './astropathpy-db/docs/_build/html/index.html`.
