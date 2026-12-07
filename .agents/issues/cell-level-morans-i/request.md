---
type: request
repos:
  - identifier: AstroPathJHU/astropathpy-db
    sha: 64a7a0fef88f70eecdf6cfc9f7b598668ee183f9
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

## Source Pointers

- `docs/pkg_examples_tutorials/spatial_clustering/morans_i.ipynb` on branch `moran`: the
  notebook to implement; it uses `esda.moran.Moran_Local` with `libpysal.weights`.
- `docs/pkg_examples_tutorials/spatial_clustering/morans_i.ipynb` on branch `docs-cleanup`
  (commit `ef10bc9`): the grid-square version, with the two figures to keep.
- The `neighbors` table of the AstroPath databases, in
  `docs/database_schema/defs/yml/database_columns.yml`.
- Packages: `esda`, `libpysal`, `holoviews`, `sidus`.
