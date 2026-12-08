---
date: 2026-12-07T02:45:00-05:00
repos:
  - identifier: "AstroPathJHU/astropathpy-db"
    sha: 2b82866f177e1904f8c5f78dddf9da134f562cc6
  - identifier: "AstroPathJHU/sidus"
    sha: cc6e81b4530b9c94bf977c8a9bb5e083fe6a5d24
topic: "Cell-level Moran's I on AstroPath samples"
type: research
tags: [research, morans-i, neighbors-table, esda, libpysal, sidus, notebooks]
status: complete
---

# Research: Cell-level Moran's I on AstroPath samples

## Research Question

1. What is one row of `neighbors`, `neighborsdr`, `neighborsrr`, and `contactneighbors`,
   what does each column hold, and which public databases have each table? On the live
   server, for one sample: how many rows, what range and unit of `dist`, one direction or
   two, and does every cell of `celltag` appear?
2. How does `AstroDB.query` send raw T-SQL to the server, and what bounds the size and the
   run time of a result today?
3. What does `load_astrosample` put in the `SpatialData` it returns for one sample?
4. What do the existing functions of `astropathdb.analysis` and `astropathdb.tools` take,
   where do they write results, how are they exported, and which tests cover them?
5. What neighbor-graph, spatial-statistics, or autocorrelation code exists in `sidus` on
   `dev`, and which `sidus.plotting` entry points draw HoloViews figures?
6. How does the docs build execute and render an example notebook, and how do notebooks
   embed HoloViews output?
7. How do `esda.moran.Moran` and `Moran_Local` compute the statistic and its inference,
   which weights objects do they accept, and how do time and memory grow between 10^5 and
   10^6 points?

## Research Methodology

This document describes the current system using facts from code, tests, and available
documentation. Open questions identify behavior that remains to be traced or understood.

Three agents read `astropathpy-db` and `sidus`. One read the installed `esda` 2.10.0 and
`libpysal` 4.15.1 and timed them on uniform random points. Two ran probes against the live
`apmifwsi001_DR2` database, `SELECT` only, on samples 5, 27, and 44. Probe timings are from
one Apple M3 Max, 14 cores, 36 GB. The probe scripts and their outputs are on the local
branch `prototype/cell-level-morans-i` under `prototypes/cell-level-morans-i/`; a path
below that starts with `probe_db/`, `probe_local/`, or `esda_bench/` is under that folder.
The probes are throwaway code.

Findings 12 to 14 and the image measurement of finding 4 were measured afterwards with
inline read-only queries and one local simulation; no script was kept.

"Measured" marks a check that was run. Every other statement was read from code or docs.

## Summary

The `neighbors` table of every public database is a complete edge list: each pair of cells
closer than 50 pixels (24.94 µm at `pscale` 2.005 px/µm), stored in both directions, with
the phenotype, expression bitmask, and tumor distance of both cells. Global and local
Moran's I computed from it in T-SQL match a local SciPy computation to 3e-13 for a
phenotype indicator. One sample takes 2 to 5 seconds. The table cannot express a
neighborhood of 24.94 µm or more, and no permutation test runs in SQL.

`esda` 2.10.0 computes the same statistic from a sparse lag and accepts a `W` or a `Graph`.
On real cells it handles sample 5 (149,926 cells) in seconds. `Moran_Local` copies the
whole value vector once per cell, so its time grows with the square of the cell count: 470
seconds at one million cells, and it did not finish in 10 minutes on sample 44 (2,724,135
cells). It reports a cell with no neighbor as significant, and its p-values for a 0/1
value depend on floating-point rounding.

A `scipy.sparse` computation written for the probe reproduces `esda` to 1e-12 on identical
weights and ran sample 44 in under a minute with a peak of 4.4 GB. `sidus` holds no such
code: its only spatial graph is a dense distance matrix inside the SpaGCN wrapper, and
`sidus/analysis/spatial.py` is a docstring that names Moran's I.

`neighborsdr` pairs every cell with the points of a uniform random field closer than 50
pixels, so a cell's positive neighbors can be tested against its random neighbors with no
simulation. That test measures the density of positive cells against uniform tissue. The
labeling test, exact from `neighbors` alone, measures the mix of cells around a cell, which
is the null of local Moran's I. On random labels over uneven cell density only the labeling
test stays silent.

