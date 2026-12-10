# ruff: noqa: S105, S106
# Authentication tests use inert sentinel credentials only.
"""SciBase login forwarding."""

import os

import pytest

from astropathdb.db_io._sciserver import SciBase
from astropathdb.db_io._sciserver.casjobs import CasJobsUrllib3Client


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
