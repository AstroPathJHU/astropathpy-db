"""
basic class for graphing and visualizing things
"""

from collections.abc import Mapping
from math import ceil
from types import MappingProxyType
from typing import Any, Optional

from matplotlib import font_manager
import matplotlib.pyplot as plt

from ..spatialobject.spatialsample import AstroSample


plt.style.use("astropathdb.astrostyle")


class VizBase:  # pylint: disable=too-few-public-methods
    """
    class to hold visualization methods

    Args:
        ax: the axis to display on
        im: image to show
        main: declare that the image to be displayed
            is the main figure not a base (will handle axes defs)
        axisoff: whether or not to turn of the axis (Default: True)
            only used if main is True
        fig_title: the fig_title for the axis, only used if main is True
        mask: output mask from sam model
        random_color: whether or not to use a random color for masks
        geoms: a geometry object to display
        alpha: the image alpha to use for geoms
        edgecolor: the edge color of the geoms
        colors: a vector of len(geom) for colors to display
            will default to use the colorblind seaborn pallete
    """

    def __init__(
        self,
        spatial: AstroSample,
        ax=None,
        axes_visible: Optional[bool] = True,
        fig_kwargs: Mapping[str, Any] = MappingProxyType({}),
        **kwargs,
    ):
        self.spatial = spatial
        #
        self.__fig_defaults(fig_kwargs)
        self.__axes_visible = axes_visible
        self.ax = ax
        self.fig = None
        self._axes_kwargs = dict(kwargs)
        #

    @staticmethod
    def _init_default_kwd_dict(
        kwargs: Mapping[str, Any], new_kwarg_element: str
    ) -> dict:
        #
        kwargs = dict(kwargs)
        #
        if new_kwarg_element in kwargs:
            return dict(kwargs[new_kwarg_element])
        #
        return {}

    def __fig_defaults(self, fig_kwargs):
        #
        fig_kwargs = dict(fig_kwargs)
        #
        self._fig_kwargs = fig_kwargs

    def __create_fig(self):
        """
        create a figure if it does not exist
        """
        if self.ax is not None:
            self.ax.set(**self._axes_kwargs)
        else:
            self.fig = plt.figure(**self._fig_kwargs)
            self.ax = plt.axes(**self._axes_kwargs)

        if not self.__axes_visible:
            self.ax.axis("off")

    def show(self):
        """
        show the figure
        """
        self.__create_fig()

    def add_arial(self):
        """
        add arial font to sys fonts
        """
        font_files = font_manager.findSystemFonts(fontpaths=None, fontext="ttf")
        #
        prop = None
        #
        for font_file in font_files:
            if "arial.ttf" in font_file:
                font_manager.fontManager.addfont(font_file)
                prop = font_manager.FontProperties(fname=font_file)
        #
        if prop is None:
            print("warning no arial font in fonts")


class SubPlots:  # pylint: disable=too-few-public-methods
    """
    Class to create subplots and apply formatting.
    """

    def __init__(self, *args, columns=2, set_aspect=True, **kwargs):
        #
        rows = ceil(len(args) / columns)
        self.fig, self.axs = plt.subplots(
            rows, columns, **self.__fig_defaults(kwargs)
        )
        self.axs = self.axs.flatten()
        #
        for i, pl in enumerate(args):
            pl.ax = self.axs[i]
            pl.show()
        #
        if set_aspect:
            for ax in self.axs:
                ax.set_aspect("equal", adjustable="box")

    def __fig_defaults(self, fig_kwargs):
        #
        fig_kwargs = dict(fig_kwargs)
        #
        if "figsize" not in fig_kwargs:
            fig_kwargs["figsize"] = (4, 4)
        #
        return fig_kwargs
