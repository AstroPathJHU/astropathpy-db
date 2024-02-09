"""
spatial utilites
"""

from dataclasses import dataclass
import geopandas
import numpy
import shapely
import imantics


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
    def create_2d_mesh(x, y, sc=64):
        """
        create a square 2d mesh of the provided data space

        Args:
            x: the x coordinates
            y: the y coordinates
            sc: the size of the 2d mesh bins to create
        """
        #
        sc1 = sc / 2
        #
        limits = numpy.squeeze(numpy.array([max(y), max(x)]) / sc)
        bins = ((numpy.floor(limits / sc1) + 1) * sc1).astype("int32")
        rng = [[0, bins[0] * sc], [0, bins[1] * sc]]
        #
        cnt, x_edges, y_edges = numpy.histogram2d(
            y, x, bins=bins, range=rng, density=True
        )
        #
        xdiff = abs(x_edges[2] - x_edges[1]) / 2
        x_cnt = x_edges[0:-1] - xdiff
        ydiff = abs(y_edges[2] - y_edges[1]) / 2
        y_cnt = y_edges[0:-1] - ydiff
        #
        return x_cnt, y_cnt, cnt
