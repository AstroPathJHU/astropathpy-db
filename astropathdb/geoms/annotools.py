"""
tools for interacting with and retriving annotation geometry objects from the database
"""

import SciServer.CasJobs as cj
import geopandas as gpd
from shapely import wkt
from ..dbutils import dbutils as db

def getAnnotation(dbname, sampleid, layer):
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
    """.format(sampleid, db.dbstring(layer))
    anno=cj.executeQuery(sql,dbname)
    #
    # load it into a geoDataFrame
    #
    gdf = gpd.GeoDataFrame(
        anno,geometry = anno['wkt'].apply(wkt.loads))
    #
    return gdf

def getTumorAnno(dbname, sampleid):
    """
    Returns the tumor annotation in a GeoDataFrame. 

    Args:
      dbname: the wsi database to query
      sampleid: comma separated list of sampleids to use
    """
    return(getAnnotation(dbname, sampleid, 'tumor'))

def getTumorAnno(dbname, sampleid):
    """
    Returns the good tissue annotation in a GeoDataFrame. 

    Args:
      dbname: the wsi database to query
      sampleid: comma separated list of sampleids to use
    """
    return(getAnnotation(dbname, sampleid, 'good tissue'))