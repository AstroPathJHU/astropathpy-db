"""
Build a spatial sample object.
"""

from typing import Optional, Union
import re

from anndata import AnnData
from pandas import DataFrame
import shapely
from spatialdata import SpatialData
from spatialdata.transformations import set_transformation, get_transformation
from spatialdata.models import ShapesModel, Image2DModel
from spatialdata.transformations.transformations import Identity
import xarray

from .astropath.imagetools import ImageBase
from .astropath.resolution_mapping import BoundingBox
from ..shared._constants import (
    DCONST,
    APDCONST,
    IMGCONST,
    APDBTCONST,
    SQLTYPECONST,
)


class AstroSample(BoundingBox, SpatialData):
    """This is the base class for AstroPath sample data.

    The class inherits from :class:`~spatialdata.SpatialData` to seemlessly
    adopt the framework and provides methods to load AstroPath image,
    annotation, and cell data into the object. By default no data will be
    loaded. Data can then be loaded with :meth:`~.AstroSample.load_image`,
    :meth:`~.AstroSample.load_annotations`, and
    :meth:`~.AstroSample.load_cell_tables`. To automatically load all data for a
    sample on intialization use the ``autoload`` option.

    When using the provided methods for loading the data, the data will be
    labeled in the object by prepending the data with the unique sample
    specifier: "sampleid\\_\\ :attr:`.AstroSample.sampleid`" and followed by a
    unique element description. The class will then use the unique sample
    specifier and element description for referencing the elements in more
    advanced methods. Examples of some common labels are provided in the
    :meth:`~.AstroSample.lookup_element` method which can be used to lookup
    items in one of the elements (:attr:`~spatialdata.SpatialData.images`,
    :attr:`~spatialdata.SpatialData.shapes`,
    :attr:`~spatialdata.SpatialData.tables` for a sample.

    Args:
        autoload: Automatically load all sample data from the
            database for the input :attr:`~.AstroSample.sampleid`".
    """

    def __init__(
        self,
        *args,
        autoload: Optional[bool] = False,
        resolution: Optional[int] = None,
        **kwargs,
    ):
        #
        super().__init__(*args, **kwargs)
        #
        if autoload:
            self.load_image(resolution=resolution)
            self.load_annotations()

    def lookup_element(
        self,
        element,
        label: Optional[str] = "",
        sampleid: Optional[Union[str, int]] = None,
    ) -> list:
        """
        Lookup an ``element`` for a ``sampleid`` with a ``label``.

        :class:`.AstroSample` labels the elements by prefixing with
        "sampleid\\_\\ :attr:`.AstroSample.sampleid`\\_<element_identifier>".
        We can then lookup sample specific elements with this method.
        Below are examples of different elements with this label format.

        Default Images Labels:
            - "sampleid\\_\\ :attr:`.AstroSample.sampleid`\\_image\\_
              \\ :attr:`~.ResolutionLevel.level`"
            - EX: "sampleid_1_image_4"

        Default Annotations Labels:
            - "sampleid\\_\\ :attr:`.AstroSample.sampleid`\\_\\annotations"
            - EX: "sampleid_1_annotations"

        Default Cells Labels:
            - "sampleid\\_\\ :attr:`.AstroSample.sampleid`\\_\\cell_geoms"
            - "sampleid\\_\\ :attr:`.AstroSample.sampleid`\\_\\cell_points"
            - "sampleid\\_\\ :attr:`.AstroSample.sampleid`\\_\\cell_geoms"

        .. note::

            Spaces in annotation names from the database are replaced with
            "-".

        Args:
            element: The spatial data element to perform the lookup on
                (EX: 'images', 'shapes', 'tables').
            label: A specific :class:`.AstroSample` label (EX: "_images_",
                "_rgb_", "_cell_geoms", "_annotations", ...).
            sampleid: By default, the lookup is performed using the
                current :attr:`~.AstroSample.sampleid`, passing a
                sampleid will lookup keys for that sample instead.

        .. seealso::

            The label schema is used by
            :meth:`~.AstroSample.load_image`,
            :meth:`~.AstroSample.load_annotations`, and
            :meth:`~.AstroSample.load_cell_tables`

        Returns:
            A list of all matching keys.
        """
        if sampleid is None:
            sampleid = self.sampleid
        searchable = re.compile(
            APDCONST.LABEL_SPACER.join(
                (APDCONST.SAMPLE_LABEL, str(sampleid), label)
            )
        ).match
        return list(filter(searchable, list(element.keys())))

    def add_astro_image(self, image, label, dims=None, transformations=None):
        """
        Add an image with specified coordinate systems.

        This is useful for adding altered images to the object.
        """
        if dims is None:
            if not isinstance(image, xarray.DataArray):
                dims = IMGCONST.SPATIAL_IMAGE_DIMS
        #
        if transformations is None:
            transformations = {
                str(self.resolution.level): Identity(),
                DCONST.SPATIALDATA_GLOBAL_COORD_SYS: self.global_transformation,
            }
        #
        self.images[label] = Image2DModel.parse(
            image, dims=dims, transformations=transformations
        )

    def load_image(
        self, *args, resolution=None, keep_image: bool = False, **kwargs
    ):
        """
        Load an image into the :attr:`~spatialdata.SpatialData.images` element.

        Labels for the loaded images are formatted as indicated in
        :meth:`~.AstroSample.lookup_element`.

        The image data is always loaded at the :attr:`~.BoundingBox.resolution`
        setting for the :class:`.AstroSample` object. To change the
        :attr:`~.BoundingBox.resolution`, simply pass a ``resolution`` as input
        to the method. Valid resolution levels are 1-9 (9: true magnifcation
        (.5 um / pixel), 8: 1/2, ... 1: 1/256).

        Additionally a bounding box for the image can be supplied by passing
        ``x`` and/or ``y`` input into :meth:`~.AstroSample.load_image`.  By
        default ``x`` or ``y`` values are interpreted as 'tiles' coordinates
        (see :ref:`zoomC table<zoomc_schema>` for more details about tiles).
        Coordinates can also be passed as 'pixels' by setting the
        ``coords_type`` to 'pixels`.

        For more details on how resolutions and bounding boxes are handled,
        refer to :class:`.BoundingBox`.

        A transformation to and from the 'global' coordinate systems for the
        images are stored in the ``coordinate_systems`` for the object,
        transformations are generated for all shapes when a new image is
        loaded. See the ``spatialdata`` documentation for more details on
        how to manage the ``coordinate systems``.

        .. warning::

            The image formatting will change to reference as a lazy loaded
            multi-scale image and resolution settings will be automatically
            defined based on subsetted regions.

        Args:
            resolution: The resolution level to query at. Valid resolution
                levels are 1-9 (9: true magnifcation (.5 um / pixel),
                8: 1/2, ... 1: 1/256).
            keep_image: Whether or not to keep any previously loaded images
                for the active sample in the object.
            **kwargs: keyword arguments for :meth:`~.ImageBase.query_image`
                and :meth:`~.AstroSample.query`.

        .. seealso::

            For details on ``kwargs`` see :meth:`~.ImageBase.query_image`
            and :meth:`~.AstroSample.query`.
        """
        #
        if not keep_image:
            for key in self.lookup_element(
                self.images,
                APDCONST.LABEL_SPACER.join(
                    (APDCONST.IMAGES_LABEL, str(self.resolution.level))
                ),
            ):
                del self[key]
            for key in self.lookup_element(
                self.images,
                APDCONST.LABEL_SPACER.join(
                    (APDCONST.RGBS_LABEL, str(self.resolution.level))
                ),
            ):
                del self[key]
        #
        if resolution is not None:
            self.resolution = resolution
        #
        image_inst = ImageBase.from_astrosample(self)
        #
        img = image_inst.query_and_stitch_image(*args, **kwargs)
        self.bb = image_inst.bb
        self.sql = image_inst.sql
        #
        label = APDCONST.LABEL_SPACER.join(
            (
                APDCONST.SAMPLE_LABEL,
                str(self.sampleid),
                APDCONST.IMAGES_LABEL,
                str(self.resolution.level),
            )
        )
        #
        self.add_astro_image(img, label=label)
        #
        self[label].assign_attrs(bounding_box=self.bb)
        #
        # for each shape add the new coordinate system
        #
        for key in self.lookup_element(self.shapes):
            set_transformation(
                self.shapes[key],
                self.global_transformation.inverse(),
                to_coordinate_system=str(self.resolution.level),
            )

    def _add_image_coordinate_systems_to_shapes(self, shape):
        # Only used when adding new shapes... should likely be removed
        # in favor of the 'transformations' argument in
        # ShapesModel.parse.
        for coordinate_system in self.coordinate_systems:
            #
            # skip global b/c that is the base coordinate system
            #
            if coordinate_system == DCONST.SPATIALDATA_GLOBAL_COORD_SYS:
                continue
            #
            # find the image that corresponds to this coordinate system
            #
            for key in self.lookup_element(self.images, APDCONST.IMAGES_LABEL):
                transformations = get_transformation(
                    self.images[key], get_all=True
                )
                if coordinate_system in transformations:
                    #
                    # add that coordinate system to the input
                    # shapes
                    #
                    set_transformation(
                        self.shapes[shape],
                        transformations[
                            DCONST.SPATIALDATA_GLOBAL_COORD_SYS
                        ].inverse(),
                        to_coordinate_system=str(coordinate_system),
                    )

    def add_astro_shape(
        self, shape, label, with_coordinate_systems: bool = True, **kwargs
    ):
        """
        Add shapes with the current image coordinate systems.

        Runs :meth:`spatialdata.models.ShapesModel.parse` and assigns
        the shape to the :class:`.AstroSample`, then adds the coordinate
        systems for the current :attr:`~.AstroSample.sampleid`.

        Args:
            shape: The geometry data to parse (see
                :meth:`spatialdata.models.ShapesModel.parse` for details
                on input).
            label: The label to use for the geometry in the
                :class:`.AstroSample`.
            with_coordinate_systems: Logical for whether or not to add the
                coordinate transformations that exist for the current
                :attr:`~.AstroSample.sampleid`. Note that this option may be
                removed due to redundancy with the direct assignment
                implmentation from ``SpatialData``.
            **kwargs: Keyword arguments passed to
                :meth:`spatialdata.models.ShapesModel.parse`.


        """
        self.shapes[label] = ShapesModel.parse(shape, **kwargs)
        if with_coordinate_systems:
            self._add_image_coordinate_systems_to_shapes(label)

    def load_annotations(
        self,
        *columns,
        instance_id: Optional[str] = APDBTCONST.LNAME,
        geometry_id: Optional[str] = APDBTCONST.GANNO,
        label: str = None,
        **kwargs,
    ):
        """
        Load annotations and add the image coordinate systems to instance.

        Annotations are stored in :attr:`~spatialdata.SpatialData.shapes`.
        Labels for the loaded annotations are formatted as indicated in
        :meth:`~.AstroSample.lookup_element`, with the default label
        "annotations". The annotations are then always stored in the
        'global' coordinate system and additional coordinate
        systems for new sample images are added when the images are loaded.

        This method and :meth:`~.AstroSample.load_cell_tables` have similar
        APIs for customizing/subsetting data when loading. Briefly, the
        methods use positional arguments as "columns" to subset and take
        optional ``table_name``, ``where``, ``top_n``, and ``sql`` inputs
        (described in :meth:`~.SampleBase._load_query_init`). By default, the
        ``table_name`` for the method is the :ref:`annotations_schema`, the
        documentation on that table includes a list of all columns in the
        table.

        We also apply a set of dynamic filters to the query using
        :meth:`~.AstroSample.add_sql_filters` for ``lname`` and
        ``sampleid``. To exclude some annotations generated for data
        processing and to subset on the current :attr:`~.AstroSample.sampleid`
        respecitvely. These filters are readily modifable by passing
        keyword\\:mapping arguments. For example, to filter on 'tumor' use
        ``lname = {'lname':'Tumor'}``.

        By default, the method runs the following query:
            |  select sampleid, lname, ganno.STAsBinary() as ganno
            |  from dbo.Annotations
            |  where sampleid in ({self.sampleid})
            |  and lname not in ('SegError', 'outline')

        The output is converted to a :class:`~geopandas.GeoDataFrame` which
        is subsequently added to the :class:`.AstroSample` with
        :meth:`.AstroSample.add_astro_shape`, adding the image coordinate
        systems for the current :attr:`~.AstroSample.sampleid` in the process.

        Args:
            *columns: Columns to return in the query, the default columns
                are the ``instance_id``, ``geometry_id``, and
                :attr:`~.AstroSample.sampleid`.
            label: The label for the element which will be appended according
                to :meth:`~.AstroSample.lookup_element` (Defaults to
                "annotations").
            instance_id: The column from the database to use as the label
                to differentiate annotations (Defaults to "lname" if
                the ``table_name`` is ``None`` or ``"annotations"``).
            geometry_id: The column to use as the geometry for the layer
                (Defaults to "ganno"). If an ``sql`` parameter is passed
                the code will still use this argument with
                :meth:`~.AstroSample.convert_to_geom` to convert the column to
                a :class:`~geopandas.GeoDataFrame`.
            **kwargs: keyword arguments for
                :meth:`~.SampleBase._load_query_init` as well as
                mappings for the ``sampleid`` and ``lname`` filters.

        Note:
            If trying to select annotations from tables other than the
            :ref:`annotations_schema`, be sure to add a
            ``instance_id``, ``table_name`` and ``geometry_id``.

        .. seealso::

            :meth:`~.SampleBase._load_query_init`:
                - For details on the generic arguments ``table_name``,
                  ``where``, ``top_n``, and ``sql``
            :meth:`~.AstroSample.add_sql_filters`:
                - For details on the mapping filters.
            Examples of loading annotations:
                - :ref:`load_annotations_with_astrosample_example`
        """
        for item in (instance_id, geometry_id):
            if item not in columns:
                columns += (item,)
        #
        kwargs.setdefault(APDCONST.TABLE_NAME, APDBTCONST.ANNOTATIONS)
        if kwargs[APDCONST.TABLE_NAME] == APDBTCONST.ANNOTATIONS:
            kwargs.setdefault(
                APDBTCONST.LNAME, APDCONST.FILTER_DEFAULTS[APDBTCONST.LNAME]
            )
        #
        q = self._load_query_init(*columns, **kwargs)
        #
        anno_obj = self.gquery(q, geometry_id=geometry_id)
        #
        if label is None:
            label = APDCONST.ANNOTATIONS_LABEL
        #
        self.add_astro_shape(
            anno_obj,
            APDCONST.LABEL_SPACER.join(
                (APDCONST.SAMPLE_LABEL, str(self.sampleid), label)
            ),
        )

    def _add_cell_geometries(self, cells, **_):  # , append
        """ """
        if isinstance(
            cells[SQLTYPECONST.GEOMETERY][0], shapely.geometry.point.Point
        ):
            cells[APDCONST.RADIUS_LABEL] = 0.03
            label = APDCONST.LABEL_SPACER.join(
                (
                    APDCONST.SAMPLE_LABEL,
                    str(self.sampleid),
                    APDCONST.CELLS_POINTS_LABEL,
                )
            )
        else:
            label = APDCONST.LABEL_SPACER.join(
                (
                    APDCONST.SAMPLE_LABEL,
                    str(self.sampleid),
                    APDCONST.CELLS_GEOMETRIES_LABEL,
                )
            )
        #
        if label in self.shapes:
            del self.shapes[label]
        #
        self.add_astro_shape(cells, label)

    def load_cell_tables(
        self,
        *columns,
        region_id: Optional[str] = APDBTCONST.SAMPLEID,
        instance_id: Optional[str] = APDBTCONST.CELLID,
        coordinate_ids: Optional[list[str]] = None,
        expression_ids: Optional[list[str]] = None,
        **kwargs,
    ):
        """
        Load cells from the database to instance.

        Cells are stored in :attr:`~spatialdata.SpatialData.tables`.
        Labels for the loaded cells are formatted as indicated in
        :meth:`~.AstroSample.lookup_element`, with the default label
        "mIF".

        This method and :meth:`~.AstroSample.load_annotations` have similar
        APIs for customizing/subsetting data when loading. Briefly, the
        methods use positional arguments as "columns" to subset and take
        optional ``table_name``, ``where``, ``top_n``, and ``sql`` inputs
        (described in :meth:`~.SampleBase._load_query_init`). By default,
        the ``table_name`` for the method is the :ref:`celltag_schema`, the
        documentation on that table includes a list of all columns in the
        table.

        We also apply a set of dynamic filters to the query using
        :meth:`~.AstroSample.add_sql_filters` for the ``sampleid``.
        To subset on the current :attr:`~.AstroSample.sampleid`. Filters
        can be added as the optional ``where`` clause or using mappings
        for ``ptype`` (see :meth:`~.SampleBase._update_ptype_filter` for
        details) as well as blah blah blah.
        These filters are readily modifable by passing
        keyword\\:mapping arguments. For example, to filter on 'Tumor' cells
        we can use ``ptype = {'phenotype':'Tumor'}``.

        By default, the method runs the following query:
            |  select sampleid, cellid, px, py, ptype, exprphenotype, C...
            |  from dbo.CellTag
            |  where sampleid in ({self.sampleid})

        The output is converted to a :class:`~anndata.AnnData` which
        is subsequently added to the :class:`.AstroSample` with
        :meth:`spatialdata.models.TableModel.parse`, setting the region
        key to the 'sampleid'.

        Args:
            *columns: Columns to return in the query, the default columns
                are the ``instance_id``, ``region_id``, and
                :attr:`~.AstroSample.sampleid`.
            region_id: The column from the database table to use for the
                :attr:`~spatialdata.models.TableModel.REGION_KEY` (Defaults to
                'sampleid').
            instance_id: The column database table to use for the
                :attr:`~spatialdata.models.TableModel.INSTANCE_KEY` (Defaults
                to 'cellid').
            coordinate_ids: A list of coordinate columns to use
                (Defaults to 'px', 'py')
            expression_ids: A list of expression columns to use in the
                :class:`~anndata.AnnData` (Defaults to all expression columns
                in :ref:`celltag_schema`).
            **kwargs:  keyword arguments for
                :meth:`~.SampleBase._load_query_init` as well as
                mappings for the ``sampleid`` and ``lname`` filters.

        Note:
            If trying to select cell data from tables other than the
            :ref:`celltag_schema`, be sure to add a
            ``instance_id``, ``table_name`` and ``geometry_id``.

        .. seealso::

            :meth:`~.SampleBase._load_query_init`:
                - For details on the generic arguments ``table_name``,
                  ``where``, ``top_n``, and ``sql``
            :meth:`~.AstroSample.add_sql_filters`:
                - For details on the mapping filters.
            Examples of loading cell tables:
                - :ref:`load_cells_with_astrosample_example`
        """
        #
        kwargs.setdefault(APDCONST.TABLE_NAME, APDBTCONST.CELLTAG)
        #
        if APDBTCONST.PTYPE in kwargs:
            kwargs[APDBTCONST.PTYPE] = self._update_ptype_filter(
                kwargs[APDBTCONST.PTYPE]
            )
        #
        if len(columns) == 0:  # default columns
            columns = (APDBTCONST.PTYPE, APDBTCONST.EXPRPHENOTYPE)
        #
        # require columns
        # (could define subset of 'expression_columns' to query)
        #
        if expression_ids is None:
            expression_ids = self.cellmeta.expression_columns
        if coordinate_ids is None:
            coordinate_ids = APDBTCONST.CELL_POSITIONS
        #
        for item in tuple(
            [
                instance_id,
                region_id,
            ]
            + coordinate_ids
            + expression_ids
        ):
            if item not in columns:
                columns += (item,)
        #
        q = self._load_query_init(*columns, **kwargs)
        #
        cells = self.query(q)
        # convert to strings
        for spatial_ids in (region_id, instance_id):
            cells[spatial_ids] = cells[spatial_ids].astype(str)
        #
        # self.tables[APDCONST.CELLS_TABLE_LABEL] =
        return AnnData(
            X=cells[self.cellmeta.expression_columns].to_numpy(),
            obs=cells.drop(
                columns=self.cellmeta.expression_columns
                + APDBTCONST.CELL_POSITIONS
            ).set_index(instance_id),
            var=DataFrame(index=self.cellmeta.expression_columns),
            obsm={
                DCONST.SPATIAL_UNS_KEY: cells[
                    APDBTCONST.CELL_POSITIONS
                ].to_numpy()
            },
        )
