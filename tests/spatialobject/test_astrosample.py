"""tests for astrosample"""


def test_astrosample_init(astrosample):
    """
    Test astrosample init
    """
    assert astrosample.database == "wsi01"
    assert astrosample.sampleid == 1


def test_astrosample_orm_string(astrosample):
    """test astrosample ORM can be called"""
    test_stmt = astrosample.print_sql(
        astrosample.select("cellid", table_name="celltag").sampleid_filter(
            astrosample.sampleid
        ),
        as_string=True,
    )
    assert (
        "SELECT celltag.cellid \nFROM celltag \nWHERE sampleid = 1" == test_stmt
    )


def test_astrosample_load_image(astrosample):
    """test astrosample load image"""
    #
    # basic load method
    #
    astrosample.load_image()
    assert astrosample.images["sampleid_1_image_4"].shape == (
        8,
        1536,
        1792,
    )
    #
    # check if we can lower the resolution with the property
    #
    astrosample.resolution = 3
    astrosample.load_image()
    assert astrosample.images["sampleid_1_image_3"].shape == (8, 768, 1024)
    #
    # check if changing resolution can be done in the method
    #
    astrosample.load_image(resolution=4)
    assert astrosample.images["sampleid_1_image_4"].shape == (
        8,
        1536,
        1792,
    )
    assert astrosample.resolution.level == 4
    #
    # verify that the key is dropped
    #
    assert "sampleid_1_image_3" not in list(astrosample.images.keys())
    #
    # change sampleid and load
    #
    astrosample.sampleid = 58
    astrosample.load_image()
    assert astrosample.images["sampleid_58_image_4"].shape == (
        8,
        1280,
        1280,
    )
    # size and resolution in the method
    astrosample.load_image(
        resolution=5, x=(16384, 19000), y=(15000, 37000), coords_type="pixels"
    )
    assert astrosample.images["sampleid_58_image_5"].shape == (
        8,
        1376,
        164,
    )
    #
    # higher resolution in property and bounds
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

    # astrosample.compute_rgb()
    # assert astrosample.images["sampleid_1_rgb_4"].shape == (3, 1536, 1792)
    # astrosample.compute_rgb()
    # assert astrosample.images["sampleid_1_rgb_3"].shape == (3, 768, 1024)
    # astrosample.compute_rgb()
    # assert astrosample.images["sampleid_58_rgb_4"].shape == (
    #    3,
    #    1280,
    #    1280,
    # )


def test_astrosample_imload_wsi03(astrosample):
    """test image loading for wsi03

    wsi03 is different b/c we are piloting the
    IHC image layers. check that we can extract the image
    and change resolution levels appropriately.
    """
    astrosample.database = "wsi03"
    astrosample.sampleid = 201
    astrosample.load_image()
    assert astrosample.images["sampleid_201_image_4"].shape == (
        11,
        1024,
        1280,
    )
    # astrosample.compute_rgb()
    # assert astrosample.images["sampleid_201_rgb_4"].shape == (3, 1024, 1280)
