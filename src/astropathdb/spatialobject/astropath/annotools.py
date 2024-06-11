"""
tools for interacting with and retriving annotation geometry objects from the
database
"""

from .samplebase import SampleBase
from ...shared.utils.spatial import SpatialUtils


class AnnoBase(SampleBase, SpatialUtils):
    """
    class to retrieve the annotation data from the database
    """

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.__annos = None

    @property
    def annos(self):
        """
        the stored annotations for the given sample
        """
        if self.__annos is None:
            self.annos = self.get_annos()
        return self.__annos

    @annos.setter
    def annos(self, value):
        """
        update the annotations
        """
        self.__annos = value

    def get_annos(self):
        """
        Returns all annotations for a sample in a GeoDataFrame.

        Args:
          dbname: the wsi database to query
          sampleid: comma separated list of sampleids to use
        """
        #
        self.sql = f"""
            select ganno.ToString() wkt, lname
            from Annotations
            where sampleid in ({self.sampleid})
            and lname != 'outline'
            """
        #
        return self.gquery()

    def get_anno(self, layer):
        """
        Returns the annotation of interest in a GeoDataFrame.

        Args:
          dbname: the wsi database to query
          sampleid: comma separated list of sampleids to use
          layer: the layer name to extract (string)
        """
        #
        self.sql = f"""
            select ganno.ToString() wkt
            from Annotations
            where sampleid in ({self.sampleid})
            and lname={self.dbstring(layer)}
            """
        #
        return self.gquery()
