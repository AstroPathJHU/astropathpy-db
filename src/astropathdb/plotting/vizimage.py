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


class ShowImage(VizBase):  # pylint: disable=too-few-public-methods
    """
    class to hold image visualization methods
    """

    def __init__(  # pylint:disable = too-many-arguments
        self,
        *args,
        contrast: Optional[float] = None,
        scaling: Optional[float] = None,
        sampleid=None,
        image_element_id: Optional[str] = None,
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
        self.__imvisible = imvisible
        self._sampleid = sampleid
        self.coordinate_system = coordinate_system
        self._bb = bb
        self._transform = None
        #
        if not imvisible:
            self._img = None
            return
        #
        self.__get_image(image_element_id, contrast, scaling)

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
                self.spatial.images,
                APDCONST.RGBS_LABEL,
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
            self.coordinate_system = rgb_keys[0][-1]
        else:
            raise InvalidImageKeyError(
                self.spatial.database,
                self.spatial.sampleid,
                self.spatial.resolution.level,
            )

    def __imshow_defaults(self, imshow_kwargs, kwargs):
        #
        kwargs = dict(kwargs)
        #
        kwargs.setdefault("axes_visible", False)
        kwargs.setdefault("fig_kwargs", {})
        fig_kwargs = kwargs['fig_kwargs']
        fig_kwargs.setdefault('facecolor', 'black')
        kwargs['fig_kwargs'] = fig_kwargs
        #
        imshow_kwargs = dict(imshow_kwargs)
        imshow_kwargs.setdefault("yincrease", None)
        imshow_kwargs.setdefault("interpolation", "antialiased")
        #
        self.__imshow_kwargs = imshow_kwargs
        #
        return kwargs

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
