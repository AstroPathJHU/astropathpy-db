"""
sample level classes
"""
import geopandas as gpd
import pandas as pd
from ..img.imgtools import imgBase
from ..geoms.annotools import annoBase
from ..geoms.celltools import cellBase

class sampleObj(imgBase, annoBase, cellBase):
    """
    a sample object class from the database that 
    can do stuff
    """
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

    def scalegeom(self, gdf, clip = True, shift = True):
        """
        scale a geometry object, if xmin and ymin are 
        included, will also shift the annotation to
        that origin. If xmax and ymax are also included
        will clip the region with a bounding box
        
        Args:
            gdf: the geometry object to scale \ shift
            clip: clip off the annotation not in the image
            shift: shift the annotation so that the coordinates
                line up to the edge of the image
        """
        if clip:
            gdf = gpd.clip(gdf, (self.BB[0], self.BB[2], self.BB[1], self.BB[3]))
        #
        if shift:
            gdf = gdf.geometry.translate(-self.BB[0],-self.BB[2])
        #
        return gdf.scale(self.scale,self.scale,origin=(0,0,0))

    def cellGeomToImage(self, btype = 1):
        """    
        the cell geometries for a particular region and
        scale to the size of an image region
        
        Args:
            btype: the boundary type (0:nucleus, 1:membrane)
        """
        gdf=self.cellGeom(self.BB[0],self.BB[1],self.BB[2],self.BB[3],btype)
        gdf.geometry = gdf.geometry.translate(-self.BB[0],-self.BB[2]);
        gdf.geometry = gdf.scale(self.scale,self.scale,origin=(0,0,0));
        #
        return gdf

    def getScaledTumorAnno(self, clip = True, shift = True):
        """
        get the tumor annotation scaled to another coordinate system

        Args:
            clip: clip off the annotation not in the image
            shift: shift the annotation so that the coordinates
                line up to the edge of the image
        """
        return self.getScaledAnno('tumor', clip=clip, shift=shift)
    
    def getScaledGoodTissueAnno(self, clip = True, shift = True):
        """
        get the good tissue annotation scaled to another coordinate system

        Args:
            clip: clip off the annotation not in the image
            shift: shift the annotation so that the coordinates
                line up to the edge of the image
        """
        return self.getScaledAnno('good tissue', clip=clip, shift=shift)

    def getScaledAnno(self, layer, clip = True, shift = True):
        """
        get an annotation scaled to another coordinate system

        Args:
            clip: clip off the annotation not in the image
            shift: shift the annotation so that the coordinates
                line up to the edge of the image
        """
        anno = self.getAnnotation(layer)
        return self.scalegeom(anno, clip=clip, shift=shift)
    
    def getScaledRTAnno(self, clip = True, shift = True):
        """
        get an annotation scaled to another coordinate system

        Args:
            clip: clip off the annotation not in the image
            shift: shift the annotation so that the coordinates
                line up to the edge of the image
        """
        anno = self.getRTAnno()
        return self.scalegeom(anno, clip=clip, shift=shift)
    
    def getColorImgAnno(self, anno, contrast = 2, scaling = 40):
        """
        get the annotation and image at the image @level 
        using the bounding box of the annotation as the 
        bounding box. only works for single annotations
        """
        gdf_bb = anno.envelope
        xx, yy = gdf_bb.geometry[0].exterior.coords.xy
        x = xx.tolist(); y = yy.tolist()
        xmin = int(x[0]); xmax = int(x[1]) 
        ymin = int(y[1]); ymax = int(y[2])
        self.BB = ('xmin', xmin, 'xmax', xmax, 'ymin', ymin, 'ymax', ymax)
        #
        ImgFull = self.getImgCubeRegion(xmin, xmax, ymin, ymax)
        rgb2 = self.getColorImg(ImgFull, contrast, scaling)
        return rgb2, self.scalegeom(anno)
    
    def getColorImgRTAnno(self, contrast = 2, scaling = 40):
        """
        color image with the RT anno and the bounding box
        """
        anno = self.getRTAnno()
        img, anno2 = self.getColorImgAnno(anno, contrast, scaling)
        return img, anno2
    
    def getColorImgGoodTissueAnno(self, contrast = 2, scaling = 40):
        """
        color image with the good tissue anno and the bounding box
        """
        anno = self.getGoodTissueAnno()
        img, anno2 = self.getColorImgAnno(anno, contrast, scaling)
        return img, anno2
    
    def getColorImgTumorAnno(self, contrast = 2, scaling = 40):
        """
        color image with the tumor anno and the bounding box
        """
        anno = self.getTumorAnno()
        img, anno2 = self.getColorImgAnno(anno, contrast, scaling)
        return img, anno2
