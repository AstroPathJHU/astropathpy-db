# pylint: skip-file

"""Shared fixtures.

Every CasJobs request in a session is recorded to, or replayed from, one cassette at
``tests/cassettes/casjobs.yaml``. By default (``--record-mode=none``) every request must
already be in the cassette, so the suite runs without SciServer credentials. Refresh the
cassette against the live database with::

    uv run pytest --record-mode=rewrite

Run against the live database without touching the cassette with::

    uv run pytest --disable-recording

Both resolve credentials through ``CredentialManager``, which reads the ``ASTROPATHDB_*``
variables and the local ``scicreds`` file. A username without a password takes that
account's password from the keyring. Passing ``--username`` / ``--password``, or setting
``SCISERVER_USERNAME`` / ``SCISERVER_PASSWORD``, overrides that search.
"""

import matplotlib as mpl

mpl.use("Agg")

import logging
import os
import threading
from pathlib import Path
from types import SimpleNamespace
from urllib.parse import urlparse

import matplotlib.pyplot as plt
import pandas as pd
import pytest
import vcr
from SciServer import Authentication, Config
from urllib3.response import HTTPResponse
from vcr.stubs import VCRHTTPResponse

from astropathdb import AstroDB
from astropathdb.db_io._sciserver.casjobs import CasJobsUrllib3Client
from astropathdb.db_io._sciserver.credentials import CredentialManager

CASSETTE = Path(__file__).parent / "cassettes" / "casjobs.yaml"


def deduplicate(cassette: vcr.cassette.Cassette) -> None:
    """Keep one interaction per request; replay allows repeats, so duplicates only add bytes."""
    seen = set()
    unique = []
    for request, response in cassette.data:
        key = (request.method, request.uri, request.body)
        if key not in seen:
            seen.add(key)
            unique.append((request, response))
    cassette.data = unique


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
    parser.addoption("--username", action="store", default="", help="SciServer username")
    parser.addoption("--password", action="store", default="", help="SciServer password")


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
def casjobs_session(username, password, record_mode, disable_recording):
    """Log in to SciServer, then record or replay every CasJobs request of the session.

    Only database fixture consumers request this session. Recording and live runs resolve
    credentials through ``CredentialManager``, which searches its own sources when none are
    given on the command line. The login happens before the cassette opens and the login
    host is ignored, so credentials never enter the cassette. Replay needs none: a
    placeholder token lets requests be built and served from the cassette. Requests are
    matched on their body because every query posts to the same URL, and each distinct
    request is stored once.
    """
    if disable_recording or record_mode != "none":
        CredentialManager().login(username or None, password or None)
    else:
        Authentication.setToken("offline")
    #
    if disable_recording:
        yield
        return
    #
    # vcrpy logs every recorded response body at INFO, which log_cli would echo.
    logging.getLogger("vcr").setLevel(logging.WARNING)
    #
    # "rewrite" is a pytest-recording mode, not a vcrpy one: discard the old cassette.
    if record_mode == "rewrite":
        CASSETTE.unlink(missing_ok=True)
        record_mode = "all"
    #
    # vcrpy's replayed response mimics urllib3's but lacks release_conn, which hands the
    # connection back to the pool; without it the blocking pool runs dry after 30 requests.
    VCRHTTPResponse._pool = None
    VCRHTTPResponse._connection = None
    VCRHTTPResponse.release_conn = HTTPResponse.release_conn
    #
    # vcrpy drops its patches process-wide while it forwards a request to the real server,
    # so requests other threads open in that window escape recording. Serialize the pool.
    lock = threading.Lock()
    urlopen = CasJobsUrllib3Client.http.urlopen

    def locked_urlopen(*args, **kwargs):
        with lock:
            return urlopen(*args, **kwargs)

    CasJobsUrllib3Client.http.urlopen = locked_urlopen
    #
    # The cassette stays open for the whole session, so vcr keeps urllib3 patched after the
    # first database test; localhost is ignored to leave the TLS trust tests' server alone.
    recorder = vcr.VCR(
        record_mode=record_mode,
        match_on=["method", "uri", "body"],
        filter_headers=["X-Auth-Token"],
        ignore_hosts=[urlparse(Config.AuthenticationURL).hostname],
        ignore_localhost=True,
        decode_compressed_response=True,
    )
    CASSETTE.parent.mkdir(exist_ok=True)
    with recorder.use_cassette(str(CASSETTE), allow_playback_repeats=True) as cassette:
        yield
        deduplicate(cassette)
    del CasJobsUrllib3Client.http.urlopen


@pytest.fixture(scope="session")
def casjobs_client(casjobs_session):  # noqa: ARG001 - request cassette lifetime
    """The CasJobs client shared by every database connection in the session."""
    return CasJobsUrllib3Client()


@pytest.fixture(scope="session")
def astrodb_wsi01(casjobs_client):
    """An AstroDB connection to wsi01."""
    return AstroDB(database="wsi01", db_connection=casjobs_client)


@pytest.fixture(scope="session")
def astrodb_wsi02(casjobs_client):
    """An AstroDB connection to wsi02."""
    return AstroDB(database="wsi02", db_connection=casjobs_client)


@pytest.fixture(scope="session")
def astrodb_apmifwsi001_dr2(casjobs_client):
    """An AstroDB connection to the public database apmifwsi001_DR2."""
    return AstroDB(database="apmifwsi001_DR2", db_connection=casjobs_client)


@pytest.fixture(scope="session")
def astrodb_apmifwsi011_dr3(casjobs_client):
    """An AstroDB connection to the public database apmifwsi011_DR3."""
    return AstroDB(database="apmifwsi011_DR3", db_connection=casjobs_client)


@pytest.fixture
def offline_astrodb(mocker):
    """Build AstroDB objects without a login or a query.

    Calling it with the arguments of ``AstroDB`` returns the object and the mock that
    stands in for ``LoadDBSession``. Each ORM it loads is a namespace whose ``db`` is the
    name that the ORM was loaded for. ``db_connection`` defaults to a fresh mock.
    """

    def build(*args, db_connection=None, **kwargs):
        session = mocker.patch(
            "astropathdb.db_io.dbconnect.LoadDBSession",
            side_effect=lambda *_, db, **__: SimpleNamespace(db=db),
        )
        if db_connection is None:
            db_connection = mocker.Mock()
        return AstroDB(*args, db_connection=db_connection, **kwargs), session

    return build


@pytest.fixture
def schema_client(mocker):
    """Build a CasJobs client whose schema query returns (table, column, data type) rows."""

    def build(*columns):
        client = mocker.Mock()
        client.execute_query.return_value = [
            pd.DataFrame(
                [(*column, None, None) for column in columns],
                columns=["TABLE_NAME", "COLUMN_NAME", "DATA_TYPE", "MAX_LEN", "NUM_PREC"],
            ),
            pd.DataFrame(columns=["TABLE_NAME", "PRIMARYKEYCOLUMN"]),
        ]
        return client

    return build
