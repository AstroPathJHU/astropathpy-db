"""utility methods for astrosample"""

import math
from typing import Optional, Union
import re

from anndata import AnnData
import dask.array as da
from pandas import DataFrame, concat, CategoricalDtype
from pandas.api.types import is_string_dtype
from spatialdata import SpatialData
from spatialdata.models import ShapesModel, Image2DModel, TableModel
from spatialdata.transformations import get_transformation
from spatialdata.transformations.transformations import Identity
import xarray

from ..shared._constants import (
    DCONST,
    APDCONST,
    IMGCONST,
    APDBTCONST,
)


class AstroSampleHandler:
    """
    Build a spatial sample object.
    """

    def __init__(self, sdata: SpatialData, astrodb=None, sampleid=None):
        self.sdata = sdata
        self.astrodb = astrodb
        self.sampleid = sampleid

    def lookup_element(
        self,
        element,
        label: Optional[str] = "",
        sampleid: Optional[Union[str, int]] = None,
    ) -> list:
        """
        Lookup an ``element`` for a ``sampleid`` with a ``label``.

        :class:`.AstroSample` labels the elements by prefixing with
        "sampleid\\_\\ :attr:`.AstroSample.sampleid`\\_<element_identifier>".
        We can then lookup sample specific elements with this method.
        Below are examples of different elements with this label format.

        Default Images Labels:
            - "sampleid\\_\\ :attr:`.AstroSample.sampleid`\\_image"
            - EX: "sampleid_1_image"

        Default Annotations Labels:
            - "sampleid\\_\\ :attr:`.AstroSample.sampleid`\\_\\annotations"
            - EX: "sampleid_1_annotations"

        Default Cells Labels:
            - "sampleid\\_\\ :attr:`.AstroSample.sampleid`\\_\\cell_geoms"
            - "sampleid\\_\\ :attr:`.AstroSample.sampleid`\\_\\cell_points"
            - "sampleid\\_\\ :attr:`.AstroSample.sampleid`\\_\\cell_geoms"

        .. note::

            Spaces in annotation names from the database are replaced with
            "-".

        Args:
            element: The spatial data element to perform the lookup on
                (EX: 'images', 'shapes', 'tables').
            label: A specific :class:`.AstroSample` label (EX: "_images_",
                "_rgb_", "_cell_geoms", "_annotations", ...).
            sampleid: By default, the lookup is performed using the
                current :attr:`~.AstroSample.sampleid`, passing a
                sampleid will lookup keys for that sample instead.

        .. seealso::

            The label schema is used by
            :meth:`~.AstroSample.load_astrosample_data`.

        Returns:
            A list of all matching keys.
        """
        if sampleid is None:
            sampleid = self.sampleid
        searchable = re.compile(
            APDCONST.LABEL_SPACER.join(
                (APDCONST.SAMPLE_LABEL, str(sampleid), label)
            )
        ).match
        return list(filter(searchable, list(element.keys())))

    def add_astro_image(self, image, label, dims=None, transformations=None):
        """
        Add an image with specified coordinate systems.

        This is useful for adding altered images to the object.
        """
        if dims is None:
            if not isinstance(image, xarray.DataArray):
                dims = IMGCONST.SPATIAL_IMAGE_DIMS
        #
        if transformations is None:
            transformations = {DCONST.SPATIALDATA_SCALE0: Identity()}
        #
        self.sdata.images[label] = Image2DModel.parse(
            image, dims=dims, transformations=transformations
        )
        #

    def add_astro_shape(
        self,
        shape,
        label,
        transformations=None,
        append: bool = False,
        **kwargs,
    ):
        """
        Add shapes with the current image coordinate systems.

        Runs :meth:`spatialdata.models.ShapesModel.parse` and assigns
        the shape to the :class:`~spatialdata.SpatialData`, then adds the
        coordinate systems for the current :attr:`~.AstroSample.sampleid`.

        Args:
            shape: The geometry data to parse (see
                :meth:`spatialdata.models.ShapesModel.parse` for details
                on input).
            label: The label to use for the geometry in the
                :class:`~spatialdata.SpatialData`.
            with_coordinate_systems: Logical for whether or not to add the
                coordinate transformations that exist for the current
                :attr:`~.AstroSample.sampleid`. Note that this option may be
                removed due to redundancy with the direct assignment
                implmentation from :class:`~spatialdata.SpatialData`.
            **kwargs: Keyword arguments passed to
                :meth:`spatialdata.models.ShapesModel.parse`.
        """
        if transformations is None:
            transformations = {DCONST.SPATIALDATA_SCALE0: Identity()}
        if "cellid" in shape.columns:
            shape["cellid"] = shape["cellid"].astype(str)
        if append:
            anno = self.sdata.shapes[label].copy()
            del self.sdata.shapes[label]
            self.sdata.shapes[label] = ShapesModel.parse(
                concat([anno, shape]).reset_index(drop=True),
                transformations=transformations,
                **kwargs,
            )
        else:
            self.sdata.shapes[label] = ShapesModel.parse(
                shape, transformations=transformations, **kwargs
            )

    def __get_spatial_keys_from_dataframe(
        self,
        data: DataFrame,
        region_id: Optional[str] = APDBTCONST.SAMPLEID,
        instance_id: Optional[str] = APDBTCONST.CELLID,
        label: Optional[str] = None,
    ):
        """
        Convert columns to correct types and find distinct regions.

        Args:
            data: A dataframe to get the keys from
            region_id: The region key column (Defaults to "sampleid").
            instance_id: The instance key column (Defaults to "cellid").

        Returns:
            tuple: Updated dataframe and unique regions
        """
        for spatial_ids in (region_id, instance_id):
            if not is_string_dtype(data[spatial_ids]):
                data[spatial_ids] = data[spatial_ids].astype(str)
        data[region_id] = data[region_id].astype("category")
        if "ptype" in data.columns and not isinstance(
            data["ptype"], CategoricalDtype
        ):
            data["ptype"] = data["ptype"].astype(int)
            data["ptype"] = data["ptype"].astype("category")
        # region_keys
        regions = list(data[region_id].unique())
        #
        if len(regions) == 1 and label is None:
            #
            label = APDCONST.LABEL_SPACER.join(
                (APDCONST.SAMPLE_LABEL, regions[0], APDCONST.CELLS_TABLE)
            )
        #
        return data, regions, label

    def add_table_from_dataframe(
        self,
        cells,
        region_id: Optional[str] = APDBTCONST.SAMPLEID,
        instance_id: Optional[str] = APDBTCONST.CELLID,
        coordinate_ids: Optional[list[str]] = None,
        expression_ids: Optional[list[str]] = None,
        label: Optional[str] = None,
    ):
        """
        Add a :class:`~pandas.DataFrame` to the tables element.

        The input is converted to a :class:`~anndata.AnnData` which
        is subsequently added to the :class:`~spatialdata.SpatialData`
        :attr:`~spatialdata.SpatialData.tables` with
        :meth:`spatialdata.models.TableModel.parse`, setting the region
        key to the ``region_id`` (Defaults to "sampleid").

        Args:
            cells: A :class:`~pandas.DataFrame` to add to the class instance.
            region_id: The column from the database table to use for the
                :attr:`~spatialdata.models.TableModel.REGION_KEY` (Defaults to
                'sampleid').
            instance_id: The column database table to use for the
                :attr:`~spatialdata.models.TableModel.INSTANCE_KEY` (Defaults
                to 'cellid').
            coordinate_ids: A list of coordinate columns to use
                (Defaults to 'px', 'py').
            expression_ids: A list of expression columns to use in the
                :class:`~anndata.AnnData` (Defaults to all expression columns
                in :ref:`celltag_schema`).
            label: The label for the element which will be appended according
                to :meth:`~.AstroSampleHandler.lookup_element`
                (Defaults to "mIF").
        """
        #
        cells.columns = map(str.lower, cells.columns)
        cells, regions, label = self.__get_spatial_keys_from_dataframe(
            cells, region_id, instance_id, label
        )
        #
        if expression_ids is None:
            expression_ids = self.astrodb.cellmeta.expression_columns
        if coordinate_ids is None:
            coordinate_ids = APDBTCONST.CELL_POSITIONS
        #
        # add table
        #
        self.sdata.tables[label] = TableModel.parse(
            AnnData(
                X=cells[expression_ids].to_numpy(),
                obs=cells.drop(
                    columns=expression_ids + coordinate_ids
                ).set_index(instance_id, drop=False),
                var=DataFrame(index=expression_ids),
                obsm={DCONST.SPATIAL_UNS_KEY: cells[coordinate_ids].to_numpy()},
            ),
            instance_key=instance_id,
            region=regions,
            region_key=region_id,
        )


