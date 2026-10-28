# ruff: noqa: S105, S106
# Authentication tests use inert sentinel credentials only.
"""Credential selection, file parsing, and keyring behavior at the resolver seam."""

import json
import os
import sys
from pathlib import Path

import pytest

from astropathdb.db_io.credentials import CredentialManager, Credentials
from astropathdb.logging.exceptions import (
    AstroPathAuthenticationInputError,
    AstroPathCredentialDependencyError,
    AstroPathCredentialsError,
    AstroPathCredentialStorageError,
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
        Path(filename).expanduser().write_text("account\nsecret")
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
