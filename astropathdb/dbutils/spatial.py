"""
spatial utilites
"""

from dataclasses import dataclass
import geopandas
import numpy
import shapely
import imantics


@dataclass
class BoundingBox:
    """
    data class for a BoundingBox

    Args:
        gdf: the geometry object to scale/shift
        scale: the scale of the new image relative to the old one
        BB: the bounding box for the transformations
        BB_px_offset: the origin offset from the image
        clip: clip off the annotation not in the image
        shift: shift the annotation so that the coordinates
            line up to the edge of the image
    """

    scale: float
    bb: tuple = None
    bb_px_offset: tuple = None
    clip: bool = True
    shift: bool = True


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

    def scale_geom(self, gdf, scale_settings=BoundingBox):
        """
        scale a geometry object, if xmin and ymin are
        included, will also shift the annotation to
        that origin. If xmax and ymax are also included
        will clip the region with a bounding box

        Args:
            gdf: the geometry object to scale/shift
            scale_settings: a bounding box class defined above
        """
        if scale_settings.bb_px_offset is None:
            scale_settings.bb_px_offset = [0, 0]
        #
        if scale_settings.clip:
            gdf = geopandas.clip(
                gdf,
                (
                    scale_settings.bb[0],
                    scale_settings.bb[2],
                    scale_settings.bb[1],
                    scale_settings.bb[3],
                ),
            )
        #
        if scale_settings.shift:
            gdf = gdf.geometry.translate(
                -scale_settings.bb[0], -scale_settings.bb[2]
            )
        #
        gdf = gdf.scale(
            scale_settings.scale,
            scale_settings.scale,
            origin=(
                ((scale_settings.bb_px_offset[0]) * scale_settings.scale),
                ((scale_settings.bb_px_offset[1]) * scale_settings.scale),
                0,
            ),
        )
        #
        # geopandas uses the middle of the pixel for the referencing
        # but AstroPath uses the edge
        #
        return gdf.geometry.translate(-0.5, -0.5)
