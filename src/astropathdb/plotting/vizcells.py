"""
Methods and classes for vizualing cells
"""

from collections.abc import Mapping
from types import MappingProxyType
from typing import Any, Optional

import geopandas
from matplotlib.colors import ListedColormap
import pandas

from ..shared._constants import APDCONST
from .vizshapes import ShowShapes


class ShowCells(ShowShapes):
    """
    Class for plotting the cells over the images.

    Will handle all appropriate geometry scaling based on
    provided image and coordinate system. Outside of the scaling and
    bounding box cropping (according to the image) this is essentially
    a softwrapper for :meth:`geopandas.GeoDataFrame.plot` with a boundary
    plot added afterward to increase the boundary contrast.

    Args:
        %(ShowShapes:args)s
        data_type: Either 'geoms' or 'points'
        cells_element_id: Identify the element or list of
            elements in the :attr:`~spatialdata.SpatialData.shapes` dictionary
            with the cells to plot. By default we plot all of the
            elements with the label ``\\_cell\\_<data\\_type>`` as described in
            meth:`.AstroSample.lookup_element`.
        cells_kwargs: A mapping for keyword arguments passed to
            :meth:`geopandas.GeoDataFrame.plot`. If applicable will
            try to plot a boundary plot over the geoplot for better contrast
            (only for the geometries).
        **kwargs: Keyword arguments for :class:`.ShowImage`.

    Note:

        The annotations are not plotted unless an ``annotation_element_id``
        is provided.

    .. warning::

        It is likely that the plotting functions will become more generalized
        for the annotations and cells, eventually that this class may be
        removed.

    .. seealso::

        :meth:`geopandas.GeoDataFrame.plot`:
            - For details related to the ``annos_kwargs``
        :class:`.ShowImage` and :class:`.ShowAnno`
            - For additional details on plotting elements.
        Examples of plotting the cells:
            - :ref:`show_cells_example`
    """

    PLOT_PARENT = "CELLS"

    def __init__(
        self,
        *args,
        data_type: Optional[str] = "geoms",  # geoms or points
        cells_element_id: Optional[str] = None,
        cells_kwargs: Mapping[str, Any] = MappingProxyType({}),
        **kwargs,
    ):
        #
        super().__init__(*args, **kwargs)
        # APDCONST.CELLS_GEOMS_LABEL
        #
        self.__cells_data = None
        self.__data_type = data_type
        #
        if self.PLOT_PARENT != "CELLS" and cells_element_id is None:
            return
        #
        self.__get_cells(cells_element_id)
        self.__cells_defaults(cells_kwargs)

    def __get_cells(self, cells_element_id):
        #
        if self.__data_type == "geoms":
            element_label = APDCONST.CELLS_BOUNDARIES
        elif self.__data_type == "points":
            element_label = APDCONST.CELLS_POSITIONS
        else:
            raise ValueError(
                f"data_type must be 'points' or 'geoms' not {self.__data_type}"
            )

        cell_keys = self.spatial.lookup_element(
            self.spatial.sdata.shapes, element_label
        )
        #
        if cells_element_id is not None:
            #
            # self.__cells_data = self.spatial.sdata.shapes[
            #    cells_element_id
            # ].copy()
            #
            cell_keys = [cells_element_id]
            #
        elif self._sampleid is not None:
            cell_keys = self.spatial.lookup_element(
                self.spatial.sdata.shapes,
                element_label,
                self._sampleid,
            )
        elif isinstance(cells_element_id, list):
            # a list of shape annotation tables to use
            cell_keys = cells_element_id
        elif isinstance(cells_element_id, geopandas.GeoDataFrame):
            # pass a geodataframe
            self.__cells_data = cells_element_id.copy()
            cell_keys = []
        else:
            raise ValueError(
                "cells_element_id or sampleid input must be provided"
            )
        #
        if len(cell_keys) > 0:
            cells_element_id = cell_keys[0]
            self.__cells_data = pandas.concat(
                [self.spatial.sdata.shapes[cell_id] for cell_id in cell_keys]
            ).reset_index(drop=True)
        #
        if self.__cells_data is None:
            return
        #
        self.__cells_data["geometry"] = self._clip_and_transform(
            self.__cells_data
        )

    def __geoms_defaults(self):
        #
        if self.__data_type != "geoms":
            return
        #
        self.__cells_kwargs.setdefault("alpha", 0.75)
        # self.__cells_kwargs.setdefault("alpha", 0.25)
        # self.__cells_kwargs.setdefault("lw", 0.45)
        #

    def __points_defaults(self):
        #
        if self.__data_type != "points":
            return
        #
        self.__cells_kwargs.setdefault("alpha", 0.75)
        self.__cells_kwargs.setdefault("edgecolor", "none")
        self.__cells_kwargs.setdefault("lw", 0.25)
        if "radius" in self.__cells_data.columns:
            self.__cells_kwargs.setdefault(
                "markersize", self.__cells_data["radius"]
            )

    def __set_phenotype_color_defaults(self):
        """
        By default the cells geoms are plotted based on their phenotypes.

        Adding a color, column, or cmap will superceed that formatting.
        We also set the colors to be the same as the colors in the mixing
        matrix, using the merge config table to map between the mixing matrix.
        """
        if any(
            key in self.__cells_kwargs for key in ["column", "cmap", "color"]
        ):
            return
        #
        # update colors in phenotype cellmeta table with mixing matrix colors
        #
        # self.spatial.astrodb.cellmeta.set_ptype_colors()
        #
        # if phenotype column does not exist but ptype does,
        # join the color dataframe
        #
        if "phenotype" not in self.__cells_data.columns:
            #
            if "ptype" not in self.__cells_data.columns:
                return
            #
            self.__cells_data = self.__cells_data.join(
                self.spatial.astrodb.cellmeta.phenotype.set_index("ptype")[
                    ["phenotype", "color"]
                ],
                on="ptype",
            )
            #
        else:  # join based on phenotype column
            self.__cells_data = self.__cells_data.join(
                self.spatial.astrodb.cellmeta.phenotype.set_index("phenotype")[
                    ["color"]
                ],
                on="phenotype",
            )
        #
        self.__cells_kwargs["column"] = "phenotype"
        #
        # sort by frequency -> need to change to datashader at low res
        #
        value_counts = self.__cells_data["phenotype"].value_counts()
        self.__cells_data["frequency"] = self.__cells_data["phenotype"].map(
            value_counts
        )
        self.__cells_data = self.__cells_data.sort_values(
            by="frequency", ascending=False
        )
        #
        self.__cells_data["phenotype"] = self.__cells_data["phenotype"].astype(
            "category"
        )
        category_to_phenotype = (
            self.__cells_data.groupby("color")["phenotype"].first().to_dict()
        )
        #
        self.__cells_kwargs["cmap"] = ListedColormap(
            sorted(
                set(self.__cells_data["color"].str[:-2]),
                key=lambda x: category_to_phenotype[x + "FF"],
            )
        )
        #

    def __legend_defaults(self):
        #
        if "column" in self.__cells_kwargs:
            self.__cells_kwargs.setdefault("legend", True)
        else:
            self.__cells_kwargs.setdefault("legend", False)
        #
        if not self.__cells_kwargs["legend"]:
            return
        #
        if "legend_kwds" in self.__cells_kwargs:
            legend_kwargs = self.__cells_kwargs["legend_kwds"]
        else:
            legend_kwargs = {}
        #
        if self._fontsize_dict:
            legend_kwargs.setdefault(
                "fontsize", self._fontsize_dict["xx-small"]
            )
            # legend_kwargs.setdefault("fontname", "arial")
        legend_kwargs.setdefault("facecolor", "black")
        legend_kwargs.setdefault("loc", "lower center")
        #
        # for categorical legend
        #
        if (
            "column" in self.__cells_kwargs
            and self.__cells_data[self.__cells_kwargs["column"]].dtype.name
            == "category"
        ):
            legend_kwargs.setdefault("edgecolor", "dimgrey")
            legend_kwargs.setdefault("ncols", 3)
            legend_kwargs.setdefault("framealpha", 0.9)
            legend_kwargs.setdefault("markerscale", 0.5)
            legend_kwargs.setdefault("ncols", 3)
            #
            if (
                "labelcolor" not in legend_kwargs
                and "cmap" in self.__cells_kwargs
            ):
                legend_kwargs["labelcolor"] = self.__cells_kwargs["cmap"].colors
        #
        # for numerical legend
        #
        else:
            legend_kwargs.setdefault("fraction", 0.5)
            legend_kwargs.setdefault("shrink", 0.5)
        #
        self.__cells_kwargs["legend_kwds"] = legend_kwargs
        #

    def __cells_defaults(self, cells_kwargs):
        #
        self.__cells_kwargs = dict(cells_kwargs)
        #
        if self.__cells_data is None:
            return
        #
        self.__geoms_defaults()
        self.__points_defaults()
        self.__set_phenotype_color_defaults()
        self.__legend_defaults()

    def show(self):
        #
        super().show()
        #
        if self.__cells_data is None:
            return
        #
        self.__cells_data.plot(ax=self.ax, **self.__cells_kwargs)
        #
        # for geometries plot the boundaries without the alpha shading
        #
        if (
            self.__data_type != "points"
            and "cmap" in self.__cells_kwargs
            and "edgecolor" not in self.__cells_kwargs
            and "color" in self.__cells_data.columns
        ):
            self.__cells_data.boundary.plot(
                ax=self.ax,
                color=self.__cells_data["color"],
                lw=self.__cells_kwargs["lw"],
                alpha=0.7,
            )
        self._handle_fonts()
