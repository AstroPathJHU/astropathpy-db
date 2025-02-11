"""shared data constants for the package"""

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
    N_PIXELS_IN_TILE = 256
    CHUNK_SIZE = 1024
    TILES_PER_CHUNK = CHUNK_SIZE // N_PIXELS_IN_TILE
    RESOLUTION_LEVELS = range(1, 10)

    DTYPE = numpy.uint8


@dataclass
class FCONST:
    """constants used throughout the package for file things"""

    UTF_8 = "utf-8"
    READ_ONLY = "r"
    NEWLINE_CHAR = "/n"
