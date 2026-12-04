# ruff: noqa: S105
# Authentication tests use inert sentinel credentials only.
"""CasJobs TLS trust, SciBase login forwarding, and CasJobs transport behavior."""

import ssl
from http import HTTPStatus

import pytest
import urllib3
from urllib3.response import HTTPResponse

from astropathdb.db_io.dbconnect import CasJobsUrllib3Client, SciBase, _tls_context
from astropathdb.logging.exceptions import (
    CasJobsConnectionError,
    CasJobsConnectionRefusedError,
    CasJobsLoginError,
)


class TestTlsContext:
    """Requests verify against the operating system trust store and the certifi bundle."""

    def test_trusts_root_when_published_to_a_trust_source(self, trusted_root):
        """A root reachable through either trust source verifies the local server."""
        pool = urllib3.PoolManager(ssl_context=_tls_context())
        response = pool.request("GET", trusted_root.url, retries=False)
        assert response.status == HTTPStatus.NOT_IMPLEMENTED
        pool.clear()

    def test_rejects_root_when_published_to_neither_trust_source(self, tls_server):
        """An unpublished root fails verification instead of being trusted."""
        pool = urllib3.PoolManager(ssl_context=_tls_context())
        with pytest.raises(urllib3.exceptions.SSLError) as caught:
            pool.request("GET", tls_server.url, retries=False)
        assert isinstance(caught.value.args[0], ssl.SSLCertVerificationError)
        pool.clear()


class TestCasJobsAuthentication:
    """Transport consumes the registered token and preserves local/Compute 401 types."""

    @pytest.mark.parametrize(
        ("compute", "error"),
        [(False, CasJobsConnectionRefusedError), (True, CasJobsConnectionError)],
        ids=["local", "compute"],
    )
    def test_token_header_and_error_when_server_refuses_session(
        self, auth_session, mocker, compute, error
    ):
        """Each query sends the active token; unauthorized responses retain their error type."""
        auth_session.token = "registered"
        auth_session.compute.return_value = compute
        response = HTTPResponse(body=b'"refused"', status=401, preload_content=False)
        request = mocker.patch.object(
            CasJobsUrllib3Client.http, "urlopen", return_value=response
        )
        with pytest.raises(error, match="401") as caught:
            CasJobsUrllib3Client().execute_query_single("select 1")
        assert type(caught.value) is error
        assert request.call_args.kwargs["headers"]["X-Auth-Token"] == "registered"

    def test_login_error_when_query_has_no_session(self, auth_session, mocker):
        """A query without an active token fails before any request is sent."""
        request = mocker.patch.object(CasJobsUrllib3Client.http, "urlopen")
        assert auth_session.token is None
        with pytest.raises(CasJobsLoginError, match="token is not defined"):
            CasJobsUrllib3Client().execute_query_single("select 1")
        request.assert_not_called()


class TestSciBaseAuthentication:
    """Construction and reauthentication forward credentials to the process-wide login."""

    def test_login_forwarding_when_constructing_and_reauthenticating(
        self, auth_session, auth_environment
    ):
        """The fourth positional filename logs in; ``sci_login`` replaces the session."""
        (auth_environment / "legacy.txt").write_text("account\nsecret")
        base = SciBase("wsi02", None, None, "legacy.txt")
        assert base.database == "wsi02"
        assert auth_session.token == "new-session"
        assert auth_session.login.call_args.args == ("account", "secret")
        auth_session.token = "old"
        base.sci_login("other", "replacement")
        assert auth_session.token == "new-session"
        assert auth_session.login.call_args.args == ("other", "replacement")

    def test_login_bypass_when_connection_is_supplied(self, auth_session):
        """Sharing a client skips discovery and authentication entirely."""
        connection = CasJobsUrllib3Client()
        base = SciBase(db_connection=connection, credential_filename="missing")
        assert base._casjobs_urllib3_pool is connection  # pylint: disable=protected-access
        assert auth_session.token is None
