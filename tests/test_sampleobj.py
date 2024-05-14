"""tests for sampleobj"""


class TestSampleObj:
    """test the refs classes"""

    def test_sampleobj_init(self, sampleobj):
        """test sample obj"""
        s = sampleobj
        assert s.sampleid == 1
        s.sampleid = 2
        assert s.sampleid == 2
        s.database = "wsi01"
        assert s.database == "wsi01"

    def test_sampleobj_im(self, sampleobj):
        """test sample obj image creation"""
        s = sampleobj
        assert s.im.shape == (1536, 1792, 3)
        s.resolution = 3
        assert s.im.shape == (768, 1024, 3)
        s.resolution = 5
        assert s.im.shape == (2816, 3072, 3)
        s.sampleid = 2
        assert s.im.shape == (3072, 3328, 3)

    def test_sampleobj_bb(self, sampleobj):
        """test sample obj bb"""
        s = sampleobj
        bb = s.get_tile_bb()
        assert bb == (2, 8, 0, 5)
        assert list(s.bb.values()) == [16384, 73728, 0, 49152]
        s.resolution = 3
        bb = s.get_tile_bb()
        assert bb == (1, 4, 0, 2)
        assert list(s.bb.values()) == [16384, 81920, 0, 49152]
        s.sampleid = 2
        bb = s.get_tile_bb()
        assert bb == (0, 3, 0, 2)
        assert list(s.bb.values()) == [8192, 61440, 0, 49152]

    def test_sampleobj_im_wsi03(self, sampleobj_wsi03):
        """test sample obj image creation"""
        s = sampleobj_wsi03
        assert s.im.shape == (1024, 1280, 3)
        s.resolution = 3
        assert s.im.shape == (512, 768, 3)
        s.resolution = 5
        assert s.im.shape == (1792, 2304, 3)
