"""
Methods and classes for vizualing cells
"""

from collections.abc import Mapping
from types import MappingProxyType
from typing import Any, Optional

from matplotlib.colors import ListedColormap
import pandas

from ..shared._constants import APDCONST
from .vizanno import ShowAnno


class ShowCells(ShowAnno):
    """
    class to hold image visualization methods
    use default matrix for the colors of the cells.
    """

    def __init__(
        self,
        *args,
        data_type: Optional[str] = "geoms",  # geoms or points
        cells_element_id: Optional[str] = None,
        cellsvisible: Optional[bool] = True,
        cells_kwargs: Mapping[str, Any] = MappingProxyType({}),
        **kwargs,
    ):
        #
        if "annovisible" not in kwargs:
            kwargs["annovisible"] = False
        #
        super().__init__(*args, **kwargs)
        #
        if data_type == "geoms":
            element_label = APDCONST.CELLS_GEOMS_LABEL
            self.__data_type = "geoms"
        elif data_type == "points":
            element_label = APDCONST.CELLS_POINTS_LABEL
            self.__data_type = "points"
        else:
            raise ValueError(
                f"data_type must be 'points' or 'geoms' not {data_type}"
            )
        #
        self.__cells_defaults(cells_kwargs)
        self.__cellsvisible = cellsvisible
        #
        if not cellsvisible:
            return
        #
        cell_keys = self.spatial.lookup_element(
            element_label, self.spatial.shapes
        )
        #
        ganno = None
        #
        if cells_element_id is not None:
            ganno = self.spatial.shapes[cells_element_id]
        elif len(cell_keys) > 0:
            cells_element_id = cell_keys[0]
            ganno = pandas.concat(
                [self.spatial.shapes[cell_id] for cell_id in cell_keys]
            )
        #
        if ganno is not None:
            ganno["geometry"] = self._clip_and_transform(
                ganno, cells_element_id
            )
        #
        self.__cells = ganno

    def __global_cell_defaults(self, cells_kwargs):
        cells_kwargs = dict(cells_kwargs)
        if "lw" not in cells_kwargs:
            cells_kwargs["lw"] = 0.25
        return cells_kwargs

    def __points_defaults(self, cells_kwargs):
        if "alpha" not in cells_kwargs:
            cells_kwargs["alpha"] = 0.75
        if "edgecolor" not in cells_kwargs:
            cells_kwargs["edgecolor"] = "none"
        return cells_kwargs

    def __geoms_defaults(self, cells_kwargs):
        if "alpha" not in cells_kwargs:
            cells_kwargs["alpha"] = 0.6
        return cells_kwargs

    def __color_defaults(self, cells_kwargs, cells_df):
        #
        self.spatial.cellmeta.set_ptype_colors()
        #
        if "phenotype" not in cells_df.columns:
            cells_df = cells_df.join(
                self.spatial.cellmeta.phenotype.set_index("ptype")[
                    ["phenotype", "color"]
                ],
                on="ptype",
            )
        else:
            cells_df = cells_df.join(
                self.spatial.cellmeta.phenotype.set_index("phenotype")[
                    ["color"]
                ],
                on="phenotype",
            )
        #
        value_counts = cells_df["phenotype"].value_counts()
        cells_df["frequency"] = cells_df["phenotype"].map(value_counts)
        cells_df = cells_df.sort_values(by="frequency", ascending=False)
        #
        cells_df["phenotype"] = cells_df["phenotype"].astype("category")
        category_to_phenotype = (
            cells_df.groupby("color")["phenotype"].first().to_dict()
        )
        #
        cells_kwargs["column"] = "phenotype"
        cells_kwargs["cmap"] = ListedColormap(
            sorted(
                set(cells_df["color"].str[:-2]),
                key=lambda x: category_to_phenotype[x + "FF"],
            )
        )
        #
        return cells_kwargs, cells_df

    def __legend_defaults(self, cells_kwargs, cells_df):
        #
        if "legend_kwds" in cells_kwargs:
            legend_kwargs = cells_kwargs["legend_kwds"]
        else:
            legend_kwargs = {}
        #
        # for categorical legend
        #
        if (
            "column" in cells_kwargs
            and cells_df[cells_kwargs["column"]].dtype.name == "category"
        ):
            if "ncols" not in legend_kwargs:
                legend_kwargs["ncols"] = 3
            if "loc" not in legend_kwargs:
                legend_kwargs["loc"] = "lower center"
            if "framealpha" not in legend_kwargs:
                legend_kwargs["framealpha"] = 0.9
            if "labelcolor" not in legend_kwargs and "cmap" in cells_kwargs:
                legend_kwargs["labelcolor"] = cells_kwargs["cmap"].colors
        #
        # for numerical legend
        #
        else:
            if "fraction" not in legend_kwargs:
                legend_kwargs["fraction"] = 0.5
            if "shrink" not in legend_kwargs:
                legend_kwargs["shrink"] = 0.5
        #
        cells_kwargs["legend_kwds"] = legend_kwargs
        #
        return cells_kwargs

    def __cells_defaults(self, cells_kwargs, cells_df=None):
        #
        cells_kwargs = self.__global_cell_defaults(cells_kwargs)
        #
        if self.__data_type == "points" and cells_df is None:
            cells_kwargs = self.__points_defaults(cells_kwargs)
        if self.__data_type == "geoms" and cells_df is None:
            cells_kwargs = self.__geoms_defaults(cells_kwargs)
        #
        # set colors to phenotypes
        #
        if (
            cells_df is not None
            and "column" not in cells_kwargs
            and "cmap" not in cells_kwargs
        ):
            cells_kwargs, cells_df = self.__color_defaults(
                cells_kwargs, cells_df
            )
            self.__cells = cells_df
        #
        if "column" in cells_kwargs and "legend" not in cells_kwargs:
            cells_kwargs["legend"] = True
        #
        if (
            cells_df is not None
            and "legend" in cells_kwargs
            and cells_kwargs["legend"]
        ):
            cells_kwargs = self.__legend_defaults(cells_kwargs, cells_df)
        #
        if (
            self.__data_type == "points"
            and cells_df is not None
            and "markersize" not in cells_kwargs
        ):
            cells_kwargs["markersize"] = cells_df["radius"]
        #
        self.__cells_kwargs = cells_kwargs

    def render(self):
        super().render()
        if not self.__cellsvisible:
            return
        if self.__cells is None:
            return
        self.__cells_defaults(self.__cells_kwargs, self.__cells)
        self.__cells.plot(ax=self.ax, **self.__cells_kwargs)
        #
        # for geometries plot the boundaries without the alpha shading
        #
        if (
            self.__data_type != "points"
            and "cmap" in self.__cells_kwargs
            and "edgecolor" not in self.__cells_kwargs
            and "color" in self.__cells.columns
        ):
            self.__cells.boundary.plot(
                ax=self.ax,
                color=self.__cells["color"],
                lw=self.__cells_kwargs["lw"],
                alpha=0.7,
            )
