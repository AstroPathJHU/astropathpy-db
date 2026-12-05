"""Tests for the sample query utilities."""

import numpy as np
import pandas as pd
import pytest
from spatialdata.transformations import get_transformation

from astropathdb.db_io._sample_utils import SampleBaseImage
from astropathdb.logging.exceptions import SampleImageNotFoundError


class TestSampleBaseImage:
    """A sample's image pyramid, read lazily from the database's zoomc tiles."""

    def test_levels_keep_each_axis_when_slide_not_square(self, zoomc):
        """Each level spans the sample's own tile rows and columns; scale0 holds the tiles."""
        mosaic = np.random.default_rng(0).integers(1, 256, size=(2, 356, 1064), dtype=np.uint8)
        zoomc.store("apmifwsi001_DR2", 19, {1: mosaic[0], 2: mosaic[1]})
        #
        tree = SampleBaseImage(zoomc.astrodb, 19).build_multiscale_datatree_image()
        #
        shapes = [tree[f"scale{k}"]["image"].shape[1:] for k in (0, 1, 9)]
        assert shapes == [(512, 1280), (256, 640), (1, 3)]
        np.testing.assert_array_equal(tree["scale0"]["image"][:, :356, :1064].values, mosaic)
        transform = get_transformation(tree["scale9"]["image"])
        affine = transform.to_affine_matrix(("x", "y"), ("x", "y"))
        np.testing.assert_array_equal(affine, np.diag([512.0, 512.0, 1.0]))

    @pytest.mark.parametrize("from_db", [True, False], ids=["queried", "given"])
    @pytest.mark.parametrize(
        "ztypes", [[3, 1, 2], [1, 2, 3], [2, 3, 1]], ids=["shuffled", "ascending", "rotated"]
    )
    def test_channels_in_ztype_order_when_layers_unordered(self, zoomc, ztypes, from_db):
        """The channels are the ztype layers in ascending order, however they are sent."""
        layers = {z: np.full((4, 4), 10 * z, np.uint8) for z in ztypes}
        zoomc.store("apmifwsi001_DR2", 19, layers)
        maxima = pd.DataFrame({"max_x": [0], "max_y": [0]})
        tile_dims = [maxima, pd.DataFrame({"ztype": ztypes})]
        #
        image = SampleBaseImage(zoomc.astrodb, 19)
        tree = image.build_multiscale_datatree_image(None if from_db else tile_dims)
        #
        assert tree["scale0"]["image"].values[:, 0, 0].tolist() == [10, 20, 30]

    def test_read_uses_given_database_when_database_named(self, zoomc):
        """A named database is read in its registered spelling, by name and as the context."""
        zoomc.store("wsi03", 201, {1: np.full((4, 4), 7, np.uint8)})
        #
        image = SampleBaseImage(zoomc.astrodb, 201, database="WSI03")
        tree = image.build_multiscale_datatree_image()
        #
        assert tree["scale0"]["image"].values[:, 0, 0].tolist() == [7]

    def test_dims_raise_when_sample_has_no_tiles(self, zoomc):
        """A sample without image tiles raises before any image is built."""
        with pytest.raises(SampleImageNotFoundError, match="no image tiles"):
            SampleBaseImage(zoomc.astrodb, 19).build_multiscale_datatree_image()

    def test_coarsest_levels_align_when_read_from_database(self, astrodb_apmifwsi001_dr2):
        """Real tiles decode to uint8 layers, and scale9 is scale8 halved at the same origin."""
        tree = SampleBaseImage(astrodb_apmifwsi001_dr2, 19).build_multiscale_datatree_image()
        scale8 = tree["scale8"]["image"].values
        scale9 = tree["scale9"]["image"].values
        #
        assert (scale8.shape, scale9.shape) == ((8, 130, 151), (8, 65, 76))
        assert scale9.dtype == np.uint8
        assert scale9[:, :, 75].any()
        #
        # the database resamples each level itself, so the 2x2 means of scale8 match scale9
        # to 0.57 gray levels on average; a one-pixel offset between the levels gives 3.6
        halved = scale8[:, :130, :150].reshape(8, 65, 2, 75, 2).mean(axis=(2, 4))
        assert np.abs(scale9[:, :, :75] - halved).mean() < 1.0
