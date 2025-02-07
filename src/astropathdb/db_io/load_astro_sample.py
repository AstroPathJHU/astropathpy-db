"""Functions to load AstroPath data as a SpatialData object"""

from collections.abc import Mapping, Iterable
from copy import deepcopy
import math
from typing import Union, Optional, Any
from types import MappingProxyType

import cv2
import dask.array as da
from dask import delayed
from datatree import DataTree
import numpy
from pandas import DataFrame, concat
from sidus.io import add_astro_shape, add_table_from_dataframe
from sidus.tools import sidus_element_label
from sidus.shared._constants import SIDUSCONST, MODALITYCONST
from spatialdata import SpatialData
from spatialdata.models import Image2DModel
from spatialdata.transformations.transformations import Identity, Scale
from spatialdata.transformations._utils import compute_coordinates


from .build_astrodb import AstroDB
from ..shared._constants import APDCONST, IMGCONST, APDBTCONST

from ..shared._docs import _docstring
from ..logging import astropathdb_logger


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
            AND {APDBTCONST.SAMPLEID} = {self.__sampleid}
        """
        return self.__preprocess_img_result(self.__astrodb.query(sql))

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
            WHERE {APDBTCONST.SAMPLEID} = {self.__sampleid};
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


@_docstring.interpd
class AstroSample(AstroDB):
    """Helper class loading samples into :class:`~spatialdata.SpatialData`.

    The class enables loading AstroPath image, cell, and annotation data into a
    :class:`~spatialdata.SpatialData` to seemlessly adopt the framework.

    When loaded, the data will be labeled in the object by prepending the
    element with the unique sample specifier: "sampleid\\_\\ ``sampleid``",
    followed by a unique element description. The ``sampleid`` will be used
    as the :class:`~spatialdata.SpatialData` ``region_id``. The package will
    use the specifier and element description for referencing the elements
    later. Examples of some common labels are provided in the
    :func:`~sidus.tools.sdata_utils.helpers.lookup_element` method which can be
    used to lookup items in one of the elements for a sample (ex\\:
    :attr:`~spatialdata.SpatialData.images`,
    :attr:`~spatialdata.SpatialData.shapes`,
    :attr:`~spatialdata.SpatialData.tables`).

    Args:
        %(AstroDB:args)s
        sdata: A :class:`~spatialdata.SpatialData` object to load the
            data into.
        **kwargs: Keyword arguments for :class:`.AstroDB`,
            and :class:`.SciBase`.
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
        self.__post_elements = {}
        #
        self.sampleid = (
            sampleid if isinstance(sampleid, (int, str)) else sampleid[0]
        )
        self.sampleids = (
            int(sampleid) if isinstance(sampleid, (int, str)) else sampleid
        )

    @property
    def sampleid(self):
        """
        The sampleid to work on, always cast to a string.
        """
        return self.__sampleid

    @sampleid.setter
    def sampleid(self, value):
        self.__sampleid = str(value)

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

    def _image_dims_query(self) -> list:
        """
        Returns a list of two queries for the image dimensions for a sample.

        The first query is for the unique (x, y, level) combinations, the
        second is for the unique ztype layers.

        Note:
            Returns the strings for the queries not the results.
        """
        if not self.__elements.get(SIDUSCONST.IMAGES):
            return []
        #
        return [
            self.select(
                APDBTCONST.SAMPLEID,
                APDBTCONST.X,
                APDBTCONST.Y,
                APDBTCONST.LEVEL,
                table_name=APDBTCONST.ZOOMC,
            )
            .distinct()
            .sampleid_filter(self.sampleids),
            self.select(
                APDBTCONST.SAMPLEID,
                APDBTCONST.ZTYPE,
                table_name=APDBTCONST.ZOOMC,
            )
            .distinct()
            .sampleid_filter(self.sampleids),
        ]

    def _cell_range_query(self) -> list:
        """
        Returns a list of one query for the max and min cellid in a sample.

        Note:
            Returns the strings for the query not the results.
        """
        return [
            self.select(
                APDBTCONST.SAMPLEID,
                "max(cellid) as max_cellid",
                "min(cellid) as min_cellid",
                table_name=APDBTCONST.CELLZINDEX,
            )
            .sampleid_filter(self.sampleids)
            .group_by(APDBTCONST.SAMPLEID)
        ]

    def __get_query_columns(self, element, input_kwargs_mapping):
        #
        self.__post_elements[element] = {}
        # parse the columns argument if passed
        cols = input_kwargs_mapping.pop("columns")
        #
        if isinstance(cols, str):
            cols = tuple(cols)
        # update columns to include required element columns
        for item in APDCONST.REQUIRED_COLUMNS[element]:
            #
            item_value = (
                self.cellmeta.expression_columns
                if item == "expression_ids"
                and not input_kwargs_mapping.get(item)
                else input_kwargs_mapping.pop(item, None)
            )
            #
            self.__post_elements[element][item] = item_value
            #
            if isinstance(item_value, list):
                cols += tuple(i for i in item_value if i not in cols)
            elif item_value and item_value not in cols:
                cols += (item_value,)
        return cols

    def __update_kwarg_filters(self, kwargs: dict):
        # for single sample queries
        if kwargs.get("sampleid"):
            if kwargs["sampleid"]["sampleid"] == "<self>":
                kwargs["sampleid"]["sampleid"] = int(self.sampleid)
            # for global type queries
            if kwargs["sampleid"]["sampleid"] == "<selfs>":
                kwargs["sampleid"]["sampleid"] = self.sampleids
        #
        kwargs = self.update_filter_dict(**kwargs)
        #
        return kwargs

    def _build_element_query(self, element: str):
        #
        if element not in self.__elements:
            return []
        #
        # handle inputs
        #
        default_arg_dict = deepcopy(APDCONST.ELEMENT_DEFAULTS[element])
        input_kwargs_mapping = deepcopy(dict(self.__elements.get(element)))
        #
        # parse elementwise defaults into input kwargs
        #
        kwargs_defs = default_arg_dict.get("kwargs", {})
        kwargs = {**kwargs_defs, **input_kwargs_mapping.pop("kwargs", {})}
        input_kwargs_mapping = {**default_arg_dict, **input_kwargs_mapping}
        del input_kwargs_mapping["kwargs"]
        #
        # get columns, label, and filters for query
        #
        cols = self.__get_query_columns(element, input_kwargs_mapping)
        kwargs = self.__update_kwarg_filters(kwargs)
        return [self.load_query_init(*cols, **input_kwargs_mapping, **kwargs)]

    def _handle_init_element_queries(self):
        # get the initialize queries for elements requested
        queries = self._image_dims_query()
        queries += self._build_element_query(element=SIDUSCONST.ANNOTATIONS)
        queries += self._cell_range_query()
        #
        return self.query(queries)

    def __label(self, element):
        # creates the default label in astropathdb format
        if self.__elements.get(element):
            return self.__elements[element].get(
                "label", sidus_element_label(self.sampleid, element, True)
            )
        return sidus_element_label(self.sampleid, element, True)

    def _build_cells_query(self, cellid_range: DataFrame, element: str):
        """
        Parse the cell boundaries queries into 20 separate queries for speed.

        The cell boundaries take longer to query. To improve the speed
        we parse the cell boundaries into 20 queries based on the cellid range
        for the sample and pass those in parallel.
        """
        #
        sql = self.print_sql(
            self._build_element_query(element)[0], as_string=True
        )
        #
        min_cellid = cellid_range.loc[0, "min_cellid"]
        max_cellid = cellid_range.loc[0, "max_cellid"]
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

    def _build_and_run_cell_queries(self, query_result):
        #
        queries = []
        query_col_keys = [None, None, None]
        # add cell tables
        if MODALITYCONST.MIF_MODALITY_ID in self.__elements:
            queries += self._build_cells_query(
                query_result, MODALITYCONST.MIF_MODALITY_ID
            )
            query_col_keys[0] = self.__post_elements[
                MODALITYCONST.MIF_MODALITY_ID
            ]["coordinate_ids"][0]
        # add cells positions
        if SIDUSCONST.CELLS_POSITIONS in self.__elements:
            queries += self._build_cells_query(
                query_result, SIDUSCONST.CELLS_POSITIONS
            )
            query_col_keys[1] = self.__post_elements[
                SIDUSCONST.CELLS_POSITIONS
            ]["geometry_id"]
        # add cells boundaries
        if SIDUSCONST.CELLS_BOUNDARIES in self.__elements:
            queries += self._build_cells_query(
                query_result, SIDUSCONST.CELLS_BOUNDARIES
            )
            query_col_keys[2] = self.__post_elements[
                SIDUSCONST.CELLS_BOUNDARIES
            ]["geometry_id"]
        #
        return self.query(queries), query_col_keys

    def _update_parsed_results(
        self,
        query_result: DataFrame,
        query_col_keys: list,
        parsed_results: dict,
    ):
        if query_result.empty:
            return parsed_results
        cols = query_result.columns
        for idx, key in enumerate(query_col_keys):
            if key in cols:
                parsed_results[idx] += [query_result]
                return parsed_results
        return parsed_results

    def _parse_cell_queries(self, query_results: list, query_col_keys: list):
        #
        parsed_results = {0: [], 1: [], 2: []}
        #
        for query_result in query_results:
            parsed_results = self._update_parsed_results(
                query_result, query_col_keys, parsed_results
            )
        #
        return parsed_results.values()

    def _handle_cells_queries(self, query_result):
        #
        query_results, query_col_keys = self._build_and_run_cell_queries(
            query_result
        )
        tables, positions, boundaries = self._parse_cell_queries(
            query_results, query_col_keys
        )
        #
        pos_label = self.__label(SIDUSCONST.CELLS_POSITIONS)
        bd_label = self.__label(SIDUSCONST.CELLS_BOUNDARIES)
        #
        if len(positions) != 0:
            keys = self.__post_elements.get(SIDUSCONST.CELLS_POSITIONS)
            positions = concat(positions).reset_index(drop=True)
            positions["cellid"] = positions["cellid"].astype(numpy.int64)
            positions = positions.set_index("cellid", drop=True)
            positions = positions.sort_index()
            positions["radius"] = 5
            positions = self.convert_to_geom(
                positions, geometry_id=keys["geometry_id"]
            )
            add_astro_shape(self.__sdata, positions, label=pos_label)
        #
        if len(boundaries) != 0:
            keys = self.__post_elements.get(SIDUSCONST.CELLS_BOUNDARIES)
            boundaries = concat(boundaries).reset_index(drop=True)
            boundaries["cellid"] = boundaries["cellid"].astype(numpy.int64)
            boundaries = boundaries.set_index("cellid", drop=True)
            boundaries = boundaries.sort_index()
            boundaries["sampleid"] = self.sampleid
            boundaries = self.convert_to_geom(
                boundaries, geometry_id=keys["geometry_id"]
            )
            add_astro_shape(self.__sdata, boundaries, label=bd_label)
        #
        if len(tables) != 0:
            keys = self.__post_elements.get(MODALITYCONST.MIF_MODALITY_ID)
            label_name = self.__label(MODALITYCONST.MIF_MODALITY_ID)
            cells = concat(tables).reset_index(drop=True)
            if len(positions) != 0 or pos_label in self.__sdata:
                cells["region"] = pos_label
            elif len(boundaries) != 0 or bd_label in self.__sdata:
                cells["region"] = bd_label
            else:
                # need to make a warning here
                print("could not find shape for table to annotate")
                print(f"will set region to the sampleid: {self.sampleid}")
                cells["region"] = self.sampleid
            cells["cellid"] = cells["cellid"].astype(str)
            cells = cells.set_index("cellid", drop=False)
            cells = cells.sort_index()
            cells["cellid"] = cells["cellid"].astype(numpy.int64)
            add_table_from_dataframe(
                self.__sdata,
                cells=cells,
                label=label_name,
                datatype_key=MODALITYCONST.MIF_MODALITY_ID,
                merged_key=MODALITYCONST.MIF_MODALITY_MERGED_KEY,
                **keys,
            )

    def _sort_query_result(
        self,
        query_result: DataFrame,
        anno_geom_key: str,
        image_elements,
    ):
        #
        cols = query_result.columns
        # get image query dims results
        if self.__elements.get(SIDUSCONST.IMAGES):
            if self.__elements[SIDUSCONST.IMAGES].get("col_key")[0] in cols:
                image_elements[SIDUSCONST.IMAGES] = query_result
                return image_elements
            if self.__elements[SIDUSCONST.IMAGES].get("col_key")[1] in cols:
                image_elements["ztypes"] = query_result
                return image_elements
        # add annotations
        if anno_geom_key in cols:
            astropathdb_logger.debug("load annotations started")
            add_astro_shape(
                self.__sdata,
                self.convert_to_geom(query_result, geometry_id=anno_geom_key),
                label=self.__label(SIDUSCONST.ANNOTATIONS),
            )
            astropathdb_logger.debug("load annotations finished")
            return image_elements
        # add cells
        if "max_cellid" in cols:
            astropathdb_logger.debug("load cells started")
            self._handle_cells_queries(query_result)
            astropathdb_logger.debug("load cells finished")
        #
        return image_elements

    def _load_elements(self):
        #
        query_results = self._handle_init_element_queries()
        if not isinstance(query_results, list):
            query_results = [query_results]
        #
        anno_geom_key = (
            self.__post_elements.get(SIDUSCONST.ANNOTATIONS)["geometry_id"]
            if self.__post_elements.get(SIDUSCONST.ANNOTATIONS)
            else None
        )
        #
        samples = (
            [self.sampleids]
            if isinstance(self.sampleids, int)
            else self.sampleids
        )
        #
        for sample in samples:
            #
            image_elements = {}
            self.sampleid = sample
            astropathdb_logger.debug("load sampleid: %s", self.sampleid)
            #
            for query_result in query_results:
                #
                query_result_sample = query_result.loc[
                    query_result["sampleid"] == sample
                ].reset_index(drop=True)
                #
                image_elements = self._sort_query_result(
                    query_result_sample, anno_geom_key, image_elements
                )
            # add sample image
            if SIDUSCONST.IMAGES in image_elements:
                astropathdb_logger.debug("parse images started")
                self.__sdata.images[
                    self.__label(SIDUSCONST.IMAGES)
                ] = SampleBaseImage(
                    self, self.sampleid
                ).build_multiscale_datatree_image(
                    [
                        image_elements[SIDUSCONST.IMAGES],
                        image_elements["ztypes"],
                    ]
                )
                astropathdb_logger.debug("parse images finished")
            #

    def load_astrosample_data(
        self,
        image: Optional[bool] = True,
        annotations: Optional[bool] = True,
        cells_table: Optional[bool] = False,
        cells_positions: Optional[bool] = False,
        cells_boundaries: Optional[bool] = False,
        annotations_kwargs: Optional[Mapping[str, Any]] = MappingProxyType({}),
        cells_table_kwargs: Optional[Mapping[str, Any]] = MappingProxyType({}),
        cells_positions_kwargs: Optional[Mapping[str, Any]] = MappingProxyType(
            {}
        ),
        cells_boundaries_kwargs: Optional[Mapping[str, Any]] = MappingProxyType(
            {}
        ),
        reload=False,
    ):
        """
        Load sample data into a :class:`~spatialdata.SpatialData` instance.

        Use boolean input arguments to optionally load sample data. Previous
        sample data can be replaced with ``reload`` otherwise only unloaded
        objects are loaded.

        Args:
            image: Load image data into the object (Defaults to ``True``).
            annotations: Defaults to True.
            cells_table: Defaults to False.
            cells_positions: Defaults to False.
            cells_boundaries: Defaults to False.
            annotations_kwargs: Defaults to MappingProxyType({}).
            cells_table_kwargs: Defaults to MappingProxyType({}).
            cells_positions_kwargs: Defaults to MappingProxyType( {} ).
            cells_boundaries_kwargs: Defaults to MappingProxyType( {} ).
        """
        if image:
            self.__elements[SIDUSCONST.IMAGES] = {"col_key": ["level", "ztype"]}
        if annotations:
            self.__elements[SIDUSCONST.ANNOTATIONS] = annotations_kwargs
        if cells_boundaries:
            self.__elements[SIDUSCONST.CELLS_BOUNDARIES] = (
                cells_boundaries_kwargs
            )
        if cells_table:
            self.__elements[MODALITYCONST.MIF_MODALITY_ID] = cells_table_kwargs
        if cells_positions:
            self.__elements[SIDUSCONST.CELLS_POSITIONS] = cells_positions_kwargs
        #
        if not reload and isinstance(self.sampleids, int):
            keys = list(self.__elements.keys())
            for key in keys:
                if self.__label(key) in self.__sdata:
                    del self.__elements[key]
        #
        self._load_elements()


# pylint: disable=inconsistent-return-statements
@_docstring.interpd
def load_astrosample(
    sampleid: Union[int, str, Iterable[Any]],
    sdata: Optional[SpatialData] = None,
    astrodb: Optional[AstroDB] = None,
    database: Optional[str] = None,
    **kwargs,
):
    """
    Load sample data into a :class:`~spatialdata.SpatialData` instance.

    Use boolean input arguments to optionally load sample data. Previous
    sample data can be replaced with ``reload`` otherwise only unloaded
    objects are loaded.

    Args:
        sampleid:
        sdata: Defaults to None.
        astrodb: Defaults to None.
        database: Defaults to None.
        %(AstroSample.load_astrosample_data:args)s
    """
    if sdata is None:
        sdata = SpatialData()
        new_sdata = True
    else:
        new_sdata = False
    #
    if astrodb is None:
        if database is None:
            astrodb = AstroDB()
        else:
            astrodb = AstroDB(database=database)
    #
    astrosample = AstroSample.from_astrodb(
        sdata=sdata, astrodb=astrodb, sampleid=sampleid
    )
    astrosample.load_astrosample_data(**kwargs)
    #
    if new_sdata:
        return sdata
