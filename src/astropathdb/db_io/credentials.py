"""Internal credential resolution, SciScript session activation, and keyring persistence."""

from __future__ import annotations

import contextlib
import json
import os
import warnings
from dataclasses import dataclass
from io import StringIO
from pathlib import Path
from typing import TYPE_CHECKING

from dotenv.parser import parse_stream
from SciServer import Authentication
from SciServer.Config import isSciServerComputeEnvironment
from sidus.io._utils import PathUtils
from sidus.logging._log_constants import LOGDEFS

from astropathdb.logging._log_constants import WARN
from astropathdb.logging.exceptions import (
    AstroPathAuthenticationError,
    AstroPathAuthenticationInputError,
    AstroPathCredentialsError,
    AstroPathCredentialStorageError,
    CasJobsLoginError,
)
from astropathdb.shared._constants import APDBREF

if TYPE_CHECKING:
    from collections.abc import Callable

    from keyring.backend import KeyringBackend

_FIELDS = ("username", "password", "token")


def active_token() -> str | None:
    """Get the token SciScript sends with requests, or ``None`` without a session.

    SciScript's missing-token warnings are ignored because a missing session is
    reported by the caller; an empty token counts as missing.

    Returns:
        The authentication token from ``Authentication.getToken``, or ``None``.
    """
    with warnings.catch_warnings():
        warnings.filterwarnings(LOGDEFS.IGNORE, message=WARN.CASJOBS_ERROR)
        token = Authentication.getToken()
    return token or None


@dataclass(frozen=True, repr=False)
class Credentials:
    """Transient authentication fields whose representation excludes secrets.

    ``reuse_token`` marks the existing SciScript session; all other token sources
    require registration even when their values match that session.
    """

    username: str | None = None
    password: str | None = None
    token: str | None = None
    reuse_token: bool = False


class CredentialFile(PathUtils):
    """One existing local credential file, read into credential fields by its suffix."""

    def __init__(self, path: str | Path) -> None:
        self._path = self._resolve_relative_path(input_path=path, validate=True)

    @classmethod
    def _parser(cls, path: Path) -> Callable[[str], dict[str, str | None]] | None:
        """Select the parser for a path's suffix; a bare ``.env`` is its whole name."""
        parsers = {".env": cls._read_dotenv, ".json": cls._read_json, ".txt": cls._read_text}
        return parsers.get(path.suffix or path.name)

    @classmethod
    def names_file(cls, token: str | Path | None) -> bool:
        """Whether a login token is a credential file, as a path or a string a parser reads."""
        if isinstance(token, Path):
            return True
        return isinstance(token, str) and cls._parser(Path(token)) is not None

    @staticmethod
    def _read_dotenv(contents: str) -> dict[str, str | None]:
        """Parse dotenv fields in one pass, rejecting a partially parsed file."""
        bindings = list(parse_stream(StringIO(contents)))
        if any(binding.error for binding in bindings):
            msg = "could not parse credential dotenv file"
            raise AstroPathAuthenticationInputError(msg)
        values = {binding.key: binding.value for binding in bindings if binding.key}
        return {name: values.get(f"ASTROPATHDB_{name.upper()}") for name in _FIELDS}

    @staticmethod
    def _read_json(contents: str) -> dict[str, str | None]:
        """Parse a JSON object whose credential fields are strings or null."""
        fields = json.loads(contents)
        if not isinstance(fields, dict):
            msg = "credentials require a JSON object"
            raise AstroPathAuthenticationInputError(msg)
        values = {name: fields.get(name) for name in _FIELDS}
        if not all(isinstance(value, str | None) for value in values.values()):
            msg = "credential fields must be strings"
            raise AstroPathAuthenticationInputError(msg)
        return values

    @staticmethod
    def _read_text(contents: str) -> dict[str, str | None]:
        """Parse the legacy username and password lines, stripping each."""
        lines = contents.splitlines()
        required_lines = 2
        if len(lines) < required_lines:
            msg = "text credentials require two lines"
            raise AstroPathAuthenticationInputError(msg)
        return {"username": lines[0].strip(), "password": lines[1].strip(), "token": None}

    def read(self) -> dict[str, str | None]:
        """Parse the file by its suffix without logging its contents."""
        parser = self._parser(self._path)
        if parser is None:
            msg = "unsupported credential file extension"
            raise AstroPathAuthenticationInputError(msg)
        fields = parser(self._path.read_text(encoding="utf-8"))
        if not any(fields.values()):
            raise AstroPathCredentialsError
        return fields


