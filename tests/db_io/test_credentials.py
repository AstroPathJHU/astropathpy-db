# ruff: noqa: S105, S106
# Authentication tests use inert sentinel credentials only.
"""Credential selection, file parsing, keyring behavior, and session login."""

import json
import os
import sys
import traceback
import warnings
from pathlib import Path

import pytest

from astropathdb.db_io.credentials import CredentialManager, Credentials
from astropathdb.logging.exceptions import (
    AstroPathAuthenticationError,
    AstroPathAuthenticationInputError,
    AstroPathCredentialDependencyError,
    AstroPathCredentialsError,
    AstroPathCredentialStorageError,
    CasJobsLoginError,
)


class TestCredentialResolution:
    """The selected source is authoritative and never borrows another account."""

    @pytest.mark.parametrize(
        ("inputs", "expected"),
        [
            (
                {
                    "username": "account",
                    "password": "exact",
                    "credential_filename": "explicit.txt",
                    "token": "explicit",
                },
                ("account", "exact", None),
            ),
            (
                {"username": "account", "credential_filename": "explicit.txt", "token": "t"},
                ("explicit-file", "file-password", None),
            ),
            (
                {"password": "exact", "credential_filename": "explicit.txt"},
                ("explicit-file", "file-password", None),
            ),
            ({"username": "account", "token": "explicit"}, (None, None, "explicit")),
            ({"password": "exact", "token": "explicit"}, (None, None, "explicit")),
            (
                {"username": "account", "password": "", "token": "explicit"},
                (None, None, "explicit"),
            ),
        ],
        ids=[
            "pair",
            "file",
            "file-over-password",
            "token-over-username",
            "token-over-password",
            "empty-password",
        ],
    )
    def test_explicit_credentials_when_arguments_combine(
        self, credential_manager, auth_environment, fake_keyring, inputs, expected
    ):
        """Explicit arguments rank pair, file, token, then username, and never conflict."""
        (auth_environment / "explicit.txt").write_text("explicit-file\nfile-password\n")
        fake_keyring.passwords[("astropathdb", "account")] = "stored-password"
        os.environ.update(ASTROPATHDB_TOKEN="env-token", ASTROPATHDB_PASSWORD="env-password")
        result = credential_manager.resolve(**inputs, existing_token="old")
        assert (result.username, result.password, result.token) == expected

    def test_selected_credentials_when_sources_compete(
        self, credential_manager, auth_environment
    ):
        """Each automatically discovered source wins over every lower-priority source.

        Only ``sciserver_creds.txt`` is searched; other credential files are ignored.
        """
        configured = auth_environment / "configured.txt"
        configured.write_text("configured\nconfigured-password\n")
        (auth_environment / "legacy.txt").write_text("default\ndefault-password\n")
        (auth_environment / ".env").write_text("ASTROPATHDB_USERNAME=dotenv\n")
        (auth_environment / "credentials.txt").write_text("unsearched\npassword\n")
        os.environ.update(
            ASTROPATHDB_USERNAME="environment",
            ASTROPATHDB_PASSWORD="env-password",
            ASTROPATHDB_CREDENTIALS_FILE=str(configured),
            ASTROPATHDB_TOKEN="env-token",
        )
        assert credential_manager.resolve(existing_token="old").token == "env-token"
        del os.environ["ASTROPATHDB_TOKEN"]
        assert credential_manager.resolve(existing_token="old").token == "old"
        assert credential_manager.resolve().username == "configured"
        del os.environ["ASTROPATHDB_CREDENTIALS_FILE"]
        assert credential_manager.resolve().username == "environment"
        del os.environ["ASTROPATHDB_USERNAME"]
        del os.environ["ASTROPATHDB_PASSWORD"]
        assert credential_manager.resolve().username == "default"
        (auth_environment / "legacy.txt").unlink()
        assert credential_manager.resolve() == Credentials()

    @pytest.mark.parametrize(
        ("filename", "contents", "expected"),
        [
            (
                ".env",
                'ASTROPATHDB_USERNAME=account\nASTROPATHDB_PASSWORD=" ${HOME} secret "\n',
                ("account", " ${HOME} secret ", None),
            ),
            (
                "credentials.json",
                '{"username":"account","password":" secret "}',
                ("account", " secret ", None),
            ),
            ("credentials.txt", " account \n secret \nignored", ("account", "secret", None)),
            (
                "credentials.json",
                '{"username":"account","token":"file-token"}',
                (None, None, "file-token"),
            ),
            (".env", "ASTROPATHDB_TOKEN=file-token\n", (None, None, "file-token")),
        ],
        ids=["dotenv-literal", "json-exact", "legacy-strip", "json-token", "dotenv-token"],
    )
    def test_file_credentials_when_supported_format(
        self, credential_manager, auth_environment, filename, contents, expected
    ):
        """Files preserve the documented password semantics and token preference."""
        path = auth_environment / filename
        path.write_text(contents)
        result = credential_manager.resolve(credential_filename=path)
        assert (result.username, result.password, result.token) == expected
        assert "ASTROPATHDB_USERNAME" not in os.environ

    @pytest.mark.parametrize(
        "filename", ["relative.txt", "~/relative.txt"], ids=["cwd", "home"]
    )
    def test_credentials_when_filename_uses_home_or_relative_path(
        self, credential_manager, filename
    ):
        """Explicit and configured paths use native sidus home and relative normalization."""
        Path(filename).expanduser().write_text("account\nsecret", encoding="utf-8")
        assert credential_manager.resolve(credential_filename=filename).username == "account"
        os.environ["ASTROPATHDB_CREDENTIALS_FILE"] = filename
        assert credential_manager.resolve().username == "account"

    @pytest.mark.parametrize(
        ("filename", "contents", "error", "match"),
        [
            ("missing.txt", None, FileNotFoundError, r"Could not find path .*missing\.txt"),
            ("bad.json", "[]", AstroPathAuthenticationInputError, "JSON object"),
            ("bad.json", '{"token": "secret" ', json.JSONDecodeError, r"line 1 column 20"),
            ("bad.json", '{"username":12}', AstroPathAuthenticationInputError, "strings"),
            ("bad.json", '{"token":0}', AstroPathAuthenticationInputError, "strings"),
            ("bad.txt", "account", AstroPathAuthenticationInputError, "two lines"),
            ("bad.ini", "account\nsecret", AstroPathAuthenticationInputError, "extension"),
            (
                ".env",
                'ASTROPATHDB_USERNAME=account\nASTROPATHDB_PASSWORD="secret\n',
                AstroPathAuthenticationInputError,
                "parse",
            ),
            ("empty.json", "{}", AstroPathCredentialsError, "Credentials not found"),
        ],
        ids=[
            "missing",
            "array",
            "json-syntax",
            "type",
            "zero-token",
            "short-text",
            "extension",
            "dotenv-syntax",
            "empty",
        ],
    )
    def test_source_error_when_selected_file_is_invalid(
        self, credential_manager, auth_environment, filename, contents, error, match
    ):
        """A bad selected file fails instead of using an older account."""
        path = auth_environment / filename
        if contents is not None:
            path.write_text(contents)
        with pytest.raises(error, match=match):
            credential_manager.resolve(credential_filename=path, existing_token="old")

    def test_native_error_when_path_cannot_be_read(self, credential_manager, auth_environment):
        """Unreadable and undecodable files raise Python's own diagnostics."""
        unreadable = auth_environment / "unreadable.txt"
        unreadable.write_text("account\nsecret")
        unreadable.chmod(0)
        with pytest.raises(PermissionError, match=r"unreadable\.txt"):
            credential_manager.resolve(credential_filename=unreadable)
        undecodable = auth_environment / "undecodable.txt"
        undecodable.write_bytes(b"\xff\xfe\n\x00")
        with pytest.raises(UnicodeDecodeError, match="utf-8"):
            credential_manager.resolve(credential_filename=undecodable)

    @pytest.mark.parametrize(
        "inputs",
        [{"token": "  "}, {"username": " "}, {"password": "secret"}],
        ids=["blank-token", "blank-user", "password-only"],
    )
    def test_source_error_when_explicit_input_is_invalid(self, credential_manager, inputs):
        """Explicit malformed inputs cannot fall through to another account."""
        with pytest.raises(AstroPathAuthenticationInputError, match="Authentication input"):
            credential_manager.resolve(**inputs)

    def test_same_account_password_when_keyring_completes_username(
        self, credential_manager, fake_keyring
    ):
        """Only the selected account's keyring password can complete a partial pair."""
        os.environ.update(ASTROPATHDB_USERNAME="other", ASTROPATHDB_PASSWORD="other-password")
        fake_keyring.passwords[("astropathdb", "account")] = "stored-password"
        assert credential_manager.resolve("account").password == "stored-password"
        fake_keyring.backend.get_password.side_effect = fake_keyring.error("private")
        assert credential_manager.resolve("account").password is None
        fake_keyring.backend.get_password.side_effect = RuntimeError("defect")
        with pytest.raises(RuntimeError, match="defect"):
            credential_manager.resolve("account")

    def test_unresolved_password_when_keyring_is_unusable(
        self, credential_manager, fake_keyring, mocker
    ):
        """An unavailable backend or missing package leaves passwords unresolved, blocks saves."""
        fake_keyring.passwords[("astropathdb", "account")] = "stored-password"
        fake_keyring.module.get_keyring.return_value.priority = 0
        assert credential_manager.resolve("account").password is None
        with pytest.raises(AstroPathCredentialDependencyError, match="backend"):
            CredentialManager(store="keyring").check_store(Credentials("account", "secret"))
        mocker.patch.dict(sys.modules, {"keyring": None})
        assert credential_manager.resolve("account").password is None
        with pytest.raises(AstroPathCredentialDependencyError, match="keyring"):
            CredentialManager(store="keyring").check_store(Credentials("account", "secret"))

    @pytest.mark.usefixtures("auth_environment")
    def test_password_storage_when_requested(self, fake_keyring):
        """Writes use the fixed service and surface backend failure without its contents."""
        manager = CredentialManager(store="keyring")
        manager.save(Credentials("account", "secret"), "token")
        assert fake_keyring.passwords == {("astropathdb", "account"): "secret"}
        assert "ASTROPATHDB_TOKEN" not in os.environ
        fake_keyring.backend.set_password.side_effect = fake_keyring.error("secret")
        with pytest.raises(AstroPathCredentialStorageError, match="session is authenticated"):
            manager.save(Credentials("account", "replacement"), "token")

    def test_secrets_hidden_when_credentials_are_represented(self):
        """Transient credentials never include fields in their representation."""
        credentials = Credentials("secret-user", "secret-password", "secret-token")
        assert "secret" not in repr(credentials)


