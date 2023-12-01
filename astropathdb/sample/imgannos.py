"""
operations to scale the images and the annotations to each
other
"""
from ..img.imgtools import imgBase
from ..geoms.annotools import annoBase

class imgAnnoBase(imgBase, annoBase):
    """
    base class for combining images and annotations
    together
    """
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.anno_ref_reset()
    
    @imgBase.sampleid.setter
    def sampleid(self, value):
        self.sampleBase_sampleid_setter(value)
        self.imgBase_sampleid_setter(value)
        self.annoBase_sampleid_setter(value)
    
    @imgBase.im.setter
    def im(self, value):
        self.imgBase_im_setter(value)

    def anno_ref_reset(self):
        self.scaled_tumor_anno = None
        self.scaled_good_tissue_anno = None
        self.scaled_tissue_outline_anno = None
        self.scaled_all_annos = None

    @imgBase.BB.setter
    def BB(self, value):
        self.imgBase_BB_setter(value)
        self.anno_ref_reset()

    @property
    def scaled_all_annos(self):
        """
        the stored annotations for the given sample
        """
        if self.__scaled_all_annos is None:
            self.scaled_all_annos = self.scale_geom(
                self.all_annos, self.scale, self.BB)
        return self.__scaled_all_annos
    
    @scaled_all_annos.setter
    def scaled_all_annos(self, value):
        """
        update the annotations
        """
        self.__scaled_all_annos = value

    @property
    def scaled_tumor_anno(self):
        """
        the stored tumor annotation for the given sample
        """
        if self.__scaled_tumor_anno is None:
            self.scaled_tumor_anno = self.scale_geom(
                self.tumor_anno, self.scale, self.BB)
        return self.__scaled_tumor_anno
    
    @scaled_tumor_anno.setter
    def scaled_tumor_anno(self, value):
        """
        update the tumor annotation 
        """
        self.__scaled_tumor_anno = value

    @property
    def scaled_good_tissue_anno(self):
        """
        the stored good tissue annotation for the given sample
        """
        if self.__scaled_good_tissue_anno is None:
            self.__scaled_good_tissue_anno = self.scale_geom(
                self.good_tissue_anno, self.scale, self.BB)
        return self.__scaled_good_tissue_anno
    
    @scaled_good_tissue_anno.setter
    def scaled_good_tissue_anno(self, value):
        """
        update the good tissue annotation 
        """
        self.__scaled_good_tissue_anno = value

    @property
    def scaled_tissue_outline_anno(self):
        """
        the stored good tissue annotation for the given sample
        """
        if self.__scaled_tissue_outline_anno is None:
            self.__scaled_tissue_outline_anno = self.scale_geom(
                self.tissue_outline_anno, self.scale, self.BB)
        return self.__scaled_tissue_outline_anno
    
    @scaled_tissue_outline_anno.setter
    def scaled_tissue_outline_anno(self, value):
        """
        update the good tissue annotation 
        """
        self.__scaled_tissue_outline_anno = value
    
    @property
    def scaled_regression_anno(self):
        """
        the stored good tissue annotation for the given sample
        """
        if self.__scaled_regression_anno is None:
            self.__scaled_regression_anno = self.scale_geom(
                self.scaled_regression_anno, self.scale, self.BB)
        return self.__scaled_regression_anno
    
    @scaled_regression_anno.setter
    def scaled_regression_anno(self, value):
        """
        update the good tissue annotation 
        """
        self.__scaled_regression_anno = value
    
    @property
    def scaled_rt_anno(self):
        """
        the stored good tissue annotation for the given sample
        """
        if self.__scaled_rt_anno is None:
            self.__scaled_rt_anno = self.scale_geom(
                self.rt_anno, self.scale, self.BB)
        return self.__scaled_rt_anno
    
    @scaled_rt_anno.setter
    def scaled_rt_anno(self, value):
        """
        update the good tissue annotation 
        """
        self.__scaled_rt_anno = value

    # def cell_geom_to_image(self, btype = 1):
    #     """    
    #     the cell geometries for a particular region and
    #     scale to the size of an image region
        
    #     Args:
    #         btype: the boundary type (0:nucleus, 1:membrane)
    #     """
    #     gdf = self.cell_geom(self.BB[0], self.BB[1], self.BB[2], self.BB[3], btype)
    #     gdf.geometry = gdf.geometry.translate(-self.BB[0], -self.BB[2])
    #     gdf.geometry = gdf.scale(self.scale, self.scale, origin=(0,0,0))
    #     #
    #     return gdf

    def get_scaled_anno(self, layer, clip = True, shift = True):
        """
        get an annotation scaled to another coordinate system

        Args:
            clip: clip off the annotation not in the image
            shift: shift the annotation so that the coordinates
                line up to the edge of the image
        """
        return self.scale_geom(self.get_anno(layer),
            self.scale, self.BB, clip=clip, shift=shift)
    
    def get_color_img_anno(self, anno, contrast = 2, scaling = 40):
        """
        get the annotation and image at the image @level 
        using the bounding box of the input annotation as the 
        bounding box. only works for single annotations
        """
        gdf_bb = anno.envelope
        xx, yy = gdf_bb.geometry[0].exterior.coords.xy
        x = xx.tolist(); y = yy.tolist()
        xmin = int(x[0]); xmax = int(x[1]); ymin = int(y[1]); ymax = int(y[2])
        #
        img_full = self.get_img_cube_region(xmin, xmax, ymin, ymax)
        #
        return (self.get_color_img(img_full, contrast, scaling),
            self.scale_geom(anno, self.scale, self.BB))
    
    def get_color_img_tumor_anno(self, contrast = 2, scaling = 40):
        """
        color image with the tumor anno and the bounding box
        """
        im, anno = self.get_color_img_anno(self.tumor_anno, contrast, scaling)
        return im


    def get_color_img_good_tissue_anno(self, contrast = 2, scaling = 40):
        """
        color image with the good tissue anno and the bounding box
        """
        im, anno = self.get_color_img_anno(self.good_tissue_anno, contrast, scaling)
        return im
    
    def get_color_img_tissue_outline_anno(self, contrast = 2, scaling = 40):
        """
        color image with the good tissue anno and the bounding box
        """
        im, anno = self.get_color_img_anno(self.tissue_outline_anno, contrast, scaling)
        return im
    
    def get_color_img_regression_anno(self, contrast = 2, scaling = 40):
        """
        color image with the tumor anno and the bounding box
        """
        im, anno = self.get_color_img_anno(self.regression_anno, contrast, scaling)
        return im
    
    def get_color_img_rt_anno(self, contrast = 2, scaling = 40):
        """
        color image with the RT anno and the bounding box
        """
        im, anno = self.get_color_img_anno(self.rt_anno, contrast, scaling)
        return im