A loaded sample already carries what a cell-level statistic needs in one table:
coordinates in `obsm["spatial"]`, phenotype in `obs`, and marker expression in `X`.
Cell-level Moran's I of the CD8 indicator is 0.10 to 0.22, three to five times lower than
the grid-square values of the `docs-cleanup` notebook, and it ranks samples 5 and 27 in the
opposite order.

## Detailed Findings

### 1. `neighbors` holds every pair of cells closer than 50 pixels, in both directions

Documented:

- `neighbors` is "the neighboring pairs of cells within 50 pixels"
  (`docs/database_schema/defs/yml/table_definitions.yml:181-185`). `neighborsdr` and
  `neighborsrr` hold "data - random" and "random - random" pairs (`:187-193`).
  `contactneighbors` has no description.
- Columns (`docs/database_schema/defs/yml/terms.yml:1146-1204`, `:1386-1387`): `c1`, `c2`
  are cell ids; `ptype1`, `ptype2` lineage phenotypes; `pexp1`, `pexp2` the expression
  bitmask; `dist` "the distance between the two cell centers"; `tdist1`, `tdist2` the signed
  distance to the tumor boundary; `r` "a rank assigned to a unique set".
- All five databases of `database_columns.yml` have `neighbors`, `neighborsdr`, and
  `neighborsrr` (`:525-548` for `apmifwsi001_DR2`). Only `apmifwsi002_DR3` has
  `contactneighbors` (`:1021-1032`).
- Per-cell values live in `celltag` (`:284-301`): `cellid`, `px`, `py`, `ptype`,
  `exprphenotype`, `tdist`, and the continuous columns such as `cmembrane520`.

Measured on `apmifwsi001_DR2` (`probe_db/p1.py`, `p2.py`, `p5.py`, `a1.py` to `a4.py`):

| Fact | Sample 5 | Sample 27 |
|---|---|---|
| Cells in `celltag` | 149,926 | 63,556 |
| Rows in `neighbors` | 2,395,054 | 1,054,428 |
| `dist` range (pixels) | 0.19 to 50.0 | 0.44 to 49.9996 |
| Cells with no pair at the cap | 373 (0.25%) | 32 (0.05%) |
| Pairs per cell at the cap, mean | 15.98 | 16.59 |
| Cells with no pair at 10 µm | 17,488 (11.7%) | 4,924 (7.7%) |

- `dist` is in `celltag` pixels: it matches `px`, `py` to 1e-10. `pscale` is 2.005073
  px/µm for both samples, so the cap is 24.94 µm.
- The table keeps `dist < 50`. Against a KD-tree at 50 pixels the table lacks only the
  1,166 pairs at exactly 50.0, and holds every other pair, within and across image fields.
- Each pair is stored as `(c1, c2)` and `(c2, c1)`, with no duplicate and no self-pair.
- `c1` and `c2` equal `celltag.cellid`. `ptype1`, `pexp1`, `tdist1` equal that cell's
  `ptype`, `exprphenotype`, `tdist` (checked on sample 27).
- `r` is the rank of `dist` among the neighbors of `c1`, 1 for the nearest. It matched a
  computed rank in 99.9992% of rows.
- `neighborsdr` and `neighborsrr` hold rows for both samples, with `dist` under 50 pixels.
  What their random points are was not established.

#### Testing Patterns

No code, test, or notebook on `moran`, `docs-cleanup`, `spec/casjobs-hotspot`, or
`spec/lag3-analysis` queries a `neighbors` table. The cassette `tests/cassettes/casjobs.yaml`
names it only in `INFORMATION_SCHEMA` listings.

### 2. Moran's I computed in T-SQL from `neighbors` matches a local computation

Measured (`probe_db/sqlq.py`, `validate.py`). The four queries share this header and these
common table expressions; `@d` is in microns:

