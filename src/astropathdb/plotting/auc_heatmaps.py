"""
basic class for graphing and visualizing things
"""

from collections.abc import Mapping
from types import MappingProxyType
from typing import Any, Optional, Union

import numpy
import pandas
import seaborn

from sidus.plotting.viz_base import VizBase


class HotspotAUCHeatmap(VizBase):
    """
    class for computing the AUC Heatmap
    """

    def __init__(  # pylint: disable=too-many-arguments
        self,
        auc_data: pandas.DataFrame,
        expression_marker: Optional[str] = "pd1",
        group_mapping: Union[str, Mapping[str, Any]] = "axis_defaults",
        ntiles: Optional[int] = 3,
        metric: Optional[str] = "AUC",
        add_zeros: Optional[bool] = True,
        aspercent: Optional[bool] = True,
        colorbar_kwargs: Mapping[str, Any] = MappingProxyType({}),
        heatmap_kwargs: Mapping[str, Any] = MappingProxyType({}),
        **kwargs,
    ):
        #
        self.__expression_marker = expression_marker.lower()
        self.__auc_data = auc_data.copy()
        #
        kwargs = self.__fig_defaults(kwargs)
        kwargs = self.__axes_defaults(kwargs)
        #
        super().__init__(spatial=None, **kwargs)
        #
        self.__parse_ylabels(group_mapping, ntiles)
        self.__add_zeros_and_sort_columns(add_zeros, aspercent)
        self.__colorbar_defaults(colorbar_kwargs, metric)
        self.__heatmap_defaults(heatmap_kwargs)

    def __fig_defaults(self, kwargs: Mapping[str, Any]) -> dict:
        #
        kwargs = dict(kwargs)
        #
        if "fig_kwargs" in kwargs:
            fig_kwargs = dict(kwargs["fig_kwargs"])
        else:
            fig_kwargs = {}
        #
        fig_kwargs.setdefault("figsize", (3, 4))
        fig_kwargs.setdefault("facecolor", "white")
        #
        kwargs["fig_kwargs"] = fig_kwargs
        #
        return kwargs

    def __axes_defaults(self, kwargs: Mapping[str, Any]) -> dict:
        #
        kwargs = dict(kwargs)
        #
        kwargs.setdefault("title", self.__expression_marker.upper())
        kwargs.setdefault("xlabel", "% of HPFs")
        kwargs.setdefault("ylabel", "")
        #
        self.__auc_data.index.rename(kwargs["ylabel"], inplace=True)
        self.__auc_data.columns.rename(kwargs["xlabel"], inplace=True)
        #
        return kwargs

    def __colorbar_defaults(
        self, colorbar_kwargs: Mapping[str, Any], metric: str
    ) -> None:
        #
        colorbar_kwargs = dict(colorbar_kwargs)
        #
        colorbar_kwargs.setdefault("label", metric)
        colorbar_kwargs.setdefault("loc", "top")
        colorbar_kwargs.setdefault("rotation", 0)
        colorbar_kwargs.setdefault("labelpad", -8)
        if self._fontsize_dict:
            colorbar_kwargs.setdefault("fontname", "arial")
            colorbar_kwargs.setdefault("fontsize", self._fontsize_dict["small"])
        colorbar_kwargs.setdefault("position", (1, 1.05))
        self.__colorbar_kwargs = colorbar_kwargs

    def __heatmap_defaults(self, heatmap_kwargs):
        #
        heatmap_kwargs = dict(heatmap_kwargs)
        #
        heatmap_kwargs.setdefault("cmap", "Spectral_r")
        heatmap_kwargs.setdefault("vmin", 0.5)
        heatmap_kwargs.setdefault("vmax", 0.75)
        heatmap_kwargs.setdefault("yticklabels", self.__ylabels)
        heatmap_kwargs.setdefault("xticklabels", 25)
        #
        self.__heatmap_kwargs = heatmap_kwargs

    @staticmethod
    def __group_mapping_defaults(
        group_mapping: Union[str, Mapping[str, Any]],
    ) -> dict:
        #
        if isinstance(group_mapping, str) and group_mapping == "axis_defaults":
            return {"Other": "CD8-FoxP3-", "FoxP3CD8": "FoxP3+CD8+"}
        return dict(group_mapping)

    @staticmethod
    def __map_group_names(x, group_mapping: dict) -> str:
        for key, var in group_mapping.items():
            if var[-1] == "+":
                var = var[:-1]
            if var[-1] == "-":
                key = f"{key};"
            var = var.replace("+", "^{+}").replace("-", "^{-}")
            x = x.replace(key, var)
        return x

    @staticmethod
    def __remove_expressions(x, expression_groups: Union[str, list]) -> str:
        if isinstance(expression_groups, str):
            expression_groups = [expression_groups]
        for expression_group in expression_groups:
            x = x.replace(f"{expression_group.upper()}+;", "")
            x = x.replace(
                f"{expression_group.upper()}-",
                f"{expression_group.upper()}^{{neg}}",
            )
        return x

    @staticmethod
    def __replace_quantile_strings(x, ntiles: int) -> str:
        if ntiles == 2:
            x = x.replace(":1of2", "^{low}")
            x = x.replace(":2of2", "^{high}")
            return x
        if ntiles == 3:
            x = x.replace(":1of3", "^{low}")
            x = x.replace(":2of3", "^{mid}")
            x = x.replace(":3of3", "^{high}")
            return x
        return x

    def __format_ylabel_text(
        self, x: str, group_mapping: dict, ntiles: int
    ) -> str:
        #
        x = self.__map_group_names(
            x, self.__group_mapping_defaults(group_mapping)
        )
        x = self.__remove_expressions(x, self.__expression_marker)
        x = x.replace(";", "^{+}")
        x = self.__replace_quantile_strings(x, ntiles)
        return f"${x}$"

    def __parse_ylabels(self, group_mapping: dict, ntiles: int) -> None:
        self.__ylabels = [
            self.__format_ylabel_text(label, group_mapping, ntiles)
            for label in self.__auc_data.index.tolist()
        ]

    def __add_zeros_and_sort_columns(
        self, add_zeros: bool, aspercent: bool
    ) -> None:
        #
        if add_zeros:
            self.__auc_data[0] = numpy.nan
        if aspercent:
            self.__auc_data.rename(
                lambda x: int(x * 100), axis="columns", inplace=True
            )
        self.__auc_data.sort_index(axis=1, inplace=True)

    def show(self):
        """
        Show the heatmap on the axes provided
        """
        super().show()
        seaborn.heatmap(self.__auc_data, ax=self.ax, **self.__heatmap_kwargs)
        #
        cbar = self.ax.collections[0].colorbar
        cbar.set_label(**self.__colorbar_kwargs)
        cbar.ax.yaxis.label.set_position(self.__colorbar_kwargs["position"])
        self._handle_fonts()
        if self._fontsize_dict:
            self._handle_tick_fonts("y", max_def=None, ax=cbar.ax)
