"""
basic utilities classes
"""
import cv2, geopandas, numpy, shapely, imantics
#
class spatialUtils():
    """
    basic spatial utilities class
    """

    @staticmethod
    def mask_to_geom(mask) :
        """
        Convert an image mask (0s, and 1s) to a geopandas 
        object
        """
        #
        polygons = imantics.Mask(mask).polygons()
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
        DSC = (2 * shapely.area(shapely.intersection(a, b)))/ (shapely.area(a) + shapely.area(b))
        #
        return HD, JI, DSC
    
    @staticmethod
    def convert_to_geom(df, column):
        #
        geom = geopandas.GeoDataFrame(df, geometry=df[column].apply(shapely.wkt.loads))
        #
        return geom

    @staticmethod
    def create_2D_mesh(x, y):
        #
        limits = numpy.squeeze(numpy.array([max(x), max(y)]) / 64)
        bins   = (numpy.floor(limits/32)+1).astype('int32')*32
        rng  = [[0,bins[0]*64],[0,bins[1]*64]]

        N, Xedges, Yedges = numpy.histogram2d(
            y, x, bins = bins, range = rng, density = True)
        xdiff = abs(Xedges[2] - Xedges[1])/2
        Xcnt = Xedges[0:-1] - xdiff
        ydiff = abs(Yedges[2] - Yedges[1])/2
        Ycnt = Yedges[0:-1] - ydiff
        #
        return Xcnt, Ycnt, N
    
    @staticmethod
    def scale_geom(gdf, scale, BB, clip = True, shift = True):
        """
        scale a geometry object, if xmin and ymin are 
        included, will also shift the annotation to
        that origin. If xmax and ymax are also included
        will clip the region with a bounding box
        
        Args:
            gdf: the geometry object to scale \ shift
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
        return gdf.scale(scale,scale,origin=(0,0,0))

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
    
    def threshold_mask(self, image, threshold = .2, threshold_method = 'max'):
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