```sql
declare @s int = 27, @d float = 15.0;
declare @dpx float = @d * (select value from dbo.constants where sampleid = @s and name = 'pscale');
if @dpx >= 50 throw 50001, 'cut-off at or beyond the table maximum of 50 pixels', 1;

with c as (select cellid, cast(case when ptype = 1 then 1.0 else 0.0 end as float) as x
           from dbo.celltag where sampleid = @s),
m as (select count_big(*) as n, avg(x) as xbar from c),
z as (select c.cellid, c.x - m.xbar as z from c cross join m),
e as (select c1, c2 from dbo.neighbors where sampleid = @s and dist <= @dpx),
lg as (select e.c1 as cellid, count_big(*) as k, sum(zj.z) as zsum
       from e join z zj on zj.cellid = e.c2 group by e.c1)
```

Global I with row-standardized weights:

```sql
select max(m.n) as n, count_big(*) as n_with_neighbors,
       max(m.n) * 1.0 / count_big(*) * sum(z.z * lg.zsum / lg.k) / (select sum(z * z) from z)
         as moran_i_row_standardized
from z join lg on lg.cellid = z.cellid cross join m;
```

One row per cell:

```sql
select z.cellid, z.z, coalesce(lg.k, 0) as n_neighbors, lg.zsum / lg.k as lag_z,
       z.z * (lg.zsum / lg.k) / (sum(z.z * z.z) over () / count_big(*) over ()) as local_i
from z left join lg on lg.cellid = z.cellid
order by z.cellid;
```

Sample 27 at 15 µm, value 1 when `ptype = 1` (CD8):

| Query | Time | Rows | Result | Largest difference from SciPy |
|---|---|---|---|---|
| Global, binary weights | 2.5 s | 1 | 0.366421 | 2.6e-14 |
| Global, row-standardized | 2.2 s | 1 | 0.223914 | 2.4e-13 |
| One row per cell | 5.4 s | 63,556 | local I | 7.9e-13 |
| Global, `cmembrane650` | 2.8 s | 1 | 0.659428 | 2.2e-10 |

- A cell with no neighbor counts in `n`, in the mean, and in the sum of squares. Under
  row-standardized weights the factor `n / S0` is `n` over the number of cells with a
  neighbor. The per-cell query returns NULL lag and NULL local I for such a cell.
- Ten samples in one query took 35.9 s once their ids were written as literals. Nesting
  the query that selects the ten samples failed twice with CasJobs error 500, "Query
  exceeds queue time" (`probe_db/run_ten.py`, `ten.out`).
- Sample 5 alone took 5.0 s and gave 0.1405. Its result was not compared with SciPy.

### 3. `AstroDB.query` posts synchronously and sets no limit of its own

- `AstroDB.query` is `SciBase.query` (`src/astropathdb/db_io/dbconnect.py:627-712`). A
  string is posted to `{CasJobsRESTUri}/contexts/{db}/query` (`:272-338`) and returns a
  `DataFrame`. A sequence of queries runs on 25 threads (`:340-400`).
- `db_io` sets no row limit, no timeout, and no chunking. It retries HTTP 503 up to 15
  times (`:229-239`). `long=True` submits a CasJobs job for a query past "the synchronous
  time limit" (`:659`), which the repo does not state.
- A bare `AstroDB(database=...)` resolves credentials in a fixed order that ends with
  `scicreds/sciserver_creds.txt` (`src/astropathdb/db_io/credentials.py:232-262`).
- `db.cellmeta.get_ptype(name)` maps a phenotype name to its `ptype`
  (`src/astropathdb/db_io/build_astrodb.py:404-422`). `expression_columns` (`:342`) and
  `expression_targets` (`:358`) list the `celltag` expression columns and their markers.

Measured: the server refused a query at about 75 s of queue time, and refused a single
download of sample 44's 2,724,135 cells with "results exceed memory"; six `cellid` ranges
succeeded (`probe_local/dl44.py`).

#### Testing Patterns

`tests/db_io/test_build_astrodb.py:119` covers `get_ptype`. Database tests replay
`tests/cassettes/casjobs.yaml`.

### 4. A loaded sample carries coordinates, phenotype, and expression in one table

