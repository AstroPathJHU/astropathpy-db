"""
base classes for defining a spatial region
"""

import math
import numpy
import geopandas
from ..sample.samplebase import SampleBase


class SampleResolution(SampleBase):
    """
    Class for the resolution level associated with a certain sample.

    Args:
        level: the image resolution plane to use (9: max res, 1:min res)
            (default: 4)
        scale: the scale of the new image relative to the old one (default:
            is defined from the ``level``). If added ``level`` will be set
            to 0. This is typically only used for resizing ``geoms`` to a
            certain size for display.
    """

    def __init__(self, *args, level=4, scale=None, **kwargs):
        super().__init__(*args, **kwargs)
        if scale is not None:
            self.__scale = scale
            self.__level = 0
        else:
            self.level = level
        self.nlayers = 8

    @property
    def level(self):
        """
        The image resolution plane to use (9 ~ max res, 1 ~ min res).
        """
        return self.__level

    @level.setter
    def level(self, value):
        self.__level = value
        self.__tile_size = pow(2, 17 - self.__level)
        self.__scale = 256 / self.__tile_size

    @property
    def scale(self):
        """
        Gets the current scale for an image.

        Can be changed by the ``@level.setter``.
        """
        return self.__scale

    @property
    def tile_size(self):
        """
        Gets the current scale for an image.

        Can be changed by the ``@level.setter``.
        """
        return self.__tile_size


