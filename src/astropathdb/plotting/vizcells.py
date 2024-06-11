"""
Methods and classes for vizualing cells
"""

from collections.abc import Mapping
from types import MappingProxyType
from typing import Any
from typing import Optional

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
            cells_kwargs["alpha"] = 1
        if "markersize" not in cells_kwargs:
            cells_kwargs["markersize"] = 2
        if "edgecolor" not in cells_kwargs:
            cells_kwargs["edgecolor"] = "none"
        return cells_kwargs

    def __geoms_defaults(self, cells_kwargs):
        if "alpha" not in cells_kwargs:
            cells_kwargs["alpha"] = 0.25
        # if "edgecolor" not in cells_kwargs:
        #    cells_kwargs["edgecolor"] = "black"
        return cells_kwargs

    def __cells_defaults(self, cells_kwargs, cells_df=None):
        #
        cells_kwargs = self.__global_cell_defaults(cells_kwargs)
        #
        if self.__data_type == "points" and cells_df is None:
            cells_kwargs = self.__points_defaults(cells_kwargs)
        if self.__data_type == "geoms" and cells_df is None:
            cells_kwargs = self.__geoms_defaults(cells_kwargs)
        ##
        if (
            cells_df is not None
            and "ptype" in cells_df.columns
            and "column" not in cells_kwargs
            and "cmap" not in cells_kwargs
        ):
            cells_df["phenotype"] = cells_df["ptype"].map(
                self.spatial.ptype_i["phenotype"]
            )
            #
            cells_df["phenotype"] = cells_df["ptype"].map(
                self.spatial.ptype_i["phenotype"]
            )
            cells_df["phenotype"] = cells_df["phenotype"].astype("category")
            #
            cells_df["color"] = cells_df["ptype"].map(
                self.spatial.ptype_i["color"]
            )
            cells_kwargs["column"] = "phenotype"
            #
            if self.__data_type == "points":
                cells_df.sort_values(by=["radius"], inplace=True)
                cells_kwargs["markersize"] = cells_df["radius"]
            #
            categories = sorted(set(cells_df["phenotype"]))
            category_colors = dict(
                zip(
                    self.spatial.cellmeta.phenotype["phenotype"],
                    self.spatial.cellmeta.phenotype["color"],
                )
            )
            #
            color_lookup = {
                "#888888FF": "#89CFF0FF",
                "#923D00FF": "#F37736FF",  # "#de8f05FF",
                "#FFF300FF": "#FFF300FF",  # "#F3E66EFF",
                "#D10000FF": "#D10000FF",  #
                "#E87980FF": "#E87980FF",  # "#E87980FF"
                "#FF00FFFF": "#FF00FFFF",  # "#B260B3FF",
            }
            for k, v in category_colors.items():
                category_colors[k] = color_lookup[v]
                cells_df.loc[cells_df["color"] == k, "color"] = color_lookup[v]
                #
            cells_kwargs["cmap"] = ListedColormap(
                [category_colors[category][:-2] for category in categories]
            )
            #
            lbl_color = [
                category_colors[category][:-2] for category in categories
            ]
            include_ncols = True
        else:
            lbl_color = "black"
            include_ncols = False
        #
        if "column" in cells_kwargs and "legend" not in cells_kwargs:
            cells_kwargs["legend"] = True
        if cells_df is not None:
            if (
                "column" in cells_kwargs
                and "legend_kwds" not in cells_kwargs
                and cells_df[cells_kwargs["column"]].dtype.name == "category"
                and cells_kwargs["legend"]
            ):
                cells_kwargs["legend_kwds"] = {
                    "labelcolor": lbl_color,
                }
                if include_ncols:
                    cells_kwargs["legend_kwds"]["ncols"] = 3
                    cells_kwargs["legend_kwds"]["loc"] = "lower center"
                    cells_kwargs["legend_kwds"]["framealpha"] = 0.9
                else:
                    cells_kwargs["legend_kwds"]["facecolor"] = "white"
            else:
                cells_kwargs["legend_kwds"] = {
                    "fraction": 0.05,
                    "shrink": 0.5,
                }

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
        # nc = p.get_facecolor()
        if (
            self.__data_type != "points"
            and "cmap" in self.__cells_kwargs
            and "edgecolor" not in self.__cells_kwargs
        ):
            self.__cells.boundary.plot(
                ax=self.ax,
                color=self.__cells["color"],
                lw=self.__cells_kwargs["lw"],
                alpha=0.7,
            )
