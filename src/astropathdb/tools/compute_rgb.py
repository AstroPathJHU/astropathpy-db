"""
Classes and functions to build the rgb images
"""

from typing import Optional

import dask.array as da
from spatialdata.transformations import get_transformation

from ..logging.exceptions import InvalidImageKeyError
from ..shared._constants import APDCONST, APDBREF
from .toolutils import ToolsBase


class ApplyRGBTransformation(ToolsBase):
    """
    Private class to apply the color transformation for :class:`.AstroSample`.

    .. seealso::

        :func:`.apply_rgb_transformation`:
            - For documentation on how the color transformation is applied.
        :ref:`image_color_transformations_example`:
            - For examples of applying different color transformations.
    """

    def __init__(
        self,
        *args,
        image_element_id: Optional[str] = None,
        label: Optional[str] = None,
        contrast: Optional[float] = APDBREF.CONTRAST,
        scaling: Optional[float] = APDBREF.SCALING,
        eps: Optional[float] = 1e-6,
        **kwargs,
    ):
        super().__init__(*args, **kwargs)
        #
        self.image_element_id = self._validate_element_id(
            self._spatial.images, APDCONST.IMAGES_LABEL, image_element_id
        )
        self._img = self._spatial[self.image_element_id]
        self._get_color_vector()
        self._apply_transformation(label, contrast, scaling, eps)

    def _validate_element_id(self, element, label, element_id):
        # need to update for other things, not just images !!!!!
        if element_id is not None:
            if element_id not in self._spatial:
                raise ValueError(f"no key {element_id}")
            return element_id
            #
        n_elements = len(self._spatial.lookup_element(element, label))
        #
        if n_elements == 0:
            loading_method_string = f"load_{label}"
            if not hasattr(self._spatial, loading_method_string):
                raise ValueError(
                    f"no method for loading {label}, provide an element_id"
                )
            getattr(self._spatial, loading_method_string)()
            n_elements = 1
        #
        if n_elements == 1:
            return self._spatial.lookup_element(element, label)[0]
        #
        # more than one key returns an error
        #
        raise InvalidImageKeyError(
            self._spatial.database,
            self._spatial.sampleid,
            self._spatial.resolution.level,
        )
        #

    def _get_color_vector(self):
        self.colvector = self._img.stack(spatial=["y", "x"]).transpose(
            "spatial", "c"
        )

    def _apply_transformation(
        self,
        label: Optional[str] = None,
        contrast: Optional[float] = APDBREF.CONTRAST,
        scaling: Optional[float] = APDBREF.SCALING,
        eps: Optional[float] = 1e-6,
    ):
        max_vals = self.colvector.max(dim="spatial")
        rgb_vec = (
            float(scaling)
            * da.arcsinh(
                float(contrast) * self.colvector / (max_vals + eps)
            ).compute()
        )
        rgb_vec = da.dot(
            rgb_vec.data,
            self._spatial.cellmeta.mixing_matrix[: self._img.shape[0]],
        )
        rgb_vec = da.clip(rgb_vec, 0, 255).astype("uint8")
        #
        rgb_vec = rgb_vec.transpose(1, 0).reshape(
            3,
            self._img.shape[1],
            self._img.shape[2],
        )
        #
        if label is None:
            label = self.image_element_id.replace(
                APDCONST.IMAGES_LABEL, APDCONST.RGBS_LABEL
            )
        #
        if label in self._spatial.lookup_element(
            self._spatial.images, APDCONST.RGBS_LABEL
        ):
            del self._spatial.images[label]
        #
        self._spatial.add_astro_image(
            rgb_vec.compute(),
            label=label,
            transformations=get_transformation(self._img, get_all=True),
        )


def apply_rgb_transformation(*args, **kwargs):
    """
    Compute the color transformation for an image in :class:`.AstroSample`.

    The method normalizes the image layers for the provided image by the
    per layer maximum then applies a parameterized ``arcsinh`` transform
    to the image in the form of
    ``(scaling + archsinh(contrast * x / (max + eps)))``. Using the input
    variables where applicable.

    The method then uses the first n colors from the mixing matrix in
    :attr:`~.WsiMirror.cellmeta`, where n indicates the number of
    layers in the image.

    Args:
        image_element_id: The image element key to compute for. If no
            ``image_element_id`` is supplied the code will search in the
            ``images`` element for the sample image at the set resolution,
            loading the image if it has not yet been loaded.
        label: The label for the element which will be appended according
                to :meth:`.AstroSample.lookup_element` (Defaults to
                "rgb\\_\\ :attr:`.AstroSample.resolution.level`").
        contrast: A value for changing the contrast of the image
            transformation (Defaults to 1).
        scaling: A value for changing the scaling of the image
            transformation (Defaults to 150).
        eps: A value for changing the maximum of the image
            normalization (Defaults to 1e-6).

    .. seealso::

        :ref:`image_color_transformations_example`:
            - For examples of applying different color transformations.
        :class:`.ApplyRGBTransformation`:
            - Implementation of the transformation.
    """
    ApplyRGBTransformation(*args, **kwargs)
