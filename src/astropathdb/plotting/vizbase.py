"""
basic class for graphing and visualizing things
"""

from collections.abc import Mapping
from math import ceil
from types import MappingProxyType
from typing import Any, Optional
import pathlib
import warnings

from cycler import cycler
from matplotlib import font_manager
import matplotlib.pyplot as plt

from spatialdata import SpatialData


# plt.style.use("astropathdb.astrostyle")
try:
    plt.style.use("astropathdb.astrostyle")
except OSError:
    here = pathlib.Path(__file__).parent
    try:
        plt.style.use(here.parent / "astrostyle.mplstyle")
    except OSError:
        warnings.warn(
            "Was not able to set the AstroPath style for matplotlib. "
            "You can still plot, but your plots may not look right."
        )


class VizBase:
    """
    class to hold visualization methods

    Args:
        spatial: A :class:`~spatialdata.SpatialData` object with
            the :class:`.AstroSample` naming conventions applied.
        ax: the axis to display on
        axes_visible: whether or not to turn of the axis (Default: True)
        fig_kwargs: A mapping of keyword arguments passed to ``plt.figure``
        legend_kwargs: A mapping of keyword arguments passed to the legend.
            Note, will currently only be applied if the figure already has
            a legend definition.
        fontsize: A fontsize, all fonts in the figure will be relative to this
            fontsize. Set to ``None`` to turn off font handling.
        **kwargs: A mapping of keyword arguments passed to ``plt.axes``
    """

    def __init__(
        self,
        spatial: Optional[SpatialData] = None,
        ax=None,
        axes_visible: Optional[bool] = True,
        fig_kwargs: Mapping[str, Any] = MappingProxyType({}),
        legend_kwargs: Mapping[str, Any] = MappingProxyType({}),
        fontsize: Optional[int] = 10,
        **kwargs,
    ):
        self.spatial = spatial
        #
        self.__fig_defaults(fig_kwargs)
        self.__axes_visible = axes_visible
        self.ax = ax
        self.fig = None
        self._legend_kwargs = dict(legend_kwargs)
        self.__axes_defaults(**kwargs)
        self.__set_fontsize_dict(fontsize)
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
        fig_kwargs.setdefault("layout", "constrained")
        fig_kwargs.setdefault("figsize", (3, 3))
        fig_kwargs.setdefault("dpi", 200)
        #
        self._fig_kwargs = fig_kwargs

    def __axes_defaults(self, **axes_kwargs):
        #
        self._axes_kwargs = dict(axes_kwargs)
        #
        # self._axes_kwargs.setdefault("labelpad", 3.0)
        # self._axes_kwargs.setdefault("titlecolor", 555555)
        # self._axes_kwargs.setdefault("edgecolor", 555555)
        # self._axes_kwargs.setdefault("linewidth", 1)
        self._axes_kwargs.setdefault(
            "prop_cycle",
            cycler(
                color=[
                    "#0072B2",
                    "#009E73",
                    "#D55E00",
                    "#CC79A7",
                    "#F0E442",
                    "#56B4E9",
                ],
            ),
        )

    def __set_fontsize_dict(self, fontsize):
        #
        fontsize_dict = {}
        #
        if fontsize is not None:
            fontsize_dict.setdefault("x-large", fontsize + 2)
            fontsize_dict.setdefault("large", fontsize + 1)
            fontsize_dict.setdefault("medium", fontsize)
            fontsize_dict.setdefault("small", fontsize - 1)
            fontsize_dict.setdefault("x-small", fontsize - 2)
            fontsize_dict.setdefault("xx-small", fontsize - 3)
        #
        self._fontsize_dict = fontsize_dict

    def _handle_fonts(self, ymax_def=None):
        #
        if not self._fontsize_dict:
            return
        #
        # self.ax.set_xticklabels(
        #    self.ax.get_xticklabels(), fontsize=self._fontsize_dict["x-small"]
        # )
        self.ax.set_title(
            self.ax.get_title(), fontsize=self._fontsize_dict["medium"]
        )
        self.ax.set_ylabel(
            self.ax.get_ylabel(), fontsize=self._fontsize_dict["small"]
        )
        self.ax.set_xlabel(
            self.ax.get_xlabel(), fontsize=self._fontsize_dict["small"]
        )
        #
        xmin, xmax = self.ax.get_xlim()
        ticks = [tick for tick in self.ax.get_xticks() if xmin <= tick <= xmax]
        #
        self.ax.set_xticks(ticks)
        self.ax.set_xticklabels(
            self.ax.get_xticklabels(), fontsize=self._fontsize_dict["x-small"]
        )
        #
        ymin, ymax = self.ax.get_ylim()
        if ymax_def is not None:
            ymax = ymax_def
        ticks = [tick for tick in self.ax.get_yticks() if ymin <= tick <= ymax]
        #
        self.ax.set_yticks(ticks)
        self.ax.set_yticklabels(
            self.ax.get_yticklabels(), fontsize=self._fontsize_dict["x-small"]
        )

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

    def _add_arial(self):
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


class SubPlots:
    """
    Class to create subplots and apply formatting.

    Args:
        *args: All positional arguments should be different
            plotting classes with a default method `.show` for
            displaying the plot.
        columns: The number of columns in the subplots to use.
            Rows will be automatically detected based on the input
            positional plot arguments.
        set_aspect: Whether or not to set the aspect ratio the
            same across subplots. This is useful when plotting
            images.
        **kwargs: Keyword arguments passed to
            :func:`matplotlib.pyplot.figure`.
    """

    def __init__(self, *args, columns=2, set_aspect=True, **kwargs):
        #
        rows = ceil(len(args) / columns)
        self.fig = plt.figure(**self.__fig_defaults(kwargs))
        self.axs = []
        #
        for i, pl in enumerate(args):
            pl.ax = self.fig.add_subplot(
                rows, columns, i + 1, autoscale_on=True
            )
            self.axs.append(pl.ax)
            pl.show()
        #
        if set_aspect:
            for ax in self.axs:
                ax.set_aspect("equal", adjustable="box")

    def __fig_defaults(self, fig_kwargs):
        #
        fig_kwargs = dict(fig_kwargs)
        #
        fig_kwargs.setdefault("layout", "constrained")
        fig_kwargs.setdefault("figsize", (4, 4))
        fig_kwargs.setdefault("facecolor", "black")
        fig_kwargs.setdefault("dpi", 200)
        #
        return fig_kwargs