class TestIncompleteSources:
    """Partial selections retain their account instead of combining sources."""

    @pytest.mark.parametrize(
        "inputs",
        [{"username": "account"}, {"credential_filename": "partial.json"}, {}],
        ids=["explicit", "file", "environment"],
    )
    def test_selected_account_when_password_is_unresolved(
        self, credential_manager, auth_environment, inputs
    ):
        """No password is borrowed from a lower-priority default or another file."""
        (auth_environment / "partial.json").write_text('{"username":"account"}')
        (auth_environment / "legacy.txt").write_text("other\nother-password")
        os.environ["ASTROPATHDB_USERNAME"] = "account"
        assert credential_manager.resolve(**inputs) == Credentials(username="account")

    def test_missing_source_when_environment_fields_are_empty(self, credential_manager):
        """Blank environment values select neither credentials nor a token."""
        os.environ.update(
            ASTROPATHDB_TOKEN=" ",
            ASTROPATHDB_USERNAME="",
            ASTROPATHDB_PASSWORD="",
            ASTROPATHDB_CREDENTIALS_FILE="",
        )
        assert credential_manager.resolve() == Credentials()

    def test_selected_source_error_when_default_file_is_malformed(
        self, credential_manager, auth_environment
    ):
        """A malformed ``sciserver_creds.txt`` fails instead of resolving no source."""
        (auth_environment / "legacy.txt").write_text("account")
        with pytest.raises(AstroPathAuthenticationInputError, match="two lines"):
            credential_manager.resolve()


