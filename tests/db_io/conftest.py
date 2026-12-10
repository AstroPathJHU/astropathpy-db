# ruff: noqa: S105
# Authentication tests use inert sentinel credentials only.
"""Isolated authentication, TLS, and zoomc boundaries, requested only by the tests needing them."""

import http.server
import io
import os
import re
import ssl
import sys
import threading
from datetime import UTC, datetime, timedelta
from http import HTTPStatus
from pathlib import Path
from types import SimpleNamespace

import cv2
import orjson
import pandas as pd
import pytest
import trustme
import urllib3
from SciServer import Authentication

from astropathdb.db_io import credentials, dbconnect
from astropathdb.shared._constants import APDBREF, IMGCONST


@pytest.fixture
def auth_environment(tmp_path, mocker):
    """Exclude ambient accounts and local credential files without touching their contents."""
    mocker.patch.dict(os.environ)
    for name in (
        "ASTROPATHDB_USERNAME",
        "ASTROPATHDB_PASSWORD",
        "ASTROPATHDB_TOKEN",
        "ASTROPATHDB_CREDENTIALS_FILE",
    ):
        os.environ.pop(name, None)
    home = tmp_path / "home"
    home.mkdir()
    os.environ["HOME"] = str(home)
    cwd = Path.cwd()
    os.chdir(tmp_path)
    mocker.patch.object(APDBREF, "CREDS_FILEPATH", str(tmp_path / "legacy.txt"))
    yield tmp_path
    os.chdir(cwd)


@pytest.fixture
def fake_keyring(mocker):
    """Provide a stateful keyring boundary with no operating-system access."""

    class KeyringError(Exception):
        """Backend failure."""

    passwords = {}
    backend = SimpleNamespace(
        priority=1,
        get_password=mocker.Mock(
            side_effect=lambda service, user: passwords.get((service, user))
        ),
        set_password=mocker.Mock(
            side_effect=lambda service, user, password: passwords.update(
                {(service, user): password}
            )
        ),
    )
    module = SimpleNamespace(
        errors=SimpleNamespace(KeyringError=KeyringError),
        get_keyring=mocker.Mock(return_value=backend),
    )
    mocker.patch.dict(sys.modules, {"keyring": module})
    return SimpleNamespace(
        module=module, backend=backend, passwords=passwords, error=KeyringError
    )


@pytest.fixture
def auth_session(auth_environment, fake_keyring, mocker):  # noqa: ARG001
    """Replace SciScript I/O with process-local token state and explicit login outcomes."""
    state = SimpleNamespace(token=None)

    def login(_username, _password):
        """Simulate SciScript registering and returning the successful token."""
        state.token = "new-session"
        return state.token

    def set_token(token):
        """Register a token without a remote request."""
        state.token = token

    state.login = mocker.patch.object(Authentication, "login", side_effect=login)
    state.get = mocker.patch.object(
        Authentication, "getToken", side_effect=lambda: state.token
    )
    state.set = mocker.patch.object(Authentication, "setToken", side_effect=set_token)
    state.compute = mocker.patch.object(
        dbconnect, "isSciServerComputeEnvironment", return_value=False
    )
    mocker.patch.object(credentials, "isSciServerComputeEnvironment", new=state.compute)
    return state


@pytest.fixture
def credential_resolver(auth_environment, fake_keyring):  # noqa: ARG001
    """Build the real resolver against the isolated credential locations."""
    return credentials.CredentialResolver(credentials.CredentialStore())


@pytest.fixture
def credential_manager(auth_environment, fake_keyring):  # noqa: ARG001
    """Build the real login against the isolated credential locations."""
    return credentials.CredentialManager()


@pytest.fixture
def tls_server(tmp_path):
    """Serve HTTPS on localhost from a throwaway authority, with its root written to disk."""
    authority = trustme.CA()
    #
    # macOS rejects a TLS leaf valid for longer than a year, so keep this one well inside it.
    not_after = datetime.now(UTC) + timedelta(days=365)
    leaf = authority.issue_cert("localhost", "127.0.0.1", not_after=not_after)
    ca_pem = tmp_path / "ca.pem"
    authority.cert_pem.write_to_path(str(ca_pem))
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    leaf.configure_cert(context)
    server = http.server.HTTPServer(("127.0.0.1", 0), http.server.BaseHTTPRequestHandler)
    server.socket = context.wrap_socket(server.socket, server_side=True)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield SimpleNamespace(ca_pem=str(ca_pem), url=f"https://localhost:{server.server_port}/")
    server.shutdown()
    server.server_close()
    thread.join()


