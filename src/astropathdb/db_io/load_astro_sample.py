"""Functions to load AstroPath data as a SpatialData object"""

from collections.abc import Mapping, Iterable
from copy import deepcopy
import math
from typing import Union, Optional, Any
from types import MappingProxyType

import pandas
from sidus.io.loaders.astropath import AstroSampleHandler
from sidus.tools.sdata_utils import update_sidus_attrs
from sidus.shared._constants import SIDUSCONST, DCONST, MODALITYCONST
from spatialdata import SpatialData


from .build_astrodb import AstroDB
from .load_astrosample_utils.samplebase import SampleBase, SampleBaseImage
from ..shared._constants import APDCONST, APDBTCONST

from ..shared._docs import _docstring
from ..logging import astropathdb_logger


@_docstring.interpd
class AstroSample(SampleBase):
    """Helper class loading samples into :class:`~spatialdata.SpatialData`.

    The class enables loading AstroPath image, cell, and annotation data into a
    :class:`~spatialdata.SpatialData` to seemlessly adopt the framework.

    When loaded, the data will be labeled in the object by prepending the
    element with the unique sample specifier: "sampleid\\_\\ ``sampleid``",
    followed by a unique element description. The ``sampleid`` will be used
    as the :class:`~spatialdata.SpatialData` ``region_id``. The package will
    use the specifier and element description for referencing the elements
    later. Examples of some common labels are provided in the
    :func:`sidus.tools.sdata_utils.lookup_element` method which can be used to
    lookup items in one of the elements for a sample (ex\\:
    :attr:`~spatialdata.SpatialData.images`,
    :attr:`~spatialdata.SpatialData.shapes`,
    :attr:`~spatialdata.SpatialData.tables`).

    Args:
        %(SampleBase:args)s
        sdata: A :class:`~spatialdata.SpatialData` object to load the
            data into.
        **kwargs: Keyword arguments for :class:`.AstroDB`, :class:`.SampleBase`,
            and :class:`.SciBase`.
    """

    def __init__(self, *args, sdata: SpatialData, **kwargs):
        super().__init__(*args, **kwargs)
        self.__sdata = sdata
        self.__elements = {}
        self.__post_elements = {}

    @classmethod
    def from_astrodb(
        cls,
        sdata: SpatialData,
        astrodb,
        sampleid: Union[int, str, Iterable[Any]],
    ):
        """
        Build an instance from a predefined :class:`.AstroDB`.

        Args:
            sdata: A :class:`~spatialdata.SpatialData` object to load the
                data into.
        """

        # pylint: disable=protected-access
        if isinstance(sampleid, (int, str)):
            sampleid = [sampleid]
        inst = cls(
            sampleid=sampleid[0],
            sampleids=sampleid,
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
                table_name=APDBTCONST.CELLTAG,
            )
            .sampleid_filter(self.sampleids)
            .group_by(APDBTCONST.SAMPLEID)
        ]

    def __get_query_columns(self, element, input_kwargs_mapping):
        #
        self.__post_elements[element]["add_args"] = {}
        # parse the columns argument if passed
        cols = input_kwargs_mapping.pop("columns")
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
            self.__post_elements[element]["add_args"][item] = item_value
            #
            if isinstance(item_value, list):
                cols += tuple(i for i in item_value if i not in cols)
            elif item_value and item_value not in cols:
                cols += (item_value,)
        return cols

    def __update_kwarg_filters(self, kwargs):
        #
        if (
            kwargs.get("sampleid")
            and kwargs["sampleid"]["sampleid"] == "<self>"
        ):
            kwargs["sampleid"]["sampleid"] = int(self.sampleid)
        #
        if (
            kwargs.get("sampleid")
            and kwargs["sampleid"]["sampleid"] == "<selfs>"
        ):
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
        self.__post_elements[element] = dict(self.__elements.get(element))
        input_kwargs_mapping = deepcopy(self.__post_elements[element])
        #
        # for boundaries, provide the sampleid column
        #
        if element == SIDUSCONST.CELLS_BOUNDARIES:
            default_arg_dict["region_id"] = f"{self.sampleid} as sampleid"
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
        return self.__elements[element].get(
            "label",
            DCONST.LABEL_SPACER.join(
                (SIDUSCONST.SAMPLE_LABEL, self.sampleid, element)
            ),
        )

    def _build_cells_query(self, cellid_range: pandas.DataFrame, element: str):
        """
        Parse the cell boundaries queries into 20 separate queries for speed.

        The cell boundaries take longer to query. To improve the speed
        we parse the cell boundaries into 20 queries based on the cellid range
        for the sample and pass those in parallel.
        """
        #
        sql = self.print_sql(
            self._build_element_query(element)[0],
            as_string=True,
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
            ]["add_args"]["coordinate_ids"][0]
        # add cells positions
        if SIDUSCONST.CELLS_POSITIONS in self.__elements:
            queries += self._build_cells_query(
                query_result, SIDUSCONST.CELLS_POSITIONS
            )
            query_col_keys[1] = self.__post_elements[
                SIDUSCONST.CELLS_POSITIONS
            ]["add_args"]["geometry_id"]
        # add cells boundaries
        if SIDUSCONST.CELLS_BOUNDARIES in self.__elements:
            queries += self._build_cells_query(
                query_result, SIDUSCONST.CELLS_BOUNDARIES
            )
            query_col_keys[2] = self.__post_elements[
                SIDUSCONST.CELLS_BOUNDARIES
            ]["add_args"]["geometry_id"]
        #
        return self.query(queries), query_col_keys

    def _update_parsed_results(
        self, query_result, query_col_keys, parsed_results
    ):
        if query_result.empty:
            return parsed_results
        cols = query_result.columns
        for idx, key in enumerate(query_col_keys):
            if key in cols:
                parsed_results[idx] += [query_result]
                return parsed_results
        return parsed_results

    def _parse_cell_queries(self, query_results, query_col_keys):
        #
        parsed_results = {0: [], 1: [], 2: []}
        #
        for query_result in query_results:
            parsed_results = self._update_parsed_results(
                query_result, query_col_keys, parsed_results
            )
        #
        return parsed_results.values()

    def _handle_cells_queries(self, query_result, dhandler: AstroSampleHandler):
        #
        query_results, query_col_keys = self._build_and_run_cell_queries(
            query_result
        )
        tables, positions, boundaries = self._parse_cell_queries(
            query_results, query_col_keys
        )
        #
        if len(tables) != 0:
            keys = self.__post_elements.get(MODALITYCONST.MIF_MODALITY_ID)[
                "add_args"
            ]
            label_name = self.__label(MODALITYCONST.MIF_MODALITY_ID)
            dhandler.add_table_from_dataframe(
                pandas.concat(tables).reset_index(drop=True),
                label=label_name,
                **keys,
            )
            _ = update_sidus_attrs(
                self.__sdata,
                table_key=label_name,
                datatype_key=MODALITYCONST.MIF_MODALITY_ID,
                merged_key=SIDUSCONST.MERGED_KEY_ID,
                sampleid=DCONST.LABEL_SPACER.join(
                    (SIDUSCONST.SAMPLE_LABEL, self.sampleid)
                ),
            )
        #
        if len(positions) != 0:
            keys = self.__post_elements.get(SIDUSCONST.CELLS_POSITIONS)[
                "add_args"
            ]
            positions = pandas.concat(positions).reset_index(drop=True)
            positions["radius"] = 5
            positions = self.convert_to_geom(
                positions, geometry_id=keys["geometry_id"]
            )
            astropathdb_logger.debug("returned")
            dhandler.add_astro_shape(
                positions, label=self.__label(SIDUSCONST.CELLS_POSITIONS)
            )
        #
        if len(boundaries) != 0:
            keys = self.__post_elements.get(SIDUSCONST.CELLS_BOUNDARIES)[
                "add_args"
            ]
            dhandler.add_astro_shape(
                self.convert_to_geom(
                    pandas.concat(boundaries).reset_index(drop=True),
                    geometry_id=keys["geometry_id"],
                ),
                label=self.__label(SIDUSCONST.CELLS_BOUNDARIES),
            )

    def _sort_query_result(
        self,
        query_result,
        anno_geom_key: str,
        dhandler: AstroSampleHandler,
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
            dhandler.add_astro_shape(
                self.convert_to_geom(query_result, geometry_id=anno_geom_key),
                label=self.__label(SIDUSCONST.ANNOTATIONS),
            )
            astropathdb_logger.debug("load annotations finished")
            return image_elements
        # add cells
        if "max_cellid" in cols:
            astropathdb_logger.debug("load cells started")
            self._handle_cells_queries(query_result, dhandler)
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
            self.__post_elements.get(SIDUSCONST.ANNOTATIONS)["add_args"][
                "geometry_id"
            ]
            if self.__post_elements.get(SIDUSCONST.ANNOTATIONS)
            else None
        )
        dhandler = AstroSampleHandler(sdata=self.__sdata)
        #
        for sample in self.sampleids:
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
                    query_result_sample, anno_geom_key, dhandler, image_elements
                )
            # add sample image
            if SIDUSCONST.IMAGES in image_elements:
                astropathdb_logger.debug("parse images started")
                self.__sdata.images[
                    self.__label(SIDUSCONST.IMAGES)
                ] = SampleBaseImage(self).build_multiscale_datatree_image(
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
        if not reload and len(self.sampleids) == 1:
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
