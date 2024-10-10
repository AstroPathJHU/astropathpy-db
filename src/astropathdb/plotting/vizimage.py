"""
Methods and classes for visualizing images
"""

from collections.abc import Mapping
from types import MappingProxyType
from typing import Optional, Any, Union

import xarray

from ..logging.exceptions import InvalidImageKeyError
from ..shared._constants import APDCONST
from ..tools.compute_rgb import apply_rgb_transformation
from .vizbase import VizBase


class ShowImage(VizBase):
    """
    Class to hold image visualization methods.

    This is essentially a soft wrapper for :func:`xarray.plot.imshow`, but
    modified to render a color transformation of a multi-layer image into
    rgb and changes some default settings.

    Is used by :class:`.ShowAnno` and :class:`.ShowCells` to be able
    to handle the image and the geometries for a ``sampleid`` uniformly.

    Args:
        %(VizBase:args)s
        sampleid: The sampleid to plot, if empty we try to infer
            the sampleid from the ``spatial`` input. If the
            ``sampleid`` is ambigous an error is thrown with a
            request for a ``sampleid`` input.
        image_element_id: In the case of more than one ``rgb`` image
            for a ``sampleid`` or if plotting a different image use
            ``image_element_id`` to identify the element to plot.
        contrast: The contrast for the color transformation.
        scaling: The scaling for the color transformation.
        imvisible: Whether or not to actually plot the image element.
            Can be used in plotting methods that inherit such as
            :class:`.ShowCells` and :class:`.ShowAnno`.
        coordinate_system: What coordinate system to plot in, if left
            empty and ``imvisible`` is set to ``True`` this will be
            inferred from the last character in the image name.
        bb: The bounding box to plot (not yet in use).
        imshow_kwargs: A mapping of keyword arguments to supply to
            :func:`xarray.plot.imshow`.
        **kwargs: Keyword arguments passed to :class:`.VizBase`.


    .. warning::

        ``contrast`` and ``scaling`` inputs will be removed in
        lieu of a color transformation mapping in a future release.

    .. warning::

        We will switch to a multi-res representation of the
        image in a future release which may change the plotting API.

    .. seealso::

        :func:`xarray.plot.imshow`:
            - For details related to the ``imshow_kwargs``
        :class:`.ShowAnno` and :class:`.ShowCells`
            - For additional details on plotting elements.
        Examples of plotting the images:
            - :ref:`show_images_example`
    """

    def __init__(
        self,
        *args,
        sampleid: Optional[str] = None,
        image_element_id: Optional[str] = None,
        contrast: Optional[float] = None,
        scaling: Optional[float] = None,
        imvisible: Optional[bool] = True,
        coordinate_system: Optional[str] = "global",
        bb: Optional[Union[tuple[int], list[int]]] = None,
        imshow_kwargs: Mapping[str, Any] = MappingProxyType({}),
        **kwargs,
    ):
        #
        kwargs = self.__imshow_defaults(imshow_kwargs, kwargs)
        super().__init__(*args, **kwargs)
        #
        self._sampleid = sampleid
        self.coordinate_system = coordinate_system
        self._bb = bb
        self._transform = None
        self.__imvisible = imvisible
        #
        if not imvisible:
            self._img = None
            return
        #
        self.__get_image(image_element_id, contrast, scaling)

    def __imshow_defaults(self, imshow_kwargs, kwargs):
        #
        kwargs = dict(kwargs)
        #
        kwargs.setdefault("axes_visible", False)
        kwargs.setdefault("fig_kwargs", {})
        #
        fig_kwargs = dict(kwargs["fig_kwargs"])
        fig_kwargs.setdefault("facecolor", "black")
        kwargs["fig_kwargs"] = fig_kwargs
        #
        imshow_kwargs = dict(imshow_kwargs)
        imshow_kwargs.setdefault("yincrease", None)
        imshow_kwargs.setdefault("interpolation", "antialiased")
        #
        self.__imshow_kwargs = imshow_kwargs
        #
        return kwargs

    def __get_image(self, image_element_id, contrast, scaling):
        """ """
        #
        # if image element id is provided validate it
        # otherwise check for the default element name
        #
        if image_element_id is not None:
            if image_element_id in self.spatial:
                rgb_keys = [image_element_id]
            else:
                raise ValueError(image_element_id)
        else:
            rgb_keys = self.spatial.lookup_element(
                self.spatial.images, APDCONST.RGBS_LABEL, self._sampleid
            )
        #
        if len(rgb_keys) == 0 or contrast is not None or scaling is not None:
            #
            contrast = contrast if contrast is not None else 1
            scaling = scaling if scaling is not None else 150
            #
            apply_rgb_transformation(
                self.spatial, contrast=contrast, scaling=scaling
            )
            rgb_keys = self.spatial.lookup_element(
                self.spatial.images,
                APDCONST.RGBS_LABEL,
            )
        #
        if len(rgb_keys) == 1:
            self._img = self.spatial.images[rgb_keys[0]]
            if self.coordinate_system == "global":
                self.coordinate_system = rgb_keys[0][-1]
        else:
            raise InvalidImageKeyError(
                self.spatial.database,
                self.spatial.sampleid,
                self.spatial.resolution.level,
            )

    def show(self):
        """
        show the plt
        """
        #
        super().show()
        #
        if self.__imvisible:
            #
            xarray.plot.imshow(
                self._img,
                ax=self.ax,
                **self.__imshow_kwargs,
            )
            #
            self.ax.set(**self._axes_kwargs)
            self._handle_fonts()
