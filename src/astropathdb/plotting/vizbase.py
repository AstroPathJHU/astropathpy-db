"""
basic class for graphing and visualizing things
"""

from collections.abc import Mapping
from math import ceil
from types import MappingProxyType
from typing import Any
from typing import Optional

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
        axes_visible: Optional[bool] = False,
        coordinate_system: Optional[str] = "global",
        sampleid: Optional[int] = None,
        fig_kwargs: Mapping[str, Any] = MappingProxyType({}),
        **kwargs,
    ):
        self.spatial = spatial
        self.sampleid = sampleid
        self.coordinate_system = coordinate_system
        #
        self.__fig_defaults(fig_kwargs)
        self.__axes_visible = axes_visible
        self.ax = ax
        self.fig = None
        self.__axes_kwargs = kwargs
        #

    def __fig_defaults(self, fig_kwargs):
        #
        fig_kwargs = dict(fig_kwargs)
        #
        self.__fig_kwargs = fig_kwargs

    def __create_fig(self):
        """
        create a figure if it does not exist
        """
        if self.ax is not None:
            self.ax.set(**self.__axes_kwargs)
        else:
            self.fig = plt.figure(**self.__fig_kwargs)
            self.ax = plt.axes(**self.__axes_kwargs)

        if not self.__axes_visible:
            self.ax.axis("off")
        # if ax is not None:
        #    self.ax = ax
        #    self.ax.set(**kwargs)
        # elif plt.get_fignums():
        #    self.ax = plt.gca()
        #    self.ax.set(**kwargs)
        # else:
        #    self.fig = plt.figure(**self.fig_kwargs)
        #    self.ax = plt.axes(**kwargs)
        #
        # if not self.__axes_visible:
        #    self.ax.axis("off")

    def render(self):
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

    def __init__(self, *args, **kwargs):
        #
        rows = ceil(len(args) / 4)
        self.fig, self.axs = plt.subplots(
            rows, len(args), **self.__fig_defaults(kwargs)
        )
        self.axs = self.axs.flatten()
        #
        for i, pl in enumerate(args):
            pl.ax = self.axs[i]
            pl.render()
        #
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
