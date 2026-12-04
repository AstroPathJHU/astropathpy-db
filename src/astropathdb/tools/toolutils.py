"""Classes and functions for tool utilies."""

import numpy as np
import shapely
from geopandas import GeoDataFrame
from spatialdata import SpatialData


def create_2d_mesh(
    x: np.ndarray,
    y: np.ndarray,
    scale: int = 64,
    *,
    density: bool = True,
    weights: np.ndarray | None = None,
    zero_min: bool = True,
    padding: int = 0,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Create a square 2d mesh of the provided data space.

    Args:
        x: the x coordinates
        y: the y coordinates
        scale: the size of the 2d mesh bins to create.
        density: whether to normalize the histogram
        weights: the weights to use for the histogram
        zero_min: whether to set the minimum values to zero
        padding: the amount of padding to add to the limits
    """
    #
    sc1 = scale / 2
    #
    if zero_min:
        limits = np.squeeze(np.array([max(y), max(x)]) / scale) + padding
        bins = ((np.floor(limits / sc1) + 1) * sc1).astype("int32")
        rng = [[0, bins[0] * scale], [0, bins[1] * scale]]
    else:
        limits_max = np.squeeze(np.array([max(y), max(x)]) / scale) + padding
        limits_min = np.squeeze(np.array([min(y), min(x)]) / scale) - padding
        bins = ((np.floor((limits_max - limits_min) / sc1) + 1) * sc1).astype("int32")
        rng = [[bins[0] * -sc1, bins[0] * sc1], [bins[1] * -sc1, bins[1] * sc1]]
    #
    cnt, x_edges, y_edges = np.histogram2d(
        y, x, bins=bins, range=rng, density=density, weights=weights
    )
    #
    xdiff = abs(x_edges[2] - x_edges[1]) / 2
    x_cnt = x_edges[0:-1] - xdiff
    ydiff = abs(y_edges[2] - y_edges[1]) / 2
    y_cnt = y_edges[0:-1] - ydiff
    #
    return x_cnt, y_cnt, cnt


def overlap_stats(a: GeoDataFrame, b: GeoDataFrame) -> tuple[float, float, float]:
    """Define some overlap statistics of two geometeries.

    Args:
        a: The first geometry
        b: The second geometry

    Returns:
        A tuple of the Hausdorff distance, Jaccard index, and Dice coefficient.
    """
    #
    hd = shapely.hausdorff_distance(a, b)
    ji = shapely.area(shapely.intersection(a, b)) / shapely.area(shapely.union(a, b))
    dsc = (2 * shapely.area(shapely.intersection(a, b))) / (shapely.area(a) + shapely.area(b))
    #
    return hd, ji, dsc


class SampleToolsBase:
    """base class for tools.

    Args:
        spatial: The spatial data object
    """

    def __init__(
        self,
        sdata: SpatialData,
        astrodb: GeoDataFrame | None = None,
        sampleid: str | None = None,
    ) -> None:
        #
        if not isinstance(sdata, SpatialData):
            msg = "spatial input must be type spatialdata.SpatialData"
            raise TypeError(msg)
        #
        self.sdata = sdata
        self.astrodb = astrodb
        self.sampleid = sampleid
