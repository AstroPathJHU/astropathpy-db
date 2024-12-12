"""
Tools for modifying elements in the objects
"""

from .astrosample_utils import (
    add_astro_shape,
    add_table_from_dataframe,
    crop_astro_image,
    color_transformation,
)
from .spatial_heatmap import get_spatial_heatmap

__all__ = (
    "add_astro_shape",
    "add_table_from_dataframe",
    "crop_astro_image",
    "color_transformation",
    "get_spatial_heatmap",
)
