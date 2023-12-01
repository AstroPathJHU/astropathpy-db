"""
tools for interacting with and retriving images from the database
"""

import numpy, io
from PIL import Image
from ..dbutils.samplebase import sampleBase
from ..dbutils.utils import imageUtils

class imgBase(sampleBase, imageUtils):
    """
    Class to retrieve the image data from the database.

    Args:
        level: the iamge resolution plane to use (9: max res, 1:min res)
    """
    def __init__(self, *args, level = 4, **kwargs):
        super().__init__(*args, **kwargs)
        self.level = level
        self.im = None
    
    @property
    def im(self):
        """
        the image used for display 
        """
        return self.__im
    
    @im.setter
    def im(self, value):
        self.imgBase_im_setter(value)
    
    def imgBase_im_setter(self, value):
        self.__im = value
        if hasattr(self, '_imgBase__BB') and value is None:
            self.reset_BB()

    @sampleBase.sampleid.setter
    def sampleid(self, value):
        self.sampleBase_sampleid_setter(value)
        self.imgBase_sampleid_setter(value)
    
    def imgBase_sampleid_setter(self, value):
        self.im = None
    
    @property 
    def level(self):
        """
        The image resolution plane to use (9: max res, 1:min res).
        """
        return self.__level
    
    @level.setter 
    def level(self, value):
        self.__level = value
        self.__tile_size = pow(2,17-self.__level)
        self.__scale = 256/self.__tile_size

    @property
    def scale(self):
        """
        Gets the current scale for an image. changed by the
        @level.setter.
        """
        return self.__scale

    @property
    def tile_size(self):
        """
        Gets the current tile size of the images. changed by the
        @level.setter.
        """
        return self.__tile_size
    
    @property
    def BB(self):
        """
        Bounding box of the sample to view (xmin, xmax, ymax, ymin),
        default is set to the entire resolution view at default @level.
        """
        if not hasattr(self, '_imgBase__BB'):
            xmin, xmax, ymin, ymax = self.get_pixel_BB()
            self.BB = ('xmin', xmin, 'xmax', xmax, 'ymin', ymin, 'ymax', ymax)
        #
        return self.__BB
    
    @BB.setter
    def BB(self, value):
        self.imgBase_BB_setter(value)
    
    def imgBase_BB_setter(self, value):
        """
        edit the BB string using a list of 'attribute', 'value' pairs 
        (valid attributes are xmin, ymin, xmax, ymax).
        """
        #
        # if the user sets the bounding box, they may only set
        # some of the dimensions, the other dimensions will be the
        # true edges by default
        #
        if not hasattr(self, '_imgBase__BB'):
            xmin, xmax, ymin, ymax = self.get_pixel_BB()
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

    def get_tile_BB(self):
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
        return BB['xmin'][0], BB['xmax'][0], BB['ymin'][0], BB['ymax'][0]

    def get_pixel_BB(self):
        """"
        get the bounding box of pixels for the image level
        """
        #
        xmin_tile, xmax_tile, ymin_tile, ymax_tile = self.get_tile_BB()
        xmin, ymin = self.tile_to_pixel(xmin_tile, ymin_tile)
        xmax, ymax = self.tile_to_pixel(xmax_tile + 1, ymax_tile + 1)
        #
        return xmin, xmax, ymin, ymax
    
    def reset_BB(self):
        """
        reset the bounding box for a sample to the max size
        """
        xmin, xmax, ymin, ymax = self.get_pixel_BB()
        self.BB = ('xmin', xmin, 'xmax', xmax, 'ymin', ymin, 'ymax', ymax)
        #

    def pixel_to_tile(self, x, y):
        """
        Converts the image pixel coordinates to the 
        corresponding tile coordinates in the zoomC table.
            
        Args:
            x: the x position for the image (UL) in pixels
            y: the y position for the image (UL) in pixels
        """
        #
        x_fraction = x/self.__tile_size
        y_fraction = y/self.__tile_size
        x_tile = int(numpy.floor(x_fraction))
        y_tile = int(numpy.floor(y_fraction))
        #
        return x_tile, y_tile, x_fraction, y_fraction

    def tile_to_pixel(self, x_tile, y_tile):
        """
        Converts the image tile coordinates in the zoomC table 
        to the corresponding pixel coordinates.
            
        Args:
            x_tile: the x position for the image (UL) in pixels
            y_tile: the y position for the image (UL) in pixels
        """
        #
        x = x_tile * self.__tile_size
        y = y_tile * self.__tile_size
        #
        return x, y

    def get_img_layer(self, ztype, x, y, tile_ii = False):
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
            x, y = self.pixel_to_tile(x, y)[0:2]
        #
        sql="""
            select img from ZoomC
            where sampleid in ({0}) and ztype={1}
            and level={2} and x={3} and y={4}
        """.format(
            self.sampleid, ztype, self.__level, x, y)
        #
        a = self.query(sql)
        c = bytes.fromhex(a['img'][0][2::])
        png = Image.open(io.BytesIO(c))
        img = numpy.ubyte(numpy.array(png))
        #
        return img

    @staticmethod
    def cube_hex_to_bytes(img_tile):
        #
        img  = numpy.zeros([256,256,8],dtype=numpy.float64);
        if img_tile.empty:
            return img
        #
        # extract the image hex to bytes for each image layer
        #
        for n in img_tile['ztype']:
            c = bytes.fromhex(
                img_tile.loc[img_tile['ztype'] == n]['img'].values[0][2::])
            png = Image.open(io.BytesIO(c))
            img[:,:,(n - 1)] = numpy.array(png); 
        #
        return img

    def get_img_cube(self, x, y, tile_ii = False):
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
            x, y = self.pixel_to_tile(x, y)[0:2]
        #
        sql="""
        select ztype, img from ZoomC
        where sampleid in ({0})
        and level={1} and x={2} and y={3}
        order by ztype asc
        """.format(self.sampleid, self.__level, x, y)
        #
        return self.cube_hex_to_bytes(self.query(sql))

    def query_img_cube_region(self, xmin_tile, ymin_tile, xmax_tile, ymax_tile):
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
        where sampleid in ({0})
        and level={1} and x >= {2} and x <= {4} and y >= {3} and y <={5}
        order by ztype asc
        """.format(
            self.sampleid, self.__level, xmin_tile, ymin_tile, xmax_tile, ymax_tile)
        #
        return self.query(sql)

    def get_img_cube_region(self, xmin, xmax, ymin, ymax):
        """
        Gets the full image for an image region
        specified by x and y min\ max values.
        """
        #
        self.BB = ('xmin', xmin, 'xmax', xmax, 'ymin', ymin, 'ymax', ymax)
        #
        xmin_tile, ymin_tile, xmin_f, ymin_f = self.pixel_to_tile(xmin, ymin)
        xmax_tile, ymax_tile, xmax_f, ymax_f = self.pixel_to_tile(xmax, ymax)
        #
        if xmin_tile == xmax_tile and ymin_tile == ymax_tile:
            return self.get_img_cube(xmin, ymin) 
        #
        # get the exact bb for the image using the fractional tile 
        # estimations
        #
        tile_edge_bottom = int(
            numpy.floor(((ymin_f - numpy.floor(ymin_f)) * self.__tile_size) * self.__scale))
        tile_edge_left = int(
            numpy.floor(((xmin_f - numpy.floor(xmin_f)) * self.__tile_size) * self.__scale))
        tile_edge_top = int(
            numpy.floor((ymax_f - ymin_tile) * self.__tile_size * self.__scale))
        tile_edge_right = int(
            numpy.floor((xmax_f - xmin_tile) * self.__tile_size * self.__scale))
        #
        # create a grid to add the image tiles
        #
        gridx, gridy = numpy.meshgrid(
            range(xmin_tile, xmax_tile+1), range(ymin_tile, ymax_tile+1))
        grid = numpy.stack((gridx.reshape(-1), gridy.reshape(-1)))
        tiled_image = numpy.zeros((gridx.shape + (256, 256, 8)))
        mm = numpy.min(grid, axis = 1)
        # get tiles
        tiles = self.query_img_cube_region(xmin_tile, ymin_tile, xmax_tile, ymax_tile)
        #
        # organize the tiles in the grid and covert each tile to bytes
        #
        for im in range(grid.shape[1]):
            x = grid[0][im]
            y = grid[1][im]
            tile = tiles.loc[(tiles['x'] == x) & (tiles['y'] == y)]
            tiled_image[y - mm[1], x - mm[0], :, :, :] = self.cube_hex_to_bytes(tile)
        #
        t_tiled_image = tiled_image.transpose(0, 2, 1, 3, 4)
        tshape = t_tiled_image.shape
        untiled_image = t_tiled_image.reshape(tshape[0] * 256, tshape[2] * 256, 8)
        #
        return untiled_image[
            tile_edge_bottom:tile_edge_top, tile_edge_left:tile_edge_right, :]

    def get_color_img(self, imga, contrast = 2, scaling = 40):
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
        colvector = numpy.reshape(imga, (-1, 8))
        mx = numpy.max(colvector, axis = 0)
        a = colvector / mx
        b = scaling * numpy.sinh(contrast * a)
        #
        # apply color matrix and reshape to normal
        #
        rgb_vec = numpy.clip(numpy.dot(b, self.mixing_matrix) / 256, 0, 1);
        #
        return numpy.reshape(rgb_vec, (imga.shape[0], imga.shape[1], 3))
    
    def get_color_img_region(self, xmin, xmax, ymin, ymax, contrast = 2, scaling = 40):
        """
        get a region of the image at the image @level 
        """
        return self.get_color_img(
            self.get_img_cube_region(xmin, xmax, ymin, ymax), contrast, scaling)

    def get_img_cube_full(self):
        """
        get the full image at the image @level 
        """
        xmin, xmax, ymin, ymax = self.get_pixel_BB()
        return self.get_img_cube_region(xmin, xmax, ymin, ymax)
    
    def get_color_img_full(self, contrast = 2, scaling = 40):
            """
            get the full image at the image @level 
            """
            return self.get_color_img(self.get_img_cube_full(), contrast, scaling)
           