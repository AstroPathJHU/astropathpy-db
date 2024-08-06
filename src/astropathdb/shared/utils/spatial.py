"""
spatial utilites
"""

import pandas
import geopandas
import imantics
import numpy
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

    @staticmethod
    def overlap_stats(a, b):
        """
        define some overlap statistics of two geometeries
        and return them as an array (HD, JI, DSC)
        """
        #
        hd = shapely.hausdorff_distance(a, b)
        ji = shapely.area(shapely.intersection(a, b)) / shapely.area(
            shapely.union(a, b)
        )
        dsc = (2 * shapely.area(shapely.intersection(a, b))) / (
            shapely.area(a) + shapely.area(b)
        )
        #
        return hd, ji, dsc

    @staticmethod
    def create_2d_mesh(x, y, scale=64, density=True, weights=None):
        """
        create a square 2d mesh of the provided data space

        Args:
            x: the x coordinates
            y: the y coordinates
            scale: the size of the 2d mesh bins to create
        """
        #
        sc1 = scale / 2
        #
        limits = numpy.squeeze(numpy.array([max(y), max(x)]) / scale)
        bins = ((numpy.floor(limits / sc1) + 1) * sc1).astype("int32")
        rng = [[0, bins[0] * scale], [0, bins[1] * scale]]
        #
        cnt, x_edges, y_edges = numpy.histogram2d(
            y, x, bins=bins, range=rng, density=density, weights=weights
        )
        #
        xdiff = abs(x_edges[2] - x_edges[1]) / 2
        x_cnt = x_edges[0:-1] - xdiff
        ydiff = abs(y_edges[2] - y_edges[1]) / 2
        y_cnt = y_edges[0:-1] - ydiff
        #
        return x_cnt, y_cnt, cnt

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
