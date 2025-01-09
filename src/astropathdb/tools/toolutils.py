"""
Classes and functions for tool utilies
"""

import numpy
import shapely
from spatialdata import SpatialData

from .astrosample_utils import AstroSampleHandler


def create_2d_mesh(
    x, y, scale=64, density=True, weights=None, zero_min=True, padding=0
):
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
    if zero_min:
        limits = numpy.squeeze(numpy.array([max(y), max(x)]) / scale) + padding
        bins = ((numpy.floor(limits / sc1) + 1) * sc1).astype("int32")
        rng = [[0, bins[0] * scale], [0, bins[1] * scale]]
    else:
        limits_max = (
            numpy.squeeze(numpy.array([max(y), max(x)]) / scale) + padding
        )
        limits_min = (
            numpy.squeeze(numpy.array([min(y), min(x)]) / scale) - padding
        )
        bins = (
            (numpy.floor((limits_max - limits_min) / sc1) + 1) * sc1
        ).astype("int32")
        rng = [[bins[0] * -sc1, bins[0] * sc1], [bins[1] * -sc1, bins[1] * sc1]]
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


class SampleToolsBase:
    """base class for tools

    Args:
        spatial: The spatial data object
    """

    def __init__(self, sdata: SpatialData, astrodb=None, sampleid=None):
        #
        if not isinstance(sdata, SpatialData):
            raise ValueError(
                "spatial input must be type spatialdata.SpatialData"
            )
        #
        # self.__table_name = f"merged_{dtype}"
        #
        self.dhandler = AstroSampleHandler(
            sdata=sdata, astrodb=astrodb, sampleid=sampleid
        )
        # self.sample_keys = self.dhandler.datatype_regions[dtype]
        # self.table_keys = self.dhandler.table_datatypes[dtype]
