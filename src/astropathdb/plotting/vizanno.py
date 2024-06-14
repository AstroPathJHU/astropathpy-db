"""
Methods and classes for visualizing annotations
"""

from collections.abc import Mapping
from types import MappingProxyType
from typing import Optional, Any

import matplotlib.pyplot as plt
import geopandas
import pandas
from shapely.affinity import affine_transform
import spatialdata

from ..shared._constants import APDCONST, IMGCONST
from .vizimage import ShowImage


class ShowAnno(ShowImage):
    """
    class to hold image visualization methods
    """

    def __init__(
        self,
        *args,
        annotation_element_id: Optional[str] = None,
        annovisible: Optional[bool] = True,
        annos_kwargs: Mapping[str, Any] = MappingProxyType({}),
        **kwargs,
    ):
        #
        super().__init__(*args, **kwargs)
        self.__annos_defaults(annos_kwargs)
        self.__annovisible = annovisible
        #
        if not annovisible:
            return
        #
        annotations = self.spatial.lookup_element(
            APDCONST.ANNOTATIONS_LABEL, self.spatial.shapes
        )
        #
        ganno = None
        if annotation_element_id is not None:
            ganno = self.spatial.shapes[annotation_element_id]
        elif len(annotations) > 0:
            annotation_element_id = annotations[0]
            ganno = pandas.concat(
                [self.spatial.shapes[anno_id] for anno_id in annotations]
            )
        #
        if ganno is not None:
            ganno = self._clip_and_transform(ganno, annotation_element_id)
        #
        self.__anno = ganno

    def __annos_defaults(self, annos_kwargs):
        #
        annos_kwargs = dict(annos_kwargs)
        #
        if "alpha" not in annos_kwargs:
            annos_kwargs["alpha"] = 0.25
        #
        if "color" not in annos_kwargs:
            annos_kwargs["color"] = [
                p["color"] for p in plt.rcParams["axes.prop_cycle"]
            ]
        #
        # if "edgecolor" not in annos_kwargs:
        #    annos_kwargs["edgecolor"] = annos_kwargs["color"]
        #
        if "lw" not in annos_kwargs:
            annos_kwargs["lw"] = 0.25
        #
        self.__annos_kwargs = annos_kwargs

    def _clip_and_transform(self, ganno, element_id):
        """
        Clip and transform the annotations to a coordinate system.
        """
        transform = self.__get_transform(element_id)
        ganno = self.__clip_geom(ganno)
        return self.__apply_transform(ganno, transform)

    def __get_transform(self, element_id):
        transform = spatialdata.transformations.get_transformation(
            self.spatial[element_id], get_all=True
        )[self.coordinate_system]
        return transform.to_affine_matrix(
            input_axes=("x", "y"), output_axes=("x", "y")
        )

    def __apply_transform(self, ganno, aff):
        """
        Apply the transformation in self.coordinate_system to the anno.
        """
        m = [aff[0, 0], aff[0, 1], aff[1, 0], aff[1, 1], aff[0, 2], aff[1, 2]]
        return ganno["geometry"].apply(lambda x: affine_transform(x, m))

    def __clip_geom(self, ganno):
        #
        if self._img is None:
            return ganno
        # _, y, x = self._img.shape
        #
        # bounds = [
        #    -aff[0, 2],
        #    -aff[1, 2],
        #    -aff[0, 2] + (x * aff[0, 0]),
        #    -aff[1, 2] + (y * aff[1, 1]),
        # ]
        return geopandas.clip(
            ganno,
            (
                self.spatial.bb[IMGCONST.XMIN_PIXELS_OFFSET],
                self.spatial.bb[IMGCONST.YMIN_PIXELS_OFFSET],
                self.spatial.bb[IMGCONST.XMAX_PIXELS_OFFSET],
                self.spatial.bb[IMGCONST.YMAX_PIXELS_OFFSET],
                # self.bb[IMGCONST.XMAX_PIXELS],
                # self.bb[IMGCONST.YMAX_PIXELS],
            ),
        )
        # return geopandas.clip(ganno, bounds)

    def render(self):
        super().render()
        if not self.__annovisible:
            return
        if self.__anno is None:
            return  # need to add error message?
        self.__anno.plot(ax=self.ax, **self.__annos_kwargs)
        if (
            "color" in self.__annos_kwargs
            and "edgecolor" not in self.__annos_kwargs
        ):
            self.__anno.boundary.plot(
                ax=self.ax,
                color=self.__annos_kwargs["color"],
                lw=self.__annos_kwargs["lw"],
                alpha=0.7,
            )
