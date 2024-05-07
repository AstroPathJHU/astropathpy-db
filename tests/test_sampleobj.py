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
