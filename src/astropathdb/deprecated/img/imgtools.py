"""
tools for interacting with and retriving images from the database
"""

from typing import Optional
import io

import numpy
from PIL import Image
import pandas

from ...astrodb.astrodbutils import AstroDB
from ...shared._constants import IMGCONST
from ...shared._constants import APDBTCONST
from ...shared.utils.resolution_mapping import BoundingBox


class ImgQueries(BoundingBox):
    """
    This class contains methods to query the database from the ``zoomC``
    for a database. It also includes methods to rebuild the image from
    tiles or convert the image from bytes.
    """

    nlayers = 8

    def get_img_layer(
        self,
        ztype: int,
        x: float,
        y: float,
        coords_type: Optional[str] = IMGCONST.TILES,
    ):
        """
        Gets the image hex values from a particular region from the
        database. Convert the hex values to a png image array,
        select only one component layer at an x and y tile.

        The basic query is:
            select img from ZoomC
            where sampleid in ({self.sampleid}) and ztype={ztype}
            and level={self.level} and x={x} and y={y}

        Args:
            ztype: the component image layer from the image
            x: the x position for the image in pixels (UL)
            y: the y position for the image in pixels (UL)
            coords_type: whether the x and y coordinates are in tile or
                pixel type. (default: False)
        """
        if coords_type == IMGCONST.PIXELS:
            x, y = self.pixel_to_tile(x, y)[0:2]
        #
        sql = f"""
            select img from ZoomC
            where sampleid in ({self.sampleid}) and ztype={ztype}
            and level={self.resolution.level} and x={x} and y={y}
        """
        #
        a = self.query(sql)
        c = bytes.fromhex(a[APDBTCONST.IMG][0][2::])
        png = Image.open(io.BytesIO(c))
        img = numpy.ubyte(numpy.array(png))
        #
        return img

    def cube_hex_to_bytes(self, img_tile: pandas.DataFrame):
        """
        Convert the hex values of an image into bytes.

        Args:
            img_tile: an image tile as a dataframe with
                two columns; 'ztype' (for the color layer = self.nlayers rows)
                and 'img' (the hex value for the 256x256 image)
        """
        #
        img = numpy.zeros([256, 256, self.nlayers], dtype=numpy.float64)
        if img_tile.empty:
            return img
        #
        # extract the image hex to bytes for each image layer
        #
        for n_layer in img_tile[APDBTCONST.ZTYPE]:
            c = bytes.fromhex(
                img_tile.loc[img_tile[APDBTCONST.ZTYPE] == n_layer][
                    APDBTCONST.IMG
                ].values[0][2::]
            )
            png = Image.open(io.BytesIO(c))
            img[:, :, (n_layer - 1)] = numpy.array(png)
        #
        return img

    def get_cube_img(
        self,
        x: float,
        y: float,
        coords_type: Optional[str] = IMGCONST.TILES,
    ):
        """
        Gets a image hex values from a particular region from the database.

        Convert the hex values to a png image array, select all component
        layers.

        The basic query is:
            select ztype, img from dbo.ZoomC
            where sampleid in ({self.sampleid})
            and level={self.level} and x={x} and y={y}
            order by ztype asc

        Args:
            x: the x position for the image in pixels(UL)
            y: the y position for the image in pixels(UL)
            coords_type: whether the x and y coordinates are in tile or
                pixel type. (default: False)

        """
        if coords_type == IMGCONST.PIXELS:
            x, y = self.pixel_to_tile(x, y)[0:2]
        #
        sql = f"""
        select ztype, img from dbo.ZoomC
        where sampleid in ({self.sampleid})
        and level={self.resolution.level} and x={x} and y={y}
        and ztype < 9
        order by ztype asc
        """
        #
        return self.cube_hex_to_bytes(self.query(sql))

    def query_img_cube_region(
        self,
        xmin_tile: int,
        xmax_tile: int,
        ymin_tile: int,
        ymax_tile: int,
    ):
        """
        Gets a image hex values from a particular region from the
        database. Convert the hex values to a png image array,
        select ALL component layers.

        The basic query is:
            select ztype, x, y, img from dbo.ZoomC
            where sampleid in ({self.sampleid})
            and level={self.level}
            and x >= {xmin_tile}
            and x <= {xmax_tile}
            and y >= {ymin_tile}
            and y <={ymax_tile}
            order by ztype asc

        Args:
            xmin_tile: the min x tile for the image.
            xmax_tile: the max x tile for the image.
            ymin_tile: the min y tile for the image.
            ymax_tile: the max y tile for the image.
        """
        #
        sql = f"""
            select ztype, x, y, img from dbo.ZoomC
            where sampleid in ({self.sampleid})
            and level={self.resolution.level}
            and x >= {xmin_tile}
            and x <= {xmax_tile}
            and y >= {ymin_tile}
            and y <= {ymax_tile}
            and ztype < 9
            order by ztype asc
        """
        #
        return self.query(sql)

    def create_tile_grid(
        self,
        xmin_tile: int,
        xmax_tile: int,
        ymin_tile: int,
        ymax_tile: int,
    ):
        """
        Create a uniform grid to add the image tiles.

        Args:
            xmin_tile: the min x tile for the image.
            xmax_tile: the max x tile for the image.
            ymin_tile: the min y tile for the image.
            ymax_tile: the max y tile for the image.
        """
        gridx, gridy = numpy.meshgrid(
            range(xmin_tile, xmax_tile + 1), range(ymin_tile, ymax_tile + 1)
        )
        #
        grid = numpy.stack((gridx.reshape(-1), gridy.reshape(-1)))
        tiled_image = numpy.zeros((gridx.shape + (256, 256, self.nlayers)))
        grid_min = numpy.min(grid, axis=1)
        #
        return grid, tiled_image, grid_min

    def get_large_image_cube_region(
        self,
        xmin_tile: int,
        xmax_tile: int,
        ymin_tile: int,
        ymax_tile: int,
    ):
        """
        get a large set of image tiles and arrange them in the correct
        orientation

        Args:
            xmin_tile: the min x tile for the image.
            xmax_tile: the max x tile for the image.
            ymin_tile: the min y tile for the image.
            ymax_tile: the max y tile for the image.
        """
        #
        grid, tiled_image, grid_min = self.create_tile_grid(
            xmin_tile, xmax_tile, ymin_tile, ymax_tile
        )
        #
        tiles = self.query_img_cube_region(
            xmin_tile, xmax_tile, ymin_tile, ymax_tile
        )
        #
        # organize the tiles in the grid and covert each tile to bytes
        #
        for im in range(grid.shape[1]):
            x = grid[0][im]
            y = grid[1][im]
            tile = tiles.loc[(tiles["x"] == x) & (tiles["y"] == y)]
            tiled_image[y - grid_min[1], x - grid_min[0], :, :, :] = (
                self.cube_hex_to_bytes(tile)
            )
        #
        t_tiled_image = tiled_image.transpose(0, 2, 1, 3, 4)
        tshape = t_tiled_image.shape
        return t_tiled_image.reshape(
            (tshape[0] * 256, tshape[2] * 256, self.nlayers)
        )


