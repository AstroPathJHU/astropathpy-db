"""Utilities for querying parts of the database related to samples."""

import math
from collections.abc import Mapping
from copy import deepcopy
from dataclasses import InitVar, dataclass, field
from pathlib import Path
from typing import Any, ClassVar

import cv2
import dask.array as da
import numpy as np
import xarray as xr
from dask import delayed
from pandas import DataFrame, concat
from sidus.shared._constants import MODALITYCONST, SIDUSCONST, SpatialDataCONST
from sidus.utils.sdata_utils import sidus_element_label
from spatialdata import SpatialData
from spatialdata.models import Image2DModel
from spatialdata.transformations._utils import compute_coordinates
from spatialdata.transformations.transformations import Identity, Scale, Sequence

from astropathdb.db_io.build_astrodb import AstroDB
from astropathdb.db_io.dbconnect import canonical_database_name
from astropathdb.logging import astropathdb_logger
from astropathdb.logging.exceptions import SampleImageNotFoundError
from astropathdb.shared._constants import APDBTCONST, APDCONST, IMGCONST


def _validate_sampleids(sampleid: str | int | list[str | int]) -> list[int]:
    """Validate sampleid input to be a list of integers or strings."""
    if isinstance(sampleid, (int, str)):
        sampleid = [sampleid]
    elif not isinstance(sampleid, list):
        msg = "sampleid must be integers, strings, or a list of integers and/or strings."
        raise TypeError(msg)
    #
    return [int(sample) for sample in sampleid]


@dataclass(init=False)
class SamplesToLoad:
    """A dataclass that can be used to determine which samples to load.

    Loads samples based on input kwargs and sampleids passed to the constructor.

    Args:
        sdata: The spatial data object.
        sampleids: A list of sample IDs to load.
        element_id: The element ID to query.
        input_kwargs: A dictionary of input kwargs for the element query.
    """

    sdata: InitVar[SpatialData]
    input_kwargs: InitVar[bool | str | Mapping[str, Any]]
    #
    sampleids: str | int | list[str | int]
    element_id: str
    __input_kwargs: Mapping[str, Any] = field(init=False, default_factory=dict)

    def __init__(
        self,
        sdata: SpatialData,
        sampleids: str | int | list[str | int],
        element_id: str,
        input_kwargs: str | Mapping[str, Any],
    ) -> None:

        self.sampleids = []
        self.element_id = element_id
        self.input_kwargs = input_kwargs
        #
        if not input_kwargs:
            return
        #
        sampleids = _validate_sampleids(sampleids)
        if element_id == SIDUSCONST.CELLS_TABLE:
            element_id = MODALITYCONST.MIF_DATATYPE
        #
        for sampleid in sampleids:
            _lbl = sidus_element_label(sampleid, element_id, sample_label=True)
            if _lbl not in sdata:
                self.sampleids.append(sampleid)
            elif isinstance(input_kwargs, dict) or input_kwargs == "reload":
                del sdata[_lbl]
                self.sampleids.append(sampleid)

    @property
    def has_samples(self) -> bool:
        """Check if there are samples to load."""
        return len(self.sampleids) > 0

    @property
    def input_kwargs(self) -> Mapping[str, Any]:
        """Holds the input kwargs for the element query.

        If the input_kwargs is a bool or str, it will be converted to an
        empty dict. If it is a Mapping, it will be returned as a dict.
        If it is not one of these types, a TypeError will be raised.
        """
        return self.__input_kwargs

    @input_kwargs.setter
    def input_kwargs(self, input_kwargs: bool | str | Mapping[str, Any]) -> None:
        if isinstance(input_kwargs, (str, bool)):
            self.__input_kwargs = {}
        elif isinstance(input_kwargs, Mapping):
            self.__input_kwargs = dict(input_kwargs)
        else:
            msg = "input_kwargs must be a bool, str, or dict"
            raise TypeError(msg)

    @property
    def results_key(self) -> str:
        """Returns the results key for the element query."""
        if self.element_id == SIDUSCONST.IMAGES:
            return ["ztype", "max_x"]
        if self.element_id != SIDUSCONST.ANNOTATIONS:
            return ["max_cellid"]
        return ["max_cellid", "ztype", "max_x"]


