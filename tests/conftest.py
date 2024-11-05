""" my conftest """

import os
import pytest

from astropathdb import AstroDB


@pytest.fixture
def astrodb_wsi01():
    """a sample path"""
    return AstroDB(
        username=os.environ["SCISERVER_USERNAME"],
        password=os.environ["SCISERVER_PASSWORD"],
        database="wsi01",
    )


@pytest.fixture
def astrodb_wsi02():
    """a sample path"""
    return AstroDB(
        username=os.environ["SCISERVER_USERNAME"],
        password=os.environ["SCISERVER_PASSWORD"],
        database="wsi02",
    )


@pytest.fixture
def astrodb_wsi03():
    """a sample path"""
    return AstroDB(
        username=os.environ["SCISERVER_USERNAME"],
        password=os.environ["SCISERVER_PASSWORD"],
        database="wsi03",
    )
