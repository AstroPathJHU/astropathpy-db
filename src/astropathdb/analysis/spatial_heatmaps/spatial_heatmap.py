"""
Classes and functions to build a heatmap on a single variable
"""

import math
from typing import Optional

import cv2
import matplotlib.pyplot as plt
import numpy

from ...spatialobject import AstroSample
from ...shared.utils.spatial import SpatialUtils


class BuildHeatmap:
    """
    Build a single dimensional heatmap
    """

    def __init__(
        self,
        spatial: AstroSample,
        column: Optional[str] = None,
        log_transform: Optional[bool] = True,
        scale: Optional[float] = 256,
        density: Optional[bool] = True,
        cmap: Optional[str] = "inferno",
        alpha: Optional[float] = 0.5,
    ):
        #
        self.__spatial: AstroSample = spatial
        self.column: str = column
        self.log_transform: bool = log_transform
        self.scale: float = scale
        self.density: bool = density
        self.cmap = cmap
        self.alpha = alpha

    def get_expression_weights(self):
        """
        Return weights for each x and y spot of the column attribute
        """
        #
        if self.column is None:
            return None
        #
        ids = self.__spatial.tables["mIF"].var.index.get_loc(self.column)
        d = self.__spatial.tables["mIF"].X[:, ids]
        #
        if self.log_transform:
            d = numpy.log2(d + 1e-6)
        #
        d[d < 0] = 0
        return d

    def get_2d_mesh_on_astrosample(self, weights):
        """
        Use the 2D mesh function with the given params
        """
        x = self.__spatial["mIF"].obsm["spatial"][:, 1]
        y = self.__spatial["mIF"].obsm["spatial"][:, 0]
        #
        return SpatialUtils.create_2d_mesh(
            x, y, scale=self.scale, density=self.density, weights=weights
        )

    def rescale_mesh(self, mesh):
        """
        Rescale the 2D mesh to the image coordinates
        """
        #
        bb = [
            math.floor(x / self.scale)
            for x in [
                self.__spatial.bb["xmin_pixels"],
                self.__spatial.bb["xmax_pixels"],
                self.__spatial.bb["ymin_pixels"],
                self.__spatial.bb["ymax_pixels"],
            ]
        ]
        scale_factor = self.__spatial.resolution.scale * self.scale
        #
        clipped_mesh = mesh[bb[2] : bb[3], bb[0] : bb[1]]
        # transformation
        transform_matrix = numpy.array(
            [[scale_factor, 0, 0], [0, scale_factor, 0], [0, 0, 1]]
        )
        transform_array = numpy.float32(
            transform_matrix.flatten()[:6].reshape(2, 3)
        )
        #

        #
        im_shape = self.__spatial[
            self.__spatial.lookup_element("_image_", self.__spatial.images)[0]
        ].shape
        #
        return cv2.warpAffine(
            clipped_mesh, transform_array, (im_shape[2], im_shape[1])
        )

    def apply_color_mapping_to_matrix(self, rescaled_mesh):
        """
        Apply the cmap to get a colored version of a mesh
        """
        #
        normalized_mesh = rescaled_mesh / rescaled_mesh.max()
        normalized_mesh = numpy.ma.masked_where(
            normalized_mesh == 0, normalized_mesh
        )  # ?
        #
        colormap = plt.get_cmap(self.cmap)
        colormap.set_bad(color="black")  # set background
        #
        return colormap(normalized_mesh)[
            :, :, 0:3
        ]  # apply color map and get rgb
        #

    def alpha_shade_with_image(self, heatmap):
        """
        add two images with alpha shading
        """
        #
        heatmap = numpy.transpose(heatmap, (2, 0, 1))  # reshape
        heatmap2 = heatmap / heatmap.max()  # renormalize
        color_mesh = (1 - self.alpha) * self.__spatial[
            self.__spatial.lookup_element("_rgb_", self.__spatial.images)[0]
        ] + self.alpha * heatmap2  # add to image
        #
        return color_mesh

    def get_heatmap(self):
        """
        Compute a spatial heatmap for the parameters
        """
        weights = self.get_expression_weights()
        _, _, mesh = self.get_2d_mesh_on_astrosample(weights=weights)
        rescaled_mesh = self.rescale_mesh(mesh)
        return self.apply_color_mapping_to_matrix(rescaled_mesh)

    def get_overlaid_heatmap(self):
        """
        get a heatmap overlaid with it's correspondin image
        """
        heatmap = self.get_heatmap()
        return self.alpha_shade_with_image(heatmap)

    def store_spatial_heatmap(self, heatmap, label=None):
        """
        stores the spatial heatmap in the images section of the data object
        """
        if label is None:
            label = f"sampleid_{self.__spatial.sampleid}_hmap_{self.scale}"
            if self.column is not None:
                label = f"{label}_{self.column}"
        #
        self.__spatial.add_astro_image(heatmap, label=label)


def get_spatial_heatmap(
    *args,
    store: Optional[bool] = True,
    label: Optional[str] = None,
    overlaid: Optional[bool] = True,
    **kwargs,
):
    """
    Gets the spatial heatmap and optionally stores it
    """
    hmap_cls = BuildHeatmap(*args, **kwargs)
    #
    if overlaid:
        hmap = hmap_cls.get_overlaid_heatmap()
    else:
        hmap = hmap_cls.get_overlaid_heatmap()
    #
    if store:
        hmap_cls.store_spatial_heatmap(hmap, label=label)
        return None
    return hmap