- `load_astrosample` (`src/astropathdb/db_io/load_sample.py:394-405`) names elements
  `sampleid_<id>_<element>`. `cells_positions`, `cells_boundaries`, and `cells_table`
  default to an empty mapping and load nothing.
- `cells_table=True` creates the table `sampleid_<id>_mIF` (`:276-285`) and a points
  element (`:224-225`):
  - `X`: the expression columns of `cellmeta.expression_columns`, named like
    `cmembrane520`; `var["targets"]` holds the marker names.
  - `obs`: `ptype`, `exprphenotype`, `tdist`, `sampleid`, `region`, `batchid`.
  - `obsm["spatial"]`: `[py, px]`, in that order
    (`src/astropathdb/shared/_constants/apconst.py:60`; `sidus/utils/_tables.py:490`).
- Measured on sample 27: the points element and `obsm["spatial"]` are transposed against
  the image. `sampleid_27_image` is 13,056 wide (`x`) and 11,520 tall (`y`) at `scale0`
  with an identity transform. `celltag.px` runs from 1,530 to 13,040 and `py` from 2,067
  to 9,679. `sampleid_27_cells_points` holds `x` from 2,067 to 9,679 and `y` from 1,530 to
  13,040 (`load_sample.py:218-228` renames `py` to `x`).
- `cells_positions=True` creates a shapes element from the `pos` geometry of `celltag`
  with `radius = 5` and an identity transform to `global` (`:194-199`).
- `cellid`, as a string, links the table to the shapes.
- The notebook on `moran` calls `load_astrosample(cell_positions=True, cell_tables=True)`.
  Neither keyword exists in the current signature.

#### Testing Patterns

`tests/db_io/test_load_astrosample.py:9-94` checks the shapes of positions, boundaries, and
the table, for one and two samples. No test checks `var`, the `obs` names, `obsm`, or the
`cellid` link.

### 5. `astropathdb.analysis` functions return a `DataFrame` and store nothing

- `AnalysisBase.__init__` takes `sdata=None, astrodb=None, table_name=None, **data_filters`
  (`src/astropathdb/analysis/analysis_utils.py:35-55`). The five public functions of
  `cell_metrics.py:366-396` pass `*args, **kwargs` to it and return a `DataFrame`.
- `tools.get_spatial_heatmap` (`src/astropathdb/tools/spatial_heatmap.py:126`) is the one
  function that stores a result: an image element named
  `sampleid_<id>_hmap_<scale>[_<column>]_<image_id>` (`:113-123`).
- `analysis/__init__.py:3-20` and `tools/__init__.py:3-5` import each public name and list
  it in a tuple `__all__`.
- Only `tools/spatial_heatmap.py:8` imports `sidus`.

#### Testing Patterns

`tests/analysis/test_cell_metrics.py` covers the five `cell_metrics` functions: four on the
`wsi01` fixture, which replays the cassette, and two on a synthetic `AnnData` (`:74-100`).
`get_spatial_heatmap` and `estimate_density_table_auc` have no test.

### 6. `sidus` has no spatial neighbor graph and no Moran's I

- `src/sidus/analysis/spatial.py:1-25` is a module docstring with no code. It says the
  "neighborhood networks and lagged vectors are computed in the tools module, while the
  spatial statistics are computed here", and names Moran's I and Geary's C.
- `src/sidus/tools/spatial.py` holds geometry joins and rasterization, no neighbor code.
- The only spatial graph is in `src/sidus/tools/cluster/spagcn_method.py`: a dense
  `scipy.spatial.distance.cdist` matrix (`:169`) with a Gaussian kernel (`:209`).
- No spec, ADR, glossary entry, or doc page plans spatial statistics.
- `pyproject.toml:14-34` requires `holoviews`, `bokeh`, `scanpy`, and `spatialdata`. It
  declares none of `esda`, `libpysal`, `numba`, `datashader`, `scikit-learn`. `numba`,
  `datashader`, and `scikit-learn` are in `uv.lock` as transitive dependencies.
- `pl.ensure_backend("bokeh")` (`src/sidus/plotting/hv_plot.py:22`) loads the HoloViews
  backend. `pl.scatter_plot` (`:83`) colors by an `obs` or `var` column and rasterizes
  above 5,000 points (`src/sidus/shared/_constants/plotconst.py:16`). `SpatialPlot` and
  `SubPlots` draw with matplotlib.