class ImgBase(ImgQueries, AstroDB):
    """
    Class to set the image data from the database for a ``sampleid``.
    This class has two signficant properties; the image,``im``, and the
    image cube matrix, ``im_cube``, (i.e. the matrix: Layer x (Row x Col))
    for a ``sampleid``. We can set these properties using the ``set_*``
    methods below for either the entire image at the resolution (defined
    as ``level``) or for a provided region. To change the image bounding
    box use the ``set_*_region`` methods.

    If the image, image cube, or sampleid is changed the ``bb`` and the
    ``bb_px_offset`` are reset as well. This ensures that the bounding box
    referencing is always accurate.
    """

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.__im = None
        self.__im_cube = None

    @property
    def im(self):
        """
        The image for the sample. ``im_cube``, ``im``, ``bb``, ``bb_px_offset``
        properties reset together, also resets if the ``sampleid`` is changed.
        """
        if self.__im is None:
            self.set_color_img_full()

        return self.__im

    @im.setter
    def im(self, value):
        self._im_setter(value)

    def _im_setter(self, value):
        """
        Set the image. If set to ``None`` and the ``bb`` was previously
        defined, we assume an image has been loaded. We reset the `bb`` and
        the ``im_cube`` for the image.
        """
        self.__im = value
        if value is None:
            self.__im_cube = value

    @property
    def im_cube(self):
        """
        The image cube of the ``im`` used for display (i.e. the matrix in the
        form 8x(mxn). Resets with the ``im`` property.
        """
        if self.__im_cube is None:
            self.set_cube_img_full()

        return self.__im_cube

    @im_cube.setter
    def im_cube(self, value):
        self._im_cube_setter(value)

    def _im_cube_setter(self, value):
        """
        set the image cube
        """
        self.__im_cube = value
        if value is None:
            self.__im = value

    def _sampleid_setter(self, value):
        super()._sampleid_setter(value)
        self.im = None

    def _level_setter(self, value):
        super()._level_setter(value)
        self.im = None

    def _bb_setter(self, value):
        super()._bb_setter(value)
        self.im = None

    def set_cube_img_region(self, xmin, xmax, ymin, ymax):
        """
        Gets the full image for an image region
        specified by x and y min/max values.

        Args:
            xmin: the minimum x pixel value for the image region
            xmax: the maximum x pixel value for the image region
            ymin: the minimum y pixel value for the image region
            ymax: the maximum y pixel value for the image region
        """
        #
        dd = {
            IMGCONST.XMIN_PIXELS: xmin,
            IMGCONST.XMAX_PIXELS: xmax,
            IMGCONST.YMIN_PIXELS: ymin,
            IMGCONST.YMAX_PIXELS: ymax,
        }
        #
        (
            dd[IMGCONST.XMIN_TILES],
            dd[IMGCONST.YMIN_TILES],
            dd[IMGCONST.XMIN_TILES_FRACTIONAL],
            dd[IMGCONST.YMIN_TILES_FRACTIONAL],
        ) = self.pixel_to_tile(xmin, ymin)
        #
        (
            dd[IMGCONST.XMAX_TILES],
            dd[IMGCONST.YMAX_TILES],
            dd[IMGCONST.XMAX_TILES_FRACTIONAL],
            dd[IMGCONST.YMAX_TILES_FRACTIONAL],
        ) = self.pixel_to_tile(xmax, ymax)
        #
        if (
            dd[IMGCONST.XMIN_TILES] == dd[IMGCONST.XMAX_TILES]
            and dd[IMGCONST.YMIN_TILES] == dd[IMGCONST.YMAX_TILES]
        ):
            untiled_image = self.get_cube_img(xmin, ymin)
        else:
            untiled_image = self.get_large_image_cube_region(
                dd[IMGCONST.XMIN_TILES],
                dd[IMGCONST.XMAX_TILES],
                dd[IMGCONST.YMIN_TILES],
                dd[IMGCONST.YMAX_TILES],
            )
        #
        self.bb = dd
        #
        tile_edges = self._get_fractional_tile_edges()
        #
        # self.bb_px_offset = self._get_bb_px_offset()
        self._get_bb_px_offset()
        #
        self.im_cube = untiled_image[tile_edges[0], tile_edges[1], :]

    def set_cube_img_full(self):
        """
        get the full image cube at the image @level
        (separate layers)
        """
        self.set_cube_img_region(
            self.bb[IMGCONST.XMIN_PIXELS],
            self.bb[IMGCONST.XMAX_PIXELS],
            self.bb[IMGCONST.YMIN_PIXELS],
            self.bb[IMGCONST.YMAX_PIXELS],
        )

    def set_color_img_region(self, xmin, xmax, ymin, ymax, **kwargs):
        """
        get a region of the image at the image @level

        Args:
            xmin: the minimum x pixel value for the image region
            xmax: the maximum x pixel value for the image region
            ymin: the minimum y pixel value for the image region
            ymax: the maximum y pixel value for the image region
            **kwargs: the color settings from color_transformation
        """
        self.set_cube_img_region(xmin, xmax, ymin, ymax)
        self.im = self.color_transformation(self.im_cube, **kwargs)

    def set_color_img_full(self, **kwargs):
        """
        get the full image at the image @level

        Args:
            **kwargs: the color settings from color_transformation
        """
        self.set_cube_img_full()
        self.im = self.color_transformation(self.im_cube, **kwargs)

    def color_transformation(self, imga, contrast=2, scaling=40, eps=1e-6, **_):
        """
        Returns an image after a color transformation.

        Args:
            imga: the image to use
            use_default_colors: use the default colors from the original
                AstroPath publications (Default: False)
            mixing_matrix: the mixing matrix to use,
                if left blank, defaults to the colors in the database
            contrast: the a value for scaling (b + sinh(a * x))
            scaling: the b value for scaling (b + sinh(a * x))
        """
        #
        # normalize and scale
        #
        colvector = numpy.reshape(imga, (-1, self.nlayers))
        mx = numpy.max(colvector, axis=0) + eps
        a = colvector / mx
        b = scaling * numpy.sinh(contrast * a)
        #
        # apply color matrix and reshape to normal
        #
        rgb_vec = numpy.clip(numpy.dot(b, self.mixing_matrix) / 256, 0, 1)
        #
        return numpy.reshape(rgb_vec, (imga.shape[0], imga.shape[1], 3))
