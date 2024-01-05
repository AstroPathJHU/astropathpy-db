"""
basic utilities classes
"""
import cv2, geopandas, numpy, shapely, imantics
from sqlalchemy import create_engine, MetaData
#
class spatialUtils():
    """
    basic spatial utilities class
    """

    @staticmethod
    def mask_to_geom(input_mask) :
        """
        Convert an image mask (0s, and 1s) to a geopandas 
        object
        """
        #
        polygons = imantics.Mask(input_mask).polygons()
        #
        points = []
        for set in polygons.points:
            if numpy.shape(set)[0] > 4:
                #
                poly = {
                    'type': 'Polygon',
                    'coordinates': [set.tolist()]
                }
                #
                points.append(shapely.geometry.shape(poly))
        #
        geo = shapely.unary_union(shapely.buffer(points, 0))
        #
        return geopandas.GeoDataFrame(index=[0], geometry=[geo])

    @staticmethod
    def overlap_stats(a, b):
        #
        HD = shapely.hausdorff_distance(a, b)
        JI = shapely.area(shapely.intersection(a, b)) / shapely.area(shapely.union(a, b))
        DSC = (2 * shapely.area(shapely.intersection(a, b))) / (shapely.area(a) + shapely.area(b))
        #
        return HD, JI, DSC
    
    @staticmethod
    def convert_to_geom(df, column):
        #
        geom = geopandas.GeoDataFrame(
            df, geometry=df[column].apply(shapely.wkt.loads))
        #
        return geom
    
    def gquery(self, sql = None, long = False):
        """
        Queries a specified database with an input sql statement, 
        optionally using a 'long' Cas.Jobs query. Also does a 
        geo conversion on the geometry column 'wkt'

        Args:
            sql: the sql statement to use
            long: logical to use a long cas jobs query or not (default = FALSE)
        """
        return self.convert_to_geom(self.query(sql, long), 'wkt')

    @staticmethod
    def create_2D_mesh(x, y, sc = 64):
        #
        sc1 = sc / 2
        #
        limits = numpy.squeeze(numpy.array([max(y), max(x)]) / sc)
        bins   = ((numpy.floor(limits/sc1)+1)*sc1).astype('int32')
        rng  = [[0,bins[0]*sc],[0,bins[1]*sc]]
        #
        N, Xedges, Yedges = numpy.histogram2d(
            y, x, bins = bins, range = rng, density = True)
        #
        xdiff = abs(Xedges[2] - Xedges[1])/2
        Xcnt = Xedges[0:-1] - xdiff
        ydiff = abs(Yedges[2] - Yedges[1])/2
        Ycnt = Yedges[0:-1] - ydiff
        #
        return Xcnt, Ycnt, N
    
    @staticmethod
    def scale_geom(
        gdf, scale, BB = None, BB_px_offset = [0, 0], clip = True, shift = True, **_):
        """
        scale a geometry object, if xmin and ymin are 
        included, will also shift the annotation to
        that origin. If xmax and ymax are also included
        will clip the region with a bounding box
        
        Args:
            gdf: the geometry object to scale \ shift
            scale: the scale of the new image relative to the old one
            BB: the bounding box for the transformations
            BB_px_offset: the origin offset from the image 
            clip: clip off the annotation not in the image
            shift: shift the annotation so that the coordinates
                line up to the edge of the image
        """
        if clip:
            gdf = geopandas.clip(gdf, (BB[0], BB[2], BB[1], BB[3]))
        #
        if shift:
            gdf = gdf.geometry.translate(-BB[0],-BB[2])
        #
        gdf = gdf.scale(scale,scale,origin=(
            ((BB_px_offset[0]) * scale),
            ((BB_px_offset[1]) * scale),  0))
        #
        # geopandas uses the middle of the pixel for the referencing
        # but AstroPath uses the true edge
        #
        return gdf.geometry.translate(-.5, -.5)

