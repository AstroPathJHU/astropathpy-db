"""
sample level classes
"""
from .imgannos import imgAnnoBase
from ..geoms.celltools import cellBase

class sampleObj(imgAnnoBase, cellBase):
    """
    a sample object class from the database that 
    can do stuff
    """
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
    
    def get_ptype_regions(
        self, phenotype = 'Other', expr = None, expr_uni_positive = False, 
        anno = None, threshold = .2, threshold_method = 'max', 
        min_size = 5, dilate_size = 9, erode_size = 9, open_size = None,
        close_size = None):
        """
        gets the heatamps for the regions of interest and creates a mask based
        on thresholds and image noise reduction operations specified. 
        Args:
            ptype: the phenotype to capture 
            expr: the expression marker bit integer to capture
            anno: the annotation region to filter on
            expr_uni_positive: only positive for the 
                specified expression status vs positive for
                all combinations with that status
            threshold: the threshold to use
            threshold_method: should the threshold be 
                relative to the 'max', 'median', or the 
                'image'
            dilate_size: the size of the mask dilation
            erode_size: the size of the mask erosion (after dilation)
            open_size: the size of the open operation (dilation/erosion same size)
            close_size: the size of the close operation (erosion/dilation same size)
            filter_before: filter before the mask operations
        """
        #
        Xcnt, Ycnt, N = self.cell_2D_mesh(phenotype, expr, expr_uni_positive, anno)
        #
        mask = self.threshold_mask(N, threshold, threshold_method)
        #
        anno = self.mask_to_annotation(
            mask, min_size, dilate_size, erode_size, open_size, close_size)
        #
        return N, mask, anno


    def mask_to_annotation(
        self, mask, min_size = 5, dilate_size = 9, 
        erode_size = 9, open_size = None, close_size = None, 
        filter_before = False):
        """
        convert a mask image into an annotation for the image,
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
            final_mask = self.imsize_filter(mask, size = min_size)
        if dilate_size is not None:
            mask = self.imdilate(mask, element_size_1 = dilate_size)
        if erode_size is not None:
            mask = self.imerode(mask, element_size_1 = erode_size)
        if open_size is not None:
            mask = self.imerode(mask, element_size_1 = erode_size)
        if close_size is not None:
            mask = self.imerode(mask, element_size_1 = erode_size)
        #
        final_mask = self.imsize_filter(mask, size = min_size)
        #
        return self.mask_to_geom(final_mask)

    




    