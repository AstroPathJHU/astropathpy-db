"""
tools for interacting with and retriving images from the database
"""

from typing import Optional
from typing import Union

import dask
import dask.dataframe as dd
import dask.array as da
import cv2
import numpy
import pandas
import xarray

from spatialdata.models import Image2DModel
from spatialdata.transformations.transformations import Identity

from ...shared.utils.resolution_mapping import BoundingBox
from ...shared._constants import IMGCONST
from ...shared._constants import DCONST
from ...shared._constants import SQLQCONST
from ...shared._constants import APDBTCONST
from ...shared._constants import DREF


class ImageBase(BoundingBox):
    """
    This class contains methods to query the database from the ``zoomC``
    for a database. It also includes methods to rebuild the image from
    tiles or convert the image from bytes.

    Class to set the image data from the database for a ``sampleid``.
    This class has two signficant properties; the image,``im``, and the
    image cube matrix, ``im_cube``, (i.e. the matrix: Layer x (Row x Col))
    for a ``sampleid``. We can set these properties using the ``set_*``
    methods below for either the entire image at the resolution (defined
    as ``level``) or for a provided region. To change the image bounding
    box use the ``set_*_region`` methods.

    If the image, image cube, or sampleid is changed the ``bb`` and the
    ``bb_px_offset`` are reset as well. This ensures that the bounding box
    referencing is always accurate.
    """

    def __get_bounds_sql_clause(
        self,
        coord_id: str,
        coord: Optional[Union[int, tuple]] = None,
        coords_type: Optional[str] = IMGCONST.TILES,
    ) -> str:
        """
        For a ``coord_id`` determine the tile filter clause to pass to sql.

        For the ``coord_id``, if the ``coord`` is a tuple will return an
        explicit between clause.

        EX:
            'and x >= 4 and x <=5'

        If the ``coord`` is an integer this will return an equal to clause.

        EX:
            'and x == 4'

        If the ``coords_type`` is set to 'pixels' it will convert to 'tiles'
        at the given level. The clause returned is always an 'AND' clause.

        Args:
            coord_id: Indicates the tile axis of interest. Should be
                either 'x' or 'y'.
            coord: Indicates either a range of tiles (as a tuple) or specific
                tile for the tile filter clause.
            coords_type: Indicates if the input coordinates are in 'tiles' or
                'pixels'.
        """
        if coord is None:
            return DCONST.EMPTY_STRING
        if isinstance(coord, tuple):
            if coords_type == IMGCONST.PIXELS:
                coord = self.pixel_to_tile(coord[0], coord[1])[0:2]
            return f"""{SQLQCONST.AND} {coord_id}
                    {SQLQCONST.GREATER_OR_EQUAL_TO} {coord[0]}
                {SQLQCONST.AND} {coord_id}
                    {SQLQCONST.LESS_OR_EQUAL_TO} {coord[1]}"""
        if coords_type == IMGCONST.PIXELS:
            coord = self.pixel_to_tile(coord[0], coord[1])[0]
        return f"{SQLQCONST.AND} {coord_id} {SQLQCONST.EQUAL_TO} {coord}"

    def query_image(
        self,
        x: Optional[Union[int, tuple]] = None,
        y: Optional[Union[int, tuple]] = None,
        coords_type: Optional[str] = IMGCONST.TILES,
        ztype: Optional[Union[str, int]] = DCONST.EMPTY_STRING,
        **_,
    ):
        """
        Gets the image hex values from a particular region from the database.

        The basic query for a single tile is:
            select ztype, x*256 x, y*256 y, img from ZoomC
            where sampleid in ({self.sampleid}) and ztype={ztype}
            and level={self.level} and x={x} and y={y}

        The basic query for multiple tiles is:
            select ztype, x*256 x, y*256 y, img from dbo.ZoomC
            where sampleid in ({self.sampleid})
            and level={self.level}
            and x >= {xmin_tile}
            and x <= {xmax_tile}
            and y >= {ymin_tile}
            and y <={ymax_tile}

        Args:
            x: Indicates either a range of tiles (as a tuple) or specific
                tile for the tile filter clause in the x dimension. If left
                empty, a filter on the x dimension will not be applied.
            y: Indicates either a range of tiles (as a tuple) or specific
                tile for the tile filter clause in the y dimension. If left
                empty, a filter on the y dimension will not be applied.
            coords_type: Indicates if the input coordinates are in 'tiles' or
                'pixels'.
            ztype: The component image layer from the image. If left empty,
                it will return all component layers.
        """
        x = self.__get_bounds_sql_clause(IMGCONST.APDB_X, x, coords_type)
        y = self.__get_bounds_sql_clause(IMGCONST.APDB_Y, y, coords_type)
        #
        if ztype != DCONST.EMPTY_STRING:
            ztype = f"""{SQLQCONST.AND} {IMGCONST.APDB_ZTYPE}
                {SQLQCONST.EQUAL_TO} {ztype}"""
        #
        sql = f"""
        {SQLQCONST.SELECT} {IMGCONST.APDB_ZTYPE},
            {IMGCONST.APDB_X}*{IMGCONST.N_PIXELS_IN_TILE} {IMGCONST.APDB_X},
            {IMGCONST.APDB_Y}*{IMGCONST.N_PIXELS_IN_TILE} {IMGCONST.APDB_Y},
            {IMGCONST.APDB_IMG}
        {SQLQCONST.FROM} {APDBTCONST.DBO}.{APDBTCONST.ZOOMC}
        {SQLQCONST.WHERE} {APDBTCONST.SAMPLEID} {SQLQCONST.IN} ({self.sampleid})
        {SQLQCONST.AND} {IMGCONST.APDB_LEVEL} {SQLQCONST.EQUAL_TO}
            {self.resolution.level}
        {x} {y} {ztype}
        """
        #
        return self.query(sql)

    @staticmethod
    def __hex_to_image(x: str, image_dtype=IMGCONST.DTYPE, **_):
        """
        Convert image hex string to an image.

        Arg:
            x: The hex string to convert to an image.

        """
        return cv2.imdecode(
            numpy.frombuffer(bytes.fromhex(x[2::]), dtype=image_dtype), -1
        )

    def __image_pandas_to_dask(
        self,
        data: pandas.DataFrame,
        npartitions: Optional[int] = DREF.DEFAULT_DASK_PARITIONS,
        **_,
    ):
        """
        Convert a pandas dataframe to dask and convert hex values to an image.

        After converting to dask, the method uses the
        :meth:`~.ImageBase.__hex_to_image` to convert the 'img' column
        to numpy arrays which are stored in a column named 'image_np'.

        Args:
            data: The image data frame to convert.
            npartitions: The number of partions to chunk to in the dask
                dataframe.
        """
        ddf = dd.from_pandas(data, npartitions=npartitions)
        ddf[IMGCONST.IMG_NP] = ddf[IMGCONST.APDB_IMG].apply(
            self.__hex_to_image,
            meta=(IMGCONST.APDB_IMG, DCONST.DASK_OBJECT_DTYPE),
        )
        return ddf

    def _get_pixel_min_from_query(self, ddf, coord_id):
        return (
            ddf[coord_id].min().compute() / IMGCONST.N_PIXELS_IN_TILE
        ) * self.resolution.tile_size

    def _get_pixel_max_from_query(self, ddf, coord_id):
        return (
            (ddf[coord_id].max().compute() / IMGCONST.N_PIXELS_IN_TILE) + 1
        ) * self.resolution.tile_size

    def _set_bb_from_image_query(self, ddf) -> None:
        """Set the bounding box from the image query dask dataframe"""
        self.bb = {
            IMGCONST.XMIN: self._get_pixel_min_from_query(ddf, IMGCONST.APDB_X),
            IMGCONST.XMAX: self._get_pixel_max_from_query(ddf, IMGCONST.APDB_X),
            IMGCONST.YMIN: self._get_pixel_min_from_query(ddf, IMGCONST.APDB_Y),
            IMGCONST.YMAX: self._get_pixel_max_from_query(ddf, IMGCONST.APDB_Y),
        }

    @staticmethod
    def __zero_center(ddf, coord_id: str):
        """
        Shift a column in a dask dataframe by the min to zero center it.

        Args:
            ddf: The dask dataframe output from
                :meth:`~.ImageBase.__image_pandas_to_dask`.
            coord_id: Indicates the tile axis of interest. Should be
                either 'x' or 'y'.
        """
        ddf[coord_id] = ddf[coord_id] - ddf[coord_id].min().compute()
        return ddf

    @staticmethod
    def __compute_maximums(ddf):
        """
        Compute the maximum 'x', 'y', and 'ztype' for the image ddf.

        Args:
            ddf: The dask dataframe output from
                :meth:`~.ImageBase.__image_pandas_to_dask`.
        """
        max_x = (
            ddf[IMGCONST.APDB_X].max().compute()
            + ddf.compute()[IMGCONST.IMG_NP][0].shape[1]
        )
        max_y = (
            ddf[IMGCONST.APDB_Y].max().compute()
            + ddf.compute()[IMGCONST.IMG_NP][0].shape[0]
        )
        max_z = ddf[IMGCONST.APDB_ZTYPE].max().compute()

        return max_x, max_y, max_z

    def __stitch_images_xarray(self, ddf):
        """
        Stitch images back together into xarray Dataset
        """
        ddf = self.__zero_center(ddf, IMGCONST.APDB_X)
        ddf = self.__zero_center(ddf, IMGCONST.APDB_Y)
        #
        max_x, max_y, max_z = self.__compute_maximums(ddf)
        #
        stitched_image = da.zeros(
            (max_z, max_y, max_x),
            dtype=numpy.uint8,
            chunks=DCONST.DASK_AUTOCHUNK,
        )

        for _, row in ddf.iterrows():
            x, y, z = (
                row[IMGCONST.APDB_X],
                row[IMGCONST.APDB_Y],
                row[IMGCONST.APDB_ZTYPE],
            )
            image = row[IMGCONST.IMG_NP]
            h, w = image.shape
            stitched_image[z - 1, y : y + h, x : x + w] = da.from_array(
                image, chunks=(h, w)
            )

        return xarray.DataArray(
            stitched_image, dims=IMGCONST.SPATIAL_IMAGE_DIMS
        )

    def load_image(self, *args, level=None, **kwargs):
        """
        Query an image from the database and return it as an xarray.

        Args:
            args: Positional arguments that will be passed to
                :meth:`~.ImageBase.query_image`.
            kwargs: Keyword arguments that will be passed to
                :meth:`~.ImageBase.query_image` and
                :meth:`~.ImageBase.__image_pandas_to_dask`
                (specifically ``npartitions``).
        """
        if level is not None:
            self.resolution = level
        dask.config.set(DCONST.DASK_CONVERT_STRING_FALSE)
        img = self.query_image(*args, **kwargs)
        ddf = self.__image_pandas_to_dask(img, **kwargs)
        self._set_bb_from_image_query(ddf)
        im = self.__stitch_images_xarray(ddf)
        return Image2DModel.parse(
            im, transformations={str(self.resolution.level): Identity()}
        )
