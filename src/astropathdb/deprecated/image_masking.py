# pylint: skip-file
"""
Tissue Masking
get tissue masks on images. Some code is added here
in development so we don't need the full AstroPath Pipeline
as a dependency just yet.
"""

import math
import numpy as np
import cv2
from numba import njit


def get_image_tissue_mask(im_array, use_gpu=True):
    """
    From Maggie Emninzer, slight edits
    return the fully-determined overall tissue mask as a 2d array of ones and
    zeroes for a given multilayer image
    """
    (
        bg_thresholds,
        _,
    ) = get_background_thresholds_and_pixel_hists_for_rectangle_image(
        im_array.astype(np.uint8)
    )
    bg_thresholds = np.array(bg_thresholds)
    # smooth the image
    sm_img_array = smooth_image_worker(
        im_array, CONST.TISSUE_MASK_SMOOTHING_SIGMA, gpu=use_gpu
    )
    # threshold all the image layers
    thresholded_image = get_thresholded_image_compiled(
        sm_img_array, bg_thresholds[np.newaxis, np.newaxis, :]
    )
    # make masks for each individual layer
    layer_masks = []
    layer_mask = None
    #
    for li in range(im_array.shape[-1]):
        if use_gpu:
            try:
                # convert to UMat to use on the GPU
                layer_mask = cv2.UMat(thresholded_image[:, :, li])
            except ValueError:
                use_gpu = False
        if not use_gpu:
            layer_mask = thresholded_image[:, :, li]
        # small close/open
        cv2.morphologyEx(
            layer_mask,
            cv2.MORPH_CLOSE,
            CONST.SMALL_CO_EL,
            layer_mask,
            borderType=cv2.BORDER_REPLICATE,
        )
        cv2.morphologyEx(
            layer_mask,
            cv2.MORPH_OPEN,
            CONST.SMALL_CO_EL,
            layer_mask,
            borderType=cv2.BORDER_REPLICATE,
        )
        if use_gpu:
            layer_mask = layer_mask.get()
        layer_masks.append(layer_mask)
    # find the well-defined tissue and background in each layer group
    overall_tissue_mask = np.zeros_like(layer_masks[0])
    overall_background_mask = np.zeros_like(layer_masks[0])
    total_stacked_masks = np.zeros_like(layer_masks[0])

    for li in range(im_array.shape[-1]):
        stacked_masks = layer_masks[li]
        total_stacked_masks += stacked_masks
        overall_tissue_mask[stacked_masks == 1] += 10 if li == 0 else 1
        overall_background_mask[stacked_masks == 0] += 10 if li == 0 else 1

    overall_tissue_mask = get_thresholded_image_compiled(
        overall_tissue_mask, 10
    )
    overall_background_mask = get_thresholded_image_compiled(
        overall_background_mask, 10
    )
    # final mask has tissue=1, background=0
    final_mask = np.zeros_like(layer_masks[0]) + 2
    final_mask[overall_tissue_mask == 1] = 1
    final_mask[overall_background_mask == 1] = 0
    # anything left over is signal if it's stacked in at least 60% of the
    #    total number of layers
    thresholded_stacked_masks = get_thresholded_image_compiled(
        total_stacked_masks, 0.6 * im_array.shape[-1]
    )
    final_mask[final_mask == 2] = thresholded_stacked_masks[final_mask == 2]
    if np.min(final_mask) != np.max(final_mask):
        # filter the tissue and background portions to get rid of the small
        #   islands
        final_mask = get_size_filtered_mask(
            final_mask, min_size=CONST.TISSUE_MIN_SIZE
        )
        if use_gpu:
            try:
                # convert to UMat
                final_mask = cv2.UMat(final_mask)
            except ValueError:
                use_gpu = False
        # medium size close/open to smooth out edges
        cv2.morphologyEx(
            final_mask,
            cv2.MORPH_CLOSE,
            CONST.MEDIUM_CO_EL,
            final_mask,
            borderType=cv2.BORDER_REPLICATE,
        )
        cv2.morphologyEx(
            final_mask,
            cv2.MORPH_OPEN,
            CONST.MEDIUM_CO_EL,
            final_mask,
            borderType=cv2.BORDER_REPLICATE,
        )
        if use_gpu:
            final_mask = final_mask.get()
    return final_mask


