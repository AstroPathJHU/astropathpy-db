"""
build a spatial sample object.
"""

import re

import numpy
import dask.array as da
from spatialdata import SpatialData
from spatialdata.transformations import set_transformation
from spatialdata.transformations import get_transformation
from spatialdata.models import ShapesModel
from spatialdata.models import Image2DModel

from .astropath.annotools import AnnoBase
from .astropath.samplebase import SampleBase
from .astropath.imagetools import ImageBase
from ..shared._constants import DCONST
from ..shared._constants import APDCONST
from ..shared._constants import IMGCONST


class AstroSample(SampleBase, SpatialData):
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
        if autoload:
            self.load_image(level=level)
            self.load_annos()

    @property
    def sampleid_label(self) -> str:
        """
        Returns the label elements for the sampleid will have

        The label will be ' sampleid _ :attr:`~.SampleBase.sampleid`'.
        """
        return f"{APDCONST.SAMPLE_LABEL}{self.sampleid}"

    @property
    def sample_image_keys(self) -> list:
        """
        A list of sample keys from :attr:`spatialdata.SpatialData.images`.
        """
        searchable = re.compile(f"{self.sampleid_label}_image").match
        return list(filter(searchable, list(self.images.keys())))

    @property
    def sample_rgb_keys(self) -> list:
        """
        A list of sample rgb keys from :attr:`spatialdata.SpatialData.images`.
        """
        searchable = re.compile(f"{self.sampleid_label}_rgb").match
        return list(filter(searchable, list(self.images.keys())))

    @property
    def sample_shape_keys(self) -> list:
        """
        A list of sample keys from :attr:`spatialdata.SpatialData.shapes`.
        """
        searchable = re.compile(self.sampleid_label).match
        return list(filter(searchable, list(self.shapes.keys())))

    def _image_label(self, image_obj) -> str:
        """
        Returns a label for the image at a provided level.

        The will be ' :attr:`~.SampleBase.sampleid` _image_<level> '.
        Replacing the <level> with the input level for the loaded
        image.
        """
        return "".join(
            (
                f"{self.sampleid_label}",
                f"{APDCONST.SHAPES_IMAGE_LABEL}",
                f"{image_obj.resolution.level}",
            )
        )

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
        image_obj = ImageBase(database=self.database, sampleid=self.sampleid)
        #
        if not keep_image:
            for key in self.sample_image_keys:
                del self.images[key]
            for key in self.sample_rgb_keys:
                del self.images[key]
        #
        self.images[self._image_label(image_obj)] = image_obj.load_image(
            *args, **kwargs
        )
        #
        set_transformation(
            self.images[self._image_label(image_obj)],
            image_obj.global_transformation,
            to_coordinate_system=DCONST.SPATIALDATA_GLOBAL_COORD_SYS,
        )
        #
        for key in self.sample_shape_keys:
            set_transformation(
                self.shapes[key],
                image_obj.global_transformation.inverse(),
                to_coordinate_system=str(image_obj.resolution.level),
            )

    def compute_rgb(self, contrast=3, scaling=50, image_key=None, compute=True):
        """
        Compute the rgb color mapping for a spatial image.

        Args:
            contrast: the a value for scaling (b + sinh(a * x))
            scaling: the b value for scaling (b + sinh(a * x))
            eps: epsilon to add before normalization
            image_key: image key to compute for, needed if multiple
                image resolutions are present
            compute: compute the color transformation or maintain the
                pre-computed dask array
        """
        if image_key is None:
            if len(self.sample_image_keys) == 1:
                image_key = self.sample_image_keys[0]
            else:
                return  # error message here
        #
        im2 = scaling * numpy.sinh(
            contrast
            * (
                self.images[image_key]
                / self.images[image_key].max(dim=("x", "y"))
            )
        )
        #
        im3 = da.tensordot(im2.data, self.mixing_matrix, ((0), (0)))
        #
        rgb_data_dask = da.moveaxis(im3, -1, 0)
        rgb_data = numpy.clip(rgb_data_dask, 0, 255).astype(numpy.uint8)
        #
        if compute:
            rgb_data = rgb_data.compute()
        #
        self.images[image_key.replace("image", "rgb")] = Image2DModel.parse(
            rgb_data,
            dims=IMGCONST.SPATIAL_IMAGE_DIMS,
            transformations=get_transformation(
                self.images[image_key], get_all=True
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
                f"{self.sampleid_label}",
                f"{APDCONST.SHAPES_ANNOTATIONS_LABEL}",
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
            for key in self.sample_image_keys:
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
        for lname in anno_obj.annos["lname"]:
            self.shapes[self.__anno_label(lname)] = ShapesModel.parse(
                anno_obj.annos.loc[anno_obj.annos["lname"] == lname]
            )
            #
            self._add_image_coordinate_systems_to_shapes(
                self.__anno_label(lname)
            )
