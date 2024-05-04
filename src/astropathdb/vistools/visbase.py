"""
basic class for graphing and visualizing things
"""

import matplotlib
import seaborn
import geopandas
import numpy


#
class VisBase:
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

    def __init__(self, **kwargs):
        #
        self.fig = None
        self.ax = None
        self.validate_args(**kwargs)
        self.parse_generic_args(**kwargs)
        self.parse_aesthetic_args(**kwargs)
        self.parse_fig_args(**kwargs)
        if (
            self.main_display_object == "image" or self.with_image
        ) and self.im is not None:
            self.show_image = True
        else:
            self.show_image = False

    @property
    def colors(self):
        """
        a general color pallete to use for plots
        """
        return self.__colors

    @colors.setter
    def colors(self, value):
        if isinstance(value, (str, tuple)):
            colors = value
        else:
            if self.random_color:
                colors = []
                for _ in range(value):
                    colors.append(numpy.random.random(3))
            else:
                colors = seaborn.color_palette("colorblind", value)
        self.__colors = colors

    @property
    def fig_title(self):
        """
        the image used for display
        """
        return self.__fig_title

    @fig_title.setter
    def fig_title(self, value):
        self.__fig_title = value

    @staticmethod
    def scale_bar(image_size, scale_in):
        """
        create / add a scale bar
        Args:
            image_size: the size of the image
            scale_in: the scale of the image
        """
        #
        width = 1 / 0.5 * scale_in
        height = round(image_size[1] * 0.0118)
        left = image_size[2] + round(0.050 * image_size[0])
        bottom = image_size[3] + round(0.050 * image_size[1])
        rect = matplotlib.patches.Rectangle(
            (left, bottom), width, height, facecolor="white"
        )
        scale_label_y = bottom + height + (0.0071 * image_size[1])
        scale_label_x = left
        #
        return rect, scale_label_x, scale_label_y

    @staticmethod
    def validate_args(**kwargs):
        """
        check that all input args are in the parameter set
        """
        generic_args = list(["fig", "ax", "im", "main_display_object"])
        aesthetic_args = list(
            ["colors", "n_colors", "alpha", "edgecolor", "random_color"]
        )
        fig_args = list(
            ["fig_title", "fig_width", "fig_height", "axis_off", "with_image"]
        )
        vis_args = generic_args + aesthetic_args + fig_args
        #
        input_args = list(kwargs.keys())
        #
        if not all(x in vis_args for x in input_args):
            print("bad args")

    def parse_generic_args(
        self, fig=None, ax=None, im=None, main_display_object="image", **_
    ):
        """
        parsing generic arguments
        """
        self.fig = fig
        self.ax = ax
        self.im = im
        self.main_display_object = main_display_object

    def parse_aesthetic_args(
        self,
        random_color=False,
        alpha=0.2,
        edgecolor="grey",
        colors=None,
        n_colors=1,
        **_,
    ):
        """
        parsing aesthetic arguments and determining the graph type
        """
        self.random_color = random_color
        self.alpha = alpha
        self.edgecolor = edgecolor
        if colors is None:
            self.colors = n_colors
        else:
            self.colors = colors

    def parse_fig_args(
        self,
        fig_title=None,
        fig_width=5,
        fig_height=5,
        axis_off=True,
        with_image=True,
        **_,
    ):
        """
        parsing fig arguments and determining the graph type
        """
        self.fig_title = fig_title
        self.fig_width = fig_width
        self.fig_height = fig_height
        self.axis_off = axis_off
        self.with_image = with_image

    def create_fig(self):
        """
        create a figure if it does not exist
        """
        if self.ax is None:
            self.fig = matplotlib.pyplot.figure(
                figsize=(self.fig_width, self.fig_height)
            )
            self.fig.set_facecolor("black")
            self.ax = matplotlib.pyplot.axes()

    def handle_axis(self):
        """
        handle some default axis settings
        """
        if self.fig_title is not None:
            self.ax.set_title(self.fig_title)
        #
        if self.axis_off:
            self.ax.axis("off")

    def flip_y_axis(self):
        """
        flip the y axis (useful for images to annos plotting)
        """
        self.ax.set_ylim(self.ax.get_ylim()[::-1])


class ShowImage(VisBase):
    """
    class to hold image visualization methods
    """

    def __init__(self, **kwargs):
        keys = kwargs.keys()
        if "main_display_object" in list(keys):
            super().__init__(**kwargs)
        else:
            super().__init__(main_display_object="image", **kwargs)
        #
        self.create_fig()
        if self.show_image:
            self.ax.imshow(self.im)
        #
        # if image is designated as main graphical display
        #
        if self.main_display_object == "image":
            self.handle_axis()
        #


class ShowSamMask(ShowImage):
    """
    From SAM model github
    https://github.com/facebookresearch/segment-anything/blob/main/notebooks/predictor_example.ipynb
    """

    def __init__(self, masks, **kwargs):
        super().__init__(main_display_object="masks", **kwargs)
        #
        m_cnt = 0
        if len(self.colors) != len(masks):
            self.colors = len(masks)
        #
        for m in masks:
            mask = m.cpu().numpy()
            h, w = mask.shape[-2:]
            c = numpy.concatenate(
                [self.colors[m_cnt], numpy.array([0.6])], axis=0
            )
            mask_image = mask.reshape(h, w, 1) * c.reshape((1, 1, -1))
            self.ax.imshow(mask_image)
            m_cnt += 1
        #
        self.handle_axis()
        #


class ShowGeoms(ShowImage):
    """
    Show a geometery on a provided axis.
    """

    def __init__(self, geoms, **kwargs):
        #
        super().__init__(main_display_object="geoms", **kwargs)
        #
        if len(self.colors) != len(geoms):
            self.colors = len(geoms)
        #
        c_count = 0
        for g in geoms.geometry:
            p = geopandas.GeoSeries(g)
            p.plot(
                ax=self.ax,
                edgecolor=self.edgecolor,
                color=self.colors[c_count],
                alpha=self.alpha,
            )
            c_count += 1
        #
        self.handle_axis()
        #


class ShowAnnos(ShowImage):
    """
    Method to show annotations on an axis with some built in defaults.
    """

    def __init__(self, annos, **kwargs):
        #
        super().__init__(main_display_object="annos", **kwargs)
        #
        if len(self.colors) != len(annos):
            self.colors = len(annos)
            self.edgecolor = self.colors
        #
        annos.plot(
            ax=self.ax,
            edgecolor=self.edgecolor,
            color=self.colors,
            alpha=self.alpha,
        )
        #
        self.handle_axis()
        #


class ShowSpatialHeatmap(ShowImage):
    """
    show spatial heatmap over an image
    """

    def __init__(self, X, Y, N, **kwargs):
        #
        super().__init__(main_display_object="heatmap", **kwargs)
        #
        self.ax.pcolormesh(Y, X, N, cmap="magma", shading="gouraud")
        self.ax.set_ylim(self.ax.get_ylim()[::-1])
        self.handle_axis()
        #


class ShowRegionMaps(ShowImage):
    """
    show spatial heatmap over an image
    """

    def __init__(self, X, Y, N, **kwargs):
        #
        super().__init__(main_display_object="heatmap", **kwargs)
        #
        self.ax.pcolormesh(Y, X, N, cmap="magma", shading="gouraud")
        self.ax.set_ylim(self.ax.get_ylim()[::-1])
        self.handle_axis()
        #
