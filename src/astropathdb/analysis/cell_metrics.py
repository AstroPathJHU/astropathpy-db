"""Compute various metrics for cells."""

from collections.abc import Sequence

import numpy as np
import pandas as pd
from pandas import DataFrame
from sqlalchemy import Select, text, true
from sqlalchemy.orm import aliased

from astropathdb.analysis.analysis_utils import AnalysisBase
from astropathdb.shared._docs import _docstring

_RANDOM_POINTS_PER_MM2 = 8000.0000 / (1.004 * 1.344)


class CellCounts(AnalysisBase):
    """Class for methods to parse expression histogram inputs."""

    def build_and_run_query(self) -> None:
        """Build and run the query."""
        self.output_data = self.astrodb.query(self._build_cell_counts_query())

    def _build_all_cell_counts_query(self) -> aliased:
        #
        columns = ["sampleid", "count(*) as totalcells"]
        #
        query = self.astrodb.load_query_init(
            *columns,
            table_name="celltag",
            sampleid=self._data_filters.get("sampleid", None),
        )

        return aliased(query.group_by(text("sampleid")).subquery(), name="t1")

    def _build_phenotypes_query(self) -> aliased:
        return aliased(
            self.astrodb.select("ptype", "phenotype", table_name="phenotype").subquery(),
            name="p",
        )

    def _build_cell_counts_query(self) -> aliased:

        columns = [
            "sampleid",
            "phenotype as phenotype",
            "count(*) as count",
            "cast(count(*) as float) / totalcells as p",
            "totalcells as totalcells",
        ]
        query = self.astrodb.load_query_init(
            *columns, table_name="celltag", **self._data_filters
        )
        #
        t1 = self._build_all_cell_counts_query()
        p = self._build_phenotypes_query()
        #
        return (
            query.join(p, onclause=text("p.ptype = celltag.ptype"))
            .join(t1, onclause=text("celltag.sampleid = t1.sampleid"))
            .group_by(text("celltag.sampleid, phenotype, totalcells"))
            .order_by(text("1,2"))
        )


class CellDensities(AnalysisBase):
    """Class for methods to parse expression histogram inputs."""

    def build_and_run_query(self) -> None:
        """Build and run the query."""
        self.output_data = self.astrodb.query(self._build_cell_density_query())

    def _build_area_query(self) -> aliased:
        #
        columns = ["sampleid", f"count (*)/{_RANDOM_POINTS_PER_MM2} as area"]
        #
        filts = {k: v for k, v in self._data_filters.items() if "dist" in k}
        query = self.astrodb.load_query_init(*columns, table_name="randomcell", **filts)
        return aliased(query.group_by(text("sampleid")).subquery(), name="a")

    def _build_phenotypes_query(self) -> aliased:
        return aliased(
            self.astrodb.select("ptype", "phenotype", table_name="phenotype").subquery(),
            name="p",
        )

    def _build_cell_density_query(self) -> aliased:

        columns = [
            "sampleid",
            "phenotype as phenotype",
            "count(*) as count",
            "cast(count(*) as float) / area as density",
            "area as area",
        ]
        query = self.astrodb.load_query_init(
            *columns, table_name="celltag", **self._data_filters
        )
        #
        a = self._build_area_query()
        p = self._build_phenotypes_query()
        #
        return (
            query.join(p, onclause=text("p.ptype = celltag.ptype"))
            .join(a, onclause=text("celltag.sampleid = a.sampleid"))
            .group_by(text("celltag.sampleid, phenotype, area"))
            .order_by(text("1,2"))
        )


class XYExpressions(AnalysisBase):
    """Class for methods to parse expression histogram inputs."""

    def __init__(
        self, *args, xopal: str = "cmembrane520", yopal: str = "cmembrane540", **kwargs
    ) -> None:
        super().__init__(*args, **kwargs)
        self._xopal = self._validate_opal_input(
            xopal, self.astrodb.cellmeta.expression_columns
        )
        self._yopal = self._validate_opal_input(
            yopal, self.astrodb.cellmeta.expression_columns
        )

    def build_and_run_query(self) -> None:
        """Build and run the query."""
        self.output_data = self.astrodb.query(self._build_xy_query())

    def _build_xy_query(self) -> aliased:
        #
        columns = f"""
            {self._xopal} as x, {self._yopal} as y
        """
        #
        return self.astrodb.load_query_init(
            columns, table_name="celltag", **self._data_filters
        )


