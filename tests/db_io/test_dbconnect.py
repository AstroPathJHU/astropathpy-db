# ruff: noqa: S105, S106
# Authentication tests use inert sentinel credentials only.
"""CasJobs TLS trust, SciBase login forwarding, and CasJobs transport behavior."""

import os
import ssl
from http import HTTPStatus

import pytest
import urllib3
from urllib3.response import HTTPResponse

from astropathdb.db_io import dbconnect
from astropathdb.db_io.dbconnect import CasJobsUrllib3Client, SciBase, _tls_context
from astropathdb.logging.exceptions import (
    CasJobsConnectionError,
    CasJobsConnectionRefusedError,
    CasJobsJobError,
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
        assert caught.type is error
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
        """The fourth positional file logs in; ``sci_login`` replaces the session."""
        (auth_environment / "legacy.txt").write_text("account\nsecret")
        base = SciBase("wsi02", None, None, "legacy.txt")
        assert base.database == "wsi02"
        assert auth_session.token == "new-session"
        assert auth_session.login.call_args.args == ("account", "secret")
        auth_session.token = "old"
        base.sci_login("other", "replacement")
        assert auth_session.token == "new-session"
        assert auth_session.login.call_args.args == ("other", "replacement")

    def test_token_and_store_forwarding_when_given_to_either_entry(self, auth_session):
        """A token and a store reach the process-wide login from both entry points."""
        base = SciBase(token="explicit", store="env")
        assert auth_session.token == os.environ["ASTROPATHDB_TOKEN"] == "explicit"
        base.sci_login(token="replacement", store="env")
        assert auth_session.token == os.environ["ASTROPATHDB_TOKEN"] == "replacement"

    def test_token_mapping_when_credential_filename_is_given(
        self, auth_session, auth_environment, caplog
    ):
        """The deprecated filename keyword warns once per call and logs in as ``token``."""
        # pylint: disable=unexpected-keyword-arg
        (auth_environment / "legacy.txt").write_text("account\nsecret")
        message = "'credential_filename' is deprecated use 'token' instead."
        with caplog.at_level("WARNING", logger="astropathdb"):
            base = SciBase(credential_filename="legacy.txt")
        assert auth_session.login.call_args.args == ("account", "secret")
        assert caplog.text.count(message) == 1
        caplog.clear()
        with caplog.at_level("WARNING", logger="astropathdb"):
            base.sci_login(credential_filename="legacy.txt")
        assert caplog.text.count(message) == 1
        caplog.clear()
        with caplog.at_level("WARNING", logger="astropathdb"):
            base.sci_login(token="legacy.txt")
        assert "deprecated" not in caplog.text
        with pytest.raises(ValueError, match="both deprecated"):
            base.sci_login(credential_filename="legacy.txt", token="legacy.txt")

    def test_login_bypass_when_connection_is_supplied(self, auth_session):
        """Sharing a client skips discovery and authentication entirely."""
        connection = CasJobsUrllib3Client()
        base = SciBase(db_connection=connection, token="missing.txt")
        assert base._casjobs_urllib3_pool is connection  # pylint: disable=protected-access
        assert auth_session.token is None


class TestSciBaseLongQuery:
    """A long query returns a finished job's allow-listed status and raises on any other end."""

    def test_status_keeps_listed_fields_when_job_finishes(self, mocker, caplog):
        """A finished job returns only listed fields; the token in 'Params' is never logged."""
        times = {"TimeSubmit": "t0", "TimeStart": "t1", "TimeEnd": "t2"}
        kept = {"JobID": 7, "Status": 5, "Message": "Query Complete", "Rows": 3, **times}
        casjobs = mocker.patch.object(dbconnect, "CasJobs")
        casjobs.submitJob.return_value = 7
        casjobs.waitForJob.return_value = {**kept, "Params": "sentinel-token", "HostIP": "ip"}
        base = SciBase("wsi02", db_connection=CasJobsUrllib3Client())
        with caplog.at_level("DEBUG", logger="astropathdb"):
            status = base.query("select 1 x into MyDB.t", long=True)
        assert status == kept
        assert "sentinel-token" not in caplog.text

    @pytest.mark.parametrize(
        ("code", "fragment"),
        [(4, "job 7 failed"), (3, "job 7 was cancelled")],
        ids=["failed", "cancelled"],
    )
    def test_job_error_when_job_fails_or_is_cancelled(self, mocker, code, fragment):
        """A failed or cancelled job raises with its id and the server's message."""
        job = {"JobID": 7, "Status": code, "Message": "Divide by 0"}
        casjobs = mocker.patch.object(dbconnect, "CasJobs")
        casjobs.submitJob.return_value = 7
        casjobs.waitForJob.return_value = job
        base = SciBase("wsi02", db_connection=CasJobsUrllib3Client())
        with pytest.raises(CasJobsJobError, match=fragment) as caught:
            base.query("select 1/0 x into MyDB.t", long=True)
        assert "Divide by 0" in str(caught.value)