class BasicSampleQueries:
    """Basic queries for samples in the AstroPath databases."""

    def __init__(self, astrodb: AstroDB, sampleid: str | int | list[str | int]) -> None:
        self.astrodb = astrodb
        self.__samples = _validate_sampleids(sampleid)

    @property
    def samples(self) -> str | int | list[int]:
        """Returns the sampleids to query.

        If the element is 'cells', it returns the sampleids for all cell
        elements; otherwise it returns the sampleids for the specified element.
        """
        if isinstance(self.__samples, list) and len(self.__samples) == 1:
            return int(self.__samples[0])
        return self.__samples

    @property
    def cell_range_query(self) -> list:
        """Returns a list of one query for the max and min cellid in a sample.

        Note:
            Returns the strings for the query not the results.
        """
        #
        return [
            self.astrodb
            .select(
                APDBTCONST.SAMPLEID,
                "max(cellid) as max_cellid",
                "min(cellid) as min_cellid",
                table_name=APDBTCONST.CELLZINDEX,
            )
            .sampleid_filter(self.samples)
            .group_by(APDBTCONST.SAMPLEID)
        ]

    @property
    def image_dims_query(self) -> list:
        """Returns a list of two queries for the image dimensions for a sample.

        The first query is for the unique (x, y, level) combinations, the
        second is for the unique ztype layers.

        Note:
            Returns the strings for the queries not the results.
        """
        #
        return [
            self.astrodb
            .select(
                APDBTCONST.SAMPLEID,
                f"max({APDBTCONST.X}) as max_x",
                f"max({APDBTCONST.Y}) as max_y",
                table_name=APDBTCONST.ZOOMC,
            )
            .sampleid_filter(self.samples)
            .group_by(APDBTCONST.SAMPLEID),
            self.astrodb.select(
                APDBTCONST.ZTYPE,
                table_name=APDBTCONST.ZOOMC,
            ).distinct(),
        ]

    def _sample_cell_range(self, cell_ranges: DataFrame, sample: int) -> tuple[int, int]:
        """Get the min and max cellid for the sample.

        Args:
            cell_ranges: A DataFrame with the min and max cellid for a
                sample.
            sample: The sample for which to get the cell range.

        Returns:
            A tuple with the min and max cellid for the sample.
        """
        min_cellid = cell_ranges.loc[cell_ranges["sampleid"] == sample, "min_cellid"].values[0]
        max_cellid = cell_ranges.loc[cell_ranges["sampleid"] == sample, "max_cellid"].values[0]
        return min_cellid, max_cellid

    def query_by_cell_ranges(
        self,
        base_query: str,
        min_cellid: int | None = None,
        max_cellid: int | None = None,
        cell_ranges: DataFrame = None,
        sample: int | None = None,
        *,
        is_and: bool = True,
    ) -> list:
        """Parse the cell boundaries queries into 20 separate queries for speed.

        The cell boundaries take longer to query. To improve the speed
        we parse the cell boundaries into 20 queries based on the cellid range
        for the sample and pass those in parallel.
        """
        if None in (min_cellid, max_cellid) and cell_ranges is None:
            cell_ranges = self.astrodb.query(self.cell_range_query)
        #
        qd = []
        #
        if None in (min_cellid, max_cellid) and sample is None:
            for sampleid in self.samples:
                qd += self.query_by_cell_ranges(
                    base_query,
                    cell_ranges=cell_ranges,
                    sample=sampleid,
                    is_and=is_and,
                )
            return qd
        #
        if None in (min_cellid, max_cellid):
            min_cellid, max_cellid = self._sample_cell_range(cell_ranges, sample)
        #
        sql = self.astrodb.print_sql(base_query, as_string=True)
        clause = "and" if is_and else "where"
        #
        step_size = max(math.ceil((max_cellid - min_cellid) / 10), 125000)
        cell_ranges = range(min_cellid, max_cellid + step_size, step_size)
        #
        for idxs, crange in enumerate(cell_ranges[:-1]):
            m = max_cellid if idxs == len(cell_ranges) - 2 else cell_ranges[idxs + 1] - 1
            qd.append(sql + f" {clause} cellid >= {crange} and cellid <={m}")
        return qd

    def _check_slideids_input(self, slideids: list | DataFrame) -> None:
        if slideids is None:
            return
        if not isinstance(slideids, (list, DataFrame)):
            msg = (
                "slideids must be a list or a DataFrame with columns 'sampleid' and 'slideid'."
            )
            raise TypeError(msg)
        if isinstance(slideids, DataFrame) and not set("sampleid", "slideid").issubset(
            slideids.columns
        ):
            msg = "DataFrame must contain 'sampleid' and 'slideid' columns."
            raise ValueError(msg)

    def _lookup_slideid(self, slideids: list | DataFrame, sample: int, idx: int) -> int:
        #
        if isinstance(slideids, list):
            return slideids[idx]
        if isinstance(slideids, DataFrame):
            return slideids.loc[slideids["sampleid"] == sample, "slideid"].values[0]
        return sample

    def _write_cells_parquet(
        self, directory: str, slideid: int, file_spec: str, df: DataFrame
    ) -> None:
        """Write the DataFrame to a parquet file in the specified directory.

        Args:
            directory: The directory to save the parquet file.
            slideid: The slide ID.
            file_spec: The file specification for the parquet file.
            df: The DataFrame to save.
        """
        df = df.sort_values(["cellid"]).reset_index(drop=True)
        sample_path = Path(directory) / str(slideid) / "wsi"
        astropathdb_logger.info(
            "query complete; writing output to %s/%s.parquet",
            str(sample_path),
            file_spec,
        )
        sample_path.mkdir(parents=True, exist_ok=True)
        df.to_parquet(sample_path / f"{file_spec}.parquet", index=False)

    def create_cells_parquet(
        self,
        directory: str,
        slideids: list | DataFrame = None,
        base_query: str = "SELECT * FROM CELLTAG",
        *,
        is_and: bool = False,
        file_spec: str = "cells",
    ) -> None:
        """Create parquet files for the cells in the samples.

        Args:
            directory: The directory to save the parquet files.
                Each sample will be saved in a subdirectory under
                "slide ID / wsi".
            slideids: A list of slide IDs to use for the samples.
                If None, the sample name will be used as the slide ID.
            base_query: The base query to use for the cells.
            is_and: Whether to use 'and' or 'where' in the query.
            file_spec: The file specification to use for the parquet files.
                Defaults to 'cells' (i.e. creates 'cells.parquet').
        """
        cell_ranges = self.astrodb.query(self.cell_range_query)
        #
        self._check_slideids_input(slideids)
        #
        for idx, sample in enumerate(self.samples):
            #
            astropathdb_logger.info("STARTED sample %d of %d", idx + 1, len(self.samples))
            slideid = self._lookup_slideid(slideids, sample, idx)
            #
            astropathdb_logger.info(
                "querying cells for sample %s with slideid %s", sample, slideid
            )
            #
            min_cellid, max_cellid = self._sample_cell_range(cell_ranges, sample)
            astropathdb_logger.info("cellid range: %d - %d", min_cellid, max_cellid)
            #
            queries = self.query_by_cell_ranges(
                base_query=base_query,
                min_cellid=min_cellid,
                max_cellid=max_cellid,
                sample=sample,
                is_and=is_and,
            )
            #
            self._write_cells_parquet(
                directory=directory,
                slideid=slideid,
                file_spec=file_spec,
                df=concat(self.astrodb.query(queries)),
            )
            #
            astropathdb_logger.info("FINISHED sample %d of %d", idx + 1, len(self.samples))

    def create_cells_geoms_parquet(
        self,
        directory: str,
        slideids: list | DataFrame = None,
        btype: int = 0,
    ) -> None:
        """Create parquet files for the cells geometries in the samples.

        Args:
            directory: The directory to save the parquet files.
                Each sample will be saved in a subdirectory under
                "slide ID / wsi".
            slideids: A list of slide IDs to use for the samples.
                If None, the sample name will be used as the slide ID.
            btype: The boundary type to use for the cells. 0 for boundaries,
                1 for nuclei. Defaults to 0.
        """
        btype_str = "boundaries" if btype == 0 else "nuclei"
        #
        base_query = """
            SELECT cellid, hpfid, tileindex, geom
            FROM CELLGEOM
            WHERE btype = {btype}
        """
        base_query = base_query.format(btype=btype)
        #
        self.create_cells_parquet(
            directory=directory,
            slideids=slideids,
            base_query=base_query,
            is_and=True,
            file_spec=f"cells_{btype_str}",
        )

    def create_cells_positions_parquet(
        self, directory: str, slideids: list | DataFrame = None
    ) -> None:
        """Create parquet files for the cells positions in the samples.

        Args:
            directory: The directory to save the parquet files.
                Each sample will be saved in a subdirectory under
                "slide ID / wsi".
            slideids: A list of slide IDs to use for the samples.
                If None, the sample name will be used as the slide ID.
        """
        #
        base_query = """
            SELECT cellid, hpfid, tileindex, pos
            FROM CELLPOS
        """
        #
        self.create_cells_parquet(
            directory=directory,
            slideids=slideids,
            base_query=base_query,
            file_spec="cells_positions",
        )


