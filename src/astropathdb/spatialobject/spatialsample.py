"""
build a spatial sample object.
"""

from spatialdata import SpatialData
from spatialdata.transformations import set_transformation
from spatialdata.models import ShapesModel

from .astropath.annotools import AnnoBase
from .astropath.samplebase import SampleBase
from .astropath.imagetools import ImageBase
from ..shared._constants import DCONST


class SpatialSample(SampleBase, SpatialData):
    """Base class for the spatial sample with multiple sequencing methods.

    Inherits from :class:`~spatialdata.SpatialData`.

    Args:
        datatype: the data type for the spatial sample. Options are
            'rna', 'tbcr', 'mIF', and 'multi'.
    """

    def __init__(
        self,
        *args,
        datatype: str = DCONST.MIF_MODALITY_ID,
        autoload: bool = False,
        **kwargs,
    ):
        #
        super().__init__(*args, **kwargs)
        self.datatype: str = datatype
        """
        represents the datatype for the current data object.
        """
        if autoload:
            self.load_image()
            self.load_annos()

    def __image_label(self, image_obj) -> str:
        """returns a label for the image"""
        return f"sampleid_{self.sampleid}_image_{image_obj.resolution.level}"

    def load_image(self, *args, **kwargs):
        """load image"""
        image_obj = ImageBase(database=self.database, sampleid=self.sampleid)
        #
        self.images[self.__image_label(image_obj)] = image_obj.load_image(
            *args, **kwargs
        )
        #
        set_transformation(
            self.images[self.__image_label(image_obj)],
            image_obj.global_transformation,
            to_coordinate_system="global",
        )

    def __anno_label(self, lname) -> str:
        """returns a label for the image"""
        return f"sampleid_{self.sampleid}_anno_{lname}"

    def load_annos(self):
        """load annotations"""
        anno_obj = AnnoBase(database=self.database, sampleid=self.sampleid)
        #
        for lname in anno_obj.annos["lname"]:
            self.shapes[self.__anno_label(lname)] = ShapesModel.parse(
                anno_obj.annos.loc[anno_obj.annos["lname"] == lname]
            )
        #
