"""
operations to scale the images and the annotations to each
other
"""
from ..dbutils.utils import BoundingBox
from ..img.imgtools import ImgBase
from ..geoms.annotools import AnnoBase


class ImgAnnoBase(ImgBase, AnnoBase):
    """
    base class for combining images and annotations
    together
    """

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.anno_ref_reset()

    # @imgBase.sampleid.setter
    # def sampleid(self, value):
    #    self.sampleBase_sampleid_setter(value)
    #    self.imgBase_sampleid_setter(value)
    #    self.annoBase_sampleid_setter(value)

    def anno_ref_reset(self):
        """
        reset the image annotations
        """
        self.scaled_tumor_anno = None
        self.scaled_good_tissue_anno = None
        self.scaled_tissue_outline_anno = None
        self.scaled_all_annos = None

    def bb_setter(self, value):
        super().bb_setter(value)
        self.anno_ref_reset()

    @property
    def scaled_all_annos(self):
        """
        the stored annotations for the given sample
        """
        if self.__scaled_all_annos is None:
            self.scaled_all_annos = self.scale_geom(self.all_annos)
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
            self.scaled_tumor_anno = self.scale_geom(self.tumor_anno)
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
                self.good_tissue_anno
            )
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
                self.tissue_outline_anno
            )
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
                self.scaled_regression_anno
            )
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
            self.__scaled_rt_anno = self.scale_geom(self.rt_anno)
        return self.__scaled_rt_anno

    @scaled_rt_anno.setter
    def scaled_rt_anno(self, value):
        """
        update the good tissue annotation
        """
        self.__scaled_rt_anno = value

    def scale_geom(
        self,
        gdf,
        scale_settings=None,
        scale=None,
        bb=None,
        bb_px_offset=None,
        **_
    ):
        #
        scale_settings = BoundingBox(
            scale=scale, bb=bb, bb_px_offset=bb_px_offset
        )
        #
        if scale_settings.scale is None:
            scale_settings.scale = self.scale
        if scale_settings.bb is None:
            scale_settings.bb = self.bb  ############ ERROR?? was bb_px_offset
        if scale_settings.bb_px_offset is None:
            scale_settings.bb_px_offset = self.bb_px_offset
        #
        return super().scale_geom(gdf, scale_settings)

    def get_scaled_anno(self, layer, **kwargs):
        """
        get an annotation scaled to another coordinate system

        Args:
            clip: clip off the annotation not in the image
            shift: shift the annotation so that the coordinates
                line up to the edge of the image
        """
        return self.scale_geom(self.get_anno(layer), **kwargs)

    def set_color_img_anno(self, anno, **kwargs):
        """
        get the annotation and image at the image @level
        using the bounding box of the input annotation as the
        bounding box. only works for single annotations
        """
        gdf_bb = anno.envelope
        xx, yy = gdf_bb.geometry[0].exterior.coords.xy
        x = xx.tolist()

        y = yy.tolist()
        xmin = int(x[0])

        xmax = int(x[1])

        ymin = int(y[1])

        ymax = int(y[2])
        #
        self.set_cube_img_region(xmin, xmax, ymin, ymax)
        #
        self.im = self.color_transformation(self.im_cube, **kwargs)

    def set_color_img_tumor_anno(self, **kwargs):
        """
        color image with the tumor anno and the bounding box
        """
        self.set_color_img_anno(self.tumor_anno, **kwargs)

    def set_color_img_good_tissue_anno(self, **kwargs):
        """
        color image with the good tissue anno and the bounding box
        """
        self.set_color_img_anno(self.good_tissue_anno, **kwargs)

    def set_color_img_tissue_outline_anno(self, **kwargs):
        """
        color image with the good tissue anno and the bounding box
        """
        self.set_color_img_anno(self.tissue_outline_anno, **kwargs)

    def set_color_img_regression_anno(self, **kwargs):
        """
        color image with the tumor anno and the bounding box
        """
        self.set_color_img_anno(self.regression_anno, **kwargs)

    def set_color_img_rt_anno(self, **kwargs):
        """
        color image with the RT anno and the bounding box
        """
        self.set_color_img_anno(self.rt_anno, **kwargs)
