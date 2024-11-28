"""
Methods and classes for visualizing shapes
"""

from collections.abc import Mapping
from copy import deepcopy
from types import MappingProxyType
from typing import Optional, Union, Any

import datashader as ds
import datashader.transfer_functions as tf
import geopandas
import matplotlib as mpl
from matplotlib.collections import LineCollection
import numpy
import pandas
from spatialdata.models import get_table_keys
from shapely.affinity import translate
from shapely.geometry import box


from .vizimage import ShowImage
from ..shared._docs import _docstring


@_docstring.interpd
class ShowShapes(ShowImage):
    """
    Class for plotting the shapes over the images.

    By default all geometries for the provided ``sampleid`` are concatenated
    and plotted. A ``shapes_element_id`` can be provided to specify a specific
    geometry. The ``column`` input can further filter the geometeries and
    specifies a ``column`` to color the geometeries by (see the argument
    documentation below for more details).

    The basic plotting is performed by :meth:`geopandas.GeoDataFrame.plot`,
    arguments are passed to :meth:`geopandas.GeoDataFrame.plot` with
    ``shapes_kwargs``. For non "Point" geometries, if no "edgecolor" is
    provided then the boundaries are replotted for clarity with an
    "alpha" of 0.7 and "lw" specified in ``shapes_kwargs``.

    By default, geometeries with more than 5000 elements are plotted using
    ``datashader``. To force plotting as a geometry or using ``datashader``
    specify "as_geometry" or "as_datashader" respecitively to
    ``shapes_kwargs``. Additional control on ``datashader`` plots is in
    progress.

    Args:
        %(ShowImage:args)s
        shapes_element_id: Identify the element or list of
            elements in the :attr:`~spatialdata.SpatialData.shapes` dictionary
            to plot. By default we plot all of the elements for the
            ``sampleid`` input.
        column: The name of a column to use to color geometeries on, can
            be a column in the ``shapes`` element, a column in the ``obs``
            field of a ``table`` element, or a row index in the ``var`` field
            of a ``table`` element. Alternatively, can be a mapping
            (i.e. dictionary) where the key is a column for the coloring and
            the value is a single or list/tuple of value(s) to filter the
            column on. In theory multiple mappings could be passed, however
            only a single filter has been tested.
        shapes_kwargs: A mapping for keyword arguments passed to
            :meth:`geopandas.GeoDataFrame.plot`. To specify arguments
            separately for cells pass a "cells_kwargs" mapping to the
            variable (will use the regular mapping if not provided).
        **kwargs: Keyword arguments for :class:`.ShowImage`.

    .. seealso::

        :meth:`geopandas.GeoDataFrame.plot`:
            - For details related to the ``shapes_kwargs``
        :class:`.ShowImage`
            - For additional details on plotting elements.
        Examples of plotting the elements:
            - :ref:`show_cells_example`
            - :ref:`show_annotations_example`

    Color Logic:
        - By default each geometery is randomly colored.
        - A ``color`` argument is passed to ``shapes_kwargs``, revert to
            :meth:`geopandas.GeoDataFrame.plot` behavior (note that this
            overides other coloring mechanisms and cannot be used with a
            ``column`` argument).
        - A ``column`` argument is passed, use provided ``cmap`` and
            "tab10" by default.
        - A ``cmap`` can be passed to ``shapes_kwargs`` as:
            - a list of colors
            - a valid color map
            - the name of a valid ``matplotlib``
            - a mapping with keys for ``column`` categories and values
            specifying the colors
            - a :class:`~pandas.DataFrame` with a color column and a column
            the same name as ``column`` input for the categories.

    Cell Defaults:
        - Can be supplied separately as a ``cells_kwargs`` mapping to
          ``shapes_kwargs``, otherwise just uses the ``shapes_kwargs``.
        - For points the following are set; alpha to 0.75, edgecolor to "none",
          lw to 0.25, radius to use radius column
        - For boundaries the following are set; alpha to 0.25 and lw to 0.45

    Shapes & Annotations Defaults:
        - alpha is set to 0.05 and lw to 0.4
        - By default color annotations on the "lname" column.

    """

    def __init__(
        self,
        *args,
        shapes_element_id: Optional[
            Union[str, list[str], geopandas.GeoDataFrame]
        ] = None,
        column: Union[str, Mapping[str, Any]] = None,
        table_name: Optional[str] = None,
        shapes_kwargs: Mapping[str, Any] = MappingProxyType({}),
        **kwargs,
    ):
        super().__init__(*args, **kwargs)
        #
        self._shape_filter = column
        if self._shape_filter is None:
            self._column = None
        elif isinstance(self._shape_filter, str):
            self._column = self._shape_filter
            self._shape_filter = {self._shape_filter: None}
        else:
            self._column = next(iter(self._shape_filter))
        #
        self._table_name = table_name
        self.__get_shapes(shapes_element_id=shapes_element_id)
        self.__sort_shapes_and_setdefaults(shapes_kwargs)

    def __validate_table_name(self, data_to_subset, column):
        """
        If the table name input is passed we validate it.

        The table name can be passed with or without the
        sampleid. We look up the table if no sampleid is attached,
        then we validate that the column name exists.
        """
        if self._table_name not in self.spatial.sdata.tables:
            tables = self.spatial.lookup_element(
                self.spatial.sdata.tables,
                self._table_name,
                self._sampleid,
            )
            if len(tables) == 1:
                self._table_name = tables[0]
            else:
                raise ValueError(
                    f"table name input is ambigious {self._table_name}"
                )
        table = data_to_subset[self._table_name]
        if (
            column
            not in table.obs.columns.tolist()
            + table.var.columns.tolist()
            + table.var.index.tolist()
        ):
            raise ValueError(
                " ".join(
                    (
                        f"'{column}' not in obs or",
                        f"var of table '{self._table_name}'",
                    )
                )
            )
        return table

    def __search_for_table(self, data_to_subset, column):
        """
        If no table name is passed, we try to decode based on column names
        """
        tables_with_column_key = []
        #
        for table_name in data_to_subset.tables:
            table = data_to_subset[table_name]
            if column in table.obs.columns:
                tables_with_column_key.append(table_name)
            if column in table.var.columns:
                tables_with_column_key.append(table_name)
            if column in table.var.index:
                tables_with_column_key.append(table_name)
        #
        if len(tables_with_column_key) == 0:
            raise ValueError(
                f"{column} not a column in obs or a var index in tables"
            )
        #
        if len(tables_with_column_key) > 1:
            print("warning about table ambiguity here")
        #
        return data_to_subset[tables_with_column_key[0]]

    def __get_table_with_column_key(self, data_to_subset, column):
        #
        if self._table_name is not None:
            return self.__validate_table_name(data_to_subset, column)
        #
        return self.__search_for_table(data_to_subset, column)

    def __subset_data_on_column(self, ganno, data_to_subset, column):
        """
        If input to column is a string we handle accordingly.

        Here we assume it is either an obs column or a var index,
        and throw an error if it does not exist.

        Args:
            data_to_subset: This is either the ``project`` or the
                ``sample`` data object depending on the ``project_level``
                input parameter.
        """
        table_keys = get_table_keys(data_to_subset)
        region_key = table_keys[1]  # Key for sample
        instance_key = table_keys[2]  # Key for index
        #
        if ganno.index.name is not instance_key:
            ganno.set_index(instance_key, inplace=True)
        #
        instance_mask = data_to_subset.obs[region_key] == self._sampleid
        #
        if column in data_to_subset.obs.columns:
            ganno.loc[data_to_subset.obs.index[instance_mask], column] = (
                data_to_subset.obs.loc[instance_mask, column].values
            )
            return ganno
            #
        #
        if column not in data_to_subset.var.index:
            data_to_subset.var.set_index(column, inplace=True)
        #
        idx = data_to_subset.var.index.get_loc(column)
        instances = data_to_subset.X[instance_mask, idx]
        #
        subset_index = data_to_subset.obs.index[instance_mask]
        ganno.loc[subset_index, column] = instances
        #
        return ganno

    def _handle_shape_filter_input(self, ganno):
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
        if self._shape_filter is None:
            return ganno
        #
        for column, value in self._shape_filter.items():
            #
            if column not in ganno.columns:
                data_to_subset = self.__get_table_with_column_key(
                    self.spatial.sdata, column
                )
                ganno = self.__subset_data_on_column(
                    ganno, data_to_subset, column
                )
            if value is not None:
                if isinstance(value, (int, str)):
                    ganno = ganno.loc[ganno[column] == value]
                else:
                    ganno = ganno.loc[ganno[column].isin(value)]
        #
        return ganno.reset_index(drop=False)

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
            ganno = self._handle_shape_filter_input(ganno.copy())
            if self._bb is not None:
                bbox = box(*self._bb)
                ganno = ganno[ganno.intersects(bbox)]
        self.__shapes_data = ganno
        #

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
        column = shapes_kwargs.get("column")
        #
        if column:
            shapes_kwargs.setdefault("cmap", "tab10")
        else:
            shapes_kwargs.setdefault("cmap", numpy.random.rand(100, 3).tolist())
        #
        cmap = shapes_kwargs.get("cmap")
        #
        if isinstance(cmap, (pandas.DataFrame, dict)):
            #
            if not column:
                raise ValueError("For cmap mapping column input is needed")
        #
        if isinstance(cmap, pandas.DataFrame):
            color_df = cmap.copy()
            color_df["color"] = color_df["color"].str.replace(
                r"FF$", "", regex=True
            )
            color_df = color_df.sort_values(by=column)
            color_list = color_df["color"].tolist()
            group_list = color_df[column].tolist()
            cmap = dict(zip(group_list, color_list))
        #
        shapes_kwargs["cmap"] = cmap
        #
        return shapes_kwargs

    def __cells_defaults(self, shape_kwargs):
        """
        Sets up defaults for the cells
        """
        if self.__cells_data is None:
            return shape_kwargs
        #
        cells_kwargs = shape_kwargs.pop("cells_kwargs", deepcopy(shape_kwargs))
        #
        cells_kwargs.setdefault("column", self._column)
        #
        if self.__cells_data["geometry"].geom_type.iloc[0] == "Points":
            cells_kwargs.setdefault("alpha", 0.75)
            cells_kwargs.setdefault("edgecolor", "none")
            cells_kwargs.setdefault("lw", 0.25)
            if "radius" in self.__cells_data.columns:
                cells_kwargs.setdefault(
                    "markersize", self.__cells_data["radius"]
                )
        else:
            cells_kwargs.setdefault("alpha", 0.25)
            cells_kwargs.setdefault("lw", 0.45)
        #
        cells_kwargs = self.__handle_color_defaults(cells_kwargs)
        #
        return cells_kwargs

    def __shapes_defaults(self, shapes_kwargs):
        """
        Sets up defaults for shapes that are not cells or annotations.
        """
        shapes_kwargs.setdefault("column", self._column)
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
        #
        if "color" not in anno_kwargs and self._column is None:
            anno_kwargs.setdefault("column", "lname")
        else:
            anno_kwargs.setdefault("column", self._column)

        anno_kwargs = self.__shapes_defaults(anno_kwargs)
        #
        return anno_kwargs

    def __sort_shapes_and_setdefaults(self, shapes_kwargs):
        """
        Separates cells and annotation geometries then set defaults for shapes.

        Cell geometeries are identified by having a "cellid" column and
        annotations by having a "lname" column.
        """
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

    @staticmethod
    def __is_discrete(series):
        """
        Determine if a pandas Series contains discrete values.

        From ChatGPT
        """
        # Check if the column is of integer type or has few unique values
        # relative to the length
        unique_values = series.nunique()
        total_values = len(series)

        # A column is considered discrete if it's categorical, integer,
        # or has a small number of unique values
        if (
            pandas.api.types.is_categorical_dtype(series)
            or pandas.api.types.is_string_dtype(series)
            or pandas.api.types.is_integer_dtype(series)
            or unique_values / total_values < 0.01
        ):
            return True
        return False

    def _plot_boundaries(self, geom_data, geom_kwargs):
        """
        replot the edges to enhance.

        skip if edgecolor is provided or geom is POINT data type
        """
        if (
            geom_kwargs.get("edgecolor")
            or geom_data["geometry"].geom_type.iloc[0] == "Points"
        ):
            return
        #
        if geom_kwargs.get("column"):
            # list of colors for groups
            # Prepare boundary lines with their corresponding colors
            lines = []
            colors = []
            for geom, group in zip(
                geom_data.geometry, geom_data[geom_kwargs.get("column")]
            ):
                if geom.boundary.is_empty:
                    continue
                #
                if hasattr(geom.boundary, "geoms"):
                    for line in geom.boundary.geoms:
                        lines.append(list(line.coords))
                        colors.append(group)
                else:
                    lines.append(list(geom.boundary.coords))
                    colors.append(group)
            #
            if isinstance(colors[0], str):
                unique_groups = sorted(list(set(colors)))
                group_mapping = {
                    group: idx for idx, group in enumerate(unique_groups)
                }
                colors = [group_mapping[group] for group in colors]
            #
            line_collection = LineCollection(
                lines,
                cmap=geom_kwargs.get("cmap"),
                linewidth=geom_kwargs["lw"],
                zorder=0,
                alpha=0.8,
            )
            line_collection.set_array(numpy.array(colors))
            #
            self.ax.add_collection(line_collection)
            return
        #
        edge_kwargs = {"alpha": 0.7, "lw": geom_kwargs["lw"]}
        #
        if geom_kwargs.get("color"):
            edge_kwargs["color"] = geom_kwargs["color"]
        else:
            edge_kwargs["cmap"] = geom_kwargs["cmap"]
            #
        geom_data.boundary.plot(ax=self.ax, **edge_kwargs)

    def _plot_geoms(self, geom_data, geom_kwargs):
        #
        if self._bb is not None:
            geom_data["geometry"] = geom_data["geometry"].apply(
                lambda geom: translate(
                    geom, xoff=-self._bb[0], yoff=-self._bb[1]
                )
            )
        # update color mappings
        cmap = geom_kwargs.get("cmap")
        # if dictionary, keep only relvant keys then sort them
        if isinstance(cmap, dict):
            valid_keys = [
                key
                for key in cmap.keys()
                if key in geom_data[geom_kwargs.get("column")].unique()
            ]
            cmap = [cmap[i] for i in sorted(valid_keys)]
        #
        if isinstance(cmap, str):
            cmap = mpl.pyplot.get_cmap(geom_kwargs["cmap"])
            if len(geom_data.index) < len(cmap.colors):
                cmap = list(cmap.colors[: len(geom_data.index)])
        #
        if isinstance(cmap, list):
            geom_kwargs["cmap"] = mpl.colors.ListedColormap(cmap)

        # plot
        geom_data.plot(ax=self.ax, **geom_kwargs)
        self._plot_boundaries(geom_data, geom_kwargs)

    def _compute_canvas_size(
        self, geom_data, base_resolution=2000, max_resolution=300
    ):
        """
        Dynamically compute canvas size from dataset size and spatialextent.

        Args:
            geom_data: GeoDataFrame with geometry column.
            base_resolution: Minimum resolution (pixels) for the canvas
                width/height.
            max_resolution: Maximum resolution (pixels) to cap the
                canvas size.

        Returns:
            tuple: (plot_width, plot_height) for Datashader canvas.
        """
        # Get spatial extent (bounds) of the data
        bounds = geom_data.total_bounds  # [xmin, ymin, xmax, ymax]
        spatial_width = bounds[2] - bounds[0]  # xmax - xmin
        spatial_height = bounds[3] - bounds[1]  # ymax - ymin
        # Scale resolution based on the dataset size or spatial extent
        dataset_size_factor = len(geom_data) ** 0.5
        resolution_factor = min(
            max_resolution / base_resolution, dataset_size_factor
        )
        # Adjust width and height proportionally
        aspect_ratio = (
            spatial_width / spatial_height if spatial_height > 0 else 1
        )
        plot_width = min(
            max_resolution, int(base_resolution * resolution_factor)
        )
        plot_height = min(max_resolution, int(plot_width / aspect_ratio))

        return plot_width, plot_height, bounds

    def _plot_datashader(self, geom_data, geom_kwargs):
        #
        column = geom_kwargs.get("column")
        cmap = geom_kwargs.get("cmap")
        column_data = geom_data[column]
        #
        if self.__is_discrete(column_data):
            if not pandas.api.types.is_categorical_dtype(column_data):
                geom_data[column] = column_data.astype("category")
            agg_function = ds.by(column)
            color = {"color_key": cmap}
        else:
            agg_function = ds.mean(column)
            if isinstance(cmap, str):
                cmap = mpl.pyplot.get_cmap(cmap)
            color = {"cmap": cmap}
        #
        if not geom_data["geometry"].geom_type.iloc[0] == "Points":
            geom_data["geometry"] = geom_data["geometry"].centroid
        #
        w, h, original_bounds = self._compute_canvas_size(geom_data)
        #
        img = tf.shade(
            ds.Canvas(plot_width=w, plot_height=h).points(
                geom_data, geometry="geometry", agg=agg_function
            ),
            **color,
        ).to_pil()
        #
        bbx, bby = self._bb[:2] if self._bb is not None else (0, 0)
        #
        translated_bounds = (
            original_bounds[0] - bbx,  # xmin
            original_bounds[2] - bbx,  # xmax
            original_bounds[1] - bby,  # ymin
            original_bounds[3] - bby,  # ymax
        )
        #
        self.ax.imshow(img, extent=translated_bounds, origin="upper")

    def _plot_shape(self, geom_data, geom_kwargs):
        #
        if geom_data is None or len(geom_data.index) == 0:
            return
        # if as_geometery is specified plot as geometry
        # otherwise if number of geoms is greateer than 5000 or
        # as_datashader is specified then plot with datashader
        if not geom_kwargs.pop("as_geometry", False) and (
            len(geom_data) > 5000 or geom_kwargs.pop("as_datashader", False)
        ):
            self._plot_datashader(geom_data, geom_kwargs)
        else:
            self._plot_geoms(geom_data, geom_kwargs)

    def show(self):
        #
        super().show()
        #
        self._plot_shape(self.__cells_data, self.__shapes_kwargs["cells"])
        self._plot_shape(self.__shapes_data, self.__shapes_kwargs["shapes"])
        self._plot_shape(self.__annos_data, self.__shapes_kwargs["anno"])
        #
        # Add a legend manually
        # handles = [plt.Line2D([0], [0], marker='o', color=color,
        # linestyle='None', markersize=10)
        #           for color in color_list]
        # labels = groups_list  # Use phenotype labels directly
        # ax.legend(handles, labels, loc='upper right')
