"""
basic utilities classes
"""
from dataclasses import dataclass
import re
import cv2
import geopandas
import numpy
import shapely
import imantics
from sqlalchemy import create_engine, MetaData


@dataclass
class BoundingBox:
    """
    data class for a BoundingBox

    Args:
        gdf: the geometry object to scale/shift
        scale: the scale of the new image relative to the old one
        BB: the bounding box for the transformations
        BB_px_offset: the origin offset from the image
        clip: clip off the annotation not in the image
        shift: shift the annotation so that the coordinates
            line up to the edge of the image
    """

    scale: float
    bb: tuple = None
    bb_px_offset: tuple = None
    clip: bool = True
    shift: bool = True


@dataclass
class ImageOperationParams:
    """
    dataclass for a grouped image operation

    Args:
        dilate_size: the size of the image dilation
        erode_size: the size of the image erosion (after dilation)
        open_size: the size of the open operation (dilation/erosion same size)
        close_size: the size of the close operation (eros/dilation same size)
        filter_before: filter before the image operations
    """

    min_size: int = 5
    dilate_size: int = 9
    erode_size: int = 9
    open_size: int = None
    close_size: int = None
    filter_before: bool = False


#
class SpatialUtils:
    """
    basic spatial utilities class
    """

    @staticmethod
    def mask_to_geom(input_mask):
        """
        Convert an image mask (0s, and 1s) to a geopandas
        object
        """
        #
        polygons = imantics.Mask(input_mask).polygons()
        #
        points = []
        for poly_set in polygons.points:
            if numpy.shape(poly_set)[0] > 4:
                #
                poly = {"type": "Polygon", "coordinates": [poly_set.tolist()]}
                #
                points.append(shapely.geometry.shape(poly))
        #
        geo = shapely.unary_union(shapely.buffer(points, 0))
        #
        return geopandas.GeoDataFrame(index=[0], geometry=[geo])

    @staticmethod
    def overlap_stats(a, b):
        """
        define some overlap statistics of two geometeries
        and return them as an array (HD, JI, DSC)
        """
        #
        hd = shapely.hausdorff_distance(a, b)
        ji = shapely.area(shapely.intersection(a, b)) / shapely.area(
            shapely.union(a, b)
        )
        dsc = (2 * shapely.area(shapely.intersection(a, b))) / (
            shapely.area(a) + shapely.area(b)
        )
        #
        return hd, ji, dsc

    @staticmethod
    def create_2d_mesh(x, y, sc=64):
        """
        create a square 2d mesh of the provided data space

        Args:
            x: the x coordinates
            y: the y coordinates
            sc: the size of the 2d mesh bins to create
        """
        #
        sc1 = sc / 2
        #
        limits = numpy.squeeze(numpy.array([max(y), max(x)]) / sc)
        bins = ((numpy.floor(limits / sc1) + 1) * sc1).astype("int32")
        rng = [[0, bins[0] * sc], [0, bins[1] * sc]]
        #
        cnt, x_edges, y_edges = numpy.histogram2d(
            y, x, bins=bins, range=rng, density=True
        )
        #
        xdiff = abs(x_edges[2] - x_edges[1]) / 2
        x_cnt = x_edges[0:-1] - xdiff
        ydiff = abs(y_edges[2] - y_edges[1]) / 2
        y_cnt = y_edges[0:-1] - ydiff
        #
        return x_cnt, y_cnt, cnt

    def scale_geom(self, gdf, scale_settings=BoundingBox):
        """
        scale a geometry object, if xmin and ymin are
        included, will also shift the annotation to
        that origin. If xmax and ymax are also included
        will clip the region with a bounding box

        Args:
            gdf: the geometry object to scale/shift
            scale_settings: a bounding box class defined above
        """
        if scale_settings.bb_px_offset is None:
            scale_settings.bb_px_offset = [0, 0]
        #
        if scale_settings.clip:
            gdf = geopandas.clip(
                gdf,
                (
                    scale_settings.bb[0],
                    scale_settings.bb[2],
                    scale_settings.bb[1],
                    scale_settings.bb[3],
                ),
            )
        #
        if scale_settings.shift:
            gdf = gdf.geometry.translate(
                -scale_settings.bb[0], -scale_settings.bb[2]
            )
        #
        gdf = gdf.scale(
            scale_settings.scale,
            scale_settings.scale,
            origin=(
                ((scale_settings.bb_px_offset[0]) * scale_settings.scale),
                ((scale_settings.bb_px_offset[1]) * scale_settings.scale),
                0,
            ),
        )
        #
        # geopandas uses the middle of the pixel for the referencing
        # but AstroPath uses the edge
        #
        return gdf.geometry.translate(-0.5, -0.5)


