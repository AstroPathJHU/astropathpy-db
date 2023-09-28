"""
tools for interacting with and retriving images from the database
"""

import numpy as np
from PIL import Image
import pandas as pd
import io
from ..dbutils.utils import sampleBase, visBase

class imgBase(sampleBase, visBase):
    """
    Class to retrieve the image data from the database.

    Args:
        level: the iamge resolution plane to use (9: max res, 1:min res)
        use_default_colors: use the mixing matrix from the original astropath 
            publication
        mixing_matrix: use an inputted mixing_matrix (a pandas df: (layer #, hexcolor)).
            superceded by use_default_colors
    """
    def __init__(self, *args, level = 4, use_default_colors = False, mixing_matrix = None, **kwargs):
        super().__init__(*args, **kwargs)
        self.__use_default_colors = use_default_colors
        self.__mixing_matrix = mixing_matrix
        self.level = level
        
    @property 
    def level(self):
        """
        The image resolution plane to use (9: max res, 1:min res).
        """
        return self.__level
    
    @level.setter 
    def level(self, value):
        self.__level = value
        self.__tilesize = pow(2,17-self.__level)
        self.__scale = 256/self.__tilesize

    @property
    def scale(self):
        """
        Gets the current scale for an image. changed by the
        @level.setter.
        """
        return self.__scale

    @property
    def tilesize(self):
        """
        Gets the current tile size of the images. changed by the
        @level.setter.
        """
        return self.__tilesize
    
    @property
    def BB(self):
        """
        Bounding box of the sample to view (xmin, xmax, ymax, ymin),
        default is set to the entire resolution view at default @level.
        """
        if not hasattr(self, '_imgBase__BB'):
            xmin, xmax, ymin, ymax = self.getpixelBB()
            self.BB = ('xmin', xmin, 'xmax', xmax, 'ymin', ymin, 'ymax', ymax)
        #
        return self.__BB
    
    @BB.setter
    def BB(self, value):
        """
        edit the samples string using a list of 'attribute', 'value' pairs 
        (valid attributes are xmin, ymin, xmax, ymax).
        """
        #
        # if the user sets the bounding box, they may only set
        # some of the dimensions, the other dimensions will be the
        # true edges by default
        #
        if not hasattr(self, '_imgBase__BB'):
            xmin, xmax, ymin, ymax = self.getpixelBB()
            self.__BB = [xmin, xmax, ymin, ymax]
        #
        # for each edge input, update the bounding box
        #
        for v in range(0, len(value), 2):
            if value[v] == 'xmin':
                self.__BB[0] = value[v+1]
            elif value[v] == 'xmax':
                self.__BB[1] = value[v+1]
            elif value[v] == 'ymin':
                self.__BB[2] = value[v+1]
            elif value[v] == 'ymax':
                self.__BB[3] = value[v+1]
        #

    def gettileBB(self):
        """"
        get the bounding box of tiles for the image level
        """
        sql = """
            select min(x) xmin, min(y) ymin, max(x) xmax, max(y) ymax
            from dbo.ZoomC
            where level = {0}
            and sampleid = {1}
        """.format(self.level, self.sampleid)
        #
        BB = self.query(sql)
        #
        return (BB['xmin'][0], BB['xmax'][0], BB['ymin'][0], BB['ymax'][0])

    def getpixelBB(self):
        """"
        get the bounding box of pixels for the image level
        """
        #
        xmin_tile, xmax_tile, ymin_tile, ymax_tile = self.gettileBB()
        xmin, ymin = self.tiletopixel(xmin_tile, ymin_tile)
        xmax, ymax = self.tiletopixel(xmax_tile + 1, ymax_tile + 1)
        #
        return(xmin, xmax, ymin, ymax)

    def pixeltotile(self, x, y):
        """
        Converts the image pixel coordinates to the 
        corresponding tile coordinates in the zoomC table.
            
        Args:
            x: the x position for the image (UL) in pixels
            y: the y position for the image (UL) in pixels
        """
        #
        x_fraction = x/self.__tilesize
        y_fraction = y/self.__tilesize
        x_tile = int(np.floor(x_fraction))
        y_tile = int(np.floor(y_fraction))
        #
        return (x_tile, y_tile, x_fraction, y_fraction)

    def tiletopixel(self, x_tile, y_tile):
        """
        Converts the image tile coordinates in the zoomC table 
        to the corresponding pixel coordinates.
            
        Args:
            x_tile: the x position for the image (UL) in pixels
            y_tile: the y position for the image (UL) in pixels
        """
        #
        x = x_tile * self.__tilesize
        y = y_tile * self.__tilesize
        #
        return (x, y)

    @property
    def DEFAULT_MIXING_MATRIX(self):
        """
        The default colors applied in the original astropath
        publication.
        """
        mixing_data = [
            [0, '#0000FF'],
            [1, '#7BC043'],
            [2, '#F4E76F'],
            [3, '#EE4035'],
            [4, '#F37736'],
            [5, '#2CBECC'], 
            [6, '#B361B4'], 
            [7, '#000000']]
        return pd.DataFrame(mixing_data, columns = ('layer', 'Color'))

    @property
    def DB_MIXING_MATRIX(self):
        sql = """
            select layer, Color 
            from dbo.MergeConfig 
            where BatchID = (select min(BatchID) from dbo.MergeConfig)
            """
        return self.query(sql)

    @property
    def mixingMatrix(self):
        """
        Takes the hex values from the database and organizes 
        them into a mixing matrix to apply to an image,
        optionally supply a pandas dataframe with a color field and 
        color for each layer.
        """
        #
        if not hasattr(self, '_imgBase__mixingMatrix'):
            if self.__use_default_colors:
                self.mixingMatrix = self.DEFAULT_MIXING_MATRIX
            elif self.__mixing_matrix is not None:
                self.mixingMatrix = self.__mixing_matrix
            else:
                self.mixingMatrix = self.DB_MIXING_MATRIX 
        #
        return self.__mixingMatrix

    @mixingMatrix.setter
    def mixingMatrix(self, hexcolors):
        #
        m = np.zeros((len(hexcolors), 3))
        #    
        for n in np.arange(len(hexcolors)):
            c1 = hexcolors['Color'].iloc[n][1:]
            for a in range(3):
                idx = 2*a
                m[n, a] = 16 * int(c1[idx], 16) + int(c1[idx + 1], 16)
        self.__mixingMatrix = (m / 256)

    def getImgLayer(self, ztype, x, y, tile_ii = False):
        """
        Gets the image hex values from a particular region from the 
        database. Convert the hex values to a png image array,
        select only one component layer.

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
        if not tile_ii:
            x, y = self.pixeltotile(x, y)[0:2]
        #
        sql="""
            select img from ZoomC
            where sampleid={0} and ztype={1}
            and level={2} and x={3} and y={4}
        """.format(
            self.sampleid, ztype, self.__level, x, y)
        #
        a = self.query(sql)
        c = bytes.fromhex(a['img'][0][2::])
        png = Image.open(io.BytesIO(c))
        img = np.ubyte(np.array(png))
        #
        return img

    @staticmethod
    def CubeHextoBytes(img_tile):
        #
        img  = np.zeros([256,256,8],dtype=np.float64);
        if img_tile.empty:
            return(img)
        #
        # extract the image hex to bytes for each image layer
        #
        for n in img_tile['ztype']:
            c = bytes.fromhex(
                img_tile.loc[img_tile['ztype'] == n]['img'].values[0][2::])
            png = Image.open(io.BytesIO(c))
            img[:,:,(n - 1)] = np.array(png); 
        #
        return img

    def getImgCube(self, x, y, tile_ii = False):
        """
        Gets a image hex values from a particular region from the 
        database. Convert the hex values to a png image array,
        select ALL component layers.
        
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
        if not tile_ii:
            x, y = self.pixeltotile(x, y)[0:2]
        #
        sql="""
        select ztype, img from ZoomC
        where sampleid={0}
        and level={1} and x={2} and y={3}
        order by ztype asc
        """.format(self.__sampleid, self.__level, x, y)
        img_tile = self.query(sql);
        #
        return self.CubeHextoBytes(img_tile)

    def queryImgCubeRegion(self, xmin_tile, ymin_tile, xmax_tile, ymax_tile):
        """
        Gets a image hex values from a particular region from the 
        database. Convert the hex values to a png image array,
        select ALL component layers.
        
        Args:
            dbname: the wsi database to query
            sampleid: the patient sampleid to use
            level: the resolution plane
            x: the x positions for the image in pixels(UL)
            y: the y positions for the image in pixels(UL)
            tile: whether the x and y coordinates are in tile or 
                pixel type. (default: True)
        """
        #
        sql="""
        select ztype, x, y, img from ZoomC
        where sampleid={0}
        and level={1} and x >= {2} and x <= {4} and y >= {3} and y <={5}
        order by ztype asc
        """.format(
            self.sampleid, self.__level, xmin_tile, ymin_tile, xmax_tile, ymax_tile)
        img_tile = self.query(sql)
        #
        return img_tile

    def getImgCubeRegion(self, xmin, xmax, ymin, ymax):
        """
        Gets the full image for an image region
        specified by x and y min\ max values.
        """
        #
        xmin_tile, ymin_tile, xmin_f, ymin_f = self.pixeltotile(xmin, ymin)
        xmax_tile, ymax_tile, xmax_f, ymax_f = self.pixeltotile(xmax, ymax)
        #
        if xmin_tile == xmax_tile and ymin_tile == ymax_tile:
            return(self.getImgCube(xmin, ymin))
        #
        # get the exact bb for the image using the fractional tile 
        # estimations
        #
        tile_edge_bottom = int(
            np.floor(((ymin_f - np.floor(ymin_f)) * self.__tilesize) * self.__scale))
        tile_edge_left = int(
            np.floor(((xmin_f - np.floor(xmin_f)) * self.__tilesize) * self.__scale))
        tile_edge_top = int(
            np.floor((ymax_f - ymin_tile) * self.__tilesize * self.__scale))
        tile_edge_right = int(
            np.floor((xmax_f - xmin_tile) * self.__tilesize * self.__scale))
        #
        # create a grid to add the image tiles
        #
        gridx, gridy = np.meshgrid(
            range(xmin_tile, xmax_tile+1), range(ymin_tile, ymax_tile+1))
        grid = np.stack((gridx.reshape(-1), gridy.reshape(-1)))
        tiled_image = np.zeros((gridx.shape + (256, 256, 8)))
        mm = np.min(grid, axis = 1)
        # get tiles
        tiles = self.queryImgCubeRegion(xmin_tile, ymin_tile, xmax_tile, ymax_tile)
        #
        # organize the tiles in the grid and covert each tile to bytes
        #
        for im in range(grid.shape[1]):
            x = grid[0][im]
            y = grid[1][im]
            tile = tiles.loc[(tiles['x'] == x) & (tiles['y'] == y)]
            tiled_image[y - mm[1], x - mm[0], :, :, :] = self.CubeHextoBytes(tile)
        #
        t_tiled_image = tiled_image.transpose(0, 2, 1, 3, 4)
        tshape = t_tiled_image.shape
        untiled_image = t_tiled_image.reshape(tshape[0] * 256, tshape[2] * 256, 8)
        trimmed_untiled_image = untiled_image[
            tile_edge_bottom:tile_edge_top, tile_edge_left:tile_edge_right, :]
        #
        return trimmed_untiled_image

    def getColorImg(self, imga, contrast = 2, scaling = 40):
        """
        Returns an image after a color transformation.
        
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
        rgb_vec = np.clip(np.dot(b, self.mixingMatrix) / 256, 0, 1);
        rgb = np.reshape(rgb_vec, (imga.shape[0], imga.shape[1], 3))
        #
        return(rgb)
    
    def getImgCubeFull(self):
        """
        get the full image at the image @level 
        """
        xmin, xmax, ymin, ymax = self.getpixelBB()
        #
        return self.getImgCubeRegion(xmin, xmax, ymin, ymax)
    
    def getColorImgFull(self, contrast = 2, scaling = 40):
            """
            get the full image at the image @level 
            """
            ImgFull = self.getImgCubeFull()
            rgb2 = self.getColorImg(ImgFull, contrast, scaling)
            return rgb2
           
    def getColorImgRegion(self, xmin, xmax, ymin, ymax, contrast = 2, scaling = 40):
            """
            get the full image at the image @level 
            """
            img = self.getImgCubeRegion(xmin, xmax, ymin, ymax)
            rgb2 = self.getColorImg(img, contrast, scaling)
            return rgb2
           