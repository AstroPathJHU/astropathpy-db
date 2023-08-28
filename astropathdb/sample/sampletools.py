"""
sample level classes
"""
from ..img.imgtools import imgBase
from ..geoms.annotools import annoBase
from ..geoms.celltools import cellBase
import geopandas as gpd

class sampleObj(imgBase, annoBase, cellBase):
    """
    a sample object class from the database that 
    can do stuff
    """
    def __init__(self, *args):
        super().__init__(*args)

    def scalegeom(self, gdf, xmin = None,
         ymin = None, xmax = None, ymax = None):
        """
        scale a geometry object, if xmin and ymin are 
        included, will also shift the annotation to
        that origin. If xmax and ymax are also included
        will clip the region with a bounding box
        
        Args:
            gdf: the geometry object to scale \ shift
            level: the resolution to scale to (as the database integer)
            xmin: the minimum in the x direction
            ymin: the minimum in the y direction
            xmax: the maximum in the x direction
            ymax: the maximum in the y direction
        """
        if xmax is not None and ymax is not None:
            gdf = gpd.clip(gdf, (xmin, ymin, xmax, ymax))
        #
        if xmin is not None and ymin is not None:
            gdf = gdf.geometry.translate(-xmin,-ymin)
        #
        return gdf.scale(self.scale,self.scale,origin=(0,0,0))

    def cellGeomToImage(self, xmin, xmax, ymin, ymax, btype = 1):
        """    
        the cell geometries for a particular region and
        scale to the size of an image region
        
        Args:
            xmin: the xmin position for the image (UL) in pixels
            xmax: the xmax position for the image (UL) in pixels
            ymin: the ymin position for the image (UL) in pixels
            ymax: the ymax position for the image (UL) in pixels
            btype: the boundary type (0:nucleus, 1:membrane)
        """
        gdf=self.cellGeom(xmin,xmax,ymin,ymax,btype)
        gdf.geometry = gdf.geometry.translate(-xmin,-ymin);
        gdf.geometry = gdf.scale(self.scale,self.scale,origin=(0,0,0));
        #
        return gdf