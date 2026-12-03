# <p align="center"><img src='./docs/_figs/astropathdb_logo.svg' alt="astropathdb" /></p>

[![Format and Lint](https://github.com/AstroPathJHU/astropathpy-db/actions/workflows/format-and-lint.yml/badge.svg)](https://github.com/AstroPathJHU/astropathpy-db/actions/workflows/format-and-lint.yml)
[![Tests](https://github.com/AstroPathJHU/astropathpy-db/actions/workflows/pytests.yml/badge.svg)](https://github.com/AstroPathJHU/astropathpy-db/actions/workflows/pytests.yml)
[![Sphinx Deployment](https://github.com/AstroPathJHU/astropathpy-db/actions/workflows/sphinx-deployment.yml/badge.svg)](https://github.com/AstroPathJHU/astropathpy-db/actions/workflows/sphinx-deployment.yml)

[![python](https://img.shields.io/badge/Python-3.11-3776AB.svg?style=flat&logo=python&logoColor=ffdd54)](https://www.python.org)
[![python](https://img.shields.io/badge/Python-3.12-3776AB.svg?style=flat&logo=python&logoColor=ffdd54)](https://www.python.org)
[![python](https://img.shields.io/badge/Python-3.13-3776AB.svg?style=flat&logo=python&logoColor=ffdd54)](https://www.python.org)
# 
*astropathdb* is an analysis package developed to provide a user friendly 
[Python](https://www.python.org/) API to query the [AstroPath](https://www.astropath.org/) databases from the [SciServer](https://sciserver.org/). The [AstroPath](https://www.astropath.org/) databases are a set of Microsoft SQL Server databases that contain multispectral imaging data of whole slide specimens at single cell resolution. The documentation contains a full schema for the databases and some example analyses using *astropathdb*.

The package is designed to help data scientists begin analyzing the [AstroPath](https://www.astropath.org/) data in
[Python](https://www.python.org/) with limited initial SQL knowledge. Once more familar with the database format we hope users will use the package to write their own SQL queries and perform unique analyses.

The full documentation for the package can be found [here](https://laughing-adventure-mzoz3p7.pages.github.io/).


## Getting Started

If using [AstroPath](https://www.astropath.org/) datasets you'll need to create a [SciServer](https://sciserver.org/) account, sign in with it on the [AstroPath](https://www.astropath.org/) website and accept the data use agreement
according to the directions in the [Where to Start](https://laughing-adventure-mzoz3p7.pages.github.io/intro/where_to_start.html) section of the documentation. If using a local dataset you can skip to the installation instructions below and then head to the [Examples and Tutorials](https://laughing-adventure-mzoz3p7.pages.github.io/pkg_examples_tutorials/examples_and_tutorials.html) or checkout the [API](https://laughing-adventure-mzoz3p7.pages.github.io/_generated/astropathdb/index.html).

[SciServer Compute](https://apps.sciserver.org/compute/) is a compute environment offered by the [SciServer](https://sciserver.org/) for public use. For convenience, we have also included a brief introduction describing how to use [SciServer Compute](https://apps.sciserver.org/compute/) to access our datasets, in the [Getting Started with SciServer Compute](https://laughing-adventure-mzoz3p7.pages.github.io/intro/getting_started_with_sciserver_compute.html#getting-started-with-sciserver-compute) section of the documentation. 

Moreover, we include some very basic instructions of how to set up a local [Jupyter](https://jupyter.org/) environment using [VSCode](https://code.visualstudio.com/) in [Setting up A Local Environment](https://laughing-adventure-mzoz3p7.pages.github.io/intro/local_environment.html). Then we extend those instructions to detail how we recommend logging into [SciServer](https://sciserver.org/) locally for data access in the [Logging into SciServer Locally](https://laughing-adventure-mzoz3p7.pages.github.io/intro/logging_into_sciserver_locally.html) section of the documentation. 

For additional details , please refer to the [documentation](https://laughing-adventure-mzoz3p7.pages.github.io/).

## Installation
For local installation, clone the repository with: <br>
```
git clone https://github.com/AstroPathJHU/astropathpy-db.git
```
Then navigate to the repository in a command prompt and use uv to create the
project environment and install the locked dependencies:
```
uv sync --no-default-groups
```

Run commands in the project environment with `uv run`, for example
`uv run python` or `uv run pytest tests`.

Additional builds can be found on the on the [installation page](https://laughing-adventure-mzoz3p7.pages.github.io/intro/astropathdbpy_install.html) of the documentation.

To install the package on the [SciServer](https://sciserver.org/) please refer to the end of the [Getting Started with SciServer Compute](https://laughing-adventure-mzoz3p7.pages.github.io/intro/creating_containers.html) section of the documentation.

## Testing
The tests replay recorded CasJobs traffic from `tests/cassettes/casjobs.yaml`, so they run
without SciServer credentials:
```
uv run pytest
```

When a query is added or changed, re-record the cassette against the live database with
your SciServer credentials and commit the result:
```
uv run pytest --record-mode=rewrite --username <user> --password <password>
```
Credentials may also be given as the `SCISERVER_USERNAME` and `SCISERVER_PASSWORD`
environment variables.

## Contributing
See the [Contributing Page](https://laughing-adventure-mzoz3p7.pages.github.io/intro/contributing.html) for details on how to contribute.