#### Testing Patterns

No test targets `analysis/spatial.py`. `tests/tools/cluster/test_spagcn_method.py` has one
slow end-to-end test. `sidus.testing.create_sdata` and `create_points` build a
`SpatialData` with points and a table.

### 7. `esda` computes Moran's I from a sparse lag, and `Moran_Local` costs O(n²) time

Paths are in the installed `esda` 2.10.0 and `libpysal` 4.15.1, which match their tags.

- `Moran` (`esda/moran.py` L182-271): `I = (n / s0) · Σ z_i (Wz)_i / Σ z²`, with
  `EI = −1/(n−1)` and variances under normality and randomization from `s0`, `s1`, `s2`.
  It draws permutations from NumPy's global state (L206-209) and has no seed argument.
- `Moran_Local` (L1334-1468): `Is = (n−1) · z_i (Wz)_i / Σ z²`, which is the textbook
  `z_i (Wz)_i / m2` times `(n−1)/n`. Quadrants are 1 HH, 2 LH, 3 LL, 4 HL.
- The conditional permutations run in `esda/crand.py`. `_prepare_univariate` (L585-592)
  builds a length-n mask and a length-n copy of the values for every cell.
- `Moran_Local` accepts `island_weight` and never uses it (L1344). Measured on a toy
  graph (`esda_bench/isl.py`): a point with no neighbor gets `Is = 0`, quadrant 3, and
  `p_sim = 0.01`, the smallest value 99 permutations allow.
- Both classes accept a `W` or a `Graph`. A `WSP` or a SciPy sparse array fails with
  `AttributeError` (measured).
- `W` stores neighbors and weights as dicts of Python lists
  (`libpysal/weights/weights.py` L134-197). `Graph` stores one pandas row per edge.
- `Moran` on a `Graph` calls `w.summary()` for `s0`, `s1`, `s2`
  (`libpysal/graph/_summary.py` L165 on), which also computes sparse matrix products.
- `weights.Kernel` loops over points in Python (`libpysal/weights/distance.py` L702-745).
  `Graph.build_kernel` with default arguments builds a dense n × n matrix.
- `esda.fdr(pvalues, alpha)` (`esda/util.py`) returns one cut-off, not adjusted p-values.
  `Moran_Local` applies no correction.

Measured on uniform random points, `Graph.build_knn`, serial, `keep_simulations=False`
(`esda_bench/bench*.py`):

| Points | Neighbors | `Moran_Local`, 99 permutations | Peak memory |
|---|---|---|---|
| 100,000 | 10 | 4.7 s | 0.7 GB |
| 100,000 | 100 | 6.1 s | 2.0 GB |
| 1,000,000 | 10 | 430 s | 2.3 GB |

`keep_simulations=True` raised the peak from 0.7 GB to 2.3 GB at 100,000 points with 999
permutations. No upstream document gives a timing at 10^5 points or more.

### 8. On real cells, `esda` handles 150,000 cells in seconds and stops near one million

Measured (`probe_local/bench_esda.jsonl`): `DistanceBand` at 25 µm, about 16 neighbors per
cell, row-standardized, 999 permutations, `keep_simulations` at its default of `True`.
Sizes marked "syn" tile sample 5.

| Cells | Build weights | `Moran` | `Moran_Local`, 1 core | `Moran_Local`, 14 cores |
|---|---|---|---|---|
| 63,556 (sample 27) | 0.7 s | 1.8 s | 4.2 s | 1.9 s |
| 149,926 (sample 5) | 1.6 s | 4.0 s | 15.2 s | 6.7 s |
| 300,000 (syn) | 3.5 s | 6.9 s | 49.5 s | 14.4 s |
| 600,000 (syn) | 7.4 s | 13.3 s | 176 s | 201 s |
| 1,000,000 (syn) | 13.3 s | 22.0 s | 470 s | 356 s |
| 2,724,135 (sample 44) | 48 s, 13.9 GB | 69 s, 15.7 GB | stopped at 600 s | stopped above 16 GB |

