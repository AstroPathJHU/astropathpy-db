"""
tools for interacting with and retriving cell geometry objects from the
database
"""

from collections.abc import Mapping
from types import MappingProxyType
from typing import Any, Optional, Union

from pandas import DataFrame
from geopandas import GeoDataFrame

from ..spatialobject.astropath.resolution_mapping import BoundingBox
from ..shared._constants import APDBTCONST, IMGCONST


class CellBase(BoundingBox):
    """
    class to retrieve the cell geom data from the database
    """

    def _add_cell_position_filter(
        self,
        construct,
        in_bounding_box: Optional[bool] = True,
        px: Mapping[str, Any] = MappingProxyType({}),
        py: Mapping[str, Any] = MappingProxyType({}),
        **_,
    ):
        """
        stuff
        """
        if in_bounding_box and len(dict(px)) == 0 and len(dict(py)) == 0:
            return f"""
                declare @two bigint=2;
                declare @a table (cellid bigint);
                insert @a
                select distinct cellid
                from dbo.cellZIndex z1 join dbo.zIndexLookup z2
                on z1.zindex between power(@two,2*(17-{self.resolution.level}))*
                    z2.zindex and power(@two,2*(17-{self.resolution.level}))*
                    z2.zindex + power(@two,2*(17-{self.resolution.level}))-1
                and sampleid={self.sampleid}
                and z2.x between {self.bb[IMGCONST.XMIN_TILES]} and
                    {self.bb[IMGCONST.XMAX_TILES]}
                and z2.y between {self.bb[IMGCONST.YMIN_TILES]} and
                    {self.bb[IMGCONST.YMAX_TILES]};

                {self.print_sql(construct, as_string = True)}
                and celltag.cellid in (select cellid from @a)
                """

        return construct.px_filter(**self._default_between("px", px)).py_filter(
            **self._default_between("py", py)
        )

    def query_cell_geoms(self, *columns, geom_column="geom", **kwargs):
        """
        stuff

        """
        if len(columns) == 0:
            columns = [
                "celltag.cellid",
                "celltag.ptype",
                "celltag.exprphenotype",
                "cellgeom.geom",
                "cellgeom.btype",
            ]
        if "celltag.cellid" not in columns:
            columns += ("celltag.cellid",)
        if "cellgeom.geom" not in columns and "geom" not in columns:
            columns += ("cellgeom.geom",)
        if "cellgeom.btype" not in columns and "btype" not in columns:
            columns += ("cellgeom.btype",)
        #
        if "btype" not in kwargs:
            kwargs["btype"] = {"btype": 0, "table_name": "cellgeom"}
        #
        return self.query_cells(
            *columns,
            table_name=None,
            where=self._get_table(self.database, "celltag").cellid
            == self._get_table(self.database, "cellgeom").cellid,
            geom_column=geom_column,
            **kwargs,
        )

    def query_cell_points(self, *columns, geom_column="pos", **kwargs):
        """
        stuff
        """
        if len(columns) == 0:
            columns = ["cellid", "ptype", "exprphenotype", "pos"]
        #
        if "cellid" not in columns:
            columns += ("cellid",)
        if "pos" not in columns:
            columns += ("pos",)
        #
        return self.query_cells(
            *columns,
            geom_column=geom_column,
            **kwargs,
        )

    def query_cell_table(self, *columns, **kwargs):
        """
        atuff
        """
        if len(columns) == 0:  # default columns
            columns = ("ptype", "exprphenotype")
        if "cellid" not in columns:
            columns += ("cellid",)
        for c in APDBTCONST.CELL_POSITIONS + self.cellmeta.expression_columns:
            if c not in columns:
                columns += (c,)
        return self.query_cells(
            *columns,
            **kwargs,
        )

    def query_cells(
        self,
        *columns,
        geom_column: Optional[str] = None,
        **kwargs,
    ) -> Union[GeoDataFrame, DataFrame]:
        """
        Query cells from the database.

        We can apply a set of dynamic filters to the query by passing
        dictionaries as keyword arguments, where the keyword indicates
        one of the filters to apply (valid filters are shown in the
        kwarg description below). For example, to filter
        on 'CD8' use ``ptype = {'phenotype':'CD8'}``.

        Args:
            columns: A list of columns to select from. All positional
                arguments will be processed as columns.
            table_name: The table name to query, either passed as a string
                or as the attribute itself. If the string is passed
                it will lookup the attribute. (ex. 'celltag').
            where: Provide a custom 'where' clause to filter the cells, the
                'select' and 'from' clauses will be applied.
            top_n: If applied will only return the top n rows.
            sql: Provide a custom sql query for the cells instead of using the
                default filters options.
            kwargs: keyword arguments for the filters. The following filters
                can be passed: ``sampleid``, ``ptype``, ``exprphenotype``. By
                default we select on the current :attr:`~.SampleBase.sampleid`.
                The filter documentation is at
                :func:`~._create_dynamic_filter`. Values to filter
                can either be supplied to the 'val' key or to the filter
                name key (e.g. for the sampleid filter add 'sampleid':1 or
                'val':1, do not add both). You can also specify a 'phenotype'
                key for the ptype filter which will convert the string name to
                ptype for you.
        """
        #
        kwargs.setdefault("table_name", APDBTCONST.CELLTAG)
        #
        if "ptype" in kwargs:
            kwargs["ptype"] = self._update_ptype_filter(kwargs["ptype"])
        #
        q = self._load_query_init(*columns, **kwargs)
        #
        q = self._add_cell_position_filter(q, **kwargs)
        #
        return self.gquery(q, column=geom_column)
