"""
basic database classes
"""
import matplotlib.pyplot as plt
import shapely as wkt
import cv2
import seaborn as sns
import geopandas as gpd
import numpy as np
from .queries import queriesBase
#
class sampleBase(queriesBase):
    """
    class to hold sample level info
    """
    def __init__(self, *args, sampleid = 1, **kwargs):
        super().__init__(*args, **kwargs)
        self.sampleid = sampleid
        

    @property
    def sampleid(self):
        """
        the sampleid to work with
        """
        return self.__sampleid
    
    @sampleid.setter
    def sampleid(self, value):
        self.__sampleid = value
    
    @property
    def sample_clinical(self):
        """
        the sample level clincial information, from the dbo.ExtendedClinical table
        """
        if not hasattr(self, '_sampleBase__sample_clinical'):
            self.sample_clinical = self.__sampleid
        #
        return self.__sample_clinical
    
    @sample_clinical.setter
    def sample_clinical(self, value):
        self.__sample_clinical = self.query(
            'select * from dbo.ExtendedClinical where sampleid = {0}'.format(
                self.__sampleid))
        self.__slideID = self.__sample_clinical['SlideID'][0]
        self.__Response = self.__sample_clinical['Response'][0]
        self.__LiveStatus = self.__sample_clinical['LiveStatus'][0]

    @property
    def slideID(self):
        """
        the slideID for a particular sampleid
        """
        if not hasattr(self, '_sampleBase__slideID'):
            self.sample_clinical = self.__sampleid
        else:
            print('true')
        #
        return self.__slideID

    @property
    def Response(self):
        """
        the slideID for a particular sampleid
        """
        if not hasattr(self, '_sampleBase__Response'):
            self.sample_clinical = self.__sampleid
        #
        return self.__Response

    @property
    def LiveStatus(self):
        """
        the slideID for a particular sampleid
        """
        if not hasattr(self, '_sampleBase__LiveStatus'):
            self.sample_clinical = self.__sampleid
        #
        return self.__LiveStatus

class visBase(queriesBase):
    """
    class to hold visualization methods
    """
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.geom_colors = 1
        self.im = None
    
    @property
    def geom_colors(self):
        """
        a general color pallete to use for geometries
        """
        return self.__geom_colors
    
    @geom_colors.setter
    def geom_colors(self, value):
        colors = sns.color_palette('colorblind', value)
        self.__geom_colors = colors
    
    @property
    def im(self):
        """
        the image used for display 
        """
        return self.__im
    
    @im.setter
    def im(self, value):
        self.__im = value

    @staticmethod
    def __handleaxis(ax, axisoff = True, title = ''):
        # handle some default axis settings
        ax.set_title(title)
        #
        if axisoff:
            ax.axis('off')
    
    @staticmethod
    def __createfig(ax):
        # create a figure if it does not exist
        if ax is None:
            fig = plt.figure(figsize=(5,5))
            ax = plt.axes()
        return ax

    def show_image(self, ax = None, im = None, main = True, axisoff = True, title = None):
        """
        Show the image if it's available.

        Args:
            ax: the axis to display on
            im: image to show
            main: declare that the image to be displayed 
                is the main figure not a base (will handle axes defs)
            axisoff: whether or not to turn of the axis (Default: True)
                only used if main is True
            title: the title for the axis, only used if main is True
        """
        #
        ax = self.__createfig(ax)
        if im is not None:
            ax.imshow(im)
        elif self.im is not None:
            ax.imshow(self.im)
        # if a title is provided
        if main:
            self.__handleaxis(ax, axisoff, title)
        #

    def show_sam_mask(
        self, masks, ax = None, random_color=False, im = None,
         title = '', axisoff = True, with_image = True):
        """
        From SAM model github
        https://github.com/facebookresearch/segment-anything/blob/main/notebooks/predictor_example.ipynb

        Args:
            mask: output mask from sam model
            ax: the axis to display on
            random_color: whether or not to use a random color for masks
            im: image to show (default None will not show an image)
            title: the title for the axis
            axisoff: whether or not to turn of the axis (Default: True)
        """
        #
        ax = self.__createfig(ax)
        if with_image:
            self.show_image(ax, im, main = False) 
        #
        for m in masks:
            mask = m.cpu().numpy()
            if random_color:
                color = np.concatenate(
                    [np.random.random(3), np.array([0.6])], axis=0)
            else:
                color = np.array([30/255, 144/255, 255/255, 0.6])
            h, w = mask.shape[-2:]
            mask_image = mask.reshape(h, w, 1) * color.reshape(1, 1, -1)
            ax.imshow(mask_image)
        #
        self.__handleaxis(ax, axisoff, title)
        #

    def show_geoms(
        self, geom, ax = None, im = None, title = '', alpha = .2, 
        edgecolor = 'grey', colors = None, axisoff = True, with_image = True
        ):
        """
        Show a geometery on a provided axis.

        Args:
            geom: a geometry object to display
            ax: the axis to display on
            im: image to show (default None will not show an image)
            title: the title for the axis
            alpha: the image alpha to use for geoms
            edgecolor: the edge color of the geoms
            colors: a vector of len(geom) for colors to display
                will default to use the colorblind seaborn pallete
            axisoff: whether or not to turn of the axis (Default: True)
        """
        #
        ax = self.__createfig(ax)
        if with_image:
            self.show_image(ax, im, main = False) 
        #
        if colors is None:
            self.geom_colors = len(geom)
            colors = self.geom_colors
        #
        c_count = 0
        for g in geom.geometry:
            p = gpd.GeoSeries(g)
            p.plot(ax=ax,edgecolor=edgecolor,color=colors[c_count],alpha=alpha)
            c_count += 1
        #
        self.__handleaxis(ax, axisoff, title)
        #

    def show_annos(
        self, anno, ax, im = None, title = '', alpha = 0.2,
        edgecolor = 'red', color = 'aliceblue', axisoff = True, with_image = True):
        """
        Method to show annotations on an axis with some built in defaults.

        Args:
            anno: annotation to display
            ax: the axis to display on
            im: image to show (default None will not show an image)
            edgecolor: the edge color of the geoms
            colors: color for face of the annotation
            alpha: the image alpha to use for geoms
            title: the title for the axis
            axisoff: whether or not to turn of the axis (Default: True)
        """
        ax = self.__createfig(ax)
        if with_image:
            self.show_image(ax, im, main = False) 
        anno.plot(ax=ax, edgecolor=edgecolor, color = color, alpha=alpha)
        #
        self.__handleaxis(ax, axisoff, title)
        #
    
    def size_filter(self, a, size = 500):
        # size filter
        # https://www.geeksforgeeks.org/python-opencv-connected-component-labeling-and-analysis/
        totalLabels, label_id, values, centriod  = cv2.connectedComponentsWithStats(
            a.astype(np.uint8), connectivity = 8)
        output = np.zeros(a.shape, 'uint8')
        for i in range(1, totalLabels):
            area = values[i, cv2.CC_STAT_AREA]
            if (area > size):
                output[label_id == 1] = 1
        #
        return output 

    def overlap_stats(self, a, b):
        #
        HD = wkt.hausdorff_distance(a, b)
        JI = wkt.area(wkt.intersection(a, b)) / wkt.area(wkt.union(a, b))
        DSC = (2 * wkt.area(wkt.intersection(a, b)))/ (wkt.area(a) + wkt.area(b))
        #
        return HD, JI, DSC