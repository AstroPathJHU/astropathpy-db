"""
tools for interacting with and retriving cell geometry objects from the database
"""
from ..dbutils.utils import spatialUtils
from ..dbutils.samplebase import sampleBase

class cellBase(sampleBase, spatialUtils):
    """
    class to retrieve the cell geom data from the database
    """
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

    def cell_geom(
        self, anno = None, columns = '', btype = 1, long = False, **kwargs):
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
                {self.sql_location_filter(**kwargs)}
                {self.sql_cell_type_filters(**kwargs)} 
                and a.lname = '{anno}' ) ct
                """
        else:
            celltag = 'dbo.CellTag ct'
        
        self.sql = f"""
            select cg.geom.ToString() as wkt {columns}
            from {celltag}, CellGeom cg
            where ct.sampleid = {self.sampleid}
            {self.sql_location_filter(**kwargs)}
            and cg.cellid=ct.cellid
            and cg.btype={btype}
            {self.sql_cell_type_filters(**kwargs)}
            """
        #
        return self.gquery(long = long)

    #
    def cell_2D_mesh(self, phenotype = 'Other', sc = 64, **kwargs):
        """
        get a 2D mesh for the sample with the variables defined

        Args:
            phenotype: the phenotype to capture (tuple or int)
            **kwargs: arguments that the cells in sample use
        """
        #
        ptype = self.get_ptype(phenotype)
        df = self.cells_in_sample('px,py', ptype = ptype, **kwargs).to_numpy()
        #
        Xcnt, Ycnt, N = self.create_2D_mesh(df[:,0], df[:,1], sc)

        #
        return N, sc
    