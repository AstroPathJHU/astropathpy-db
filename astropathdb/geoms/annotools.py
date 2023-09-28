"""
tools for interacting with and retriving annotation geometry objects from the database
"""
import geopandas as gpd
from shapely import wkt
import shapely as ops
from imantics import Polygons, Mask
import pandas as pd
from ..dbutils.utils import sampleBase, visBase
from ..img import image_masking as imgmask

class annoBase(sampleBase, visBase):
  """
  class to retrieve the annotation data from the database
  """
  def __init__(self, *args, **kwargs):
    super().__init__(*args, **kwargs)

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
  
  @staticmethod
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
    geo = ops.unary_union(ops.geometry.shape(poly))
    gdf = gpd.GeoDataFrame(index=[0], geometry=[geo])
    return(gdf)

  def getautomask(self, img, ganno = None):
    """
    get an automatically generated tissue mask

    Args:
      img: the image to mask
      ganno: a tissue annotation corresponding to areas that
        should be included

    """
    final_mask = imgmask.get_image_tissue_mask(img)
    gdf = self.mask_to_polygon(final_mask)
    gdf_e = gdf.explode(index_parts=True)
    #
    # get the annotations that overlap with ganno
    #
    if ganno is not None:
      g_table = gpd.GeoDataFrame(
        columns = ['id', 'geometry'], geometry = 'geometry')
      #
      for g in gdf_e.geometry[0]:
          if g.intersects(ganno)[0]:
              g_table = pd.concat([g_table.geometry, gpd.GeoSeries(g)])
      #
      gdf_e = g_table
    #
    return gdf_e

  def sam_mask_to_geom(self, masks):
    #
    g_table = gpd.GeoDataFrame(
        columns = ['geometry'], geometry = 'geometry')
    for mask in masks:
        output = self.size_filter(mask.cpu().numpy()[0], 500)
        b = self.mask_to_polygon(output)
        g_table = pd.concat([g_table, b])
    #
    g_table.index = range(0, len(g_table))
    return(g_table)
  
  def getRTAnno(self):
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
    select RTanno.ToString() wkt
    from RTAnno_B
    where sampleid in ({0})
    """.format(self.sampleid)
    anno = self.query(sql)
    #
    # load it into a geoDataFrame
    #
    gdf = gpd.GeoDataFrame(
        anno, geometry = anno['wkt'].apply(wkt.loads))
    #
    return gdf
  
  def sqltogeo(self, anno_df):
     """
     load input anno into a geodataframe
     """
     return gpd.GeoDataFrame(
        anno_df, geometry = anno_df['wkt'].apply(wkt.loads))