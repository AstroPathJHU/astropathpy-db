"""
base classes for defining a spatial region
"""

from typing import Optional


import math
import numpy
import geopandas
from ..sample.samplebase import SampleBase
from ..shared._constants import APDBREF
from ..shared._constants import IMGCONST


class SampleResolution(SampleBase):
    """
    Class for the resolution level associated with a certain sample image.

    Args:
        level: the image resolution plane to use on initialization
            (default: 4). See :attr:`~.SampleResolution.level` for more
            details.
    """

    def __init__(
        self,
        *args,
        level: Optional[int] = APDBREF.DEFAULT_IMAGE_RESOLUTION_LEVEL,
        **kwargs,
    ):
        super().__init__(*args, **kwargs)
        self.level = level
        self.nlayers = 8

    @property
    def level(self) -> int:
        """
        The image resolution plane of the current image.

        At each resolution tiles of 256x256 pixels are stored in the
        :ref:`zoomC table<zoomc schema>`.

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
        return self.__level

    @level.setter
    def level(self, value):
        self.__level = value
        self.__tile_size = pow(2, 17 - self.__level)
        self.__scale = 256 / self.__tile_size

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


class BoundingBox(SampleResolution):
    """
    Class for the bounding box associated with a certain sample.

    This class's basic function is to handle the image bounding box if
    the :attr:`~.SampleResolution.level` or sampleid is changed. Of note,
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
        self.bb_px_offset: list[int, int] = [0, 0]
        """
        The offset when a pixel at a higher res lies inside one at a lower res.

        When the requested coordinates line in the middle of a pixel in the
        downscaled image, we need to get the difference between the requested
        locations and the true locations to reference later on (specifically
        when translating/downscaling the annotations). This stores those x and
        y offsets.
        """
        self.__bb = None

    @property
    def bb(self) -> tuple:
        """
        Bounding box of the sample to view.

        The default is set to the entire image size at the ``level``.
        When the ``sampleid`` is changed for the sample this resets.
        Edit by passing a ``list`` of 'key', 'value' pairs
        (valid keys are 'xmin', 'ymin', 'xmax', 'ymax').

        Returns:
            (tuple): tuple containing:

                xmin: the left most pixel of the image.
                xmax: the right most pixel of the image.
                ymin: the bottom most pixel of the image.
                ymax: the top most pixel of the image.
        """
        if self._bb_isnone():
            xmin, xmax, ymin, ymax = self.get_pixel_bb()
            self.bb = (
                IMGCONST.XMIN,
                xmin,
                IMGCONST.XMAX,
                xmax,
                IMGCONST.YMIN,
                ymin,
                IMGCONST.YMAX,
                ymax,
            )
            self._reset_bb_px_offset()
        #
        return self.__bb

    @bb.setter
    def bb(self, value):
        self._bb_setter(value)

    def _bb_isnone(self) -> bool:
        """
        Check if the secret bounding box property is None.
        """
        return self.__bb is None

    def pixel_to_tile(self, x: int, y: int) -> tuple:
        """
        Converts image pixel coordinates to the tile coordinates.

        Performs the basic operation of
        floor(value / :attr:`~.SampleResolution.tile_size`) for both
        x and y values passed. The output tuple can be passed to the
        :ref:`zoomC table<zoomc schema>` to look up the tiles referenced.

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
        x_fraction = x / self.tile_size
        y_fraction = y / self.tile_size
        x_tile = math.floor(x_fraction)
        y_tile = math.floor(y_fraction)
        #
        return x_tile, y_tile, x_fraction, y_fraction

    def tile_to_pixel(self, x_tile: int, y_tile: int) -> tuple:
        """
        Converts image tile coordinates to pixel coordinates.

        Performs the basic operation of
        value * :attr:`~.SampleResolution.tile_size` for both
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
        x = x_tile * self.tile_size
        y = y_tile * self.tile_size
        #
        return x, y

    def get_tile_bb(self):
        """
        Queries for the samples bounding box of image tiles.

        Useful for determining the query bounds for a
        particular image :attr:`~.SampleResolution.level`.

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
            select min(x) xmin, min(y) ymin, max(x) xmax, max(y) ymax
            from dbo.ZoomC
            where level = {self.level}
            and sampleid = {self.sampleid}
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

    def get_pixel_bb(self):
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
        xmin, ymin = self.tile_to_pixel(xmin_tile, ymin_tile)
        xmax, ymax = self.tile_to_pixel(xmax_tile + 1, ymax_tile + 1)
        #
        return xmin, xmax, ymin, ymax

    def _reset_bb_px_offset(self):
        """
        Reset the BB pixel offset from requested and actual coordinates.

        Difference occurs when coordinates requested lie in the center of a
        pixel at a high resolution. stored in
        :attr:`~.BoundingBox.bb_px_offset`.
        """
        self.bb_px_offset = [0, 0]

    def _bb_setter(self, value):
        """
        Edits :attr:`~.BoundingBox.bb`.

        SeeAlso:
            Info related to how to set can be found at :attr:`~.BoundingBox.bb`.
            Info related to usage of a separate setter found at
            :attr:`~.SciBase.database`.
        """
        #
        # if the user sets the bounding box, they may only set
        # some of the dimensions, the other dimensions will be the
        # true edges by default
        #
        if self._bb_isnone():
            xmin, xmax, ymin, ymax = self.get_pixel_bb()
            self.__bb = [xmin, xmax, ymin, ymax]
        #
        # for each edge input, update the bounding box
        #
        for v in range(0, len(value), 2):
            if value[v] == IMGCONST.XMIN:
                self.__bb[0] = value[v + 1]
            elif value[v] == IMGCONST.XMAX:
                self.__bb[1] = value[v + 1]
            elif value[v] == IMGCONST.YMIN:
                self.__bb[2] = value[v + 1]
            elif value[v] == IMGCONST.YMAX:
                self.__bb[3] = value[v + 1]
        #
        self._reset_bb_px_offset()

    def _reset_bb(self):
        """
        Reset the :attr:`~.BoundingBox.bb` for a sample to the max size.

        The new size will correspond to maximum pixel size of the
        :attr:`~.SampleResolution.level`.
        """
        xmin, xmax, ymin, ymax = self.get_pixel_bb()
        self.bb = (
            IMGCONST.XMIN,
            xmin,
            IMGCONST.XMAX,
            xmax,
            IMGCONST.YMIN,
            ymin,
            IMGCONST.YMAX,
            ymax,
        )
        self._reset_bb_px_offset()

    def _sampleid_setter(self, value):
        super()._sampleid_setter(value)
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
                    self.tile_size * fractional_tile_position * self.scale
                )
                / self.scale
            )
        #
        return (
            math.floor(self.tile_size * fractional_tile_position * self.scale)
            / self.scale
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
        return [self.bb[0] - left, self.bb[2] - bottom]

    def _get_fractional_min(self, min_f: float) -> int:
        """
        Get the floor pixel of image relative to the region of tiles.

        This is useful when trying to build an array for the output
        image.

        Args:
            min_f: the fraction edge of the region in tile units
        """
        return math.floor(
            (min_f - numpy.floor(min_f)) * self.tile_size * self.scale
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
        return math.ceil((max_f - min_tile) * self.tile_size * self.scale)

    def _get_fractional_tile_edges(
        self,
        xmin_f: float,
        ymin_f: float,
        xmax_f: float,
        ymax_f: float,
        xmin_tile: int,
        ymin_tile: int,
    ):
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
                gdf, (self.bb[0], self.bb[2], self.bb[1], self.bb[3])
            )
        #
        if shift:
            gdf = gdf.geometry.translate(
                -self.bb[0],  # pylint: disable=invalid-unary-operand-type
                -self.bb[2],  # pylint: disable=invalid-unary-operand-type
            )
        #
        gdf = gdf.scale(
            self.scale,
            self.scale,
            origin=(
                ((self.bb_px_offset[0]) * self.scale),
                ((self.bb_px_offset[1]) * self.scale),
                0,
            ),
        )
        #
        # geopandas uses the middle of the pixel for the referencing
        # but AstroPath uses the edge
        #
        return gdf.geometry.translate(-0.5, -0.5)