class imageUtils():
    """
    basic image utilities class
    """
    @staticmethod
    def imsize_filter(im, size = 500):
        """
        perform a size filter on an image
        https://www.geeksforgeeks.org/python-opencv-connected-component-labeling-and-analysis/
        
        Args:
            im: the image
            size: the minimum size of objects allowed
        """
        totalLabels, label_id, values, centriod  = cv2.connectedComponentsWithStats(
            im.astype(numpy.uint8), connectivity = 8)
        output = numpy.zeros(im.shape, 'uint8')
        for i in range(1, totalLabels):
            area = values[i, cv2.CC_STAT_AREA]
            if (area >= size):
                output[label_id == i] = 1
        #
        return output 
    
    @staticmethod
    def structuring_element(element_size_1 = 9, element_size_2 = None):
        """
        get a cv structuring ellipse element

        Args:
            element_size_1: the first dimension for the kernel
            element_size_2: the second dimension for the kernel
        """
        if element_size_2 is None:
            element_size_2 = element_size_1
        #
        return cv2.getStructuringElement(
            cv2.MORPH_ELLIPSE,(element_size_1, element_size_2))
    
    def get_ellipse_kernel(
        self, kernel = None, 
        element_size_1 = None, element_size_2 = None):
        """
        get an ellipse kernel, useful for optionally providing a kernel
        to other functions

        Args:
            kernel: if provided returns the kernel
            element_size_1: the first dimension for the kernel
            element_size_2: the second dimension for the kernel
        """
        if kernel is None:
            if element_size_1 is None:
                kernel = self.structuring_element()
            else:
                kernel = self.structuring_element(element_size_1, element_size_2)
        #
        return kernel

    def imdilate(
        self, image, kernel = None, 
        element_size_1 = None, element_size_2 = None):
        """
        performs a dilate operation on an image

        Args:
            image: the image to dilate
            kernel: if provided dilates using the kernel
            element_size_1: the first dimension for the kernel
            element_size_2: the second dimension for the kernel
        """
        return cv2.dilate(
            image, 
            self.get_ellipse_kernel(kernel, element_size_1, element_size_2))
    
    def imerode(
        self, image, kernel = None, 
        element_size_1 = None, element_size_2 = None):
        """
        performs an erode operation on an image

        Args:
            image: the image to erode
            kernel: if provided dilates using the kernel
            element_size_1: the first dimension for the kernel
            element_size_2: the second dimension for the kernel
        """
        return cv2.erode(
            image, 
            self.get_ellipse_kernel(kernel, element_size_1, element_size_2))
    
    def imopen(
        self, image, kernel = None, 
        element_size_1 = None, element_size_2 = None):
        """
        performs an open operation on an image, an
        erosion followed by a dilation of the same size

        Args:
            image: the image to open
            kernel: if provided dilates using the kernel
            element_size_1: the first dimension for the kernel
            element_size_2: the second dimension for the kernel
        """
        kernel = self.get_ellipse_kernel(kernel, element_size_1, element_size_2)
        #
        return cv2.morphologyEx(
            image, cv2.MORPH_OPEN, kernel,
            image, borderType = cv2.BORDER_REPLICATE)
    
    def imclose(
        self, image, kernel = None, 
        element_size_1 = None, element_size_2 = None):
        """
        performs a close operation on an image, a
        dilation followed by an erosion of the same size

        Args:
            image: the image to open
            kernel: if provided dilates using the kernel
            element_size_1: the first dimension for the kernel
            element_size_2: the second dimension for the kernel
        """
        kernel = self.get_ellipse_kernel(kernel, element_size_1, element_size_2)
        #
        return cv2.morphologyEx(
            image, cv2.MORPH_CLOSE, kernel,
            image, borderType = cv2.BORDER_REPLICATE)
    
    def im_grouped_noise_reduction(
        self, mask, min_size = 5, dilate_size = 9, 
        erode_size = 9, open_size = None, close_size = None, 
        filter_before = False, **kwargs):
        """
        performing some basic image noise reduction techniques.
        Use a value of None to skip an operation, the operation order is
        dilate (9), erode (9), open (None), close (None) -- defaults in parens

        Args:
            mask: an image mask to turn into an annotation
            dilate_size: the size of the image dilation
            erode_size: the size of the image erosion (after dilation)
            open_size: the size of the open operation (dilation/erosion same size)
            close_size: the size of the close operation (erosion/dilation same size)
            filter_before: filter before the image operations
        """
        #
        if filter_before:
            mask = self.imsize_filter(mask, size = min_size)
        if dilate_size is not None:
            mask = self.imdilate(mask, element_size_1 = dilate_size)
        if erode_size is not None:
            mask = self.imerode(mask, element_size_1 = erode_size)
        if open_size is not None:
            mask = self.imerode(mask, element_size_1 = erode_size)
        if close_size is not None:
            mask = self.imerode(mask, element_size_1 = erode_size)
        #
        return self.imsize_filter(mask, size = min_size)

    @staticmethod
    def imthreshold_max(image, threshold):
        """
        return an image thresholded by a value of 
        0 to 1 relative to the max

        Args: 
            image: the image
            threshold: the threshold to use of 0 to 1 (relative to the max)
        """
        if threshold < 0 or threshold > 1:
            raise Exception(
                'threshold relative to the max must be values between 0 and 1')
        #
        return image / numpy.max(image) > threshold
    
    @staticmethod
    def imthreshold_median(image, threshold):
        """
        return an image thresholded by a value 
        relative to the median

        Args: 
            image: the image
            threshold: the threshold to use
        """
        return image / numpy.median(image) > threshold
    
    @staticmethod
    def imthreshold_image(image, threshold):
        """
        return an image thresholded by a value 
        relative to the image itself

        Args: 
            image: the image
            threshold: the threshold to use
        """
        return image > threshold

    @staticmethod
    def immask(image):
        """
        convert an image to a mask, where image is > 0
        
        Args:
            image: the image
        """
        output = numpy.zeros(image.shape, 'uint8')
        output[image] = 1
        #
        return output
    
    def threshold_mask(
        self, image, threshold = .2, threshold_method = 'max', **kwargs):
        """
        build a threholded mask from an image

        Args:
            image: the image to threshold
            threshold: the threshold to use
            threshold_method: should the threshold be 
                relative to the 'max', 'median', or the 
                'image'
        """
        if threshold_method == 'max':
            return self.immask(self.imthreshold_max(image, threshold))
        elif threshold_method == 'median':
            return self.immask(self.imthreshold_median(image, threshold))
        elif threshold_method == 'image':
            return self.immask(self.imthreshold_image(image, threshold))
        else:
            raise Exception('threshold_method must be max, median, or image')
    
