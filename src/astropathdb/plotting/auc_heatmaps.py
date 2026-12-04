"""basic class for graphing and visualizing things."""

from collections.abc import Mapping
from types import MappingProxyType
from typing import Any, ClassVar

import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.axes import Axes
from matplotlib.figure import Figure
from sidus.plotting._spatial._base_styles import PlotContext


class HotspotAUCHeatmap:
    """class for computing the AUC Heatmap."""

    N_TERTILES: ClassVar[int] = 3
    N_HALF: ClassVar[int] = 2
    N_QUARTILES: ClassVar[int] = 4

    def __init__(
        self,
        auc_data: pd.DataFrame,
        expression_marker: str = "pd1",
        group_mapping: str | Mapping[str, Any] = "axis_defaults",
        ntiles: int = 3,
        metric: str = "AUC",
        *,
        add_zeros: bool = True,
        aspercent: bool = True,
        colorbar_kwargs: Mapping[str, Any] = MappingProxyType({}),
        heatmap_kwargs: Mapping[str, Any] = MappingProxyType({}),
        ax: Axes | None = None,
        fig_kwargs: Mapping[str, Any] = MappingProxyType({}),
        **axes_kwargs,
    ) -> None:
        #
        self.__expression_marker = expression_marker.lower()
        self.__auc_data = auc_data.copy()
        #
        fig_kwargs = self.__fig_defaults(fig_kwargs)
        axes_kwargs = self.__axes_defaults(axes_kwargs)
        self.plot_context = PlotContext(ax=ax, fig_kwargs=fig_kwargs, axes_kwargs=axes_kwargs)
        #
        self.__parse_ylabels(group_mapping, ntiles)
        self.__add_zeros_and_sort_columns(add_zeros=add_zeros, aspercent=aspercent)
        self.__colorbar_defaults(colorbar_kwargs, metric)
        self.__heatmap_defaults(heatmap_kwargs)

    def __fig_defaults(self, kwargs: Mapping[str, Any]) -> dict:
        #
        kwargs = dict(kwargs)
        #
        kwargs.setdefault("figsize", (3, 4))
        kwargs.setdefault("facecolor", "white")
        #
        return kwargs

    def __axes_defaults(self, kwargs: Mapping[str, Any]) -> dict:
        #
        kwargs = dict(kwargs)
        #
        kwargs.setdefault("title", self.__expression_marker.upper())
        kwargs.setdefault("xlabel", "% of HPFs")
        kwargs.setdefault("ylabel", "")
        kwargs.setdefault("axes_visible", False)
        #
        self.__auc_data = self.__auc_data.rename_axis(
            index=kwargs["ylabel"], columns=kwargs["xlabel"]
        )
        #
        return kwargs

    def __colorbar_defaults(self, colorbar_kwargs: Mapping[str, Any], metric: str) -> None:
        #
        colorbar_kwargs = dict(colorbar_kwargs)
        #
        colorbar_kwargs.setdefault("label", metric)
        colorbar_kwargs.setdefault("loc", "top")
        colorbar_kwargs.setdefault("rotation", 0)
        colorbar_kwargs.setdefault("labelpad", -8)
        if self.plot_context.axes_style.fontsize_style.fontsize:
            colorbar_kwargs.setdefault("fontname", "arial")
            colorbar_kwargs.setdefault(
                "fontsize", self.plot_context.axes_style.fontsize_style.small
            )
        colorbar_kwargs.setdefault("position", (1, 1.05))
        self.__colorbar_kwargs = colorbar_kwargs

    def __heatmap_defaults(self, heatmap_kwargs: Mapping[str, Any]) -> None:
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
    def __group_mapping_defaults(group_mapping: str | Mapping[str, Any]) -> dict:
        #
        if isinstance(group_mapping, str) and group_mapping == "axis_defaults":
            return {"Other": "CD8-FoxP3-", "FoxP3CD8": "FoxP3+CD8+"}
        return dict(group_mapping)

    @staticmethod
    def __map_group_names(x: str, group_mapping: dict[str, str]) -> str:
        for key, var in group_mapping.items():
            v = var[:-1] if var[-1] == "+" else var
            k = f"{key};" if v[-1] == "-" else key
            v = v.replace("+", "^{+}").replace("-", "^{-}")
            x = x.replace(k, v)
        return x

    @staticmethod
    def __remove_expressions(x: str, expression_groups: str | list[str] | None) -> str:
        if isinstance(expression_groups, str):
            expression_groups = [expression_groups]
        for expression_group in expression_groups:
            x = x.replace(f"{expression_group.upper()}+;", "")
            x = x.replace(
                f"{expression_group.upper()}-", f"{expression_group.upper()}^{{neg}}"
            )
        return x

    @staticmethod
    def __replace_quantile_strings(x: str, ntiles: int) -> str:
        if ntiles == HotspotAUCHeatmap.N_HALF:
            x = x.replace(":1of2", "^{low}")
            return x.replace(":2of2", "^{high}")
        if ntiles == HotspotAUCHeatmap.N_TERTILES:
            x = x.replace(":1of3", "^{low}")
            x = x.replace(":2of3", "^{mid}")
            return x.replace(":3of3", "^{high}")
        if ntiles == HotspotAUCHeatmap.N_QUARTILES:
            x = x.replace(":1of4", "^{Q1}")
            x = x.replace(":2of4", "^{Q2}")
            x = x.replace(":3of4", "^{Q3}")
            return x.replace(":4of4", "^{Q4}")
        return x

    def __format_ylabel_text(self, x: str, group_mapping: dict[str, str], ntiles: int) -> str:
        #
        x = self.__map_group_names(x, self.__group_mapping_defaults(group_mapping))
        x = self.__remove_expressions(x, self.__expression_marker)
        x = x.replace(";", "^{+}")
        x = self.__replace_quantile_strings(x, ntiles)
        return f"${x}$"

    def __parse_ylabels(self, group_mapping: dict[str, str], ntiles: int) -> None:
        self.__ylabels = [
            self.__format_ylabel_text(label, group_mapping, ntiles)
            for label in self.__auc_data.index.tolist()
        ]

    def __add_zeros_and_sort_columns(self, *, add_zeros: bool, aspercent: bool) -> None:
        #
        if add_zeros:
            self.__auc_data[0] = np.nan
        if aspercent:
            self.__auc_data = self.__auc_data.rename(lambda x: round(x * 100), axis="columns")
        self.__auc_data = self.__auc_data.sort_index(axis=1)

    def show(self) -> tuple[Figure, Axes]:
        """Show the heatmap on the axes provided."""
        #
        self.plot_context.create_axes()
        sns.heatmap(self.__auc_data, ax=self.plot_context.ax, **self.__heatmap_kwargs)
        cbar = self.plot_context.ax.collections[0].colorbar
        cbar.set_label(**self.__colorbar_kwargs)
        cbar.ax.yaxis.label.set_position(self.__colorbar_kwargs["position"])
        self.plot_context.ax.set(**self.plot_context.axes_style.kwargs)
        self.plot_context.handle_fontsizes()
        if self.plot_context.axes_style.fontsize_style.fontsize is not None:
            # pylint: disable=protected-access
            self.plot_context.axes_style.fontsize_style._handle_tick_fontsize(  # noqa: SLF001
                ax=cbar.ax, tick_id="y"
            )
        return self.plot_context.figure, self.plot_context.ax
