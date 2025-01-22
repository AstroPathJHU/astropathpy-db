"""constants for dealing with images"""

from dataclasses import dataclass

import numpy


@dataclass
class IMGCONST:
    """basic constants for dealing with the images"""

    PIXELS = "pixels"
    TILES = "tiles"
    #
    MIN = "min"
    MAX = "max"
    #
    FRACTIONAL = "fr"
    OFFSET = "offset"
    #
    XY_TILES = f"xy_{TILES}"
    Z_TILES = f"z_{TILES}"
    XMIN_PIXELS = f"x{MIN}_{PIXELS}"
    YMIN_PIXELS = f"y{MIN}_{PIXELS}"
    XMAX_PIXELS = f"x{MAX}_{PIXELS}"
    YMAX_PIXELS = f"y{MAX}_{PIXELS}"
    XMIN_PIXELS_OFFSET = f"x{MIN}_{PIXELS}_{OFFSET}"
    XMAX_PIXELS_OFFSET = f"x{MAX}_{PIXELS}_{OFFSET}"
    YMIN_PIXELS_OFFSET = f"y{MIN}_{PIXELS}_{OFFSET}"
    YMAX_PIXELS_OFFSET = f"y{MAX}_{PIXELS}_{OFFSET}"
    XMIN_TILES = f"x{MIN}_{TILES}"
    YMIN_TILES = f"y{MIN}_{TILES}"
    XMAX_TILES = f"x{MAX}_{TILES}"
    YMAX_TILES = f"y{MAX}_{TILES}"
    XMIN_TILES_FRACTIONAL = f"x{MIN}_{TILES}_{FRACTIONAL}"
    YMIN_TILES_FRACTIONAL = f"y{MIN}_{TILES}_{FRACTIONAL}"
    XMAX_TILES_FRACTIONAL = f"x{MAX}_{TILES}_{FRACTIONAL}"
    YMAX_TILES_FRACTIONAL = f"y{MAX}_{TILES}_{FRACTIONAL}"
    #
    IMG_NP = "image_np"

    BB_PX_OFFSET_INIT = [0, 0]

    N_PIXELS_IN_TILE = 256
    CHUNK_SIZE = 1024
    TILES_PER_CHUNK = CHUNK_SIZE // N_PIXELS_IN_TILE
    RESOLUTION_LEVELS = range(1, 10)

    SPATIAL_IMAGE_C = "c"
    SPATIAL_IMAGE_Y = "y"
    SPATIAL_IMAGE_X = "x"

    SPATIAL_IMAGE_DIMS = (SPATIAL_IMAGE_C, SPATIAL_IMAGE_Y, SPATIAL_IMAGE_X)

    DTYPE = numpy.uint8
