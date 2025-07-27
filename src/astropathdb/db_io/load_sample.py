"""
Methods to load AstroPath sample data into the ``spatialdata`` framework.
"""

from collections.abc import Mapping, Iterable
from copy import deepcopy
from dataclasses import dataclass, InitVar, field
import math
from typing import Union, Optional, Any
from types import MappingProxyType

import cv2
import dask.array as da
from dask import delayed
import numpy
from pandas import concat
from sidus.io import add_table_from_dataframe
from sidus.tools.sdata_utils import sidus_element_label
from sidus.shared._constants import (
    SIDUSCONST,
    MODALITYCONST,
    SpatialDataCONST as SDCONST,
)
from spatialdata import SpatialData
from spatialdata.models import Image2DModel, ShapesModel, PointsModel
from spatialdata.transformations.transformations import (
    Identity,
    Scale,
    Sequence,
)
from spatialdata.transformations._utils import compute_coordinates
from xarray import DataTree

from .build_astrodb import AstroDB
from ..shared._constants import APDCONST, IMGCONST, APDBTCONST, APDBREF

from ..shared._docs import _docstring
from ..logging import astropathdb_logger

CELL_ELEMENTS = [
    SIDUSCONST.CELLS_BOUNDARIES,
    SIDUSCONST.CELLS_POSITIONS,
    MODALITYCONST.MIF_DATATYPE,
]