class ExpressionHistogram(AnalysisBase):
    """Class for methods to parse expression histogram inputs."""

    def __init__(
        self,
        *args,
        opal: str = "cmembrane520",
        epsilon: float = 0,
        step_size: float = 0.05,
        table_name: str = "celltag",
        opal_cols: list[str] | None = None,
        **kwargs,
    ) -> None:
        super().__init__(*args, table_name=table_name, **kwargs)
        self._opal = opal
        self._epsilon = epsilon
        self._step_size = step_size
        self._opal_cols = opal_cols

    def build_and_run_query(self) -> None:
        """Build and run the query."""
        self._opal = self._validate_opal_input(self._opal, self._table_name, self._opal_cols)
        queries = []
        queries.append(self._build_flux_query())
        queries.append(self._histogram_query())
        self.output_data = self.astrodb.query("\n".join(queries))

    def _build_flux_query(self) -> str:
        """Build histogram query."""
        columns = f"""
            count (*) as c, floor(
                log({self._opal} + {self._epsilon}) / {self._step_size}
            ) * {self._step_size} as flux
        """
        query = self.astrodb.load_query_init(
            columns, table_name=self._table_name, **self._data_filters
        )
        #
        where = text(f"{self._opal} is not null and {self._opal} > 0")
        #
        groupby = text(f"""
            floor(log({self._opal} + {self._epsilon}) /
                {self._step_size}) * {self._step_size}
            """)
        #
        flux_table = """
            CREATE TABLE #flux (
                c bigint,
                flux float
                )
            insert into #flux
        """
        #
        sql = self.astrodb.print_sql(query.where(where).group_by(groupby), as_string=True)
        #
        return f"{flux_table}\n{sql}"

    def _histogram_query(self) -> str:
        sql = """
            DECLARE @min int, @max int, @st int
            DECLARE @ss float = cast(%s as float)
            SELECT @Min=-5 ,@Max=5, @st=1/@ss
            declare @t table(
                id int IDENTITY(1,1),
                cellid bigint
            )
            insert into @t
            SELECT top ((@Max-@Min+1)*@st) cellid
            from dbo.celltag
            declare @allcells bigint = (select sum(c) allcells from #flux)
            select t.mids midpoints, COALESCE(c, 0) counts,
                COALESCE(cast(c as float), 0) / @allcells as density
            from #flux f right outer join (
                select (@min+(id/cast(@st as float))-@ss) mids, cellid
                from @t
                ) t on round(t.mids,2) = round(f.flux,2)
            order by 1
        """
        return sql % self._step_size

    def build_from_sdata(self) -> None:
        """Build the histogram from spatialdata object."""
        filtered_adata = self._filter_sdata(self.sdata[self._table_name])
        #
        self._opal = self._validate_opal_input(
            self._opal, self._table_name, filtered_adata.var.index.tolist()
        )
        ind = filtered_adata.var.index.get_loc(self._opal)
        hist_input = np.log(filtered_adata.X[:, ind] + self._epsilon)
        #
        hist_data = self.__get_hist(hist_input)
        self.output_data = DataFrame(
            np.stack(hist_data, axis=1),
            columns=["midpoints", "density", "counts"],
        )

    def __get_hist(self, d: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        limits = np.squeeze(np.array([-5, 5]))
        bins = np.floor((limits[1] - limits[0] + 1) / self._step_size).astype("int32")
        counts, edges = np.histogram(d, bins=bins, range=limits, density=False)
        ediff = abs(edges[1] - edges[0]) / 2
        new_edges = edges[0:-1] - ediff
        return new_edges, counts / counts.sum(), counts

    def compute_metric(self) -> None:
        """Compute the histogram."""
        if self.astrodb is not None:
            self.build_and_run_query()
        else:
            self.build_from_sdata()


@_docstring.interpd
class DistanceHistogram(AnalysisBase):
    """Histogram of cell density over a distance column, pooled or for each sample.

    Args:
        *args: Positional arguments for :class:`~.AnalysisBase`.
        %{distance_histogram_args}s
        **kwargs: Keyword arguments for :class:`~.AnalysisBase`.
    """

    def __init__(
        self,
        *args,
        distance_column: str = "tdist",
        step_size: float = 25,
        distance: Sequence[float] | None = None,
        by_sample: bool = False,
        min_area: float = 0.05,
        **kwargs,
    ) -> None:
        super().__init__(*args, **kwargs)
        self._distance_column = distance_column
        if distance is None:
            distance = [-2000, 2000]
        self._distance_low = distance[0]
        self._distance_high = distance[1]
        self._step_size = step_size
        self._by_sample = by_sample
        self._min_area = min_area

    def build_and_run_query(self) -> None:
        """Build and run the query."""
        if self._by_sample:
            self.output_data = self.astrodb.query(self._build_sample_query())
            return
        queries = []
        queries.append(self._build_distance_query())
        queries.append(self._build_area_query())
        queries.append(self._aggregate_query())
        self.output_data = self.astrodb.query("\n".join(queries))

    def _where_and_group_by_clauses(self) -> tuple[text, text]:
        where = text(f"""
            {self._distance_column} between {self._distance_low}
            and {self._distance_high}
            """)
        #
        groupby = text(f"""
            floor(
                {self._distance_column}/
                {self._step_size}) * {self._step_size}
            """)
        return where, groupby

    def _build_distance_query(self) -> str:
        """Build histogram query."""
        columns = f"""
            count (*) as c,
            floor(
                {self._distance_column}/
                {self._step_size}
            ) * {self._step_size} as dist
        """
        query = self.astrodb.load_query_init(
            columns, table_name="celltag", **self._data_filters
        )
        #
        where, groupby = self._where_and_group_by_clauses()
        #
        flux_table = """
            DECLARE @dist table (
                c bigint,
                dist float
                )
            insert into @dist
        """
        #
        sql = self.astrodb.print_sql(query.where(where).group_by(groupby), as_string=True)
        #
        return f"{flux_table}\n{sql}"

    def _build_area_query(self) -> str:
        """Build histogram query."""
        columns = f"""
            count (*)/{_RANDOM_POINTS_PER_MM2} as area,
            floor(
                {self._distance_column}/
                {self._step_size}
            ) * {self._step_size} as dist
        """
        #
        query = self.astrodb.load_query_init(
            columns,
            table_name="randomcell",
            sampleid=self._data_filters.get("sampleid", None),
        )
        #
        where, groupby = self._where_and_group_by_clauses()
        #
        flux_table = """
            DECLARE @areas table (
                area float,
                dist float
            )
            insert into @areas
        """
        #
        sql = self.astrodb.print_sql(query.where(where).group_by(groupby), as_string=True)
        #
        return f"{flux_table}\n{sql}"

    @staticmethod
    def _aggregate_query() -> str:
        return """
            declare @hist table(
                dist float,
                dens float
            )
            insert @hist
            select q.dist, q.c/a.area dens
            from @dist q, @areas a
            where a.dist=q.dist
            declare @allcells bigint = (select sum(dens) allcells from @hist)
            select dist, COALESCE(dens, 0) density,
                COALESCE(cast(dens as float), 0) / @allcells as norm_density
            from @hist
            order by 1
        """

    def _count_bins(
        self, table_name: str, groups: Sequence[str], count: str, **filters
    ) -> Select:
        """Count a table's rows in each distance bin of the window, within ``groups``.

        Args:
            table_name: The table that holds the rows.
            groups: The columns to count within, beside the bin.
            count: The count column as SQL.
            **filters: Filter mappings for the table.
        """
        distance_bin = f"floor({self._distance_column}/{self._step_size})"
        window = text(
            f"{self._distance_column} >= {self._distance_low} "
            f"and {self._distance_column} < {self._distance_high}"
        )
        query = self.astrodb.load_query_init(
            *groups, f"{distance_bin} as bin", count, table_name=table_name, **filters
        )
        return query.where(window).group_by(text(", ".join([*groups, distance_bin])))

    def _build_sample_query(self) -> Select:
        """Build the query for the densities of each sample and phenotype in each bin.

        Every bin of a sample with enough tissue is paired with every phenotype, so a
        phenotype without cells there keeps a row. The normalized density divides by the
        total over the bins returned for the sample and phenotype.
        """
        sampleid = self._data_filters.get("sampleid")
        ptype = self._data_filters.get("ptype")
        #
        area = f"cast(count(*) as float)/{_RANDOM_POINTS_PER_MM2} as area"
        areas = self._count_bins("randomcell", ["sampleid"], area, sampleid=sampleid)
        cells = self._count_bins(
            "celltag", ["sampleid", "ptype"], "count(*) as cells", **self._data_filters
        )
        phenotypes = self.astrodb.load_query_init(
            "ptype", "phenotype", table_name="phenotype", ptype=ptype
        )
        #
        density = "coalesce(c.cells, 0) / a.area"
        total = f"sum({density}) over (partition by a.sampleid, p.ptype)"
        columns = [
            "a.sampleid",
            "p.phenotype",
            f"a.bin * {self._step_size} as dist",
            "a.area",
            "coalesce(c.cells, 0) as cells",
            f"{density} as density",
            f"{density} / nullif({total}, 0) as norm_density",
        ]
        same_bin = text("c.sampleid = a.sampleid and c.bin = a.bin and c.ptype = p.ptype")
        #
        return (
            self.astrodb.select(*columns)
            .select_from(areas.subquery("a"))
            .join(phenotypes.subquery("p"), onclause=true())
            .outerjoin(cells.subquery("c"), onclause=same_bin)
            .where(text(f"a.area >= {self._min_area}"))
            .order_by(text("1, 2, 3"))
        )


def get_cell_counts(*args, **kwargs) -> pd.DataFrame:
    """Get the intensity histograms of the expression profile added."""
    histobj = CellCounts(*args, **kwargs)
    histobj.build_and_run_query()
    return histobj.output_data


def get_cell_densities(*args, **kwargs) -> pd.DataFrame:
    """Get the intensity histograms of the expression profile added."""
    histobj = CellDensities(*args, **kwargs)
    histobj.build_and_run_query()
    return histobj.output_data


def get_xy_expression(*args, **kwargs) -> pd.DataFrame:
    """Get the intensity histograms of the expression profile added."""
    histobj = XYExpressions(*args, **kwargs)
    histobj.build_and_run_query()
    return histobj.output_data


def get_expression_histogram(*args, **kwargs) -> pd.DataFrame:
    """Get the intensity histograms of the expression profile added."""
    histobj = ExpressionHistogram(*args, **kwargs)
    histobj.compute_metric()
    return histobj.output_data


@_docstring.interpd
def get_distance_histogram(*args, **kwargs) -> pd.DataFrame:
    """Get the density of cells by their distance to a boundary.

    Cells are counted in bins of a distance column, such as the distance to the nearest tumor
    boundary, and each count is divided by the tissue area of its bin, estimated from the
    random points of the :ref:`randomcell_schema`. One histogram pools the cells of every
    sample. With ``by_sample`` each sample and phenotype has its own, which keeps a large
    sample from dominating a comparison between groups of samples.

    Args:
        astrodb: The :class:`~.AstroDB` connection to query, passed by keyword.
        %{distance_histogram_args}s
        **kwargs: Filter mappings that select the cells to count, such as ``ptype`` or
            ``sampleid``. See :class:`~.APFilters` for the filters.

    Returns:
        The pooled histogram has one row per bin with the columns ``dist``, the lowest
        distance of the bin in pixels, ``density`` in cells per mm², and ``norm_density``, the
        density as a fraction of the total over the bins. A ``by_sample`` histogram has one
        row per sample, phenotype, and bin with the columns ``sampleid``, ``phenotype``,
        ``dist``, ``area`` in mm² of tissue, ``cells``, ``density``, and ``norm_density``,
        which is missing for a sample without cells of the phenotype.

    Examples:
        .. code-block:: python

            from astropathdb import AstroDB
            from astropathdb import analysis as al

            astrodb = AstroDB(database="apmifwsi001_DR2")
            pooled = al.get_distance_histogram(astrodb=astrodb, ptype="CD8", step_size=50)
            profiles = al.get_distance_histogram(astrodb=astrodb, by_sample=True)

    .. seealso::

        :ref:`tumor_distance_example`
    """
    histobj = DistanceHistogram(*args, **kwargs)
    histobj.build_and_run_query()
    return histobj.output_data
