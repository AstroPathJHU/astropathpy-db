"""
Methods and classes for visualizing images
"""

from collections.abc import Mapping
from types import MappingProxyType
from typing import Optional, Any

import xarray

from ..logging.exceptions import InvalidImageKeyError
from ..shared._constants import APDCONST
from .vizbase import VizBase


class ShowImage(VizBase):  # pylint: disable=too-few-public-methods
    """
    class to hold image visualization methods
    """

    def __init__(
        self,
        *args,
        contrast: Optional[float] = None,
        scaling: Optional[float] = None,
        image_element_id: Optional[str] = None,
        imvisible: Optional[bool] = True,
        imshow_kwargs: Mapping[str, Any] = MappingProxyType({}),
        **kwargs,
    ):
        #
        super().__init__(*args, **kwargs)
        self.__imshow_defaults(imshow_kwargs)
        self.__imvisible = imvisible
        #
        if not imvisible:
            self._img = None
            return
        #
        if image_element_id is not None:
            rgb_keys = [image_element_id]
        else:
            rgb_keys = self.spatial.lookup_element(
                APDCONST.RGBS_LABEL, self.spatial.images
            )
        #
        if len(rgb_keys) == 0 or contrast is not None or scaling is not None:
            if contrast is None:
                contrast = 3
            if scaling is None:
                scaling = 60
            self.spatial.compute_rgb(
                contrast=contrast,
                scaling=scaling,
                image_element_id=image_element_id,
            )
            if image_element_id is None:
                rgb_keys = self.spatial.lookup_element(
                    APDCONST.RGBS_LABEL, self.spatial.images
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

    def __imshow_defaults(self, imshow_kwargs):
        #
        imshow_kwargs = dict(imshow_kwargs)
        #
        if "yincrease" not in imshow_kwargs:
            imshow_kwargs["yincrease"] = None
        #
        if "interpolation" not in imshow_kwargs:
            imshow_kwargs["interpolation"] = "antialiased"
        #
        self.__imshow_kwargs = imshow_kwargs

    def render(self):
        """
        show the plt
        """
        #
        super().render()
        #
        if self.__imvisible:
            #
            xarray.plot.imshow(
                self._img,
                ax=self.ax,
                **self.__imshow_kwargs,
            )
            #