def create_cells_parquet(
    astrodb: AstroDB,
    samples: str | int | list[str | int],
    directory: str,
    slideids: list | DataFrame = None,
    base_query: str = "SELECT * FROM CELLTAG",
    *,
    is_and: bool = False,
) -> None:
    """Create parquet files for the cells in the samples.

    Args:
        astrodb: The AstroDB instance to use for the query.
        samples: A list of sample IDs to use for the query.
        directory: The directory to save the parquet files.
            Each sample will be saved in a subdirectory under
            "slide ID / wsi".
        slideids: A list of slide IDs to use for the samples.
            If None, the sample name will be used as the slide ID.
        base_query: The base query to use for the cells.
        is_and: Whether to use 'and' or 'where' in the query.
    """
    BasicSampleQueries(astrodb, samples).create_cells_parquet(
        directory, slideids, base_query, is_and=is_and
    )


def create_cells_boundaries_parquet(
    astrodb: AstroDB,
    samples: str | int | list[str, int],
    directory: str,
    slideids: list | DataFrame = None,
) -> None:
    """Create parquet files for the cells boundaries in the samples.

    Args:
        astrodb: The AstroDB instance to use for the query.
        samples: A list of sample IDs to use for the query.
        directory: The directory to save the parquet files.
            Each sample will be saved in a subdirectory under
            "slide ID / wsi".
        slideids: A list of slide IDs to use for the samples.
            If None, the sample name will be used as the slide ID.
    """
    BasicSampleQueries(astrodb, samples).create_cells_geoms_parquet(
        directory, slideids, btype=0
    )


