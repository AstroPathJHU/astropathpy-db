"""
tools for interacting with and retriving images from the database
"""

from typing import Optional, Union

import dask
import dask.array as da
import dask.delayed
import cv2
import numpy
from pandas import DataFrame

from ...logging.exceptions import (
    InvalidImageQueryError,
    InvalidImageDataFrameError,
)
from .resolution_mapping import BoundingBox
from ...shared._constants import IMGCONST, DCONST, APDBTCONST
from ...shared._docs import _docstring


@_docstring.interpd
class ImageBase(BoundingBox):
    """
    This class contains methods to query the database from the ``zoomC``
    for a database. It also includes methods to rebuild the image from
    tiles or convert the image from bytes.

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

    Args:
        %(BoundingBox:args)s
    """

    def __get_bounds_sql_clause(
        self,
        coord_id: str,
        coord: Optional[Union[int, tuple]] = None,
    ) -> str:
        """
        For a ``coord_id`` determine the tile filter clause to pass to sql.

        For the ``coord_id``, if the ``coord`` is a tuple will return an
        explicit between clause.

        EX:
            'and x >= 4 and x <=5'

        If the ``coord`` is an integer this will return an equal to clause.

        EX:
            'and x == 4'

        Args:
            coord_id: Indicates the tile axis of interest. Should be
                either 'x' or 'y'.
            coord: Indicates either a range of tiles (as a tuple) or specific
                tile for the tile filter clause.
        """
        if coord is None:
            return DCONST.EMPTY_STRING
        if isinstance(coord, tuple):
            if coord[0] == coord[1]:
                return f"AND {coord_id} = {coord[0]}"
            return " ".join(
                (
                    f"AND {coord_id} >= {coord[0]}",
                    f"AND {coord_id} <= {coord[1]}",
                )
            )
        return f"AND {coord_id} = {coord}"

    def _build_image_query(
        self,
        x: Optional[Union[int, tuple]] = None,
        y: Optional[Union[int, tuple]] = None,
        ztype: Optional[Union[str, int]] = DCONST.EMPTY_STRING,
    ):
        """
        Gets the query for images from a particular region from the database.

        The basic query for a single tile is:
            select ztype, x*256 x, y*256 y, img from ZoomC
            where sampleid in ({self.sampleid})
            and level={self.level} and x={x} and y={y}

        The basic query for multiple tiles is:
            select ztype, x*256 x, y*256 y, img from dbo.ZoomC
            where sampleid in ({self.sampleid})
            and level={self.level}
            and x >= {xmin_tile}
            and x <= {xmax_tile}
            and y >= {ymin_tile}
            and y <={ymax_tile}

        Args:
            x: Indicates either a range of tiles or pixels (as a tuple) or
                specific tile for the x dimension. If left empty, a filter
                on the x dimension will not be applied.
            y: Indicates either a range of tiles or pixels (as a tuple) or
                specific tile for the y dimension. If left empty, a filter
                on the y dimension will not be applied.
            ztype: The component image layer from the image. If left empty,
                it will return all component layers.
        """
        x = self.__get_bounds_sql_clause(APDBTCONST.X, x)
        y = self.__get_bounds_sql_clause(APDBTCONST.Y, y)
        #
        if ztype != DCONST.EMPTY_STRING:
            ztype = f"""AND {APDBTCONST.ZTYPE} = {ztype}"""
        #
        sql = f"""
        SELECT {APDBTCONST.ZTYPE},
            {APDBTCONST.X},
            {APDBTCONST.Y},
            {APDBTCONST.IMG}
        FROM {APDBTCONST.DBO}.{APDBTCONST.ZOOMC}
        WHERE {APDBTCONST.SAMPLEID} IN ({self.sampleid})
        AND {APDBTCONST.LEVEL} = {self.resolution.level}
        {x} {y} {ztype}
        """
        #
        return sql

    def _build_image_slice_queries(
        self, parallel_level, force_parallel
    ) -> list:
        """
        Builds a list of queries for a samples image.

        The queries are separated by distinct x values.

        Args:
            parallel_level: resolution level at which to submit queries in
                parallel, the default is >7.
            force_parallel: If set to ``True`` this will force all queries
                greater than 3 to be submitted in parallel.
        """
        #
        tiles_to_query = self.bb[IMGCONST.XY_TILES][
            self.bb[IMGCONST.XY_TILES][APDBTCONST.X].between(
                self.bb[IMGCONST.XMIN_TILES], self.bb[IMGCONST.XMAX_TILES]
            )
            & self.bb[IMGCONST.XY_TILES][APDBTCONST.Y].between(
                self.bb[IMGCONST.YMIN_TILES], self.bb[IMGCONST.YMAX_TILES]
            )
        ]
        #
        if len(tiles_to_query) == 0:
            raise InvalidImageQueryError(
                database=self.database,
                sampleid=self.sampleid,
                level=self.resolution.level,
                x=(self.bb[IMGCONST.XMIN_TILES], self.bb[IMGCONST.XMAX_TILES]),
                y=(self.bb[IMGCONST.YMIN_TILES], self.bb[IMGCONST.YMAX_TILES]),
            )
        #
        iqueries = [
            self._build_image_query(
                x=x,
                y=(
                    row[APDBTCONST.Y][IMGCONST.MIN],
                    row[APDBTCONST.Y][IMGCONST.MAX],
                ),
            )
            for x, row in tiles_to_query.groupby(APDBTCONST.X)
            .agg([IMGCONST.MIN, IMGCONST.MAX])
            .iterrows()
        ]
        #
        if self.resolution.level < parallel_level and not force_parallel:
            return self._merge_queries(iqueries)
        #
        return iqueries

    @staticmethod
    def _set_coord_dict(
        bb_dict,
        coord_id: str,
        coords_type=str,
        coord: Optional[Union[int, tuple]] = None,
    ):
        #
        if coord is not None:
            if isinstance(coord, int):
                coord = (coord, coord + 1)
            bb_dict[f"{coord_id}{IMGCONST.MIN}_{coords_type}"] = coord[0]
            bb_dict[f"{coord_id}{IMGCONST.MAX}_{coords_type}"] = coord[1]
        #
        return bb_dict

    def _set_bb_xy(
        self,
        x: Optional[Union[int, tuple]] = None,
        y: Optional[Union[int, tuple]] = None,
        coords_type: Optional[str] = IMGCONST.TILES,
    ):
        #
        new_bb = self._set_coord_dict({}, APDBTCONST.X, coords_type, x)
        new_bb = self._set_coord_dict(new_bb, APDBTCONST.Y, coords_type, y)
        #
        self.bb = new_bb

    def query_image(
        self,
        x: Optional[Union[int, tuple]] = None,
        y: Optional[Union[int, tuple]] = None,
        coords_type: Optional[str] = IMGCONST.TILES,
        ztype: Optional[Union[str, int]] = DCONST.EMPTY_STRING,
        parallel_level: Optional[int] = 7,
        force_parallel: Optional[bool] = False,
        **kwargs,
    ):
        """
        Gets the image hex values from a particular region from the database.

        Runs :meth:`~.ImageBase._build_image_query`.

        If the ``coords_type`` is set to 'pixels' it will convert to 'tiles'
        at the given level.

        By default if the level is greater than 3 we query as a list. If the
        level is less than 7 we conncatenate that list and only send one query,
        if the level is greater than or equal to 7 we submit the queries in as
        ``futures`` in parallel. Use the option ``force_parallel`` to submit
        image queries greater than 3 in parallel.

        Args:
            x: Indicates either a range of tiles or pixels (as a tuple) or
                specific tile for the x dimension. If left empty, a filter
                on the x dimension will not be applied.
            y: Indicates either a range of tiles or pixels (as a tuple) or
                specific tile for the y dimension. If left empty, a filter
                on the y dimension will not be applied.
            coords_type: Indicates if the input coordinates are in 'tiles' or
                'pixels'. See :ref:`zoomC table<zoomc_schema>` for more
                details about tiles.
            ztype: The component image layer from the image. If left empty,
                it will return all component layers.
            parallel_level: resolution level at which to submit queries in
                parallel, the default is >7.
            force_parallel: If set to ``True`` this will force all queries
                greater than 3 to be submitted in parallel.
            **kwargs: keyword arguments for :meth:`~.SciBase.query`.

        .. seealso::

            For details on implementation see :meth:`.AstroSample.load_image`
            and :meth:`~.ImageBase.query_and_stitch_image`. For details
            regarding ``kwargs`` see :meth:`~.SciBase.query`.
        """
        #
        self._set_bb_xy(x, y, coords_type)
        #
        if self.resolution.level > 3:
            return self.query(
                self._build_image_slice_queries(parallel_level, force_parallel),
                **kwargs,
            )
        #
        #
        return self.query(
            self._build_image_query(
                (self.bb[IMGCONST.XMIN_TILES], self.bb[IMGCONST.XMAX_TILES]),
                (self.bb[IMGCONST.YMIN_TILES], self.bb[IMGCONST.YMAX_TILES]),
                ztype,
            ),
            **kwargs,
        )

    @dask.delayed
    def __hex_to_image(self, x: str, image_dtype=IMGCONST.DTYPE):
        """
        Convert image hex string to an image.

        Arg:
            x: The hex string to convert to an image.

        """
        return cv2.imdecode(
            numpy.frombuffer(bytes.fromhex(x[2:]), dtype=image_dtype),
            cv2.IMREAD_UNCHANGED,
        )

    def __empty_image(self, tile_size):
        return da.zeros(
            (
                (
                    self.bb[IMGCONST.YMAX_TILES]
                    - self.bb[IMGCONST.YMIN_TILES]
                    + 1
                )
                * tile_size,
                (
                    self.bb[IMGCONST.XMAX_TILES]
                    - self.bb[IMGCONST.XMIN_TILES]
                    + 1
                )
                * tile_size,
            ),
            dtype=numpy.uint8,
        )

    def __xy_range(self, x, y, tile_size):
        y_range = slice(
            (y - self.bb[IMGCONST.YMIN_TILES]) * tile_size,
            (y - self.bb[IMGCONST.YMIN_TILES] + 1) * tile_size,
        )
        x_range = slice(
            (x - self.bb[IMGCONST.XMIN_TILES]) * tile_size,
            (x - self.bb[IMGCONST.XMIN_TILES] + 1) * tile_size,
        )
        return x_range, y_range

    def _stitch_tiles(self, arrays):
        #
        layers = sorted(arrays.keys())
        stacked_array = da.stack(
            [arrays[layer] for layer in layers], axis=0
        )  # .rechunk((1, 256, 256))
        #
        tile_edges = self._get_fractional_tile_edges()
        #
        if any(slice(None) != edge for edge in tile_edges):
            return stacked_array[:, tile_edges[0], tile_edges[1]]
        #
        return stacked_array

    def _df_to_image(self, df: DataFrame, tile_size: Optional[int] = 256):
        #
        if not isinstance(df, DataFrame) or len(df) == 0:
            raise InvalidImageDataFrameError(
                self.database, self.sampleid, self.resolution.level
            )
        #
        arrays = {}
        # Group the DataFrame by layer
        grouped_df = df.groupby(df.iloc[:, 0])

        for layer, group in grouped_df:
            arrays[layer] = self.__empty_image(tile_size)

            for tile in group.itertuples(index=False):
                _, x, y, img_data = tile
                x_range, y_range = self.__xy_range(x, y, tile_size)
                arrays[layer][y_range, x_range] = da.from_delayed(
                    self.__hex_to_image(img_data),
                    shape=(tile_size, tile_size),
                    dtype=numpy.uint8,
                )
        #
        return self._stitch_tiles(arrays)

    def _list_to_image(self, df, tile_size=256):
        #
        arrays = {}
        for layer in set(tile[0] for tile in df):
            arrays[layer] = self.__empty_image(tile_size)
        #
        for tile in df:
            layer, x, y, img_data = tile
            x_range, y_range = self.__xy_range(x, y, tile_size)
            arrays[layer][y_range, x_range] = da.from_delayed(
                self.__hex_to_image(img_data),
                shape=(tile_size, tile_size),
                dtype=numpy.uint8,
            )
        #
        return self._stitch_tiles(arrays)

    def query_and_stitch_image(self, *args, resolution=None, **kwargs):
        """
        Query an image from the database, stitch it, and return it.

        Args:
            *args:: Positional arguments that will be passed to
                :meth:`~.ImageBase.query_image`.
            resolution: resolution to set for the image.
            **kwargs: Keyword arguments that will be passed to
                :meth:`~.ImageBase.query_image`.

        .. seealso::

            For details on ``kwargs`` see :meth:`~.ImageBase.query_image`
            and :meth:`~.SciBase.query`. For details on implementation
            see :meth:`.AstroSample.load_image`.
        """
        #
        if resolution is not None:
            self.resolution = resolution
        #
        return self._df_to_image(
            self.query_image(*args, output_format="pandas_concat", **kwargs)
        )
