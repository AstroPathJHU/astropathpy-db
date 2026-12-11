# <p align="center"><img src='./docs/_figs/astropathdb_logo.svg' alt="astropathdb" /></p>

[![Format and Lint](https://github.com/AstroPathJHU/astropathpy-db/actions/workflows/format-and-lint.yml/badge.svg?branch=main&event=push)](https://github.com/AstroPathJHU/astropathpy-db/actions/workflows/format-and-lint.yml)
[![Tests](https://github.com/AstroPathJHU/astropathpy-db/actions/workflows/pytests.yml/badge.svg?branch=main&event=push)](https://github.com/AstroPathJHU/astropathpy-db/actions/workflows/pytests.yml)
[![Sphinx Deployment](https://github.com/AstroPathJHU/astropathpy-db/actions/workflows/sphinx-deployment.yml/badge.svg?branch=main&event=push)](https://github.com/AstroPathJHU/astropathpy-db/actions/workflows/sphinx-deployment.yml)

[![python](https://img.shields.io/badge/Python-3.12-3776AB.svg?style=flat&logo=python&logoColor=ffdd54)](https://www.python.org)
[![python](https://img.shields.io/badge/Python-3.13-3776AB.svg?style=flat&logo=python&logoColor=ffdd54)](https://www.python.org)
# 
**A scalable computational interface for single-cell, whole-slide multiplex imaging data.**

Multiplex tissue imaging enables the investigation of cellular phenotypes, molecular expression, and spatial organization within intact tissue. At whole-slide resolution, these technologies generate extensive datasets whose analysis requires efficient access to cellular measurements, spatial information, and associated clinical metadata.

*astropathdb* is an open-source [Python](https://www.python.org/) package for accessing and analyzing the [AstroPath](https://www.astropath.org/) databases, a collection of whole-slide multiplex immunofluorescence datasets hosted through [SciServer](https://sciserver.org/).

The package provides a programmatic interface for constructing database queries, integrating cellular and clinical measurements, and performing spatial analyses. By supporting computation directly within the database, *astropathdb* enables researchers to investigate large datasets without requiring the complete transfer of underlying cellular measurements to local computing environments.

[Quick Start](https://astropathjhu.github.io/astropathpy-db/getting_started/quick_start.html) · [Explore Datasets](https://astropathjhu.github.io/astropathpy-db/data_reference/available_datasets.html) · [Documentation](https://astropathjhu.github.io/astropathpy-db/)

<p align="center"><img src='./docs/_figs/astropath_showcase.png' alt="A whole-slide multiplex image shown at three resolutions with its tumor annotation and single-cell phenotypes" /></p>

## Quick example

Connect to a dataset, summarize its cells inside the database, and load the images and annotations of one or many samples as `SpatialData`:

```python
from astropathdb import AstroDB, load_astrosample

astrodb = AstroDB(database="apmifwsi002_DR3")

# count the cells of each phenotype in every sample; only the counts are transferred
counts = astrodb.query("""
    SELECT c.sampleid, p.phenotype, COUNT(*) AS ncells
    FROM dbo.celltag c
    JOIN dbo.phenotype p ON p.ptype = c.ptype
    GROUP BY c.sampleid, p.phenotype
""")

# load the whole-slide images and tissue annotations of one or many samples
astrosample = load_astrosample(sampleid=[545, 548], astrodb=astrodb)
```

## Core capabilities

- **Explore scientific datasets.** Access multiplex immunofluorescence measurements, cellular phenotypes, tissue annotations, and associated clinical metadata across available AstroPath datasets.
- **Programmatic database querying.** Construct flexible and reproducible database queries using SQL, SQLAlchemy, and the Python interface provided by *astropathdb*.
- **Scalable data analysis.** Perform filtering, aggregation, and statistical computations directly within the database, reducing data transfer and local computational requirements.
- **Cohort-level analysis.** Integrate cellular and molecular measurements with specimen-level and clinical information to investigate biological variation across patient populations.
- **Spatial characterization.** Investigate cellular densities, molecular expression, spatial distributions, and relationships within the tissue microenvironment.
- **Spatial omics integration.** Convert database-derived measurements into `SpatialData` representations for downstream analysis and visualization with [sidus](https://astropathjhu.github.io/sidus/).

The [Data Reference](https://astropathjhu.github.io/astropathpy-db/data_reference/index.html) documents the AstroPath datasets, their [database schemas](https://astropathjhu.github.io/astropathpy-db/database_schema/_generated/database_schema.html), and their measurements. The [Tutorials](https://astropathjhu.github.io/astropathpy-db/tutorials/index.html) walk through complete analyses, and the [Examples](https://astropathjhu.github.io/astropathpy-db/examples/index.html) show focused scientific applications.

## Data access

The AstroPath databases are hosted through [SciServer](https://sciserver.org/). Researchers can access available public datasets following account registration and acceptance of the applicable data use agreements, as described in the [Data Access](https://astropathjhu.github.io/astropathpy-db/getting_started/data_access.html) page of the documentation.

Analyses can be performed within [SciServer Compute](https://apps.sciserver.org/compute/) or through a local Python environment:

- [Computing Environments](https://astropathjhu.github.io/astropathpy-db/getting_started/computing_environments.html) describes how to create a SciServer Compute container and install the package there, or how to work from your own computer.
- [Authentication](https://astropathjhu.github.io/astropathpy-db/getting_started/authentication.html) describes how to log into SciServer from your own computer.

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

Additional builds can be found on the [Installation](https://astropathjhu.github.io/astropathpy-db/getting_started/installation.html) page of the documentation.

To install the package on the [SciServer](https://sciserver.org/) please refer to the SciServer Compute tab of the [Computing Environments](https://astropathjhu.github.io/astropathpy-db/getting_started/computing_environments.html) page of the documentation.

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
See the [Contributing Page](https://astropathjhu.github.io/astropathpy-db/contributing.html) for details on how to contribute.

## Citation and publications

If you use *astropathdb* or the AstroPath datasets in your research, please cite the software and the publications associated with the corresponding datasets. The [documentation home page](https://astropathjhu.github.io/astropathpy-db/index.html#citation-and-publications) lists them.
