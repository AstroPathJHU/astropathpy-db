"""tests for astropath.imagebase"""


class TestImageBase:
    """test the refs classes"""

    def test_imagebase_init(self, astrosample):
        """test imagebase via astrosample init"""
        assert astrosample.database == "wsi01"

    def test_astrosample_load_db(self, astrosample):
        """test astrodb obj"""
        astrosample.load_db_session()
        #
        # load image
        #
        astrosample.load_image()
        assert astrosample.images["sampleid_1_images_4"].shape == (
            8,
            1536,
            1792,
        )
        # check if we can lower the resolution
        astrosample.resolution = 3
        astrosample.load_image()
        assert astrosample.images["sampleid_1_images_3"].shape == (8, 768, 1024)
        # check if we can increase resolution
        #
        # change sampleid
        #
        astrosample.sampleid = 58
        astrosample.resolution = 4
        astrosample.load_image()
        assert astrosample.images["sampleid_58_images_4"].shape == (
            8,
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
        assert astrosample.images["sampleid_58_images_5"].shape == (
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
        assert astrosample.images["sampleid_58_images_6"].shape == (
            8,
            2750,
            327,
        )
        #
        # single tile
        #
        astrosample.load_image(x=8, y=8)
        assert astrosample.images["sampleid_58_images_6"].shape == (8, 256, 256)
