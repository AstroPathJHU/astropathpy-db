"""shared data constants for the package."""

from dataclasses import dataclass
from typing import ClassVar

import numpy as np


@dataclass(frozen=True)
class IMGCONST:
    """basic constants for dealing with the images."""

    PIXELS: ClassVar[str] = "pixels"
    TILES: ClassVar[str] = "tiles"
    #
    MIN: ClassVar[str] = "min"
    MAX: ClassVar[str] = "max"
    #
    N_PIXELS_IN_TILE: ClassVar[int] = 256
    CHUNK_SIZE: ClassVar[int] = 1024
    TILES_PER_CHUNK: ClassVar[int] = CHUNK_SIZE // N_PIXELS_IN_TILE
    RESOLUTION_LEVELS: ClassVar[range] = range(1, 10)

    DTYPE: ClassVar[type] = np.uint8


@dataclass(frozen=True)
class FCONST:
    """constants used throughout the package for file things."""

    UTF_8: ClassVar[str] = "utf-8"
    READ_ONLY: ClassVar[str] = "r"
    NEWLINE_CHAR: ClassVar[str] = "/n"