class CredentialStore:
    """The credential file, environment, or keyring store that one login names.

    The file store marks the login's token as a credential file to read. The environment
    store exports the active token and the keyring store saves the resolved pair, each
    after a successful login.
    """

    def __init__(self, name: str | None = None) -> None:
        if name is not None and name not in ("file", "env", "keyring"):
            msg = "store must be 'file', 'env', 'keyring', or None"
            raise AstroPathAuthenticationInputError(msg)
        self._name = name
        self._backend: KeyringBackend | None = None
        self._backend_error: type[Exception] = Exception

    @property
    def is_file(self) -> bool:
        """Whether the login's token is the path of a credential file."""
        return self._name == "file"

    def _keyring(self, *, required: bool) -> KeyringBackend | None:
        """Select an available backend once, so a later save uses the checked backend."""
        if self._backend is None:
            try:
                # pylint: disable=import-outside-toplevel
                import keyring  # noqa: PLC0415 - optional dependency, loaded on demand
            except ImportError:
                keyring = None
            backend = keyring.get_keyring() if keyring is not None else None
            if backend is not None and backend.priority > 0:
                self._backend, self._backend_error = backend, keyring.errors.KeyringError
        if self._backend is None and required:
            raise AstroPathCredentialStorageError
        return self._backend

    def stored_password(self, username: str) -> str | None:
        """Return this account's keyring password; an inaccessible keyring has none."""
        backend = self._keyring(required=False)
        if backend is None:
            return None
        with contextlib.suppress(self._backend_error):
            return backend.get_password("astropathdb", username) or None
        return None

    def check(self, credentials: Credentials) -> None:
        """Preflight keyring storage before authentication changes process state."""
        if self._name != "keyring":
            return
        if not credentials.username or not credentials.password:
            raise AstroPathCredentialStorageError
        self._keyring(required=True)

    def save(self, credentials: Credentials, token: str) -> None:
        """Save an authenticated session's pair to the keyring or export its token."""
        if self._name == "keyring":
            backend = self._keyring(required=True)
            try:
                backend.set_password("astropathdb", credentials.username, credentials.password)
            except self._backend_error:
                raise AstroPathCredentialStorageError from None
        if self._name == "env":
            os.environ["ASTROPATHDB_TOKEN"] = token


class CredentialResolver:
    """Select one credential source and complete only its own account via keyring."""

    def __init__(self, store: CredentialStore) -> None:
        self._store = store

    @staticmethod
    def _environment_value(name: str) -> str | None:
        """Treat empty environment values as absent while preserving nonempty values."""
        value = os.environ.get(name)
        return value if value and value.strip() else None

    def _credentials(
        self,
        username: str | None = None,
        password: str | None = None,
        token: str | None = None,
    ) -> Credentials:
        """Prefer the source's token, otherwise complete its own account's password."""
        if token and token.strip():
            return Credentials(token=token)
        if not (username and username.strip()):
            msg = "a nonempty username or token is required"
            raise AstroPathAuthenticationInputError(msg)
        return Credentials(
            username=username, password=password or self._store.stored_password(username)
        )

    def _read_file(self, path: str | Path) -> Credentials:
        """Resolve one credential file as its own source."""
        return self._credentials(**CredentialFile(path).read())

    def _is_file(self, token: str | Path | None) -> bool:
        """Whether a token is a credential file by its own form or under the file store."""
        return CredentialFile.names_file(token) or (token is not None and self._store.is_file)

    def resolve(
        self,
        username: str | None = None,
        password: str | None = None,
        *,
        token: str | Path | None = None,
        existing_token: str | None = None,
    ) -> Credentials:
        """Resolve the first selected source; never fall through after selecting an account."""
        if username is not None and password:
            return self._credentials(username, password)
        if self._is_file(token):
            return self._read_file(token)
        if any(value is not None for value in (username, password, token)):
            return self._credentials(username, password, token)
        #
        token = self._environment_value("ASTROPATHDB_TOKEN")
        if token:
            return Credentials(token=token)
        if existing_token:
            return Credentials(token=existing_token, reuse_token=True)
        filename = self._environment_value("ASTROPATHDB_CREDENTIALS_FILE")
        if filename:
            return self._read_file(filename)
        username = self._environment_value("ASTROPATHDB_USERNAME")
        password = self._environment_value("ASTROPATHDB_PASSWORD")
        if username or password:
            return self._credentials(username, password)
        legacy = Path(__file__).parent / APDBREF.CREDS_FILEPATH
        return self._read_file(legacy) if legacy.is_file() else Credentials()


class CredentialManager:
    """Select a source, activate its session, and store it as one SciServer login."""

    def __init__(self, store: str | None = None) -> None:
        self._store = CredentialStore(store)
        self._resolver = CredentialResolver(self._store)

    @staticmethod
    def _activate(credentials: Credentials) -> str | None:
        """Register the selected credentials with SciScript, returning its active token.

        A reused token is returned without a request. Raw SciScript errors are
        replaced because they can carry the password or response body.
        """
        if credentials.reuse_token:
            return credentials.token
        if not credentials.token and not (credentials.username and credentials.password):
            raise AstroPathCredentialsError
        try:
            if credentials.token:
                Authentication.setToken(credentials.token)
                return credentials.token
            return Authentication.login(credentials.username, credentials.password)
        except Exception:  # noqa: BLE001 - SciScript raises untyped errors with secrets
            raise AstroPathAuthenticationError from None

    def login(
        self,
        username: str | None = None,
        password: str | None = None,
        *,
        token: str | Path | None = None,
    ) -> str:
        """Select, activate, and store one SciScript session, returning its token.

        Compute reuses its managed session. Elsewhere, explicit inputs are resolved
        without the existing session, which only a bare call may reuse; a ``token`` that
        is no credential file registers without a login request. The store is checked
        before activation changes process state and written after it.

        Raises:
            CasJobsLoginError: No active token was obtained.
        """
        explicit = any(value is not None for value in (username, password, token))
        if isSciServerComputeEnvironment():
            credentials = Credentials(token=active_token(), reuse_token=True)
        else:
            credentials = self._resolver.resolve(
                username,
                password,
                token=token,
                existing_token=None if explicit else active_token(),
            )
        self._store.check(credentials)
        active = self._activate(credentials)
        if not active:
            raise CasJobsLoginError
        self._store.save(credentials, active)
        return active
