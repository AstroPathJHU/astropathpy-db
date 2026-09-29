# pylint: skip-file
"""basic utilities classes for images."""

from dataclasses import dataclass

import cv2
import numpy as np


@dataclass
class ImageOperationParams:
    """dataclass for a grouped image operation.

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


class ImageUtils:
    """basic image utilities class."""

    @staticmethod
    def imsize_filter(im: np.ndarray, size: int = 500) -> np.ndarray:
        """Perform a size filter on an image.

        https://www.geeksforgeeks.org/python-opencv-connected-component-labeling-and-analysis/.

        Args:
            im: the image
            size: the minimum size of objects allowed
        """
        output = np.zeros(im.shape, "uint8")
        #
        total_labels, label_id, values, _ = cv2.connectedComponentsWithStats(
            im.astype(np.uint8), connectivity=8
        )
        #
        if total_labels is None:
            return output
        #
        for i in range(1, total_labels):
            area = values[i, cv2.CC_STAT_AREA]
            if area >= size:
                output[label_id == i] = 1
        #
        return output

    @staticmethod
    def structuring_element(
        element_size_1: int = 9, element_size_2: int | None = None
    ) -> np.ndarray:
        """Get a cv structuring ellipse element.

        Args:
            element_size_1: the first dimension for the kernel
            element_size_2: the second dimension for the kernel
        """
        if element_size_2 is None:
            element_size_2 = element_size_1
        #
        return cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (element_size_1, element_size_2))

    def get_ellipse_kernel(
        self,
        kernel: np.ndarray | None = None,
        element_size_1: int | None = None,
        element_size_2: int | None = None,
    ) -> np.ndarray:
        """Get an ellipse kernel, useful for optionally providing a kernel to other functions.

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
        self,
        image: np.ndarray,
        kernel: np.ndarray | None = None,
        element_size_1: int | None = None,
        element_size_2: int | None = None,
    ) -> np.ndarray:
        """Performs a dilate operation on an image.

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
        self,
        image: np.ndarray,
        kernel: np.ndarray | None = None,
        element_size_1: int | None = None,
        element_size_2: int | None = None,
    ) -> np.ndarray:
        """Performs an erode operation on an image.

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
        self,
        image: np.ndarray,
        kernel: np.ndarray | None = None,
        element_size_1: int | None = None,
        element_size_2: int | None = None,
    ) -> np.ndarray:
        """Performs an open operation on an image, an erosion followed by a dilation.

        Args:
            image: the image to open
            kernel: if provided dilates using the kernel
            element_size_1: the first dimension for the kernel
            element_size_2: the second dimension for the kernel
        """
        kernel = self.get_ellipse_kernel(
            kernel,
            element_size_1,
            element_size_2,
        )
        #
        return cv2.morphologyEx(
            image,
            cv2.MORPH_OPEN,
            kernel,
            image,
            borderType=cv2.BORDER_REPLICATE,
        )

    def imclose(
        self,
        image: np.ndarray,
        kernel: np.ndarray | None = None,
        element_size_1: int | None = None,
        element_size_2: int | None = None,
    ) -> np.ndarray:
        """Performs a close operation on an image, a dilation followed by an erosion.

        Args:
            image: the image to open
            kernel: if provided dilates using the kernel
            element_size_1: the first dimension for the kernel
            element_size_2: the second dimension for the kernel
        """
        kernel = self.get_ellipse_kernel(
            kernel,
            element_size_1,
            element_size_2,
        )
        #
        return cv2.morphologyEx(
            image,
            cv2.MORPH_CLOSE,
            kernel,
            image,
            borderType=cv2.BORDER_REPLICATE,
        )

    def im_grouped_noise_reduction(
        self, mask: np.ndarray, params: ImageOperationParams = ImageOperationParams, **_
    ) -> np.ndarray:
        """Performing some basic image noise reduction techniques.

        Use a value of None to skip an operation, the operation order is
        dilate (9), erode (9), open (None), close (None) -- defaults in parens.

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
    def imthreshold_max(image: np.ndarray, threshold: float) -> np.ndarray:
        """Return an image thresholded by a value of 0 to 1 relative to the max.

        Args:
            image: the image
            threshold: the threshold to use of 0 to 1 (relative to the max)
        """
        if threshold < 0 or threshold > 1:
            msg = "threshold relative to the max must be values between 0 and 1"
            raise ValueError(msg)
        #
        return image / np.max(image) > threshold

    @staticmethod
    def imthreshold_median(image: np.ndarray, threshold: float) -> np.ndarray:
        """Return an image thresholded by a value relative to the median.

        Args:
            image: the image
            threshold: the threshold to use
        """
        return image / np.median(image) > threshold

    @staticmethod
    def imthreshold_image(image: np.ndarray, threshold: float) -> np.ndarray:
        """Return an image thresholded by a value relative to the image itself.

        Args:
            image: the image
            threshold: the threshold to use
        """
        return image > threshold

    @staticmethod
    def immask(image: np.ndarray) -> np.ndarray:
        """Convert an image to a mask, where image is > 0.

        Args:
            image: the image
        """
        output = np.zeros(image.shape, "uint8")
        output[image] = 1
        #
        return output

    def threshold_mask(
        self,
        image: np.ndarray,
        threshold: float = 0.2,
        threshold_method: str = "max",
        **_,
    ) -> np.ndarray:
        """Build a threholded mask from an image.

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
        msg = "threshold_method must be max, median, or image"
        raise ValueError(msg)
