---
type: request
repos:
  - identifier: AstroPathJHU/astropathpy-db
    sha: 2b82866f177e1904f8c5f78dddf9da134f562cc6
  - identifier: AstroPathJHU/sidus
    sha: cc6e81b4530b9c94bf977c8a9bb5e083fe6a5d24
---

# Original Request: Cell-level Moran's I on AstroPath samples

> I'd like for you to help me implement this notebook for moran's I evaluation on samples
> from the astropath databases. A previous agent did this on a docs-cleanup branch but they
> tiled the regions and then where performing analysis on those rather than the cell
> positiions themselves. I would like you help to build a function that runs moran's I from
> one of these astropath samples. There are three options, the first one is to tree to query
> it using the neighbors table from the database, a second option would be to use edsa like
> I have here, and a third option would be to write an efficient method using a weighted
> graph locally. Can you explore those options? On the docs-cleanup path I did like the
> holoviews graphs that were rendered for the highly clustering grids as a scatter plot and
> the dot plot comparing response. Please use subagents where possible.

Desired result:

- A function that runs Moran's I on one AstroPath sample from the positions of its cells,
  not from grid squares.
- The Moran's I example notebook rebuilt on that function.
- Three ways to compute it explored first: the database `neighbors` table, `esda`, and a
  weighted graph built locally.
- Two figures kept from the `docs-cleanup` notebook: the HoloViews scatter plot of the
  strongly clustered grid squares, and the dot plot comparing Moran's I by response.

## Decisions after the research

> Choose option 1 and add a function for it in spatial here. store the script for option3
> in the ~/code/repo-agents/ folder and when a sidus port is ready for it I will add it.
>
> The notebook should analyze the full panel, all markers. Use dbo.MergeConfig to look up
> the values, dbo.phenotype to bind the lineage markers to the dbo.celltag table ptype, and
> then dbo.exprphenotype is a bit map that should be on cell tag for the exprmarkers there
> but they might also be booleans as extra columns.
>
> Also store the code for both plots and the queries in analysis under spatial here.
>
> To rasterize put it into a spatialdata and plot it over the image with sidus, then for
> the dotplots use holoviews and datashader.

Answers to three follow-up questions:

- Cell value: positivity (0/1) for the cohort dot plot and the image maps; the per-cell
  scatter uses each marker's continuous `celltag` column, found through `mergeconfig`.
- Lineage: one 0/1 value per `phenotype` row, matched on `ptype`, with `Other` left out.
- Significance:

  > Can you measure it from the random distribution of cells dbo.RandomCell? and its
  > neighbors table dbo.NeighborsDD and dbo.NeighborsDR? Data and random respectively?
  > If that's not possible just show the quadrants

The plan approved on 2026-12-07 returns the random-field test and the labeling test side
by side, and the maps use the random-field test unless told otherwise.

## Source Pointers

- `docs/pkg_examples_tutorials/spatial_clustering/morans_i.ipynb` on branch `moran`: the
  notebook to implement; it uses `esda.moran.Moran_Local` with `libpysal.weights`.
- `docs/pkg_examples_tutorials/spatial_clustering/morans_i.ipynb` on branch `docs-cleanup`
  (commit `ef10bc9`): the grid-square version, with the two figures to keep.
- The `neighbors` table of the AstroPath databases, in
  `docs/database_schema/defs/yml/database_columns.yml`.
- Packages: `esda`, `libpysal`, `holoviews`, `sidus`.
