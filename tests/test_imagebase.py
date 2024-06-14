"""tests for astropath.imagebase"""


class TestImageBase:
    """test the refs classes"""

    def test_imagebase_init(self, astrosample):
        """test imagebase via astrosample init"""
        assert astrosample.database == "wsi01"

    def test_astrosample_load_image(self, astrosample):
        """test astrodb obj"""
        #
        # load image
        #
        astrosample.load_image()
        assert astrosample.images["sampleid_1_image_4"].shape == (
            8,
            1536,
            1792,
        )
        astrosample.compute_rgb()
        assert astrosample.images["sampleid_1_image_4"].shape == (3, 1536, 1792)
        # check if we can lower the resolution
        astrosample.resolution = 3
        astrosample.load_image()
        assert astrosample.images["sampleid_1_image_3"].shape == (8, 768, 1024)
        astrosample.compute_rgb()
        assert astrosample.images["sampleid_1_image_3"].shape == (3, 768, 1024)
        # check if we can increase resolution
        #
        # change sampleid
        #
        astrosample.sampleid = 58
        astrosample.resolution = 4
        astrosample.load_image()
        assert astrosample.images["sampleid_58_image_4"].shape == (
            8,
            1280,
            1280,
        )
        astrosample.compute_rgb()
        assert astrosample.images["sampleid_58_image_4"].shape == (
            3,
            1280,
            1280,
        )
        #
        # change pixel bounds and resolution
        #
        astrosample.resolution = 5
        astrosample.load_image(
            x=(16384, 19000), y=(15000, 37000), coords_type="pixels"
        )
        assert astrosample.images["sampleid_58_image_5"].shape == (
            8,
            1376,
            164,
        )
        #
        # change pixel bounds and resolution
        #
        astrosample.resolution = 6
        astrosample.load_image(
            x=(16384, 19000), y=(15000, 37000), coords_type="pixels"
        )
        assert astrosample.images["sampleid_58_image_6"].shape == (
            8,
            2750,
            327,
        )
        #
        # single tile
        #
        astrosample.load_image(x=8, y=8)
        assert astrosample.images["sampleid_58_image_6"].shape == (8, 256, 256)

    def test_astrosample_imload_wsi03(self, astrosample):
        """test sample obj image creation for wsi03

        wsi03 is different b/c we are piloting the
        IHC image layers. check that we can extract the image
        and change resolution levels appropriately.
        """
        astrosample.database = "wsi03"
        astrosample.sampleid = 201
        astrosample.load_image()
        assert astrosample.images["sampleid_201_image_4"].shape == (
            8,
            1024,
            1280,
        )
        astrosample.compute_rgb()
        assert astrosample.images["sampleid_201_rgb_4"].shape == (3, 1024, 1280)
