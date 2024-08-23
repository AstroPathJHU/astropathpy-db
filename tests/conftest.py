""" my conftest """

import os
import pytest

from astropathdb import AstroDB
from astropathdb import AstroSample


@pytest.fixture
def astrosample():
    """a sample path"""
    return AstroSample(
        username=os.environ["SCISERVER_USERNAME"],
        password=os.environ["SCISERVER_PASSWORD"],
    )


@pytest.fixture
def astrodb():
    """a sample path"""
    return AstroDB(
        username=os.environ["SCISERVER_USERNAME"],
        password=os.environ["SCISERVER_PASSWORD"],
        database="wsi02",
    )
