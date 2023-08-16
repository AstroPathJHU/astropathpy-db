"""
tools for interacting with and retriving cell geometry objects from the database
"""

import SciServer.CasJobs as cj
import geopandas as gpd
from shapely import wkt
import numpy as np

def cellGeomFromTile(dbname, sampleid, level, x, y, btype):
    """    
    the cell geometries for a particular region
    
    Args:
        dbname: the wsi database to query
        sampleid: the patient sampleid to use
        level: the resolution plane
        x: the x position for the image (UL) in pixels
        y: the y position for the image (UL) in pixels
        btype: the boundary type (0:nucleus, 1:membrane)
    """
    tile = pow(2,17-level);
    scl   = 256/tile;  
    x1 = int(np.floor(x/tile)) * tile;
    y1 = int(np.floor(y/tile)) * tile;
    x2 = x1+tile;
    y2 = y1+tile;
    sql="""
    select cg.geom.ToString() as wkt, cg.btype, cg.ptype
    from CellTag ca, CellGeom cg
    where ca.sampleid = {0}
    and ca.px between {1} and {3}
    and ca.py between {2} and {4}
    and cg.cellid=ca.cellid
    and cg.btype={5}
    """.format(sampleid,x1,y1,x2,y2,btype)
    df=cj.executeQuery(sql,dbname)
    #transform to GeoPandas dataframe, translating the 'wkt' column
    gdf=gpd.GeoDataFrame(df,geometry=df['wkt'].apply(wkt.loads))
    gdf.geometry = gdf.geometry.translate(-x1,-y1);
    gdf.geometry = gdf.scale(scl,scl,origin=(0,0,0));
    #
    return gdf