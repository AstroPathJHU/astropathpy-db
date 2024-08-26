"""
Methods and classes for visualizing annotations
"""

from collections.abc import Mapping
from types import MappingProxyType
from typing import Optional, Any

import matplotlib as mpl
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

    PLOT_PARENT = "ANNOTATIONS"

    def __init__(
        self,
        *args,
        annotation_element_id: Optional[str] = None,
        column_filter: Optional[str] = None,
        annos_kwargs: Mapping[str, Any] = MappingProxyType({}),
        **kwargs,
    ):
        #
        super().__init__(*args, **kwargs)
        self.__annos_defaults(annos_kwargs)
        #
        self._column_filter = column_filter
        self.__anno = None
        #
        if self.PLOT_PARENT != "ANNOTATIONS" and annotation_element_id is None:
            return
        #
        self.__get_annotations(annotation_element_id)

    def __annos_defaults(self, annos_kwargs):
        #
        annos_kwargs = dict(annos_kwargs)
        annos_kwargs.setdefault("alpha", 0.05)
        #
        if "color" not in annos_kwargs:
            annos_kwargs.setdefault("column", "lname")
        else:
            annos_kwargs.setdefault("column", None)
        if annos_kwargs["column"] is not None:
            annos_kwargs.setdefault("cmap", "tab10")
            if isinstance(annos_kwargs["cmap"], list):
                annos_kwargs["cmap"] = mpl.colors.ListedColormap(
                    annos_kwargs["cmap"]
                )
        else:
            annos_kwargs.setdefault(
                "color", [p["color"] for p in plt.rcParams["axes.prop_cycle"]]
            )
        #
        annos_kwargs.setdefault("lw", 0.4)
        #
        self.__annos_kwargs = annos_kwargs

    def __get_annotations(self, annotation_element_id):
        #
        ganno = None
        #
        if annotation_element_id is None:
            # all need to be in the same initial coordinate system
            # for this to work
            annotations = self.spatial.lookup_element(
                self.spatial.shapes, APDCONST.ANNOTATIONS_LABEL
            )
            #
            annotation_element_id = annotations[0]
            #
        elif isinstance(annotation_element_id, list):
            annotations = annotation_element_id
            annotation_element_id = annotations[0]
        elif isinstance(annotation_element_id, geopandas.GeoDataFrame):
            #
            ganno = annotation_element_id.copy()
            #
            annotations = self.spatial.lookup_element(self.spatial.shapes, "")
            #
            annotation_element_id = annotations[0]
            annotations = []
            #
        else:
            annotations = [annotation_element_id]
        #
        if len(annotations) > 0:
            ganno = pandas.concat(
                [self.spatial.shapes[anno_id] for anno_id in annotations]
            ).reset_index(drop=True)
        #
        if ganno is not None:
            ganno["geometry"] = self._clip_and_transform(
                ganno, annotation_element_id
            )
            self._handle_column_filter_input(ganno)  # why not do this before?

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
        return geopandas.clip(
            ganno,
            (
                self.spatial.bb[IMGCONST.XMIN_PIXELS_OFFSET],
                self.spatial.bb[IMGCONST.YMIN_PIXELS_OFFSET],
                self.spatial.bb[IMGCONST.XMAX_PIXELS_OFFSET],
                self.spatial.bb[IMGCONST.YMAX_PIXELS_OFFSET],
            ),
        )

    def _handle_column_filter_input(self, ganno):
        """
        Here we handle the ``column`` input variable.

        First, we determine if the datas to plot should be from the
        samples level or project level datasets. This is important
        for comparing when normalization of measurements is done on
        a project level basis.

        Next, we handle the input value for ``column`` which can be
        either a mapping or a string input.

        Args:
            ganno: This is the geodataframe of the annotations to plot.
        """
        if self._column_filter is None:
            self.__anno = ganno
            return
        #
        for column, value in self._column_filter.items():
            if isinstance(value, str):
                ganno = ganno.loc[ganno[column] == value]
            else:
                ganno = ganno.loc[ganno[column].isin(value)]
        #
        self.__anno = ganno.reset_index(drop=True)

    def show(self):
        #
        super().show()
        #
        if self.__anno is None:
            return  # need to add error message?
        self.__anno.plot(ax=self.ax, **self.__annos_kwargs)
        #
        if "edgecolor" not in self.__annos_kwargs:
            if "color" in self.__annos_kwargs:
                self.__anno.boundary.plot(
                    ax=self.ax,
                    color=self.__annos_kwargs["color"],
                    lw=self.__annos_kwargs["lw"],
                    alpha=0.7,
                )
                boundary_colors = self.__annos_kwargs["color"]
            elif "cmap" in self.__annos_kwargs:
                if "column" in self.__annos_kwargs:
                    #
                    boundary_colors = self.__annos_kwargs["cmap"]
                    if isinstance(boundary_colors, str):
                        boundary_colors = mpl.colormaps[boundary_colors]
                    boundary_colors = boundary_colors.colors
                    #
                    groups = self.__anno.groupby(self.__annos_kwargs["column"])
                    #
                    for group_count, group_ind in enumerate(
                        groups.groups.values()
                    ):
                        self.__anno.iloc[group_ind].boundary.plot(
                            ax=self.ax,
                            color=boundary_colors[group_count],
                            lw=self.__annos_kwargs["lw"],
                            alpha=0.7,
                        )
                else:
                    self.__anno.boundary.plot(
                        ax=self.ax,
                        cmap=self.__annos_kwargs["cmap"],
                        lw=self.__annos_kwargs["lw"],
                        alpha=0.7,
                    )
