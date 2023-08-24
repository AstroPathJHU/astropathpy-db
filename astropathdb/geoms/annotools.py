"""
tools for interacting with and retriving annotation geometry objects from the database
"""
import geopandas as gpd
from shapely import wkt
from imantics import Polygons, Mask
import geopandas as gpd
from ..dbutils.utils import sampleBase

class annoBase(sampleBase):
  """
  class to retrieve the annotation data from the database
  """
  def __init__(self, *args):
    super().__init__(*args)

  def getAnnotation(self, layer):
      """
      Returns the annotation of interest in a GeoDataFrame. 

      Args:
        dbname: the wsi database to query
        sampleid: comma separated list of sampleids to use
        layer: the layer name to extract (string)
      """
      #
      # get the annotation 
      #
      sql = """
      select ganno.ToString() wkt
      from Annotations
      where sampleid in ({0})
        and lname={1}
      """.format(self.sampleid, self.dbstring(layer))
      anno = self.query(sql)
      #
      # load it into a geoDataFrame
      #
      gdf = gpd.GeoDataFrame(
          anno, geometry = anno['wkt'].apply(wkt.loads))
      #
      return gdf

  def getTumorAnno(self):
      """
      Returns the tumor annotation in a GeoDataFrame. 
      """
      return self.getAnnotation('tumor')

  def getGoodTissueAnno(self):
      """
      Returns the good tissue annotation in a GeoDataFrame. 
      """
      return self.getAnnotation('good tissue')
  
  def mask_to_polygon(mask) :
    """
    Convert an image mask (0s, and 1s) to a geopandas 
    object
    """
    #
    polygons = Mask(mask).polygons()
    #
    points = []
    for set in polygons.points:
        points.append([set.tolist()])
    #
    poly = {
    'type': 'MultiPolygon',
    'coordinates': points
    }
    geo = wkt.ops.unary_union(wkt.geometry.shape(poly))
    gdf = gpd.GeoDataFrame(index=[0], geometry=[geo])
    return(gdf)


