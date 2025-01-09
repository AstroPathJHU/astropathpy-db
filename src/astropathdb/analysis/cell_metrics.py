"""Compute various metrics for cells"""

from typing import Optional

import numpy
from pandas import DataFrame
from sqlalchemy import text
from sqlalchemy.orm import aliased

from .analysis_utils import AnalysisBase


class CellCounts(AnalysisBase):
    """Class for methods to parse expression histogram inputs"""

    def build_and_run_query(self):
        """build and run the query"""
        self.output_data = self.dhandler.astrodb.query(
            self._build_cell_counts_query()
        )

    def _build_all_cell_counts_query(self):
        #
        columns = ["sampleid", "count(*) as totalcells"]
        #
        query = self.dhandler.astrodb.load_query_init(
            *columns,
            table_name="celltag",
            sampleid=self._data_filters.get("sampleid", None),
        )

        return aliased(query.group_by(text("sampleid")).subquery(), name="t1")

    def _build_phenotypes_query(self):
        return aliased(
            self.dhandler.astrodb.select(
                "ptype", "phenotype", table_name="phenotype"
            ).subquery(),
            name="p",
        )

    def _build_cell_counts_query(self):

        columns = [
            "sampleid",
            "phenotype as phenotype",
            "count(*) as count",
            "cast(count(*) as float) / totalcells as p",
            "totalcells as totalcells",
        ]
        query = self.dhandler.astrodb.load_query_init(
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
    """Class for methods to parse expression histogram inputs"""

    def build_and_run_query(self):
        """build and run the query"""
        self.output_data = self.dhandler.astrodb.query(
            self._build_cell_density_query()
        )

    def _build_area_query(self):
        #
        nur = 8000.0000 / (1.004 * 1.344)
        columns = ["sampleid", f"count (*)/{nur} as area"]
        filts = {}
        #
        for key, val in self._data_filters.items():
            if "dist" in key:
                filts[key] = val
        query = self.dhandler.astrodb.load_query_init(
            *columns, table_name="randomcell", **filts
        )
        return aliased(query.group_by(text("sampleid")).subquery(), name="a")

    def _build_phenotypes_query(self):
        return aliased(
            self.dhandler.astrodb.select(
                "ptype", "phenotype", table_name="phenotype"
            ).subquery(),
            name="p",
        )

    def _build_cell_density_query(self):

        columns = [
            "sampleid",
            "phenotype as phenotype",
            "count(*) as count",
            "cast(count(*) as float) / area as density",
            "area as area",
        ]
        query = self.dhandler.astrodb.load_query_init(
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
    """Class for methods to parse expression histogram inputs"""

    def __init__(
        self, *args, xopal="cmembrane520", yopal="cmembrane540", **kwargs
    ):
        super().__init__(*args, **kwargs)
        self._xopal = self._validate_opal_input(
            xopal, self.dhandler.astrodb.cellmeta.expression_columns
        )
        self._yopal = self._validate_opal_input(
            yopal, self.dhandler.astrodb.cellmeta.expression_columns
        )

    def build_and_run_query(self):
        """build and run the query"""
        self.output_data = self.dhandler.astrodb.query(self._build_xy_query())

    def _build_xy_query(self):
        #
        columns = f"""
            {self._xopal} as x, {self._yopal} as y
        """
        #
        query = self.dhandler.astrodb.load_query_init(
            columns, table_name="celltag", **self._data_filters
        )
        #
        return query


class ExpressionHistogram(AnalysisBase):
    """Class for methods to parse expression histogram inputs"""

    def __init__(
        self,
        *args,
        opal: Optional[str] = "cmembrane520",
        epsilon: Optional[float] = 0,
        step_size: Optional[float] = 0.05,
        **kwargs,
    ):
        super().__init__(*args, **kwargs)
        self._opal = opal
        self._epsilon = epsilon
        self._step_size = step_size

    def build_and_run_query(self):
        """build and run the query"""
        self._opal = self._validate_opal_input(
            self._opal, self.dhandler.astrodb.cellmeta.expression_columns
        )
        queries = []
        queries.append(self._build_flux_query())
        queries.append(self._histogram_query())
        self.output_data = self.dhandler.astrodb.query("\n".join(queries))

    def _build_flux_query(self):
        """build histogram query"""
        columns = f"""
            count (*) as c, floor(
                log({self._opal} + {self._epsilon}) / {self._step_size}
            ) * {self._step_size} as flux
        """
        query = self.dhandler.astrodb.load_query_init(
            columns, table_name="celltag", **self._data_filters
        )
        #
        where = text(f"{self._opal} is not null and {self._opal} > 0")
        #
        groupby = text(
            f"""
            floor(log({self._opal} + {self._epsilon}) /
                {self._step_size}) * {self._step_size}
            """
        )
        #
        flux_table = """
            CREATE TABLE #flux (
                c bigint,
                flux float
                )
            insert into #flux
        """
        #
        sql = self.dhandler.astrodb.print_sql(
            query.where(where).group_by(groupby), as_string=True
        )
        #
        return f"{flux_table}\n{sql}"

    def _histogram_query(self):
        return f"""
            DECLARE @min int, @max int, @st int
            DECLARE @ss float = cast({self._step_size} as float)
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

    def build_from_sdata(self):
        """build the histogram from spatialdata object"""
        filtered_adata = self._filter_sdata(
            self.dhandler.sdata[self._table_name]
        )
        #
        self._opal = self._validate_opal_input(
            self._opal, filtered_adata.var.index.tolist()
        )
        ind = filtered_adata.var.index.get_loc(self._opal)
        hist_input = numpy.log(filtered_adata.X[:, ind] + self._epsilon)
        #
        hist_data = self.__get_hist(hist_input)
        self.output_data = DataFrame(
            numpy.stack(hist_data, axis=1),
            columns=["midpoints", "density", "counts"],
        )

    def __get_hist(self, d):
        limits = numpy.squeeze(numpy.array([-5, 5]))
        bins = numpy.floor(
            (limits[1] - limits[0] + 1) / self._step_size
        ).astype("int32")
        counts, edges = numpy.histogram(
            d, bins=bins, range=limits, density=False
        )
        ediff = abs(edges[1] - edges[0]) / 2
        new_edges = edges[0:-1] - ediff
        return new_edges, counts / counts.sum(), counts

    def compute_metric(self):
        """compute the histogram"""
        if self.dhandler.astrodb is not None:
            self.build_and_run_query()
        else:
            self.build_from_sdata()


class DistanceHistogram(AnalysisBase):
    """Class for methods to parse expression histogram inputs"""

    def __init__(
        self,
        *args,
        distance_column: Optional[str] = "tdist",
        step_size: Optional[float] = 25,
        distance: Optional[list[int, int]] = None,
        **kwargs,
    ):
        super().__init__(*args, **kwargs)
        self._distance_column = distance_column
        if distance is None:
            distance = [-2000, 2000]
        self._distance_low = distance[0]
        self._distance_high = distance[1]
        self._step_size = step_size

    def build_and_run_query(self):
        """build and run the query"""
        queries = []
        queries.append(self._build_distance_query())
        queries.append(self._build_area_query())
        queries.append(self._aggregate_query())
        self.output_data = self.dhandler.astrodb.query("\n".join(queries))

    def _where_and_group_by_clauses(self):
        where = text(
            f"""
            {self._distance_column} between {self._distance_low}
            and {self._distance_high}
            """
        )
        #
        groupby = text(
            f"""
            floor(
                {self._distance_column}/
                {self._step_size}) * {self._step_size}
            """
        )
        return where, groupby

    def _build_distance_query(self):
        """build histogram query"""
        columns = f"""
            count (*) as c,
            floor(
                {self._distance_column}/
                {self._step_size}
            ) * {self._step_size} as dist
        """
        query = self.dhandler.astrodb.load_query_init(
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
        sql = self.dhandler.astrodb.print_sql(
            query.where(where).group_by(groupby), as_string=True
        )
        #
        return f"{flux_table}\n{sql}"

    def _build_area_query(self):
        """build histogram query"""
        nur = 8000.0000 / (1.004 * 1.344)
        #
        columns = f"""
            count (*)/{nur} as area,
            floor(
                {self._distance_column}/
                {self._step_size}
            ) * {self._step_size} as dist
        """
        #
        query = self.dhandler.astrodb.load_query_init(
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
        sql = self.dhandler.astrodb.print_sql(
            query.where(where).group_by(groupby), as_string=True
        )
        #
        return f"{flux_table}\n{sql}"

    @staticmethod
    def _aggregate_query():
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


def get_cell_counts(*args, **kwargs):
    """
    get the intensity histograms of the expression profile added

    """
    histobj = CellCounts(*args, **kwargs)
    histobj.build_and_run_query()
    return histobj.output_data


def get_cell_densities(*args, **kwargs):
    """
    get the intensity histograms of the expression profile added

    """
    histobj = CellDensities(*args, **kwargs)
    histobj.build_and_run_query()
    return histobj.output_data


def get_xy_expression(*args, **kwargs):
    """
    get the intensity histograms of the expression profile added

    """
    histobj = XYExpressions(*args, **kwargs)
    histobj.build_and_run_query()
    return histobj.output_data


def get_expression_histogram(*args, **kwargs):
    """
    get the intensity histograms of the expression profile added

    """
    histobj = ExpressionHistogram(*args, **kwargs)
    histobj.compute_metric()
    return histobj.output_data


def get_distance_histogram(*args, **kwargs):
    """
    get the intensity histograms of the expression profile added

    """
    histobj = DistanceHistogram(*args, **kwargs)
    histobj.build_and_run_query()
    return histobj.output_data
