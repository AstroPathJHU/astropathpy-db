"""
tools for interacting with and retriving images from the database
"""

import SciServer.CasJobs as cj
from PIL import Image
import io
import numpy as np
import geopandas as gpd
from shapely import wkt
import pandas as pd

def pixeltotile(level, x, y):
    """
    converts the image pixel coordinates to the 
        corresponding tile coordinates in the zoomC table
        
    Args:
        level: the resolution plane
        x: the x position for the image (UL) in pixels
        y: the y position for the image (UL) in pixels
    """
    #
    tile  = pow(2, 17-level);
    x_tile = int(np.floor(x/tile))
    y_tile = int(np.floor(y/tile))
    #
    return (x_tile, y_tile)

def getscale(level):
    """
    gets the current scale for an image

    Args:
        level: the image resolution
    """
    tile = pow(2,17-level);
    scl   = 256/tile; 
    return(scl)

def mixingMatrix(dbname, c = None, use_default_colors = False):
    """
    takes the hex values from the database and organizes 
        them into a mixing matrix to apply to an image,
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

def getImgLayer(dbname, sampleid, ztype, level, x, y, tile = False):
    """
    gets the image hex values from a particular region from the 
        database. Convert the hex values to a png image array.
        select only one component layer
    Args:
        dbname: the wsi database to query
        sampleid: the patient sampleid to use
        ztype: the component image layer from the image
        level: the resolution plane
        x: the x position for the image in pixels(UL)
        y: the y position for the image in pixels(UL)
        tile: whether the x and y coordinates are in tile or 
            pixel type. (default: True)
    """
    if not tile:
        x, y = pixeltotile(level, x, y)
    #
    sql="""
        select img from ZoomC
        where sampleid={0} and ztype={1}
        and level={2} and x={3} and y={4}
    """.format(sampleid,ztype,level,x,y)
    #
    a = cj.executeQuery(sql,dbname);
    c = bytes.fromhex(a['img'][0][2::])
    png = Image.open(io.BytesIO(c))
    img = np.ubyte(np.array(png)); 
    #
    return img

def getImgCube(dbname, sampleid, level, x, y, tile = False):
    """
    Gets a image hex values from a particular region from the 
        database. Convert the hex values to a png image array.
        select ALL component layers
    
    Args:
        dbname: the wsi database to query
        sampleid: the patient sampleid to use
        level: the resolution plane
        x: the x position for the image in pixels(UL)
        y: the y position for the image in pixels(UL)
        tile: whether the x and y coordinates are in tile or 
            pixel type. (default: True)
    """
    #
    # if coordinates are not in 'tile' format, then apply it
    #
    if not tile:
        x, y = pixeltotile(level, x, y)
    #
    sql="""
    select ztype, img from ZoomC
    where sampleid={0}
    and level={1} and x={2} and y={3}
    order by ztype asc
    """.format(sampleid,level,x,y)
    a = cj.executeQuery(sql,dbname);
    #
    img  = np.zeros([256,256,8],dtype=np.float64);
    if a.empty:
        return(img)
    #
    # extract the image hex to bytes
    #
    for n in range(len(a)):
        c = bytes.fromhex(a['img'][n][2::])
        png = Image.open(io.BytesIO(c))
        img[:,:,(a['ztype'][n] - 1)] = np.array(png); 
    #
    return img

def getImgCubeRegion(dbname, sampleid, level, xmin, xmax, ymin, ymax):
    """
    Gets the full image for an image region
        specified by x and y min\ max values
    """
    #
    tile  = pow(2, 17-level);
    scl   = 256/tile;  
    xmin_tile, ymin_tile = pixeltotile(level, xmin, ymin)
    xmax_tile, ymax_tile = pixeltotile(level, xmax, ymax)
    #
    if xmin_tile == xmax_tile and ymin_tile == ymax_tile:
        return(getImgCube(
            dbname, sampleid, level, xmin, ymin))
    #
    tile_edge_bottom = int(
        np.floor((ymin - ymin_tile * tile) * scl))
    tile_edge_left = int(
        np.floor((xmin - xmin_tile * tile) * scl))
    tile_edge_top = int(
        np.floor((ymax - ymin) * scl))
    tile_edge_right = int(
        np.floor((xmax - xmin) * scl))
    #
    gridx, gridy = np.meshgrid(
        range(xmin_tile, xmax_tile), range(ymin_tile, ymax_tile))
    #
    grid = np.stack((gridx.reshape(-1), gridy.reshape(-1)))
    tiled_image = np.zeros((gridx.shape + (256, 256, 8)))
    mm = np.min(grid, axis = 1)
    #
    for im in range(grid.shape[1]):
        #
        x = grid[0][im]
        y = grid[1][im]
        #
        tiled_image[y - mm[1], x - mm[0], :, :, :] = getImgCube(
            dbname, sampleid, level, x, y, tile = True)
    #
    t_tiled_image = tiled_image.transpose(0, 2, 1, 3, 4)
    tshape = t_tiled_image.shape
    untiled_image = t_tiled_image.reshape(tshape[0] * 256, tshape[2] * 256, 8)
    trimmed_untiled_image = untiled_image[
        tile_edge_bottom:tile_edge_top, tile_edge_left:tile_edge_right, :]
    #
    return(trimmed_untiled_image)

def getcolorImg(dbname, imga, use_default_colors = False,
                mixing_matrix = None, contrast = 2, scaling = 40):
    """
    Returns an image after a color transformation
    
    Args:
        dbname: the wsi database to query
        imga: the image to use
        use_default_colors: use the default colors from the original 
            AstroPath publications (Default: False)
        mixing_matrix: the mixing matrix to use, 
            if left blank, defaults to the colors in the database
        contrast: the a value for scaling (b + sinh(a * x))
        scaling: the b value for scaling (b + sinh(a * x))
    """
    mat = mixingMatrix(
        dbname, c = mixing_matrix, 
        use_default_colors = use_default_colors)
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
    rgb2 = np.reshape(rgb, (imga.shape[0], imga.shape[1], 3))
    #
    return(rgb2)
