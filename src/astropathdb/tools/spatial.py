"""spatial.py: Tools for spatial analysis of cell positions and annotations."""

import geopandas as gpd


def add_buffered_area(df: gpd.GeoDataFrame, distance: float) -> gpd.GeoDataFrame:
    """Add a buffer around the geometries in a GeoDataFrame.

    Args:
        df: The input GeoDataFrame.
        distance: The distance of the buffer.

    Returns:
        A new GeoDataFrame with the buffer added.
    """
    df_copy = df.copy()
    df_copy["geometry"] = df_copy.geometry.buffer(distance)
    return df_copy
