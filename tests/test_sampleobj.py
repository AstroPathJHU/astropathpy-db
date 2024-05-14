"""tests for sampleobj"""


class TestSampleObj:
    """test the refs classes"""

    def test_sampleobj_init(self, sampleobj):
        """test sample obj"""
        s = sampleobj
        # check if built correctly
        assert s.sampleid == 1
        # check if i can change the sampleid
        s.sampleid = 2
        assert s.sampleid == 2
        # check if I can change the database
        s.database = "wsi01"
        assert s.database == "wsi01"

    def test_sampleobj_im(self, sampleobj):
        """test sample obj image creation"""
        s = sampleobj
        # check if image is loaded
        assert s.im.shape == (1536, 1792, 3)
        # check if we can lower the resolution
        s.resolution = 3
        assert s.im.shape == (768, 1024, 3)
        # check if we can increase resolution
        s.resolution = 5
        assert s.im.shape == (2816, 3072, 3)
        # check if image still loads after changing sampleid
        s.sampleid = 2
        assert s.im.shape == (3072, 3328, 3)

    def test_sampleobj_bb(self, sampleobj):
        """test sample obj bb"""
        s = sampleobj
        # check the bounding box methods load correctly
        bb = s.get_tile_bb()
        assert bb == (2, 8, 0, 5)
        assert list(s.bb.values()) == [16384, 73728, 0, 49152]
        # check that they work properly when resolution is lowered
        s.resolution = 3
        bb = s.get_tile_bb()
        assert bb == (1, 4, 0, 2)
        assert list(s.bb.values()) == [16384, 81920, 0, 49152]
        # check they work properly if the sampleid is changed
        s.sampleid = 2
        bb = s.get_tile_bb()
        assert bb == (0, 3, 0, 2)
        assert list(s.bb.values()) == [0, 65536, 0, 49152]

    def test_sampleobj_im_wsi03(self, sampleobj_wsi03):
        """test sample obj image creation for wsi03

        wsi03 is different b/c we are piloting the
        IHC image layers. check that we can extract the image
        and change resolution levels appropriately.
        """
        s = sampleobj_wsi03
        assert s.im.shape == (1024, 1280, 3)
        s.resolution = 3
        assert s.im.shape == (512, 768, 3)
        s.resolution = 5
        assert s.im.shape == (1792, 2304, 3)