class AstroImageHandler:
    """
    Handle the image when needed
    """

    @staticmethod
    def get_level_from_extent(extent: float) -> int:
        """
        Get the best resolution given an image size.
        """
        level = 0
        for level in range(1, 10):
            #
            if pow(2, 17 - (level + 1)) <= extent <= pow(2, 17 - level):
                break
        level = 9 - level
        return level

    def level_from_bb_and_axes(
        self,
        bb_x: Union[tuple[int], list[int]],
        bb_y: Union[tuple[int], list[int]],
        h: Optional[int] = 3,
        w: Optional[int] = 3,
        dpi: Optional[int] = 300,
    ) -> int:
        """
        Get the best resolution provided a bounding box and viewport size

        The viewport size is found by the hxw and dpi.
        """
        # best size = 1024x1024
        tile_size = 256
        viewport_tiles = 4
        # default size of the output image
        px_size = viewport_tiles * tile_size
        output_size_tiles = (
            viewport_tiles / (px_size / (h * dpi)),
            viewport_tiles / (px_size / (w * dpi)),
        )
        #
        expected_y_tile_size = (bb_y[1] - bb_y[0]) / output_size_tiles[0]
        expected_x_tile_size = (bb_x[1] - bb_x[0]) / output_size_tiles[1]
        #
        return min(
            self.get_level_from_extent(expected_x_tile_size),
            self.get_level_from_extent(expected_y_tile_size),
            8,
        )

    def crop_image(
        self,
        sdata,
        element_id,
        bb: Union[tuple[int], list[int]] = None,
        scale: Optional[int] = None,
        default_coordinate_system: Optional[str] = "scale0",
        **kwargs,
    ):
        """
        Crop an image from a :class:`~spatialdata.SpatialData` dask image.

        Args:
            sdata: :class:`~spatialdata.SpatialData` object
            element_id: name of element in sdata to crop
            bb: The bounding box to get (xmin, ymin, xmax, ymax).
                Defaults to None to get the whole image.
            scale: Specify a scale to use. Defaults to None and auto generates
                the best scale to use based on viewport size and optimal image
                size of 1024x1024.
            h: The height of the view port (defaults to 3)
            w: The width of the view port (defaults to 3)
            dpi: The dpi of the view port (defaults to 300)
            default_coordinate_system: Base coordinate system for coordinates.
                Defaults to "scale0".

        Returns:
            A tuple of the image and transformation to global coordate system

        """
        img = sdata[element_id]
        if bb is None:
            bb_x = [0, img[default_coordinate_system].dims["x"]]
            bb_y = [0, img[default_coordinate_system].dims["y"]]
        else:
            bb_x = [bb[0], bb[2]]
            bb_y = [bb[1], bb[3]]
        if scale is None:
            scale = self.level_from_bb_and_axes(bb_x, bb_y, **kwargs)
        if isinstance(scale, int):
            scale = f"scale{scale}"
        scaled_img = img[scale]["image"]
        transform = get_transformation(scaled_img, get_all=True)[
            default_coordinate_system
        ]
        return (
            scaled_img[
                :,
                math.floor(bb_y[0] / transform.scale[0]) : math.ceil(
                    bb_y[1] / transform.scale[0]
                ),
                math.floor(bb_x[0] / transform.scale[0]) : math.ceil(
                    bb_x[1] / transform.scale[0]
                ),
            ],
            transform,
        )

    def color_transformation(
        self, image, cmap, ctransform="linear", ctransform_kwargs=None
    ):
        """
        Perform a color transformation on an image

        Args:
            image:
            cmap:
            ctransform: Defaults to "linear".
            ctransform_kwargs: Defaults to {}.

        Raises:
            ValueError:

        Returns:

        """
        #
        colvector = image.stack(spatial=["y", "x"]).transpose("spatial", "c")
        max_vals = colvector.max(dim="spatial")
        #
        if ctransform == "asinh":
            #
            if ctransform_kwargs is None:
                ctransform_kwargs = {}
            ctransform = dict(ctransform)
            ctransform_kwargs.setdefault("scaling", 150)
            ctransform_kwargs.setdefault("contrast", 1)
            ctransform_kwargs.setdefault("epslion", 1e-6)
            #
            rgb_vec = (
                float(ctransform_kwargs["scaling"])
                * da.arcsinh(
                    float(ctransform_kwargs["contrast"])
                    * colvector
                    / (max_vals + ctransform_kwargs["epslion"])
                ).compute()
            )
        elif ctransform == "linear":
            rgb_vec = colvector.compute()
        else:
            raise ValueError(ctransform)
        #
        if image.shape[0] < cmap.shape[1]:
            raise ValueError("cmap not valid")
        rgb_vec = da.dot(
            rgb_vec.data,
            cmap[: image.shape[0]],
        )
        rgb_vec = da.clip(rgb_vec, 0, 255).astype("uint8")
        #
        return rgb_vec.reshape(image.shape[1], image.shape[2], 3)