class BoundingBox(SampleResolution):
    """
    Class for the bounding box associated with a certain sample. When
    a sample is changed the ``bb`` is set to the pixel size of the
    image at the ``level``.

    Args:
        bb: the bounding box for the transformations in pixels
            (default: ``None``).
        bb_px_offset: the origin offset (default: ``None``).
    """

    def __init__(self, *args, bb=None, bb_px_offset=None, **kwargs):
        super().__init__(*args, **kwargs)
        #
        if bb_px_offset is None:
            self.bb_px_offset = [0, 0]
        else:
            self.bb_px_offset = bb_px_offset
        #
        self.__bb = bb

    @property
    def bb(self):
        """
        Bounding box of the sample to view (``xmin``, ``xmax``, ``ymax``,
        ``ymin``), default is set to the entire image size at the ``level``.
        """
        if self._bb_isnone():
            xmin, xmax, ymin, ymax = self.get_pixel_bb()
            self.bb = ("xmin", xmin, "xmax", xmax, "ymin", ymin, "ymax", ymax)
            self._reset_bb_px_offset()
        #
        return self.__bb

    @bb.setter
    def bb(self, value):
        self._bb_setter(value)

    def _bb_isnone(self):
        """
        check if the secret bounding box property is None
        """
        return self.__bb is None

    def pixel_to_tile(self, x, y):
        """
        Converts the image pixel coordinates to the
        corresponding tile coordinates in the ``zoomC`` table.

        Args:
            x: the x position for the image (UL) in pixels
            y: the y position for the image (UL) in pixels
        """
        #
        x_fraction = x / self.tile_size
        y_fraction = y / self.tile_size
        x_tile = math.floor(x_fraction)
        y_tile = math.floor(y_fraction)
        #
        return x_tile, y_tile, x_fraction, y_fraction

    def tile_to_pixel(self, x_tile, y_tile):
        """
        Converts the image tile coordinates in the zoomC table
        to the corresponding pixel coordinates.

        Args:
            x_tile: the x position for the image (UL) in pixels
            y_tile: the y position for the image (UL) in pixels
        """
        #
        x = x_tile * self.tile_size
        y = y_tile * self.tile_size
        #
        return x, y

    def get_tile_bb(self):
        """
        get the bounding box of the ``zoomC`` tiles for the image level for
        the entire image at the ``sampleid`` and ``level``.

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
        return bb["xmin"][0], bb["xmax"][0], bb["ymin"][0], bb["ymax"][0]

    def get_pixel_bb(self):
        """
        get the bounding box, in pixels, for the entire image at the
        ``level`` and ``sampleid``.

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
        reset the BB pixel offset from requested and actual coordinates.
        Difference occurs when coordinates requested lie in the center of a
        pixel at a high resolution. stored in ``bb_px_offset``.
        """
        self.bb_px_offset = [0, 0]

    def _bb_setter(self, value):
        """
        edit the BB string using a ``list`` of 'attribute', 'value' pairs
        (valid attributes are 'xmin', 'ymin', 'xmax', 'ymax').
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
            if value[v] == "xmin":
                self.__bb[0] = value[v + 1]
            elif value[v] == "xmax":
                self.__bb[1] = value[v + 1]
            elif value[v] == "ymin":
                self.__bb[2] = value[v + 1]
            elif value[v] == "ymax":
                self.__bb[3] = value[v + 1]
        #
        self._reset_bb_px_offset()

    def _reset_bb(self):
        """
        reset the bounding box for a sample to the max size of the current
        ``level``, also resets the ``px_offset``.
        """
        xmin, xmax, ymin, ymax = self.get_pixel_bb()
        self.bb = ("xmin", xmin, "xmax", xmax, "ymin", ymin, "ymax", ymax)
        self._reset_bb_px_offset()

    def _sampleid_setter(self, value):
        super()._sampleid_setter(value)
        self._reset_bb()

    def get_region_pixel_location(self, fractional_tile_position, edge="min"):
        """
        since the images are in pixels, when px, py coordinates are provided
        they won't line up on the exact coordinates extracted. We need
        to extract the new coordinates.

        Args:
            fractional_tile_position: the fractional tile position
                of the edge
            edge: 'min' or 'max'
        """
        if edge == "max":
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

    def get_bb_px_offset(self, xmin_f, ymin_f):
        """
        when the requested coordinates line in the middle of a pixel
        we need to get the difference between the requested locations
        and the true locations to reference later on. This gets the x
        and y offsets.

        Args:
            xmin_f: the x edge in tiles (float)
            ymin_f: the y edge in tiles (float)
            xmax_f: the x edge in tiles (float)
            ymax_f: the y edge in tiles (float)
        """
        #
        bottom = self.get_region_pixel_location(ymin_f)
        left = self.get_region_pixel_location(xmin_f)
        # top = self.get_region_pixel_location(ymax_f, 'max')
        # right = self.get_region_pixel_location(xmax_f, 'max')
        #
        return [self.bb[0] - left, self.bb[2] - bottom]

    def get_fractional_min(self, min_f):
        """
        get the floor pixel of image relative to the
        region of tiles extracted from the database

        Args:
            min_f: the fraction edge of the region in tile units
        """
        return math.floor(
            (min_f - numpy.floor(min_f)) * self.tile_size * self.scale
        )

    def get_fractional_max(self, max_f, min_tile):
        """
        get the ceil pixel of image relative to the
        region of tiles extracted from the database.

        Args:
            max_f: the fraction edge of the region in tile units
            min_tile: the minimum tile of the image (int)
        """
        return math.ceil((max_f - min_tile) * self.tile_size * self.scale)

    def get_fractional_tile_edges(
        self, xmin_f, ymin_f, xmax_f, ymax_f, xmin_tile, ymin_tile
    ):
        """
        get the exact bb for the image using the fractional tile
        estimations

        Args:
            xmin_f: the x edge in tiles (float)
            ymin_f: the y edge in tiles (float)
            xmax_f: the x edge in tiles (float)
            ymax_f: the y edge in tiles (float)
            xmin_tile: min tile in x edge (int)
            ymin_tile: min tile in y edge (int)
        """
        bottom = self.get_fractional_min(ymin_f)
        left = self.get_fractional_min(xmin_f)
        top = self.get_fractional_max(ymax_f, ymin_tile)
        right = self.get_fractional_max(xmax_f, xmin_tile)
        #
        return [bottom, left, top, right]

    def scale_geom(self, gdf, clip=True, shift=True):
        """
        scale a geometry object, if xmin and ymin are
        included, will also shift the annotation to
        that origin. If xmax and ymax are also included
        will clip the region with a bounding box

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
