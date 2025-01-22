"""
basic sample class
"""

from collections.abc import Iterable
from typing import Optional, Union, Any

import cv2
import dask.array as da
from dask import delayed
from datatree import DataTree
import numpy
from spatialdata.models import Image2DModel
from spatialdata.transformations.transformations import Identity, Scale
from spatialdata.transformations._utils import compute_coordinates


from ..build_astrodb import AstroDB
from ...logging.astropathdb_logging import astropathdb_logger
from ...logging._log_constants import WARN
from ...shared._docs import _docstring
from ...shared._constants import IMGCONST, APDBTCONST


@_docstring.interpd
class SampleBase(AstroDB):
    """
    Class that holds sample level information.

    Args:
        %(AstroDB:args)s
        sampleid: The sampleid to use, see :ref:`samples_schema` for samples.
        **kwargs: Keyword arguments for :class:`.AstroDB` and :class:`.SciBase`.

    .. seealso::

        :class:`.AstroDB` and :class:`.SciBase`
    """

    def __init__(
        self,
        *args,
        sampleid: Optional[Union[int, str]] = 1,
        sampleids: Optional[Iterable[Any]] = None,
        **kwargs,
    ):
        super().__init__(*args, **kwargs)
        self.__sampleid = str(sampleid)
        if sampleids is None:
            sampleids = [sampleid]
        self.sampleids = sampleids
        self.__validate_sampleid = False

    def _database_setter(self, value):
        super()._database_setter(value)
        self.sampleid = 0

    @property
    def sampleid(self) -> str:
        """
        the sampleid to work with
        """
        return self.__sampleid

    @sampleid.setter
    def sampleid(self, value):
        self._sampleid_setter(value)

    def _sampleid_setter(self, value):
        """
        Sets the sampleid; uses a separate method to allow for child overrides.

        .. seealso::

            :meth:`~.SciBase._database_setter`
        """
        if not self._is_sampleid_in_database():
            astropathdb_logger.warning(
                WARN.SAMPLEID_NOT_IN_DATABASE, value, self.database
            )
        self.__sampleid = str(value)

    def _is_sampleid_in_database(self) -> bool:
        """
        Check if the :attr:`~.SampleBase.sampleid` is in the database.

        Primarily used when changing the :attr:`~.SampleBase.sampleid` of
        the class instance.
        """
        if not self.__validate_sampleid or len(
            self.metadata.samples[
                self.metadata.samples["sampleid"] == self.sampleid
            ]
        ):
            return True
        return False


