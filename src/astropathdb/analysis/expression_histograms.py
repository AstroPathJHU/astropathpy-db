"""build an intensity histogram"""

from sqlalchemy import text

from .analysis_base import DatabaseAnalysisBase


class ExpressionHistograms(DatabaseAnalysisBase):
    """Class for methods to parse expression histogram inputs"""

    def __init__(self, *args, opal="cmembrane520", step_size=0.05, **kwargs):
        super().__init__(*args, **kwargs)
        self._opal = opal
        self._step_size = step_size
        self.data = None

    def build_histogram(self):
        """build the histogram"""
        flux_query = self._build_flux_query(self._opal, self._step_size)
        hist_query = self._histogram_query(self._step_size)
        self.data = self.astrodb.query(f"{flux_query} {hist_query}")

    def _build_flux_query(self, opal, step_size):
        """build histogram query"""
        columns = f"""
            count (*) as c,
            floor(log({opal})/{step_size}) * {step_size} as flux
        """
        query = self.astrodb.load_query_init(
            columns, table_name="celltag", **self._data_filters
        )
        #
        where = text(f"{opal} is not null and {opal} > 0")
        #
        groupby = f"""
            floor(log({opal})/{step_size}) * {step_size}
        """
        #
        flux_table = """
            CREATE TABLE #flux (
                c bigint,
                flux float
                )
            insert into #flux
        """
        #
        sql = self.astrodb.print_sql(
            query.where(where).group_by(text(groupby)), as_string=True
        )
        #
        return f"{flux_table} \n{sql}"

    @staticmethod
    def _histogram_query(step_size):
        return f"""
            DECLARE @min int, @max int, @st int
            DECLARE @ss float = cast({step_size} as float)
            SELECT @Min=-5 ,@Max=5, @st=1/@ss
            declare @t table(
                id int IDENTITY(1,1),
                cellid bigint
            )
            insert into @t
            SELECT top ((@Max-@Min+1)*@st) cellid
            from dbo.celltag
            declare @allcells bigint = (select sum(c) allcells from #flux)
            select t.mids mids, COALESCE(c, 0) counts,
                COALESCE(cast(c as float), 0) / @allcells as density
            from #flux f right outer join (
                select (@min+(id/cast(@st as float))-@ss) mids, cellid
                from @t
                ) t on round(t.mids,2) = round(f.flux,2)
            order by 1
        """


def get_expression_histogram(*args, **kwargs):
    """
    get the intensity histograms of the expression profile added

    """
    histobj = ExpressionHistograms(*args, **kwargs)
    histobj.build_histogram()
    return histobj.data
