"""
tools for interacting with and retriving annotation geometry objects from the
database
"""

import geopandas
import pandas

from .samplebase import SampleBase
from ...astrodb.astrodbutils import AstroDB
from ...shared.utils.spatial import SpatialUtils
from ...shared.utils.image_masking import get_image_tissue_mask
from ...shared.utils.sharedutils import ClassUtils


class AnnoBase(SampleBase, AstroDB, SpatialUtils):
    """
    class to retrieve the annotation data from the database
    """

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.__tumor_anno = None
        self.__good_tissue_anno = None
        self.__tissue_outline_anno = None
        self.__all_annos = None
        self.__regression_anno = None
        self.__rt_anno = None
        self.__mirror_clutils = ClassUtils(
            cl=self,
            classname=AnnoBase.__name__,
        )

    def _sampleid_setter(self, value):
        super()._sampleid_setter(value)
        self.__mirror_clutils.clear_class_attr()

    @property
    def all_annos(self):
        """
        the stored annotations for the given sample
        """
        if self.__all_annos is None:
            self.all_annos = self.get_annos()
        return self.__all_annos

    @all_annos.setter
    def all_annos(self, value):
        """
        update the annotations
        """
        self.__all_annos = value

    @property
    def tumor_anno(self):
        """
        the stored tumor annotation for the given sample
        """
        if self.__tumor_anno is None:
            self.tumor_anno = self.get_anno("tumor")
        return self.__tumor_anno

    @tumor_anno.setter
    def tumor_anno(self, value):
        """
        update the tumor annotation
        """
        self.__tumor_anno = value

    @property
    def good_tissue_anno(self):
        """
        the stored good tissue annotation for the given sample
        """
        if self.__good_tissue_anno is None:
            self.__good_tissue_anno = self.get_anno("good tissue")
        return self.__good_tissue_anno

    @good_tissue_anno.setter
    def good_tissue_anno(self, value):
        """
        update the good tissue annotation
        """
        self.__good_tissue_anno = value

    @property
    def tissue_outline_anno(self):
        """
        the stored good tissue annotation for the given sample
        """
        if self.__tissue_outline_anno is None:
            self.__tissue_outline_anno = self.get_anno("outline")
        return self.__tissue_outline_anno

    @tissue_outline_anno.setter
    def tissue_outline_anno(self, value):
        """
        update the good tissue annotation
        """
        self.__tissue_outline_anno = value

    @property
    def regression_anno(self):
        """
        the stored good tissue annotation for the given sample
        """
        if self.__regression_anno is None:
            self.__regression_anno = self.get_anno("regression")
        return self.__regression_anno

    @regression_anno.setter
    def regression_anno(self, value):
        """
        update the good tissue annotation
        """
        self.__regression_anno = value

    @property
    def rt_anno(self):
        """
        the stored good tissue annotation for the given sample
        """
        if self.__rt_anno is None:
            self.__rt_anno = self.get_rt_anno()
        return self.__rt_anno

    @rt_anno.setter
    def rt_anno(self, value):
        """
        update the good tissue annotation
        """
        self.__rt_anno = value

    def get_annos(self):
        """
        Returns all annotations for a sample in a GeoDataFrame.

        Args:
          dbname: the wsi database to query
          sampleid: comma separated list of sampleids to use
        """
        #
        self.sql = f"""
            select ganno.ToString() wkt, lname
            from Annotations
            where sampleid in ({self.sampleid})
            and lname != 'outline'
            """
        #
        return self.gquery()

    def get_anno(self, layer):
        """
        Returns the annotation of interest in a GeoDataFrame.

        Args:
          dbname: the wsi database to query
          sampleid: comma separated list of sampleids to use
          layer: the layer name to extract (string)
        """
        #
        self.sql = f"""
            select ganno.ToString() wkt
            from Annotations
            where sampleid in ({self.sampleid})
            and lname={self.dbstring(layer)}
            """
        #
        return self.gquery()

    def get_rt_anno(self):
        """
        Returns the tumor annotation with a reduced resolution. The resolution
        can be modified.
        """
        #
        self.sql = f"""
            select RTanno.ToString() wkt
            from RTAnno_B
            where sampleid in ({self.sampleid})
            """
        #
        return self.gquery()

    def get_auto_mask(self, img, ganno=None):
        """
        get an automatically generated tissue mask using
        a similar method to the preprocessing masking functions

        Args:
          img: the image to mask
          ganno: a tissue annotation corresponding to areas that
            should be included

        """
        final_mask = get_image_tissue_mask(img)
        gdf = self.mask_to_geom(final_mask)
        gdf_e = gdf.explode(index_parts=True)
        #
        # get the annotations that overlap with ganno
        #
        if ganno is not None:
            g_table = geopandas.GeoDataFrame(
                columns=["id", "geometry"], geometry="geometry"
            )
            #
            for g in gdf_e.geometry[0]:
                if g.intersects(ganno)[0]:
                    g_table = pandas.concat(
                        [g_table.geometry, geopandas.GeoSeries(g)]
                    )
            #
            gdf_e = g_table
        #
        return gdf_e

    # def sam_mask_to_geom(self, masks):
    #    """
    #    convert the sam output mask to a geometry
    #    """
    #    #
    #    g_table = geopandas.GeoDataFrame(columns=["geometry"],
    #    geometry="geometry")
    #    for mask in masks:
    #        output = self.size_filter(mask.cpu().numpy()[0], 500)
    #        b = self.mask_to_geom(output)
    #        g_table = pandas.concat([g_table, b])
    #    #
    #    g_table.index = range(0, len(g_table))
    #    return g_table