def create_cells_nuclei_parquet(
    astrodb: AstroDB,
    samples: str | int | list[str, int],
    directory: str,
    slideids: list | DataFrame = None,
) -> None:
    """Create parquet files for the cells nuclei in the samples.

    Args:
        astrodb: The AstroDB instance to use for the query.
        samples: A list of sample IDs to use for the query.
        directory: The directory to save the parquet files.
            Each sample will be saved in a subdirectory under
            "slide ID / wsi".
        slideids: A list of slide IDs to use for the samples.
            If None, the sample name will be used as the slide ID.
    """
    BasicSampleQueries(astrodb, samples).create_cells_geoms_parquet(
        directory, slideids, btype=1
    )


def create_cells_positions_parquet(
    astrodb: AstroDB,
    samples: str | int | list[str, int],
    directory: str,
    slideids: list | DataFrame = None,
) -> None:
    """Create parquet files for the cells positions in the samples.

    Args:
        astrodb: The AstroDB instance to use for the query.
        samples: A list of sample IDs to use for the query.
        directory: The directory to save the parquet files.
            Each sample will be saved in a subdirectory under
            "slide ID / wsi".
        slideids: A list of slide IDs to use for the samples.
            If None, the sample name will be used as the slide ID.
    """
    BasicSampleQueries(astrodb, samples).create_cells_positions_parquet(directory, slideids)


