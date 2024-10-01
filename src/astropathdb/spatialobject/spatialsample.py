"""
Build a spatial sample object.
"""

from typing import Optional, Union
import re

from anndata import AnnData
from pandas import DataFrame, concat
from spatialdata import SpatialData
from spatialdata.transformations import set_transformation, get_transformation
from spatialdata.models import ShapesModel, Image2DModel, TableModel
from spatialdata.transformations.transformations import Identity
import xarray

from .astropath.imagetools import ImageBase
from .astropath.resolution_mapping import BoundingBox
from ..shared._constants import (
    DCONST,
    APDCONST,
    IMGCONST,
    APDBTCONST,
    SQLQCONST,
)
from ..shared._docs import _docstring


@_docstring.interpd
class AstroSample(BoundingBox, SpatialData):
    """This is the base class for AstroPath sample data.

    The class inherits from :class:`~spatialdata.SpatialData` to seemlessly
    adopt the framework and provides methods to load AstroPath image,
    annotation, and cell data into the object. By default no data will be
    loaded. Data can then be loaded with :meth:`~.AstroSample.load_image`,
    :meth:`~.AstroSample.load_annotations`, and
    :meth:`~.AstroSample.load_cell_table`. To automatically load all data for a
    sample on intialization use the ``autoload`` option.

    When using the provided methods for loading, the data will be
    labeled in the object by prepending the element with the unique sample
    specifier: "sampleid\\_\\ :attr:`.AstroSample.sampleid`", followed by a
    unique element description. The package will use the unique sample
    specifier and element description for referencing the elements later.
    Examples of some common labels are provided in the
    :meth:`~.AstroSample.lookup_element` method which can be used to lookup
    items in one of the elements (:attr:`~spatialdata.SpatialData.images`,
    :attr:`~spatialdata.SpatialData.shapes`,
    :attr:`~spatialdata.SpatialData.tables` for a sample.

    Args:
        %(BoundingBox:args)s
        autoload: Automatically load all sample data from the
            database for the input :attr:`~.AstroSample.sampleid`".
        **kwargs: Keyword arguments for base classes.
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
            :meth:`~.AstroSample.load_cell_table`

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
        self,
        shape,
        label,
        with_coordinate_systems: bool = True,
        append: bool = False,
        **kwargs,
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
        if append:
            anno = self.shapes[label].copy()
            del self.shapes[label]
            self.shapes[label] = ShapesModel.parse(
                concat([anno, shape]).reset_index(drop=True), **kwargs
            )
        else:
            self.shapes[label] = ShapesModel.parse(shape, **kwargs)
        if with_coordinate_systems:
            self._add_image_coordinate_systems_to_shapes(label)

    def load_annotations(
        self,
        *columns,
        region_id: Optional[str] = APDBTCONST.SAMPLEID,
        instance_id: Optional[str] = APDBTCONST.LNAME,
        geometry_id: Optional[str] = APDBTCONST.GANNO,
        label: Optional[str] = None,
        append: Optional[bool] = False,
        **kwargs,
    ):
        """
        Load annotations and add the image coordinate systems.

        Annotations are stored in the :attr:`~spatialdata.SpatialData.shapes`
        element. Labels for the annotations are formatted as indicated in
        :meth:`~.AstroSample.lookup_element`, with the default label
        "annotations" (this can be modified by the ``label`` argument).
        The annotations are always stored in the "global" coordinate system,
        additional coordinate systems for new sample images are added when
        the images are loaded at a given :attr:`~.AstroSample.resolution`.

        This method and a few of the other ``load`` methods have similar
        APIs for customizing/subsetting data when loading. Briefly, the
        methods use positional arguments as ``columns`` to subset (see below
        for default columns queried) and take optional ``table_name``,
        ``where``, ``top_n``, and ``sql`` inputs (described in
        :meth:`~.SampleBase._load_query_init`). By default, the ``table_name``
        for the method is the :ref:`annotations_schema`. The documentation on
        that table includes a list of all columns in the table. We also
        filter on ``lname`` and ``sampleid`` to exclude some annotations
        generated during preprocessing and to subset on the current
        :attr:`~.AstroSample.sampleid` respecitvely.

        For additional criteria pass either a custom ``where`` clause or an
        ``sql`` input (see :meth:`~.SampleBase._load_query_init` for additional
        details on those arguments). Removing the ``sampleid`` filter can
        be done by passing ``sampleid = {'sampleid':'*'}`` (the same for
        the ``lname`` filter).

        Thus the method runs the following default query:
            |  select sampleid, lname, ganno.STAsBinary() as ganno
            |  from dbo.Annotations
            |  where sampleid in ({self.sampleid})
            |  and lname not in ('SegError', 'outline')

        .. admonition:: Experimental

            The filters on ``lname`` and ``sampleid`` are generated by
            :meth:`~.AstroSample.add_sql_filters` and are readily modifable by
            passing keyword\\:mapping arguments. For example, to filter for
            just the "tumor" annotation use ``lname = {'lname':'Tumor'}``.

        The query is always passed to the database with
        :meth:`~.AstroSample.gquery`. Briefly, that method converts the output
        query to a :class:`~geopandas.GeoDataFrame`, using the ``geometry_id``
        as the ``geometry`` key. This is subsequently added to the
        :class:`.AstroSample` with :meth:`.AstroSample.add_astro_shape`, which
        handles adding the image coordinate systems for the current
        :attr:`~.AstroSample.sampleid` in the process.

        Args:
            *columns: Columns to return in the query, the default columns
                are the ``instance_id``, ``geometry_id``, and
                :attr:`~.AstroSample.sampleid`.
            region_id: The column from the database table to use for the
                :attr:`~spatialdata.models.TableModel.REGION_KEY` (Defaults to
                'sampleid').
            instance_id: The column from the database to use as the label
                to differentiate annotations (Defaults to "lname" if
                the ``table_name`` is ``None`` or ``"annotations"``).
            geometry_id: The column to use as the geometry for the layer
                (Defaults to "ganno"). If an ``sql`` parameter is passed
                the code will still use this argument with
                :meth:`~.AstroSample.convert_to_geom` to convert the column to
                a :class:`~geopandas.GeoDataFrame`.
            label: The label for the element which will be appended according
                to :meth:`~.AstroSample.lookup_element` (Defaults to
                "annotations").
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
        for item in (region_id, instance_id, geometry_id):
            if item not in columns:
                columns += (item,)
        #
        kwargs.setdefault(APDCONST.TABLE_NAME, APDBTCONST.ANNOTATIONS)
        kwargs.setdefault(
            APDBTCONST.SAMPLEID, {APDBTCONST.SAMPLEID: self.sampleid}
        )
        if kwargs[APDCONST.TABLE_NAME] == APDBTCONST.ANNOTATIONS:
            kwargs.setdefault(
                APDBTCONST.LNAME, APDCONST.FILTER_DEFAULTS[APDBTCONST.LNAME]
            )
        #
        q = self._load_query_init(*columns, **kwargs)
        #
        if label is None:
            label = APDCONST.ANNOTATIONS_LABEL
        #
        anno_obj, _, label = self.__get_spatial_keys_from_dataframe(
            self.gquery(q, geometry_id=geometry_id),
            region_id=region_id,
            instance_id=instance_id,
            label=label,
        )
        #
        self.add_astro_shape(anno_obj, label=label, append=append)

    def __get_spatial_keys_from_dataframe(
        self,
        data: DataFrame,
        region_id: Optional[str] = APDBTCONST.SAMPLEID,
        instance_id: Optional[str] = APDBTCONST.CELLID,
        label: Optional[str] = "",
    ):
        """
        Convert columns to correct types and find distinct regions.

        Args:
            data: A dataframe to get the keys from
            region_id: The region key column (Defaults to "sampleid").
            instance_id: The instance key column (Defaults to "cellid").

        Returns:
            tuple: Updated dataframe and unique regions
        """
        for spatial_ids in (region_id, instance_id):
            data[spatial_ids] = data[spatial_ids].astype(str)
        data[region_id] = data[region_id].astype("category")
        # region_keys
        regions = list(data[region_id].unique())
        #
        if len(regions) == 1:
            #
            label = APDCONST.LABEL_SPACER.join(
                (APDCONST.SAMPLE_LABEL, regions[0], label)
            )
        #
        return data, regions, label

    def add_table_from_dataframe(
        self,
        cells,
        region_id: Optional[str] = APDBTCONST.SAMPLEID,
        instance_id: Optional[str] = APDBTCONST.CELLID,
        coordinate_ids: Optional[list[str]] = None,
        expression_ids: Optional[list[str]] = None,
        label: Optional[str] = None,
    ):
        """
        Add a :class:`~pandas.DataFrame` to the tables element.

        The input is converted to a :class:`~anndata.AnnData` which
        is subsequently added to the :class:`.AstroSample`
        :attr:`~spatialdata.SpatialData.tables` with
        :meth:`spatialdata.models.TableModel.parse`, setting the region
        key to the ``region_id`` (Defaults to "sampleid").

        Args:
            cells: A :class:`~pandas.DataFrame` to add to the class instance.
            region_id: The column from the database table to use for the
                :attr:`~spatialdata.models.TableModel.REGION_KEY` (Defaults to
                'sampleid').
            instance_id: The column database table to use for the
                :attr:`~spatialdata.models.TableModel.INSTANCE_KEY` (Defaults
                to 'cellid').
            coordinate_ids: A list of coordinate columns to use
                (Defaults to 'px', 'py').
            expression_ids: A list of expression columns to use in the
                :class:`~anndata.AnnData` (Defaults to all expression columns
                in :ref:`celltag_schema`).
            label: The label for the element which will be appended according
                to :meth:`~.AstroSample.lookup_element` (Defaults to "mIF").
        """
        #
        if label is None:
            label = APDCONST.CELLS_TABLE_LABEL
        #
        cells, regions, label = self.__get_spatial_keys_from_dataframe(
            cells, region_id, instance_id, label
        )
        #
        if expression_ids is None:
            expression_ids = self.cellmeta.expression_columns
        if coordinate_ids is None:
            coordinate_ids = APDBTCONST.CELL_POSITIONS
        #
        # add table
        #
        self.tables[label] = TableModel.parse(
            AnnData(
                X=cells[expression_ids].to_numpy(),
                obs=cells.drop(
                    columns=expression_ids + coordinate_ids
                ).set_index(instance_id, drop=False),
                var=DataFrame(index=expression_ids),
                obsm={DCONST.SPATIAL_UNS_KEY: cells[coordinate_ids].to_numpy()},
            ),
            instance_key=instance_id,
            region=regions,
            region_key=region_id,
        )

    def load_cell_table(
        self,
        *columns,
        region_id: Optional[str] = APDBTCONST.SAMPLEID,
        instance_id: Optional[str] = APDBTCONST.CELLID,
        coordinate_ids: Optional[list[str]] = None,
        expression_ids: Optional[list[str]] = None,
        label: Optional[str] = None,
        **kwargs,
    ):
        """
        Load cell data, convert to :class:`~anndata.AnnData`, add to instance.

        Cells are stored in :attr:`~spatialdata.SpatialData.tables`.
        Labels for the loaded cells are formatted as indicated in
        :meth:`~.AstroSample.lookup_element`, with the default label
        "mIF" (this can be modified by the ``label`` argument).

        This method and a few of the other ``load`` methods have similar
        APIs for customizing/subsetting data when loading. Briefly, the
        methods use positional arguments as ``columns`` to subset (see below
        for default columns queried) and take optional ``table_name``,
        ``where``, ``top_n``, and ``sql`` inputs (described in
        :meth:`~.SampleBase._load_query_init`). By default, the ``table_name``
        for the method is the :ref:`celltag_schema`. The documentation on
        that table includes a list of all columns in the table. We also
        filter on the current :attr:`~.AstroSample.sampleid` by default.

        Thus the method runs the following default query:
            |  select sampleid, cellid, px, py, ptype, exprphenotype, C...
            |  from dbo.CellTag
            |  where sampleid in ({self.sampleid})

        To subset data pass either a custom ``where`` clause or an ``sql``
        input (see :meth:`~.SampleBase._load_query_init` for additional
        details on those arguments). Removing the ``sampleid`` filter can
        be done by passing ``sampleid = {'sampleid':'*'}``.

        .. admonition:: Experimental

            We also allow dynamic filters using
            :meth:`~.AstroSample.add_sql_filters` for some columns in
            :ref:`celltag_schema` which are readily modifable
            by passing keyword\\:mapping arguments. For example, to filter
            on ``tdist`` less than 500 pixels we can use
            ``tdist = {'tdist':(0, 500), 'between'=True}``. We allow filters
            on the ``sampleid``, ``ptype``, ``exprphenotype``, ``tdist``,
            ``px``, and ``py`` columns.

            Also note, that the ``ptype`` filter allows for a ``phenotype``
            argument, see :meth:`~.SampleBase._update_ptype_filter` for
            details.


        The output is converted to a :class:`~anndata.AnnData` which
        is subsequently added to the :class:`.AstroSample` with
        :meth:`spatialdata.models.TableModel.parse`, setting the region
        key to the ``region_id`` (Defaults to "sampleid").

        Args:
            *columns: Columns to return in the query, the default columns
                are the  ``ptype`` and ``exprphenotype``. Columns for the
                ``instance_id``, ``region_id``, ``coodinate_ids``, and
                ``expression_ids`` are also always queried as they are required
                when converting the output to :class:`~anndata.AnnData` and
                adding to the class instance.
            region_id: The column from the database table to use for the
                :attr:`~spatialdata.models.TableModel.REGION_KEY` (Defaults to
                'sampleid').
            instance_id: The column database table to use for the
                :attr:`~spatialdata.models.TableModel.INSTANCE_KEY` (Defaults
                to 'cellid').
            coordinate_ids: A list of coordinate columns to use
                (Defaults to 'px', 'py').
            expression_ids: A list of expression columns to use in the
                :class:`~anndata.AnnData` (Defaults to all expression columns
                in :ref:`celltag_schema`).
            label: The label for the element which will be appended according
                to :meth:`~.AstroSample.lookup_element` (Defaults to "mIF").
            **kwargs:  keyword arguments for
                :meth:`~.SampleBase._load_query_init` as well as
                mappings for the ``sampleid``, ``ptype``, ``exprphenotype``,
                ``tdist``, ``px``, and ``py`` filters.

        .. tip::

            If trying to select cell data from tables other than the
            :ref:`celltag_schema`, be sure to add appropriate
            ``region_id``, ``instance_id``, ``coordinate_ids``,
            ``expression_ids``, and ``table_name``.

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
        kwargs.setdefault(
            APDBTCONST.SAMPLEID, {APDBTCONST.SAMPLEID: self.sampleid}
        )
        #
        if (
            len(columns) == 0
            and kwargs[APDCONST.TABLE_NAME] == APDBTCONST.CELLTAG
        ):
            columns = (APDBTCONST.PTYPE, APDBTCONST.EXPRPHENOTYPE)
        #
        if expression_ids is None:
            expression_ids = self.cellmeta.expression_columns
        if coordinate_ids is None:
            coordinate_ids = APDBTCONST.CELL_POSITIONS
        #
        required_columns = tuple(
            [
                instance_id,
                region_id,
            ]
            + coordinate_ids
            + expression_ids
        )
        #
        for item in required_columns:
            if item not in columns:
                columns += (item,)
        #
        if APDBTCONST.PTYPE in kwargs:
            kwargs[APDBTCONST.PTYPE] = self._update_ptype_filter(
                kwargs[APDBTCONST.PTYPE]
            )
        #
        q = self._load_query_init(*columns, **kwargs)
        #
        self.add_table_from_dataframe(
            self.query(q),
            region_id=region_id,
            instance_id=instance_id,
            coordinate_ids=coordinate_ids,
            expression_ids=expression_ids,
            label=label,
        )

    def load_cell_positions(
        self,
        *columns,
        region_id: Optional[str] = APDBTCONST.SAMPLEID,
        instance_id: Optional[str] = APDBTCONST.CELLID,
        geometry_id: Optional[str] = APDBTCONST.POS,
        label: Optional[str] = None,
        append: Optional[bool] = False,
        **kwargs,
    ):
        """
        Load cell positions as x/y and add the image coordinate systems.

        Cell positions are stored in :attr:`~spatialdata.SpatialData.shapes`.
        Labels for the loaded cells are formatted as indicated in
        :meth:`~.AstroSample.lookup_element`, with the default label
        "positions" (this can be modified by the ``label`` argument).

        This method and a few of the other ``load`` methods have similar
        APIs for customizing/subsetting data when loading. Briefly, the
        methods use positional arguments as ``columns`` to subset (see below
        for default columns queried) and take optional ``table_name``,
        ``where``, ``top_n``, and ``sql`` inputs (described in
        :meth:`~.SampleBase._load_query_init`). By default, the ``table_name``
        for the method is the :ref:`celltag_schema`. The documentation on
        that table includes a list of all columns in the table. We also
        filter on the current :attr:`~.AstroSample.sampleid` by default.

        Thus the method runs the following default query:
            |  select sampleid, cellid, ptype, exprphenotype,
            |    pos.STAsBinary() pos
            |  from dbo.CellTag
            |  where sampleid in ({self.sampleid})

        To subset data pass either a custom ``where`` clause or an ``sql``
        input (see :meth:`~.SampleBase._load_query_init` for additional
        details on those arguments). Removing the ``sampleid`` filter can
        be done by passing ``sampleid = {'sampleid':'*'}``.

        .. admonition:: Experimental

            We also allow dynamic filters using
            :meth:`~.AstroSample.add_sql_filters` for some columns in
            :ref:`celltag_schema` which are readily modifable
            by passing keyword\\:mapping arguments. For example, to filter
            on ``tdist`` less than 500 pixels we can use
            ``tdist = {'tdist':(0, 500), 'between'=True}``. We allow filters
            on the ``sampleid``, ``ptype``, ``exprphenotype``, ``tdist``,
            ``px``, and ``py`` columns.

            Also note, that the ``ptype`` filter allows for a ``phenotype``
            argument, see :meth:`~.SampleBase._update_ptype_filter` for
            details.


        The query is always passed to the database with
        :meth:`~.AstroSample.gquery`. Briefly, that method converts the output
        query to a :class:`~geopandas.GeoDataFrame`, using the ``geometry_id``
        as the ``geometry`` key. This is subsequently added to the
        :class:`.AstroSample` with :meth:`.AstroSample.add_astro_shape`, which
        handles adding the image coordinate systems for the current
        :attr:`~.AstroSample.sampleid` in the process.

        Args:
            *columns: Columns to return in the query, the default columns
                are the  ``ptype`` and ``exprphenotype``. Columns for the
                ``instance_id``, ``region_id``, and ``geometry_id`` are
                also always queried as they are required
                when adding to the class instance.
            region_id: The column from the database table to use for the
                :attr:`~spatialdata.models.TableModel.REGION_KEY` (Defaults to
                'sampleid').
            instance_id: The column database table to use for the
                :attr:`~spatialdata.models.TableModel.INSTANCE_KEY` (Defaults
                to 'cellid').
            geometry_id: The column to use as the geometry for the layer
                (Defaults to "pos"). If an ``sql`` parameter is passed
                the code will still use this argument with
                :meth:`~.AstroSample.convert_to_geom` to convert the column to
                a :class:`~geopandas.GeoDataFrame`.
            label: The label for the element which will be appended according
                to :meth:`~.AstroSample.lookup_element`
                (Defaults to "positions").
            **kwargs:  keyword arguments for
                :meth:`~.SampleBase._load_query_init` as well as
                mappings for the ``sampleid``, ``ptype``, ``exprphenotype``,
                ``tdist``, ``px``, and ``py`` filters.

        .. tip::

            If trying to select cell data from tables other than the
            :ref:`celltag_schema`, be sure to add appropriate
            ``region_id``, ``instance_id``, ``coordinate_ids``,
            ``expression_ids``, and ``table_name``.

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
        if len(columns) == 0:
            columns = (APDBTCONST.PTYPE, APDBTCONST.EXPRPHENOTYPE)
        #
        for item in (region_id, instance_id, geometry_id):
            if item not in columns:
                columns += (item,)
        #
        kwargs.setdefault(APDCONST.TABLE_NAME, APDBTCONST.CELLTAG)
        kwargs.setdefault(
            APDBTCONST.SAMPLEID, {APDBTCONST.SAMPLEID: self.sampleid}
        )
        #
        if APDBTCONST.PTYPE in kwargs:
            kwargs[APDBTCONST.PTYPE] = self._update_ptype_filter(
                kwargs[APDBTCONST.PTYPE]
            )
        #
        q = self._load_query_init(*columns, **kwargs)
        #
        if label is None:
            label = APDCONST.CELLS_POINTS_LABEL
        #
        cells, _, label = self.__get_spatial_keys_from_dataframe(
            self.gquery(q, geometry_id=geometry_id),
            region_id=region_id,
            instance_id=instance_id,
            label=label,
        )
        #
        cells[APDCONST.RADIUS_LABEL] = 5
        #
        self.add_astro_shape(cells, label=label, append=append)

    def load_cell_boundaries(
        self,
        *columns,
        region_id: Optional[str] = APDBTCONST.SAMPLEID,
        instance_id: Optional[str] = APDBTCONST.CELLID,
        geometry_id: Optional[str] = APDBTCONST.GEOM,
        label: Optional[str] = None,
        append: Optional[bool] = False,
        **kwargs,
    ):
        """
        Load cell geometries and add the image coordinate systems.

        Cell geometries are stored in :attr:`~spatialdata.SpatialData.shapes`.
        Labels for the loaded cells are formatted as indicated in
        :meth:`~.AstroSample.lookup_element`, with the default label
        "geometry" (this can be modified by the ``label`` argument).

        This method and a few of the other ``load`` methods have similar
        APIs for customizing/subsetting data when loading. Briefly, the
        methods use positional arguments as ``columns`` to subset (see below
        for default columns queried) and take optional ``table_name``,
        ``where``, ``top_n``, and ``sql`` inputs (described in
        :meth:`~.SampleBase._load_query_init`). By default, the ``table_name``
        for the method is the :ref:`cellgeom_schema`. The documentation on
        that table includes a list of all columns in the table. We also
        filter on the current :attr:`~.AstroSample.sampleid` by default.

        Thus the method runs the following default query:
            |  SELECT floor(cellid * 1e-9) as sampleid, cellid, ptype, geom
            |  FROM cellgeom
            |  WHERE cellgeom.cellid BETWEEN 1000000000.0 AND 1999999999.0
            |  AND cellgeom.btype = 0

        To subset data pass either a custom ``where`` clause or an ``sql``
        input (see :meth:`~.SampleBase._load_query_init` for additional
        details on those arguments). Removing the ``sampleid`` filter can
        be done by passing ``sampleid = {'sampleid':'*'}``.

        .. admonition:: Experimental

            We also allow dynamic filters using
            :meth:`~.AstroSample.add_sql_filters` for some columns in
            :ref:`cellgeom_schema` which are readily modifable
            by passing keyword\\:mapping arguments. For example, to filter
            on ``btype`` as 1 ``btype = {'btype':1}``.

            Also note, that the ``ptype`` filter allows for a ``phenotype``
            argument, see :meth:`~.SampleBase._update_ptype_filter` for
            details.


        The query is always passed to the database with
        :meth:`~.AstroSample.gquery`. Briefly, that method converts the output
        query to a :class:`~geopandas.GeoDataFrame`, using the ``geometry_id``
        as the ``geometry`` key. This is subsequently added to the
        :class:`.AstroSample` with :meth:`.AstroSample.add_astro_shape`, which
        handles adding the image coordinate systems for the current
        :attr:`~.AstroSample.sampleid` in the process.

        Args:
            *columns: Columns to return in the query, the default column
                is the  ``ptype``. Columns for the
                ``instance_id``, ``region_id``, and ``geometry_id`` are
                also always queried as they are required
                when adding to the class instance.
            region_id: The column from the database table to use for the
                :attr:`~spatialdata.models.TableModel.REGION_KEY` (Defaults to
                'sampleid').
            instance_id: The column database table to use for the
                :attr:`~spatialdata.models.TableModel.INSTANCE_KEY` (Defaults
                to 'cellid').
            geometry_id: The column to use as the geometry for the layer
                (Defaults to "pos"). If an ``sql`` parameter is passed
                the code will still use this argument with
                :meth:`~.AstroSample.convert_to_geom` to convert the column to
                a :class:`~geopandas.GeoDataFrame`.
            label: The label for the element which will be appended according
                to :meth:`~.AstroSample.lookup_element`
                (Defaults to "geometries").
            **kwargs:  keyword arguments for
                :meth:`~.SampleBase._load_query_init` as well as
                mappings for the ``ptype`` filter.

        .. tip::

            If trying to select cell data from tables other than the
            :ref:`cellgeom_schema`, be sure to add appropriate
            ``region_id``, ``instance_id``, ``coordinate_ids``,
            ``expression_ids``, and ``table_name``.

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
        if len(columns) == 0:
            columns = (APDBTCONST.PTYPE,)
        #
        for item in (instance_id, geometry_id):
            if item not in columns:
                columns += (item,)
        #
        if region_id == APDBTCONST.SAMPLEID:
            columns += (f"floor(cellid * 1e-9) as {region_id}",)
            kwargs.setdefault(
                SQLQCONST.WHERE.lower(),
                self._get_table(
                    self.database, APDBTCONST.CELLGEOM
                ).cellid.between(
                    self.sampleid * 1e9, ((self.sampleid + 1) * 1e9) - 1
                ),
            )
        elif region_id not in columns:
            columns += (region_id,)
        #
        if APDBTCONST.PTYPE in kwargs:
            kwargs[APDBTCONST.PTYPE] = self._update_ptype_filter(
                kwargs[APDBTCONST.PTYPE]
            )
        #
        kwargs.setdefault(
            APDBTCONST.BTYPE, APDCONST.FILTER_DEFAULTS[APDBTCONST.BTYPE]
        )
        #
        q = self._load_query_init(*columns, **kwargs)
        #
        if label is None:
            label = APDCONST.CELLS_GEOMETRIES_LABEL
        #
        cells, _, label = self.__get_spatial_keys_from_dataframe(
            self.gquery(q, geometry_id=geometry_id),
            region_id=region_id,
            instance_id=instance_id,
            label=label,
        )
        #
        self.add_astro_shape(cells, label=label, append=append)
