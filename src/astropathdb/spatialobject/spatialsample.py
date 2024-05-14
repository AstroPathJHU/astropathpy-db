"""
build a spatial sample object.
"""

from spatialdata import SpatialData

from ..shared._constants import DCONST


class SpatialSample(SpatialData):
    """Base class for the spatial sample with multiple sequencing methods.

    Inherits from :class:`~spatialdata.SpatialData`.

    Args:
        datatype: the data type for the spatial sample. Options are
            'rna', 'tbcr', 'mIF', and 'multi'.
    """

    def __init__(self, *args, datatype: str = DCONST.MIF_MODALITY_ID, **kwargs):
        #
        super().__init__(*args, **kwargs)
        self.datatype: str = datatype
        """
        represents the datatype for the current data object.
        """