class StructuredQuery(BasicSampleQueries):
    """Create a structured query for elements."""

    def __init__(self, *args, input_kwargs: str, kind: str, **kwargs) -> None:
        """Initialize the StructuredQuery with a kind and input_kwargs.

        Args:
            *args: The positional arguments for the parent class.
            input_kwargs (str): The input arguments for the query.
            kind (str): The kind of query to create.
            **kwargs: The keyword arguments for the parent class.
        """
        super().__init__(*args, **kwargs)
        input_kwargs = self._validate_input_kwargs(input_kwargs=input_kwargs)
        self.kind = kind
        self.columns, self.keys, _input_kwargs = self._parse_input_kwargs(
            input_kwargs=input_kwargs
        )
        self.kwargs = self.astrodb.update_filter_dict(**_input_kwargs)

    def _validate_input_kwargs(self, *, input_kwargs: bool | str | Mapping[str, Any]) -> None:
        """Validates the input kwargs for the element query.

        If the input_kwargs is a bool or str, it will be converted to an empty
        dict. If it is a Mapping, it will be returned as a dict. If it is not
        one of these types, a TypeError will be raised.
        """
        if isinstance(input_kwargs, (str, bool)):
            return {}
        if isinstance(input_kwargs, Mapping):
            return dict(input_kwargs)
        msg = "input_kwargs must be a bool, str, or dict"
        raise TypeError(msg)

    def _parse_element_column_input(
        self, _input_kwargs: dict[str, Any]
    ) -> tuple[list, dict, dict]:
        #
        keys = {}
        # parse the columns argument if passed
        cols = _input_kwargs.pop("columns")
        #
        final_cols = []
        # update columns to include required element columns
        for item in APDCONST.REQUIRED_COLUMNS[self.kind]:
            #
            item_value = _input_kwargs.pop(item, None)
            #
            keys[item] = item_value
            #
            if isinstance(item_value, (list, tuple)):
                final_cols += list(item_value)
            elif item_value:
                final_cols.append(item_value)
        #
        final_cols += [cols] if isinstance(cols, str) else list(cols)
        final_cols = tuple(dict.fromkeys(final_cols))
        #
        return final_cols, keys, _input_kwargs

    def _parse_input_kwargs(self, *, input_kwargs: bool | str | Mapping[str, Any]) -> tuple:
        """Parse the input kwargs for the query."""
        default_arg_dict = deepcopy(APDCONST.ELEMENT_DEFAULTS[self.kind])
        _input_kwargs = {**default_arg_dict, **input_kwargs}
        #
        if self.kind == "cells_table":
            _input_kwargs.setdefault(
                "expression_ids", self.astrodb.cellmeta.expression_columns
            )
        #
        # get columns, label, and filters for query
        #
        return self._parse_element_column_input(_input_kwargs)

    @property
    def query_string(self) -> str:
        """Returns the query string for the element query."""
        cols = self.columns
        kwargs = deepcopy(self.kwargs)
        #
        if kwargs.get("sampleid") == "<self>":
            kwargs["sampleid"] = self.samples
        #
        return self.astrodb.load_query_init(*cols, **kwargs)


class SampleBaseImage:
    """Helper class for the lazy image loading.

    Functionality is driven through
    :meth:`~.SampleBaseImage.build_multiscale_datatree_image` which
    returns a multiscale datatree image that can be directly added
    to a :class:`~spatialdata.SpatialData` object.

    Args:
        astrodb: The :class:`.AstroDB` to use as the query engine.
        sampleid: The ``sampleid`` of the image.
        database: The database to read the image from, given in any letter case (see
            :func:`~.canonical_database_name`). Every query names it before ``dbo`` and runs
            in its context, so the tables read are that database's on its own server.
            Defaults to the database of ``astrodb``.
    """

    DB_LEVELS: ClassVar[int] = 9

    def __init__(
        self, astrodb: AstroDB, sampleid: int | str, database: str | None = None
    ) -> None:
        self.__astrodb = astrodb
        self.__sampleid = sampleid
        self.__database = (
            astrodb.database if database is None else canonical_database_name(database)
        )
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