class ImageUtils:
    """
    basic image utilities class
    """

    @staticmethod
    def imsize_filter(im, size=500):
        """
        perform a size filter on an image
        https://www.geeksforgeeks.org/python-opencv-connected-component-labeling-and-analysis/

        Args:
            im: the image
            size: the minimum size of objects allowed
        """
        total_labels, label_id, values, _ = cv2.connectedComponentsWithStats(
            im.astype(numpy.uint8), connectivity=8
        )
        output = numpy.zeros(im.shape, "uint8")
        for i in range(1, total_labels):
            area = values[i, cv2.CC_STAT_AREA]
            if area >= size:
                output[label_id == i] = 1
        #
        return output

    @staticmethod
    def structuring_element(element_size_1=9, element_size_2=None):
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
            cv2.MORPH_ELLIPSE, (element_size_1, element_size_2)
        )

    def get_ellipse_kernel(
        self, kernel=None, element_size_1=None, element_size_2=None
    ):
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
                kernel = self.structuring_element(
                    element_size_1, element_size_2
                )
        #
        return kernel

    def imdilate(
        self, image, kernel=None, element_size_1=None, element_size_2=None
    ):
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
            self.get_ellipse_kernel(kernel, element_size_1, element_size_2),
        )

    def imerode(
        self, image, kernel=None, element_size_1=None, element_size_2=None
    ):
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
            self.get_ellipse_kernel(kernel, element_size_1, element_size_2),
        )

    def imopen(
        self, image, kernel=None, element_size_1=None, element_size_2=None
    ):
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
            image,
            cv2.MORPH_OPEN,
            kernel,
            image,
            borderType=cv2.BORDER_REPLICATE,
        )

    def imclose(
        self, image, kernel=None, element_size_1=None, element_size_2=None
    ):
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
            image,
            cv2.MORPH_CLOSE,
            kernel,
            image,
            borderType=cv2.BORDER_REPLICATE,
        )

    def im_grouped_noise_reduction(
        self, mask, params=ImageOperationParams, **_
    ):
        """
        performing some basic image noise reduction techniques.
        Use a value of None to skip an operation, the operation order is
        dilate (9), erode (9), open (None), close (None) -- defaults in parens

        Args:
            mask: an image mask to turn into an annotation
            params: an ImageOperationParams set
        """
        #
        if params.filter_before:
            mask = self.imsize_filter(mask, size=params.min_size)
        if params.dilate_size is not None:
            mask = self.imdilate(mask, element_size_1=params.dilate_size)
        if params.erode_size is not None:
            mask = self.imerode(mask, element_size_1=params.erode_size)
        if params.open_size is not None:
            mask = self.imerode(mask, element_size_1=params.open_size)
        if params.close_size is not None:
            mask = self.imerode(mask, element_size_1=params.close_size)
        #
        return self.imsize_filter(mask, size=params.min_size)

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
            raise ValueError(
                "threshold relative to the max must be values between 0 and 1"
            )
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
        output = numpy.zeros(image.shape, "uint8")
        output[image] = 1
        #
        return output

    def threshold_mask(self, image, threshold=0.2, threshold_method="max", **_):
        """
        build a threholded mask from an image

        Args:
            image: the image to threshold
            threshold: the threshold to use
            threshold_method: should the threshold be
                relative to the 'max', 'median', or the
                'image'
        """
        if threshold_method == "max":
            return self.immask(self.imthreshold_max(image, threshold))
        if threshold_method == "median":
            return self.immask(self.imthreshold_median(image, threshold))
        if threshold_method == "image":
            return self.immask(self.imthreshold_image(image, threshold))
        #
        raise ValueError("threshold_method must be max, median, or image")


class DBUtils:
    """
    create a direct connection to the database. specifically
    helpful when we need to write a table to the database.
    More advanced permissions are needed for this.
    """

    def __init__(self):
        self.dbengine = None
        self.dbmeta = None
        self.creds = dict.fromkeys({"username", "password", "IP", "port"})

    def open_connection(self, database="test"):
        """
        create a direct database connection and return
        the engine as well as the meta data object
        for that database.

        Args:
            creds: a dictionary with username, password,
                IP and port for the connection.
            database: database to connect to
        """
        #
        self.dbengine = create_engine(
            f"""mssql+pymssql://{self.creds['username']}:{
                self.creds['password']}@{self.creds['IP']}:{
                self.creds['port']}/{database}""",
        )
        self.dbmeta = MetaData()
        self.dbmeta.reflect(bind=self.dbengine)

    def write_to_database(
        self, data, table_name, if_exists="append", index=False
    ):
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
            name=table_name, con=self.dbengine, if_exists=if_exists, index=index
        )


class ClassUtils:
    """
    useful functions to help manage classes
    """

    def __init__(self):
        """ """

    @staticmethod
    def get_classname(cl):
        """
        get the name of a class as a string.

        Args:
            cl: the class to get the name of
        """
        return cl.__name__

    def get_attrname(self, cl, attr):
        """
        get the name of a hidden attribute as a string
        (i.e. "_cl__attr")

        Args:
            cl: the class the attribute belongs to
            attr: the attribute name itself
        """
        return f"_{self.get_classname(cl)}__{attr}"

    def attr_isnone(self, cl, attr):
        """
        check if an attribute is none, returns logical
        value. True if not None and False if None

        Args:
            cl: the class for the attribute
            attr: the attribute
        """
        return getattr(self, self.get_attrname(cl, attr)) is None

    def attr_isnotnone(self, cl, attr):
        """
        check if an attribute is none, returns logical
        value. True if not None and False if None

        Args:
            cl: the class for the attribute
            attr: the attribute
        """
        return getattr(self, self.get_attrname(cl, attr)) is not None

    def setattr_byname(self, cl, attr, value):
        """
        set an attribute using its full name

        Args:
            cl: the class for the attribute
            attr: the attribute
            value: value to set the attribute to
        """
        setattr(self, self.get_attrname(cl, attr), value)

    def clear_class_attr(self, cl):
        """
        clear all attributes associated with a
        particular class (set to None)

        Args:
            cl: the class to clear attributes from
        """
        #
        for key, value in vars(cl).items():
            if re.search("^<property object at .*>$", str(value)):
                if self.attr_isnotnone(cl, key):
                    self.setattr_byname(cl, key, None)
            # delattr(self, match)
