"""
tools for interacting with and retriving images from the database
"""

import numpy, io, math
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
        self.reset_BB_px_offset()
        self.nlayers = 8
    
    @property
    def im(self):
        """
        the image used for display 
        """
        if self.__im is None:
            self.set_color_img_full()

        return self.__im
    
    @im.setter
    def im(self, value):
        self.imgBase_im_setter(value)
    
    def imgBase_im_setter(self, value):
        self.__im = value
        if hasattr(self, '_imgBase__BB') and value is None:
            self.reset_BB()
            self.__im_cube = value

    @property
    def im_cube(self):
        """
        the image cube of the im used for display 
        """
        if self.__im_cube is None:
            self.set_cube_img_full()

        return self.__im_cube
    
    @im_cube.setter
    def im_cube(self, value):
        self.imgBase_im_cube_setter(value)
    
    def imgBase_im_cube_setter(self, value):
        self.__im_cube = value
        if hasattr(self, '_imgBase__BB') and value is None:
            self.reset_BB()
            self.__im = value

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
            self.BB = ('xmin', xmin, 'xmax', xmax,
             'ymin', ymin, 'ymax', ymax)
            self.reset_BB_px_offset()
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
        self.reset_BB_px_offset()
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
        self.BB = ('xmin', xmin, 'xmax', xmax,
         'ymin', ymin, 'ymax', ymax)
        self.reset_BB_px_offset()
        #
    
    def reset_BB_px_offset(self):
        """
        reset the BB pixel offset from requested and 
        actual coordinates. Difference occurs when 
        coordinates requested lie in the center of a 
        pixel at a high resolution
        """
        self.BB_px_offset = [0, 0]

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
        x_tile = math.floor(x_fraction)
        y_tile = math.floor(y_fraction)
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

    def cube_hex_to_bytes(self, img_tile):
        """
        convert the hex values of an image into bytes

        Args:
            img_tile: an image tile as a dataframe with 
                two columns - 'ztype' (for the color layer = self.nlayers rows) 
                and 'img' (the hex value for the 256x256 image)
        """
        #
        img  = numpy.zeros([256,256,self.nlayers],dtype=numpy.float64);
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

    def get_cube_img(self, x, y, tile_ii = False):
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
        select ztype, img from dbo.ZoomC
        where sampleid in ({0})
        and level={1} and x={2} and y={3}
        order by ztype asc
        """.format(self.sampleid, self.__level, x, y)
        #
        return self.cube_hex_to_bytes(self.query(sql))

    def set_cube_img_region(self, xmin, xmax, ymin, ymax):
        """
        Gets the full image for an image region
        specified by x and y min\ max values.

        Args:
            xmin: the minimum x pixel value for the image region
            xmax: the maximum x pixel value for the image region
            ymin: the minimum y pixel value for the image region
            ymax: the maximum y pixel value for the image region
        """
        #
        self.BB = ('xmin', xmin, 'xmax', xmax, 'ymin', ymin, 'ymax', ymax)
        #
        xmin_tile, ymin_tile, xmin_f, ymin_f = self.pixel_to_tile(xmin, ymin)
        xmax_tile, ymax_tile, xmax_f, ymax_f = self.pixel_to_tile(xmax, ymax)
        #
        if xmin_tile == xmax_tile and ymin_tile == ymax_tile:
            untiled_image = self.get_cube_img(xmin, ymin) 
        else:
            untiled_image = self.get_large_image_cube_region(
                xmin_tile, xmax_tile, ymin_tile, ymax_tile)
        #
        tile_edges = self.get_fractional_tile_edges(
            xmin_f, ymin_f, xmax_f, ymax_f, xmin_tile, ymin_tile)
        #
        self.BB_px_offset = self.get_BB_px_offset(xmin_f, ymin_f)
        #
        self.im_cube = untiled_image[tile_edges[0]:tile_edges[2],
            tile_edges[1]:tile_edges[3], :]

    def get_large_image_cube_region(
        self, xmin_tile, xmax_tile, ymin_tile, ymax_tile):
        """
        get a large set of image tiles and 
        arrange them in the correct orientation
        
        Args:
            xmin_tile: the min x tile for the image 
            xmax_tile: the max x tile for the image 
            ymin_tile: the min y tile for the image  
            ymax_tile: the max y tile for the image  
        """
        #
        grid, tiled_image, grid_min = self.create_tile_grid(
            xmin_tile, xmax_tile, ymin_tile, ymax_tile)
        #
        tiles = self.query_img_cube_region(
            xmin_tile, ymin_tile, xmax_tile, ymax_tile)
        #
        # organize the tiles in the grid and covert each tile to bytes
        #
        for im in range(grid.shape[1]):
            x = grid[0][im]
            y = grid[1][im]
            tile = tiles.loc[(tiles['x'] == x) & (tiles['y'] == y)]
            tiled_image[y - grid_min[1],
             x - grid_min[0], :, :, :] = self.cube_hex_to_bytes(tile)
        #
        t_tiled_image = tiled_image.transpose(0, 2, 1, 3, 4)
        tshape = t_tiled_image.shape
        return t_tiled_image.reshape(tshape[0] * 256, tshape[2] * 256, self.nlayers)

    def create_tile_grid(
        self, xmin_tile, xmax_tile, ymin_tile, ymax_tile):
        """
        create a uniform grid to add the image tiles

        Args:
            xmin_tile: the min x tile for the image 
            xmax_tile: the max x tile for the image 
            ymin_tile: the min y tile for the image  
            ymax_tile: the max y tile for the image  
        """
        gridx, gridy = numpy.meshgrid(
            range(xmin_tile, xmax_tile+1), range(ymin_tile, ymax_tile+1))
        #
        grid = numpy.stack((gridx.reshape(-1), gridy.reshape(-1)))
        tiled_image = numpy.zeros((gridx.shape + (256, 256, self.nlayers)))
        grid_min = numpy.min(grid, axis = 1)
        #
        return grid, tiled_image, grid_min

    def query_img_cube_region(
        self, xmin_tile, ymin_tile, xmax_tile, ymax_tile):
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
        select ztype, x, y, img from dbo.ZoomC
        where sampleid in ({0})
        and level={1} and x >= {2} and x <= {4} and y >= {3} and y <={5}
        order by ztype asc
        """.format(
            self.sampleid, self.__level,
            xmin_tile, ymin_tile, xmax_tile, ymax_tile)
        #
        return self.query(sql)
    
    def get_fractional_tile_edges(
        self, xmin_f, ymin_f, xmax_f, ymax_f, xmin_tile, ymin_tile):
        """
        get the exact bb for the image using the fractional tile 
        estimations

        Args: 
            xmin_f: the x edge in tiles (float)
            ymin_f: the y edge in tiles (float)
            xmax_f: the x edge in tiles (float)
            ymax_f: the y edge in tiles (float)
            xmin_tile: min tile in x edge (int)
            ymin_tile: min tile in y edge (int)
        """
        bottom = self.get_fractional_min(ymin_f)
        left = self.get_fractional_min(xmin_f)
        top = self.get_fractional_max(ymax_f, ymin_tile)
        right = self.get_fractional_max(xmax_f, xmin_tile)
        #
        return [bottom, left, top, right]

    def get_fractional_min(self, min_f):
        """
        get the floor pixel of image relative to the 
        region of tiles extracted from the database

        Args:
            min_f: the fraction edge of the region in tile units
        """
        return math.floor(
            (min_f - numpy.floor(min_f)) * self.__tile_size * self.__scale)

    def get_fractional_max(self, max_f, min_tile):
        """
        get the ceil pixel of image relative to the 
        region of tiles extracted from the database. 

        Args:
            max_f: the fraction edge of the region in tile units
            min_tile: the minimum tile of the image (int)
        """
        return math.ceil(
            (max_f - min_tile) * self.__tile_size * self.__scale)

    def get_BB_px_offset(self, xmin_f, ymin_f):
        """
        when the requested coordinates line in the middle of a pixel
        we need to get the difference between the requested locations
        and the true locations to reference later on. This gets the x
        and y offsets.

        Args: 
            xmin_f: the x edge in tiles (float)
            ymin_f: the y edge in tiles (float)
            xmax_f: the x edge in tiles (float)
            ymax_f: the y edge in tiles (float)
        """
        #
        bottom = self.get_region_pixel_location(ymin_f)
        left = self.get_region_pixel_location(xmin_f)
        #top = self.get_region_pixel_location(ymax_f, 'max')
        #right = self.get_region_pixel_location(xmax_f, 'max')
        #
        return [self.BB[0] - left, self.BB[2] - bottom]

    def get_region_pixel_location(
        self, fractional_tile_position, edge = 'min'):
        """
        since the images are in pixels, when coordinates are provided
        they won't line up on the exact coorindates extracted. We need
        to extract the new coordinates. 

        Args: 
            fractional_tile_position: the fractional tile position 
                of the edge
            edge: 'min' or 'max'
        """
        if edge == 'max':
            return math.ceil(
                self.__tile_size * fractional_tile_position * self.__scale
                ) / self.__scale
        else:
            return math.floor(
                self.__tile_size * fractional_tile_position * self.__scale
                ) / self.__scale
    
    def set_cube_img_full(self):
        """
        get the full image cube at the image @level
        (separate layers)
        """
        xmin, xmax, ymin, ymax = self.get_pixel_BB()
        self.set_cube_img_region(xmin, xmax, ymin, ymax)

    def set_color_img_region(
        self, xmin, xmax, ymin, ymax, **kwargs):
        """
        get a region of the image at the image @level

        Args:
            xmin: the minimum x pixel value for the image region
            xmax: the maximum x pixel value for the image region
            ymin: the minimum y pixel value for the image region
            ymax: the maximum y pixel value for the image region
            **kwargs: the color settings from color_transformation  
        """
        self.set_cube_img_region(xmin, xmax, ymin, ymax)
        s.im = self.color_transformation(self.im_cube, **kwargs)
    
    def set_color_img_full(self, **kwargs):
        """
        get the full image at the image @level

        Args:
            **kwargs: the color settings from color_transformation 
        """
        self.set_cube_img_full()
        self.im = self.color_transformation(self.im_cube, **kwargs)
    
    def color_transformation(self, imga, contrast = 2, scaling = 40, **_):
        """
        Returns an image after a color transformation.
        
        Args:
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
        colvector = numpy.reshape(imga, (-1, self.nlayers))
        mx = numpy.max(colvector, axis = 0)
        a = colvector / mx
        b = scaling * numpy.sinh(contrast * a)
        #
        # apply color matrix and reshape to normal
        #
        rgb_vec = numpy.clip(numpy.dot(b, self.mixing_matrix) / 256, 0, 1);
        #
        return numpy.reshape(rgb_vec, (imga.shape[0], imga.shape[1], 3))