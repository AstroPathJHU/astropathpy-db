"""
spatial utilites
"""

import imantics
import numpy
import pandas
import geopandas
import shapely

from .image_masking import get_image_tissue_mask


class SpatialUtils:
    """
    basic spatial utilities class
    """

    @staticmethod
    def mask_to_geom(input_mask):
        """
        Convert an image mask (0s, and 1s) to a geopandas
        object
        """
        #
        polygons = imantics.Mask(input_mask).polygons()
        #
        points = []
        for poly_set in polygons.points:
            if numpy.shape(poly_set)[0] > 4:
                #
                poly = {"type": "Polygon", "coordinates": [poly_set.tolist()]}
                #
                points.append(shapely.geometry.shape(poly))
        #
        geo = shapely.unary_union(shapely.buffer(points, 0))
        #
        return geopandas.GeoDataFrame(index=[0], geometry=[geo])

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
