"""
Base classes for defining a spatial region

Includes classes for defining resolution and bounding box coordinates.
"""

from typing import Optional
from typing import Annotated
from collections.abc import Mapping
from dataclasses import dataclass

import math
import numpy
import pandas
import geopandas
from spatialdata.transformations.transformations import (
    Scale,
    Translation,
    Sequence,
)

from ...spatialobject.astropath.samplebase import SampleBase
from .._constants import APDBREF, IMGCONST, APDBTCONST
from ...logging import InvalidImageQuery


class BB(Mapping):
    """This is a mapping for the bounding box.

    The method for building the mapping is from
    https://codereview.stackexchange.com/a/157313. Basically, this allows
    us to use the bounding box like a dictionary mapping and iterate over
    the possible ``__slots__`` .

    Attributes:
        xmin: the left most pixel of the image.
        xmax: the right most pixel of the image.
        ymin: the bottom most pixel of the image.
        ymax: the top most pixel of the image.

    """

    __slots__ = (
        IMGCONST.XY_TILES,
        IMGCONST.Z_TILES,
        IMGCONST.XMIN_PIXELS,
        IMGCONST.XMAX_PIXELS,
        IMGCONST.YMIN_PIXELS,
        IMGCONST.YMAX_PIXELS,
        IMGCONST.XMIN_PIXELS_OFFSET,
        IMGCONST.XMAX_PIXELS_OFFSET,
        IMGCONST.YMIN_PIXELS_OFFSET,
        IMGCONST.YMAX_PIXELS_OFFSET,
        IMGCONST.XMIN_TILES,
        IMGCONST.XMAX_TILES,
        IMGCONST.YMIN_TILES,
        IMGCONST.YMAX_TILES,
        IMGCONST.XMIN_TILES_FRACTIONAL,
        IMGCONST.XMAX_TILES_FRACTIONAL,
        IMGCONST.YMIN_TILES_FRACTIONAL,
        IMGCONST.YMAX_TILES_FRACTIONAL,
    )

    def __init__(self, default_value=None):
        for attribute in self.__slots__:
            setattr(self, attribute, default_value)

    def __getitem__(self, key):
        return getattr(self, key)

    def __setitem__(self, key, value):
        setattr(self, key, value)

    def __len__(self):
        return len(self.__slots__)

    def __iter__(self):
        return iter(self.__slots__)

    def items(self):
        for attribute in self.__slots__:
            yield attribute, getattr(self, attribute)

    def __contains__(self, key):
        return key in self.__slots__

    def __delattr__(self, key):
        raise AttributeError(key)


@dataclass
class ResolutionRange:
    """
    A range of allowable resolution levels to use.
    """

    lo: int = 1
    hi: int = 9


@dataclass
class ResolutionLevel:
    """
    Class for the resolution level associated with a certain sample image.

    Args:
        level: the image resolution plane to use on initialization
            (default: 4). See :attr:`~.ResolutionLevel.level` for more
            details.
    """

    __tile_size: int = None
    __scale: float = None
    level: Annotated[int, ResolutionRange()] = (
        APDBREF.DEFAULT_IMAGE_RESOLUTION_LEVEL
    )
    """
    The image resolution plane of the current image.

    At each resolution tiles of 256x256 pixels are stored in the
    :ref:`zoomC table<zoomc_schema>`.

    resolutions:
        - 9: true magnifcation (.5 um / pixel)
        - 8: 1/2
        - 7: 1/4
        - 6: 1/8
        - 5: 1/16
        - 4: 1/28
        - 3: 1/64
        - 2: 1/128
        - 1: 1/256
    """

    def __setattr__(self, prop, val):
        super().__setattr__(prop, val)
        if prop == APDBTCONST.LEVEL:
            self._level_setter(val)

    def _level_setter(self, value):
        """
        Edits :attr:`~.ResolutionLevel.level`.

        SeeAlso:
            Info related to how to set can be found at
            :attr:`~.ResolutionLevel.level`.
            Info related to usage of a separate setter found at
            :attr:`~.SciBase.database`.
        """
        self.__tile_size = pow(2, 17 - value)
        self.__scale = IMGCONST.N_PIXELS_IN_TILE / self.__tile_size

    @property
    def scale(self) -> float:
        """
        Gets the current scaling for the image.

        Can be changed by the ``@level.setter``.
        """
        return self.__scale

    @property
    def tile_size(self) -> int:
        """
        Gets the current tile sizes in pixels for the image.

        Can be changed by the ``@level.setter``.
        """
        return self.__tile_size