@njit
def otsu(hist_norm, q, max_val, bins, i, thresh, fn_min):
    """
    get the threshold at a single max
    """
    p1 = hist_norm[:i]
    p2 = hist_norm[i:]  # probabilities
    q1, q2 = q[i], q[max_val - 1] - q[i]  # cum sum of classes
    #
    if q1 < 1.0e-6 or q2 < 1.0e-6:
        return thresh, fn_min
    b1 = bins[:i]
    b2 = bins[i:]  # weights
    # finding means and variances
    m1, m2 = np.sum(p1 * b1) / q1, np.sum(p2 * b2) / q2
    v1, v2 = (
        np.sum(((b1 - m1) ** 2) * p1) / q1,
        np.sum(((b2 - m2) ** 2) * p2) / q2,
    )
    # calculates the minimization function
    fn = v1 * q1 + v2 * q2
    if fn < fn_min:
        fn_min = fn
        thresh = i
    #
    return thresh, fn_min


def get_otsu_threshold(pixel_hist):
    """
    Otsu Thresholding
    From Maggie Emninzer get otsu thresholds on images. Added here
    in development so we don't need the full AstroPath Pipeline
    as a dependency just yet.

    helper function to determine the Otsu threshold given a histogram of pixel
    values algorithm from python code at
    https://docs.opencv.org/3.4/d7/d4d/tutorial_py_thresholding.html
    reimplemented here compiled with numba/njit for speed and to increase
    resolution to 16bit
    """
    # normalize histogram
    hist_norm = pixel_hist / pixel_hist.sum()
    # get cumulative distribution function
    q = hist_norm.cumsum()
    # find the upper limit of the histogram
    max_val = len(pixel_hist)
    # set up the loop to determine the threshold
    bins = np.arange(max_val)

    fn_min = np.inf

    thresh = -1
    # loop over all possible values to find where the function is minimized
    for i in range(1, max_val):
        thresh, fn_min = otsu(hist_norm, q, max_val, bins, i, thresh, fn_min)
    # return the threshold
    return thresh


def moment(hist, n, standardized=True):
    """
    helper function to calculate the nth moment of a histogram
    used in finding the skewness and kurtosis
    """
    norm = 1.0 * hist.sum()
    # if there are no entries the moments are undefined
    if norm == 0.0:
        return float("NaN")
    mean = 0.0
    for k, p in enumerate(hist):
        mean += p * k
    mean /= norm
    var = 0.0
    mom = 0.0
    for k, p in enumerate(hist):
        var += p * ((k - mean) ** 2)
        mom += p * ((k - mean) ** n)
    var /= norm
    mom /= norm
    # if the moment is zero, then the histogram was just one bin and the
    #   moment is undefined
    if mom == 0:
        return float("NaN")
    if standardized:
        return mom / (var ** (n / 2.0))
    return mom


def get_layer_otsu_thresholds_and_weights(hist):
    """
    # helper function to get a list of all the Otsu thresholds for a single
    #   layer's pixel histogram
    # and a corresponding list of weights for which is the best
    """
    next_it_pixels = hist

    skew = 1000.0
    test_thresholds = []

    test_weighted_skew_slopes = []
    # iterate calculating and applying the Otsu threshold values
    while not math.isnan(skew):
        # get the threshold from OpenCV's Otsu thresholding procedure
        test_threshold = get_otsu_threshold(next_it_pixels)
        # calculate the skew and kurtosis of the pixels that would be
        #   background at this threshold
        bg_pixels = hist[: test_threshold + 1]
        skew = moment(bg_pixels, 3)
        if not math.isnan(skew):
            test_thresholds.append(test_threshold)
            skewslope = (
                moment(hist[: test_threshold + 2], 3)
                - moment(hist[:test_threshold], 3)
            ) / 2.0
            test_weighted_skew_slopes.append(
                skewslope / skew if not math.isnan(skewslope) else 0
            )
        # set the next iteration's pixels
        next_it_pixels = bg_pixels
    # sort the lists in order of decreasing weight
    if len(test_weighted_skew_slopes) > 0 and len(test_thresholds) > 0:
        weights_thresholds = list(
            zip(test_weighted_skew_slopes, test_thresholds)
        )
        weights_thresholds.sort(reverse=True)
        test_weighted_skew_slopes, test_thresholds = zip(*weights_thresholds)
    return test_thresholds, test_weighted_skew_slopes


#
def find_layer_thresholds(layer_hists):
    """
    a helper function to take a list of layer histograms and return the list
    of optimal thresholds
    """
    # first figure out how many layers there are
    nlayers = layer_hists.shape[-1] if len(layer_hists.shape) > 1 else 1
    best_thresholds = []
    # for each layer
    for li in range(nlayers):
        # get the list of thresholds and their weights
        if nlayers > 1:
            (
                test_thresholds,
                _,
            ) = get_layer_otsu_thresholds_and_weights(layer_hists[:, li])
        else:
            (
                test_thresholds,
                _,
            ) = get_layer_otsu_thresholds_and_weights(layer_hists)
        # figure out the best threshold from them and add it to the list
        if len(test_thresholds) < 1:
            best_thresholds.append(0)
        else:
            best_thresholds.append(test_thresholds[0])
    if nlayers == 1:
        best_thresholds = best_thresholds[0]
    return best_thresholds


