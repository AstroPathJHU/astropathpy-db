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
from spatialdata.transformations.transformations import Scale
from spatialdata.transformations.transformations import Translation
from spatialdata.transformations.transformations import Sequence

from ...spatialobject.astropath.samplebase import SampleBase
from .._constants import APDBREF
from .._constants import IMGCONST
from .._constants import SQLQCONST
from .._constants import APDBTCONST
from ...logging import EXCEPT
from ...logging import astropathdb_logger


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

    __slots__ = (IMGCONST.XMIN, IMGCONST.XMAX, IMGCONST.YMIN, IMGCONST.YMAX)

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
        if prop == IMGCONST.APDB_LEVEL:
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
        super().__init__(*args, **kwargs)
        #
        self.bb_px_offset: list[int, int] = IMGCONST.BB_PX_OFFSET_INIT
        """
        The offset when a pixel at a higher res lies inside one at a lower res.

        When the requested coordinates line in the middle of a pixel in the
        downscaled image, we need to get the difference between the requested
        locations and the true locations to reference later on (specifically
        when translating/downscaling the annotations). This stores those x and
        y offsets.
        """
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
            xmin, xmax, ymin, ymax = self.get_pixel_bb()
            self.bb = {
                IMGCONST.XMIN: xmin,
                IMGCONST.XMAX: xmax,
                IMGCONST.YMIN: ymin,
                IMGCONST.YMAX: ymax,
            }
            self._reset_bb_px_offset()
        #
        return self.__bb

    @bb.setter
    def bb(self, value: dict) -> None:
        self._bb_setter(value)

    def _bb_isnone(self) -> bool:
        """
        Check if the secret bounding box property is None.
        """
        return None in self.__bb.values()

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
        translation = Translation(
            [
                self.bb[IMGCONST.XMIN] - self.bb_px_offset[0],
                self.bb[IMGCONST.YMIN] - self.bb_px_offset[1],
            ],
            axes=(APDBTCONST.X, APDBTCONST.Y),
        )
        return Sequence([scale, translation])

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
                x_fraction: The fractional x tile (before the floor operation)
                    which can be used to determine the pixel offset for a
                    provided coordinate inside the tile.
                y_fraction: The fractional y tile (before the floor operation)
                    which can be used to determine the pixel offset for a
                    provided coordinate inside the tile.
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

    def tile_to_pixel(self, x_tile: int, y_tile: int) -> tuple:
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
        x = x_tile * self.resolution.tile_size
        y = y_tile * self.resolution.tile_size
        #
        return x, y

    def get_tile_bb(self) -> tuple:
        """
        Queries for the samples bounding box of image tiles.

        Useful for determining the query bounds for a
        particular image :attr:`~.ResolutionLevel.level`.

        The basic passed query is:
            select min(x) xmin, min(y) ymin, max(x) xmax, max(y) ymax
            from dbo.ZoomC
            where level = {self.level}
            and sampleid = {self.sampleid}

        Returns:
            (tuple): tuple containing:

                xmin: the left most tile of the image.
                xmax: the right most tile of the image.
                ymin: the bottom most tile of the image.
                ymax: the top most tile of the image.
        """
        sql = f"""
            {SQLQCONST.SELECT} min(x) {IMGCONST.XMIN},
                min(y) {IMGCONST.YMIN},
                max(x) {IMGCONST.XMAX},
                max(y) {IMGCONST.YMAX}
            {SQLQCONST.FROM} {APDBTCONST.DBO}.{APDBTCONST.ZOOMC}
            {SQLQCONST.WHERE} {IMGCONST.APDB_LEVEL}
                {SQLQCONST.EQUAL_TO} {self.resolution.level}
            {SQLQCONST.AND} {APDBTCONST.SAMPLEID}
                {SQLQCONST.EQUAL_TO} {self.sampleid}
        """
        #
        bb = self.query(sql)
        #
        return (
            bb[IMGCONST.XMIN][0],
            bb[IMGCONST.XMAX][0],
            bb[IMGCONST.YMIN][0],
            bb[IMGCONST.YMAX][0],
        )

    def get_pixel_bb(self) -> tuple:
        """
        Converts the tile bounding box query to pixel coordinates.

        SeeAlso:
            :meth:`~.BoundingBox.get_tile_bb`.

        Returns:
            (tuple): tuple containing:

            xmin: the left pixel of the image.
            xmax: the right side pixel of the image.
            ymin: the left pixel of the image.
            ymax: the right side pixel of the image.
        """
        #
        xmin_tile, xmax_tile, ymin_tile, ymax_tile = self.get_tile_bb()
        #
        if None in (xmin_tile, xmax_tile, ymin_tile, ymax_tile):
            astropathdb_logger.error(EXCEPT.BB_QUERY_EMPTY)
        #
        xmin, ymin = self.tile_to_pixel(xmin_tile, ymin_tile)
        xmax, ymax = self.tile_to_pixel(xmax_tile + 1, ymax_tile + 1)
        #
        return xmin, xmax, ymin, ymax

    def get_tiles_xy(self) -> pandas.DataFrame:
        """
        Get the image tiles x and y values for a sample and level.
        """
        sql = f"""
            {SQLQCONST.SELECT} {SQLQCONST.DISTINCT}
                {APDBTCONST.X}, {APDBTCONST.Y}
            {SQLQCONST.FROM} {APDBTCONST.DBO}.{APDBTCONST.ZOOMC}
            {SQLQCONST.WHERE} {IMGCONST.APDB_LEVEL}
                {SQLQCONST.EQUAL_TO} {self.resolution.level}
            {SQLQCONST.AND} {APDBTCONST.SAMPLEID}
                {SQLQCONST.EQUAL_TO} {self.sampleid}
            {SQLQCONST.ORDERBY} 1,2
        """
        #
        return self.query(sql)

    def _reset_bb_px_offset(self) -> None:
        """
        Reset the BB pixel offset from requested and actual coordinates.

        Difference occurs when coordinates requested lie in the center of a
        pixel at a high resolution. stored in
        :attr:`~.BoundingBox.bb_px_offset`.
        """
        self.bb_px_offset = IMGCONST.BB_PX_OFFSET_INIT

    def _bb_setter(self, value: dict) -> None:
        """
        Edits :attr:`~.BoundingBox.bb`.

        SeeAlso:
            Info related to how to set can be found at :attr:`~.BoundingBox.bb`.
            Info related to usage of a separate setter found at
            :attr:`~.SciBase.database`.
        """
        #
        # for each edge input, update the bounding box
        #
        for k, v in value.items():
            self.__bb[k] = v
        #
        # if the user sets the bounding box, they may only set
        # some of the dimensions, the other dimensions will be the
        # true edges by default
        #
        if self._bb_isnone():
            xmin, xmax, ymin, ymax = self.get_pixel_bb()
            d = {
                IMGCONST.XMIN: xmin,
                IMGCONST.XMAX: xmax,
                IMGCONST.YMIN: ymin,
                IMGCONST.YMAX: ymax,
            }
            for k, v in self.__bb.items():
                if v is None:
                    self.__bb[k] = d[k]
        #
        self._reset_bb_px_offset()

    def _reset_bb(self) -> None:
        """
        Reset the :attr:`~.BoundingBox.bb` for a sample to the max size.

        The new size will correspond to maximum pixel size of the
        :attr:`~.ResolutionLevel.level`.
        """
        if not self._bb_isnone():
            self.__bb = BB()
        self._reset_bb_px_offset()

    def _sampleid_setter(self, value) -> None:
        super()._sampleid_setter(value)
        self._reset_bb()

    def _level_setter(self, value) -> None:
        self.__resolution = ResolutionLevel(level=value)
        self._reset_bb()

    def _get_region_pixel_location(
        self,
        fractional_tile_position: float,
        edge: Optional[str] = IMGCONST.EDGE_MIN,
    ) -> float:
        """
        Get the downscaled reference pixel locations.

        SeeAlso:
            :attr:`~.BoundingBox.bb_px_offset`

        Args:
            fractional_tile_position: the fractional tile position
                of the edge
            edge: 'min' or 'max'
        """
        if edge == IMGCONST.EDGE_MAX:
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

    def _get_bb_px_offset(self, xmin_f: float, ymin_f: float) -> list:
        """
        Gets the x and y offsets for pixels.

        SeeAlso:
            :attr:`~.BoundingBox.bb_px_offset`

        Args:
            xmin_f: the x edge in tiles
            ymin_f: the y edge in tiles
        """
        #
        bottom = self._get_region_pixel_location(ymin_f)
        left = self._get_region_pixel_location(xmin_f)
        # top = self.get_region_pixel_location(ymax_f, 'max')
        # right = self.get_region_pixel_location(xmax_f, 'max')
        #
        return [self.bb[IMGCONST.XMIN] - left, self.bb[IMGCONST.YMIN] - bottom]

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

    def _get_fractional_tile_edges(
        self,
        xmin_f: float,
        ymin_f: float,
        xmax_f: float,
        ymax_f: float,
        xmin_tile: int,
        ymin_tile: int,
    ) -> list:
        """
        Get the bounding box of the requested image.

        This is useful when trying to build an array for the output
        image.

        Args:
            xmin_f: the x edge in tiles
            ymin_f: the y edge in tiles
            xmax_f: the x edge in tiles
            ymax_f: the y edge in tiles
            xmin_tile: min tile in x edge
            ymin_tile: min tile in y edge
        """
        bottom = self._get_fractional_min(ymin_f)
        left = self._get_fractional_min(xmin_f)
        top = self._get_fractional_max(ymax_f, ymin_tile)
        right = self._get_fractional_max(xmax_f, xmin_tile)
        #
        return [bottom, left, top, right]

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
                    self.bb[IMGCONST.XMIN],
                    self.bb[IMGCONST.YMIN],
                    self.bb[IMGCONST.XMAX],
                    self.bb[IMGCONST.YMAX],
                ),
            )
        #
        if shift:
            gdf = gdf.geometry.translate(
                -self.bb[
                    IMGCONST.XMIN
                ],  # pylint: disable=invalid-unary-operand-type
                -self.bb[
                    IMGCONST.YMIN
                ],  # pylint: disable=invalid-unary-operand-type
            )
        #
        gdf = gdf.scale(
            self.resolution.scale,
            self.resolution.scale,
            origin=(
                ((self.bb_px_offset[0]) * self.resolution.scale),
                ((self.bb_px_offset[1]) * self.resolution.scale),
                0,
            ),
        )
        #
        # geopandas uses the middle of the pixel for the referencing
        # but AstroPath uses the edge
        #
        return gdf.geometry.translate(-0.5, -0.5)