def add_astro_shape(sdata, **kwargs):
    """
    Add shapes with the current image coordinate systems.

    Runs :meth:`spatialdata.models.ShapesModel.parse` and assigns
    the shape to the :class:`~spatialdata.SpatialData`, then adds the
    coordinate systems for the current :attr:`~.AstroSample.sampleid`.

    .. seealso::
        :meth:`.AstroSampleHandler.add_astro_shape`
    """
    AstroSampleHandler(sdata=sdata).add_astro_shape(**kwargs)


def add_table_from_dataframe(sdata, astrodb, **kwargs):
    """
    Add a :class:`~pandas.DataFrame` to the tables element.

    The input is converted to a :class:`~anndata.AnnData` which
    is subsequently added to the :class:`~spatialdata.SpatialData`
    :attr:`~spatialdata.SpatialData.tables` with
    :meth:`spatialdata.models.TableModel.parse`, setting the region
    key to the ``region_id`` (Defaults to "sampleid").

    .. seealso::
        :meth:`.AstroSampleHandler.add_table_from_dataframe`
    """
    AstroSampleHandler(sdata=sdata, astrodb=astrodb).add_table_from_dataframe(
        **kwargs
    )


def crop_astro_image(*args, **kwargs):
    """
    Crop an image from a :class:`~spatialdata.SpatialData` dask image.

    Args:
        sdata: :class:`~spatialdata.SpatialData` object
        element_id: name of element in sdata to crop
        bb: The bounding box to get (xmin, ymin, xmax, ymax).
            Defaults to None to get the whole image.
        scale: Specify a scale to use. Defaults to None and auto generates the
            best scale to use based on viewport size and optimal image size
            of 1024x1024.
        h: The height of the view port (defaults to 3)
        w: The width of the view port (defaults to 3)
        dpi: The dpi of the view port (defaults to 300)
        default_coordinate_system: Base coordinate system for coordinates.
            Defaults to "scale0".

    Returns:
        A Dask array of the image

    .. seealso::

        :meth:`.AstroImageHandler.crop_image`
        :meth:`.AstroImageHandler.color_transformation`
    """
    _cropped_img, _ = AstroImageHandler().crop_image(*args, **kwargs)
    #
    return _cropped_img


def color_transformation(*args, **kwargs):
    """
    Apply color transfomations on :class:`~spatialdata.SpatialData` dask image.

    Args:
        image: A dask image to perform color transformation on
        cmap: A color map c x 3, where len(c) is greater than or equal to
            number of channels in the image.
        ctransform: Defaults to "linear". Can also use 'sinh'.
        ctransform_kwargs: Defaults to {}. For 'sinh', allows 'scaling' (150),
            'contrast' (1), and 'epsilon'(1e-6) inputs.

    Returns:
        A Dask array of the rgb image, use `img.compute()` to compute

    .. seealso::

        :meth:`.AstroImageHandler.crop_image`
        :meth:`.AstroImageHandler.color_transformation`
    """
    return AstroImageHandler().color_transformation(*args, **kwargs)
