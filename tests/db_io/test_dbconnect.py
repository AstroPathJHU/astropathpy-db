# ruff: noqa: S105, S106
# Authentication tests use inert sentinel credentials only.
"""Authentication orchestration and unchanged CasJobs transport behavior."""

import os
import traceback
import warnings

import pytest
from urllib3.response import HTTPResponse

from astropathdb.db_io.dbconnect import CasJobsUrllib3Client, SciBase
from astropathdb.logging.exceptions import (
    AstroPathAuthenticationError,
    AstroPathAuthenticationInputError,
    AstroPathCredentialDependencyError,
    AstroPathCredentialsError,
    AstroPathCredentialStorageError,
    CasJobsConnectionError,
    CasJobsConnectionRefusedError,
    CasJobsLoginError,
)


class TestSciBaseAuthentication:
    """Authentication operates on one process-wide SciScript session."""

    @pytest.mark.parametrize(
        ("inputs", "expected"),
        [
            pytest.param({"token": "explicit"}, "explicit", id="token"),
            pytest.param(
                {"username": "account", "password": "secret"}, "new-session", id="pair"
            ),
        ],
    )
    def test_explicit_identity_when_old_tokens_exist(self, auth_session, inputs, expected):
        """Explicit selection supersedes stale process state and the environment token."""
        auth_session.token = "old"
        os.environ["ASTROPATHDB_TOKEN"] = "environment"
        SciBase(db_connection=False).sci_login(**inputs)
        assert auth_session.token == expected
        assert os.environ["ASTROPATHDB_TOKEN"] == "environment"

    @pytest.mark.parametrize(
        "inputs",
        [
            {},
            {"username": "a", "password": "p", "token": "t", "credential_filename": "x.txt"},
        ],
        ids=["discovery", "explicit"],
    )
    def test_compute_identity_when_local_inputs_exist(self, auth_session, inputs):
        """Compute ignores explicit and discovered sources and exports only its token."""
        auth_session.compute.return_value = True
        auth_session.token = "compute"
        os.environ.update(
            ASTROPATHDB_TOKEN="other",
            ASTROPATHDB_CREDENTIALS_FILE="missing.txt",
            ASTROPATHDB_USERNAME="other",
        )
        SciBase(**inputs, store="env")
        assert auth_session.token == os.environ["ASTROPATHDB_TOKEN"] == "compute"
        auth_session.token = None
        with pytest.raises(CasJobsLoginError, match="token is not defined"):
            SciBase()

    def test_compute_error_when_keyring_storage_is_requested(self, auth_session, fake_keyring):
        """The managed token has no password pair, so keyring storage fails unchanged."""
        auth_session.compute.return_value = True
        auth_session.token = "compute"
        with pytest.raises(AstroPathAuthenticationInputError, match="username/password pair"):
            SciBase(username="account", password="secret", store="both")
        assert auth_session.token == "compute"
        assert not fake_keyring.passwords
        assert "ASTROPATHDB_TOKEN" not in os.environ

    @pytest.mark.parametrize("inputs", [{}, {"username": "account"}], ids=["none", "username"])
    def test_credentials_error_when_credentials_are_incomplete(self, auth_session, inputs):
        """Incomplete credentials fail without login and never complete from another source."""
        with pytest.raises(AstroPathCredentialsError, match="Credentials not found"):
            SciBase(**inputs)
        assert auth_session.token is None

    @pytest.mark.parametrize(
        ("inputs", "session", "environment", "expected"),
        [
            pytest.param({"token": "active"}, None, "old", "active", id="registered"),
            pytest.param({}, "active", None, "active", id="existing"),
            pytest.param({}, " ", None, " ", id="whitespace-session"),
            pytest.param(
                {"username": "a", "password": "p"}, None, "old", "new-session", id="login"
            ),
        ],
    )
    def test_environment_export_when_requested(
        self, auth_session, mocker, inputs, session, environment, expected
    ):
        """Each activation path exports the token queries will send, replacing an older one."""
        auth_session.token = session
        mocker.patch.dict(
            os.environ, {"ASTROPATHDB_TOKEN": environment} if environment else {}
        )
        SciBase(**inputs, store="env")
        assert auth_session.token == os.environ["ASTROPATHDB_TOKEN"] == expected

    @pytest.mark.parametrize("store", [None, "keyring"], ids=["disabled", "authorized"])
    def test_keyring_persistence_when_login_succeeds(self, auth_session, fake_keyring, store):
        """Only authorized persistence overwrites the selected account after login."""
        fake_keyring.passwords[("astropathdb", "account")] = "old"
        SciBase(username="account", password="replacement", store=store)
        assert auth_session.token == "new-session"
        assert fake_keyring.passwords[("astropathdb", "account")] == (
            "replacement" if store else "old"
        )
        assert "ASTROPATHDB_TOKEN" not in os.environ

    def test_no_persistence_when_login_is_rejected(self, auth_session, fake_keyring, caplog):
        """An old token cannot convert a rejected login into a successful save or export."""
        auth_session.token = "old"
        auth_session.login.side_effect = Exception("sentinel-password sentinel-token")
        password = "sentinel-password"
        with pytest.raises(
            AstroPathAuthenticationError, match="authentication failed"
        ) as caught:
            SciBase(username="account", password=password, store="both")
        rendered = "".join(traceback.format_exception(caught.value))
        assert "sentinel-password" not in str(caught.value) + repr(caught.value) + caplog.text
        assert "sentinel-token" not in rendered + caplog.text
        assert "sentinel-password" not in rendered
        assert not fake_keyring.passwords
        assert "ASTROPATHDB_TOKEN" not in os.environ

    def test_no_export_when_keyring_write_fails(self, auth_session, fake_keyring):
        """A failed write reports the authenticated state and prevents export."""
        fake_keyring.backend.set_password.side_effect = fake_keyring.error("private")
        with pytest.raises(AstroPathCredentialStorageError, match="session is authenticated"):
            SciBase(username="account", password="secret", store="both")
        assert auth_session.token == "new-session"
        assert "ASTROPATHDB_TOKEN" not in os.environ

    @pytest.mark.parametrize(
        ("inputs", "session"),
        [
            pytest.param({"token": "token"}, None, id="token"),
            pytest.param({"username": "account"}, None, id="username"),
            pytest.param({}, "existing", id="existing-session"),
        ],
    )
    def test_save_error_when_credentials_cannot_be_persisted(
        self, auth_session, fake_keyring, inputs, session
    ):
        """Token-only and incomplete sources fail a keyring save before authenticating."""
        auth_session.token = session
        with pytest.raises(AstroPathAuthenticationInputError, match="username/password pair"):
            SciBase(**inputs, store="keyring")
        assert auth_session.token == session
        assert not fake_keyring.passwords

    def test_dependency_error_when_backend_is_unavailable_before_login(
        self, auth_session, fake_keyring
    ):
        """Backend unavailability fails an authorized save before authenticating."""
        fake_keyring.module.get_keyring.return_value.priority = 0
        with pytest.raises(AstroPathCredentialDependencyError, match="backend"):
            SciBase(username="account", password="secret", store="keyring")
        assert auth_session.token is None

    def test_store_error_when_destination_is_unknown(self, auth_session):
        """An unknown storage destination fails before discovery or login."""
        with pytest.raises(AstroPathAuthenticationInputError, match="store"):
            SciBase(username="account", password="secret", store="disk")
        auth_session.get.assert_not_called()
        assert auth_session.token is None

    def test_login_bypass_when_connection_is_supplied(self, auth_session, fake_keyring):
        """Sharing a client skips discovery, authentication, and persistence entirely."""
        connection = CasJobsUrllib3Client()
        base = SciBase(db_connection=connection, credential_filename="missing", store="both")
        assert base._casjobs_urllib3_pool is connection  # pylint: disable=protected-access
        assert auth_session.token is None
        assert not fake_keyring.passwords
        assert "ASTROPATHDB_TOKEN" not in os.environ

    def test_authentication_options_when_constructing_scibase(
        self, auth_session, auth_environment, fake_keyring
    ):
        """The fourth positional filename and storage option reach login."""
        (auth_environment / "legacy.txt").write_text("account\nsecret")
        base = SciBase("wsi02", None, None, "legacy.txt", store="both")
        assert base.database == "wsi02"
        assert auth_session.token == os.environ["ASTROPATHDB_TOKEN"] == "new-session"
        assert fake_keyring.passwords == {("astropathdb", "account"): "secret"}

    def test_selected_keyring_when_default_backend_changes_during_login(
        self, auth_session, fake_keyring, mocker
    ):
        """Persistence uses the backend checked before login even if the default changes."""
        replacement = mocker.Mock(priority=1)

        def login(_username, _password):
            """Change the external default after the original backend was selected."""
            fake_keyring.module.get_keyring.return_value = replacement
            auth_session.token = "new-session"
            return auth_session.token

        auth_session.login.side_effect = login
        SciBase(username="account", password="secret", store="both")
        assert fake_keyring.passwords == {("astropathdb", "account"): "secret"}
        assert os.environ["ASTROPATHDB_TOKEN"] == "new-session"
        replacement.set_password.assert_not_called()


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
        SciBase(token="registered")
        auth_session.compute.return_value = compute
        response = HTTPResponse(body=b'"refused"', status=401, preload_content=False)
        request = mocker.patch.object(
            CasJobsUrllib3Client.http, "urlopen", return_value=response
        )
        with pytest.raises(error, match="401") as caught:
            CasJobsUrllib3Client().execute_query_single("select 1")
        assert type(caught.value) is error
        assert request.call_args.kwargs["headers"]["X-Auth-Token"] == "registered"


