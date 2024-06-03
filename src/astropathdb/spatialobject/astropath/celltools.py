# pylint: skip-file
"""
tools for interacting with and retriving cell geometry objects from the
database
"""

import pandas

from .samplebase import SampleBase
from ...shared.utils.spatial import SpatialUtils
from ...astrodb.astrodbutils import AstroDB
from ...shared.utils.sql import CellTypeFilter
from ...shared._constants import APDBTCONST
from ...shared._constants import DCONST


class CellBase(SampleBase, AstroDB, SpatialUtils):
    """
    class to retrieve the cell geom data from the database
    """

    def cell_geom(
        self, anno=None, columns=DCONST.EMPTY_STRING, btype=1, long=False
    ):
        """
        the cell geometries for a particular region

        Args:
            xmin: the xmin position for the image (UL) in pixels
            xmax: the xmax position for the image (UL) in pixels
            ymin: the ymin position for the image (UL) in pixels
            ymax: the ymax position for the image (UL) in pixels
            btype: the boundary type (0:nucleus, 1:membrane)
        """
        if anno is not None:
            celltag = f"""(
                select ct.cellid, ct.sampleid, px, py
                from dbo.celltag ct join dbo.annotations a
                    on a.ganno.STContains(ct.pos) = 1
                where a.sampleid = ct.sampleid
                and ct.sampleid = {self.sampleid}
                and a.lname = '{anno}' ) ct
                """
            # add cell type and location filters
        else:
            celltag = "dbo.CellTag ct"

        self.sql = f"""
            select cg.geom.ToString() as wkt {columns}
            from {celltag}, CellGeom cg
            where ct.sampleid = {self.sampleid}
            and cg.cellid=ct.cellid
            and cg.btype={btype}
            """
        # add cell type filter and location filter
        return self.gquery(long=long)

    def cell_type_filters(
        self,
        sql_stmt,
        ptype_filter=CellTypeFilter(),
        expr_filter=CellTypeFilter(),
        **_,
    ):
        ptype_filter = self.update_cell_type_filter(ptype_filter)
        return super().cell_type_filters(
            sql_stmt, ptype_filter, expr_filter, **_
        )

    def update_cell_type_filter(self, this_filter=CellTypeFilter()):
        """
        get the ptype for the cell type filter if phenotype was provided
        """
        if this_filter.phenotype is not None:
            this_filter.val = int(self.get_ptype(this_filter.phenotype))
        return this_filter

    def cells_in_sample(self, columns, **kwargs):
        """
        query cells in the sample
        """
        q = self.select(
            *columns, table_name=APDBTCONST.CELLTAG
        ).sampleid_filter(self.sampleid)
        #
        q = self.cell_type_filters(q, **kwargs)
        #
        return self.query(q)

    def cell_2d_mesh(self, sc: int = 64, df: pandas.DataFrame = None, **kwargs):
        """
        get a 2D mesh for the sample with the variables defined

        Args:
            phenotype: the phenotype to capture (tuple or int)
            **kwargs: arguments that the cells in sample use
        """
        if df is None:
            df = self.cells_in_sample([APDBTCONST.PX, APDBTCONST.PY], **kwargs)
        df = df.to_numpy()
        _, _, num = self.create_2d_mesh(df[:, 0], df[:, 1], sc)
        return num, sc
