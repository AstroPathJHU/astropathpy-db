"""
build a spatial sample object.
"""

from typing import Optional
import re

import anndata
import dask.array as da
import geopandas
import numpy
import pandas
import shapely
from spatialdata import SpatialData
from spatialdata.transformations import set_transformation, get_transformation
from spatialdata.models import ShapesModel, Image2DModel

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
from ..logging import InvalidImageKeyError


class AstroSample(ImageBase, CellBase, SpatialData):
    """Base class for the astropath sample.

    Inherits from :class:`~spatialdata.SpatialData`.

    Args:
        autoload: Automatically load all sample data from the
            database for the input :attr:`~.SampleBase.sampleid`
    """

    def __init__(
        self,
        *args,
        autoload: bool = False,
        level=None,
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
            self.load_image(level=level)
            self.load_annos()

    @property
    def _sampleid_label(self) -> str:
        """
        Returns the label elements for the sampleid will have

        The label will be ' sampleid _ :attr:`~.SampleBase.sampleid`'.
        """
        return f"{APDCONST.SAMPLE_LABEL}{self.sampleid}"

    def lookup_element(self, label: str, element) -> list:
        """
        Lookup a key with a specific label in a spatial data element.

        Args:
            label: The keys specific label (e.g. '_images_', '_rgb_',...)
            element: The spatial data element to perform the lookup on.

        Returns:
            A list of all matching keys.
        """
        searchable = re.compile(f"{self._sampleid_label}{label}").match
        return list(filter(searchable, list(element.keys())))

    @property
    def _image_label(self) -> str:
        """
        Returns a label for the image at a provided level.

        The will be ' :attr:`~.SampleBase.sampleid` _image_<level> '.
        Replacing the <level> with the input level for the loaded
        image.
        """
        return "".join(
            (
                f"{self._sampleid_label}",
                f"{APDCONST.IMAGES_LABEL}",
                f"{self.resolution.level}",
            )
        )

    def _remove_keys(self, rtype: str = "all") -> None:
        """
        Used to clear out the image and annotation keys

        Args:
            rtype: keys to remove ('all', 'shapes', 'images')
        """
        if rtype in ("all", "images"):
            for key in self.lookup_element(APDCONST.IMAGES_LABEL, self.images):
                del self.images[key]
                # if key in self.__image_layer_max_dict:
                #    del self.__image_layer_max_dict[key]
            for key in self.lookup_element(APDCONST.RGBS_LABEL, self.images):
                del self.images[key]
        if rtype in ("all", "shapes"):
            for key in self.lookup_element("", self.shapes):
                del self.images[key]

    def _sampleid_setter(self, value):
        self._remove_keys()
        super()._sampleid_setter(value)

    def load_image(self, *args, keep_image: bool = False, **kwargs):
        """
        Load an image into :attr:`spatialdata.SpatialData.images`.

        The label for the key in the image dictionary is created from
        :meth:`~.AstroSample._image_label`. Arguments to this method
        will be passed to :meth:`.ImageBase.load_image` which uses
        :meth:`.ImageBase.query_image` to query the image from the database.

        Args:
            args: positional arguments to :meth:`~.ImageBase.query_image`.
            keep_image: whether or not to keep any previously loaded images
                for the given sample in the object.
            kwargs: keyword arguments to :meth:`.ImageBase.query_image` and
                :meth:`~.ImageBase.query_image`. Of note, these arguments
                include ``level``, ``x``, ``y``, ``coods_type``, and ``ztype``.
                Documentation for the latter arguments can be found at
                :meth:`~.ImageBase.query_image`.
        """
        #
        if not keep_image:
            self._remove_keys("images")
        #
        self.images[self._image_label] = super().load_image(*args, **kwargs)
        #
        set_transformation(
            self.images[self._image_label],
            self.global_transformation,
            to_coordinate_system=DCONST.SPATIALDATA_GLOBAL_COORD_SYS,
        )
        #
        for key in self.lookup_element("", self.shapes):
            set_transformation(
                self.shapes[key],
                self.global_transformation.inverse(),
                to_coordinate_system=str(self.resolution.level),
            )

    def compute_rgb(self, contrast=3, scaling=50, image_element_id=None):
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
        if image_element_id is None:
            if (
                len(self.lookup_element(APDCONST.IMAGES_LABEL, self.images))
                == 1
            ):
                image_element_id = self.lookup_element(
                    APDCONST.IMAGES_LABEL, self.images
                )[0]
            else:
                raise InvalidImageKeyError(
                    self.database, self.sampleid, self.resolution.level
                )
        #
        # if image_element_id not in self.__image_layer_max_dict:
        #    self.__image_layer_max_dict[image_element_id] =
        #       self.images[image_element_id].max(dim=("x", "y"))
        max_val = self.images[image_element_id].max(
            dim=(APDBTCONST.X, APDBTCONST.Y)
        )
        #
        im = scaling * numpy.sinh(
            contrast * (self.images[image_element_id] / max_val)
        )
        im = da.tensordot(im.data, self.mixing_matrix, axes=(0, 0))
        rgb_data_dask = da.moveaxis(im, -1, 0)

        rgb_data = numpy.clip(rgb_data_dask.compute(), 0, 255).astype(
            numpy.uint8
        )
        #
        rgb_key = image_element_id.replace(
            APDCONST.IMAGES_LABEL, APDCONST.RGBS_LABEL
        )
        #
        if rgb_key in self.lookup_element(APDCONST.RGBS_LABEL, self.images):
            del self.images[rgb_key]
        #
        self.images[rgb_key] = Image2DModel.parse(
            rgb_data,
            dims=IMGCONST.SPATIAL_IMAGE_DIMS,
            transformations=get_transformation(
                self.images[image_element_id], get_all=True
            ),
        )

    def __anno_label(self, lname) -> str:
        """
        Returns a label for the annotation

        The label will be ':attr:`~.SampleBase.sampleid` _anno_<lname>'.
        Replacing the <lname> with the layer name for the annotations.
        """
        return "".join(
            (
                f"{self._sampleid_label}",
                f"{APDCONST.ANNOTATIONS_LABEL}",
                f"{lname}",
            )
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

    def load_annos(self):
        """load annotations"""
        anno_obj = AnnoBase(database=self.database, sampleid=self.sampleid)
        #
        for lname in anno_obj.annos[APDBTCONST.LNAME]:
            self.shapes[self.__anno_label(lname)] = ShapesModel.parse(
                anno_obj.annos.loc[anno_obj.annos[APDBTCONST.LNAME] == lname]
            )
            #
            self._add_image_coordinate_systems_to_shapes(
                self.__anno_label(lname)
            )

    @property
    def _cell_geoms_label(self) -> str:
        """
        Returns a label for the image at a provided level.

        The will be ' :attr:`~.SampleBase.sampleid` _image_<level> '.
        Replacing the <level> with the input level for the loaded
        image.
        """
        return f"{self._sampleid_label}{APDCONST.CELLS_GEOMS_LABEL}"

    @property
    def _cell_points_label(self) -> str:
        """
        Returns a label for the image at a provided level.

        The will be ' :attr:`~.SampleBase.sampleid` _image_<level> '.
        Replacing the <level> with the input level for the loaded
        image.
        """
        return f"{self._sampleid_label}{APDCONST.CELLS_POINTS_LABEL}"

    @property
    def _cell_tables_label(self) -> str:
        """
        Returns a label for the image at a provided level.

        The will be ' :attr:`~.SampleBase.sampleid` _image_<level> '.
        Replacing the <level> with the input level for the loaded
        image.
        """
        return APDCONST.CELLS_TABLE_LABEL

    def _add_cell_geoms(self, cells):
        """ """
        if isinstance(
            cells[SQLTYPECONST.GEOMETERY][0], shapely.geometry.point.Point
        ):
            cells[APDCONST.RADIUS_LABEL] = 10
            label = self._cell_points_label
        else:
            label = self._cell_geoms_label
        #
        if label in self.shapes:
            del self.shapes[label]
        #
        self.shapes[label] = ShapesModel.parse(cells)
        self._add_image_coordinate_systems_to_shapes(label)

    def _add_cell_tables(self, cells):
        #
        if APDCONST.CELLS_TABLE_LABEL in self.tables:
            del self.tables[APDCONST.CELLS_TABLE_LABEL]
        #
        self.tables[APDCONST.CELLS_TABLE_LABEL] = anndata.AnnData(
            X=cells[APDBTCONST.CELL_EXPRESSIONS].to_numpy(),
            obs=cells.drop(
                columns=APDBTCONST.CELL_EXPRESSIONS + APDBTCONST.CELL_POSITIONS
            ).set_index("cellid"),
            var=pandas.DataFrame(index=APDBTCONST.CELL_EXPRESSIONS),
            obsm={"spatial": cells[APDBTCONST.CELL_POSITIONS].to_numpy()},
        )

    def load_cells(self, *args, data_type: Optional[str] = "geoms", **kwargs):
        """load cells"""
        cells = None
        if data_type in ("geoms", "all"):
            cells = self._load_cell_geoms(*args, **kwargs)
        #
        if data_type in ("points", "all"):
            cells = self._load_cell_points(*args, **kwargs)
        #
        if data_type in ("table", "all"):
            cells = self._load_cell_table(*args, **kwargs)
        #
        if cells is None:
            return
        #
        cells["cellid"] = cells["cellid"].astype(str)
        cells["sampleid"] = cells["sampleid"].astype(str)
        if isinstance(cells, geopandas.GeoDataFrame):
            self._add_cell_geoms(cells)
        else:
            self._add_cell_tables(cells)