class TestResolvedTokenAction:
    """The selected source carries whether SciScript registration is required."""

    @pytest.mark.parametrize(
        ("inputs", "environment", "reuse"),
        [
            ({"token": "same"}, {}, False),
            ({}, {"ASTROPATHDB_TOKEN": "same"}, False),
            ({}, {}, True),
        ],
        ids=["explicit", "environment", "existing"],
    )
    def test_reuse_decision_when_token_values_match(
        self, credential_manager, inputs, environment, reuse
    ):
        """Equal token values do not obscure which source was selected."""
        os.environ.update(environment)
        credentials = credential_manager.resolve(**inputs, existing_token="same")
        assert credentials.token == "same"
        assert credentials.reuse_token is reuse


class TestSessionLogin:
    """Login activates one selected source on the process-wide SciScript session."""

    def test_store_error_when_destination_is_unknown(self):
        """An unknown storage destination fails at construction, before any discovery."""
        with pytest.raises(AstroPathAuthenticationInputError, match="store"):
            CredentialManager(store="disk")

    @pytest.mark.parametrize(
        ("inputs", "expected"),
        [
            pytest.param({"token": "explicit"}, "explicit", id="token"),
            pytest.param(
                {"username": "account", "password": "secret"}, "new-session", id="pair"
            ),
        ],
    )
    def test_explicit_identity_when_old_tokens_exist(
        self, credential_manager, auth_session, inputs, expected
    ):
        """Explicit selection supersedes stale process state and the environment token."""
        auth_session.token = "old"
        os.environ["ASTROPATHDB_TOKEN"] = "environment"
        assert credential_manager.login(**inputs) == expected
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
        manager = CredentialManager(store="env")
        assert manager.login(**inputs) == "compute"
        assert auth_session.token == os.environ["ASTROPATHDB_TOKEN"] == "compute"
        auth_session.token = None
        with pytest.raises(CasJobsLoginError, match="token is not defined"):
            manager.login(**inputs)

    def test_compute_error_when_keyring_storage_is_requested(self, auth_session, fake_keyring):
        """The managed token has no password pair, so keyring storage fails unchanged."""
        auth_session.compute.return_value = True
        auth_session.token = "compute"
        with pytest.raises(AstroPathAuthenticationInputError, match="username/password pair"):
            CredentialManager(store="both").login("account", "secret")
        assert auth_session.token == "compute"
        assert not fake_keyring.passwords
        assert "ASTROPATHDB_TOKEN" not in os.environ

    @pytest.mark.parametrize("inputs", [{}, {"username": "account"}], ids=["none", "username"])
    def test_credentials_error_when_credentials_are_incomplete(
        self, credential_manager, auth_session, inputs
    ):
        """Incomplete credentials fail without login and never complete from another source."""
        with pytest.raises(AstroPathCredentialsError, match="Credentials not found"):
            credential_manager.login(**inputs)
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
        assert CredentialManager(store="env").login(**inputs) == expected
        assert auth_session.token == os.environ["ASTROPATHDB_TOKEN"] == expected

    @pytest.mark.parametrize("store", [None, "keyring"], ids=["disabled", "authorized"])
    def test_keyring_persistence_when_login_succeeds(self, auth_session, fake_keyring, store):
        """Only authorized persistence overwrites the selected account after login."""
        fake_keyring.passwords[("astropathdb", "account")] = "old"
        CredentialManager(store=store).login("account", "replacement")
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
            CredentialManager(store="both").login("account", password)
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
            CredentialManager(store="both").login("account", "secret")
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
            CredentialManager(store="keyring").login(**inputs)
        assert auth_session.token == session
        assert not fake_keyring.passwords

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
        CredentialManager(store="both").login("account", "secret")
        assert fake_keyring.passwords == {("astropathdb", "account"): "secret"}
        assert os.environ["ASTROPATHDB_TOKEN"] == "new-session"
        replacement.set_password.assert_not_called()

    @pytest.mark.parametrize(
        "message",
        [
            (
                "In Authentication.getToken: Authentication token is not defined: the user "
                "did not log in with the Authentication.login function, or the token has "
                "not been stored in the command line argument --ident."
            ),
            "In Authentication.getToken: Cannot find system token file /fake/keystone.token.",
            "In Authentication.getToken: Cannot find token in system token file /fake",
        ],
        ids=["local", "compute-file", "compute-empty"],
    )
    def test_credentials_error_when_sciscript_warns_about_missing_token(
        self, credential_manager, auth_session, message
    ):
        """Known missing-token warnings leave no session, so discovery ends unresolved."""

        def missing_token():
            """Emit the exact external missing-token warning."""
            warnings.warn(message, Warning, stacklevel=2)

        auth_session.get.side_effect = missing_token
        with pytest.raises(AstroPathCredentialsError, match="Credentials not found"):
            credential_manager.login()

    def test_native_error_when_token_lookup_fails(self, credential_manager, auth_session):
        """A SciScript token-file failure reaches the caller with its own diagnostics."""
        auth_session.get.side_effect = PermissionError("/home/idies/keystone.token")
        with pytest.raises(PermissionError, match="keystone"):
            credential_manager.login()

    def test_sanitized_error_when_token_registration_fails(self, auth_session, caplog):
        """Upstream setToken errors do not display their token or response body."""
        token = "sentinel-token"
        auth_session.set.side_effect = Exception(token)
        with pytest.raises(
            AstroPathAuthenticationError, match="authentication failed"
        ) as caught:
            CredentialManager(store="env").login(token=token)
        assert (
            "sentinel-token"
            not in "".join(traceback.format_exception(caught.value)) + caplog.text
        )
        assert "ASTROPATHDB_TOKEN" not in os.environ

    def test_interruption_when_login_is_cancelled(self, auth_session):
        """Process interruption passes through the sanitizing handler without export."""
        auth_session.login.side_effect = KeyboardInterrupt
        with pytest.raises(KeyboardInterrupt):
            CredentialManager(store="env").login("account", "secret")
        assert "ASTROPATHDB_TOKEN" not in os.environ