class dbUtils():
    """
    create a direct connection to the database. specifically
    helpful when we need to write a table to the database. 
    More advanced permissions are needed for this.
    """
    def __init__(self):
        self.dbengine = None
        self.dbmeta = None
        self.creds = None
    
    def open_connection(self, database = 'test'):
        """
        create a direct database connection and return
        the engine as well as the meta data object 
        for that database.

        Args:
            creds: a dictionary with username, password, 
                IP and port for the connection. 
            database: database to connect to
        """
        self.dbengine = create_engine(
            f"""mssql+pymssql://{self.creds['username']}:{
                self.creds['password']}@{self.creds['IP']}:{
                self.creds['port']}/{database}""",
        )
        self.dbmeta = MetaData()
        self.dbmeta.reflect(bind=self.dbengine)
    
    def write_to_database(
        self, data, table_name, if_exists = 'append', index = False):
        """
        write data to the database
        
        Args: 
            data: the data to write
            table_name: the table name to write to
            if_exists: how to handle the write if the table
                already exists
            index: whether or not to create an index on the table
        """
        if self.dbengine is None:
            self.open_connection()
        #
        if isinstance(data, geopandas.GeoDataFrame):
            data = geopandas.GeoDataFrame.to_wkt(data)
        #
        data.to_sql(
            name=table_name, con=self.dbengine,
            if_exists = if_exists, index=index
        )



