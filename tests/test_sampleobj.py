"""tests for sampleobj"""


class TestSampleObj:
    """test the refs classes"""

    def test_sampleobj_init(self, sampleobj):
        """test sample obj"""
        s = sampleobj
        assert s.sampleid == 1

    def test_sampleobj_im(self, sampleobj):
        """test sample obj image creation"""
        s = sampleobj
        _ = s.im

    def test_sampleobj_bb(self, sampleobj):
        """test sample obj bb"""
        s = sampleobj
        bb = s.get_tile_bb()
        assert bb == (2, 8, 0, 5)
        assert list(s.bb.values()) == [16384, 73728, 0, 49152]
        s.level = 3
        bb = s.get_tile_bb()
        assert bb == (1, 4, 0, 2)
        assert list(s.bb.values()) == [16384, 73728, 0, 49152]
