"""
Methods and classes for visualizing images
"""

from collections.abc import Mapping
from types import MappingProxyType
from typing import Optional, Any, Union

import matplotlib.transforms as mtransforms
from pandas import DataFrame
from spatialdata import get_extent

# import xarray

from ..shared._constants import APDCONST, APDBREF
from ..db_io.load_astrosample_utils.astrosample_utils import (
    AstroImageHandler,
)
from ..db_io.build_astrodb_utils.wsimirror import _color_df_to_cmap
from .vizbase import VizBase
from ..shared._docs import _docstring


@_docstring.interpd
class ShowImage(VizBase):
    """
    Class to hold image visualization methods.

    This is essentially a soft wrapper for :func:`xarray.plot.imshow`, but
    modified to render a color transformation of a multi-layer image into
    rgb and changes some default settings.

    Is used by :class:`.ShowShapes` to be able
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
            :class:`.ShowShapes`.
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
        :class:`.ShowShapes`
            - For additional details on plotting elements.
        Examples of plotting the images:
            - :ref:`show_images_example`
    """

    def __init__(
        self,
        *args,
        sampleid: Optional[str] = None,
        image_element_id: Optional[str] = None,
        cmap=None,
        ctransform="linear",
        ctransform_kwargs: Mapping[str, Any] = MappingProxyType({}),
        imvisible: Optional[bool] = True,
        coordinate_system: Optional[int] = None,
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
        self.__get_image(image_element_id, cmap, ctransform, ctransform_kwargs)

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
        # imshow_kwargs.setdefault("yincrease", None)
        # imshow_kwargs.setdefault("interpolation", "antialiased")
        #
        self.__imshow_kwargs = imshow_kwargs
        #
        return kwargs

    def __get_image(
        self, image_element_id, cmap, ctransform, ctransform_kwargs
    ):
        """ """
        #
        # if image element id is provided validate it
        # otherwise check for the default element name
        #
        if image_element_id is not None:
            if image_element_id in self.spatial.sdata:
                image_element_id = [image_element_id]
            else:
                raise ValueError(image_element_id)
        elif len(self.spatial.sdata.images) == 1:
            image_element_id = list(self.spatial.sdata.images.keys())
        elif self._sampleid is not None:
            image_element_id = self.spatial.lookup_element(
                self.spatial.sdata.images, APDCONST.IMAGES, self._sampleid
            )
        else:
            raise ValueError(
                " ".join(
                    (
                        "If more than one image then image_element_id",
                        " or sampleid input must be provided",
                    )
                )
            )
        #
        if len(image_element_id) != 1:
            raise ValueError("Provide a single image_element_id to plot")
        #
        self._cropped_img, self._transform = AstroImageHandler().crop_image(
            sdata=self.spatial.sdata,
            element_id=image_element_id[0],
            bb=self._bb,
            scale=self.coordinate_system,
            h=self._fig_kwargs["figsize"][0],
            w=self._fig_kwargs["figsize"][1],
            dpi=self._fig_kwargs["dpi"],
        )
        #
        if cmap is None:
            cmap = _color_df_to_cmap(
                DataFrame(
                    list(APDBREF.MIXING_MATRIX.items()),
                    columns=["layer", "color"],
                )
            )
        #
        self._img = AstroImageHandler().color_transformation(
            image=self._cropped_img,
            cmap=cmap,
            ctransform=ctransform,
            ctransform_kwargs=ctransform_kwargs,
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
            affine_transform = self._transform.to_affine_matrix(
                input_axes=("x", "y"), output_axes=("x", "y")
            )
            trans = mtransforms.Affine2D(matrix=affine_transform)
            trans_data = trans + self.ax.transData
            # I might be able to set all of this at once in matplotlib
            # I also might be able to use matplotlib to do the
            # color transformations
            im = self.ax.imshow(self._img.compute(), **self.__imshow_kwargs)
            im.set_transform(trans_data)
            self.ax.set_xlim(get_extent(self._cropped_img, "scale0")["x"])
            self.ax.set_ylim(
                get_extent(self._cropped_img, "scale0")["y"][1],
                get_extent(self._cropped_img, "scale0")["y"][0],
            )
            # xarray.plot.imshow(
            #    self._img,
            #    ax=self.ax,
            #    **self.__imshow_kwargs,
            # )
            #
            self.ax.set(**self._axes_kwargs)
            self._handle_fonts()
