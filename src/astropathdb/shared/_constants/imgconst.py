"""constants for dealing with images"""

import numpy


class IMGCONST:  # pylint: disable=too-few-public-methods
    """basic constants for dealing with the images"""

    XMIN = "xmin"
    YMIN = "ymin"
    XMAX = "xmax"
    YMAX = "ymax"

    EDGE_MIN = "min"
    EDGE_MAX = "max"

    APDB_IMG = "img"
    APDB_ZTYPE = "ztype"
    APDB_X = "x"
    APDB_Y = "y"
    APDB_LEVEL = "level"

    IMG_NP = "image_np"

    PIXELS = "pixels"
    TILES = "tiles"

    BB_PX_OFFSET_INIT = [0, 0]

    N_PIXELS_IN_TILE = 256
    RESOLUTION_LEVELS = range(1, 10)

    SPATIAL_IMAGE_C = "c"
    SPATIAL_IMAGE_Y = "y"
    SPATIAL_IMAGE_X = "x"

    SPATIAL_IMAGE_DIMS = (SPATIAL_IMAGE_C, SPATIAL_IMAGE_Y, SPATIAL_IMAGE_X)

    DTYPE = numpy.uint8
