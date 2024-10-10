"""
Methods and classes for visualizing annotations
"""

from collections.abc import Mapping
from types import MappingProxyType
from typing import Optional, Union, Any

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
    Class for plotting the annotations over the images.

    Will handle all appropriate geometry scaling based on
    provided image and coordinate system. Outside of the scaling and
    bounding box cropping (according to the image) this is essentially
    a softwrapper for :meth:`geopandas.GeoDataFrame.plot` with a boundary
    plot added afterward to increase the boundary contrast.

    Args:
        %(ShowImage:args)s
        annotation_element_id: Identify the element or list of
            elements in the :attr:`~spatialdata.SpatialData.shapes` dictionary
            with the annotations to plot. By default we plot all of the
            elements with the label ``\\_annotations\\_`` as described in
            meth:`.AstroSample.lookup_element`. If the annotations are
            loaded, will also accept a :class:`geopandas.GeoDataFrame` which
            is assumed to be in the 'global' cooridinate system.
        column_filter: A mapping indicating a column to filter on in the
            ``annotation_element_id`` and the values to filter (either a
            list or a single value).
        annos_kwargs: A mapping for keyword arguments passed to
            :meth:`geopandas.GeoDataFrame.plot`. If applicable will
            try to plot a boundary plot over the geoplot for better contrast.
        **kwargs: Keyword arguments for :class:`.ShowImage`.

    .. warning::

        It is likely that the plotting functions will become more generalized
        for the annotations and cells (i.e. this class may change drastically).

    .. seealso::

        :meth:`geopandas.GeoDataFrame.plot`:
            - For details related to the ``annos_kwargs``
        :class:`.ShowImage` and :class:`.ShowCells`
            - For additional details on plotting elements.
        Examples of plotting the annotations:
            - :ref:`show_annotations_example`
    """

    PLOT_PARENT = "ANNOTATIONS"

    def __init__(
        self,
        *args,
        annotation_element_id: Optional[
            Union[str, list[str], geopandas.GeoDataFrame]
        ] = None,
        column_filter: Mapping[str, Any] = None,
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
            # all shapes need to be in the same
            # initial coordinate system
            # for this to work
            annotations = self.spatial.lookup_element(
                self.spatial.shapes, APDCONST.ANNOTATIONS_LABEL, self._sampleid
            )
            #
            annotation_element_id = annotations[0]
            #
        elif isinstance(annotation_element_id, list):
            # a list of shape annotation tables to use
            annotations = annotation_element_id
            annotation_element_id = annotations[0]
        elif isinstance(annotation_element_id, geopandas.GeoDataFrame):
            # can I just pass a geodataframe??
            ganno = annotation_element_id.copy()
            # should refer to the input coordinate system
            # instead of the first annotation element
            annotations = self.spatial.lookup_element(
                self.spatial.shapes, "", self._sampleid
            )
            #
            annotation_element_id = annotations[0]
            annotations = []
            #
        else:  # a single shape annotation table to plot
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