class BoundingBox(SampleBase):
    """
    Class for the bounding box associated with a certain sample.

    This class's basic function is to handle the image bounding box if
    the :attr:`~.ResolutionLevel.level` or sampleid is changed. Of note,
    the images are stored as tiles in the database at different resolutions,
    here we handle converting between tile based coordinates and pixel based
    coordinates and effects when a requested coordinate references inside a
    pixel at a lower resolution. The class also offers some useful methods
    for handling the images and querying different regions. The class is
    used as a ``Base`` for most image operations.
    """

    def __init__(self, *args, **kwargs):
        #
        super().__init__(*args, **kwargs)
        #
        self.__bb = BB()
        self.__resolution = ResolutionLevel()

    @property
    def bb(self) -> BB:
        """
        Bounding box of the sample to view as a :class:`.BB`.

        The default is set to the entire image size at the ``level``.
        When the ``sampleid`` is changed for the sample this resets.
        Edit by passing a ``mapping`` of 'key', 'value' pairs
        (valid keys are 'xmin', 'ymin', 'xmax', 'ymax').
        """
        if self._bb_isnone():
            self.bb = self._default_bb_dict()
        #
        return self.__bb

    @bb.setter
    def bb(self, value: dict) -> None:
        self._bb_setter(value)

    def _bb_isnone(self) -> bool:
        """
        Check if the secret bounding box property is None.
        """
        for v in self.__bb.values():
            if isinstance(v, pandas.DataFrame):
                continue
            if v is None:
                return True
        return False

    def pixel_to_tile(self, x: int, y: int = None) -> tuple:
        """
        Converts image pixel coordinates to the tile coordinates.

        Performs the basic operation of
        floor(value / :attr:`~.ResolutionLevel.tile_size`) for both
        x and y values passed. The output tuple can be passed to the
        :ref:`zoomC table<zoomc_schema>` to look up the tiles referenced.

        The opposite of this operation is performed by
        :meth:`~.BoundingBox.tile_to_pixel`.

        Args:
            x: the x position for the image (UL) in pixels
            y: the y position for the image (UL) in pixels

        Returns:
            (tuple): tuple containing:

                x_tile: An integer indicating the tile where the input x value
                    lies.
                y_tile: An integer indicating the tile where the input y value
                    lies.
                x_fraction: The fractional x tile (with decimal value before
                    the floor operation) which can be used to determine the
                    pixel offset for a provided coordinate inside the tile.
                y_fraction: The fractional y tile (with decimal value before
                    the floor operation) which can be used to determine the
                    pixel offset for a provided coordinate inside the tile.
        """
        #
        x_fraction = x / self.resolution.tile_size
        x_tile = math.floor(x_fraction)
        #
        if y is None:
            return x_tile, x_fraction
        #
        y_fraction = y / self.resolution.tile_size
        y_tile = math.floor(y_fraction)
        #
        return x_tile, y_tile, x_fraction, y_fraction

    def tile_to_pixel(self, *args) -> tuple:
        """
        Converts image tile coordinates to pixel coordinates.

        Performs the basic operation of
        value * :attr:`~.ResolutionLevel.tile_size` for both
        x and y values passed.

        The opposite of this operation is performed by
        :meth:`~.BoundingBox.pixel_to_tile`.

        Args:
            x_tile: the x position for the image (UL) in tiles
            y_tile: the y position for the image (UL) in tiles

        Returns:
            (tuple): tuple containing:

                x: An integer indicating the x pixel location.
                y: An integer indicating the y pixel location.
        """
        #
        return numpy.dot(args, self.resolution.tile_size)

    def _get_tile_dims(self) -> pandas.DataFrame:
        """
        Get the image tiles x and y values for a sample and level.

        The basic passed query is:
            select distinct x, y
            from dbo.ZoomC
            where level = {self.level}
            and sampleid = {self.sampleid};
            select distinct z
            from dbo.ZoomC
            where level = {self.level}
            and sampleid = {self.sampleid}
        """
        #
        if isinstance(self.__bb[IMGCONST.XY_TILES], pandas.DataFrame):
            return self.__bb[IMGCONST.XY_TILES], self.__bb[IMGCONST.Z_TILES]
        sql = f"""
            SELECT DISTINCT {APDBTCONST.X}, {APDBTCONST.Y}
            FROM {APDBTCONST.DBO}.{APDBTCONST.ZOOMC}
            WHERE {APDBTCONST.LEVEL} = {self.resolution.level}
            AND {APDBTCONST.SAMPLEID} = {self.sampleid}
            ORDER BY 1, 2;
            SELECT DISTINCT {APDBTCONST.ZTYPE}
            FROM {APDBTCONST.DBO}.{APDBTCONST.ZOOMC}
            WHERE {APDBTCONST.LEVEL} = {self.resolution.level}
            AND {APDBTCONST.SAMPLEID} = {self.sampleid}
        """
        #
        return self.query(sql)

    def _get_global_tile_bb(self, xytiles: pandas.DataFrame) -> tuple:
        """
        Queries for the samples bounding box of image tiles.

        Useful for determining the query bounds for a
        particular image :attr:`~.ResolutionLevel.level`.

        Args:
            xytiles: Output from the :attr:`~.BoundingBox._get_tile_dims`,
                or a dataframe with columns 'x' and 'y' for the dims.

        Returns:
            (tuple): tuple containing:

                xmin: the left most tile of the image.
                xmax: the right most tile of the image.
                ymin: the bottom most tile of the image.
                ymax: the top most tile of the image.
        """
        if len(xytiles) == 0:
            raise InvalidImageQuery(
                self.database,
                self.sampleid,
                self.resolution.level,
            )
        #
        return (
            xytiles["x"].min(),
            xytiles["x"].max(),
            xytiles["y"].min(),
            xytiles["y"].max(),
        )

    def _get_tile_bb(self, xytiles: pandas.DataFrame) -> tuple:
        """
        Queries for the samples bounding box of image tiles.

        Useful for determining the query bounds for a
        particular image :attr:`~.ResolutionLevel.level`.

        Args:
            xytiles: Output from the :attr:`~.BoundingBox._get_tile_dims`,
                or a dataframe with columns 'x' and 'y' for the dims.

        Returns:
            (tuple): tuple containing:

                xmin: the left most tile of the image.
                xmax: the right most tile of the image.
                ymin: the bottom most tile of the image.
                ymax: the top most tile of the image.
        """
        if len(xytiles) == 0:
            raise InvalidImageQuery(
                self.database,
                self.sampleid,
                self.resolution.level,
            )
        #
        return (
            xytiles["x"].min(),
            xytiles["x"].max(),
            xytiles["y"].min(),
            xytiles["y"].max(),
        )
        # return (
        #    math.floor(xytiles["x"].min() * self.resolution.scale),
        #    math.ceil(xytiles["x"].max() * self.resolution.scale),
        #    math.floor(xytiles["y"].min() * self.resolution.scale),
        #    math.ceil(xytiles["y"].max() * self.resolution.scale),
        # )

    def _get_pixel_bb(
        self, xmin_tile: int, xmax_tile: int, ymin_tile: int, ymax_tile: int
    ) -> tuple:
        """
        Converts the tile bounding box query to pixel coordinates.

        Args:
            xmin_tile: min tile in x edge
            xmax_tile: max tile in x edge
            ymin_tile: min tile in y edge
            ymax_tile: max tile in y edge

        SeeAlso:
            :meth:`~.BoundingBox._get_tile_bb`.

        Returns:
            (tuple): tuple containing:

                xmin: the left pixel of the image.
                xmax: the right side pixel of the image.
                ymin: the left pixel of the image.
                ymax: the right side pixel of the image.
        """
        #
        return self.tile_to_pixel(
            xmin_tile, xmax_tile + 1, ymin_tile, ymax_tile + 1
        )

    def _default_bb_dict(self) -> dict:
        """
        Collect the bounding box dictionary.
        """
        xytiles = self._get_tile_dims()
        # all are xmin, xmax, ymin, ymax
        # global_tile_bounds = self._get_global_tile_bb(xytiles[0])
        # global_pixel_bounds = self.tile_to_pixel(
        #    global_tile_bounds[0],
        #    global_tile_bounds[1] + 1,
        #    global_tile_bounds[2],
        #    global_tile_bounds[3] + 1,
        # )
        #
        tile_bounds = self._get_tile_bb(xytiles[0])
        pixel_bounds = self.tile_to_pixel(
            tile_bounds[0],
            tile_bounds[1] + 1,
            tile_bounds[2],
            tile_bounds[3] + 1,
        )
        #
        return {
            IMGCONST.XY_TILES: xytiles[0],
            IMGCONST.Z_TILES: xytiles[1],
            IMGCONST.XMIN_PIXELS: pixel_bounds[0],
            IMGCONST.XMAX_PIXELS: pixel_bounds[1],
            IMGCONST.YMIN_PIXELS: pixel_bounds[2],
            IMGCONST.YMAX_PIXELS: pixel_bounds[3],
            IMGCONST.XMIN_PIXELS_OFFSET: pixel_bounds[0],
            IMGCONST.XMAX_PIXELS_OFFSET: pixel_bounds[1],
            IMGCONST.YMIN_PIXELS_OFFSET: pixel_bounds[2],
            IMGCONST.YMAX_PIXELS_OFFSET: pixel_bounds[3],
            IMGCONST.XMIN_TILES: tile_bounds[0],
            IMGCONST.XMAX_TILES: tile_bounds[1],
            IMGCONST.YMIN_TILES: tile_bounds[2],
            IMGCONST.YMAX_TILES: tile_bounds[3],
            IMGCONST.XMIN_TILES_FRACTIONAL: tile_bounds[0],
            IMGCONST.XMAX_TILES_FRACTIONAL: tile_bounds[1] + 1,
            IMGCONST.YMIN_TILES_FRACTIONAL: tile_bounds[2],
            IMGCONST.YMAX_TILES_FRACTIONAL: tile_bounds[3] + 1,
        }

    def _bb_setter(self, value: dict) -> None:
        """
        Edits :attr:`~.BoundingBox.bb`.

        SeeAlso:
            Info related to how to set can be found at :attr:`~.BoundingBox.bb`.
            Info related to usage of a separate setter found at
            :attr:`~.SciBase.database`.
        """
        self._reset_bb(hard=False)
        #
        # for each edge input, update the bounding box
        #
        for k, v in value.items():
            #
            self.__bb[k] = v
            #
            if IMGCONST.XY_TILES in k or IMGCONST.Z_TILES in k:
                continue
            #
            tile_id = k.replace(IMGCONST.PIXELS, IMGCONST.TILES)
            if k.endswith(IMGCONST.PIXELS) and tile_id not in value:
                (
                    self.__bb[tile_id],
                    self.__bb[f"{tile_id}_{IMGCONST.FRACTIONAL}"],
                ) = self.pixel_to_tile(v)
            #
            pixel_id = k.replace(IMGCONST.TILES, IMGCONST.PIXELS)
            if k.endswith(IMGCONST.TILES) and pixel_id not in value:
                self.__bb[pixel_id] = self.tile_to_pixel(v)
            #
            tile_fraction_id = f"{k}_{IMGCONST.FRACTIONAL}"
            if k.endswith(IMGCONST.TILES) and tile_fraction_id not in value:
                self.__bb[tile_fraction_id] = v
        #
        self._get_bb_px_offset()
        #
        # if the user sets the bounding box, they may only set
        # some of the dimensions, the other dimensions will be the
        # true edges by default
        #
        if self._bb_isnone():
            d = self._default_bb_dict()
            for k, v in self.__bb.items():
                if v is None:
                    self.__bb[k] = d[k]
        #

    def _reset_bb(self, hard: Optional[bool] = True) -> None:
        """
        Reset the :attr:`~.BoundingBox.bb` for a sample to the max size.

        The new size will correspond to maximum pixel size of the
        :attr:`~.ResolutionLevel.level`.

        Args:
            hard: Unless we change to a new sample, the level changes, or
                the database changes z and xy tiles are still valid, so we
                should keep them.
        """
        if not self._bb_isnone():
            xy_tiles = self.__bb[IMGCONST.XY_TILES]
            z_tiles = self.__bb[IMGCONST.Z_TILES]
            self.__bb = BB()
            if not hard:
                self.__bb[IMGCONST.XY_TILES] = xy_tiles
                self.__bb[IMGCONST.Z_TILES] = z_tiles

    @property
    def resolution(self) -> ResolutionLevel:
        """
        Resolution dataclass as a :class:`.ResolutionLevel`
        """
        return self.__resolution

    @resolution.setter
    def resolution(self, value: int) -> None:
        self._level_setter(value)

    @property
    def global_transformation(self) -> Sequence:
        """Global transformation for the current resolution and bounding box"""
        scale = Scale(
            [1 / self.resolution.scale, 1 / self.resolution.scale],
            axes=(APDBTCONST.X, APDBTCONST.Y),
        )
        #
        translation = Translation(
            [
                self.bb[IMGCONST.XMIN_PIXELS_OFFSET],
                self.bb[IMGCONST.YMIN_PIXELS_OFFSET],
            ],
            axes=(APDBTCONST.X, APDBTCONST.Y),
        )
        return Sequence([scale, translation])

    def _sampleid_setter(self, value) -> None:
        super()._sampleid_setter(value)
        self._reset_bb()

    def _level_setter(self, value) -> None:
        self.__resolution = ResolutionLevel(level=value)
        self._reset_bb()

    def _get_region_pixel_location(
        self,
        fractional_tile_position: float,
        edge: Optional[str] = IMGCONST.MIN,
    ) -> float:
        """
        Get the downscaled reference pixel locations.

        Args:
            fractional_tile_position: the fractional tile position
                of the edge
            edge: 'min' or 'max'
        """
        if fractional_tile_position is None:
            return fractional_tile_position
        #
        if edge == IMGCONST.MAX:
            return (
                math.ceil(
                    self.resolution.tile_size
                    * fractional_tile_position
                    * self.resolution.scale
                )
                / self.resolution.scale
            )
        #
        return (
            math.floor(
                self.resolution.tile_size
                * fractional_tile_position
                * self.resolution.scale
            )
            / self.resolution.scale
        )

    def _get_bb_px_offset(self) -> None:
        """
        Gets the x and y offsets for pixels.
        """
        #
        self.__bb[IMGCONST.YMIN_PIXELS_OFFSET] = (
            self._get_region_pixel_location(
                self.__bb[IMGCONST.YMIN_TILES_FRACTIONAL]
            )
        )
        self.__bb[IMGCONST.XMIN_PIXELS_OFFSET] = (
            self._get_region_pixel_location(
                self.__bb[IMGCONST.XMIN_TILES_FRACTIONAL]
            )
        )
        self.__bb[IMGCONST.YMAX_PIXELS_OFFSET] = (
            self._get_region_pixel_location(
                self.__bb[IMGCONST.YMAX_TILES_FRACTIONAL], "max"
            )
        )
        self.__bb[IMGCONST.XMAX_PIXELS_OFFSET] = (
            self._get_region_pixel_location(
                self.__bb[IMGCONST.XMAX_TILES_FRACTIONAL], "max"
            )
        )
        #

    def _get_fractional_min(self, min_f: float) -> int:
        """
        Get the floor pixel of image relative to the region of tiles.

        This is useful when trying to build an array for the output
        image.

        Args:
            min_f: the fraction edge of the region in tile units
        """
        return math.floor(
            (min_f - numpy.floor(min_f))
            * self.resolution.tile_size
            * self.resolution.scale
        )

    def _get_fractional_max(self, max_f: float, min_tile: int) -> int:
        """
        Get the ceil pixel of image relative to the region of tiles.

        This is useful when trying to build an array for the output
        image.

        Args:
            max_f: the fraction edge of the region in tile units
            min_tile: the minimum tile of the image (int)
        """
        return math.ceil(
            (max_f - min_tile)
            * self.resolution.tile_size
            * self.resolution.scale
        )

    def _get_fractional_tile_edges(self) -> list:
        """
        Get the bounding box of the requested image.

        This is useful when trying to build an array for the output
        image.

        Todo:
            We are loading in an extra tile when we query a tile edge
            exactly on the long side. We should filter that better in the
            query, but the old methods for querying are not easily
            configurable. Will change when they are removed. This method
            should also be changed.

        Returns:
            (list): list containing the pixel edges of the image tiles returned
                from a query accounting for whether or not a pixel location was
                requested from inside a tile. Returned as
                [botton, left, top, right].
        """
        bottom = self._get_fractional_min(
            self.bb[IMGCONST.YMIN_TILES_FRACTIONAL]
        )
        top = self._get_fractional_max(
            self.bb[IMGCONST.YMAX_TILES_FRACTIONAL],
            self.bb[IMGCONST.YMIN_TILES],
        )
        y = slice(bottom, top)

        left = self._get_fractional_min(self.bb[IMGCONST.XMIN_TILES_FRACTIONAL])
        right = self._get_fractional_max(
            self.bb[IMGCONST.XMAX_TILES_FRACTIONAL],
            self.bb[IMGCONST.XMIN_TILES],
        )
        x = slice(left, right)
        #
        return (y, x)

    def scale_geom(
        self, gdf, clip: Optional[bool] = True, shift: Optional[bool] = True
    ):
        """
        Scale a geometry object.

        If xmin and ymin are included, will also shift the annotation to
        that origin. If xmax and ymax are also included will clip the
        region with a bounding box

        Args:
            gdf: the geometry object to scale/shift
        """
        #
        if clip:
            gdf = geopandas.clip(
                gdf,
                (
                    self.bb[IMGCONST.XMIN_PIXELS_OFFSET],
                    self.bb[IMGCONST.YMIN_PIXELS_OFFSET],
                    self.bb[IMGCONST.XMAX_PIXELS_OFFSET],
                    self.bb[IMGCONST.YMAX_PIXELS_OFFSET],
                    # self.bb[IMGCONST.XMAX_PIXELS],
                    # self.bb[IMGCONST.YMAX_PIXELS],
                ),
            )
        #
        if shift:
            gdf = gdf.geometry.translate(
                -self.bb[IMGCONST.XMIN_PIXELS_OFFSET],
                -self.bb[IMGCONST.YMIN_PIXELS_OFFSET],
            )
        #
        gdf = gdf.scale(
            self.resolution.scale,
            self.resolution.scale,
            origin=(0, 0, 0),
        )
        #
        # geopandas uses the middle of the pixel for the referencing
        # but AstroPath uses the edge
        #
        return gdf.geometry.translate(-0.5, -0.5)
