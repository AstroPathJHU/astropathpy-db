""" my conftest """

import os
import pytest

from astropathdb.sample.sampletools import SampleObj


@pytest.fixture
def sampleobj():
    """a sample path"""
    return SampleObj(
        username=os.environ["SCISERVER_USERNAME"],
        password=os.environ["SCISERVER_PASSWORD"],
    )