def get_background_thresholds_and_pixel_hists_for_rectangle_image(rimg):
    """
    Return the optimal background thresholds and pixel histograms by
    layer for a given rectangle image (this function is in utilities and not
    a function of a rectangle so several iterations of it can be run in
    parallel)
    """
    smoothed_im = smooth_image_worker(
        rimg, CONST.TISSUE_MASK_SMOOTHING_SIGMA, gpu=True
    )
    nbins = np.iinfo(rimg.dtype).max + 1
    layer_hists = np.zeros((nbins, rimg.shape[-1]), dtype=np.uint64)
    for li in range(rimg.shape[-1]):
        layer_hists[:, li], _ = np.histogram(
            smoothed_im[:, :, li],  # pylint: disable=unsubscriptable-object
            nbins,
            (0, nbins),
        )
    thresholds = find_layer_thresholds(layer_hists)
    return thresholds, layer_hists


def smooth_image_worker(im_array, smoothsigma, gpu=False):
    """
    img utils
    From Maggie Eminizer helpful utilies on images. Added here
    in development so we don't need the full AstroPath Pipeline
    as a dependency just yet.

    # smooth an image with a Gaussian filter of the specified size
    # runs on the CPU by default, but can try to be run on the GPU by passing
    gpu=True
    """
    if gpu:
        try:
            im_in_umat = cv2.UMat(im_array)
            im_out_umat = cv2.UMat(np.empty_like(im_array))
            cv2.GaussianBlur(
                im_in_umat,
                (0, 0),
                smoothsigma,
                im_out_umat,
                borderType=cv2.BORDER_REPLICATE,
            )
            return im_out_umat.get()
        except ValueError:
            pass
    return cv2.GaussianBlur(
        im_array, (0, 0), smoothsigma, borderType=cv2.BORDER_REPLICATE
    )


class Const:
    """
    From Maggie Eminizer & AstroPathPipeline, constants defined for image
    masking
    """

    @property
    def TISSUE_MASK_SMOOTHING_SIGMA(self):
        """
        the sigma, in pixels, of the gaussian smoothing applied to images
        before thresholding/masking masking morphology transformations
        """
        return 5

    @property
    def TISSUE_MIN_SIZE(self):
        """
        minimum size in pixels of individual structure elements allowed in
        tissue masks
        """
        return 2500

    @property
    def SMALL_CO_EL(self):
        """
        element for first small close/open in tissue masks
        """
        if self.__small_co_el is None:
            self.__small_co_el = cv2.getStructuringElement(
                cv2.MORPH_ELLIPSE, (9, 9)
            )
        return self.__small_co_el

    @property
    def MEDIUM_CO_EL(self):
        """
        element for medium-sized close/open morphology transformations
        """
        if self.__medium_co_el is None:
            self.__medium_co_el = cv2.getStructuringElement(
                cv2.MORPH_ELLIPSE, (18, 18)
            )
        return self.__medium_co_el

    def __init__(self):
        # some placeholders to only run functions once
        # self.__window_el = None
        # self.__smaller_window_el = None
        self.__small_co_el = None
        self.__medium_co_el = None


CONST = Const()


@njit
def get_thresholded_image_compiled(image, thresholds, invert=False):
    """
    perform on compiled image
    """
    if invert:
        return (np.where(image > thresholds, 0, 1)).astype(np.uint8)

    return (np.where(image > thresholds, 1, 0)).astype(np.uint8)


#
def get_size_filtered_mask(mask, min_size, both=True, invert=False):
    """
    return a binary mask with all of the areas smaller than min_size removed

    Args:
        both: True if regions of ones and zeros should both be filtered
            (just recursively calls the function with !invert)
        invert: True if regions of zeros instead of ones should be filtered
    """
    if invert:
        mask = (np.where(mask == 1, 0, 1)).astype(mask.dtype)
    nb_components, output, stats, _ = cv2.connectedComponentsWithStats(
        mask, connectivity=8
    )
    sizes = stats[1:, -1]

    nb_components = nb_components - 1
    new_mask = np.zeros_like(mask)
    for i in range(0, nb_components):
        if sizes[i] >= min_size:
            new_mask[output == i + 1] = 1
    if invert:
        new_mask = (np.where(new_mask == 1, 0, 1)).astype(mask.dtype)
    if both:
        return get_size_filtered_mask(
            new_mask, min_size, both=False, invert=(not invert)
        )
    return new_mask
