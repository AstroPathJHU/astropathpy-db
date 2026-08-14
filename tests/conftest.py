# pylint: skip-file

"""my conftest.

Note, making these all session scoped means they are
reused throughout the test session. If one of the tests
looses connection to the database, it will not be able to
reconnect, so be careful with this. Problems may arrise with
running large numbers of queries and the server denying requests.
Could make them module scoped, but connecting to the database also
counts as a ping.
"""

import matplotlib as mpl

mpl.use("Agg")

import os

import matplotlib.pyplot as plt
import pytest

from astropathdb import AstroDB, load_astrosample


@pytest.fixture(autouse=True)
def close_matplotlib_figures():
    """Automatically close Matplotlib figures before and after each test.

    prevents resource leaks.
    """
    plt.close("all")
    yield
    plt.close("all")


def pytest_addoption(parser):
    """Add input options for credentials so that tests can run locally."""
    parser.addoption(
        "--username", action="store", default="", help="Base URL for the API tests"
    )
    parser.addoption(
        "--password", action="store", default="", help="Base URL for the API tests"
    )


@pytest.fixture(scope="session")
def username(request):
    """Get the SciServer username, first looking in env then for input."""
    if "SCISERVER_USERNAME" in os.environ:
        return os.environ["SCISERVER_USERNAME"]
    return request.config.getoption("--username")


@pytest.fixture(scope="session")
def password(request):
    """Get the SciServer password, first looking in env then for input."""
    if "SCISERVER_PASSWORD" in os.environ:
        return os.environ["SCISERVER_PASSWORD"]
    return request.config.getoption("--password")


@pytest.fixture(scope="session")
def astrodb_wsi01(username, password):
    """A sample path."""
    return AstroDB(username=username, password=password, database="wsi01")


@pytest.fixture(scope="session")
def astrodb_wsi02(astrodb_wsi01):
    """A sample path."""
    return AstroDB(database="wsi02", db_connection=astrodb_wsi01._casjobs_urllib3_pool)


@pytest.fixture(scope="session")
def astrosample_1(astrodb_wsi01):
    """A sample path."""
    return load_astrosample(sampleid=1, astrodb=astrodb_wsi01)


@pytest.fixture(scope="session")
def astrosample_1_cells(astrosample_1, astrodb_wsi01):
    """A sample path."""
    load_astrosample(
        sampleid=1,
        sdata=astrosample_1,
        astrodb=astrodb_wsi01,
        cells_table={"ptype": [2, 3]},
        cells_boundaries={
            "columns": ["ptype"],
            "ptype": {"ptype": [2, 3]},
        },
    )
    return astrosample_1