class SampleBaseImage:
    """
    Helper class for the lazy image loading.

    Functionality is driven through
    :meth:`~.SampleBaseImage.build_multiscale_datatree_image` which
    returns a multiscale datatree image that can be directly added
    to a :class:`~spatialdata.SpatialData` object.

    Args:
        sampleid: A ``sampleid`` for the image.
        astrodb: The :class:`.AstroDB` to use as the query engine.
    """

    def __init__(self, astrodb, sampleid):
        self.__astrodb = astrodb
        self.__sampleid = sampleid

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
        #
        for z_idx, z in enumerate(z_range):
            for i, y_offset in enumerate(
                range(start_positions[0], start_positions[0] + num_tiles[0])
            ):
                for j, x_offset in enumerate(
                    range(start_positions[1], start_positions[1] + num_tiles[1])
                ):
                    img_key = (x_offset, y_offset, z)
                    if img_key in img_dict:
                        #
                        tile = self.__hex_to_image(img_dict[img_key])
                        #
                        i_edge = (i * IMGCONST.N_PIXELS_IN_TILE) + tile.shape[0]
                        j_edge = (j * IMGCONST.N_PIXELS_IN_TILE) + tile.shape[1]
                        #
                        if i_edge > chunk_size[0]:
                            i_tile_edge = (
                                chunk_size[0] - i * IMGCONST.N_PIXELS_IN_TILE
                            )
                            tile = tile[:i_tile_edge, :]
                        if j_edge > chunk_size[1]:
                            j_tile_edge = (
                                chunk_size[1] - j * IMGCONST.N_PIXELS_IN_TILE
                            )
                            tile = tile[:, :j_tile_edge]
                        chunk[
                            z_idx,
                            i * IMGCONST.N_PIXELS_IN_TILE : i_edge,
                            j * IMGCONST.N_PIXELS_IN_TILE : j_edge,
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
            SELECT {APDBTCONST.X}, {APDBTCONST.Y}, {APDBTCONST.ZTYPE},
                {APDBTCONST.IMG}
            FROM {APDBTCONST.ZOOMC}
            WHERE {APDBTCONST.X} BETWEEN {start_positions[1]} AND
                {end_positions[1]}
            AND {APDBTCONST.Y} BETWEEN {start_positions[0]} AND
                {end_positions[0]}
            AND {APDBTCONST.LEVEL} = {level}
            AND {APDBTCONST.SAMPLEID} = {self.__sampleid}
        """
        return self.__preprocess_img_result(self.__astrodb.query(sql))

    def __retrieve_chunk(self, level, start_positions, chunk_size, z_range):
        #
        num_tiles = (
            math.ceil(chunk_size[0] / IMGCONST.N_PIXELS_IN_TILE),
            math.ceil(chunk_size[1] / IMGCONST.N_PIXELS_IN_TILE),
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
    def __find_chunk_size(idx, max_shape):
        _start = idx * IMGCONST.CHUNK_SIZE
        _end = min(
            _start + IMGCONST.CHUNK_SIZE,
            max_shape,
        )
        return _end - _start

    def _create_dask_img(self, image_tiles, level, z_range, image_edge):
        # ymin, xmin, ymax, xmax
        #
        chunk_range = range(0, image_tiles, IMGCONST.TILES_PER_CHUNK)
        #
        chunks = [
            [
                da.from_delayed(
                    delayed(self.__retrieve_chunk)(
                        level,
                        (y, x),
                        (
                            self.__find_chunk_size(y_idx, image_edge),
                            self.__find_chunk_size(x_idx, image_edge),
                        ),
                        z_range,
                    ),
                    shape=(
                        len(z_range),
                        self.__find_chunk_size(y_idx, image_edge),
                        self.__find_chunk_size(x_idx, image_edge),
                    ),
                    dtype=numpy.uint8,
                )
                for x_idx, x in enumerate(chunk_range)
            ]
            for y_idx, y in enumerate(chunk_range)
        ]

        return da.block(chunks)

    def _add_scale(self, shape, level, z_range):
        #
        _scale = IMGCONST.N_PIXELS_IN_TILE / pow(2, 17 - level)
        #
        transform = Identity()
        if level == 9:
            transform = Identity()
        else:
            transform = Sequence(
                [
                    Scale(
                        [1 / _scale, 1 / _scale],
                        axes=(APDBTCONST.X, APDBTCONST.Y),
                    ),
                    Identity(),
                ]
            )
        #
        image_tiles = int(math.floor(shape * _scale) + 1)
        image_edge = int(((shape + 1) * IMGCONST.N_PIXELS_IN_TILE) * _scale)
        #
        dd = Image2DModel.parse(
            self._create_dask_img(image_tiles, level, z_range, image_edge),
            dims=("c", APDBTCONST.Y, APDBTCONST.X),
            scale={APDBTCONST.X: 1 / _scale, APDBTCONST.Y: 1 / _scale},
            transformations={SDCONST.GLOBAL_CS: transform},
        )
        #
        return dd.to_dataset(name="image", promote_attrs=True)

    def _get_sample_img_dims(self):
        sql = f"""
            SELECT max({APDBTCONST.X}), max({APDBTCONST.Y})
            FROM {APDBTCONST.DBO}.{APDBTCONST.ZOOMC}
            WHERE {APDBTCONST.SAMPLEID} = {self.__sampleid}
            GROUP BY {APDBTCONST.SAMPLEID};
            SELECT DISTINCT {APDBTCONST.ZTYPE}
            FROM {APDBTCONST.DBO}.{APDBTCONST.ZOOMC}
            WHERE {APDBTCONST.SAMPLEID} = {self.__sampleid}
        """
        #
        return self.__astrodb.query(sql)

    def build_multiscale_datatree_image(self, tile_dims=None):
        """
        Build a multiscale dask datatree image for a sample's image pyramid.

        The scales are from 0 (highest resolution) to 9 (lowest resolution)
        and named 'scaleX', with X indicating the resolution (ex. ``scale0``).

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

        #
        data_objects = {}
        for level in range(9, -1, -1):
            data_objects[f"scale{9-level}"] = self._add_scale(
                max(tile_dims[0].values[0]),
                level,
                tile_dims[1][APDBTCONST.ZTYPE],
            )

        return compute_coordinates(DataTree.from_dict(data_objects))


@dataclass(init=False)
class ElementQuery:
    """
    Holds parts of the element queries
    """

    astrodb: AstroDB
    sdata: InitVar[SpatialData]
    sampleids: Union[str, int, list[str, int]]
    element_id: InitVar[str]
    input_kwargs: InitVar[Union[bool, Mapping[str, Any]]]
    #
    columns: list[str] = field(default_factory=list)
    kwargs: dict[str, Any] = field(default_factory=dict)
    keys: Union[list[str], dict[str, Any]] = field(default_factory=list)
    results_key: str = "key"

    def __init__(
        self,
        astrodb: AstroDB,
        sdata: SpatialData,
        sampleids: Union[str, int, list[str, int]],
        element_id: str,
        input_kwargs: Union[bool, Mapping[str, Any]],
    ):
        #
        self.astrodb = astrodb
        self._parse_sampleids(sdata, sampleids, element_id, input_kwargs)
        #
        if input_kwargs and element_id == SIDUSCONST.IMAGES:
            self.keys = ["level", "ztype"]
            return
        #
        self._parse_element_input(element_id, input_kwargs)
        #
        if element_id == MODALITYCONST.MIF_DATATYPE:
            self.results_key = self.keys.get("coordinate_ids")[0]
        else:
            self.results_key = self.keys.get("geometry_id")

    def _parse_sampleids(self, sdata, sampleids, element_id, input_kwargs):
        #
        # element_keys = (
        #    list(sdata.images.keys())
        #    + list(sdata.shapes.keys())
        #    + list(sdata.tables.keys())
        # )
        #
        # if len(element_keys) == 0:
        #    self.sampleids = sampleids
        #    return
        #
        self.sampleids = []
        #
        for sampleid in sampleids:
            _lbl = sidus_element_label(sampleid, element_id, True)
            if _lbl not in sdata:
                self.sampleids.append(sampleid)
            elif isinstance(input_kwargs, dict) or input_kwargs == "reload":
                del sdata[_lbl]
                self.sampleids.append(sampleid)

    def _parse_element_column_input(self, element_id: str, _input_kwargs: dict):
        #
        keys = {}
        # parse the columns argument if passed
        cols = _input_kwargs.pop("columns")
        #
        if isinstance(cols, str):
            cols = tuple(cols)
        # update columns to include required element columns
        for item in APDCONST.REQUIRED_COLUMNS[element_id]:
            #
            if item == "expression_ids" and not _input_kwargs.get(item):
                item_value = self.astrodb.cellmeta.expression_columns
            else:
                item_value = _input_kwargs.pop(item, None)
            #
            keys[item] = item_value
            #
            if isinstance(item_value, list):
                cols += tuple(i for i in item_value if i not in cols)
            elif item_value and item_value not in cols:
                cols += (item_value,)
        #
        self.columns = cols
        self.keys = keys

    def _parse_element_input(
        self, element_id: str, _input_kwargs: Union[bool, dict]
    ):
        #
        _input_kwargs = (
            {} if isinstance(_input_kwargs, (str, bool)) else _input_kwargs
        )
        #
        default_arg_dict = deepcopy(APDCONST.ELEMENT_DEFAULTS[element_id])
        _input_kwargs = {**default_arg_dict, **_input_kwargs}
        #
        # get columns, label, and filters for query
        #
        self._parse_element_column_input(element_id, _input_kwargs)
        self.kwargs = self.astrodb.update_filter_dict(**_input_kwargs)


def _elem_to_key(results_keys):
    """
    A generator for a dictionary
    """
    for k, v in results_keys.items():
        yield k, v


@_docstring.interpd
class AstroSample(AstroDB):
    """Helper class loading samples into :class:`~spatialdata.SpatialData`.

    The class enables loading AstroPath image, cell, and annotation data into a
    :class:`~spatialdata.SpatialData` to seemlessly adopt the framework.

    Args:
        %(AstroDB:args)s
        sdata: A :class:`~spatialdata.SpatialData` object to load the
            data into.
        sampleid: A single or list of sampleids to load the data from.
        **kwargs: Keyword arguments for :class:`.AstroDB`,
            and :class:`.SciBase`.

    .. seealso::

        :func:`.load_astrosample` for details on the implementation.
    """

    def __init__(
        self,
        *args,
        sdata: SpatialData,
        sampleid: Union[int, str, Iterable[Any]],
        **kwargs,
    ):
        super().__init__(*args, **kwargs)
        self.__sdata = sdata
        self.__elements = {}
        self.cells_sampleids = []
        #
        sampleid = [sampleid] if isinstance(sampleid, (int, str)) else sampleid
        self.sampleids = [int(sample) for sample in sampleid]

    @classmethod
    def from_astrodb(
        cls,
        sdata: SpatialData,
        astrodb: AstroDB,
        sampleid: Union[int, str, Iterable[Any]],
    ):
        """
        Build an instance from a predefined :class:`.AstroDB`.

        Args:
            sdata: A :class:`~spatialdata.SpatialData` object to load the
                data into.
        """

        # pylint: disable=protected-access
        inst = cls(
            sampleid=sampleid,
            database=astrodb.database,
            db_connection=astrodb._casjobs_urllib3_pool,
            sdata=sdata,
        )
        #
        for key in astrodb.wsi_dbs_metadata.keys():
            if hasattr(astrodb, key):
                setattr(inst, key, getattr(astrodb, key))
        #
        inst.cellmeta = astrodb.cellmeta
        inst.metadata = astrodb.metadata
        inst.schema = astrodb.schema
        #
        return inst

    def _build_element_query(self, element_id, samples=None):
        #
        if samples is None:
            samples = self.__elements[element_id].sampleids
        if isinstance(samples, list):
            samples = int(samples[0]) if len(samples) == 1 else samples
        #
        cols = self.__elements[element_id].columns
        kwargs = deepcopy(self.__elements[element_id].kwargs)
        #
        if kwargs.get("sampleid") == "<self>":
            kwargs["sampleid"] = samples
        #
        return self.load_query_init(*cols, **kwargs)

    def _build_cells_query(
        self,
        min_cellid: int,
        max_cellid: int,
        sample: Union[str, int],
        element: str,
    ):
        """
        Parse the cell boundaries queries into 20 separate queries for speed.

        The cell boundaries take longer to query. To improve the speed
        we parse the cell boundaries into 20 queries based on the cellid range
        for the sample and pass those in parallel.
        """
        #
        sql = self.print_sql(
            self._build_element_query(element, sample), as_string=True
        )
        #
        step_size = max(math.ceil((max_cellid - min_cellid) / 10), 125000)
        cell_ranges = range(min_cellid, max_cellid + step_size, step_size)
        #
        qd = []
        for idxs, crange in enumerate(cell_ranges[:-1]):
            m = (
                max_cellid
                if idxs == len(cell_ranges) - 2
                else cell_ranges[idxs + 1] - 1
            )
            qd.append(sql + f" and cellid >= {crange} and cellid <={m}")
        return qd

    def _build_cells_queries(self, cell_bounds, sample):
        astropathdb_logger.debug("build cell queries started")
        #
        cell_queries = []
        parsed_results = {}
        results_keys = {}
        #
        min_cellid = cell_bounds.loc[
            cell_bounds["sampleid"] == sample, "min_cellid"
        ].values[0]
        max_cellid = cell_bounds.loc[
            cell_bounds["sampleid"] == sample, "max_cellid"
        ].values[0]
        #
        for cell_element in CELL_ELEMENTS:
            if (
                cell_element in self.__elements
                and sample in self.__elements[cell_element].sampleids
            ):
                #
                cell_queries += self._build_cells_query(
                    min_cellid, max_cellid, sample, cell_element
                )
                parsed_results[cell_element] = []
                results_keys[cell_element] = self.__elements[
                    cell_element
                ].results_key
        astropathdb_logger.debug("build cell queries finished")
        #
        return cell_queries, parsed_results, results_keys

    def _parse_cell_queries(self, cells_results, parsed_results, results_keys):
        astropathdb_logger.debug("pasrse cell results started")
        for cells_result in cells_results:
            if cells_result.empty:
                continue
            key = next(
                k
                for k, v in _elem_to_key(results_keys)
                if v in cells_result.columns
            )
            parsed_results[key] += [cells_result]
        astropathdb_logger.debug("pasrse cell results finished")
        return parsed_results

    def _add_cells_shapes(self, sample, parsed_results, element_id):
        #
        if element_id not in parsed_results:
            return
        geoms = concat(parsed_results[element_id])
        geoms["cellid"] = geoms["cellid"].astype(str).astype(object)
        geoms = geoms.set_index("cellid").sort_index()
        if element_id == SIDUSCONST.CELLS_POSITIONS:
            geoms["radius"] = 5
        geoms = self.convert_to_geom(
            geoms, self.__elements[element_id].keys["geometry_id"]
        )
        _lbl = sidus_element_label(sample, element_id, True)
        self.__sdata[_lbl] = ShapesModel.parse(
            geoms, transformations=SDCONST.DEF_SHAPE_TRANSFORMATIONS
        )

    def _load_cell_points(self, sample, cells, pos_cols):
        cols_to_drop = [col for col in cells.columns if col not in pos_cols]
        positions = cells.drop(columns=cols_to_drop)
        positions.columns = ["x", "y"]
        points_label = sidus_element_label(
            sample, SIDUSCONST.CELLS_POINTS, True
        )
        self.__sdata[points_label] = PointsModel.parse(
            positions,
            transformations=SDCONST.DEF_SHAPE_TRANSFORMATIONS,
        )
        return points_label

    def _add_cells_table(self, sample, parsed_results):
        #
        table_id = MODALITYCONST.MIF_DATATYPE
        #
        if table_id not in parsed_results:
            return
        #
        cells = concat(parsed_results[table_id])
        cells["cellid"] = cells["cellid"].astype(str).astype(object)
        cells = cells.sort_values("cellid").reset_index(drop=True)
        # cells = cells.set_index("cellid", drop=False).sort_index()
        # cells["cellid"] = cells["cellid"].astype(numpy.int64)
        #
        # pos_cols = self.__elements[table_id].keys["coordinate_ids"]
        # points_label = self._load_cell_points(sample, cells, pos_cols)
        points_label = sidus_element_label(
            sample, SIDUSCONST.CELLS_POINTS, True
        )
        #
        if SIDUSCONST.CELLS_BOUNDARIES in parsed_results:
            cells["region"] = sidus_element_label(
                sample, SIDUSCONST.CELLS_BOUNDARIES, True
            )
        elif SIDUSCONST.CELLS_POSITIONS in parsed_results:
            cells["region"] = sidus_element_label(
                sample, SIDUSCONST.CELLS_POSITIONS, True
            )
        else:
            cells["region"] = points_label
        #
        add_table_from_dataframe(
            self.__sdata,
            cells=cells,
            label=sidus_element_label(sample, table_id, True),
            datatype_key=table_id,
            modality_key="astropath_mIF",
            merged_key=MODALITYCONST.MIF_MERGED_KEY,
            **self.__elements[table_id].keys,
        )

    def _load_cells_elements(self, query_results):
        #
        cell_bounds = None
        for query_result in query_results:
            if "max_cellid" in query_result.columns:
                cell_bounds = query_result
        #
        if cell_bounds is None:
            return
        #
        for sample in self.cells_sampleids:
            cell_queries, parsed_results, results_keys = (
                self._build_cells_queries(cell_bounds, sample)
            )
            #
            astropathdb_logger.debug("query cells started")
            cells_results = self.query(cell_queries)
            astropathdb_logger.debug("query cells finished")
            #
            parsed_results = self._parse_cell_queries(
                cells_results, parsed_results, results_keys
            )
            #
            self._add_cells_shapes(
                sample, parsed_results, SIDUSCONST.CELLS_BOUNDARIES
            )
            self._add_cells_shapes(
                sample, parsed_results, SIDUSCONST.CELLS_POSITIONS
            )
            self._add_cells_table(sample, parsed_results)

    def _load_annotations(self, query_results):
        #
        if SIDUSCONST.ANNOTATIONS not in self.__elements:
            return
        #
        geom_key = self.__elements[SIDUSCONST.ANNOTATIONS].results_key
        #
        annos = None
        for query_result in query_results:
            if geom_key in query_result.columns:
                annos = query_result
        #
        samples = self.__elements[SIDUSCONST.ANNOTATIONS].sampleids
        #
        for sample in samples:
            annos_sample = annos.loc[annos["sampleid"] == sample].reset_index(
                drop=True
            )
            _lbl = sidus_element_label(
                str(sample), SIDUSCONST.ANNOTATIONS, True
            )
            shape = self.convert_to_geom(annos_sample, geometry_id=geom_key)
            self.__sdata.shapes[_lbl] = ShapesModel.parse(
                shape,
                transformations=SDCONST.DEF_SHAPE_TRANSFORMATIONS,
            )

    def _load_images(self, query_results):
        #
        if SIDUSCONST.IMAGES not in self.__elements:
            return  # {}
        #
        ztypes = None
        zoom_dims = None
        #
        for query_result in query_results:
            if "ztype" in query_result.columns:
                ztypes = query_result
            elif "max_x" in query_result.columns:
                zoom_dims = query_result
        #
        samples = self.__elements[SIDUSCONST.IMAGES].sampleids
        #
        for sample in samples:
            _lbl = sidus_element_label(sample, SIDUSCONST.IMAGES, True)
            #
            zoom_dim = zoom_dims.loc[
                zoom_dims["sampleid"] == sample, ["max_x", "max_y"]
            ]
            #
            self.__sdata[_lbl] = SampleBaseImage(
                self, sample
            ).build_multiscale_datatree_image([zoom_dim, ztypes])
        # return images

    def _image_dims_query(self) -> list:
        """
        Returns a list of two queries for the image dimensions for a sample.

        The first query is for the unique (x, y, level) combinations, the
        second is for the unique ztype layers.

        Note:
            Returns the strings for the queries not the results.
        """
        #
        if SIDUSCONST.IMAGES not in self.__elements:
            return []
        #
        samples = self.__elements[SIDUSCONST.IMAGES].sampleids
        samples = int(samples[0]) if len(samples) == 1 else samples
        #
        return [
            self.select(
                APDBTCONST.SAMPLEID,
                f"max({APDBTCONST.X}) as max_x",
                f"max({APDBTCONST.Y}) as max_y",
                table_name=APDBTCONST.ZOOMC,
            )
            .sampleid_filter(samples)
            .group_by(APDBTCONST.SAMPLEID),
            self.select(
                APDBTCONST.ZTYPE,
                table_name=APDBTCONST.ZOOMC,
            ).distinct(),
        ]

    def _cell_range_query(self) -> list:
        """
        Returns a list of one query for the max and min cellid in a sample.

        Note:
            Returns the strings for the query not the results.
        """
        samples = []
        #
        for cell_element in CELL_ELEMENTS:
            if cell_element in self.__elements:
                samples += self.__elements[cell_element].sampleids
        #
        samples = list(set(samples))
        #
        if len(samples) == 0:
            return []
        #
        self.cells_sampleids = samples
        #
        return [
            self.select(
                APDBTCONST.SAMPLEID,
                "max(cellid) as max_cellid",
                "min(cellid) as min_cellid",
                table_name=APDBTCONST.CELLZINDEX,
            )
            .sampleid_filter(samples)
            .group_by(APDBTCONST.SAMPLEID)
        ]

    def _query_init_elements(self):
        # get the initialize queries for elements requested
        #
        queries = self._image_dims_query()
        queries += self._cell_range_query()
        if SIDUSCONST.ANNOTATIONS in self.__elements:
            queries += [self._build_element_query(SIDUSCONST.ANNOTATIONS)]
        #
        query_results = self.query(queries)
        if not isinstance(query_results, list):
            return [query_results]
        return query_results

    def _parse_element_input(
        self, element_id: str, _input_kwargs: Union[bool, dict]
    ):
        if _input_kwargs:
            element_cls = ElementQuery(
                self,
                self.__sdata,
                self.sampleids,
                element_id,
                _input_kwargs,
            )
            if len(element_cls.sampleids) > 0:
                self.__elements[element_id] = element_cls

    def load_astrosample(
        self,
        image: Optional[bool] = True,
        annotations: Union[bool, Mapping[str, Any]] = True,
        cells_table: Union[bool, Mapping[str, Any]] = MappingProxyType({}),
        cells_positions: Union[bool, Mapping[str, Any]] = MappingProxyType({}),
        cells_boundaries: Union[bool, Mapping[str, Any]] = MappingProxyType({}),
    ):
        """
        Load sample data into the :class:`~spatialdata.SpatialData` framework.

        Args:
            image: Load image data into the object (Defaults to ``True``).
            annotations: A logical value to load annotations or a mapping for
                what to load. Allowed arguments are columns, instance_id,
                geometry_id, table_name, and any of the sql filters. Defaults
                to True. Annotations are loaded from the
                :ref:`annotations_schema` by default.
            cells_table: A logical value to load cell tables or a mapping for
                what to load. Allowed arguments are columns, instance_id,
                coordinate_ids, table_name, and any of the sql filters.
                (Defaults to ``False``). Cells are loaded from the
                :ref:`celltag_schema` by default.
            cells_positions: A logical value to load cell centriods into the
                shapes element or a mapping for what to load. Allowed arguments
                are columns, instance_id, geometry_id, table_name, and any of
                the sql filters. (Defaults to ``False``). Cells positions are
                loaded from the :ref:`celltag_schema` by default.
            cells_boundaries: A logical value to load cell centriods into the
                shapes element or a mapping for what to load. Allowed arguments
                are columns, instance_id, geometry_id, table_name, and any of
                the sql filters. (Defaults to ``False``). Cells boundaries
                are loaded from the :ref:`cellgeom_schema` by default and
                only membranes are loaded using ``btype``.

        .. seealso::

            :func:`.load_astrosample` for additional details and
            implementation.
        """
        #
        self._parse_element_input(SIDUSCONST.IMAGES, image)
        self._parse_element_input(SIDUSCONST.ANNOTATIONS, annotations)
        self._parse_element_input(SIDUSCONST.CELLS_BOUNDARIES, cells_boundaries)
        self._parse_element_input(MODALITYCONST.MIF_DATATYPE, cells_table)
        self._parse_element_input(SIDUSCONST.CELLS_POSITIONS, cells_positions)
        #
        query_results = self._query_init_elements()
        #
        self._load_images(query_results)
        self._load_annotations(query_results)
        self._load_cells_elements(query_results)


# pylint: disable=inconsistent-return-statements
@_docstring.interpd
def load_astrosample(
    sampleid: Union[int, str, Iterable[str, int]],
    sdata: Optional[SpatialData] = None,
    astrodb: Optional[AstroDB] = None,
    database: Optional[str] = None,
    **kwargs,
):
    """
    Load sample data into the :class:`~spatialdata.SpatialData` framework.

    When loaded, the data will be labeled in the object by prepending the
    element with the unique sample specifier: "sampleid\\_\\ ``sampleid``",
    followed by a unique element description. The package will
    use the specifier and element description for referencing the elements
    later. Examples of some common labels are provided in the
    :func:`~sidus.tools.sdata_utils.helpers.lookup_element` method which can be
    used to lookup items in one of the elements for a sample (ex\\:
    :attr:`~spatialdata.SpatialData.images`,
    :attr:`~spatialdata.SpatialData.shapes`,
    :attr:`~spatialdata.SpatialData.tables`).

    Use input arguments for elements to optionally load sample data. Only
    elements with the ``sampleid`` input are affected. Sample element data is
    only reloaded for an element if a mapping is passed to the element argument
    or by passing ``'reload'`` to the element argument.

    Args:
        sampleid: A single or list of sampleids to load the data from.
        sdata: A :class:`~spatialdata.SpatialData` object to load the
            data into. If not provided a new :class:`~spatialdata.SpatialData`
            will be returned,
        astrodb: A :class:`~.AstroDB` database connection instance to use.
            If not provided an instance will be created using the
            ``sciserver_creds.txt`` file.
        database: The database context that contains the sample. By default
            we use the 'wsi01' database context. If providing an ``astrodb``
            this variable is not used, be sure the context of the ``astrodb``
            input specifies the appropriate database.
        %(AstroSample.load_astrosample:args)s

    .. note::

            When passing ``columns`` to load additional data for the elements,
            be sure that the columns exist in the table the element requests
            data from. If passing a ``table_name``, it is likely all of the
            keyword arguments need to be specified (this has not been throughly
            tested).

    .. seealso::

        :meth:`.AstroDB.add_sql_filters` for a full description on the
        filters that can be applied. In brief, the data can be filtered
        by passing a column name and values to include. For example, to
        only include ``tdist`` between 0 and 500 pass {'tdist':[0,500]}.

    %(allowed_filters_note)s

    %(filter_args_note)s
    """
    if sdata is None:
        sdata = SpatialData()
        new_sdata = True
    else:
        new_sdata = False
    #
    database = APDBREF.WSI01 if database is None else database
    astrodb = AstroDB(database=database) if astrodb is None else astrodb
    #
    astrosample = AstroSample.from_astrodb(
        sdata=sdata, astrodb=astrodb, sampleid=sampleid
    )
    astrosample.load_astrosample(**kwargs)
    #
    if new_sdata:
        return sdata