@pytest.fixture(
    params=[
        "certifi",
        pytest.param(
            "os_store",
            marks=pytest.mark.skipif(
                sys.platform != "linux", reason="truststore reads SSL_CERT_FILE on Linux only"
            ),
        ),
    ]
)
def trusted_root(request, tls_server, mocker):
    """Publish the throwaway root through one trust source, returning the served endpoint."""
    if request.param == "certifi":
        mocker.patch("certifi.where", return_value=tls_server.ca_pem)
    else:
        mocker.patch.dict(os.environ, {"SSL_CERT_FILE": tls_server.ca_pem})
    return tls_server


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


@pytest.fixture
def zoomc(auth_session, offline_astrodb, mocker):
    """An astrodb whose CasJobs requests are answered in process from zoomc tiles in memory.

    ``store(database, sampleid, layers)`` cuts each full-resolution layer, given as
    ``{ztype: 2-D uint8 image}``, into level 9 PNG tiles. Every request is answered, as the
    CasJobs JSON the client parses, from the tiles of the context it runs in, and only when it
    names that context's zoomc. No request leaves the process.
    """
    auth_session.token = "offline"
    columns = ["database", "sampleid", "level", "x", "y", "ztype", "img"]
    rows = []
    side = IMGCONST.N_PIXELS_IN_TILE
    tile_bounds = (
        r"x BETWEEN (\d+) AND (\d+)\s+AND y BETWEEN (\d+) AND (\d+)\s+AND level = (\d+)"
    )

    def store(database, sampleid, layers):
        """Tile each layer and encode the tiles as the hex strings the server sends."""
        for ztype, image in layers.items():
            for y in range(0, image.shape[0], side):
                for x in range(0, image.shape[1], side):
                    png = cv2.imencode(".png", image[y : y + side, x : x + side])[1]
                    img = "0x" + png.tobytes().hex()
                    rows.append((database, sampleid, 9, x // side, y // side, ztype, img))

    def result_sets(sql, context):
        """Select the dims statements' or a tile query's result sets from the stored tiles."""
        table = pd.DataFrame(rows, columns=columns)
        sampleid = int(re.search(r"sampleid = (\d+)", sql)[1])
        named = f"{context}.dbo.zoomc" in sql
        table = table[named & (table.database == context) & (table.sampleid == sampleid)]
        bounds = re.search(tile_bounds, sql)
        if bounds is None:
            # as the server does, a sample without tiles still sends both sets, empty
            maxima = table.groupby("sampleid").agg(max_x=("x", "max"), max_y=("y", "max"))
            return [maxima, table[["ztype"]].drop_duplicates()]
        x0, x1, y0, y1, level = map(int, bounds.groups())
        hit = table[table.x.between(x0, x1) & table.y.between(y0, y1) & (table.level == level)]
        return [hit[["x", "y", "ztype", "img"]]]

    def urlopen(_method, url, body, **_):
        """Send the result sets of the posted query as a CasJobs JSON response."""
        context = re.search(r"/contexts/(\w+)/query", url)[1]
        sets = result_sets(orjson.loads(body)["Query"], context)
        result = [{"Columns": list(s.columns), "Data": s.to_numpy().tolist()} for s in sets]
        payload = io.BytesIO(orjson.dumps({"Result": result}))
        return urllib3.HTTPResponse(payload, status=HTTPStatus.OK, preload_content=False)

    client = dbconnect.CasJobsUrllib3Client()
    mocker.patch.object(client.http, "urlopen", side_effect=urlopen)
    astrodb, _ = offline_astrodb(database="apmifwsi001_dr2", db_connection=client)
    return SimpleNamespace(astrodb=astrodb, store=store)
