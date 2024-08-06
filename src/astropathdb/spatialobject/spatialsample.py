"""
build a spatial sample object.
"""

from typing import Optional, Union
import re

from anndata import AnnData
import dask.array as da
from geopandas import GeoDataFrame
from pandas import DataFrame
import shapely
from spatialdata import SpatialData
from spatialdata.transformations import set_transformation, get_transformation
from spatialdata.models import ShapesModel, Image2DModel
from spatialdata.transformations.transformations import Identity
import xarray

from .astropath.annotools import AnnoBase
from .astropath.imagetools import ImageBase
from .astropath.celltools import CellBase
from ..shared._constants import (
    DCONST,
    APDCONST,
    IMGCONST,
    APDBTCONST,
    SQLTYPECONST,
)
from ..logging.exceptions import InvalidImageKeyError


class AstroSample(ImageBase, CellBase, AnnoBase, SpatialData):
    """This is the base class for AstroPath sample data.

    Inherits from :class:`~spatialdata.SpatialData` and provides methods to
    load AstroPath image, annotation, and cell data into the object. By default
    no data will be loaded and data can be loaded with
    :meth:`~.AstroSample.load_image`, :meth:`~.AstroSample.load_annotations`,
    and :meth:`~.AstroSample.load_cells`. To automatically load all data
    for a sample use the ``autoload`` option.

    Image Data:
        The image data will be stored in
        :attr`~spatialdata.SpatialData.images` and is always loaded at the
        :attr:`~.BoundingBox.resolution`, a bounding box for the image can
        be supplied by passing ``x`` and/or ``y`` input into
        :meth:`~.AstroSample.load_image`.  Labels for the images are
        formatted as 'sampleid _ :attr:`~.SampleBase.sampleid` _ images _
        :attr:`~.ResolutionLevel.level`'. By default ``x`` or ``y``
        values are interpreted as 'tiles' coordinates
        (see :ref:`zoomC table<zoomc_schema>` for more details about tiles)
        or they can be passed as 'pixels' by setting the ``coords_type`` to
        'pixels`. The resolution value can be changed by the ``resolution``
        input value or by setting :attr:`~.BoundingBox.resolution` to the
        appropriate :attr:`~.ResolutionLevel.level`. Valid resolution levels
        are 1-9 (9: true magnifcation (.5 um / pixel), 8: 1/2, ... 1: 1/256).
        A transformation to and from the 'global' coordinate systems for the
        images are stored in the ``coordinate_systems`` for the object,
        transformations are generated for all shapes when a new image is
        loaded. See the ``spatialdata`` documentation for more details on
        how to manage the ``coordinate systems``.

    Annotations Data:
        Annotations are stored in :attr`~spatialdata.SpatialData.shapes`.
        Labels for the annotations are formatted as 'sampleid _
        :attr:`~.SampleBase.sampleid` _annos_<lname>'
        (Ex: 'sampleid _ :attr:`~.SampleBase.sampleid` _annos_tumor').
        The annotations are always stored in the 'global' coordinate
        system and additional coordinate systems for images are generated
        when they are loaded.

    Cell Data:
        Cell points and geometries are stored in
        :attr`~spatialdata.SpatialData.shapes`. Labels for the cell shapes
        are formatted as 'sampleid _ :attr:`~.SampleBase.sampleid` _cell_points'
        and 'sampleid _ :attr:`~.SampleBase.sampleid` _cell_geoms'.
        The coordinate systems are managed the same way as the
        annotations data. Cell table data will be loaded into
        :attr`~spatialdata.SpatialData.tables` and given the moniker
        'mIF'. When loading cells, use the ``data_type`` input variable
        to specify 'all', 'points', 'geoms', or 'tables'. See
        :meth:`~.AstroSample.load_cells` for details on how to filter the
        cell data when reading it in.

    Args:
        autoload: Automatically load all sample data from the
            database for the input :attr:`~.SampleBase.sampleid`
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
        # self.__image_layer_max_dict: dict = {}
        # """
        # A dictionary for the maximums in each image layer to reduce overhead.
        # ``keys`` should indicate the name of the image and the ``value`` will
        # indicate the maximums. These are computed during the first time an
        # image transformation is performed on an image.
        # """
        #
        if autoload:
            self.load_image(level=resolution)
            self.load_annotations()
            self.load_cells(data_type="all")

    @property
    def _sampleid_label(self) -> str:
        """
        Returns the label elements for the sampleid will have

        The label will be ' sampleid _ :attr:`~.SampleBase.sampleid`'.
        """
        return f"{APDCONST.SAMPLE_LABEL}{self.sampleid}"

    def lookup_element(self, label: str, element) -> list:
        """
        Lookup a key for a sample with a label in a spatial data element.

        :class:`.AstroSample` labels the elements by prefixing with
        'sampleid _ :attr:`~.SampleBase.sampleid` _ <element_type> _
        identifier'.

        Images Lables:
            'sampleid _ :attr:`~.SampleBase.sampleid` _ images _
            :attr:`~.ResolutionLevel.level`'

        Annotations Lables:
            'sampleid _ :attr:`~.SampleBase.sampleid` _ annos _ <lname>'
            (EX: 'sampleid _ :attr:`~.SampleBase.sampleid` _annos _ tumor')

        Cells Lables:
            - 'sampleid _ :attr:`~.SampleBase.sampleid` _ cell_geoms'
            - 'sampleid _ :attr:`~.SampleBase.sampleid` _ cell_points'
            - 'sampleid _ :attr:`~.SampleBase.sampleid` _ cell_geoms'

        Args:
            label: The keys specific label (EX: '_images_', '_rgb_',
                '_cell_geoms, '_annos_', ...)
            element: The spatial data element to perform the lookup on
            (EX: 'images', 'shapes', 'tables').

        Returns:
            A list of all matching keys.
        """
        searchable = re.compile(f"{self._sampleid_label}{label}").match
        return list(filter(searchable, list(element.keys())))

    def _remove_keys(self, rtype: str = "all") -> None:
        """
        Used to clear out the image and annotation keys

        Args:
            rtype: keys to remove ('all', 'shapes', 'images')
        """
        if rtype == "all":
            #
            for key in self.lookup_element("", self.images):
                del self.images[key]
            for key in self.lookup_element("", self.shapes):
                del self.shapes[key]
            return
        #
        if rtype == "images":
            for key in self.lookup_element(APDCONST.IMAGES_LABEL, self.images):
                del self.images[key]
            for key in self.lookup_element(APDCONST.RGBS_LABEL, self.images):
                del self.images[key]
            return
        #
        if rtype == "shapes":
            for key in self.lookup_element("", self.shapes):
                del self.shapes[key]
            return

    def _sampleid_setter(self, value):
        self._remove_keys()
        super()._sampleid_setter(value)

    def add_astro_image(
        self, image, label=None, dims=None, transformations=None
    ):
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
        if label is None:
            label = "".join(
                (
                    f"{self._sampleid_label}",
                    f"{APDCONST.IMAGES_LABEL}",
                    f"{self.resolution.level}",
                )
            )
        #
        self.images[label] = Image2DModel.parse(
            image, dims=dims, transformations=transformations
        )

    def load_image(self, *args, keep_image: bool = False, **kwargs):
        """
        Load an image into :attr:`spatialdata.SpatialData.images`.

        The label for the key in the image dictionary is created according to
        :meth:`~.AstroSample.lookup_element`. Arguments to this method
        will be passed to :meth:`.ImageBase.query_and_stitch_image` which uses
        :meth:`.ImageBase.query_image` to query the image from the database.

        Args:
            args: positional arguments to :meth:`~.ImageBase.query_image`.
            keep_image: whether or not to keep any previously loaded images
                for the given sample in the object.
            kwargs: keyword arguments to :meth:`.ImageBase.query_image` and
                :meth:`~.ImageBase.query_and_stitch_image`. The arguments
                include ``level``, ``x``, ``y``, ``coords_type``, and ``ztype``.
                Documentation for the latter arguments can be found at
                :meth:`~.ImageBase.query_image`.
        """
        #
        if not keep_image:
            self._remove_keys("images")
        #
        self.add_astro_image(self.query_and_stitch_image(*args, **kwargs))
        #
        # for each shape add the new coordinate system
        #
        for key in self.lookup_element("", self.shapes):
            set_transformation(
                self.shapes[key],
                self.global_transformation.inverse(),
                to_coordinate_system=str(self.resolution.level),
            )

    def compute_rgb(
        self,
        contrast: float = 3,
        scaling: float = 60,
        eps: float = 1e-6,
        image_element_id: str = None,
        rgb_key: str = None,
    ):
        """
        Compute the rgb color mapping for a spatial image.

        Args:
            contrast: the a value for scaling (b + sinh(a * x))
            scaling: the b value for scaling (b + sinh(a * x))
            eps: epsilon to add before normalization
            image_element_id: image key to compute for, needed if multiple
                image resolutions are present
            compute: compute the color transformation or maintain the
                pre-computed dask array
        """
        #
        if image_element_id is None:
            #
            n_images = len(
                self.lookup_element(APDCONST.IMAGES_LABEL, self.images)
            )
            #
            if n_images == 0:
                self.load_image()
                n_images = 1
            #
            if n_images == 1:
                image_element_id = self.lookup_element(
                    APDCONST.IMAGES_LABEL, self.images
                )[0]
            else:
                raise InvalidImageKeyError(
                    self.database, self.sampleid, self.resolution.level
                )
        #
        colvector = (
            self[image_element_id]
            .stack(spatial=["y", "x"])
            .transpose("spatial", "c")
        )
        max_vals = colvector.max(dim="spatial")
        rgb_vec = (
            float(scaling)
            * da.sinh(float(contrast) * colvector / (max_vals + eps)).compute()
        )
        rgb_vec = da.dot(
            rgb_vec.data,
            self.cellmeta.mixing_matrix[: self[image_element_id].shape[0]],
        )
        rgb_vec = da.clip(rgb_vec / 255, 0, 1)
        rgb_vec = rgb_vec.transpose(1, 0).reshape(
            3,
            self[image_element_id].shape[1],
            self[image_element_id].shape[2],
        )
        #
        if rgb_key is None:
            rgb_key = image_element_id.replace(
                APDCONST.IMAGES_LABEL, APDCONST.RGBS_LABEL
            )
        #
        if rgb_key in self.lookup_element(APDCONST.RGBS_LABEL, self.images):
            del self.images[rgb_key]
        #
        self.add_astro_image(
            rgb_vec.compute(),
            label=rgb_key,
            transformations=get_transformation(
                self.images[image_element_id], get_all=True
            ),
        )

    def _add_image_coordinate_systems_to_shapes(self, shape):
        #
        for coordinate_system in self.coordinate_systems:
            #
            # skip global b/c that is the base coordinate system
            #
            if coordinate_system == DCONST.SPATIALDATA_GLOBAL_COORD_SYS:
                continue
            #
            # find the image that corresponds to this coordinate system
            #
            for key in self.lookup_element(APDCONST.IMAGES_LABEL, self.images):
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

    def add_astro_shapes(self, shape, label, with_coordinate_systems=True):
        """
        Add shapes with the current image coordinate systems.
        """
        #
        self.shapes[label] = ShapesModel.parse(shape)
        if with_coordinate_systems:
            self._add_image_coordinate_systems_to_shapes(label)

    def load_annotations(self, **kwargs):
        """
        Load annotations and add the image coordinate systems.

        Annotations will be labeled using the 'lname' column.

        Args:
            kwargs: keyword arguments for :meth:`~.AnnoBase.query_annotations`.
        """
        anno_obj = self.query_annotations(**kwargs)
        #
        for lname in anno_obj[APDBTCONST.LNAME]:
            self.add_astro_shapes(
                anno_obj.loc[anno_obj[APDBTCONST.LNAME] == lname],
                "".join(
                    [
                        self._sampleid_label,
                        APDCONST.ANNOTATIONS_LABEL,
                        lname.replace(" ", "_"),
                    ]
                ),
            )

    @property
    def _cell_tables_label(self) -> str:
        """
        Returns a label for the image at a provided level.

        The will be ' :attr:`~.SampleBase.sampleid` _image_<level> '.
        Replacing the <level> with the input level for the loaded
        image.
        """
        return APDCONST.CELLS_TABLE_LABEL

    def _add_cell_geoms(self, cells, **_):  # , append
        """ """
        if isinstance(
            cells[SQLTYPECONST.GEOMETERY][0], shapely.geometry.point.Point
        ):
            cells[APDCONST.RADIUS_LABEL] = 0.03
            label = f"{self._sampleid_label}{APDCONST.CELLS_POINTS_LABEL}"
        else:
            label = f"{self._sampleid_label}{APDCONST.CELLS_GEOMS_LABEL}"
        #
        if label in self.shapes:
            del self.shapes[label]
        #
        self.add_astro_shapes(cells, label)

    def _add_cell_tables(self, cells, instance_id, **_):  # , append
        #
        if APDCONST.CELLS_TABLE_LABEL in self.tables:
            del self.tables[APDCONST.CELLS_TABLE_LABEL]
        #
        self.tables[APDCONST.CELLS_TABLE_LABEL] = AnnData(
            X=cells[APDBTCONST.CELL_EXPRESSIONS].to_numpy(),
            obs=cells.drop(
                columns=APDBTCONST.CELL_EXPRESSIONS + APDBTCONST.CELL_POSITIONS
            ).set_index(instance_id),
            var=DataFrame(index=APDBTCONST.CELL_EXPRESSIONS),
            obsm={"spatial": cells[APDBTCONST.CELL_POSITIONS].to_numpy()},
        )

    def load_cells(
        self,
        *args,
        data_type: Optional[str] = "geoms",
        cell_df: Optional[Union[DataFrame, GeoDataFrame]] = None,
        region_id: Optional[str] = "sampleid",
        instance_id: Optional[str] = "cellid",
        append: Optional[bool] = False,
        **kwargs,
    ):
        """load cells"""
        if cell_df is None:
            cells = None
            if data_type in ("geoms", "all"):
                cells = self.query_cell_geoms(*args, **kwargs)
            if data_type in ("points", "all"):
                cells = self.query_cell_points(*args, **kwargs)
            if data_type in ("table", "all"):
                cells = self.query_cell_table(*args, **kwargs)
            if cells is None:
                return
        else:
            cells = cell_df
        #
        for cell_ids in (region_id, instance_id):
            cells[cell_ids] = cells[cell_ids].astype(str)
        #
        if isinstance(cells, GeoDataFrame):
            self._add_cell_geoms(cells, append=append)
        else:
            self._add_cell_tables(cells, instance_id=instance_id, append=append)
