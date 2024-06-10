""" my conftest """

import os
import pytest

from astropathdb.deprecated.sample import SampleObj
from astropathdb import AstroDB
from astropathdb import AstroSample
from astropathdb.spatialobject.astropath.celltools import CellBase


@pytest.fixture
def sampleobj():
    """a sample path"""
    return SampleObj(
        username=os.environ["SCISERVER_USERNAME"],
        password=os.environ["SCISERVER_PASSWORD"],
    )


@pytest.fixture
def sampleobj_wsi03():
    """a sample path"""
    return SampleObj(
        username=os.environ["SCISERVER_USERNAME"],
        password=os.environ["SCISERVER_PASSWORD"],
        database="wsi03",
        sampleid=201,
    )


@pytest.fixture
def cellbase():
    """a sample path"""
    return CellBase(
        username=os.environ["SCISERVER_USERNAME"],
        password=os.environ["SCISERVER_PASSWORD"],
    )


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