class SampleBaseImage:
    """Helper class for the lazy image loading.

    Functionality is driven through
    :meth:`~.SampleBaseImage.build_multiscale_datatree_image` which
    returns a multiscale datatree image that can be directly added
    to a :class:`~spatialdata.SpatialData` object.

    Args:
        sampleid: A ``sampleid`` for the image.
        astrodb: The :class:`.AstroDB` to use as the query engine.
    """

    def __init__(self, sample: SampleBase):
        self.__sample = sample

    @staticmethod
    def __hex_to_image(x: str, image_dtype=IMGCONST.DTYPE):
        """
        Convert image hex string to an image.

        Args:
            x: The hex string to convert to an image.
            image_dtype: The data type of the input image
                (Defaults to ``int8``).
        """
        return cv2.imdecode(
            numpy.frombuffer(bytes.fromhex(x[2:]), dtype=image_dtype),
            cv2.IMREAD_UNCHANGED,
        )

    def __organize_chunk(
        self, img_dict, start_positions, chunk_size, num_tiles, z_range
    ):
        """
        Organize the image chunk from the query into a usable (z,y,x) image.

        Args:
            img_dict: A dictionary mapping of the query with keys (x,y,z) and
                values holding the image query results
            start_positions: Starting tile positions for the mapping.
            chunk_size: The actual chunk sizes in y and x directions
            num_tiles: The number of tiles in the query, used to get edges
            z_range: The z range of the tiles

        Returns:
            A numpy array the size of the input chunk
        """
        chunk = numpy.zeros(
            (len(z_range), chunk_size[0], chunk_size[1]), dtype=numpy.uint8
        )
        y_range = range(start_positions[0], start_positions[0] + num_tiles[0])
        x_range = range(start_positions[1], start_positions[1] + num_tiles[1])
        #
        for z_idx, z in enumerate(z_range):
            for i, y_offset in enumerate(y_range):
                for j, x_offset in enumerate(x_range):
                    img_key = (x_offset, y_offset, z)
                    if img_key in img_dict:
                        tile = self.__hex_to_image(img_dict[img_key])
                        chunk[
                            z_idx,
                            i
                            * IMGCONST.N_PIXELS_IN_TILE : (
                                i * IMGCONST.N_PIXELS_IN_TILE
                            )
                            + tile.shape[0],
                            j
                            * IMGCONST.N_PIXELS_IN_TILE : (
                                j * IMGCONST.N_PIXELS_IN_TILE
                            )
                            + tile.shape[1],
                        ] = tile
        return chunk

    @staticmethod
    def __preprocess_img_result(q_result):
        """
        Pre-process the query result into a dictionary for faster access.

        Create a dictionary to store (x, y, z) -> img for fast access
        """
        return {
            (row[APDBTCONST.X], row[APDBTCONST.Y], row[APDBTCONST.ZTYPE]): row[
                APDBTCONST.IMG
            ]
            for _, row in q_result.iterrows()
        }

    def __query_img(self, start_positions, end_positions, level):
        sql = f"""
            SELECT {APDBTCONST.X}, {APDBTCONST.Y}, {APDBTCONST.IMG},
                {APDBTCONST.ZTYPE}
            FROM {APDBTCONST.ZOOMC}
            WHERE {APDBTCONST.X} BETWEEN {start_positions[1]} AND
                {end_positions[1]}
            AND {APDBTCONST.Y} BETWEEN {start_positions[0]} AND
                {end_positions[0]}
            AND {APDBTCONST.LEVEL} = {level}
            AND {APDBTCONST.SAMPLEID} = {self.__sample.sampleid}
        """
        return self.__preprocess_img_result(self.__sample.query(sql))

    def __retrieve_chunk(self, level, start_positions, chunk_size, z_range):
        #
        num_tiles = (
            chunk_size[0] // IMGCONST.N_PIXELS_IN_TILE,
            chunk_size[1] // IMGCONST.N_PIXELS_IN_TILE,
        )
        #
        img_dict = self.__query_img(
            start_positions,
            [
                start_positions[0] + num_tiles[0] - 1,
                start_positions[1] + num_tiles[1] - 1,
            ],
            level,
        )
        #
        return self.__organize_chunk(
            img_dict, start_positions, chunk_size, num_tiles, z_range
        )

    @staticmethod
    def __find_chunk_size(idx, direction, level_bounds):
        _start = idx * IMGCONST.CHUNK_SIZE
        _end = min(
            _start + IMGCONST.CHUNK_SIZE,
            (level_bounds[direction] + 1) * IMGCONST.N_PIXELS_IN_TILE,
        )
        return _end - _start

    def _create_dask_img(self, shape, level, z_range):
        # ymin, xmin, ymax, xmax
        level_bounds = (
            shape.loc[shape[APDBTCONST.LEVEL] == level, APDBTCONST.Y].max(),
            shape.loc[shape[APDBTCONST.LEVEL] == level, APDBTCONST.X].max(),
        )
        #
        y_tiles = range(0, level_bounds[0] + 1, IMGCONST.TILES_PER_CHUNK)
        x_tiles = range(0, level_bounds[1] + 1, IMGCONST.TILES_PER_CHUNK)
        #
        chunks = [
            [
                da.from_delayed(
                    delayed(self.__retrieve_chunk)(
                        level,
                        (y, x),
                        (
                            self.__find_chunk_size(y_idx, 0, level_bounds),
                            self.__find_chunk_size(x_idx, 1, level_bounds),
                        ),
                        z_range,
                    ),
                    shape=(
                        len(z_range),
                        self.__find_chunk_size(y_idx, 0, level_bounds),
                        self.__find_chunk_size(x_idx, 1, level_bounds),
                    ),
                    dtype=numpy.uint8,
                )
                for x_idx, x in enumerate(x_tiles)
            ]
            for y_idx, y in enumerate(y_tiles)
        ]

        return da.block(chunks)

    def _add_scale(self, shape, level, z_range, dt):
        #
        _scale = IMGCONST.N_PIXELS_IN_TILE / pow(2, 17 - level)
        #
        dd = Image2DModel.parse(
            self._create_dask_img(shape, level, z_range),
            dims=("c", APDBTCONST.Y, APDBTCONST.X),
            scale={APDBTCONST.X: 1 / _scale, APDBTCONST.Y: 1 / _scale},
            transformations={
                f"scale{9-level}": Identity(),
                "scale0": Scale(
                    [1 / _scale, 1 / _scale], axes=(APDBTCONST.X, APDBTCONST.Y)
                ),
            },
        )
        # for updated datatree
        # return dd.to_dataset(name="image", promote_attrs=True)
        DataTree(name=f"scale{9-level}", parent=dt, data=dd)

    def _get_sample_img_dims(self):
        sql = f"""
            SELECT DISTINCT {APDBTCONST.X}, {APDBTCONST.Y}, {APDBTCONST.LEVEL}
            FROM {APDBTCONST.DBO}.{APDBTCONST.ZOOMC}
            WHERE {APDBTCONST.SAMPLEID} = {self.__sample.sampleid};
            SELECT DISTINCT {APDBTCONST.ZTYPE}
            FROM {APDBTCONST.DBO}.{APDBTCONST.ZOOMC}
            WHERE {APDBTCONST.SAMPLEID} = {self.__sample.sampleid}
        """
        #
        return self.__sample.query(sql)

    def build_multiscale_datatree_image(self, tile_dims=None):
        """
        Build a multiscale dask datatree image for a sample's image pyramid.

        The scales are from 0 (highest resolution) to 9 (lowest resolution)
        and named 'scaleX', with X indicating the resolution (ex. `scale0`).

        Note:
            The scale is reversed from what is in the database where the
            scales are 9 to 0 (highest to lowest resolution).

        Args:
            tile_dims: A list of two dataframes specifying the image dimensions
                for the sample. The dataframe should have columns x,y,level for
                distinct combinations. The second should have a single column
                ``ztype`` for the distinct image z layers (Defaults to
                ``None`` and will be automatically grabbed from the database).

        Returns:
            A multiscale image in DataTree format where the image itself is a
            Dask object which queries the regions when requested.
        """
        if tile_dims is None:
            tile_dims = self._get_sample_img_dims()
        dt = DataTree(name="multiscale")
        for level in range(9, -1, -1):
            self._add_scale(
                tile_dims[0], level, tile_dims[1][APDBTCONST.ZTYPE].unique(), dt
            )
        return compute_coordinates(dt)
        # for updated datatree
        # data_objects = {}
        # for level in range(9, 0, -1):
        #    data_objects[f"scale{9-level}"] = self._add_scale(
        #        tile_dims[0],
        #        level,
        #        tile_dims[1][APDBTCONST.ZTYPE].unique(),
        #    )

        # return compute_coordinates(DataTree.from_dict(data_objects))