- At sample 5, `KNN` with k = 10 and the `Graph` builders cost about the same as the band:
  13.3 to 14.7 s for `Moran_Local` on one core.
- The first call compiles the numba kernels: about 7 s on one core, 17 s or more on 14.

### 9. A `scipy.sparse` computation reproduces `esda` and handles 2.7 million cells

Measured (`probe_local/probe_sparse_moran.py`, `agreement.py`, `bench_sparse.jsonl`). The
probe builds a CSR matrix from `scipy.spatial.cKDTree` and runs the conditional
permutations in a numba loop that skips the cell itself by index.

Agreement with `esda` on identical weights, over 12 cases (a 20,003-cell crop, sample 27,
sample 5; CD8 indicator and `log1p(cmembrane540)`; 25 µm band and k = 10):

| Quantity | Largest difference |
|---|---|
| Global `I` | 3.2e-15 |
| `EI`, `VI_norm`, `VI_rand` | 0 |
| Local `Is`, after the `(n−1)/n` factor | 6.3e-13 |
| Quadrants | 0 mismatches |
| `EIc`, `VIc` | 4e-17, 6e-13 |
| Local z-score correlation with `z_sim` | at least 0.9990 |

Time in seconds, 999 permutations, 14 numba threads, 25 µm band:

| Cells | Build | I and moments | Global permutations | Local, analytic | Local permutations | Peak |
|---|---|---|---|---|---|---|
| 149,926 (sample 5) | 0.12 | 0.05 | 1.9 | 0.02 | 0.26 | 1.0 GB |
| 1,000,000 (syn) | 0.77 | 0.32 | 16.4 | 0.15 | 1.7 | 2.0 GB |
| 2,724,135 (sample 44) | 2.5 | 0.88 | 46.4 | 0.47 | 7.2 | 4.4 GB |

The share of cells with a local p-value below 0.05 depends on how ties are counted when
the value is 0/1. Sample 5, k = 10:

| Value | `esda` `p_sim` | `esda`'s stored simulations, ties within 1e-9 counted | Sparse probe |
|---|---|---|---|
| CD8 indicator | 5.9% | 16.0% | 16.0% |
| `log1p(cmembrane540)` | 45.2% | 45.2% | 45.6% |

### 10. Cell-level Moran's I is lower than the grid version and ranks the two samples the other way

Measured (`probe_local/values_E.csv`), global I, binary row-standardized weights:

| Sample | Neighbors | Mean count | No neighbor | CD8 indicator | `log1p(cmembrane540)` |
|---|---|---|---|---|---|
| 5 | 25 µm band | 16.1 | 368 | 0.112 | 0.467 |
| 5 | 50 µm band | 63.4 | 66 | 0.096 | 0.375 |
| 5 | k = 10 | 10 | 0 | 0.125 | 0.526 |
| 5 | k = 30 | 30 | 0 | 0.107 | 0.425 |
| 27 | 25 µm band | 16.7 | 32 | 0.192 | 0.654 |
| 27 | 50 µm band | 64.6 | 1 | 0.163 | 0.575 |
| 27 | k = 10 | 10 | 0 | 0.218 | 0.707 |
| 27 | k = 30 | 30 | 0 | 0.187 | 0.629 |

- The `docs-cleanup` notebook reports 0.54 for sample 5 and 0.49 for sample 27, for the
  CD8 fraction of 100 µm squares. At the cell level sample 27 is higher under all four
  neighbor definitions.
- Dropping the cells with no neighbor changes I by at most 0.001.
- No sample has two cells at one position.
- From the database at 15 µm (finding 2), ten samples, CD8 indicator: non-responders 71,
  27, 49, 74, 36 give 0.119, 0.224, 0.070, 0.184, 0.072; responders 24, 76, 30, 7, 42 give
  0.325, 0.248, 0.224, 0.123, 0.187.

### 11. The docs build renders stored notebook outputs through `nbsphinx`

- `docs/conf.py:48-62` loads `nbsphinx` and sets no execution option, so a notebook with
  stored outputs is rendered as committed and a notebook without outputs is executed.
