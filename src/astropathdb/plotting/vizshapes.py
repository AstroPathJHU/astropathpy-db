"""
Methods and classes for visualizing shapes
"""

from collections.abc import Mapping
from copy import deepcopy
from types import MappingProxyType
from typing import Optional, Union, Any

import matplotlib as mpl
import numpy
import geopandas
import pandas

from .vizimage import ShowImage
from ..shared._docs import _docstring


@_docstring.interpd
class ShowShapes(ShowImage):
    """
    Class for plotting the shapes over the images.

    Args:
        %(ShowImage:args)s
        shapes_element_id: Identify the element or list of
            elements in the :attr:`~spatialdata.SpatialData.shapes` dictionary
            to plot. By default we plot all of the elements for the
            ``sampleid`` input.
        column_filter: A mapping to filter the columns on, where the key is the
            column name and the value is a value or list of values to filter
            on.
        shapes_kwargs: A mapping for keyword arguments passed to
            :meth:`geopandas.GeoDataFrame.plot`. If applicable will
            try to plot a boundary plot over the geoplot for better contrast
            (only for the geometries).
        **kwargs: Keyword arguments for :class:`.ShowImage`.

    .. seealso::

        :meth:`geopandas.GeoDataFrame.plot`:
            - For details related to the ``shapes_kwargs``
        :class:`.ShowImage`
            - For additional details on plotting elements.
        Examples of plotting the elements:
            - :ref:`show_cells_example`
            - :ref:`show_annotations_example`
    """

    def __init__(
        self,
        *args,
        shapes_element_id: Optional[
            Union[str, list[str], geopandas.GeoDataFrame]
        ] = None,
        column_filter: Mapping[str, Any] = None,
        shapes_kwargs: Mapping[str, Any] = MappingProxyType({}),
        **kwargs,
    ):

        super().__init__(*args, **kwargs)
        #
        self._column_filter = column_filter
        #
        self.__get_shapes(shapes_element_id=shapes_element_id)
        self.__filter_shapes_and_setdefaults(shapes_kwargs)

    def __get_shapes(self, shapes_element_id):
        #
        ganno = None
        #
        if shapes_element_id is None:
            # if not shapes element plot all shapes for the sampleid
            if self._sampleid is not None:
                shape_keys = self.spatial.lookup_element(
                    self.spatial.sdata.shapes,
                    "",
                    self._sampleid,
                )
            else:
                raise ValueError(
                    "shapes_element_id or sampleid input must be provided"
                )
            #
        elif isinstance(shapes_element_id, list):
            # a list of shape tables to use
            shape_keys = shapes_element_id
        elif isinstance(shapes_element_id, geopandas.GeoDataFrame):
            # a geodataframe is passed to plot
            ganno = shapes_element_id.copy()
            shape_keys = []
        else:  # a single shape element is passed
            shape_keys = [shapes_element_id]
        #
        if len(shape_keys) > 0:
            # combine all of the shapes to plot into a single geodataframe
            ganno = pandas.concat(
                [
                    self.spatial.sdata.shapes[shape_key]
                    for shape_key in shape_keys
                ]
            ).reset_index(drop=True)
        #
        if ganno is not None:
            ganno = self._handle_column_filter_input(ganno)
            ganno["geometry"] = self._clip_and_transform(ganno)
        self.__shapes_data = ganno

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
            return ganno
        #
        for column, value in self._column_filter.items():
            if isinstance(value, str):
                ganno = ganno.loc[ganno[column] == value]
            else:
                ganno = ganno.loc[ganno[column].isin(value)]
        #
        return ganno.reset_index(drop=True)

    def _clip_and_transform(self, ganno):
        """
        Clip and transform the annotations to a coordinate system.
        """
        # m = [aff[0, 0], aff[0, 1], aff[1, 0], aff[1, 1], aff[0, 2], aff[1, 2]]
        # return ganno["geometry"].apply(lambda x: affine_transform(x, m))
        if self._bb is None:  # bb is defined in images rendering
            return ganno["geometry"]
        ganno = geopandas.clip(ganno.copy(), self._bb)
        return ganno["geometry"].translate(-self._bb[0], -self._bb[1])

    def __handle_color_defaults(self, shapes_kwargs):
        """
        Sets up defaults for the colors of all elements

        If 'color' input is passed, will plot colors normally.
        Otherwise use 'tab10' colormap, also enables use of a list of colors.
        """
        #
        # either color or column can be used, color supercedes
        #
        if shapes_kwargs.get("color"):
            return shapes_kwargs
        #
        # enable passing a list of colors and converting to listed colormap
        if shapes_kwargs.get("column"):
            shapes_kwargs.setdefault("cmap", "tab10")
        else:
            shapes_kwargs.setdefault("cmap", numpy.random.rand(100, 3).tolist())
        #
        if isinstance(shapes_kwargs["cmap"], list):
            shapes_kwargs["cmap"] = mpl.colors.ListedColormap(
                shapes_kwargs["cmap"]
            )
        #
        return shapes_kwargs

    def __cells_defaults(self, shape_kwargs):
        """
        Sets up defaults for the cells
        """
        if self.__cells_data is None:
            return shape_kwargs
        #
        cells_kwargs = deepcopy(shape_kwargs)
        #
        cells_kwargs = cells_kwargs.get("cells_kwargs", cells_kwargs)
        #
        cells_kwargs.setdefault("alpha", 0.25)
        cells_kwargs.setdefault("lw", 0.45)
        cells_kwargs = self.__handle_color_defaults(cells_kwargs)
        #
        return cells_kwargs

    def __shapes_defaults(self, shapes_kwargs):
        """
        Sets up defaults for shapes that are not cells or annotations
        """
        shapes_kwargs.setdefault("alpha", 0.05)
        shapes_kwargs.setdefault("lw", 0.4)
        self.__handle_color_defaults(shapes_kwargs)
        #
        return shapes_kwargs

    def __annos_defaults(self, shape_kwargs):
        """
        Sets up defaults for annotation plotting.
        """
        if self.__annos_data is None:
            return shape_kwargs
        #
        anno_kwargs = deepcopy(shape_kwargs)
        if "color" not in anno_kwargs:
            anno_kwargs.setdefault("column", "lname")
        anno_kwargs = self.__shapes_defaults(anno_kwargs)
        #
        return anno_kwargs

    def __filter_shapes_and_setdefaults(self, shapes_kwargs):
        #
        self.__shapes_kwargs = None
        self.__annos_data = None
        self.__cells_data = None
        #
        if self.__shapes_data is None:
            return
        #
        isnull_cols = []
        shapes_kwargs = dict(shapes_kwargs)
        #
        if "lname" in self.__shapes_data.columns:
            self.__annos_data = self.__shapes_data[
                self.__shapes_data["lname"].notna()
            ]
            isnull_cols.append("lname")
        #
        if "cellid" in self.__shapes_data.columns:
            self.__cells_data = self.__shapes_data[
                self.__shapes_data["cellid"].notna()
            ]
            isnull_cols.append("cellid")
        cells_kwargs = self.__cells_defaults(shapes_kwargs)
        #
        self.__shapes_data = self.__shapes_data[
            self.__shapes_data[isnull_cols].isna().all(axis=1)
        ]
        anno_kwargs = self.__annos_defaults(shapes_kwargs)
        shapes_kwargs = self.__shapes_defaults(shapes_kwargs)
        #
        self.__shapes_kwargs = {
            "shapes": shapes_kwargs,
            "anno": anno_kwargs,
            "cells": cells_kwargs,
        }

    def _plot_geoms(self, geom_data, geom_kwargs):
        #
        if geom_data is None or len(geom_data) == 0:
            return
        geom_data.plot(ax=self.ax, **geom_kwargs)
        # replot the edges to enhance
        if geom_kwargs.get("edgecolor"):
            return
        #
        edge_kwargs = {"alpha": 0.7, "lw": geom_kwargs["lw"]}
        #
        if geom_kwargs.get("column"):
            # list of colors for groups
            boundary_colors = geom_kwargs["cmap"]
            if isinstance(boundary_colors, str):
                boundary_colors = mpl.colormaps[boundary_colors]
            boundary_colors = boundary_colors.colors
            groups = geom_data.groupby(geom_kwargs["column"])
            edge_kwargs["color"] = [
                boundary_colors[group_count]
                for group_count, _ in enumerate(groups.groups.keys())
            ]
        elif geom_kwargs.get("color"):
            edge_kwargs["color"] = geom_kwargs["color"]
        else:
            edge_kwargs["cmap"] = geom_kwargs["cmap"]
        #
        geom_data.boundary.plot(ax=self.ax, **edge_kwargs)

    def show(self):
        #
        super().show()
        #
        self._plot_geoms(self.__shapes_data, self.__shapes_kwargs["shapes"])
        self._plot_geoms(self.__annos_data, self.__shapes_kwargs["anno"])
        self._plot_geoms(self.__cells_data, self.__shapes_kwargs["cells"])
        #
