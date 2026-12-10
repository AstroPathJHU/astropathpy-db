# ruff: noqa: S105
# Authentication tests use inert sentinel credentials only.
"""Isolated authentication, cell metadata, schema, and zoomc boundaries of the db_io tests."""

import io
import os
import re
import sys
from http import HTTPStatus
from pathlib import Path
from types import SimpleNamespace

import cv2
import orjson
import pandas as pd
import pytest
import urllib3
from SciServer import Authentication

from astropathdb.db_io._sciserver import casjobs, credentials
from astropathdb.shared._constants import APDBREF, IMGCONST


@pytest.fixture(name="auth_environment")
def fixture_auth_environment(tmp_path, mocker):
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


@pytest.fixture(name="fake_keyring")
def fixture_fake_keyring(mocker):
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


@pytest.fixture(name="auth_session")
def fixture_auth_session(auth_environment, fake_keyring, mocker):  # noqa: ARG001  # pylint: disable=unused-argument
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
        casjobs, "isSciServerComputeEnvironment", return_value=False
    )
    mocker.patch.object(credentials, "isSciServerComputeEnvironment", new=state.compute)
    return state


@pytest.fixture
def layered_cellmeta(offline_astrodb):
    """Build the cellmeta of an offline database whose merge config has ``n_layers`` layers."""

    def build(n_layers):
        targets = ["DNA", "PDL1", "CD8", "FoxP3", "Sox10/S100", "PD1", "CD163", "NA"]
        opals = ["DAPI", "520", "540", "570", "620", "650", "690", "AF"]
        layers = range(1, n_layers + 1)
        mergeconfig = pd.DataFrame(
            {
                "batchid": [batchid for batchid in (3, 5) for _ in layers],
                "layer": list(layers) * 2,
                "target": targets[:n_layers] * 2,
                "imageqa": ["Tumor" if layer == 5 else "NA" for layer in layers] * 2,
                "opal": opals[:n_layers] * 2,
                "color": "#000000",
            }
        )
        phenotypes = ["Other", "CD8", "FoxP3", "Tumor", "CD163", "FoxP3CD8"]
        colors = ["#888888FF", "#EE4035FF", "#F4E76FFF", "#F37736FF", "#B361B4FF", "#F193D2FF"]
        db, _ = offline_astrodb()
        db.cellmeta.mergeconfig = mergeconfig
        db.cellmeta.phenotype = pd.DataFrame({"phenotype": phenotypes, "color": colors})
        return db.cellmeta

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

    client = casjobs.CasJobsUrllib3Client()
    mocker.patch.object(client.http, "urlopen", side_effect=urlopen)
    astrodb, _ = offline_astrodb(database="apmifwsi001_dr2", db_connection=client)
    return SimpleNamespace(astrodb=astrodb, store=store)