- 17 of 22 notebooks carry outputs. `metrics/expression_histograms.ipynb` and
  `data_clustering_approaches/normal_umap.ipynb` store HoloViews output as
  `application/vnd.holoviews_exec.v0+json` with `text/html`.
- `docs/pkg_examples_tutorials/examples_and_tutorials.rst` lists each notebook in a hidden
  toctree and in a grid of `:ref:` labels. Each notebook opens with a raw RST label cell.
- `pl.ensure_backend` is used nowhere on `moran`. The `docs-cleanup` notebook calls it.

### 12. `neighborsdr` pairs every cell with the random points closer than 50 pixels

Measured on `apmifwsi001_DR2`, sample 27, in 21.3 s (each query 1 to 7 s):

| Table | Rows | What a row is |
|---|---|---|
| `randomcell` | 51,854 | one random point: `cellid, hpfid, px, py, pos, tdist, rdist` |
| `neighborsdr` | 736,663 | one cell `c1` and one random point `c2`, stored once |
| `neighborsrr` | 597,060 | two random points, stored in both directions |

- The random field is uniform over the good tissue: 5,971 points per mm² of
  `samplestats.goodtissuearea` (8.683632 mm²), and 87.9% of the points have `tdist <= 0`
  where tumor is 88.0% of that area. `rdist` is 32768 in every row.
- Random ids and cell ids share one range (random 27000800011 to 27008001992, cells
  27000800004 to 27008001400), so `neighborsdr.c2` joins `randomcell` and never `celltag`.
- In `neighborsdr`, `c1` is always a `celltag` cell (63,555 of 63,556 appear) and `ptype1`
  and `pexp1` equal its `celltag` values in every row. `dist` runs from 0.04 to 49.999979
  pixels and equals the `px`, `py` distance to 7e-15.
- A cell has 11.59 random neighbors on average (1 to 27) and 16.59 cell neighbors.
- `neighbors`, `neighborsdr`, `neighborsrr`, and `randomcell` also exist in `wsi01`,
  `wsi02`, and `apmifwsi011_DR3` (`sys.tables`).

### 13. The random-field test follows cell density; the labeling test does not

Two exact tests exist for a 0/1 value with `s` positive neighbors among `k`, `R` random
neighbors, `N1` positive cells, `n` cells, and `N_R` random points:

- Labeling: `s` is hypergeometric with population `n - 1`, `N1 - x` successes, `k` draws.
  It is the distribution a conditional permutation of the values samples.
- Random field: `s` given `s + R` is hypergeometric with population `(N1 - x) + N_R`,
  `N1 - x` successes, `s + R` draws.

Measured by simulation: 63,556 cells, 51,854 uniform random points, a radius giving 11.6
random neighbors, values assigned at random so that no cell is truly significant, two-sided
p, Benjamini-Hochberg at 0.05. Share of cells labelled:

| Cell density | Neighbors / uniform expectation | Positive 10% | 50% | 90% | Labeling test |
|---|---|---|---|---|---|
| Uniform | 1.00 | 0% | 0% | not run | 0% |
| Linear gradient | 1.34 | 0.04% | 0.40% | not run | 0% |
| 2.2x over 10% of the area | 1.15 | 0% | 1.25% | 3.23% | 0% |
| 2.5x over 25% of the area | 1.74 | 0.84% | 30.91% | 44.96% | 0% |
| 4x over 10% of the area | 1.97 | 13.14% | 38.91% | 42.43% | 0% |

Sample 27 has 1.17 times the cell neighbors a uniform spread of its cells would give
(16.59 against 63,556 / 51,854 x 11.59).

### 14. Intensities are never negative, and most samples exceed 250,000 cells

Measured on `apmifwsi001_DR2`:

- `cellmeta.expression_columns` and `expression_targets` pair `cmembrane520` with PDL1,
  `cmembrane540` with CD8, `cnucleus570` with FoxP3, `centirecell620` with Tumor,
  `cmembrane650` with PD1, and `centirecell690` with CD163.
- In samples 5, 27, and 44 no intensity is negative and the minimum is 0 in most columns,
  so `log` is undefined for some cells and `log(1 + x)` for none.
