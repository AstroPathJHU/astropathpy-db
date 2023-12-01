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

    def cell_geom(self, xmin, xmax, ymin, ymax, btype = 1):
        """    
        the cell geometries for a particular region
        
        Args:
            xmin: the xmin position for the image (UL) in pixels
            xmax: the xmax position for the image (UL) in pixels
            ymin: the ymin position for the image (UL) in pixels
            ymax: the ymax position for the image (UL) in pixels
            btype: the boundary type (0:nucleus, 1:membrane)
        """
        sql="""
        select cg.geom.ToString() as wkt, cg.btype, cg.ptype
        from CellTag ca, CellGeom cg
        where ca.sampleid = {0}
        and ca.px between {1} and {3}
        and ca.py between {2} and {4}
        and cg.cellid=ca.cellid
        and cg.btype={5}
        """.format(self.sampleid, xmin, ymin, xmax, ymax, btype)
        #
        return self.convert_to_geom(self.query(sql), 'wkt')
    #
    def cell_2D_mesh(
        self, phenotype = None, expr = None, 
        expr_uni_positive = False, anno = None):
        """
        get a 2D mesh for the sample with the variables defined

        Args:
            ptype: the ptypes to capture (tuple or int)
            expr: the expression marker bit integer to capture
            anno: the annotation region to filter on
            expr_uni_positive: only positive for the 
                specified expression status vs positive for
                all combinations with that status
        """
        #
        ptype = self.get_ptype(phenotype)
        df = self.cells_in_sample(
            'px,py', ptype, expr, anno, expr_uni_positive).to_numpy()
        #
        x = df[:,0]
        y = df[:,1]
        Xcnt, Ycnt, N = self.create_2D_mesh(x, y)
        return Xcnt, Ycnt, N