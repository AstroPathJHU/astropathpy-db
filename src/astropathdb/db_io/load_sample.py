"""Methods to load AstroPath sample data into the ``spatialdata`` framework."""

from collections.abc import Mapping, Sequence
from types import MappingProxyType
from typing import Any, Self

import geopandas as gpd
import pandas as pd
from sidus.shared._constants import MODALITYCONST, SIDUSCONST, SpatialDataCONST
from sidus.utils._tables import add_table_from_dataframe
from sidus.utils.sdata_utils import sidus_element_label
from spatialdata import SpatialData
from spatialdata.models import PointsModel, ShapesModel

from astropathdb.db_io._sample_utils import (
    BasicSampleQueries,
    SampleBaseImage,
    SamplesToLoad,
    StructuredQuery,
)
from astropathdb.db_io.build_astrodb import AstroDB
from astropathdb.shared._constants import APDBREF
from astropathdb.shared._docs import _docstring

CELL_ELEMENTS = [
    SIDUSCONST.CELLS_BOUNDARIES,
    SIDUSCONST.CELLS_POSITIONS,
    SIDUSCONST.CELLS_TABLE,
]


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
        sampleid: str | int | list[str | int],
        **kwargs,
    ) -> None:
        super().__init__(*args, **kwargs)
        self.__sdata: SpatialData = sdata
        self.__elements: dict[str, SamplesToLoad] = {}
        #
        self._sampleids = sampleid
        self.parsed_init: dict[str, pd.DataFrame | gpd.GeoDataFrame | None] = {}

    @classmethod
    def from_astrodb(
        cls,
        sdata: SpatialData,
        astrodb: AstroDB,
        sampleid: str | int | list[str | int],
    ) -> Self:
        """Build an instance from a predefined :class:`.AstroDB`.

        Args:
            sdata: A :class:`~spatialdata.SpatialData` object to load the
                data into.
            astrodb: A :class:`.AstroDB` object to use as the source of the data.
            sampleid: A single or list of sampleids to load the data from.
        """
        # pylint: disable=protected-access
        inst = cls(
            database=astrodb.database,
            db_connection=astrodb._casjobs_urllib3_pool,  # noqa: SLF001
            sdata=sdata,
            sampleid=sampleid,
        )
        #
        for key in astrodb.wsi_dbs_metadata:
            if hasattr(astrodb, key):
                setattr(inst, key, getattr(astrodb, key))
        #
        inst.cellmeta = astrodb.cellmeta
        inst.metadata = astrodb.metadata
        inst.schema = astrodb.schema
        #
        return inst

    def samples(self, element: str) -> list[str]:
        """List of sampleids for the element to load."""
        if element == "cells":
            return list(
                {
                    v
                    for k in CELL_ELEMENTS
                    if k in self.__elements
                    for v in self.__elements[k].sampleids
                }
            )
        return self.__elements[element].sampleids

    def should_load(self, element: str) -> bool:
        """Whether or not to load the element."""
        if element == "cells":
            return any(self.__elements[elem].has_samples for elem in CELL_ELEMENTS)
        return self.__elements[element].has_samples

    def results_key(self, element: str) -> list[str]:
        """Results keys for the element."""
        return self.__elements[element].results_key

    def structured_query(self, element: str) -> StructuredQuery:
        """Returns a structured query for the element.

        Args:
            element (str): The element to query.

        Returns:
            A StructuredQuery object for the element.
        """
        return StructuredQuery(
            self,
            input_kwargs=self.__elements[element].input_kwargs,
            kind=element,
            sampleid=self.samples(element),
        )

    def _parse_element_inputs(self, **kwargs) -> None:
        for element_id, _input_kwargs in kwargs.items():
            self.__elements[element_id] = SamplesToLoad(
                self.__sdata,
                self._sampleids,
                element_id,
                _input_kwargs,
            )

    def _query_init_elements(self) -> list[StructuredQuery]:
        # get the initialize queries for elements requested
        queries = []
        #
        if self.should_load(SIDUSCONST.IMAGES):
            samples = self.samples(SIDUSCONST.IMAGES)
            queries += BasicSampleQueries(self, samples).image_dims_query
        if self.should_load("cells"):
            samples = self.samples("cells")
            queries += BasicSampleQueries(self, samples).cell_range_query
        if self.should_load(SIDUSCONST.ANNOTATIONS):
            queries += [self.structured_query(SIDUSCONST.ANNOTATIONS).query_string]
        #
        query_results = self.query(queries)
        if not isinstance(query_results, list):
            return [query_results]
        return query_results

    def _parse_init_queries(self, query_results: list[StructuredQuery]) -> None:
        """Parse the queries for the elements requested.

        Returns:
            A dictionary with the parsed results for each element.
        """
        #
        for query_result in query_results:
            #
            if self.results_key(SIDUSCONST.IMAGES)[0] in query_result.columns:
                self.parsed_init["ztypes"] = query_result
            elif self.results_key(SIDUSCONST.IMAGES)[1] in query_result.columns:
                self.parsed_init["zoom_dims"] = query_result
            elif self.results_key(SIDUSCONST.CELLS_BOUNDARIES)[0] in query_result.columns:
                self.parsed_init["cell_bounds"] = query_result
            else:
                self.parsed_init[SIDUSCONST.ANNOTATIONS] = query_result

    def _load_cells(
        self, sample: str, element: str
    ) -> tuple[list[pd.DataFrame], StructuredQuery]:
        #
        query_struct = self.structured_query(element)
        query = query_struct.query_by_cell_ranges(
            query_struct.query_string,
            cell_ranges=self.parsed_init["cell_bounds"],
            sample=sample,
        )
        #
        return self.query(query), query_struct

    def _add_cells_shapes(self, sample: str, element_id: str) -> None:
        #
        query_result, query_struct = self._load_cells(sample, element_id)
        geoms = pd.concat(query_result)
        geoms["cellid"] = geoms["cellid"].astype(str).astype(object)
        geoms = geoms.set_index("cellid").sort_index()
        if element_id == SIDUSCONST.CELLS_POSITIONS:
            geoms["radius"] = 5
        geoms = self.convert_to_geom(geoms, query_struct.keys["geometry_id"])
        _lbl = sidus_element_label(sample, element_id, sample_label=True)
        self.__sdata[_lbl] = ShapesModel.parse(
            geoms, transformations=SpatialDataCONST.DEF_SHAPE_TRANSFORMATIONS
        )

    def _load_cells_boundaries(self, sample: str, *_) -> None:
        """Load the cell boundaries into the shapes element.

        Args:
            sample: The sample to load the cell boundaries for.
        """
        self._add_cells_shapes(sample, SIDUSCONST.CELLS_BOUNDARIES)

    def _load_cells_positions(self, sample: str, *_) -> None:
        """Load the cell boundaries into the shapes element.

        Args:
            sample: The sample to load the cell boundaries for.
        """
        self._add_cells_shapes(sample, SIDUSCONST.CELLS_POSITIONS)

    def _load_cell_points(self, sample: str, cells: pd.DataFrame, pos_cols: list[str]) -> None:
        cols_to_drop = [col for col in cells.columns if col not in pos_cols]
        positions = cells.drop(columns=cols_to_drop)
        positions = positions.rename(
            columns=dict(zip(pos_cols, ["x", "y", "cellid"], strict=True))
        )
        points_label = sidus_element_label(sample, SIDUSCONST.CELLS_POINTS, sample_label=True)
        self.__sdata[points_label] = PointsModel.parse(
            positions,
            transformations=SpatialDataCONST.DEF_SHAPE_TRANSFORMATIONS,
        )

    def _astropath_keys(self) -> dict[str, dict[str, str]]:
        """Returns a dictionary of keys used in the Astropath database."""
        return {
            "db_expr_cols": self.cellmeta.expression_columns,
            "targets": self.cellmeta.expression_targets,
            "expr_bitvalues": dict(
                zip(
                    self.cellmeta.exprmarkers["target"],
                    self.cellmeta.exprmarkers["val"],
                    strict=True,
                )
            ),
            "ptype_values": dict(
                zip(
                    self.cellmeta.phenotype["phenotype"],
                    self.cellmeta.phenotype["ptype"],
                    strict=True,
                )
            ),
        }

    def _load_cells_table(self, sample: str, *_) -> None:
        #
        query_result, query_struct = self._load_cells(sample, "cells_table")
        #
        cells = pd.concat(query_result)
        cells["cellid"] = cells["cellid"].astype(str).astype(object)
        cells = cells.sort_values("cellid").reset_index(drop=True)
        #
        pos_cols = [*list(query_struct.keys["coordinate_ids"]), "cellid"]
        self._load_cell_points(sample, cells, pos_cols)
        #
        for region in [
            SIDUSCONST.CELLS_BOUNDARIES,
            SIDUSCONST.CELLS_POSITIONS,
            SIDUSCONST.CELLS_POINTS,
        ]:
            _label = sidus_element_label(sample, region, sample_label=True)
            if _label in self.__sdata or region == SIDUSCONST.CELLS_POINTS:
                cells["region"] = _label
                break
        #
        cells["batchid"] = self.metadata.samples.loc[
            self.metadata.samples["sampleid"] == sample, "batchid"
        ].values[0]
        #
        add_table_from_dataframe(
            self.__sdata,
            cells=cells,
            label=sidus_element_label(sample, MODALITYCONST.MIF_DATATYPE, sample_label=True),
            datatype=MODALITYCONST.MIF_DATATYPE,
            modality="astropath_mIF",
            merged_key=MODALITYCONST.MIF_MERGED_KEY,
            uns=self._astropath_keys(),
            **query_struct.keys,
        )
        cells_label = sidus_element_label(
            sample, MODALITYCONST.MIF_DATATYPE, sample_label=True
        )
        self.__sdata[cells_label].var["targets"] = self._astropath_keys()["targets"]

    def _load_annotations(self, sample: str, geom_key: str) -> None:
        #
        annos_sample = (
            self.parsed_init[SIDUSCONST.ANNOTATIONS]
            .loc[self.parsed_init[SIDUSCONST.ANNOTATIONS]["sampleid"] == sample]
            .reset_index(drop=True)
        )
        _lbl = sidus_element_label(str(sample), SIDUSCONST.ANNOTATIONS, sample_label=True)
        shape = self.convert_to_geom(annos_sample, geometry_id=geom_key)
        self.__sdata.shapes[_lbl] = ShapesModel.parse(
            shape,
            transformations=SpatialDataCONST.DEF_SHAPE_TRANSFORMATIONS,
        )

    def _load_image(self, sample: str, *_) -> None:
        #
        _lbl = sidus_element_label(sample, SIDUSCONST.IMAGES, sample_label=True)
        #
        zoom_dim = self.parsed_init["zoom_dims"].loc[
            self.parsed_init["zoom_dims"]["sampleid"] == sample,
            ["max_x", "max_y"],
        ]
        #
        self.__sdata[_lbl] = SampleBaseImage(self, sample).build_multiscale_datatree_image(
            [
                zoom_dim,
                self.parsed_init["ztypes"],
            ]
        )

    def load_element(self, element: str) -> None:
        """Load the element into the :class:`~spatialdata.SpatialData` object.

        Args:
            element: The element to load.
        """
        #
        if not self.should_load(element):
            return
        #
        if element == SIDUSCONST.ANNOTATIONS:
            geom_key = self.structured_query(SIDUSCONST.ANNOTATIONS).keys["geometry_id"]
        else:
            geom_key = None
        #
        for sample in self.samples(element):
            getattr(self, f"_load_{element}")(sample, geom_key)

    def load_astrosample(
        self,
        *,
        image: bool,
        annotations: bool,
        cells_table: bool,
        cells_positions: bool,
        cells_boundaries: bool,
    ) -> None:
        """Load sample data into the :class:`~spatialdata.SpatialData` framework.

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
        self._parse_element_inputs(
            image=image,
            annotations=annotations,
            cells_table=cells_table,
            cells_positions=cells_positions,
            cells_boundaries=cells_boundaries,
        )
        self._parse_init_queries(self._query_init_elements())
        #
        for element in self.__elements:
            self.load_element(element)


# pylint: disable=inconsistent-return-statements
@_docstring.interpd  # noqa: RET503
def load_astrosample(
    sampleid: int | str | Sequence[int | str],
    sdata: SpatialData | None = None,
    astrodb: AstroDB | None = None,
    database: str | None = None,
    *,
    image: bool = True,
    annotations: bool | Mapping[str, Any] = True,
    cells_positions: bool | Mapping[str, Any] = MappingProxyType({}),
    cells_boundaries: bool | Mapping[str, Any] = MappingProxyType({}),
    cells_table: bool | Mapping[str, Any] = MappingProxyType({}),
) -> SpatialData | None:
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
    astrosample = AstroSample.from_astrodb(sdata=sdata, astrodb=astrodb, sampleid=sampleid)
    astrosample.load_astrosample(
        image=image,
        annotations=annotations,
        cells_table=cells_table,
        cells_positions=cells_positions,
        cells_boundaries=cells_boundaries,
    )
    #
    if new_sdata:
        return sdata