- Samples 5 and 27 hold no NULL intensity. Sample 44 holds 5 cells with NULL
  `cmembrane520`, `cmembrane540`, and `cmembrane650`, which is why Moran's I of
  `log1p(cmembrane540)` came back NaN for that sample in the local probe.
- 53 samples hold 30,791,309 cells, from 44,390 (sample 71) to 2,724,135 (sample 44); 31
  exceed 250,000 cells and 10 exceed one million. `pscale` is 2.005073 in all of them.
- `clinical.response` is `Responder` for 34 samples and `Non-Responder` for 19. The
  `clinical` table of the other databases has other columns and no `response`
  (`docs/database_schema/defs/yml/database_columns.yml`).
- The smallest samples elsewhere: `wsi02` sample 104 (2,877 cells), `apmifwsi011_DR3`
  sample 669 (3,738), `wsi01` sample 41 (8,244).

## Code References

Key files, not exhaustive.

- Schema: `docs/database_schema/defs/yml/database_columns.yml`, `table_definitions.yml`,
  `terms.yml`.
- Database access: `src/astropathdb/db_io/dbconnect.py` (`SciBase.query`),
  `credentials.py`, `build_astrodb.py` (`CellMeta`).
- Sample loading: `src/astropathdb/db_io/load_sample.py`, `_sample_utils.py`,
  `src/astropathdb/shared/_constants/apconst.py`.
- Analysis and tools: `src/astropathdb/analysis/analysis_utils.py`, `cell_metrics.py`,
  `src/astropathdb/tools/spatial_heatmap.py`.
- Notebooks: `docs/pkg_examples_tutorials/spatial_clustering/morans_i.ipynb` on `moran`
  and on `docs-cleanup`; `docs/conf.py`.
- `sidus`: `src/sidus/analysis/spatial.py`, `src/sidus/tools/spatial.py`,
  `src/sidus/tools/cluster/spagcn_method.py`, `src/sidus/plotting/hv_plot.py`.
- Probes: branch `prototype/cell-level-morans-i`, `prototypes/cell-level-morans-i/`.

## Architecture Documentation

- `src/astropathdb/analysis/analysis_utils.py` › `AnalysisBase`: an analysis takes `sdata`
  or `astrodb` plus filters and returns a `DataFrame`.
- `src/astropathdb/db_io/load_sample.py` › `sidus_element_label`: every element of a
  sample is named `sampleid_<id>_<element>`.
- `src/astropathdb/analysis/__init__.py`: a public function is imported by name and listed
  in the tuple `__all__`.
- `src/sidus/analysis/spatial.py`: graphs and lagged vectors belong in `sidus.tools`,
  statistics in `sidus.analysis`.
- `docs/pkg_examples_tutorials/examples_and_tutorials.rst`: a notebook is registered in a
  hidden toctree and a `:ref:` grid, and opens with a raw RST label.

Data flow today, from the database to a statistic:

```text
celltag (cellid, px, py, ptype, expression)        neighbors (c1, c2, dist < 50 px)
  └─ load_astrosample(cells_table=True)               └─ AstroDB.query(T-SQL)
       └─ sampleid_<id>_mIF                                └─ DataFrame
            X: expression   obs: ptype   obsm["spatial"]: [py, px]
```

## Open Questions

- What `contactneighbors` holds.
- Whether `r <= k` in `neighbors` reproduces k nearest neighbors. Not run.
- Whether the sums `S1` and `S2` for analytic inference run in T-SQL inside the queue
  limit. Not run.
- The server's synchronous time and result-size limits, and whether `long=True` lifts
  them. The repo states neither.
- Whether `neighbors` is indexed on `sampleid`: `select top 8 ... where sampleid = 27` took
  27 s.
- Which geometry `radius = 5` gives the cell positions.
- Whether `pl.scatter_plot` can take spatial coordinates as its basis.
- Why `Moran_Local` on 14 cores was slower at 600,000 cells than at 1,000,000.
- The SQL of finding 2 was compared with SciPy for sample 27 at 15 µm only.
- How long one pass over `neighbors` takes for a sample of a million cells or more.
- Whether real tissue moves the random-field test as the simulated dense patch does.
