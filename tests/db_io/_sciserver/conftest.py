"""Credential, login, and TLS boundaries of the SciServer client tests."""

import http.server
import os
import ssl
import sys
import threading
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace

import pytest
import trustme

from astropathdb.db_io._sciserver import credentials


@pytest.fixture
def credential_resolver(auth_environment, fake_keyring):  # noqa: ARG001  # pylint: disable=unused-argument
    """Build the real resolver against the isolated credential locations."""
    return credentials.CredentialResolver(credentials.CredentialStore())


@pytest.fixture
def credential_manager(auth_environment, fake_keyring):  # noqa: ARG001  # pylint: disable=unused-argument
    """Build the real login against the isolated credential locations."""
    return credentials.CredentialManager()


@pytest.fixture(name="tls_server")
def fixture_tls_server(tmp_path):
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
