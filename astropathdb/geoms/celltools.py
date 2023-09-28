"""
tools for interacting with and retriving cell geometry objects from the database
"""

import geopandas as gpd
from shapely import wkt
from ..dbutils.utils import sampleBase, visBase

class cellBase(sampleBase, visBase):
    """
    class to retrieve the cell geom data from the database
    """
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

    def cellGeom(self, xmin, xmax, ymin, ymax, btype = 1):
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
        df = self.query(sql)
        # transform to GeoPandas dataframe, translating the 'wkt' column
        gdf=gpd.GeoDataFrame(df,geometry=df['wkt'].apply(wkt.loads))
        #
        return gdf