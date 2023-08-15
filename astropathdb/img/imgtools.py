import SciServer.CasJobs as cj
from PIL import Image
import io
import numpy as np
import geopandas as gpd
from shapely import wkt
import pandas as pd

def getPNG(dbname, sampleid, ztype, level, x, y):
    """
    getPNG gets the image hex values from a particular region 
        from the database. Convert the hex values to a png image array.
        select only one component layer
    
    :param sampleid: the patient sampleid to use
    :param ztype: the component image layer from the image
    :param level: the resolution plane
    :param x: the x position for the image in pixels(UL)
    :param y: the y position for the image in pixels(UL)
    """
    tile  = pow(2,17-level);
    scl   = 256/tile;
    x = int(np.floor(x/tile));
    y = int(np.floor(y/tile));
    #
    sql="""
    select img from ZoomC
    where sampleid={0} and ztype={1}
    and level={2} and x={3} and y={4}
    """.format(sampleid,ztype,level,x,y)
    a = cj.executeQuery(sql,dbname);
    c = bytes.fromhex(a['img'][0][2::])
    png = Image.open(io.BytesIO(c))
    img = np.ubyte(np.array(png)); 
    return img

def getImgCube(dbname, sampleid, level, x, y, tile = False):
    """
    getImgCube gets a image hex values from a particular region 
        from the database. Convert the hex values to a png image array.
        select ALL component layers
    
    :param sampleid: the patient sampleid to use
    :param level: the resolution plane
    :param x: the x position for the image in pixels(UL)
    :param y: the y position for the image in pixels(UL)
    """
    #
    # if coordinates are not in 'tile' format, then apply it
    #
    if not tile:
        tile  = pow(2, 17-level);
        x = int(np.floor(x/tile));
        y = int(np.floor(y/tile));
    #
    sql="""
    select img from ZoomC
    where sampleid={0}
    and level={1} and x={2} and y={3}
    order by ztype asc
    """.format(sampleid,level,x,y)
    a = cj.executeQuery(sql,dbname);
    #
    img  = np.zeros([256,256,8],dtype=np.float64);
    #
    # extract the image hex to bytes
    #
    for n in np.arange(8):
        c = bytes.fromhex(a['img'][n][2::])
        png = Image.open(io.BytesIO(c))
        img[:,:,n] = np.array(png); 
    #
    return img

def mixingMatrix(dbname, c = None, use_default_colors = False):
    """
    mixingMatrix takes the hex values from the database
     and organizes them into a mixing matrix to apply to an image,
     optionally supply a pandas dataframe with a color field and 
     color for each layer
    """
    if use_default_colors:
        mixing_data = [
            [0, '#0000FF'],
            [1, '#7BC043'],
            [2, '#F4E76F'],
            [3, '#EE4035'],
            [4, '#F37736'],
            [5, '#2CBECC'], 
            [6, '#B361B4'], 
            [7, '#000000']]
        c = pd.DataFrame(mixing_data, columns = ('layer', 'Color'))

    if c is None:
        sql = """
        select layer, Color 
        from dbo.MergeConfig 
        where BatchID = (select min(BatchID) from dbo.MergeConfig)
        """
        c = cj.executeQuery(sql, context = dbname)
    #
    m = np.zeros((len(c), 3))
    #    
    for n in np.arange(len(c)):
        c1 = c['Color'].iloc[n][1:]
        for a in range(3):
            idx = 2*a
            m[n, a] = 16 * int(c1[idx], 16) + int(c1[idx + 1], 16)
    return (m / 256)

def cellGeomFromTile(dbname, sampleid, level, x, y, btype):
    """    
    the cell geometries for a particular region
    
    :param sampleid: the patient sampleid to use
    :param level: the resolution plane
    :param x: the x position for the image (UL) in pixels
    :param y: the y position for the image (UL) in pixels
    :param btype: the boundary type (0:nucleus, 1:membrane)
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

def getcolorImg(dbname, sampleid, level, x, y, use_default_colors = False,
                mixing_matrix = None, contrast = 2, scaling = 40):
    """
    getcolorImg returns a color image for the specified location.

    :param sampleid: the patient sampleid to use
    :param level: the resolution plane
    :param x: the x position for the image (UL) in pixels
    :param y: the y position for the image (UL) in pixels
    :param mixing_matrix: the mixing matrix to use, use True for default colors,
        if left blank, defaults to the colors in the database
    """
    imga = getImgCube(dbname, sampleid, level, x, y)
    mat = mixingMatrix(
        dbname, c = mixing_matrix, use_default_colors = use_default_colors)
    #
    # normalize and scale
    #
    colvector = np.reshape(imga, (-1, 8))
    mx = np.max(colvector, axis = 0)
    a = colvector / mx
    b = scaling * np.sinh(contrast * a)
    #
    # apply color matrix and reshape to normal
    #
    rgb = np.clip(np.dot(b, mat) / 256, 0, 1);
    rgb2 = np.reshape(rgb, (256, 256, 3))
    #
    return(rgb2)