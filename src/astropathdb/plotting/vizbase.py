"""
basic class for graphing and visualizing things
"""

from collections.abc import Mapping
from types import MappingProxyType
from typing import Any
from typing import Optional

import matplotlib
import matplotlib.pyplot as plt
import geopandas
import pandas
import spatialdata
import xarray

from ..spatialobject.spatialsample import AstroSample

plt.style.use("astropathdb.style")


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
        axes_visible=False,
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
        self.ax = ax
        self.__axes_visible = axes_visible
        self.__create_fig(**kwargs)
        #

    def __fig_defaults(self, fig_kwargs):
        #
        fig_kwargs = dict(fig_kwargs)
        #
        # if "facecolor" not in fig_kwargs:
        #    fig_kwargs["facecolor"] = "black"
        #
        if "figsize" not in fig_kwargs:
            fig_kwargs["figsize"] = [5, 4]
        #
        self.fig_kwargs = fig_kwargs

    def __create_fig(self, **kwargs):
        """
        create a figure if it does not exist
        """
        if self.ax is None:
            self.fig = plt.figure(**self.fig_kwargs)
            self.ax = plt.axes(**kwargs)
        else:
            self.ax.set(**kwargs)
        #
        if not self.__axes_visible:
            self.ax.axis("off")

    def add_arial(self):
        """
        add arial font to sys fonts
        """
        font_files = matplotlib.font_manager.findSystemFonts(
            fontpaths=None, fontext="ttf"
        )
        #
        prop = None
        #
        for font_file in font_files:
            if "arial.ttf" in font_file:
                matplotlib.font_manager.fontManager.addfont(font_file)
                prop = matplotlib.font_manager.FontProperties(fname=font_file)
        #
        if prop is None:
            print("warning no arial font in fonts")


class ShowImg(VizBase):  # pylint: disable=too-few-public-methods
    """
    class to hold image visualization methods
    """

    def __init__(
        self,
        *args,
        contrast=None,
        scaling=None,
        imvisible=True,
        imshow_kwargs: Mapping[str, Any] = MappingProxyType({}),
        **kwargs,
    ):
        #
        super().__init__(*args, **kwargs)
        #
        if len(self.spatial.sample_rgb_keys) == 0:
            if contrast is None:
                contrast = 3
            if scaling is None:
                scaling = 50
            self.spatial.compute_rgb(contrast=contrast, scaling=scaling)
        #
        if len(self.spatial.sample_rgb_keys) == 1:
            self.img = self.spatial.images[self.spatial.sample_rgb_keys[0]]
            self.coordinate_system = self.spatial.sample_rgb_keys[0][-1]
        else:
            self.img = None
            return  # need to add error message
        #
        if imvisible:
            #
            xarray.plot.imshow(
                self.img, ax=self.ax, **self.__imshow_defaults(imshow_kwargs)
            )
            #

    def __imshow_defaults(self, imshow_kwargs):
        #
        imshow_kwargs = dict(imshow_kwargs)
        #
        if "yincrease" not in imshow_kwargs:
            imshow_kwargs["yincrease"] = False
        #
        return imshow_kwargs


class ShowAnno(ShowImg):
    """
    class to hold image visualization methods
    """

    def __init__(
        self,
        *args,
        annotation_id: Optional[str] = None,
        anno=None,
        annos_kwargs: Mapping[str, Any] = MappingProxyType({}),
        **kwargs,
    ):
        #
        super().__init__(*args, **kwargs)
        #
        annos_kwargs = self.__annos_defaults(annos_kwargs)
        #
        if anno is None and annotation_id is not None:
            #
            anno = self._clip_geom(anno)
            anno = self.apply_transform(self.spatial.shapes[annotation_id])
            #
        elif anno is None and len(self.spatial.sample_shape_keys) > 0:
            #
            annos = []
            anno_id = "global"
            #
            for anno_id in self.spatial.sample_shape_keys:
                annos.append(self.spatial.shapes[anno_id])
            #
            transform = spatialdata.transformations.get_transformation(
                self.spatial.shapes[anno_id], get_all=True
            )[self.coordinate_system]
            #
            anno = self._clip_geom(pandas.concat(annos), transform)
            anno = self.apply_transform(anno, transform)
        #
        if anno is None:
            return  # need to add error message
        anno.plot(ax=self.ax, **annos_kwargs)

    def __annos_defaults(self, annos_kwargs):
        #
        annos_kwargs = dict(annos_kwargs)
        #
        if "alpha" not in annos_kwargs:
            annos_kwargs["alpha"] = 0.4
        #
        if "color" not in annos_kwargs:
            annos_kwargs["color"] = [
                p["color"] for p in plt.rcParams["axes.prop_cycle"]
            ]
        #
        if "edgecolor" not in annos_kwargs:
            annos_kwargs["edgecolor"] = annos_kwargs["color"]
        #
        return annos_kwargs

    def apply_transform(self, anno, transform=None):
        """
        Apply the transformation in self.coordinate_system to the anno.
        """
        if transform is None:
            transform = spatialdata.transformations.get_transformation(
                anno, get_all=True
            )[self.coordinate_system]
        aff = transform.to_affine_matrix(
            input_axes=("x", "y"), output_axes=("x", "y")
        )
        return anno.affine_transform(
            [aff[0, 0], aff[0, 1], aff[1, 0], aff[1, 1], aff[0, 2], aff[1, 2]]
        )

    def _clip_geom(self, anno, transform=None):
        #
        if self.img is None:
            return anno
        #
        if transform is None:
            transform = spatialdata.transformations.get_transformation(
                anno, get_all=True
            )[self.coordinate_system]
        #
        aff = transform.to_affine_matrix(
            input_axes=("x", "y"), output_axes=("x", "y")
        )

        #
        _, y, x = self.img.shape
        #
        return geopandas.clip(
            anno,
            (
                -aff[0, 2],
                -aff[1, 2],
                -aff[0, 2] + (x * aff[0, 0]),
                -aff[1, 2] + (y * aff[1, 1]),
            ),
        )
