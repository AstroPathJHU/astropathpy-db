"""Functions to load AstroPath data as a SpatialData object"""

from collections.abc import Mapping
from copy import deepcopy
import math
from typing import Optional, Any
from types import MappingProxyType

from spatialdata import SpatialData
import pandas

from .build_astrodb import AstroDB
from .load_astrosample_utils.astrosample_utils import (
    AstroSampleHandler,
    AstroImageHandler,
)
from .load_astrosample_utils.samplebase import SampleBase, SampleBaseImage
from ..shared._constants import (
    APDCONST,
    APDBTCONST,
)
from ..shared._docs import _docstring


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
    :meth:`~.AstroSampleHandler.lookup_element` method which can be used to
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
        self.__element_keys = {
            APDCONST.IMAGES: "level",
            "images_2": "ztype",
            APDCONST.CELLS_BOUNDARIES: "max_cellid",
        }

    @classmethod
    def from_astrodb(cls, sdata: SpatialData, astrodb, sampleid: int):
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
        return [
            f"""
            SELECT DISTINCT {APDBTCONST.X}, {APDBTCONST.Y}, {APDBTCONST.LEVEL}
            FROM {APDBTCONST.DBO}.{APDBTCONST.ZOOMC}
            WHERE {APDBTCONST.SAMPLEID} = {self.sampleid}""",
            f"""SELECT DISTINCT {APDBTCONST.ZTYPE}
            FROM {APDBTCONST.DBO}.{APDBTCONST.ZOOMC}
            WHERE {APDBTCONST.SAMPLEID} = {self.sampleid}
            """,
        ]

    def _cell_range_query(self) -> list:
        """
        Returns a list of one query for the max and min cellid in a sample.

        Note:
            Returns the strings for the query not the results.
        """
        return [
            f"""
            SELECT max(cellid) max_cellid, min(cellid) min_cellid
            FROM dbo.cellzindex
            WHERE sampleid={self.sampleid}
            """,
        ]

    def _build_element_query(
        self,
        element: str,
        input_kwargs_mapping: Optional[Mapping[str, Any]] = MappingProxyType(
            {}
        ),
    ):

        default_arg_dict = deepcopy(APDCONST.ELEMENT_DEFAULTS[element])
        input_kwargs_mapping = dict(input_kwargs_mapping)
        #
        if element == APDCONST.CELLS_BOUNDARIES:
            default_arg_dict["region_id"] = f"{self.sampleid} as sampleid"
        # parse elementwise defaults into input kwargs
        kwargs_defs = default_arg_dict.get("kwargs", {})
        kwargs = {**kwargs_defs, **input_kwargs_mapping.pop("kwargs", {})}
        input_kwargs_mapping = {**default_arg_dict, **input_kwargs_mapping}
        del input_kwargs_mapping["kwargs"]
        #
        self.__element_keys[element] = {}
        # parse the columns argument if passed
        cols = input_kwargs_mapping.pop("columns")
        for item in APDCONST.REQUIRED_COLUMNS[element]:
            #
            item_value = (
                self.cellmeta.expression_columns
                if item == "expression_ids"
                and not input_kwargs_mapping.get(item)
                else input_kwargs_mapping.pop(item, None)
            )
            #
            self.__element_keys[element][item] = item_value
            #
            if isinstance(item_value, list):
                cols += tuple(i for i in item_value if i not in cols)
            elif item_value and item_value not in cols:
                cols += (item_value,)
        #
        self.__element_keys[element]["label"] = input_kwargs_mapping.pop(
            "label", self.__label(element)
        )
        #
        if (
            kwargs.get("sampleid")
            and kwargs["sampleid"]["sampleid"] == "<self>"
        ):
            kwargs["sampleid"]["sampleid"] = self.sampleid
        #
        if kwargs.get("ptype"):
            kwargs["ptype"] = self.update_ptype_filter(kwargs["ptype"])
        #
        return self.load_query_init(*cols, **input_kwargs_mapping, **kwargs)

    def _handle_init_element_queries(self, elements: list[Any]):
        """ """
        #
        queries = self._image_dims_query() if elements[0][0] else []
        queries += self._cell_range_query() if elements[1][0] else []
        #
        queries += [
            self._build_element_query(
                element=element_id, input_kwargs_mapping=input_kwargs_mapping
            )
            for condition, _, element_id, input_kwargs_mapping in elements[2:]
            if condition
        ]
        #
        return self.query(queries)

    def __label(self, label_type):
        return APDCONST.LABEL_SPACER.join(
            (APDCONST.SAMPLE_LABEL, str(self.sampleid), label_type)
        )

    def _build_cells_boundaries_query(
        self,
        cellid_range: pandas.DataFrame,
        input_kwargs_mapping: Optional[Mapping[str, Any]] = MappingProxyType(
            {}
        ),
    ):
        """
        Parse the cell boundaries queries into 20 separate queries for speed.

        The cell boundaries take longer to query. To improve the speed
        we parse the cell boundaries into 20 queries based on the cellid range
        for the sample and pass those in parallel.
        """
        #
        sql = self.print_sql(
            self._build_element_query(
                APDCONST.CELLS_BOUNDARIES, input_kwargs_mapping
            ),
            as_string=True,
        )
        #
        min_cellid = cellid_range.loc[0, "min_cellid"]
        max_cellid = cellid_range.loc[0, "max_cellid"]
        step_size = math.ceil((max_cellid - min_cellid) / 20)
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

    def _parse_load_elements_results(
        self,
        query_results: list,
        cells_boundaries_kwargs: Optional[Mapping[str, Any]] = MappingProxyType(
            {}
        ),
    ):
        #
        image_elements = {}
        dhandler = AstroSampleHandler(sdata=self.__sdata, astrodb=self)
        #
        if not isinstance(query_results, list):
            query_results = [query_results]
        #
        for query_result in query_results:
            #
            cols = query_result.columns
            # get image query dims results
            if self.__element_keys[APDCONST.IMAGES] in cols:
                image_elements[APDCONST.IMAGES] = query_result
            elif self.__element_keys["images_2"] in cols:
                image_elements["ztypes"] = query_result
            # add cell tables
            elif (
                self.__element_keys.get(APDCONST.CELLS_TABLE)
                and self.__element_keys.get(APDCONST.CELLS_TABLE)[
                    "coordinate_ids"
                ][0]
                in cols
            ):
                dhandler.add_table_from_dataframe(
                    query_result,
                    **self.__element_keys.get(APDCONST.CELLS_TABLE),
                )
            # add annotations
            elif (
                self.__element_keys.get(APDCONST.ANNOTATIONS)
                and self.__element_keys.get(APDCONST.ANNOTATIONS)["geometry_id"]
                in cols
            ):
                keys = self.__element_keys.get(APDCONST.ANNOTATIONS)
                dhandler.add_astro_shape(
                    self.convert_to_geom(
                        query_result, geometry_id=keys["geometry_id"]
                    ),
                    label=keys["label"],
                )
            # add cells positions
            elif (
                self.__element_keys.get(APDCONST.CELLS_POSITIONS)
                and self.__element_keys.get(APDCONST.CELLS_POSITIONS)[
                    "geometry_id"
                ]
                in cols
            ):
                keys = self.__element_keys.get(APDCONST.CELLS_POSITIONS)
                query_result["radius"] = 5
                dhandler.add_astro_shape(
                    self.convert_to_geom(
                        query_result, geometry_id=keys["geometry_id"]
                    ),
                    label=keys["label"],
                )
            # add cells boundaries
            elif self.__element_keys.get(APDCONST.CELLS_BOUNDARIES) in cols:
                query_result = self.query(
                    self._build_cells_boundaries_query(
                        query_result, cells_boundaries_kwargs
                    )
                )
                keys = self.__element_keys.get(APDCONST.CELLS_BOUNDARIES)
                dhandler.add_astro_shape(
                    self.convert_to_geom(
                        pandas.concat(query_result).reset_index(drop=True),
                        geometry_id=keys["geometry_id"],
                    ),
                    label=keys["label"],
                )
        # add sample image
        if APDCONST.IMAGES in image_elements:
            self.__sdata.images[
                self.__label(APDCONST.IMAGES)
            ] = SampleBaseImage(self).build_multiscale_datatree_image(
                [image_elements[APDCONST.IMAGES], image_elements["ztypes"]]
            )
        #

    def load_astrosample_data(
        self,
        image: Optional[bool] = True,
        annotations: Optional[bool] = True,
        cells_table: Optional[bool] = True,
        cells_positions: Optional[bool] = True,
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
            cells_table: Defaults to True.
            cells_positions: Defaults to True.
            cells_boundaries: Defaults to False.
            annotations_kwargs: Defaults to MappingProxyType({}).
            cells_table_kwargs: Defaults to MappingProxyType({}).
            cells_positions_kwargs: Defaults to MappingProxyType( {} ).
            cells_boundaries_kwargs: Defaults to MappingProxyType( {} ).
        """
        elements = [
            (image, self.__sdata.images, APDCONST.IMAGES, {}),
            (
                cells_boundaries,
                self.__sdata.shapes,
                APDCONST.CELLS_BOUNDARIES,
                cells_boundaries_kwargs,
            ),
            (
                annotations,
                self.__sdata.shapes,
                APDCONST.ANNOTATIONS,
                annotations_kwargs,
            ),
            (
                cells_table,
                self.__sdata.tables,
                APDCONST.CELLS_TABLE,
                cells_table_kwargs,
            ),
            (
                cells_positions,
                self.__sdata.shapes,
                APDCONST.CELLS_POSITIONS,
                cells_positions_kwargs,
            ),
        ]
        #
        if not reload:
            dhandler = AstroSampleHandler(sdata=self.__sdata, astrodb=self)
            elements = [
                (
                    (
                        False
                        if dhandler.lookup_element(
                            element, element_id, self.sampleid
                        )
                        and "label" not in kwargs
                        else condition
                    ),
                    element,
                    element_id,
                    kwargs,
                )
                for condition, element, element_id, kwargs in elements
            ]
        #
        query_results = self._handle_init_element_queries(elements)
        self._parse_load_elements_results(
            query_results, cells_boundaries_kwargs
        )


# pylint: disable=inconsistent-return-statements
@_docstring.interpd
def load_astrosample(
    sampleid: int,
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


def add_astro_shape(sdata, **kwargs):
    """
    Add shapes with the current image coordinate systems.

    Runs :meth:`spatialdata.models.ShapesModel.parse` and assigns
    the shape to the :class:`~spatialdata.SpatialData`, then adds the
    coordinate systems for the current :attr:`~.AstroSample.sampleid`.

    .. seealso::

        :meth:`.AstroSampleHandler.add_astro_shape`
    """
    AstroSampleHandler(sdata=sdata).add_astro_shape(**kwargs)


def crop_astro_image(*args, **kwargs):
    """
    Crop an image from a :class:`~spatialdata.SpatialData` dask image.

    Args:
        sdata: :class:`~spatialdata.SpatialData` object
        element_id: name of element in sdata to crop
        bb: The bounding box to get (xmin, ymin, xmax, ymax).
            Defaults to None to get the whole image.
        scale: Specify a scale to use. Defaults to None and auto generates the
            best scale to use based on viewport size and optimal image size
            of 1024x1024.
        h: The height of the view port (defaults to 3)
        w: The width of the view port (defaults to 3)
        dpi: The dpi of the view port (defaults to 300)
        default_coordinate_system: Base coordinate system for coordinates.
            Defaults to "scale0".

    Returns:
        A Dask array of the image

    .. seealso::

        :meth:`.AstroImageHandler.crop_image`
        :meth:`.AstroImageHandler.color_transformation`
    """
    _cropped_img, _ = AstroImageHandler().crop_image(*args, **kwargs)
    #
    return _cropped_img


def color_transformation(*args, **kwargs):
    """
    Apply color transfomations on :class:`~spatialdata.SpatialData` dask image.

    Args:
        image: A dask image to perform color transformation on
        cmap: A color map c x 3, where len(c) is greater than or equal to
            number of channels in the image.
        ctransform: Defaults to "linear". Can also use 'sinh'.
        ctransform_kwargs: Defaults to {}. For 'sinh', allows 'scaling' (150),
            'contrast' (1), and 'epsilon'(1e-6) inputs.

    Returns:
        A Dask array of the rgb image, use `img.compute()` to compute

    .. seealso::

        :meth:`.AstroImageHandler.crop_image`
        :meth:`.AstroImageHandler.color_transformation`
    """
    return AstroImageHandler().color_transformation(*args, **kwargs)
