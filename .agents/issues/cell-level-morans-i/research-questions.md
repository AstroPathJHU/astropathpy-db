---
type: research-questions
repos:
  - identifier: AstroPathJHU/astropathpy-db
    sha: 64a7a0fef88f70eecdf6cfc9f7b598668ee183f9
  - identifier: AstroPathJHU/sidus
    sha: cc6e81b4530b9c94bf977c8a9bb5e083fe6a5d24
---

# Research Questions: Cell-level Moran's I on AstroPath samples

## Key Context Pointers

- `docs/pkg_examples_tutorials/spatial_clustering/morans_i.ipynb` on branches `moran` and
  `docs-cleanup` (commit `ef10bc9`)
- `docs/database_schema/defs/yml/database_columns.yml`: tables `neighbors`, `neighborsdr`,
  `neighborsrr`, `contactneighbors`, `celltag`, `constants`
- `src/astropathdb/db_io/load_sample.py` › `load_astrosample`
- `src/astropathdb/analysis/`, `src/astropathdb/tools/`
- `/Users/bgreen42/code/repos/sidus` (branch `dev`): `sidus/tools/spatial.py`,
  `sidus/analysis/spatial.py`
- Packages: `esda` 2.10.0, `libpysal` 4.15.1, `holoviews` 1.23.2

## Questions

1. In `docs/database_schema/defs/yml/database_columns.yml` and the schema pages built from
   it, what is one row of `neighbors`, `neighborsdr`, `neighborsrr`, and `contactneighbors`,
   what does each column hold, and which public databases have each table? On the live
   server, for one sample of `apmifwsi001_DR2`: how many rows are there, what range and unit
   does `dist` have, is a pair stored once or in both directions, and does every cell of
   `celltag` appear?
2. In `src/astropathdb/db_io`, how does `AstroDB.query` send raw T-SQL to the server, and
   what bounds the size and the run time of a result today?
3. In `src/astropathdb/db_io/load_sample.py`, what does `load_astrosample` put in the
   `SpatialData` it returns for one sample: the element names, the geometry and coordinate
   unit of the cell positions, the table that holds phenotype and marker expression, and the
   key that links a cell across them?
4. In `src/astropathdb/analysis` and `src/astropathdb/tools`, what do the existing analysis
   functions take, where do they write their results, how are they exported, and which tests
   cover them?
5. In `sidus` on `dev`, starting from `sidus/tools/spatial.py` and
   `sidus/analysis/spatial.py`, what neighbor-graph, spatial-statistics, or autocorrelation
   code exists, what does each function take and return, and what number of cells is each
   written for? Which `sidus.plotting` entry points draw HoloViews figures?
6. In `docs/conf.py` and `docs/pkg_examples_tutorials`, how does the docs build execute and
   render an example notebook, and how do the existing notebooks embed HoloViews output?
7. In `esda` 2.10 and `libpysal` 4.15, how do `Moran` and `Moran_Local` compute the
   statistic and its inference, which weights objects do they accept, and how do the time and
   memory of the weights construction and of the permutations grow between 10^5 and 10^6
   points?