class TestAuthenticationBoundaries:
    """SciScript warnings and errors follow authentication failure semantics."""

    @pytest.mark.parametrize(
        "message",
        [
            "In Authentication.getToken: Authentication token is not defined",
            "In Authentication.getToken: Cannot find system token file /fake/keystone.token.",
            "In Authentication.getToken: Cannot find token in system token file /fake",
        ],
        ids=["local", "compute-file", "compute-empty"],
    )
    def test_login_error_when_sciscript_warns_about_missing_token(self, auth_session, message):
        """Known missing-token warnings become the package's normal unresolved-login error."""

        def missing_token():
            """Emit the exact external missing-token warning."""
            warnings.warn(message, Warning, stacklevel=2)

        auth_session.get.side_effect = missing_token
        with pytest.raises(AstroPathCredentialsError, match="Credentials not found"):
            SciBase()
        with pytest.raises(CasJobsLoginError, match="token is not defined"):
            CasJobsUrllib3Client().execute_query_single("select 1")

    def test_native_error_when_token_lookup_fails(self, auth_session):
        """A SciScript token-file failure reaches the caller with its own diagnostics."""
        auth_session.get.side_effect = PermissionError("/home/idies/keystone.token")
        with pytest.raises(PermissionError, match="keystone"):
            SciBase()

    def test_sanitized_error_when_token_registration_fails(self, auth_session, caplog):
        """Upstream setToken errors do not display their token or response body."""
        token = "sentinel-token"
        auth_session.set.side_effect = Exception(token)
        with pytest.raises(
            AstroPathAuthenticationError, match="authentication failed"
        ) as caught:
            SciBase(token=token, store="env")
        assert (
            "sentinel-token"
            not in "".join(traceback.format_exception(caught.value)) + caplog.text
        )
        assert "ASTROPATHDB_TOKEN" not in os.environ

    def test_interruption_when_login_is_cancelled(self, auth_session):
        """Process interruption passes through the sanitizing handler without export."""
        auth_session.login.side_effect = KeyboardInterrupt
        with pytest.raises(KeyboardInterrupt):
            SciBase(username="account", password="secret", store="env")
        assert "ASTROPATHDB_TOKEN" not in os.environ
