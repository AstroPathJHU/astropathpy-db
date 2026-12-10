"""Lazy loading of a sample's multiscale image pyramid from the database."""

import math
from typing import ClassVar

import cv2
import dask.array as da
import numpy as np
import xarray as xr
from dask import delayed
from pandas import DataFrame
from sidus.shared._constants import SpatialDataCONST
from spatialdata.models import Image2DModel
from spatialdata.transformations._utils import compute_coordinates
from spatialdata.transformations.transformations import Identity, Scale, Sequence

from astropathdb.db_io.dbconnect import AstroDB
from astropathdb.logging.exceptions import SampleImageNotFoundError
from astropathdb.shared._constants import APDBTCONST, IMGCONST


class SampleBaseImage:
    """Helper class for the lazy image loading.

    Functionality is driven through
    :meth:`~.SampleBaseImage.build_multiscale_datatree_image` which
    returns a multiscale datatree image that can be directly added
    to a :class:`~spatialdata.SpatialData` object.

    Args:
        astrodb: The :class:`.AstroDB` to use as the query engine. The image is read from
            its :attr:`~.AstroDB.database` at construction; every query names that database
            before ``dbo`` and runs in its context, so the lazily read tiles stay in it
            after the database of ``astrodb`` changes.
        sampleid: The ``sampleid`` of the image.
    """

    DB_LEVELS: ClassVar[int] = 9

    def __init__(self, astrodb: AstroDB, sampleid: int | str) -> None:
        self.__astrodb = astrodb
        self.__sampleid = sampleid
        self.__database = astrodb.database
        self.__zoomc = f"{self.__database}.{APDBTCONST.DBO}.{APDBTCONST.ZOOMC}"

    @staticmethod
    def __hex_to_image(x: str) -> np.ndarray:
        """Decode a tile's ``0x``-prefixed hex string from the database into an image."""
        return cv2.imdecode(
            np.frombuffer(bytes.fromhex(x[2:]), dtype=np.uint8), cv2.IMREAD_UNCHANGED
        )

    def __tile_indices(self, tile: np.ndarray, i: int, j: int) -> tuple[int, int, int, int]:
        """Get the (y start, y end, x start, x end) slice of the chunk a tile fills.

        Args:
            tile: The tile, trimmed to the chunk.
            i: The row index of the tile.
            j: The column index of the tile.
        """
        i_start = i * IMGCONST.N_PIXELS_IN_TILE
        i_edge = i_start + tile.shape[0]
        j_start = j * IMGCONST.N_PIXELS_IN_TILE
        j_edge = j_start + tile.shape[1]
        #
        return i_start, i_edge, j_start, j_edge

    def __subset_tile(self, tile: np.ndarray, chunk_size: tuple, i: int, j: int) -> np.ndarray:
        """Trim the tile to the part that falls inside the chunk.

        Args:
            tile: The tile to trim.
            chunk_size: The (y, x) size of the chunk.
            i: The row index of the tile in the chunk.
            j: The column index of the tile in the chunk.
        """
        return tile[
            : chunk_size[0] - i * IMGCONST.N_PIXELS_IN_TILE,
            : chunk_size[1] - j * IMGCONST.N_PIXELS_IN_TILE,
        ]

    def __organize_chunk(
        self,
        img_dict: dict,
        starts: tuple,
        chunk_size: tuple,
        num_tiles: tuple,
        z_range: list,
    ) -> np.ndarray:
        """Organize the image chunk from the query into a usable (z,y,x) image.

        Args:
            img_dict: A dictionary mapping of the query with keys (x,y,z) and
                values holding the image query results
            starts: Starting tile positions for the mapping.
            chunk_size: The actual chunk sizes in y and x directions
            num_tiles: The number of tiles in the query, used to get edges
            z_range: The z range of the tiles

        Returns:
            A numpy array the size of the input chunk
        """
        chunk = np.zeros((len(z_range), chunk_size[0], chunk_size[1]), dtype=np.uint8)
        #
        for z_idx, z in enumerate(z_range):
            for i, y_offset in enumerate(range(starts[0], starts[0] + num_tiles[0])):
                for j, x_offset in enumerate(range(starts[1], starts[1] + num_tiles[1])):
                    if (x_offset, y_offset, z) in img_dict:
                        tile = self.__hex_to_image(img_dict[(x_offset, y_offset, z)])
                        tile = self.__subset_tile(tile, chunk_size, i, j)
                        indices = self.__tile_indices(tile, i, j)
                        chunk[z_idx, indices[0] : indices[1], indices[2] : indices[3]] = tile
        return chunk

    @staticmethod
    def __preprocess_img_result(q_result: DataFrame) -> dict[tuple[int, int, int], str]:
        """Pre-process the query result into a dictionary for faster access.

        Create a dictionary to store (x, y, z) -> img for fast access
        """
        return {
            (row[APDBTCONST.X], row[APDBTCONST.Y], row[APDBTCONST.ZTYPE]): row[APDBTCONST.IMG]
            for _, row in q_result.iterrows()
        }

    def __query_img(
        self, start_positions: tuple, end_positions: tuple, level: int
    ) -> dict[tuple[int, int, int], str]:
        """Query the tiles of one level between inclusive (y, x) start and end tile indices."""
        sql = """
            SELECT {X}, {Y}, {ZTYPE}, {IMG}
            FROM {ZOOMC}
            WHERE {X} BETWEEN {start_x} AND {end_x}
            AND {Y} BETWEEN {start_y} AND {end_y}
            AND {LEVEL} = {level}
            AND {SAMPLEID} = {sample}
        """
        sql = sql.format(
            X=APDBTCONST.X,
            Y=APDBTCONST.Y,
            ZTYPE=APDBTCONST.ZTYPE,
            IMG=APDBTCONST.IMG,
            ZOOMC=self.__zoomc,
            start_x=start_positions[1],
            end_x=end_positions[1],
            start_y=start_positions[0],
            end_y=end_positions[0],
            LEVEL=APDBTCONST.LEVEL,
            SAMPLEID=APDBTCONST.SAMPLEID,
            sample=self.__sampleid,
            level=level,
        )
        return self.__preprocess_img_result(self.__astrodb.query(sql, db=self.__database))

    def __retrieve_chunk(
        self, level: int, start_positions: tuple, chunk_size: tuple, z_range: list
    ) -> np.ndarray:
        """Read one chunk of ``chunk_size`` (y, x) pixels from its first (y, x) tile."""
        num_tiles = (
            math.ceil(chunk_size[0] / IMGCONST.N_PIXELS_IN_TILE),
            math.ceil(chunk_size[1] / IMGCONST.N_PIXELS_IN_TILE),
        )
        #
        edges = [start_positions[0] + num_tiles[0] - 1, start_positions[1] + num_tiles[1] - 1]
        img_dict = self.__query_img(start_positions, edges, level)
        #
        return self.__organize_chunk(img_dict, start_positions, chunk_size, num_tiles, z_range)

    def _create_dask_img(self, shape: tuple[int, int], level: int, z_range: list) -> da.Array:
        """Lay lazily read chunks over one level of ``shape`` (y, x) pixels."""
        chunks = []
        for y in range(0, shape[0], IMGCONST.CHUNK_SIZE):
            row = []
            for x in range(0, shape[1], IMGCONST.CHUNK_SIZE):
                size = (
                    min(IMGCONST.CHUNK_SIZE, shape[0] - y),
                    min(IMGCONST.CHUNK_SIZE, shape[1] - x),
                )
                first_tile = (y // IMGCONST.N_PIXELS_IN_TILE, x // IMGCONST.N_PIXELS_IN_TILE)
                chunk = delayed(self.__retrieve_chunk)(level, first_tile, size, z_range)
                row.append(da.from_delayed(chunk, shape=(len(z_range), *size), dtype=np.uint8))
            chunks.append(row)
        #
        return da.block(chunks)

    def _add_scale(self, max_tiles: tuple[int, int], level: int, z_range: list) -> xr.Dataset:
        """Build one level of the pyramid as a lazy image.

        Args:
            max_tiles: The largest (y, x) tile index at full resolution.
            level: The database level, where :attr:`~.SampleBaseImage.DB_LEVELS` is full
                resolution and each level below it halves the resolution.
            z_range: The ``ztype`` layers in channel order.
        """
        factor = 2 ** (SampleBaseImage.DB_LEVELS - level)
        #
        transform = Identity()
        if factor > 1:
            scaling = Scale([float(factor)] * 2, axes=(APDBTCONST.X, APDBTCONST.Y))
            transform = Sequence([scaling, Identity()])
        #
        # a level keeps its last partial pixel, as the database's coarsest tiles do
        shape = tuple(
            math.ceil((n + 1) * IMGCONST.N_PIXELS_IN_TILE / factor) for n in max_tiles
        )
        dd = Image2DModel.parse(
            self._create_dask_img(shape, level, z_range),
            dims=("c", APDBTCONST.Y, APDBTCONST.X),
            transformations={SpatialDataCONST.GLOBAL_CS: transform},
        )
        #
        return dd.to_dataset(name="image", promote_attrs=True)

    def _get_sample_img_dims(self) -> list[DataFrame]:
        """Get the sample's largest tile indices and its ``ztype`` layers.

        Returns:
            A dataframe with the largest ``max_x`` and ``max_y`` tile indices, and a
            dataframe with a ``ztype`` column of the distinct layers.
        """
        sql = """
            SELECT max({X}) AS max_x, max({Y}) AS max_y
            FROM {ZOOMC}
            WHERE {SAMPLEID} = {sample}
            GROUP BY {SAMPLEID};
            SELECT DISTINCT {ZTYPE}
            FROM {ZOOMC}
            WHERE {SAMPLEID} = {sample}
        """
        sql = sql.format(
            X=APDBTCONST.X,
            Y=APDBTCONST.Y,
            ZTYPE=APDBTCONST.ZTYPE,
            ZOOMC=self.__zoomc,
            SAMPLEID=APDBTCONST.SAMPLEID,
            sample=self.__sampleid,
        )
        dims = self.__astrodb.query(sql, db=self.__database)
        #
        # the query keeps only non-empty result sets, so a sample without tiles returns none
        if not dims:
            raise SampleImageNotFoundError(
                self.__zoomc, database=self.__database, sampleid=self.__sampleid
            )
        return dims

    def build_multiscale_datatree_image(
        self, tile_dims: list[DataFrame] | None = None
    ) -> xr.DataTree:
        """Build a multiscale dask datatree image for a sample's image pyramid.

        The scales are from 0 (highest resolution) to 9 (lowest resolution)
        and named 'scaleX', with X indicating the resolution (ex. ``scale0``).
        Each scale spans the sample's own tile rows and columns.

        Note:
            The scale is reversed from what is in the database where the
            scales are 9 to 0 (highest to lowest resolution).

            Channel ``i`` holds the ``i``-th smallest ``ztype`` of the sample, so channels
            map to ``ztype`` values by position. A sample missing a ``ztype`` shifts the
            channel of every later layer.

        Args:
            tile_dims: The sample's largest tile indices, as a dataframe with ``max_x`` and
                ``max_y`` columns, and its ``ztype`` layers in any order, as a dataframe
                with a ``ztype`` column. Defaults to ``None``, which reads both from the
                database.

        Returns:
            A multiscale image in DataTree format where the image itself is a
            Dask object which queries the regions when requested.
        """
        if tile_dims is None:
            tile_dims = self._get_sample_img_dims()
        dims, layers = tile_dims
        max_tiles = (int(dims["max_y"].iloc[0]), int(dims["max_x"].iloc[0]))
        # the server returns the distinct layers in no fixed order
        z_layers = sorted(layers[APDBTCONST.ZTYPE])
        #
        data_objects = {}
        for level in range(SampleBaseImage.DB_LEVELS, -1, -1):
            scale_key_num = SampleBaseImage.DB_LEVELS - level
            data_objects[f"scale{scale_key_num}"] = self._add_scale(max_tiles, level, z_layers)
        return compute_coordinates(xr.DataTree.from_dict(data_objects))
